"""A single event-item trade at FINISH. Preserve the reward's own return and cancellation."""
import json
import math

from msq_delivery import _branch, _check, _dialogue, _one, _reply, _EMPTY, _LOOP, _MODE, _SEQ
from msq_single_contact import _announce
from msq_sites import _calls, _finish_actor, _location, _script, _source, _zone_file, validate_site

# Receiver, EventItem, first trade scene, sequence in which the item is found, speaker.
# The item count becomes one only AFTER the acquisition step, never on entering it.
_REVIEWED = {
    68174: (1023638, 2002334, 5, 1, "BURLYPRIVATE02638"),
    68491: (1020848, 2002393, 10, 2, "ANGRYCOEURL"),
    68833: (1029001, 2002452, 34, 5, "TESLEEN"),
    68855: (1027690, 2002578, 15, 1, "SETO"),
}


def _hooks(ctx, number, acquisition, receiver):
    raw, d, dispatch = ctx["raw"], ctx["definition"], ctx["dispatch"]
    hooks, items = raw["hooks"], d["items"]
    event, info, trade = (hooks[k] for k in ("GetEventItems", "getNpcTradeItemInfo", "GetNpcTradeItems"))
    end = len(d["steps"]) - 1
    window = [*range(acquisition, end), 255]
    variables = [dict(sequence=s, items=[dict(define="ITEM0", eventItemId=number, var="UI8BH")],
                      label="client-lua-static") for s in window]
    _check((event["params"], info["params"], trade["params"]) == (2, 4, 3)
           and items["eventItemVars"] == dispatch["eventItemVars"] == variables)
    for seq, op in zip(window, event["steps"][:-1], strict=True):
        _reply(op, [{"define": "ITEM0"}, {"expr": "p1:GetQuestUI8BH(p0:GetQuestId())"}, False],
               _branch(_SEQ, end if seq == 255 else seq, finish=seq == 255))
    _reply(event["steps"][-1], [])
    item, empty = info["steps"]
    _reply(item, [{"expr": "{1={1=ITEM0, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]"}],
           _branch("p2", end, finish=True) + " and p3 == " + receiver)
    _reply(empty, [])
    first, second, result, empty = trade["steps"]
    for i, op in enumerate((first, second)):
        _check(op["method"] == "getNpcTradeItemInfo" and op["actor"] == "p0" and type(op["id"]) is int and op["id"] == i
               and op["args"] == [_LOOP, {"param": 1}, {"param": 2}]
               and op["condition"] == _branch("p1", end, finish=True) + " and p2 == " + receiver
               + " and for loop" * (i + 1))
    _reply(result, [{"expr": "{1=ret#1[?loop-var]}"}])
    _reply(empty, [])
    return window[1]


def _listener(ctx, seq, *, area=False):
    from msq_steps import _objective_listeners, _verify_hook
    raw, dispatch = ctx["raw"], ctx["dispatch"]
    group = [v for v in dispatch["interactions"] if v["sequence"] == seq]
    listeners = _objective_listeners(ctx, seq, group[0], area=area)
    order = dispatch["e28"]["crossCheck"]["listenerOrder"]
    names = [v["actor"]["define"] for v in group]
    _check(names == [v["actorDefine"] for v in order if v["sequence"] == seq]
           and len(set(names)) == len(names) and _one(_source(ctx, seq)["counters"])["max"] == 0)
    for v, row in zip(group, listeners, strict=True):
        actor = v["actor"]
        _check(row["id"] == actor["id"] == raw["defines"][actor["define"]]["value"]
               and actor["condition"] == [0, 0])
    if seq != 255:
        _verify_hook(raw, seq, names)
        _announce(raw, seq, names)
        return group
    # IsAcceptEvent can omit a single-listener step. Use its actual ordered branches.
    prior = list(dict.fromkeys(v["sequence"] for v in order if v["sequence"] != 255))
    prefix = [f"not ({_SEQ} == SEQ_{n})" for n in prior] + [f"{_SEQ} == SEQ_FINISH"]
    for method in ("IsAcceptEvent", "IsAnnounce"):
        calls = raw["hooks"][method]["steps"]
        final = [v for v in calls if "SEQ_FINISH" in v.get("condition", "")]
        _check(calls[-len(final)-2:-2] == final)
        for i, (op, name) in enumerate(zip(final, names, strict=True)):
            condition = prefix + [f"not (p3 == {k})" for k in names[:i]] + ["p3 == " + name]
            _reply(op, [i == 0 or method == "IsAcceptEvent"], " and ".join(condition))
        _reply(calls[-2], [False])
        _reply(calls[-1], [])
    return group


