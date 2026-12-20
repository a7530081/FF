"""Reviewed DT object hunts with a distinct local Level for every enemy.

The TC sheets locate the quest objects and enemies. The regional Mappy
records support the displayed name only. Neither a cluster centroid nor an
ambient mob can become a trigger, an enemy placement, or a kill credit.
"""
from collections import Counter
import json
import math

from msq_area_evidence import _check, _one
from msq_hunt import _bindings, _EMPTY
from msq_landing import _digest, review_pops
from msq_multi import _branches, _counter
from msq_object_hunt import _enemy, _handlers, _listeners
from msq_sites import _zone_file, make_offer, make_report, validate_site


_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)
# Zone, expected original blockers, PopRange, reviewed evidence digest.
_REVIEW = {
    70405: (1188, {2: "kill", 3: "kill", 4: "kill", 5: "wait-at-location"}, 10313115, "4d3e7c505851b7bfddf75c9251ebc0890aba2f5fa52aeeea31ac5580eeef4e5e"),
    70465: (1191, {2: "objective-quantity", 4: "kill"}, 10415957, "6ad3202894070605f0d7f85b29890001c3baeb7d29baa1df51fb0c9a1fb801cc"),
}
# One BNpcBase and one name per stage. In listener order, each group holds
# object symbol, base, Level, listener row, empty handler, death byte and
# the ordered enemy Level rows. The row after each object is its first mob.
_HUNTS = {
    70405: {
        2: (17688, 1718, 13509, "徘徊臭殼蛇頸龜", (
            ("EOBJECT0", 2013630, 10313104, 9, 12, "UI8AL", (10313117,)),)),
        3: (17689, 4175, 13510, "不語蜂鳥", (
            ("EOBJECT1", 2013631, 10313105, 18, 23, "UI8AL", (10313118, 10313119)),)),
        4: (17690, 1816, 13511, "飢餓豹貓", (
            ("EOBJECT2", 2013632, 10313106, 28, 36, "UI8AL", (10313121, 10313122)),)),
    },
    70465: {
        4: (17701, 2886, 13111, "雷靈", (
            ("EOBJECT0", 2013820, 10415959, 20, 26, "UI8BH", (10415966,)),
            ("EOBJECT1", 2013821, 10415968, 22, 30, "UI8AL", (10415969,)))),
    },
}


def _evidence(ctx, route):
    from msq_batch import read

    q, root = ctx["id"], ctx["root"]
    zone, _, pop, _ = _REVIEW[q]
    bases = {v[0] for v in _HUNTS[q].values()}
    actors = {g[1] for *_, groups in _HUNTS[q].values() for g in groups}
    if q == 70405:
        actors.add(2013633)
        proof = _one(v for v in read(root, "work/codex/dt-base/encounter-route/verified.json")["proof"]
                     if v["Id"] == q)
        lookup = read(root, "work/codex/lookups/05-event-actions.json")
        wait = _one(v["row"] for v in lookup["declared_parameter_ids"] if v["id"] == 12)
        _check(wait["Name"] == "等待" and wait["CastTime"] == 5 and proof["Plan"] == [[51, 3277]])
        native = [proof["Rows"], proof["Plan"], wait]
    else:
        proof = read(root, "work/codex/dt-base/70465-quality/verified.json")
        native = proof["placements"][str(q)]["groups"]
    table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
    objects = [x for x in table["eobjs"] if x["eobjBaseId"] in actors]
    regional = read(root, f"data/original-client/spawns-dt/{zone}.json")
    observed = [v for v in regional["candidateClusters"] if v["bnpcBase"]["value"] in bases]
    _check(table["territory"] == regional["territory"]["territoryType"] == zone
           and len(objects) == len(actors) and len(observed) == len(bases))
    landing = _one(review_pops(ctx).values())
    _check(ctx["raw"]["defines"]["POPRANGE0"]["value"] == landing["pin"][1] == pop)
    docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    binding = _bindings(root)[str(q)]
    seal = _digest([*docs, binding, route, objects, observed, native, landing["pin"], landing["terrain"]])
    return seal, binding["enemies"], observed, native, landing["pin"]


