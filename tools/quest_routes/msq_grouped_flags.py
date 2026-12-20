"""Three TC multi-contact quests with independent or shared objective fields.

The original routes remain closed unless every contact, guard, placement,
cutscene and continuation agrees with the reviewed source records.
"""
import json
import math

import msq_batch as batch
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_landing import _digest, review_pops
from msq_multi import _dialogue, _npc_location, _speech
from msq_target_flags import Target, _dialogues


# Lane, territory, layer, expected source digest (script, Quest sheet, XDEF,
# dispatch and original route), then Level and dialogue in Quest ToDo order.
_REVIEW = {
    68026: ("sb-2", 613, "QST_StmBda314",
            "cf2fba0fa78719c2a3c99345fecf1a5ad53dce93c0e037e3a5abb5ba927a63bd", (
        (6836873, Target(1019990, 7, "VILLAGERA02489", 22, "UI8BH")),
        (6836876, Target(1019991, 10, "VILLAGERB02489", 23, "UI8BH")),
        (6836883, Target(1019992, 12, "PIRATE02481", 24, "UI8AL")))),
    67159: ("hw-2", 400, "QST_HeaVna322",
            "095117d2402d5629d9d476abf91f4da88c280930c8d42c3789e1a6326d8f83e3", (
        (5888306, Target(1013586, 2, "ALPHINAUD", None, "UI8CL")),
        (5888308, Target(1013587, 3, "ESTINIEN", None, "UI8AL")),
        (5888309, Target(1013588, 4, "ICEHEART", None, "UI8BH")),
        (5888310, Target(1013589, 5, "KANESENNA", None, "UI8BL")),
        (5888311, Target(1013590, 6, "KUPLOKOPP", None, "UI8CH")))),
    69928: ("ew-1", 958, "QST_AktKmb113",
            "f5ee26fb8ec2b4db8ec229de5a850f221bc5249fc575eed09e2b0ee7985d0e4d", (
        (9038518, Target(1038790, 3, "MARCELLINUS", None, "UI8BH")),
        (9038519, Target(1038791, 4, "OCTAVIA", None, "UI8AL")))),
}
_ERRORS = (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError, OverflowError)


def _objectives(ctx, step, specs):
    """GetTodoArgs max=0 suppresses a fraction. IsAnnounce supplies limit 1."""
    raw, obj = ctx["raw"], ctx["story"]["objectives"]
    todos = [v for v in obj["todos"] if v["completesSeq"] == 1]
    rows = []
    for i, (todo, local) in enumerate(zip(todos, step["todos"], strict=True)):
        qty = todo["qty"]
        limit = qty if qty > 1 else 0
        field = specs[len(rows)][1].flag
        _check(i == todo["index"] == local["index"] and qty == local["qty"] == len(todo["targets"])
               and todo["countableNum"] == 255 and not todo["standingBy"]
               and todo["levels"] == [v["levelId"] for v in todo["levelDetails"]])
        if ctx["id"] == 67159:
            _check(local["counter"] == field and local["counterMax"] == limit)
        else:
            _check(step["counters"][i] == dict(todoIndex=i, var=field, max=limit, label="client-lua-static"))
        condition = " and ".join([f"not (p2 == {j})" for j in range(i)] + [f"p2 == {i}"])
        for hook, args in (("IsTodoChecked", [True]),
                           ("GetTodoArgs", [{"expr": f"p1:GetQuest{field}(p0:GetQuestId())"}, limit])):
            op = _one(v for v in raw["hooks"][hook]["steps"] if v.get("condition") == condition)
            _check(op["method"] == "return" and op["args"] == args)
        for actor, hint in zip(todo["targets"], todo["levelDetails"], strict=True):
            target = specs[len(rows)][1]
            _check(actor["id"] == target.actor and target.flag == field)
            rows.append((i, qty, actor, hint))
    return rows


