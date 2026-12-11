extends Node

# Plays the client quest scene scripts data/story/scenes/<questId>.json (docs/quest-scenes.md; vocabulary in
# data/story/scenes/vocabulary.json). One scene (one OnSceneNNNNN handler) per run.
#
# Presented kinds: talk, system_talk (dialogue window; the speaker name is shown only when the data resolves it: the
# receiver `target` is the NPC being talked to, so its TC name from the placement is used; any other speaker token is left
# blank, never guessed), yes_no, menu, quest_offer, quest_reward (windows built from the quest's own data), wait, fade,
# turn, position, walk_in, walk_out (on drawn NPCs), bgm (volume ratio only), cutscene (subtitle sequence from
# data/story/cutscenes/<id>.json when it exists; skipped with a log line otherwise), return.
# Every other kind in the vocabulary is "recognised, not presented" (skipped, counted by kind); a kind that is not in the
# vocabulary is "unknown" (skipped, counted). Time values of wait are read as 30 Hz frames (vocabulary: inferred).
#
# Results (offer accepted, reward taken, yes/no answers) are kept in `results` by call id and returned with the scene's
# return value. Nothing is sent to the authority here: the caller decides (server contract: scene-result command; until it
# exists a local hook consumes `scene_finished`).

signal scene_finished(report: Dictionary)

const PRESENTED := ["talk", "system_talk", "yes_no", "menu", "quest_offer", "quest_reward", "wait", "fade", "turn", "position",
    "walk_in", "walk_out", "bgm", "cutscene", "return"]
const FRAME_SECONDS := 1.0 / 30.0
const QuestText = preload("QuestText.gd")

var window: Control
var known_kinds: Dictionary = {}          # kind -> true (vocabulary)
var project_root := ""
var counts: Dictionary = {}               # kind -> {"presented": n, "skipped": n}
var unknown: Dictionary = {}              # kind -> n
var log_lines: Array = []
var results: Dictionary = {}
var running := false

func configure(root: String, scene_window: Control) -> void:
    project_root = root
    window = scene_window
    known_kinds = load_vocabulary_kinds(root)

static func load_vocabulary_kinds(root: String) -> Dictionary:
    var kinds := {}
    var path := root.path_join("data/story/scenes/vocabulary.json")
    if FileAccess.file_exists(path):
        var data = JSON.parse_string(FileAccess.get_file_as_string(path))
        if data is Dictionary:
            for method in data.get("methods", {}):
                kinds[str(data.methods[method].get("kind", ""))] = true
    return kinds

func _log(line: String) -> void:
    log_lines.append(line)
    if log_lines.size() > 500: log_lines.pop_front()

func _count(kind: String, presented: bool) -> void:
    var entry: Dictionary = counts.get(kind, {"presented": 0, "skipped": 0})
    entry["presented" if presented else "skipped"] += 1
    counts[kind] = entry

# Classifies a step without running it: "presented", "recognised" (known kind, not presented) or "unknown".
func classify(kind: String) -> String:
    if kind in PRESENTED: return "presented"
    if known_kinds.has(kind): return "recognised"
    return "unknown"

# ---- conditions: ret#N, not, and, or, parentheses. Anything else is unparsed (the step is skipped and counted).
func evaluate(condition: String, table: Dictionary) -> Variant:
    var tokens: Array = []
    var rx := RegEx.create_from_string("ret#\\d+|\\(|\\)|not|and|or|\\S+")
    for m in rx.search_all(condition): tokens.append(m.get_string())
    var pos := [0]
    var value = _or(tokens, pos, table)
    if pos[0] != tokens.size() or value == null: return null
    return value

func _or(t: Array, p: Array, table: Dictionary) -> Variant:
    var left = _and(t, p, table)
    while left != null and p[0] < t.size() and t[p[0]] == "or":
        p[0] += 1
        var right = _and(t, p, table)
        if right == null: return null
        left = left or right
    return left

func _and(t: Array, p: Array, table: Dictionary) -> Variant:
    var left = _not(t, p, table)
    while left != null and p[0] < t.size() and t[p[0]] == "and":
        p[0] += 1
        var right = _not(t, p, table)
        if right == null: return null
        left = left and right
    return left

func _not(t: Array, p: Array, table: Dictionary) -> Variant:
    if p[0] >= t.size(): return null
    if t[p[0]] == "not":
        p[0] += 1
        var inner = _not(t, p, table)
        return null if inner == null else not inner
    if t[p[0]] == "(":
        p[0] += 1
        var inner = _or(t, p, table)
        if p[0] >= t.size() or t[p[0]] != ")": return null
        p[0] += 1
        return inner
    var token: String = t[p[0]]
    if token.begins_with("ret#"):
        p[0] += 1
        var id := int(token.substr(4))
        if not table.has(id): return null
        # `ret#N == 1`, `== true`, `~= 0`: results are bool or int (true = 1).
        if p[0] + 1 < t.size() and t[p[0]] in ["==", "~=", "!="]:
            var op: String = t[p[0]]
            var literal: String = t[p[0] + 1]
            var wanted := -1
            if literal == "true": wanted = 1
            elif literal == "false": wanted = 0
            elif literal.is_valid_int(): wanted = int(literal)
            else: return null
            p[0] += 2
            var have := int(table[id]) if not table[id] is bool else (1 if table[id] else 0)
            return (have == wanted) if op == "==" else (have != wanted)
        return bool(table[id])
    return null

