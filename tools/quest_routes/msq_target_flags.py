"""TC interviews with first/repeat pairs and independent UI8 progress fields."""

import json
import math
from typing import NamedTuple

from msq_area_evidence import _check, _npc, _one
from msq_multi import _counter, _dialogue, _lead_dialogue, _npc_location, _speech
from msq_sites import _zone_file, validate_site


class Target(NamedTuple):
    actor: int
    first: int
    speaker: str
    later: int | None
    flag: str = ""


# Order is the Quest sheet's ToDo target order. The dispatch alignment allows
# one handler per listener, so its guesses can point at another NPC's repeat.
# A later ambient line corroborates the second handler of each pair.
_GROUPS = {
    (67770, 1, "objective-quantity"): ("UI8AH", "QST_HeaVnc103", (
        Target(1011231, 10, "REDWALD", 24, "UI8BL"),
        Target(1011236, 12, "ROTHE", 25, "UI8AL"),
        Target(1016568, 14, "CITIZENA02233", 28, "UI8BH"))),
    (70067, 2, "objective-quantity"): ("UI8AL", "QST_AktKmh106", (
        Target(1037631, 4, "MERCHANT04368", None),
        Target(1039606, 6, "PORTMANAGER04368", 13))),
    (68087, 4, "objective-count"): ("", "QST_StmBda701", (
        Target(1021701, 27, "KANESENNA", 44, "UI8BL"),
        Target(1021702, 37, "MERLWYB", 45, "UI8AL"),
        Target(1021703, 39, "AYMERIC", 46, "UI8BH"))),
    (68029, 2, "special-objective"): ("UI8AH", "QST_StmBda317", (
        Target(1020015, 6, "MIYAMA", 16, "UI8CH"),
        Target(1019263, 8, "HONAMI", 17, "UI8AL"),
        Target(1022719, 10, "CHIGUSA", 18, "UI8BH"),
        Target(1019259, 12, "MASATSUCHI", 19, "UI8BL"))),
}


def _targets(ctx, step, counter, group):
    obj = ctx["story"]["objectives"]
    todos = [v for v in obj["todos"] if v["completesSeq"] == step["seq"]]
    _check(len({v["index"] for v in todos}) == len(todos)
           and all(len(ctx["raw"]["hooks"][k]["steps"]) == obj["todoCount"] + 2
                   for k in ("IsTodoChecked", "GetTodoArgs")))
    if counter:
        _check(_counter(ctx, step, _one(todos)) == counter)
    else:
        # 68087 lists three independent ToDos. Max 0 in GetTodoArgs means
        # no displayed fraction. IsAnnounce supplies the individual limit 1.
        hooks = ctx["raw"]["hooks"]
        for todo, local, count, target in zip(todos, step["todos"], step["counters"], group, strict=True):
            i = todo["index"]
            _check(i == local["index"] < obj["todoCount"] and todo["qty"] == local["qty"] == 1
                   and count == dict(todoIndex=i, var=target.flag, max=0, label="client-lua-static")
                   and todo["countableNum"] == 255 and not todo["standingBy"]
                   and todo["levels"] == [_one(todo["levelDetails"])["levelId"]])
            condition = " and ".join([f"not (p2 == {j})" for j in range(i)] + [f"p2 == {i}"])
            for hook, args in (("GetTodoArgs", [{"expr": f"p1:GetQuest{target.flag}(p0:GetQuestId())"}, 0]),
                               ("IsTodoChecked", [True])):
                op = _one(x for x in hooks[hook]["steps"] if x.get("condition") == condition)
                _check(op["method"] == "return" and op["args"] == args)
    rows = [(t["index"], actor, hint) for t in todos
            for actor, hint in zip(t["targets"], t["levelDetails"], strict=True)]
    _check([v["id"] for _, v, _ in rows] == [t.actor for t in group])
    return rows