def _listeners(ctx, rows, specs):
    """Check both ordered target branches and all ambient listeners."""
    from msq_steps import _NEGATED, _SEQUENCES

    raw = ctx["raw"]
    group = _one(s["listeners"] for s in ctx["story"]["objectives"]["sequences"] if s["seq"] == 1)
    names, accept, announce, previous = [], [], [], []
    for j, listener in enumerate(group):
        entry = _one(v for v in ctx["dispatch"]["interactions"]
                     if v["sequence"] == 1 and v["actor"]["id"] == listener["id"])
        name = entry["actor"]["define"]
        _check(entry["actor"]["condition"] == [0, 0] and entry["trigger"] == "talk"
               and raw["defines"][name]["value"] == listener["id"]
               and raw["defines"][name]["kind"] == listener["kind"] == "ENpcResident")
        branch = previous + [f"p3 == {name}"]
        previous.append(f"not (p3 == {name})")
        if j < len(rows):
            index, qty, actor, _ = rows[j]
            target = specs[j][1]
            _check(listener["todoIndex"] == index and all(listener[k] == actor[k] for k in actor))
            stop = (False, branch + [f"{qty} <= p1:GetQuest{target.flag}(p0:GetQuestId())"])
            announce.extend((stop, (True, branch)))
            if ctx["id"] != 68026:
                accept.append(stop)
                _check(entry["headScene"] == target.first and entry["completesStep"] is True
                       and _one(entry["scenes"])["speakers"] == [target.speaker])
            names.append(name)
        else:
            _check(listener["role"] == "present" and listener["todoIndex"] == 255)
            announce.append((False, branch))
        accept.append((True, branch))
    for hook, expected in (("IsAcceptEvent", accept), ("IsAnnounce", announce)):
        actual = []
        for call in raw["hooks"][hook]["steps"]:
            positive = _NEGATED.sub("", call.get("condition", ""))
            if _SEQUENCES.findall(positive) == ["1"]:
                terms = [term for term in positive.split(" and ") if term]
                _check(_SEQUENCES.fullmatch(terms[0]) and call["method"] == "return")
                actual.append((_one(call["args"]), terms[1:]))
        _check(actual == expected)
    return names


def _rescue(ctx, calls, step, row, source, target, index, hint, name):
    # Both villagers share a search circle, not an interactable instance.
    # The NPC layer spans 68025/68026. Check the specific handler and Level.
    area = step["areaRows"][index]
    script = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == target.actor)
    point = _one(script["placementCandidates"])
    handler = _one(v for v in row["handlers"] if v["kind"] == "Quest" and v["questId"] == 68026)
    table = source["npcTable"]
    _check(area["levelRow"] == hint["levelId"] != row["instanceId"]
           and area["levelType"] == hint["levelType"] == 51 and hint["object"] == 0
           and area["position"] == hint["position"] and area["territoryId"] == hint["territoryId"] == 613
           and area["todoIndex"] == source["todoIndex"] == (0 if index < 2 else 1)
           and area["radius"] == hint["radius"] > 0 and math.dist(row["position"], hint["position"]) <= hint["radius"]
           and point["object"] == target.actor and point["levelType"] == 8
           and point["levelId"] == table["instanceId"] == row["levelRow"]["row"] == row["instanceId"]
           and point["territoryId"] == table["territory"] == row["levelRow"]["territory"] == 613
           and math.dist(point["position"], row["position"]) < .01
           and row["spawn"]["policy"] == "quest-gated" and row["spawn"]["questIds"] == [68025, 68026]
           and handler["handlerId"] == 68026 and handler["evidence"] == "client-sheet")
    # Unpinned DP guesses 7/8/10 before acceptance and 11/12/13 during
    # SEQ_1. The original short lines 3..5 and the FINISH repeats 22..24
    # independently identify each speaker. Never count a repeat as a visit.
    _check(_dialogue(ctx, 3 + index)[0] == target.speaker)
    _dialogues(ctx, target, ctx["definition"]["steps"][-1], name)
    if index == 2:
        return [target.first]
    head = target.first - 1
    _check(_one(calls[head]) == dict(kind="return", method="return", args=[], i=0))
    return [head, target.first]