def _transaction(ctx, script, n, voice, entry):
    raw, name = ctx["raw"], entry["actor"]["name"]
    for method, scene in (("getNpcTradeItemInfo", n), ("SetNpcTradeItem", n), ("NpcTrade", n),
                          ("QuestReward", n+1), ("QuestCompleted", n+1), ("CancelNpcTrade", n+1)):
        _check(_calls(script, method)[0] == scene)
    calls = script[n]
    j = _one(i for i, v in enumerate(calls) if v["method"] == "getNpcTradeItemInfo")
    info, unpack, setup, trade, *actions, success, cancel = calls[j:]
    start, result = info["id"], trade["id"]
    direct = ctx["id"] != 68855
    head = entry["scenes"][0] if direct else dict(speakers=[voice], talkLines=2)
    _dialogue(calls[:j], head, name)
    _check(head["speakers"] == [voice] and raw["defines"][_MODE["define"]] == _MODE
           and type(start) is type(unpack["id"]) is type(result) is int and 0 <= start < unpack["id"] < result
           and all(sum(v.get("id") == k for v in calls) == 1 for k in (start, unpack["id"], result))
           and all(v["condition"] == "for loop" for v in (info, unpack, setup))
           and info["actor"] == setup["actor"] == trade["actor"] == "quest"
           and info["args"] == [_LOOP, {"expr": _SEQ}, {"expr": "p2:GetBaseId()"}]
           and unpack["method"] == "unpack" and unpack["args"] == [{"result": start}]
           and setup["method"] == "SetNpcTradeItem" and setup["args"] == [_LOOP, {"expr": f"unpack(ret#{start})"}]
           and trade["method"] == "NpcTrade" and not trade.get("condition")
           and trade["args"] == [_MODE, None, None, 1] and type(trade["args"][-1]) is int)
    ok = f"ret#{result} == 1"
    _check(all(v["condition"] == ok and v["method"] in ("PlayActionTimeline", "CancelActionTimeline", "Wait")
               for v in actions))
    _reply(success, [{"result": result}], ok)
    _reply(cancel, [])
    if direct:
        _check(head["returns"] == [dict(cond=ok, args=json.dumps(success["args"])), _EMPTY])

    calls = script[n+1]
    j = _one(i for i, v in enumerate(calls) if v["method"] == "QuestReward")
    reward, done, *pause, undo, selection, empty = calls[j:]
    tail = entry["scenes"][-1]
    if direct:
        _dialogue(calls[:j], tail, name)
        _check(tail["speakers"] == [voice] and not tail["isCutscene"])
    else:
        _check([v["method"] for v in calls[:j]] == [
            "BeginCutScene", "PlayCutScene", "DisableSceneSkip", "FadeOut", "PlayBGM",
            "EnableSceneSkip", "EndCutScene", "DisableSceneSkip", "FadeIn", "WaitForFade", "EnableSceneSkip"]
            and all(v["actor"] == "quest" and not v.get("condition") for v in calls[:j])
            and calls[1]["cutsceneIds"] == [1996] and tail["isCutscene"]
            and tail["cutscenes"] == [dict(define="CUTSCENE0", id=1996)])
    result = reward["id"]
    cond = f"ret#{result}"
    if ctx["id"] == 68174:
        # Only this NPC walks away on confirmed completion. The player stays in place.
        _check([v["method"] for v in pause] == [
            "CancelActionTimeline", "LookAt", "TurnTo", "WaitForTurn", "WalkOut", "Wait",
            "Transparency", "WaitForTransparency"] and pause[4]["args"] == [0, 6, {"define": "MOVE_WALK"}]
            and all(v["actor"] == ("quest" if v["method"] == "Wait" else "target") for v in pause))
    else:
        _check(all(v["method"] == "Wait" and v["actor"] == "quest" for v in pause))
    _check(type(result) is int and sum(v.get("id") == result for v in calls) == 1
           and reward["actor"] == done["actor"] == undo["actor"] == "quest"
           and reward["args"] == [{"param": 2}, {"param": 1}] and not reward.get("condition")
           and done["method"] == "QuestCompleted" and done["condition"] == cond and done["args"] == []
           and all(v["condition"] == cond for v in pause)
           and undo["method"] == "CancelNpcTrade" and undo["condition"] == f"not ({cond})" and undo["args"] == [])
    _reply(selection, [{"result": result}, {"expr": cond + "[1]"}])
    _reply(empty, [])
    _check(tail["returns"] == [dict(cond=None, args=json.dumps(selection["args"])), _EMPTY])