def _branches(ctx, seq, counter, group, rows):
    """Bind each IsAnnounce test to its listener, including intervening ambient NPCs."""
    from msq_steps import _NEGATED, _SEQUENCES
    cross = ctx["dispatch"]["e28"]["crossCheck"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    listeners = ctx["story"]["objectives"]["sequences"]
    current = _one(s["listeners"] for s in listeners if s["seq"] == seq)
    offset = sum(len(v["listeners"]) for v in listeners if v["seq"] < seq)
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"]
           and len(current) == len({v["id"] for v in current})
           and not cross.get("conflicts") and len(set(names)) == len(names)
           and [v["id"] for v in current if v["role"] != "present"] == [t.actor for t in group])
    accept, announce, tests, bindings = [], [], [], {}
    for i, (v, name) in enumerate(zip(current, names, strict=True)):
        define = ctx["raw"]["defines"][name]
        _check(define["value"] == v["id"] and define["kind"] == v["kind"] == "ENpcResident")
        branch = tests + ["p3 == " + name]
        tests.append(f"not (p3 == {name})")
        accept.append((True, branch))
        if v["role"] == "present":
            _check(v["todoIndex"] == 255)
            announce.append((False, branch))
            continue
        target = group[len(bindings)]
        index, actor, _ = rows[len(bindings)]
        _check(v["todoIndex"] == index and all(v[k] == actor[k] for k in ("name", "role", "id")))
        field, limit = (target.flag, 1) if target.flag else (counter, len(group))
        announce.append((False, branch + [f"{limit} <= p1:GetQuest{field}(p0:GetQuestId())"]))
        announce.append((True, branch))
        bindings[target.actor] = (name, offset+i)
    # The merchant quest has no SEQ_1 actor test in these two hooks.
    earlier = [0] if ctx["id"] == 70067 else list(range(seq))
    for hook, expected in (("IsAcceptEvent", accept), ("IsAnnounce", announce)):
        actual = []
        calls = ctx["raw"]["hooks"][hook]["steps"]
        _check([v["args"] for v in calls[-2:]] == [[False], []]
               and all(v["method"] == "return" and not v.get("condition") for v in calls[-2:]))
        for call in calls[:-2]:
            condition = call.get("condition", "")
            positive = _NEGATED.sub("", condition)
            labels = _SEQUENCES.findall(positive)
            _check(call["method"] == "return" and labels)
            if str(seq) in labels:
                terms = [v for v in positive.split(" and ") if v]
                _check(labels == [str(seq)] and _SEQUENCES.fullmatch(terms[0])
                       and _SEQUENCES.findall(condition) == [str(i) for i in [*earlier, seq]]
                       and type(_one(call["args"])) is bool)
                actual.append((call["args"][0], terms[1:]))
        _check(actual == expected)
    return bindings


def _chigusa(calls):
    """Only ret#6 == 2 reaches a normal completion. Never choose for the player."""
    good = "ret#6 == 2"
    bad = "not (ret#6 == 2) and ret#6 == 1"
    other = "not (ret#6 == 2) and not (ret#6 == 1)"
    _check([v["i"] for v in calls] == list(range(35))
           and [v.get("condition") for v in calls] ==
           [None]*7 + [good]*17 + [bad]*9 + [other, None])
    menu = calls[6]
    _check(menu["kind"] == "menu" and menu["method"] == "Menu" and menu["actor"] == "quest"
           and menu["id"] == 6 and menu["args"] == [{"define": "TEXT_STMBDA317_02493_" + k}
               for k in ("Q1_100_040", "A1_101_040", "A1_102_040")])
    methods = {"animation": ("PlayActionTimeline", "CancelActionTimeline"),
               "turn": ("TurnTo", "LookAt"), "talk": ("Talk",),
               "wait": ("Wait", "WaitForTurn", "WaitForActionTimeline")}
    _check(all(v["method"] in methods[v["kind"]] for v in calls[:6]+calls[7:32])
           and all(v["kind"] == "scene_end" and v["method"] == "CancelEventScene"
                   and v["actor"] == "quest" and v["args"] == [] for v in calls[32:34])
           and calls[-1] == dict(kind="return", method="return", args=[], i=34)
           and _speech(calls[7:24])[2] == [42, 43, 44, 45] and _speech(calls[24:32])[2] == [41])


