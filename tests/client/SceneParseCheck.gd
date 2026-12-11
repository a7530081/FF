extends SceneTree

# Parse-only run of the scene interpreter's vocabulary over every quest scene file (no rendering, no playing):
#   Godot --headless --path src/Reimagined.Client --script res://../../tests/client/SceneParseCheck.gd
# For each data/story/scenes/<questId>.json step: classify its kind with SceneInterpreter.classify (presented / recognised, not
# presented / unknown), evaluate its condition grammar (ret#N, not, and, or) and count talk steps without text.
# Output: evidence/story/scene-interpreter-parse-check.json. Engineering check only: nothing was played.

const SceneInterpreter = preload("res://SceneInterpreter.gd")

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var root := ProjectSettings.globalize_path("res://../..")
    var interpreter = SceneInterpreter.new()
    interpreter.known_kinds = SceneInterpreter.load_vocabulary_kinds(root)
    var kinds := {}
    var unknown := {}
    var unparsed := {}
    var quests := 0
    var scenes := 0
    var steps := 0
    var talk_without_text := 0
    var cutscene_steps := 0
    var cutscene_missing := 0
    var unparsed_samples: Array = []
    var all_true := {}
    for id in range(0, 200): all_true[id] = true
    for name in DirAccess.get_files_at(root.path_join("data/story/scenes")):
        if not name.ends_with(".json") or not name.get_basename().is_valid_int(): continue
        var data = JSON.parse_string(FileAccess.get_file_as_string(root.path_join("data/story/scenes").path_join(name)))
        if not data is Dictionary: continue
        quests += 1
        for scene in data.get("scenes", []):
            scenes += 1
            for step in scene.get("steps", []):
                steps += 1
                var kind := str(step.get("kind", ""))
                var cls: String = interpreter.classify(kind)
                var entry: Dictionary = kinds.get(kind, {"class": cls, "steps": 0})
                entry.steps += 1
                kinds[kind] = entry
                if cls == "unknown": unknown[kind] = int(unknown.get(kind, 0)) + 1
                if step.has("condition") and interpreter.evaluate(str(step.condition), all_true) == null:
                    unparsed[str(step.condition).left(60)] = int(unparsed.get(str(step.condition).left(60), 0)) + 1
                if kind in ["talk", "system_talk"] and str(step.get("text", "")).is_empty(): talk_without_text += 1
                if kind == "cutscene":
                    cutscene_steps += 1
                    var args: Array = step.get("args", [])
                    var def_value = data.get("defines", {}).get(str(args[0].get("define", "")), {}).get("value") if not args.is_empty() and args[0] is Dictionary else null
                    if def_value == null or not FileAccess.file_exists(root.path_join("data/story/cutscenes/%d.json" % int(def_value))): cutscene_missing += 1
    var presented := 0
    var recognised := 0
    var unknown_total := 0
    for kind in kinds:
        match kinds[kind].class:
            "presented": presented += int(kinds[kind].steps)
            "recognised": recognised += int(kinds[kind].steps)
            _: unknown_total += int(kinds[kind].steps)
    var top_unparsed: Array = []
    for key in unparsed: top_unparsed.append([key, unparsed[key]])
    top_unparsed.sort_custom(func(a, b): return a[1] > b[1])
    var report := {"tool": "tests/client/SceneParseCheck.gd", "scope": "parse-only, nothing played", "quests": quests, "scenes": scenes, "steps": steps,
        "presentedKinds": SceneInterpreter.PRESENTED, "stepsPresentedKind": presented, "stepsRecognisedNotPresented": recognised, "stepsUnknown": unknown_total,
        "unknownKinds": unknown, "talkWithoutText": talk_without_text, "cutsceneSteps": cutscene_steps, "cutsceneStepsWithoutFile": cutscene_missing,
        "conditionsUnparsed": top_unparsed.slice(0, 15), "conditionsUnparsedDistinct": unparsed.size(), "kinds": kinds}
    var out_dir := root.path_join("evidence/story")
    DirAccess.make_dir_recursive_absolute(out_dir)
    var file := FileAccess.open(out_dir.path_join("scene-interpreter-parse-check.json"), FileAccess.WRITE)
    file.store_string(JSON.stringify(report, " "))
    file.close()
    print(JSON.stringify({"quests": quests, "scenes": scenes, "steps": steps, "presentedKindSteps": presented, "recognisedNotPresented": recognised, "unknown": unknown_total, "unknownKinds": unknown, "conditionsUnparsedDistinct": unparsed.size(), "cutsceneSteps": cutscene_steps, "cutsceneWithoutFile": cutscene_missing}))
    quit(0)