def _report(ctx, script):
    from msq_steps import _target
    actor, number, n, acquisition, voice = _REVIEWED[ctx["id"]]
    raw, dispatch, story = ctx["raw"], ctx["dispatch"], ctx["story"]
    step, items = _source(ctx, 255), ctx["definition"]["items"]
    target = _target(ctx, step, "npc")
    group = _listener(ctx, 255)
    receiver = _finish_actor(ctx, actor)
    entry = _one(v for v in group if v["completesStep"])
    binding = _one(v for v in step["interactions"] if v["completesStep"])
    _check(step["type"] == "report" and step["kinds"] == ["talk"] and not step["alsoTypes"]
           and not any(step.get(k) for k in ("kills", "targetEobj", "areaRows", "emotes", "questBattleId"))
           and entry is group[0] and actor == target[0] == binding["actorId"] == story["target"]["id"]
           and receiver == binding["actorDefine"] == entry["actor"]["define"]
           and binding["actorName"] == entry["actor"]["name"] == story["target"]["name"]
           and binding["pinned"] is True and entry["stepType"] == "report"
           and entry["actor"]["listenerKind"] == "npc" and "structure:reward" in entry["basis"])
    item = _one(story["itemsUsed"])
    name = item["name"]
    expected = dict(define="ITEM0", eventItemId=number, name=name)
    local = _one(step["todos"])
    todo = _one(t for t in story["objectives"]["todos"] if t["completesSeq"] == 255)
    _check(todo["countableNum"] == 255 and not todo["standingBy"] and todo["text"] == local["text"]
           and todo["levelDetails"] == [story["target"]["placement"]])
    guard = _branch("p2", todo["index"], prefix="")
    _reply(raw["hooks"]["IsTodoChecked"]["steps"][-2], [False], guard)
    _reply(raw["hooks"]["GetTodoArgs"]["steps"][-2], [{"expr": "p1:GetQuestUI8AL(p0:GetQuestId())"}, 0], guard)
    _check(name and item == dict(instruction="ITEM0", eventItemId=number, name=name)
           and all(_one(items["eventItems"])[k] == v for k, v in item.items())
           and raw["defines"]["ITEM0"] == dict(define="ITEM0", value=number)
           and _one(v["value"] for v in story["questParams"] if v["instruction"] == "ITEM0") == number
           and items["tradeScenes"] == [n] and
           (local["textMacros"] == [dict(sheet="EventItem", id=number, name=name, raw=[number, 0])]
            or local["textMacros"] == [] and name in local["text"]))
    held = _hooks(ctx, number, acquisition, receiver)
    # A movie on the reward can leave the immediately preceding trade unassigned.
    # In that case the raw trade hooks, orphan role and matching speaker must all agree.
    orphan = ctx["id"] == 68855
    order = [n+1] if orphan else [n, n+1]
    roles = ["reward"] if orphan else ["item-hand-over", "reward"]
    _check([v["scene"] for v in dispatch["unusedScenes"] if v["role"] == "item-hand-over"] ==
           ([n] if orphan else []) and items["trade"] == ([] if orphan else [
               dict(sequence=255, actorDefine=receiver, scenes=[n], items=[expected])]))
    _check(binding["scenes"] == [v["scene"] for v in entry["scenes"]] == order
           and binding["sceneRoles"] == [v["role"] for v in entry["scenes"]] == roles
           and entry["scenes"][-1]["reward"] and entry["scenes"][-1]["completed"]
           and not entry["scenes"][-1]["handsOverItems"]
           and (orphan or entry["scenes"][0]["handsOverItems"] is True)
           and entry["playPlan"] == binding["playPlan"]
           and entry["playPlan"][0] == dict(scene=order[0], playAfter=None, when=None)
           and [v["scene"] for v in entry["playPlan"]] == order)
    if not orphan:
        gate = entry["playPlan"][1]
        when = gate["when"]
        _check(gate["playAfter"] == n and when["op"] == "==" and when["returnIndex"] == 0
               and when["value"] == 1 and type(when["returnIndex"]) is type(when["value"]) is int)
    for src in (entry, binding):
        _check(src["trigger"] == "talk" and src["confidence"] == "structure" and src["headScene"] == order[0]
               and src["nextSequenceOnComplete"] is None and src["hasCutscene"] is orphan
               and src["handsOverItems"] is (not orphan) and src["tradeItems"] == ([] if orphan else [expected])
               and not src.get("isAcceptConflict") and not src["startsQuestBattle"] and not src["needsFadeOrZoneMove"])
    for pool, witness in ((dispatch["interactions"], entry),
                          ([v for s in ctx["definition"]["steps"] for v in s["interactions"]], binding)):
        _check([v for v in pool if v["handsOverItems"] or v["tradeItems"]] == ([] if orphan else [witness])
               and [p["scene"] for v in pool for p in v["playPlan"] if p["scene"] in (n, n+1)] == order)
    _check([p["scene"] for v in dispatch["interactions"] for p in v["scenes"] if p["scene"] in (n, n+1)] == order)
    _transaction(ctx, script, n, voice, entry)
    site = _location(ctx, False, [n, n+1])
    _check(site == validate_site(ctx, "npc", *target, [n, n+1]) and not site["fade"]
           and site["clips"] == ([n+1] if orphan else []))
    return dict(seq=255, op="complete", block="", sites=[dict(site, eventItem=number, heldFrom=held, rewardScene=n+1)])