def _dialogues(ctx, target, later, name):
    from msq_steps import _script
    n = target.first
    h = _one(v for v in ctx["raw"]["scenes"] if v["scene"] == n)
    _check(h["handler"] == f"OnScene{n:05d}")
    calls = h["steps"]
    if ctx["id"] == 68029 and n == 10:
        _chigusa(calls)
    elif ctx["id"] == 70067:
        # Both leads end in the same conditional last-interview message.
        # Only the merchant has a menu. All three replies converge locally.
        _script(ctx, [n], local=True)
        msg = calls[-2]
        _check(msg["method"] == "SystemTalk" and msg["kind"] == "system_talk"
               and msg["condition"] == "(p0:GetTodoInfo(p1, TODO_1)[1] - 1) <= p0:GetTodoInfo(p1, TODO_1)"
               and msg["args"] == [{"define": "TEXT_AKTKMH106_04531_SYSTEM_000_122"}, True]
               and [v["i"] for v in calls if v["kind"] == "menu"] == ([7] if n == 4 else [])
               and all(v["kind"] in ("turn", "animation", "wait", "talk", "menu") for v in calls[:-2])
               and all(not v.get("condition") or n == 4 and "ret#7" in v["condition"] for v in calls[:-2]))
    else:
        _check(not any(v.get("condition") for v in calls))
        _lead_dialogue(ctx, n)
    speaker, lines, keys = _speech(calls)
    repeat = _dialogue(ctx, n+1)
    _check(speaker == repeat[0] == target.speaker and len(repeat[1]) == 1
           and len(lines) > 1 and min(repeat[2]) > max(keys))
    # In these two scripts the short repeat reuses a line verbatim under
    # another text key. The other scripts carry a new ambient response.
    if ctx["id"] in (67770, 70067):
        _check(repeat[1][0] == lines[0 if n in (12, 14) else -1])
    else:
        _check(repeat[1][0] not in lines)
    witnesses = [x for x in ctx["dispatch"]["interactions"]
                 if x["sequence"] == later["seq"] and x["actor"]["id"] == target.actor]
    listeners = _one(v["listeners"] for v in ctx["story"]["objectives"]["sequences"]
                     if v["seq"] == later["seq"])
    bindings = [x for x in later["interactions"] if x["actorId"] == target.actor]
    if target.later is None:
        # The merchant leaves the listener list at FINISH. Its repeat is
        # immediately between the keyed merchant and port manager interviews.
        _check(not witnesses and not bindings and not any(x["id"] == target.actor for x in listeners)
               and keys[:2] == [110, 111] and keys[-1] == 115 and repeat[2] == [125])
        return
    entry, binding = _one(witnesses), _one(bindings)
    listener = _one(v for v in listeners if v["id"] == target.actor)
    scene = _one(entry["scenes"])
    _check(listener["role"] == "present" and listener["todoIndex"] == 255
           and entry["actor"]["define"] == name == binding["actorDefine"]
           and entry["actor"]["condition"] == [0, 0] and not binding.get("isAcceptConflict")
           and entry["trigger"] == binding["trigger"] == "talk"
           and entry["completesStep"] is binding["completesStep"] is False
           and entry["headScene"] == binding["headScene"] == scene["scene"] == target.later
           and scene["speakers"] == [speaker] and repeat == _dialogue(ctx, target.later))


def _window(ctx, step, group):
    """An alignment guess must never displace a separate playable interaction."""
    actors = {t.actor for t in group}
    window = {t.first + i for t in group for i in (0, 1)}
    current = [v for v in step["interactions"] if v["actorId"] in actors]
    _check([v["actorId"] for v in current] == [t.actor for t in group]
           and [v["headScene"] for v in current] == sorted({v["headScene"] for v in current})
           and all(not v["completesStep"] or v["actorId"] in actors for v in step["interactions"]))
    used = set()
    for entry in ctx["dispatch"]["interactions"]:
        if not any(v["scene"] in window for v in entry["scenes"]):
            continue
        n, actor = _one(entry["scenes"])["scene"], entry["actor"]["id"]
        _check(n not in used and entry["headScene"] == n)
        used.add(n)
        if entry["sequence"] == step["seq"]:
            _check(actor in actors)
            continue
        # 67770's unpinned pre-offer extras were assigned 11 and 12.
        prior = ctx["definition"]["steps"][0]
        binding = _one(v for v in prior["interactions"] if v["actorId"] == actor)
        _check(ctx["id"] == 67770 and (actor, n) in ((1016571, 11), (1016572, 12))
               and entry["sequence"] == prior["seq"] == 0 and binding["headScene"] == n
               and entry["trigger"] == binding["trigger"] == "talk"
               and entry["confidence"] == "order-dp" and not binding["pinned"]
               and entry["completesStep"] is binding["completesStep"] is False)
    _check(not any(v["sequence"] == step["seq"] and v["actor"]["id"] in actors
                   for v in ctx["dispatch"]["noScene"]))


def _binding(ctx, step, target, name, row, group):
    entry = _one(v for v in ctx["dispatch"]["interactions"]
                 if v["sequence"] == step["seq"] and v["actor"]["id"] == target.actor)
    binding = _one(v for v in step["interactions"] if v["actorId"] == target.actor)
    a, head = entry["actor"], entry["headScene"]
    scene = _one(entry["scenes"])
    _check(a["define"] == name == binding["actorDefine"] and a["listenerRow"] == row
           and a["name"] == binding["actorName"] == _one(v["name"] for v in step["targetEnpc"]
                                                          if v["enpcBaseId"] == target.actor)
           and a["condition"] == [0, 0] and a["listenerKind"] == binding["listenerKind"] == "npc"
           and entry["stepType"] == entry["trigger"] == binding["trigger"] == "talk"
           and entry["completesStep"] is binding["completesStep"] is (not step["areaRows"])
           and entry["nextSequenceOnComplete"] == binding["nextSequenceOnComplete"]
           == (None if step["areaRows"] else 255)
           and entry["confidence"] == binding["confidence"] and not binding.get("isAcceptPin")
           and head == binding["headScene"] == scene["scene"] and binding["scenes"] == [head]
           and entry["playPlan"] == binding["playPlan"] == [dict(scene=head, playAfter=None, when=None)]
           and head in {v.first + j for v in group for j in (0, 1)}
           and not any(v.get(k) for v in (entry, binding, scene)
                       for k in ("isAcceptConflict", "needsFadeOrZoneMove", "hasCutscene", "handsOverItems",
                                 "tradeItems", "startsQuestBattle", "reward", "completed", "offer", "accepted")))
    if binding["pinned"]:
        _check(entry["confidence"] == "join" and head == target.first+1 and scene["speakers"] == [target.speaker])
    else:
        _check(entry["confidence"] == "order-dp")


