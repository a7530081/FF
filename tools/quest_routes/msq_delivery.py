"""Compile verified UI8BH hand-overs. Only an exact [1] can open each reply."""
import json
import math
import re

from msq_sites import _zone_file, validate_site
from msq_single_contact import _announce


_SEQ = "p1:GetQuestSequence(p0:GetQuestId())"
_LOOP = {"unresolved": "loop-var"}
_MODE = {"define": "NPC_TRADE_INVENTORY_MODE_EVENT"}
_EMPTY = {"cond": None, "args": "[]"}


def _check(ok):
    if not ok:
        raise ValueError("deliver-item")


def _one(rows):
    value, = rows
    return value


def _branch(param, seq, *, prefix="SEQ_", finish=False):
    prior = [f"not ({param} == {prefix}{n})" for n in range(seq)]
    return " and ".join(prior + [f"{param} == {prefix}{'FINISH' if finish else seq}"])


def _reply(call, args, condition=None):
    # JSON equality here distinguishes bools from integer return values.
    _check(call["method"] == call["kind"] == "return" and call.get("condition") == condition
           and json.dumps(call["args"]) == json.dumps(args))


def _hooks(raw, seq, following, actor, key):
    hooks = raw["hooks"]
    event = hooks["GetEventItems"]
    info = hooks["getNpcTradeItemInfo"]
    trade = hooks["GetNpcTradeItems"]
    _check((event["params"], info["params"], trade["params"]) == (2, 4, 3))
    before, current, *extra, end = event["steps"]
    args = [{"define": key}, {"expr": "p1:GetQuestUI8BH(p0:GetQuestId())"}, False]
    _reply(before, args, _branch(_SEQ, seq-1))
    _reply(current, args, _branch(_SEQ, seq))
    _reply(end, [])
    window = [seq-1, seq]
    if extra:
        # Some hooks also expose the same (now zero) quantity at report.
        _check(following == 255)
        _reply(_one(extra), args, _branch(_SEQ, seq+1, finish=True))
        window.append(255)

    actors = actor if isinstance(actor, list) else [actor]
    *rows, end = info["steps"]
    table = "{1={1=" + key + ", 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]"
    for item, name in zip(rows, actors, strict=True):
        _reply(item, [{"expr": table}], _branch("p2", seq) + f" and p3 == {name}")
    _reply(end, [])
    *calls, items, end = trade["steps"]
    _check(len(calls) == len(actors)*2)
    for n, call in enumerate(calls):
        _check(call["kind"] == "other" and call["method"] == "getNpcTradeItemInfo"
               and call["actor"] == "p0" and call["args"] == [_LOOP, {"param": 1}, {"param": 2}]
               and call["id"] == n and call["condition"] == _branch("p1", seq)
               + f" and p2 == {actors[n//2]}" + " and for loop" * (n%2+1))
    _reply(items, [{"expr": "{1=ret#" + str(len(calls)-1) + "[?loop-var]}"}])
    _reply(end, [])
    return window


def _item(ctx, step, following, entry, binding, legacy, receiver=None, entries=None):
    raw, story, d = ctx["raw"], ctx["story"], ctx["definition"]
    seq, actor = step["seq"], entry["actor"]["define"]
    item = _one(entry["tradeItems"])
    key, number, name = item["define"], item["eventItemId"], item["name"]
    _check(re.fullmatch(r"ITEM\d+", key) and type(number) is int and 2000000 <= number < 3000000
           and name and raw["defines"][key] == {"define": key, "value": number}
           and _one(p["value"] for p in story["questParams"] if p["instruction"] == key) == number
           and story["itemsUsed"] == [dict(instruction=key, eventItemId=number, name=name)]
           and binding["tradeItems"] == [item])
    window = _hooks(raw, seq, following, receiver or actor, key)
    table = d if legacy else d["items"]
    if legacy:
        _check(table["eventItems"] == [item] and window == [0, 1])
        # Both HW-2 indices record [0, 0], matching the first SEQ token even
        # when negated. Only the positive raw branches above prove [0, 1].
        window = [0, 0]
    else:
        source = _one(table["eventItems"])
        orders = entries or [entry]
        _check(all(source[k] == v for k, v in story["itemsUsed"][0].items())
               and table["tradeScenes"] == [v["headScene"] for v in orders]
               and table["trade"] == [dict(sequence=seq, actorDefine=v["actor"]["define"],
                                           scenes=[v["headScene"]], items=[item]) for v in orders])
        macros = step["todos"][0]["textMacros"]
        _check(macros == [dict(sheet="EventItem", id=number, name=name, raw=[number, 0])]
               or macros == [] and "〔…〕" not in step["todos"][0]["text"])
    variables = [dict(sequence=n, items=[dict(define=key, eventItemId=number, var="UI8BH")],
                      label="client-lua-static") for n in window]
    _check(ctx["dispatch"]["eventItemVars"] == table["eventItemVars"] == variables)
    return number