# ---- actors
func _actor(token, ctx: Dictionary) -> Node3D:
    var npcs = ctx.get("npcs")
    match str(token):
        "target": return npcs.node_for(int(ctx.get("target", 0))) if npcs != null else null
        "player": return ctx.get("player")
    return null

func _face(node: Node3D, toward: Node3D) -> void:
    if node == null or toward == null: return
    var d := toward.global_position - node.global_position
    d.y = 0.0
    if d.length() > 0.01: node.rotation.y = atan2(d.x, d.z)

func _wait(seconds: float, ctx: Dictionary) -> void:
    if window.skipping or seconds <= 0.0: return
    await get_tree().create_timer(seconds / maxf(window.time_scale, 0.01)).timeout

func _speaker(step: Dictionary, ctx: Dictionary) -> String:
    # Resolved only through the data: an explicit resolved speaker, or the receiver `target` (the NPC talked to).
    if step.has("speaker") and str(step.speaker) != "": return str(step.speaker)
    if str(step.get("actor", "")) == "target":
        var placement: Dictionary = ctx["npcs"].placement_for(int(ctx.get("target", 0))) if ctx.get("npcs") != null else {}
        return str(placement.get("name", ""))
    return ""

func _define_value(quest: Dictionary, arg) -> Variant:
    if arg is Dictionary and arg.has("define"):
        return quest.get("defines", {}).get(str(arg.define), {}).get("value")
    return null