def _site(ctx, step, target, todo, row, layer, area):
    index, actor, hint = todo
    zone, instance, pos = hint["territoryId"], row["instanceId"], row["position"]
    source = _one(v for v in step["targetEnpc"] if v["enpcBaseId"] == target.actor)
    _check(row["evidence"]["position"] == "client-layout" and actor["kind"] == "ENpcResident"
           and actor["name"] == row["name"] == source["name"] and source["todoIndex"] == index
           and actor["role"] == source["role"] == ("area-target" if area else "target"))
    if area:
        _check(area["todoIndex"] == index and area["territoryId"] == zone
               and area["levelRow"] == hint["levelId"] != instance and area["position"] == hint["position"]
               and area["levelType"] == hint["levelType"] == 51 and hint["object"] == 0
               and math.isfinite(hint["radius"]) and area["radius"] == hint["radius"] > 0
               and math.dist(pos, hint["position"]) <= hint["radius"])
        _npc(ctx, source, row, layer, zone)
    else:
        _check(hint["levelType"] == 8 and hint["object"] == target.actor and hint["levelId"] == instance
               and math.dist(pos, hint["position"]) < .01)
        _npc_location(ctx, source, row, zone, layer)
    site = validate_site(ctx, "npc", target.actor, instance, zone, pos, [target.first])
    _check(site["scenes"] == [target.first] and not site["clips"] and not site["fade"])
    if target.flag:
        site["flag"] = target.flag
    return site


def _resolve(ctx, step, following, reason):
    from msq_steps import _qualification
    seq, q = step["seq"], ctx["id"]
    counter, layer, group = _GROUPS[q, seq, reason]
    story, definition, dispatch = ctx["story"], ctx["definition"], ctx["dispatch"]
    items, steps = definition["items"], definition["steps"]
    _check(q == story["id"] == definition["questId"] == dispatch["questId"] == ctx["raw"]["questId"]
           and story["nativeId"] == definition["nativeId"] == dispatch["nativeId"] == ctx["raw"]["nativeId"]
           and steps[-2] == step and steps[-1]["seq"] == following == 255
           and step["type"] == "talk" and step["kinds"] == ["talk"] and len(step["targetEnpc"]) == len(group)
           and len(step["areaRows"]) == (len(group) if reason == "special-objective" else 0)
           and not any(step.get(k) for k in ("alsoTypes", "kills", "followAreas", "attunes", "emotes",
               "targetEobj", "eventRanges", "eventActionId", "actionIds", "emoteIds", "tradeItems",
               "questBattleId", "standingBy", "eventItem", "dutyClearCfcId", "special"))
           and not story["itemsUsed"] and not story["content"]["questBattles"]
           and not any(v["instruction"].startswith(("EVENT_ACTION", "EVENTACTION")) for v in story["questParams"])
           and not dispatch.get("override") and not dispatch.get("previousBuildDisagreements")
           and not dispatch["eventItemVars"] and not dispatch["questBattleIds"]
           and not items["eventItems"] and not items["eventItemVars"] and not items["trade"])
    _qualification(ctx, seq)
    rows = _targets(ctx, step, counter, group)
    bindings = _branches(ctx, seq, counter, group, rows)
    _window(ctx, step, group)
    zone = _one({hint["territoryId"] for _, _, hint in rows})
    table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
    _check(table["territory"] == zone)
    sites = []
    for target, todo, area in zip(group, rows, step["areaRows"] or [None]*len(group), strict=True):
        name, row = bindings[target.actor]
        _binding(ctx, step, target, name, row, group)
        _dialogues(ctx, target, steps[-1], name)
        npc = _one(v for v in table["npcs"] if v["enpcBaseId"] == target.actor)
        sites.append(_site(ctx, step, target, todo, npc, layer, area))
    _check(len({s["instance"] for s in sites}) == len(group))
    return dict(seq=seq, op="talk", sites=sites, block="", counter=counter)


def resolve(ctx, step, following, reason):
    """Fail closed when a target, announcement guard, speech or placement disagrees."""
    try:
        return _resolve(ctx, step, following, reason)
    except (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError, OverflowError):
        return None