def _listener(ctx, step, group, target, legacy):
    from msq_steps import _objective_listeners, _verify_hook
    sheet, raw, seq = ctx["story"]["objectives"], ctx["raw"], step["seq"]
    todo = _one(t for t in sheet["todos"] if t["completesSeq"] == seq)
    local, actor = _one(step["todos"]), group[0]["actor"]
    listeners = _one(s["listeners"] for s in sheet["sequences"] if s["seq"] == seq)
    names = [v["actor"]["define"] for v in group]
    _check(todo["countableNum"] == 255 and not todo["standingBy"] and local["text"] == todo["text"]
           and listeners[0]["role"] == "target" and listeners[0]["todoIndex"] == todo["index"]
           and listeners[0]["uint8A"] == 1 and all(v["role"] == "present"
           and v["todoIndex"] == 255 for v in listeners[1:])
           and actor["id"] == target[0] and actor["name"] == todo["targets"][0]["name"]
           == step["targetEnpc"][0]["name"] and actor["name"] and actor["condition"] == [0, 0]
           and actor["listenerKind"] == "npc" and len(set(names)) == len(names) == len(listeners))
    for link, listener, key in zip(group, listeners, names):
        define = raw["defines"][key]
        _check(define["value"] == link["actor"]["id"] == listener["id"]
               and define["name"] == link["actor"]["name"] == listener["name"]
               and define["kind"] == listener["kind"] == "ENpcResident")
    if legacy:
        _check(actor["listenerRow"] is None and local["counter"] == "UI8AL"
               and local["counterMax"] == 0 and not step.get("counters"))
    else:
        _objective_listeners(ctx, seq, group[0])
        cross = ctx["dispatch"]["e28"]["crossCheck"]
        _check(_one(step["counters"])["max"] == 0 and cross["readable"] is True
               and not cross.get("conflicts") and not any(x["sequence"] == seq for x in cross["violations"])
               and names == [x["actorDefine"] for x in cross["listenerOrder"] if x["sequence"] == seq])
    _verify_hook(raw, seq, names)
    _announce(raw, seq, names)
    _counter(raw, sheet, todo)


def _counter(raw, sheet, todo, maximum=0):
    # The objective guard is UI8AL, separate from the UI8BH key-item quantity.
    index = todo["index"]
    _check(type(index) is int and 0 <= index < sheet["todoCount"] == len(sheet["todos"]))
    for hook, initial, expected in (
        ("GetTodoArgs", [0, 0], [{"expr": "p1:GetQuestUI8AL(p0:GetQuestId())"}, maximum]),
        ("IsTodoChecked", [False], [True]),
    ):
        table = raw["hooks"][hook]
        start, *rows, end = table["steps"]
        _check(table["params"] == 3 and len(rows) == sheet["todoCount"])
        _reply(start, initial, _branch(_SEQ, 0))
        _reply(rows[index], expected, _branch("p2", index, prefix=""))
        _reply(end, [])


# Explicitly bounded local actions. No menus, movement requests, quest effects,
# fades, movie calls or other unresolved control flow on either scene.
_LOCAL = {
    "turn": {"LookAt", "TurnTo"}, "talk": {"Talk"}, "bind": {"BindCharacter"},
    "animation": {"PlayActionTimeline", "CancelActionTimeline"},
    "wait": {"Wait", "WaitForActionTimeline", "WaitForTurn"},
    "walk_out": {"WalkOut"}, "camera": {"AutoShake"},
}


def _dialogue(calls, scene, name):
    _check(all(op["method"] in _LOCAL.get(op["kind"], ()) and not op.get("condition") for op in calls))
    lines = [op for op in calls if op["kind"] == "talk"]
    _check(len(lines) == scene["talkLines"] > 0 and all(op["actor"] == "target"
           and op.get("speaker", name) == name and op["text"] for op in lines)
           and {op["speakerKey"] for op in lines} == set(scene["speakers"]))