def _group(ctx, calls, step, table, layer, specs):
    from msq_steps import _qualification, _script

    _qualification(ctx, 1)
    rows = _objectives(ctx, step, specs)
    names = _listeners(ctx, rows, specs)
    result = []
    rescue = ctx["id"] == 68026
    zone = table["territory"]
    for i, (spec, todo, name, source) in enumerate(zip(specs, rows, names, step["targetEnpc"], strict=True)):
        instance, target = spec
        _, _, actor, hint = todo
        row = _one(v for v in table["npcs"] if v["enpcBaseId"] == target.actor)
        _check(source["enpcBaseId"] == target.actor and row["instanceId"] == instance
               and source["name"] == row["name"] == actor["name"] and row["layer"] == layer
               and row["evidence"]["position"] == "client-layout" and hint["territoryId"] == zone)
        if rescue:
            order = _rescue(ctx, calls, step, row, source, target, i, hint, name)
        else:
            _check(hint["object"] == target.actor and hint["levelType"] == 8 and hint["levelId"] == instance
                   and math.dist(row["position"], hint["position"]) < .01)
            _npc_location(ctx, source, row, zone, layer)
            order = [target.first]
            _script(ctx, order)
            ops = calls[target.first]
            _check(_speech(ops)[0] == target.speaker and not any(v.get("condition") for v in ops)
                   and [v["method"] for v in ops if v.get("actor") == "target" and
                        v["method"] in ("WalkOut", "PathWalkOut", "Transparency", "WaitForTransparency")]
                   == ["PathWalkOut" if target.actor == 1038790 else "WalkOut", "Transparency", "WaitForTransparency"])
        site = sites.validate_site(ctx, "npc", target.actor, instance, zone, row["position"], order)
        _check(site["scenes"] == order and not site["clips"] and not site["fade"])
        site["flag"] = target.flag
        if rescue and i < 2:
            site["eventAction"] = 26
        result.append(site)
    return dict(seq=1, op="mixed" if rescue else "talk", counter="", sites=result, block="")


def _report(ctx, route, calls):
    # Scene 16 is the earlier instruction to look around. 17 reports the
    # discovery from the pirate's line 62. Movie 18 fades out, reward 19 fades back in.
    old = _one(route[-1]["sites"])
    speaker, lines, keys = _dialogue(ctx, 17)
    unused = {v["scene"]: v["role"] for v in ctx["dispatch"]["unusedScenes"]}
    _check((old["actor"], old["instance"], old["scenes"]) == (1019989, 6836865, [19])
           and [unused[n] for n in (6, 9, 18)] == ["empty-handler", "empty-handler", "cutscene"]
           and _dialogue(ctx, 16)[2] == [30] and speaker == "ALISAIE" and keys == [70, 71]
           and "酒館" in _dialogue(ctx, 12)[1][-1] and "酒館" in lines[-1]
           and [v["method"] for v in calls[18]] == ["BeginCutScene", "PlayCutScene", "EndCutScene",
               "FadeOut", "WaitForFade", "Wait", "Skip", "return"]
           and [v["method"] for v in calls[19]][:4] == ["FadeIn", "WaitForFade", "QuestReward", "QuestCompleted"])
    site = sites.validate_site(ctx, "npc", 1019989, 6836865, 613, old["position"], [17, 18, 19])
    _check(site == dict(old, scenes=[17, 18, 19], clips=[18]))
    return dict(route[-1], sites=[dict(site, rewardScene=19)])


def _moglin(ctx, route, calls, table):
    from msq_steps import _qualification, _script, _target

    # No SEQ_2 actor branch for this sole listener. The only unused scene
    # between Moglin's ambient line and Moghan's reward is movie 823.
    _qualification(ctx, 2)
    _script(ctx, [10])
    actor, instance, zone, pos = _target(ctx, ctx["definition"]["steps"][2], "npc")
    listener = _one(_one(s["listeners"] for s in ctx["story"]["objectives"]["sequences"] if s["seq"] == 2))
    row = _one(v for v in table["npcs"] if v["enpcBaseId"] == actor)
    handler = _one(v for v in row["handlers"] if v["kind"] == "Quest" and v["questId"] == 67159)
    _check((actor, instance, zone) == (1012077, 5814707, 400) and listener["id"] == actor
           and row["instanceId"] == row["levelRow"]["row"] == _one(route[0]["sites"])["instance"] == instance
           and row["levelRow"]["territory"] == zone and row["name"] == listener["name"]
           and row["layer"] == "QST_ENPC_001_HANDLER" and row["evidence"]["position"] == "client-layout"
           and row["spawn"]["policy"] == "standing" and not row["spawn"]["questIds"]
           and handler["handlerId"] == 67159 and handler["evidence"] == "client-sheet"
           and ctx["dispatch"]["unusedScenes"] == [10] and _one(route[-1]["sites"])["scenes"] == [11]
           and _dialogue(ctx, 9)[0] == "MOGLIN" and _speech(calls[11])[0] == "MOGHAN")
    site = sites.validate_site(ctx, "npc", actor, instance, zone, pos, [10])
    return dict(seq=2, op="talk", block="", sites=[site])