def _observations(kill, zone, observed, name_id, name):
    """Require one regional name and a bijection from Levels to separate clusters."""
    base = kill["bnpcBaseId"]
    candidate = _one(v for v in kill["referenceCandidates"]
                     if any(x["territoryId"] == zone and x["dataset"] == "mappy_actor_observations"
                            and x["rows"] > 0 for x in v["observations"]))
    group = _one(v for v in observed if v["bnpcBase"]["value"] == base)
    identity, label = group["bnpcName"]["id"], group["bnpcName"]["tcName"]
    _check(group["bnpcBase"]["rowInTcSheet"] is True
           and identity["source"] == group["bnpcBase"]["source"] == "teamcraft_mappy_live"
           and identity["tier"] == group["bnpcBase"]["tier"] == "observation_cluster"
           and label["source"] == "tc_sheet:BNpcName" and label["tier"] == "client_sheet"
           and identity["value"] == candidate["bnpcNameId"] == name_id
           and label["value"] == candidate["name"] == name)
    used, ids = set(), set()
    for point in kill["placement"]["levelRows"]:
        cluster = _one(v for v in group["clusters"]
                       if math.dist(v["centroid"], point["position"]) < point["radius"])
        members = cluster["observationIds"]
        _check(cluster["clusterId"] not in used and cluster["members"] == len(members) == len(set(members)) > 0
               and ids.isdisjoint(members) and all(x.startswith("mappy-live:") for x in members))
        used.add(cluster["clusterId"])
        ids.update(members)
    _check(len(used) == len(group["clusters"]) == kill["qty"])


def _objective(ctx, seq, groups):
    step = ctx["definition"]["steps"][seq]
    todo = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == seq)
    local, count, kill = _one(step["todos"]), _one(step["counters"]), _one(step["kills"])
    index = todo["index"]
    qty = sum(len(g[-1]) for g in groups)
    multi = len(groups) > 1
    _check(step["seq"] == seq and step["type"] == "kill" and step["kinds"] == ["interact-eobj", "kill"]
           and kill["nameStatus"] == "unresolved" and not kill["names"]
           and kill["todoIndex"] == count["todoIndex"] == local["index"] == index == seq - 1
           and todo["qty"] == local["qty"] == kill["qty"] == qty and todo["text"] == local["text"]
           and not todo["standingBy"] and todo["countableNum"] == 255
           and todo["levels"] == [g[2] for g in groups]
           and kill["listenerRows"] == [g[3]+i+1 for g in groups for i in range(len(g[-1]))]
           and count["label"] == "client-lua-static"
           and (count["var"], count["max"]) == (("UI8AH", len(groups)) if multi else (None, None)))
    # GetTodoArgs is a group total for 70465. In 70405 it returns [0,0].
    # The separate ENEMY0..4 death limits 1/2/2/2/2 read UI8AL in IsAcceptEvent
    # (work/codex/dt-base/encounter-route/verify.py, lines 30-33).
    cond = " and ".join([f"not (p2 == {i})" for i in range(index)] + [f"p2 == {index}"])
    args = [{"expr": "p1:GetQuestUI8AH(p0:GetQuestId())"}, len(groups)] if multi else [0, 0]
    for hook, expected in (("GetTodoArgs", args), ("IsTodoChecked", [True])):
        op = _one(v for v in ctx["raw"]["hooks"][hook]["steps"] if v.get("condition") == cond)
        _check(op["method"] == "return" and op["args"] == expected)
    return step, todo, kill