def _staged_reply(ctx, group, calls, head, tail):
    """A successful hand-over may stage the same receiver alongside named listeners."""
    raw, story, d = ctx["raw"], ctx["story"], ctx["definition"]
    allowed = {v for methods in _LOCAL.values() for v in methods} | {
        "Idle", "ChangeBGMVolume", "PlayBGM", "PlayCamera", "PlayTargetRelationCamera", "SidePan",
        "FadeIn", "FadeOut", "Position", "CreateCharacter", "Direction", "Visible", "WaitForFade", "WaitForPan"}
    _check(tail["role"] == "talk" and len(group) > 1 and all(
        v["method"] in allowed and not v.get("condition") for v in calls))
    _check([v["method"] for v in calls if v["method"] in ("FadeIn", "FadeOut", "WaitForFade")]
           == ["FadeIn", "WaitForFade", "FadeOut", "WaitForFade"]
           and [v["method"] for v in calls[-2:]] == ["FadeOut", "WaitForFade"])
    voices = {}
    for op in calls:
        if op["method"] not in ("BindCharacter", "CreateCharacter"):
            continue
        key = op["args"][0]["define"]
        value = raw["defines"][key]["value"]
        _check(op["actor"] == "quest" and type(op["id"]) is int and
               _one(v["value"] for v in story["questParams"] if v["instruction"] == key) == value)
        handle = "$" + str(op["id"])
        if op["method"] == "CreateCharacter":
            _check(raw["defines"][key]["kind"] == "layout reference" and
                   op["args"] == [{"define": key}, {"param": 2}, {"define": "ARRANGE_TYPE_BASE_BACK"}, 0.2])
            voices[handle + " (" + key + ")"] = (_one(head["speakers"]), group[0]["actor"]["name"])
        else:
            actor = _one(v for v in d["sceneActors"] if v["levelRow"] == value)
            peer = _one(v for v in group[1:] if v["actor"]["id"] == actor["enpcBaseId"])
            _check(peer["confidence"] == "join" and actor["name"] == peer["actor"]["name"]
                   and actor["territoryId"] == _one(d["steps"][group[0]["sequence"]]["targetEnpc"])["territoryId"])
            voices[handle] = (_one(_one(peer["scenes"])["speakers"]), actor["name"])
    lines = [v for v in calls if v["method"] == "Talk"]
    _check(len(voices) == len(group) == len(set(tail["speakers"])) and len(lines) == tail["talkLines"]
           and all(v["actor"] in {"player", "target", "quest"} or v["actor"] in voices for v in calls)
           and [v["args"] for v in calls if v["actor"] == "target" and v["method"] == "Visible"] ==
               [[{"define": "VISIBLE_HIDE"}]]
           and {v["actor"] for v in lines} == set(voices)
           and {v["speakerKey"] for v in lines} == set(tail["speakers"])
           and all(v["text"] and (v["speakerKey"], v.get("speaker", voices[v["actor"]][1])) ==
                   voices[v["actor"]] for v in lines)
           and all(v["actor"] in voices for v in calls if v["method"] == "WalkOut"))
    # Only small relative offsets in the local scene, never a destination or a player walk.
    for op in calls:
        if op["method"] == "Position" and op["actor"] == "player":
            anchor, offset, distance = op["args"]
            _check(anchor in ({"param": 1}, {"param": 2}) and offset["define"] in
                   ("ARRANGE_TYPE_BASE_FRONT", "ARRANGE_TYPE_RIGHT") and type(distance) in (float, int)
                   and 0 < distance <= 2)