def _area_target(ctx, obj, step):
    todo = _one(t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == 1)
    hint, local = _one(todo["levelDetails"]), _one(step["areaRows"])
    zone, actor = hint["territoryId"], obj["eobjId"]
    table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
    row = _one(v for v in table["eobjs"] if v["eobjBaseId"] == actor)
    _check(todo["qty"] == 1 and _one(todo["targets"])["id"] == actor and hint["object"] == 0
           and hint["levelType"] == local["levelType"] == 51 and hint["levelId"] == local["levelRow"]
           and local["position"] == hint["position"] and local["territoryId"] == zone == table["territory"]
           and row["layer"] == "QST_" + ctx["story"]["nativeId"].split("_")[0]
           and row["evidence"]["position"] == "client-layout" and row["name"] == obj["name"]
           and math.dist(row["position"], hint["position"]) < hint["radius"] == local["radius"])
    return actor, row["instanceId"], zone, row["position"]


def _collection(ctx, stages, script):
    from msq_steps import _target
    seq, n = {68174: (1, 3), 68491: (2, 5), 68855: (1, 9)}[ctx["id"]]
    step = _source(ctx, seq)
    group = _listener(ctx, seq, area=seq == 1)
    item = _one(ctx["story"]["itemsUsed"])
    obj = _one(step["targetEobj"])
    _check(step["type"] == "interact-eobj" and step["kinds"] == ["interact-eobj"] and not step["alsoTypes"]
           and obj["name"] == item["name"] == group[0]["actor"]["name"] and obj["eobjId"] == group[0]["actor"]["id"]
           and _one(step["todos"])["qty"] == 1 and not step["targetEnpc"] and not step["kills"]
           and all(v["trigger"] == "interact-eobj" and not v["handsOverItems"] and not v["startsQuestBattle"]
                   for v in group if v["actor"]["listenerKind"] == "eobj"))
    empty = [dict(kind="return", method="return", args=[], i=0)]
    pickup = _one(v for v in step["interactions"] if v["actorId"] == obj["eobjId"])
    _check(pickup["actorDefine"] == group[0]["actor"]["define"] and
           pickup["playPlan"] == group[0]["playPlan"] == [dict(scene=group[0]["headScene"], playAfter=None, when=None)]
           and pickup["scenes"] == [group[0]["headScene"]] and pickup["completesStep"] is (seq == 2))
    if seq == 1:
        target = _area_target(ctx, obj, step)
    if ctx["id"] == 68174:
        _check(target[:3] == (2008813, 6958437, 635) and script[2] == script[3] == empty
               and stages[seq] == dict(seq=1, op="blocked", block="special-objective", sites=[])
               and [(v["headScene"], v["confidence"]) for v in group] == [(3, "order-dp"), (4, "join")]
               and all(not v["completesStep"] for v in group) and group[1]["actor"]["id"] == 1023638
               and group[1]["scenes"][0]["speakers"] == ["BURLYPRIVATE02638"]
               and ctx["dispatch"]["unusedScenes"] == [dict(scene=2, role="empty-handler")])
    elif ctx["id"] == 68855:
        # Two identical rejection lines for the two lookalikes. Only the actual
        # medal announces progress. Its silent pickup is the remaining handler.
        old = _one(stages[seq]["sites"])
        _check(target[:3] == (2009837, 7929745, 816) and stages[seq]["op"] == "interact" and not stages[seq]["block"]
               and ctx["dispatch"]["e28"]["crossCheck"]["isAcceptPins"] == 0
               and old == validate_site(ctx, "eobj", *target, [8])
               and [(v["actor"]["id"], v["headScene"]) for v in group[:3]] ==
                   [(2009837, 8), (2009838, 9), (2009839, 10)]
               and group[1]["actor"]["name"] == group[2]["actor"]["name"] != obj["name"]
               and all(v["confidence"] == "order-exact" and not v["basis"] and not v["completesStep"]
                       for v in group[:3]) and script[8] == script[10] and script[9] == empty)
        line, ret = script[8]
        _check(line["method"] == "SystemTalk" and line["textKey"] == "TEXT_LUCKMB118_03319_SYSTEM_000_040"
               and line["text"] == "不是要找的勳章……" and not line.get("condition") and [ret] == [dict(empty[0], i=1)])
    else:
        target = _target(ctx, step, "eobj")
        _check(target[:3] == (2008680, 7018278, 620)
               and stages[seq] == dict(seq=2, op="blocked", block="scene-role", sites=[])
               and _one(v for v in group if v["completesStep"]) is group[0]
               and group[0]["nextSequenceOnComplete"] == 255 and group[0]["headScene"] == 5
               and group[0]["actor"]["define"] == "EOBJECT1" and group[1]["headScene"] == 6
               and group[2]["confidence"] == "join" and group[2]["headScene"] == 8
               and script[5] == script[6] == script[7] == empty)
    site = validate_site(ctx, "eobj", *target, [n])
    stages[seq] = dict(seq=seq, op="interact", sites=[site], block="")