def _stage(ctx, seq, records, observed, native):
    q, raw = ctx["id"], ctx["raw"]
    zone = _REVIEW[q][0]
    base, model, name_id, name, groups = _HUNTS[q][seq]
    step, todo, kill = _objective(ctx, seq, groups)
    _check(kill["bnpcBaseId"] == base)
    _observations(kill, zone, observed, name_id, name)
    slots = _listeners(ctx, seq, todo)
    sites, triggers = [], []
    for flag, (group, target, hint) in enumerate(zip(groups, step["targetEobj"], todo["levelDetails"], strict=True), 1):
        symbol, actor, row, slot, head, field, levels = group
        listener = slots.pop(slot)
        point = _one(v for v in target["levelRows"] if v["eobjObject"] == actor)
        _check(listener["id"] == target["eobjId"] == hint["object"] == raw["defines"][symbol]["value"] == actor
               and listener["kind"] == "EObj" and listener["role"] == target["role"] == "target"
               and listener["todoIndex"] == target["todoIndex"] == todo["index"]
               and hint["levelId"] == point["levelRow"] == row and hint["levelType"] == point["levelType"] == 45
               and hint["territoryId"] == point["territoryId"] == zone and hint["position"] == point["position"])
        trigger = validate_site(ctx, "eobj", actor, row, zone, point["position"], [head, head+1])
        _check(not trigger["fade"] and not trigger["clips"] and trigger["scenes"] == [head, head+1])
        triggers.append(trigger)
        if q == 70405:
            _check([seq, slot, 1, actor, row, row, flag, 0, zone] in native[0])
        else:
            proof = native[flag-1]
            _check([proof[k] for k in ("actor", "instance", "area", "slot", "flag")] == [actor, row, zone, slot, flag]
                   and _one(proof["enemies"])[:5] == [levels[0], base, slot+1, "GetQuest"+field, 1])
        for i, level in enumerate(levels, 1):
            point = kill["placement"]["levelRows"][len(sites)]
            key = _one(k for k in records if raw["defines"][k]["value"] == level)
            listener, record = slots.pop(slot+i), records[key]
            _check(key.startswith("ENEMY") and listener["role"] == "enemy" and listener["uint8A"] == 5
                   and listener["todoIndex"] == 255 and listener["id"] == point["levelObject"] == base
                   and listener["layoutInstanceId"] == point["levelRow"] == level
                   and point["levelType"] == 9 and point["territoryId"] == zone and point["listenerRow"] == slot+i
                   and point["position"] == record["position"] and point["radius"] == record["radius"] == 6
                   and record["instruction"] == key and record["identityEvidence"]["modelCharaId"] == model)
            if q == 70405:
                _check([seq, slot+i, 5, base, level, row, 0, 0, zone] in native[0])
            sites.append(_enemy(record, todo, base, level, trigger, field, name_id, name))
    _check(not slots and len(sites) == len(kill["placement"]["levelRows"]))
    result = dict(seq=seq, op="kill", block="", triggers=triggers, sites=sites)
    if len(groups) > 1:
        result["huntGroupCounter"] = "UI8AH"
    return result


def _wait(ctx):
    from msq_steps import _target

    raw, step = ctx["raw"], ctx["definition"]["steps"][5]
    scenes = raw["scenes"]
    action = _one(v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == "EVENTACTION2")
    _check(step["type"] == "wait-at-location" and _one(step["todos"])["text"].endswith("等待")
           and raw["defines"]["EVENTACTION2"]["value"] == action == 12
           and scenes[49]["steps"] == _EMPTY
           and _one(v for v in scenes[51]["steps"] if v["method"] == "PlayCutScene")["cutsceneIds"] == [3277]
           and scenes[51]["steps"][0]["method"] == "ContinueEventBGMUntilWarp")
    for hook in ("IsAcceptEvent", "IsAnnounce"):
        guard, allowed = [v for v in raw["hooks"][hook]["steps"] if " and p3 == EOBJECT3" in v.get("condition", "")]
        _check(allowed["condition"].endswith(" == SEQ_5 and p3 == EOBJECT3") and allowed["args"] == [True]
               and guard["condition"] == allowed["condition"] + " and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())"
               and guard["args"] == [False])
    # The prior-quest check changes only the offered lines. Both forms stay
    # inside scene 50 and the movie still requires its own acknowledgement.
    branch = "p1:IsQuestCompleted(QST_LUCKYA002) == true"
    calls = scenes[50]["steps"]
    _check([(v["id"], v["condition"], len(v["args"])) for v in calls if v["method"] == "Menu"] ==
           [(139, branch, 4), (140, f"not ({branch})", 3)]
           and all(v["method"] in {"Talk", "PlayTargetRelationCamera", "Wait", "LookAt", "WaitForTurn",
                                   "PlayActionTimeline", "AutoShake", "WaitForActionTimeline"}
                   for v in calls if "ret#" in v.get("condition", "")))
    site = validate_site(ctx, "eobj", *_target(ctx, step, "eobj"), [49, 50, 51])
    _check(site["actor"] == 2013633 and site["instance"] == 10313107 and site["clips"] == [51] and site["fade"])
    return dict(seq=5, op="wait", sites=[dict(site, eventAction=action)], block="")