def _script(ctx, entry, group, movie=None, trades=None):
    raw = ctx["raw"]
    head, tail = entry["scenes"] if movie is None else (_one(entry["scenes"]), movie)
    number, name = head["scene"], entry["actor"]["name"]
    stats = raw["decode"]["stats"]
    _check(stats["instructions"] == stats["visited"] and stats["unknown_ops"] == 0
           and raw["defines"][_MODE["define"]] == _MODE)
    _check(head["role"] == "item-hand-over" and len(head["speakers"]) == 1
           and head["handsOverItems"] is True and tail["handsOverItems"] is False
           and not head["hasFade"] and not head["isCutscene"] and not head["cutscenes"]
           and not any(s.get(k) for s in (head, tail) for k in (
               "offer", "accepted", "reward", "completed", "startsQuestBattle", "fadeOutWithoutFadeIn", "empty")))
    _check([h["scene"] for h in raw["scenes"] for op in h["steps"]
            if op["method"] in ("SetNpcTradeItem", "NpcTrade")] ==
           [k for n in (trades or [number]) for k in (n, n)])
    def handler(n):
        h = _one(v for v in raw["scenes"] if v["scene"] == n)
        _check(h["handler"] == f"OnScene{n:05d}" and h["params"] == ["quest", "player", "target"])
        return h["steps"]

    calls = handler(number)
    j = _one(i for i, op in enumerate(calls) if op["method"] == "getNpcTradeItemInfo")
    _dialogue(calls[:j], head, name)
    info, unpack, setup, trade, *actions, success, cancel = calls[j:]
    start, result = info["id"], trade["id"]
    _check(type(start) is type(result) is type(unpack["id"]) is int and 0 <= start < unpack["id"] < result
           and all(sum(op.get("id") == key for op in calls) == 1 for key in (start, unpack["id"], result))
           and [info["kind"], unpack["kind"], setup["kind"], trade["kind"]]
           == ["other", "script_function", "trade", "trade"]
           and all(op["condition"] == "for loop" for op in (info, unpack, setup))
           and info["actor"] == setup["actor"] == trade["actor"] == "quest"
           and info["args"] == [_LOOP, {"expr": _SEQ}, {"expr": "p2:GetBaseId()"}]
           and unpack["method"] == "unpack" and unpack["args"] == [{"result": start}]
           and setup["method"] == "SetNpcTradeItem"
           and setup["args"] == [_LOOP, {"expr": f"unpack(ret#{start})"}]
           and trade["method"] == "NpcTrade" and not trade.get("condition")
           and trade["args"] == [_MODE, None, None, 1] and type(trade["args"][-1]) is int)
    cond = f"ret#{result} == 1"
    _check(all(op["condition"] == cond and op["kind"] in ("animation", "wait")
               and op["method"] in _LOCAL[op["kind"]] for op in actions))
    _reply(success, [{"result": result}], cond)
    _reply(cancel, [])
    _check(head["returns"] == [dict(cond=cond, args=json.dumps(success["args"])), _EMPTY]
           and tail["returns"] == [_EMPTY])
    *dialogue, end = handler(number+1)
    if movie is not None:
        _check(tail["role"] == "cutscene" and tail["isCutscene"] and not tail["hasFade"]
               and [v["method"] for v in dialogue] == ["BeginCutScene", "PlayCutScene", "EndCutScene"]
               and all(v["actor"] == "quest" and not v.get("condition") for v in dialogue))
        play = dialogue[1]
        key, clip = _one(play["args"])["define"], _one(play["cutsceneIds"])
        _check(play["cutsceneFiles"] == [f"data/story/cutscenes/{clip}.json"]
               and tail["cutscenes"] == [dict(define=key, id=clip)]
               and all([(v["instruction"], v["cutsceneId"]) for v in src["cutscenes"]] == [(key, clip)]
                       for src in (ctx["story"], ctx["definition"])))
    else:
        _check(tail["role"] in ("talk", "continuation") and not tail["isCutscene"] and not tail["cutscenes"])
        if tail["hasFade"]:
            _staged_reply(ctx, group, dialogue, head, tail)
        else:
            _check(head["speakers"] == tail["speakers"])
            _dialogue(dialogue, tail, name)
    _reply(end, [])
    return tail["hasFade"]