def _purchase(ctx, stages, script):
    from msq_steps import _target
    # The fruit is given at 23. The next two contacts are the same NPC,
    # first going up to the tower, then talking again after the film.
    _check(any(v.get("textKey") == "TEXT_LUCKMA307_03297_RHONRON_000_093"
               and v["method"] == "Talk" and v["actor"] == "target" and not v.get("condition")
               and "油桃就送你了" in v["text"] for v in script[23]))
    for seq, n, base in ((5, 23, 1027873), (6, 29, 1029007), (7, 33, 1029007)):
        target = _target(ctx, _source(ctx, seq), "npc")
        _check(target[0] == base and stages[seq]["op"] == "talk"
               and stages[seq]["sites"] == [validate_site(ctx, "npc", *target, [n])])
    group = _listener(ctx, 6)
    _check([(v["headScene"], v["completesStep"]) for v in group] == [(29, True), (31, False), (32, False)]
           and group[0]["confidence"] == "join" and group[0]["nextSequenceOnComplete"] == 7
           and dict(scene=30, role="cutscene") in ctx["dispatch"]["unusedScenes"]
           and not any(p["scene"] == 30 for v in ctx["dispatch"]["interactions"] for p in v["scenes"] + v["playPlan"])
           and [v["method"] for v in script[30]] == ["BeginCutScene", "PlayCutScene", "EndCutScene", "return"]
           and all(not v.get("condition") for v in script[30]) and script[30][1]["cutsceneIds"] == [1972]
           and script[30][1]["cutsceneFiles"] == ["data/story/cutscenes/1972.json"])
    _reply(script[30][-1], [])
    site = validate_site(ctx, "npc", *_target(ctx, _source(ctx, 6), "npc"), [29, 30])
    stages[6] = dict(stages[6], sites=[site])