def _talks(ctx):
    from msq_steps import _cosmetic_menu, _target

    raw = ctx["raw"]
    step, follow = ctx["definition"]["steps"][2:4]
    todo = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == 2)
    counter = _counter(ctx, step, todo)
    names = ["ACTOR5", "ACTOR6", "ACTOR7", "ACTOR2", "ACTOR8", "ACTOR9", "ACTOR10", "ACTOR11"]
    listeners = _one(v["listeners"] for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == 2)
    _check(counter == "UI8AL" and _branches(raw, 2, names, 3, counter) == 0
           and [v["id"] for v in listeners] == [raw["defines"][k]["value"] for k in names])
    # The estimated dispatch heads include repeat lines. Each full first
    # conversation precedes a short response by that same target.
    scenes, sites = raw["scenes"], []
    speakers = ("ELIAS", "KIPEHWI", "HHINEK")
    for i, (who, v, hint) in enumerate(zip(speakers, step["targetEnpc"], todo["levelDetails"], strict=True)):
        head = 6 + 2*i
        _check(v["enpcBaseId"] == hint["object"] == listeners[i]["id"] == todo["targets"][i]["id"]
               and v["levelRow"] == hint["levelId"] and v["position"] == hint["position"]
               and v["territoryId"] == hint["territoryId"] == 1191 and hint["levelType"] == 8)
        for n in (head, head+1, 23+i):
            lines = [op for op in scenes[n]["steps"] if op["method"] == "Talk"]
            _check({(op["actor"], op["speakerKey"]) for op in lines} == {("target", who)}
                   and (len(lines) > 1) == (n == head))
        sites.append(validate_site(ctx, "npc", v["enpcBaseId"], v["levelRow"], 1191, v["position"], [head]))
    # Scene 14 asks whether the interviews are done. Scene 17 explicitly
    # returns to Mahuwsa, who joins Sphene in the following conversation.
    _check(any(v.get("speakerKey") == "SPHENE" and "回瑪胡薩身邊" in v["text"] for v in scenes[17]["steps"])
           and any(v.get("speakerKey") == "MAHUWSA" for v in scenes[18]["steps"]))
    _cosmetic_menu(ctx, scenes[18]["steps"])
    site = validate_site(ctx, "npc", *_target(ctx, follow, "npc"), [17, 18])
    _check(site["actor"] == 1047411 and site["instance"] == 10415953 and site["fade"] and not site["clips"])
    return (dict(seq=2, op="talk", counter=counter, sites=sites, block=""),
            dict(seq=3, op="talk", sites=[site], block=""))


def _bind(ctx, route):
    from msq_batch import unbound_content, validate_stage
    from msq_steps import _qualification

    q, raw, definition = ctx["id"], ctx["raw"], ctx["definition"]
    zone, blocks, _, expected = _REVIEW[q]
    _check(raw["questId"] == ctx["story"]["id"] == definition["questId"] == ctx["dispatch"]["questId"] == q
           and definition["lane"] == "xdef-" + ctx["lane"]
           and {s["seq"]: s["block"] for s in route if s["block"]} == blocks)
    seal, records, observed, native, pin = _evidence(ctx, route)
    _check(seal == expected)
    groups = [g for *_, run in _HUNTS[q].values() for g in run]
    _handlers(raw, [dict(enemies=g[-1]) for g in groups], [g[4] for g in groups])
    result = list(route)
    for seq in _HUNTS[q]:
        result[seq] = _stage(ctx, seq, records, observed, native)
    if q == 70405:
        result[5] = _wait(ctx)
    else:
        result[2], result[3] = _talks(ctx)
    # Each quest declares one PopRange on its own quest layer. For 70405
    # it is beside the receiver following the warp movie. In 70465 it is
    # beside Mahuwsa, the destination named in scene 17.
    contact, destination = (5, -1) if q == 70405 else (3, 1)
    area, pop, layer, position, yaw = pin
    target = _one(result[destination]["sites"])
    _check(area == zone == target["territory"] and layer == "QST_" + ctx["story"]["nativeId"].split("_")[0]
           and math.dist(position, target["position"]) < 10)
    _one(result[contact]["sites"])["move"] = dict(territory=area, pop=pop, position=list(position), yaw=yaw)
    script = Counter(v["scene"] for v in raw["scenes"])
    for stage in result[2:-1]:
        seq = stage["seq"]
        _qualification(ctx, seq)
        validate_stage(definition["steps"][seq], stage, script,
                       verified_hunt=stage if stage["op"] == "kill" else None,
                       verified_contact=stage if stage["op"] != "kill" else None)
    _check(not any(s["block"] for s in result) and not unbound_content(ctx, result))
    return result


def bind(ctx, route):
    """Accept a complete, unchanged reviewed path or leave the input untouched."""
    try:
        if ctx["id"] in _REVIEW:
            return _bind(ctx, route)
    except _ERRORS:
        return None
    return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if ctx["id"] not in _REVIEW or type(stage["seq"]) is not int:
            return False
        seq = stage["seq"]
        if not 2 <= seq <= (5 if ctx["id"] == 70405 else 4):
            return False
        result = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        return result is not None and result[seq] == stage and _digest(result[seq]) == _digest(stage)
    except _ERRORS:
        return False