def _binding(ctx, step, following, legacy):
    dispatch, seq = ctx["dispatch"], step["seq"]
    steps, links = ctx["definition"]["steps"], dispatch["interactions"]
    _check(dispatch["sequences"] == [s["seq"] for s in steps] and steps[seq] is step
           and steps[seq-1]["seq"] == seq-1 and steps[seq-1]["type"] in ("accept", "talk", "interact-eobj")
           and steps[seq+1]["seq"] == following and steps[seq+1]["type"] in ("talk", "report", "interact-eobj")
           and not any(n["sequence"] == seq for n in dispatch["noScene"])
           and not dispatch.get("override") and not dispatch.get("previousBuildDisagreements"))
    group = [v for v in links if v["sequence"] == seq]
    entry = _one(v for v in group if v["completesStep"])
    binding = _one(v for v in step["interactions"] if v["completesStep"])
    actor, head = entry["actor"], entry["headScene"]
    scenes = [head, head+1]
    _check(group[0] is entry and entry["stepType"] == "deliver-item"
           and [v["actor"]["id"] for v in group] == [v["actorId"] for v in step["interactions"]]
           and [v["actor"]["define"] for v in group] == [v["actorDefine"] for v in step["interactions"]]
           and not any(v.get("startsQuestBattle") for v in [*group, *step["interactions"]])
           and [v["scene"] for v in entry["scenes"]] == scenes
           and binding["actorId"] == actor["id"] and binding["actorDefine"] == actor["define"]
           and binding["actorName"] == actor["name"]
           and binding["confidence"] == entry["confidence"] in ("join", "order-exact")
           and not binding.get("isAcceptConflict") and binding["playPlan"] == entry["playPlan"])
    if legacy:
        _check(binding["actorKind"] == "npc")
    else:
        _check(binding["pinned"] is True and binding["listenerKind"] == "npc"
               and binding["scenes"] == scenes
               and binding["sceneRoles"] == [v["role"] for v in entry["scenes"]]
               and step["scenes"][:2] == [dict(scene=v["scene"], role=v["role"]) for v in entry["scenes"]])
    for src in (entry, binding):
        _check(src["trigger"] == "talk" and src["completesStep"] is True and src["headScene"] == head
               and src["handsOverItems"] is True and not src["startsQuestBattle"]
               and src["hasCutscene"] is src["needsFadeOrZoneMove"] is False
               and (src.get("nextSequenceOnComplete", following) if legacy
                    else src["nextSequenceOnComplete"]) == following)
        first, second = src["playPlan"]
        gate = second["when"]
        _check(first == dict(scene=head, playAfter=None, when=None)
               and set(second) == {"scene", "playAfter", "when"}
               and second["scene"] == head+1 and second["playAfter"] == head
               and set(gate) <= {"returnIndex", "op", "value", "meaning"} and gate["op"] == "=="
               and type(gate["returnIndex"]) is type(gate["value"]) is int
               and gate["returnIndex"] == 0 and gate["value"] == 1)
    # A second transaction or reused scene is ambiguous even on an ambient NPC.
    for pool, witness in ((links, entry), ([v for s in steps for v in s["interactions"]], binding)):
        _check(_one(v for v in pool if v.get("tradeItems") or v.get("handsOverItems")) is witness
               and [p["scene"] for v in pool for p in v["playPlan"] if p["scene"] in scenes] == scenes)
    _check([x["scene"] for v in links for x in v["scenes"] if x["scene"] in scenes] == scenes)
    for adjacent in (steps[seq-1], steps[seq+1]):
        bound = _one(v for v in adjacent["interactions"] if v["completesStep"])
        link = _one(v for v in links if v["sequence"] == adjacent["seq"] and v["completesStep"])
        _check(link["actor"]["id"] == bound["actorId"] and link["playPlan"] == bound["playPlan"]
               and link["headScene"] == bound["headScene"] == link["playPlan"][0]["scene"]
               and all((p["scene"] < head if adjacent["seq"] < seq else p["scene"] > head+1)
                       for p in link["playPlan"]))
    return group, entry, binding, scenes


