"""Compile one proved UI8BH hand-over. Only an exact [1] can open the reply."""
import json
import re

from msq_sites import validate_site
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

    item, end = info["steps"]
    table = "{1={1=" + key + ", 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]"
    _reply(item, [{"expr": table}], _branch("p2", seq) + f" and p3 == {actor}")
    _reply(end, [])
    first, second, items, end = trade["steps"]
    for n, call in enumerate((first, second)):
        _check(call["kind"] == "other" and call["method"] == "getNpcTradeItemInfo"
               and call["actor"] == "p0" and call["args"] == [_LOOP, {"param": 1}, {"param": 2}]
               and call["id"] == n and call["condition"] == _branch("p1", seq)
               + f" and p2 == {actor}" + " and for loop" * (n+1))
    _reply(items, [{"expr": "{1=ret#1[?loop-var]}"}])
    _reply(end, [])
    return window


def _item(ctx, step, following, entry, binding, legacy):
    raw, story, d = ctx["raw"], ctx["story"], ctx["definition"]
    seq, actor = step["seq"], entry["actor"]["define"]
    item = _one(entry["tradeItems"])
    key, number, name = item["define"], item["eventItemId"], item["name"]
    _check(re.fullmatch(r"ITEM\d+", key) and type(number) is int and 2000000 <= number < 3000000
           and name and raw["defines"][key] == {"define": key, "value": number}
           and _one(p["value"] for p in story["questParams"] if p["instruction"] == key) == number
           and story["itemsUsed"] == [dict(instruction=key, eventItemId=number, name=name)]
           and binding["tradeItems"] == [item])
    window = _hooks(raw, seq, following, actor, key)
    table = d if legacy else d["items"]
    if legacy:
        _check(table["eventItems"] == [item] and window == [0, 1])
        # Both HW-2 indices record [0, 0], matching the first SEQ token even
        # when negated. Only the positive raw branches above prove [0, 1].
        window = [0, 0]
    else:
        source = _one(table["eventItems"])
        _check(all(source[k] == v for k, v in story["itemsUsed"][0].items())
               and table["tradeScenes"] == [entry["headScene"]]
               and table["trade"] == [dict(sequence=seq, actorDefine=actor,
                                           scenes=table["tradeScenes"], items=[item])])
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
    # The objective guard is UI8AL, separate from the UI8BH key-item quantity.
    index = todo["index"]
    _check(type(index) is int and 0 <= index < sheet["todoCount"] == len(sheet["todos"]))
    for hook, initial, expected in (
        ("GetTodoArgs", [0, 0], [{"expr": "p1:GetQuestUI8AL(p0:GetQuestId())"}, 0]),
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


def _script(raw, entry):
    head, tail = entry["scenes"]
    number, name = head["scene"], entry["actor"]["name"]
    stats = raw["decode"]["stats"]
    _check(stats["instructions"] == stats["visited"] and stats["unknown_ops"] == 0
           and raw["defines"][_MODE["define"]] == _MODE)
    _check(head["role"] == "item-hand-over" and tail["role"] in ("talk", "continuation")
           and head["handsOverItems"] is True and tail["handsOverItems"] is False
           and head["speakers"] == tail["speakers"] and len(head["speakers"]) == 1
           and not any(s.get(k) for s in (head, tail) for k in (
               "offer", "accepted", "reward", "completed", "isCutscene", "cutscenes",
               "startsQuestBattle", "fadeOutWithoutFadeIn", "hasFade", "empty")))
    _check([h["scene"] for h in raw["scenes"] for op in h["steps"]
            if op["method"] in ("SetNpcTradeItem", "NpcTrade")] == [number, number])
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
    _dialogue(dialogue, tail, name)
    _reply(end, [])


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


def _compile(ctx, step, following):
    from msq_steps import _qualification, _target
    seq, d = step["seq"], ctx["definition"]
    legacy = d["schema"] == "e28-xdef-hw-2-quest/1"
    _check(0 < seq < following <= 255 and step["type"] == "deliver-item"
           and step["kinds"] == (["deliver-item", "talk"] if legacy else ["talk"])
           and not any(step.get(k) for k in ("alsoTypes", "kills", "areaRows", "eventRanges",
               "followAreas", "attunes", "emotes", "eventActionId", "actionIds", "emoteIds",
               "tradeItems", "questBattleId", "eventItem", "dutyClearCfcId", "special"))
           and not ctx["story"]["content"]["questBattles"] and not ctx["dispatch"]["questBattleIds"])
    _qualification(ctx, seq)
    target = _target(ctx, step, "npc")
    group, entry, binding, scenes = _binding(ctx, step, following, legacy)
    _listener(ctx, step, group, target, legacy)
    item = _item(ctx, step, following, entry, binding, legacy)
    _script(ctx["raw"], entry)
    site = validate_site(ctx, "npc", *target, scenes)
    _check(site["scenes"] == scenes and not site["clips"] and not site["fade"])
    return dict(seq=seq, op="deliver", sites=[dict(site, eventItem=item)], block="")


def resolve(ctx, step, following):
    try:
        return _compile(ctx, step, following)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError):
        return None