def _compile(ctx, original):
    stages = list(original)
    d, dispatch, raw = ctx["definition"], ctx["dispatch"], ctx["raw"]
    stats, cross = raw["decode"]["stats"], dispatch["e28"]["crossCheck"]
    _check([v["seq"] for v in stages] == [v["seq"] for v in d["steps"]] == dispatch["sequences"]
           == [*range(len(stages)-1), 255] and stages[0]["op"] == "accept"
           and stages[-1] == dict(seq=255, op="blocked", sites=[], block="site-report-handover")
           and stats["instructions"] == stats["visited"] and stats["conds_complex"] == 0
           and cross["readable"] and cross["orderConsistent"] and not cross["violations"]
           and not cross.get("conflicts") and not dispatch["noScene"] and not dispatch.get("override")
           and not dispatch["previousBuildDisagreements"] and not dispatch["questBattleIds"]
           and not ctx["story"]["content"]["questBattles"] and not raw["hooks"].get("IsQualified"))
    script = _script(ctx)
    _check(all(v["handler"] == f'OnScene{v["scene"]:05d}' and v["params"] == ["quest", "player", "target"]
               for v in raw["scenes"]))
    if ctx["id"] == 68833:
        _purchase(ctx, stages, script)
    else:
        _collection(ctx, stages, script)
    stages[-1] = _report(ctx, script)
    movies = {i for i, calls in script.items() if any(v["method"] == "PlayCutScene" for v in calls)}
    _check(all(not v["block"] and len(v["sites"]) == 1 for v in stages)
           and all(n < _REVIEWED[ctx["id"]][2] for v in stages[:-1] for n in v["sites"][0]["scenes"])
           and [n for v in stages for n in v["sites"][0]["clips"]] == sorted(movies))
    return stages


def bind(ctx, stages):
    """Return an independently validated route, or leave all original blockers intact."""
    try:
        return _compile(ctx, stages) if ctx["id"] in _REVIEWED else None
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, OverflowError):
        return None