def _movie_delivery(ctx, step, following, target):
    """Two named listeners exchange roles around one movie, flanked by identical empty slots."""
    from msq_steps import _verify_hook
    raw, dispatch, story = ctx["raw"], ctx["dispatch"], ctx["story"]
    seq = step["seq"]
    links = dispatch["interactions"]
    entry = _one(v for v in links if v["sequence"] == seq)
    binding = _one(step["interactions"])
    n = entry["headScene"]
    prev, report = (_one(v for v in links if v["sequence"] == x and v["completesStep"])
                    for x in (seq-1, following))
    cross = dispatch["e28"]["crossCheck"]
    _check(following == 255 and dispatch["sequences"] == [s["seq"] for s in ctx["definition"]["steps"]]
           and prev["actor"]["id"] == report["actor"]["id"] == story["target"]["id"]
           and prev["confidence"] == "join" and report["confidence"] == "structure"
           and all("join:speaker-name" in v["basis"] for v in (prev, report))
           and cross["readable"] and not cross["conflicts"] and not dispatch["override"]
           and not dispatch["previousBuildDisagreements"] and cross["violations"] == [
               dict(scene=report["headScene"], sequence=following, actorDefine=report["actor"]["define"],
                    confidence="structure")])
    data = {v["scene"]: v["steps"] for v in raw["scenes"]}
    sheet = story["objectives"]
    listeners = _one(v["listeners"] for v in sheet["sequences"] if v["seq"] == seq)
    after = _one(v["listeners"] for v in sheet["sequences"] if v["seq"] == following)
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    ids = [v["id"] for v in listeners]
    end = report["headScene"]
    _check(len(ids) == len(set(ids)) > 2 and ids[:2] == [target[0], report["actor"]["id"]]
           and _one(step["counters"])["max"] == 0 and _one(step["counters"])["var"] == "UI8AL"
           and listeners[0]["todoIndex"] == _one(step["todos"])["index"] and listeners[0]["uint8A"] == 1
           and listeners[0]["name"] == raw["defines"][names[0]]["name"] == _one(step["targetEnpc"])["name"]
           and [raw["defines"][k["actorDefine"]]["value"] for k in cross["listenerOrder"]
                if k["sequence"] == following] == [v["id"] for v in after]
           and [raw["defines"][k]["value"] for k in names] == ids
           and [v["id"] for v in after] == [ids[1], ids[0], *ids[2:]]
           and all(rows[0]["role"] == "target" and all(v["role"] == "present" and v["todoIndex"] == 255
                   for v in rows[1:]) and not any(v["name"] for v in rows[2:]) for rows in (listeners, after))
           and end == n + len(ids) + 1 and entry["actor"]["id"] == binding["actorId"] == ids[-1]
           and entry["actor"]["define"] == binding["actorDefine"] == names[-1]
           and _one(v for v in dispatch["noScene"] if v["sequence"] == seq and
                    v["actor"]["id"] == target[0])["actor"]["define"] == names[0])
    _verify_hook(raw, seq, names)
    _announce(raw, seq, names)
    _counter(raw, sheet, _one(v for v in sheet["todos"] if v["completesSeq"] == seq))
    # The three runs of unnamed listeners must account for every empty handler.
    gaps = [i for start in (n-len(ids)+2, n+3, end+2) for i in range(start, start+len(ids)-2)]
    _check(dispatch["unusedScenes"] == [dict(scene=i, role="empty-handler") for i in gaps]
           and all(data[i] == [dict(kind="return", method="return", args=[], i=0)] for i in gaps))
    def voice(i):
        lines = [v for v in data[i] if v["method"] == "Talk" and v["actor"] == "target"]
        _check(lines and all(v["text"] for v in lines))
        return _one({v["speakerKey"] for v in lines})
    _check(voice(prev["headScene"]) == voice(n+2) == voice(end) != voice(n) == voice(end+1)
           and target[0] != report["actor"]["id"] and not binding["pinned"])
    for i in (n, n+1, n+2, end+1):
        v = _one(v for v in links if any(s["scene"] == i for s in v["scenes"]))
        link = _one(v for s in ctx["definition"]["steps"] for v in s["interactions"] if i in v["scenes"])
        _check(not link["pinned"] and link["actorId"] == v["actor"]["id"] and
               v["actor"]["condition"] == [0, 0] and link["scenes"] == [i] and
               link["sceneRoles"] == [_one(v["scenes"])["role"]] and
               all(a["confidence"] == "order-dp" and not a["completesStep"] and a["headScene"] == i
                   and a["trigger"] == "talk" and not a.get("isAcceptConflict") and not a["startsQuestBattle"]
                   and not a["needsFadeOrZoneMove"] and a["handsOverItems"] is (i == n)
                   and a["playPlan"] == [dict(scene=i, playAfter=None, when=None)] for a in (link, v)))
    film = _one(v for v in links if v["headScene"] == n+1)
    _check(film["actor"]["id"] == target[0] and film["actor"]["define"] == names[0]
           and film["sequence"] == following and not film["basis"] and not film["needsFadeOrZoneMove"]
           and entry["handsOverItems"] and entry["basis"] == ["order:trade-by-step-type"]
           and _one(v for v in links if v["handsOverItems"]) is entry)
    item = _item(ctx, step, following, entry, binding, False, names[0])
    _script(ctx, dict(entry, actor=film["actor"]), (), _one(film["scenes"]))
    site = validate_site(ctx, "npc", *target, [n, n+1])
    _check(site["clips"] == [n+1] and not site["fade"])
    return dict(seq=seq, op="deliver", sites=[dict(site, eventItem=item)], block="")