def _wait(ctx, route, calls, table):
    from msq_steps import _qualification, _target, _verify_hook

    _qualification(ctx, 3)
    _verify_hook(ctx["raw"], 3, ["EOBJECT0", "ACTOR4"])
    step = ctx["definition"]["steps"][3]
    actor, instance, zone, pos = _target(ctx, step, "eobj")
    obj = _one(v for v in table["eobjs"] if v["eobjBaseId"] == actor)
    prompt = calls[6]
    _check((actor, instance, zone) == (2012107, 8951128, 958) and obj["instanceId"] == instance
           and obj["layer"] == "QST_AktKmb113" and obj["evidence"]["position"] == "client-layout"
           and _one(route[2]["sites"])["scenes"] == [5]
           and [(v["actorId"], v["headScene"]) for v in step["interactions"]] == [(actor, 7), (1039914, 8)]
           and _one(ctx["dispatch"]["unusedScenes"])["scene"] == 6
           and [op["method"] for op in prompt] == ["SystemTalk", "Wait", "YesNo", "CancelEventScene", "return"]
           and prompt[2]["id"] == 2 and prompt[2]["text"] == "要繼續等尤盧斯嗎？"
           and prompt[3]["condition"] == "not ret#2 == true" and prompt[-1]["args"] == []
           and [op["method"] for op in calls[7]].count("ContinueEventBGMUntilWarp") == 1)
    dest = _one(review_pops(ctx).values())["pin"]
    _check(dest == (958, 8954276, "QST_AktKmb113", (-409.104, 22.0, 417.001), 0.94943053))
    z, pop, _, position, yaw = dest
    report = _one(route[-1]["sites"])
    _check(report["territory"] == z and math.dist(position, report["position"]) < 12)
    site = sites.validate_site(ctx, "eobj", actor, instance, zone, pos, [6, 7])
    _check(site["clips"] == [7] and not site["fade"])
    move = dict(territory=z, pop=pop, position=list(position), yaw=yaw)
    return dict(seq=3, op="wait", block="", sites=[dict(site, eventAction=12, prompt="normal", move=move)])


def _bind(ctx, route):
    q = ctx["id"]
    lane, zone, layer, digest, specs = _REVIEW[q]
    docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    _check(ctx["root"] == batch.ROOT and ctx["lane"] == lane and type(route) is list
           and _digest([*docs, route]) == digest)
    calls = sites._script(ctx)
    actions = {68026: [26], 67159: [], 69928: [12]}[q]
    _check([v["value"] for v in ctx["story"]["questParams"] if v["instruction"].startswith("EVENTACTION")]
           == [v["value"] for k, v in ctx["raw"]["defines"].items() if k.startswith("EVENTACTION")] == actions)
    _check([(n, _one(v["cutsceneIds"])) for n, ops in calls.items() for v in ops if v["method"] == "PlayCutScene"]
           == [{68026: (18, 1421), 67159: (10, 823), 69928: (7, 2633)}[q]])
    table = json.loads(sites._zone_file(ctx, zone)[0].read_bytes())
    _check(table["territory"] == zone)
    result = list(route)
    result[1] = _group(ctx, calls, ctx["definition"]["steps"][1], table, layer, specs)
    if q == 68026:
        result[-1] = _report(ctx, route, calls)
    elif q == 67159:
        result[2] = _moglin(ctx, route, calls, table)
    else:
        result[3] = _wait(ctx, route, calls, table)
    played = [n for step in result for site in step["sites"] for n in site["scenes"]]
    _check(len(played) == len(set(played)) and not any(s["block"] for s in result)
           and not batch.unbound_content(ctx, result))
    return result


def bind(ctx, route):
    """Replace the whole reviewed chain or leave it closed without editing the input."""
    try:
        if type(ctx["id"]) is int and ctx["id"] in _REVIEW:
            return _bind(ctx, route)
    except _ERRORS:
        return None
    return None


def matches(ctx, stage):
    """Certify only the replacement stages, including flags and native order."""
    from msq_steps import make_steps

    try:
        if ctx["id"] not in _REVIEW or stage["seq"] not in (1, {68026: 255, 67159: 2, 69928: 3}[ctx["id"]]):
            return False
        original = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
        result = bind(ctx, original)
        return result is not None and any(s == stage and _digest(s) == _digest(stage) for s in result)
    except _ERRORS:
        return False
