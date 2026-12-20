"""TC first-wave patrols. Only attributed enemy deaths count toward the objective."""
import json
import math

from msq_area_evidence import _check, _one
from msq_batch import read, unbound_content
from msq_hunt import _bindings, _branches, _counter, _EMPTY, _POP
from msq_landing import _digest
from msq_object_hunt import _enemy, _handlers, _listeners
from msq_sites import _zone_file, make_offer, make_report, validate_site

_ERRORS = (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, OverflowError)
# The seals include all hooks, neighboring stages, Quest, XDEF, dispatch,
# placements, native listener reviews, EventAction and the SB name observation.
_REVIEW = {
    67123: "187db1245afdf231c1b8f62452c045014d743b88f3f11968bf68cba9630cd048",
    67987: "a56fff37c2d6af297fba165c9e52a8bba5ccc4fe65cae80fb28e10f73e7de6d8",
}

# https://www.thonky.com/final-fantasy-xiv/quests/reconnaissance-lost
# https://www.thonky.com/final-fantasy-xiv/quests/a-friend-of-a-friend-in-need
# Enemy counts and identities cross-checked with TC Level/BNpcBase and TC
# BNpcName against github.com/xivapi/ffxiv-datamining/blob/master/csv/en/BNpcName.csv.
# Imperial Hoplomachus has two identical labels (2234, 5577). 2234 is
# inferred from 8036 in the same territory; its TC BNpcBase matches 7553
# except column 11. This is display evidence only, never a kill key.
_ENEMIES = {
    67123: [(4377, 5856587, 3894, "男性異端者", 0),
            (4378, 5856588, 3894, "男性異端者", 0),
            (4379, 5856589, 3894, "男性異端者", 0)],
    67987: [(7553, 7021907, 2234, "帝國劍鬥士", 0),
            (7554, 7005734, 6736, "帝國魔導獵手", 1669)],
}


def _evidence(ctx, route):
    q, root = ctx["id"], ctx["root"]
    binding = _bindings(root)[str(q)]
    actions = read(root, "work/codex/lookups/05-event-actions.json")["declared_parameter_ids"]
    action = _one(v["row"] for v in actions if v["id"] == (26 if q == 67123 else 50))
    if q == 67123:
        proof = _one(v for v in read(root, "work/codex/hw-base/patrol-events/verified.json")["proof"]
                     if v["id"] == q)
        placement = _one(v for v in read(root, "work/codex/hw-base/early-evidence/verified.json")
                         if v["id"] == q)
        native = [proof, placement]
    else:
        proof = read(root, "work/codex/sb-base/encounter-routes/verified.json")["placements"][str(q)]
        table = json.loads(_zone_file(ctx, 612)[0].read_bytes())
        obj = _one(v for v in table["eobjs"] if v["eobjBaseId"] == 2008157)
        other = read(root, "data/original-client/quests/e28-xdef-sb-3/68065.json")
        ref = _one(k for s in other["steps"] for k in s.get("kills", []) if k["bnpcBaseId"] == 8036)
        native = [proof, obj, ref]
    docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    seal = _digest([*docs, route, binding, action, native])
    return seal, binding["enemies"], action, native


def _patrol(ctx, listeners, action, native, report):
    raw = ctx["raw"]
    proof, placement = native
    # TC Level 5856600: Type 49 / Object 5000000 / Map 211 / Event
    # 67123 / Territory 397. Its center is the wounded rider's Level 5856583.
    # The Type 51 search hint (5856623, radius 204) cannot trigger this group.
    actor = _one(report["sites"])
    _check(proof["stage"] == 4 and proof["slot"] == 4 and proof["count"] == 3
           and proof["trigger"] == placement["trigger"] == raw["defines"]["EVENTRANGE0"]["value"] == 5856600
           and listeners[0]["id"] == 5000000 and listeners[0]["uint8A"] == 10
           and [v["id"] for v in listeners[4:]] == [1012339, 2005406, 1012340]
           and [v["role"] for v in listeners[4:]] == ["present"] * 3
           and [(v["base"], v["condition"], v["level"], v["slot"]) for v in placement["targets"]]
           == [(b, r, r, i) for i, (b, r, *_) in enumerate(_ENEMIES[67123], 5)])
    # The DP dispatch merges three enemies into a single area row. Use the
    # native callback order, including all three non-progressing actors.
    keys = ["EVENTRANGE0", "ENEMY0", "ENEMY1", "ENEMY2", "ACTOR4", "EOBJECT0", "ACTOR5"]
    kinds = ["range", "enemy", "enemy", "enemy", "npc", "eobj", "npc"]
    _branches(raw, dict(seq=4, interactions=[dict(actorKind=k, actorDefine=s)
                                             for k, s in zip(kinds, keys, strict=True)]))
    scenes = raw["scenes"]
    _check([v["scene"] for v in scenes if v["steps"] == _POP] == [6]
           and all(scenes[n]["steps"] == _EMPTY for n in (7, 8, 9, 13))
           and actor["actor"] == 1012340 and actor["instance"] == 5856583
           and actor["territory"] == 397 and actor["position"] == [81.828, 117.198, 152.303]
           and actor["scenes"] == [14] and actor["fade"] and not actor["clips"]
           and raw["defines"]["EVENT_ACTION_RESCURE"]["value"] == 26
           and action["Name"] == "救助" and action["CastTime"] == 2
           and _one(op for op in scenes[14]["steps"] if op["method"] == "QuestReward")["id"] == 88)
    rescue = validate_site(ctx, "npc", actor["actor"], actor["instance"], 397, actor["position"], [13, 14])
    trigger = dict(instance=5856600, territory=397, position=list(actor["position"]), scenes=[6])
    return trigger, dict(report, sites=[dict(rescue, eventAction=26, rewardScene=14)])