def _counted(ctx, step, following):
    """One UI8AL objective with a separate one-unit hand-over per distinct recipient."""
    raw, sheet, dispatch = ctx["raw"], ctx["story"]["objectives"], ctx["dispatch"]
    seq = step["seq"]
    todo = _one(v for v in sheet["todos"] if v["completesSeq"] == seq)
    local, counter = _one(step["todos"]), _one(step["counters"])
    count = todo["qty"]
    hint = todo["levelDetails"][0]
    zone = hint["territoryId"]
    _check(type(count) is int and count == local["qty"] == len(step["targetEnpc"]) == 3
           and local["index"] == counter["todoIndex"] == todo["index"] and not step["targetEobj"]
           and todo["countableNum"] == 255 and not todo["standingBy"] and local["text"] == todo["text"]
           and counter["var"] == "UI8AL" and counter["max"] == count
           and todo["levels"] == [hint["levelId"]]*count and todo["levelDetails"] == [hint]*count
           and hint["levelType"] == 51 and hint["object"] == 0 and len(step["areaRows"]) == count
           and all(v["levelRow"] == hint["levelId"] and all(v[k] == hint[k] for k in
                   ("position", "territoryId", "radius", "levelType")) for v in step["areaRows"]))
    _counter(raw, sheet, todo, count)
    group = [v for v in dispatch["interactions"] if v["sequence"] == seq]
    names = [v["actor"]["define"] for v in group]
    listeners = _one(v["listeners"] for v in sheet["sequences"] if v["seq"] == seq)
    cross = dispatch["e28"]["crossCheck"]
    entries = group[:count]
    heads = [v["headScene"] for v in entries]
    paired = [i for n in heads for i in (n, n+1)]
    _check([v["scene"] for t in dispatch["interactions"] for v in t["scenes"]
            if v["scene"] in paired] == paired and all(
            [p["scene"] for t in pool for p in t["playPlan"] if p["scene"] in paired] == paired
            for pool in (dispatch["interactions"], [v for s in ctx["definition"]["steps"] for v in s["interactions"]])))
    _check(cross["readable"] and not cross.get("conflicts") and not cross["violations"]
           and dispatch["sequences"] == [s["seq"] for s in ctx["definition"]["steps"]]
           and not any(v["sequence"] == seq for v in dispatch["noScene"])
           and not dispatch["override"] and not dispatch["previousBuildDisagreements"]
           and names == [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
           and len(names) == len(set(names)) == len(listeners)
           and [v["actor"]["id"] for v in group] == [v["id"] for v in listeners]
           and all(v["role"] == "present" and v["todoIndex"] == 255 for v in listeners[count:])
           and [v for v in dispatch["interactions"] if v["handsOverItems"]] == entries
           and heads == list(range(heads[0], heads[0]+3*count, 3)))
    # Announcements stop at the shared cap. Per-recipient replay protection is server-side.
    for hook in ("IsAcceptEvent", "IsAnnounce"):
        prefix = _branch(_SEQ, seq)
        ops = [v for v in raw["hooks"][hook]["steps"] if v.get("condition", "").startswith(prefix)]
        for i, name in enumerate(names):
            guard = prefix + " and p3 == " + name
            if hook == "IsAnnounce" and i < count:
                _reply(ops.pop(0), [False], guard + f" and {count} <= p1:GetQuestUI8AL(p0:GetQuestId())")
            _reply(ops.pop(0), [hook == "IsAcceptEvent" or i < count], guard)
            prefix += f" and not (p3 == {name})"
        _check(not ops)
    item = _item(ctx, step, following, entries[0], step["interactions"][0], False, names[:count], entries)
    table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
    sites = []
    for entry, binding, listener, actor, dest in zip(entries, step["interactions"][:count],
            listeners[:count], step["targetEnpc"], todo["targets"], strict=True):
        a, n = entry["actor"], entry["headScene"]
        row = _one(v for v in table["npcs"] if v["enpcBaseId"] == a["id"])
        _check(a["id"] == actor["enpcBaseId"] == dest["id"] == raw["defines"][a["define"]]["value"]
               == binding["actorId"] and a["name"] == actor["name"] == dest["name"] == row["name"]
               and actor["role"] == dest["role"] == listener["role"] == "area-target"
               and listener["todoIndex"] == actor["todoIndex"] == todo["index"] and listener["uint8A"] == 1
               and row["instanceId"] == actor["levelRow"] and actor["territoryId"] == zone
               and math.dist(row["position"], hint["position"]) < hint["radius"]
               and _one(v for v in row["handlers"] if v["kind"] == "Quest" and
                        v["questId"] == v["handlerId"] == ctx["id"])["role"] == "involved")
        _check(binding["pinned"] and binding["actorDefine"] == a["define"] and a["condition"] == [0, 0]
               and entry["headScene"] == binding["headScene"] and entry["stepType"] == "deliver-item"
               and binding["sceneRoles"] == [v["role"] for v in entry["scenes"]]
               and binding["scenes"] == [v["scene"] for v in entry["scenes"]] == [n, n+1]
               and entry["playPlan"] == binding["playPlan"] and all(
                   v["trigger"] == "talk" and v["confidence"] == "order-exact" and v["handsOverItems"]
                   and v["tradeItems"] == entries[0]["tradeItems"] and not v["completesStep"]
                   and not v["startsQuestBattle"] and not v["hasCutscene"] and not v["needsFadeOrZoneMove"]
                   and v["nextSequenceOnComplete"] is None and not v.get("isAcceptConflict")
                   for v in (entry, binding)))
        first, second = entry["playPlan"]
        when = second["when"]
        _check(first == dict(scene=n, playAfter=None, when=None) and second["playAfter"] == n
               and second["scene"] == n+1 and type(when["value"]) is type(when["returnIndex"]) is int
               and (when["returnIndex"], when["op"], when["value"]) == (0, "==", 1))
        repeat = _one(v["steps"] for v in raw["scenes"] if v["scene"] == n+2)
        _check(dict(scene=n+2, role="talk") in dispatch["unusedScenes"] and
               {v["speakerKey"] for v in repeat if v["method"] == "Talk"} == set(entry["scenes"][0]["speakers"])
               and all(v["method"] in _LOCAL.get(v["kind"], ()) and not v.get("condition") for v in repeat[:-1]))
        _reply(repeat[-1], [])
        _check(not _script(ctx, entry, group, trades=heads))
        site = validate_site(ctx, "npc", a["id"], row["instanceId"], zone, actor["position"], [n, n+1])
        _check(not site["fade"] and not site["clips"])
        sites.append(dict(site, eventItem=item))
    _check(len({v["actor"] for v in sites}) == len({v["instance"] for v in sites}) == count)
    return dict(seq=seq, op="deliver", counter="UI8AL", sites=sites, block="")


def _compile(ctx, step, following):
    from msq_steps import _qualification, _target
    seq, d = step["seq"], ctx["definition"]
    legacy = d["schema"] == "e28-xdef-hw-2-quest/1"
    _check(0 < seq < following <= 255 and step["type"] == "deliver-item"
           and step["kinds"] == (["deliver-item", "talk"] if legacy else ["talk"])
           and not any(step.get(k) for k in ("alsoTypes", "kills", "eventRanges",
               "followAreas", "attunes", "emotes", "eventActionId", "actionIds", "emoteIds",
               "tradeItems", "questBattleId", "eventItem", "dutyClearCfcId", "special"))
           and not ctx["story"]["content"]["questBattles"] and not ctx["dispatch"]["questBattleIds"])
    _qualification(ctx, seq)
    if step.get("areaRows"):
        _check(not legacy and following == 255)
        return _counted(ctx, step, following)
    target = _target(ctx, step, "npc")
    if not legacy and not any(v["completesStep"] for v in step["interactions"]):
        return _movie_delivery(ctx, step, following, target)
    group, entry, binding, scenes = _binding(ctx, step, following, legacy)
    _listener(ctx, step, group, target, legacy)
    item = _item(ctx, step, following, entry, binding, legacy)
    fade = _script(ctx, entry, group)
    site = validate_site(ctx, "npc", *target, scenes)
    _check(site["scenes"] == scenes and not site["clips"] and site["fade"] is fade)
    return dict(seq=seq, op="deliver", sites=[dict(site, eventItem=item)], block="")


def resolve(ctx, step, following):
    try:
        return _compile(ctx, step, following)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError):
        return None