# Runs one scene. ctx keys: npcs (TerritoryNpcs), target (instance id), player (Node3D), quest_name, rewards (dict), music (NativeMusic).
func run(quest: Dictionary, scene_number: int, ctx: Dictionary) -> Dictionary:
    running = true
    results = {}
    
    var steps: Array = []
    for scene in quest.get("scenes", []):
        if int(scene.scene) == scene_number: steps = scene.steps
    var returned = null
    var home: Dictionary = {}                    # node -> [position, yaw] to restore
    var music = ctx.get("music")
    var music_volume := float(music.volume) if music != null else 0.0
    var report := {"questId": quest.get("questId"), "scene": scene_number, "steps": steps.size(), "ran": 0, "skippedByCondition": 0,
        "unparsedConditions": 0, "returned": null, "results": {}, "shown": []}
    for step in steps:
        var kind := str(step.get("kind", ""))
        var cls := classify(kind)
        if step.has("condition"):
            var holds = evaluate(str(step.condition), results)
            if holds == null:
                report.unparsedConditions += 1
                _count(kind, false)
                continue
            if not holds:
                report.skippedByCondition += 1
                continue
        report.ran += 1
        if cls == "unknown":
            unknown[kind] = int(unknown.get(kind, 0)) + 1
            _log("unknown kind '%s' (%s) skipped" % [kind, step.get("method")])
            continue
        if cls == "recognised":
            _count(kind, false)
            continue
        var did := true
        match kind:
            "talk", "system_talk":
                var args: Array = step.get("args", [])
                var last_page := false
                for a in args:
                    if a is bool: last_page = a
                if kind == "system_talk":
                    last_page = bool(args[1]) if args.size() > 1 and args[1] is bool else last_page
                else:
                    last_page = bool(args[3]) if args.size() > 3 and args[3] is bool else last_page
                var text := QuestText.fill_scene(str(step.get("text", "")))
                if text.is_empty():
                    _log("no text for " + str(step.get("textKey")))
                    did = false
                else:
                    await window.line("" if kind == "system_talk" else _speaker(step, ctx), text, last_page)
                    report.shown.append({"key": step.get("textKey"), "text": text})
                    if last_page: window.close_window()
            "yes_no", "menu":
                var texts: Array = step.get("texts", [step.get("text", "")]).duplicate()
                var text_keys: Array = step.get("textKeys", [])
                for k in texts.size():
                    if k < text_keys.size(): texts[k] = QuestText.fill_scene(str(texts[k]))
                var question := str(texts[0]) if not texts.is_empty() else ""
                var answers: Array = texts.slice(1) if kind == "menu" else (texts.slice(1) if texts.size() > 2 else ["是", "否"])
                var index: int = await window.ask(_speaker(step, ctx), question, answers, 0)
                # YesNo returns true for the first answer ("yes"), Menu the index.
                results[int(step.get("id", -1))] = (index == 0) if kind == "yes_no" else index
                report.shown.append({"ask": question, "answers": answers, "chosen": index})
            "quest_offer":
                var title := str(ctx.get("quest_name", quest.get("name", "")))
                var index: int = await window.ask(title, str(ctx.get("description", "")), ["接受", "取消"], 0, "accept", ctx.get("rewards", {}))
                results[int(step.get("id", -1))] = index == 0
                report.shown.append({"offer": title, "accepted": index == 0})
            "quest_reward":
                var title := str(ctx.get("quest_name", quest.get("name", "")))
                var rewards: Dictionary = ctx.get("rewards", {})
                var body := "金幣　%d" % int(rewards.gil) if int(rewards.get("gil", 0)) > 0 else ""
                var index := 1
                while index != 0 and not window.skipping:      # the reward is not declinable: cancel shows the window again
                    index = await window.ask(title, str(ctx.get("description", "")), ["完成", "取消"], 0, "result", rewards)
                results[int(step.get("id", -1))] = true
                report.shown.append({"reward": body, "taken": true})
            "wait":
                var seconds := float(step.args[0]) * FRAME_SECONDS if not step.get("args", []).is_empty() and (step.args[0] is float or step.args[0] is int) else 0.0
                if str(step.get("method")) == "Wait": await _wait(seconds, ctx)
                else: await _wait(0.0, ctx)          # WaitFor*: the matching action is not timed here
            "fade":
                var out: bool = str(step.get("method")) == "FadeOut"
                await window.fade_to(1.0 if out else 0.0, 0.6)
            "turn":
                var node := _actor(step.get("actor"), ctx)
                var args: Array = step.get("args", [])
                if node != null and not args.is_empty() and args[0] is Dictionary and args[0].has("param"):
                    var toward: Node3D = null
                    match int(args[0].param):
                        1: toward = ctx.get("player")
                        2: toward = ctx["npcs"].node_for(int(ctx.get("target", 0)))
                    if toward != null and toward != node:
                        if not home.has(node): home[node] = [node.position, node.rotation.y]
                        _face(node, toward)
                    else: did = false
                else:
                    did = false           # numeric angle / release: orientation basis not proven
            "position":
                var node := _actor(step.get("actor"), ctx)
                var args: Array = step.get("args", [])
                # Only an NPC placed in FRONT of the player/NPC named by param (distance in metres). The player is never moved.
                if node != null and str(step.get("actor")) == "target" and args.size() >= 3 and args[0] is Dictionary and args[0].has("param") \
                        and args[1] is Dictionary and str(args[1].get("define", "")).ends_with("FRONT") and (args[2] is float or args[2] is int):
                    var ref: Node3D = ctx.get("player") if int(args[0].param) == 1 else null
                    if ref != null:
                        if not home.has(node): home[node] = [node.position, node.rotation.y]
                        var forward := Vector3(sin(ref.rotation.y), 0.0, cos(ref.rotation.y))
                        node.global_position = ref.global_position + forward * float(args[2])
                    else: did = false
                else:
                    did = false
            "walk_in", "walk_out":
                did = false               # no walk clip is bound for converted NPCs (they only have idle): not presented
            "bgm":
                if str(step.get("method")) == "ChangeBGMVolume" and music != null and not step.get("args", []).is_empty() and (step.args[0] is float or step.args[0] is int):
                    music.set_volume(music_volume * clampf(float(step.args[0]), 0.0, 1.0), false)
                else:
                    did = false           # PlayBGM: BGM_MUSIC_* has no resolved BGM id in the data
            "cutscene":
                did = await _cutscene(quest, step, ctx)
            "return":
                var args: Array = step.get("args", [])
                returned = args[0] if not args.is_empty() else true
                _count(kind, true)
                break
        _count(kind, did)
    # Restore what the scene moved, the fade and the music.
    for node in home:
        if is_instance_valid(node):
            node.position = home[node][0]
            node.rotation.y = home[node][1]
    if music != null: music.set_volume(music_volume, false)
    window.close_window()
    await window.fade_to(0.0, 0.0)
    window.skipping = false
    report["returned"] = returned
    report["results"] = results.duplicate()
    running = false
    scene_finished.emit(report)
    return report

func _cutscene(quest: Dictionary, step: Dictionary, ctx: Dictionary) -> bool:
    var args: Array = step.get("args", [])
    var id = _define_value(quest, args[0]) if not args.is_empty() else null
    if id == null:
        _log("cutscene: no id for " + JSON.stringify(args))
        return false
    var path := project_root.path_join("data/story/cutscenes/%d.json" % int(id))
    if not FileAccess.file_exists(path):
        _log("cutscene %d: data/story/cutscenes/%d.json absent, skipped" % [int(id), int(id)])
        return false
    var data = JSON.parse_string(FileAccess.get_file_as_string(path))
    if not data is Dictionary or not data.get("lines") is Array:
        _log("cutscene %d: no lines" % int(id))
        return false
    # Subtitle sequence in the file's text order (playback order unproven, see the file's orderBasis).
    for entry in data.lines:
        var text := str(entry.get("text", ""))
        if text.is_empty(): continue
        await window.show_subtitle(str(entry.get("speaker", "")), text, window.reading_seconds(text))
    return true