def _lookout(ctx, todo, action, native):
    proof, obj, ref = native
    group = _one(proof["groups"])
    slots = _listeners(ctx, 3, todo)
    _handlers(ctx["raw"], [group], [6])
    _check(list(slots) == [4, 5, 6] and group["slot"] == 4 and group["flag"] == 1
           and group["actor"] == slots[4]["id"] == obj["eobjBaseId"] == 2008157
           and group["instance"] == obj["instanceId"] == 6845021 and group["area"] == 612
           and obj["layer"] == "QST_StmBda111" and slots[4]["role"] == "area-target"
           and [v[:5] for v in group["enemies"]]
           == [[r, b, i, "GetQuestUI8AL", 2] for i, (b, r, *_) in enumerate(_ENEMIES[67987], 5)]
           and ctx["raw"]["defines"]["EVENTACTION0"]["value"] == 50
           and action["Name"] == "張望" and action["CastTime"] == 5 and action["Name"] in todo["text"]
           and ref["names"] == [dict(bnpcNameId=2234, name="帝國劍鬥士")]
           and _one(ref["observedNames"])["zones"] == [612])
    site = validate_site(ctx, "eobj", 2008157, 6845021, 612, obj["position"], [6, 7])
    _check(not site["fade"] and not site["clips"])
    return dict(site, eventAction=50)


def _bind(ctx, route):
    from msq_steps import _qualification

    q, raw, story, definition = ctx["id"], ctx["raw"], ctx["story"], ctx["definition"]
    seal, records, action, native = _evidence(ctx, route)
    _check(seal == _REVIEW[q] and q == raw["questId"] == story["id"] == definition["questId"]
           and definition["lane"] == "xdef-" + ctx["lane"])
    seq = 4 if q == 67123 else 3
    _qualification(ctx, seq)
    step = definition["steps"][seq]
    obj = story["objectives"]
    todo = _one(v for v in obj["todos"] if v["completesSeq"] == seq)
    listeners = _one(v["listeners"] for v in obj["sequences"] if v["seq"] == seq)
    local, counter, area = _one(step["todos"]), _one(step["counters"]), _one(step["areaRows"])
    _check(step["type"] == route[-2]["block"] == "kill" and step["seq"] == route[-2]["seq"] == seq
           and todo["qty"] == local["qty"] == len(records) == len(_ENEMIES[q])
           and todo["index"] == local["index"] == listeners[0]["todoIndex"] == counter["todoIndex"]
           and todo["countableNum"] == 255 and not todo["standingBy"]
           and todo["levels"] == [area["levelRow"]] and area["levelType"] == 51
           and not _counter(raw, dict(local, counter=counter["var"], counterMax=counter["max"])))
    result = list(route)
    stage = dict(seq=seq, op="kill", sites=[], block="")
    if q == 67123:
        trigger, result[-1] = _patrol(ctx, listeners, action, native, route[-1])
    else:
        trigger = _lookout(ctx, todo, action, native)
        stage["triggers"] = [trigger]
    _check(area["territoryId"] == trigger["territory"]
           and math.dist(area["position"], trigger["position"]) < area["radius"])
    # GetTodoArgs is literal zero. The native IsAcceptEvent comparisons
    # (patrol-events PC 51/64/77, encounter-routes PC 81/94) read UI8AL.
    for i, (spec, source, target) in enumerate(zip(_ENEMIES[q], step["kills"], todo["targets"][1:], strict=True)):
        base, row, name_id, name, model = spec
        key, listener = f"ENEMY{i}", listeners[i + 1]
        record, point = records[key], _one(source["placement"]["levelRows"])
        identity = record["identityEvidence"]
        _check(listener["kind"] == target["kind"] == "BNpcBase" and listener["role"] == target["role"] == "enemy"
               and listener["todoIndex"] == 255 and listener["uint8A"] == 5
               and source["bnpcBaseId"] == listener["id"] == target["id"] == base
               and (q != 67123 or point["levelObject"] == base and point["listenerRow"] == i + 5)
               and source["qty"] == todo["qty"] and source["todoIndex"] == todo["index"]
               and raw["defines"][key]["value"] == listener["layoutInstanceId"] == target["layoutInstanceId"] == row
               and point["levelType"] == 9 and point["levelRow"] == row and point["territoryId"] == trigger["territory"]
               and point["position"] == record["position"] and point["radius"] == record["radius"] == 6
               and record["instruction"] == key and identity["modelCharaId"] == model
               and identity["modelType"] == (1 if model == 0 else 3))
        site = _enemy(record, todo, base, row, trigger, "UI8AL", name_id, name)
        if model == 0:
            site["enemy"]["human"] = True
        stage["sites"].append(site)
    result[seq] = stage
    _check(not any(s["block"] for s in result) and not unbound_content(ctx, result))
    return result


def bind(ctx, route):
    """Bind the complete reviewed route or leave the existing blocker intact."""
    try:
        if ctx["id"] in _REVIEW:
            return _bind(ctx, route)
    except _ERRORS:
        return None
    return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        q, seq = ctx["id"], stage["seq"]
        if type(seq) is not int or not (q == 67123 and seq in (4, 255) or q == 67987 and seq == 3):
            return False
        path = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        return path is not None and _digest(path[-1 if seq == 255 else seq]) == _digest(stage)
    except _ERRORS:
        return False
