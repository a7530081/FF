"""Two repeated hunts, with independent quest-bound listeners in each stage.

67147: https://www.thonky.com/final-fantasy-xiv/quests/the-trine-towers
identifies one cultivator, one steeldrone and two firedrones per encounter.
TC BNpcName 3900..3902 and NpcEquip 927/929/928 distinguish the identical
model 832 bodies. Use the quest cylinders, never the 203-unit map hints.
68078: XDEF names are regional observations (only the last has a nearby
sighting). The authoritative positions and kill keys are all TC Level rows.
"""
from collections import Counter
import json
import math

from msq_area_evidence import _check, _one
from msq_hunt import _bindings, _branches, _EMPTY, _POP
from msq_landing import _digest, _terrain, review_pops
from msq_object_hunt import _enemy, _handlers, _listeners
from msq_sites import _script, _zone_file, make_offer, make_report, validate_site


_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)
_REVIEW = {
    67147: ((2, 3, 255), "8f0c165ed7bdff5b669f89a78470c65ca58b74512584ee48ce7e495b62bfb3a1"),
    68078: ((1, 2, 4), "babdfbd8e856f2f809275cf7058e73f3612a7ae8d0248eb80ef4fc7afba60da9"),
}
_NAMES = {
    4364: (3900, "骨頜行進鋼兵", 832),
    4366: (3901, "骨頜行進播種員", 832),
    4369: (3902, "骨頜行進火兵", 832),
    8045: (5578, "帝國繩鬥士", 0),
    8032: (5845, "帝國浮空裝甲", 1366),
    7569: (5848, "帝國魔導六輪裝甲", 1404),
}


def _evidence(ctx, route):
    from msq_batch import context, read

    q, root = ctx["id"], ctx["root"]
    binding = _bindings(root)[str(q)]
    if q == 67147:
        entry = _one(v for v in read(root, "work/codex/hw-base/ridge-events/verified.json")["proof"]
                     if v["Id"] == q)
        pop = _one(review_pops(ctx).values())
        bg, _, _, _, _, cache = _terrain(root, 398)
        folder = "state/conversion-cache/territories" if cache == "existing" else "work/codex/cache/territories"
        path = root / folder / bg / "scene/markers.json"
        _check(path.resolve(strict=True) == path)
        ranges = [v for v in json.loads(path.read_bytes())["markers"]["eventRanges"]
                  if v["InstanceId"] in (5864385, 5864386)]
        following = context(root, 67148)
        native = [entry, ranges, pop["terrain"], pop["pin"], make_offer(following),
                  following["story"]["requirements"]["previousQuests"]]
    else:
        table = json.loads(_zone_file(ctx, 620)[0].read_bytes())
        objects = [v for v in table["eobjs"] if v["eobjBaseId"] in (2009008, 2009009, 2009010)]
        action = _one(v["row"] for v in read(root, "work/codex/lookups/05-event-actions.json")
                      ["declared_parameter_ids"] if v["id"] == 50)
        native = [objects, action]
    docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    return _digest([*docs, binding, route, native]), native, binding["enemies"]

def _hunt(ctx, records, seq, offset, trigger, targets):
    from msq_steps import _qualification

    _qualification(ctx, seq)
    step = ctx["definition"]["steps"][seq]
    todo = _one(t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == seq)
    points = [(k, v) for k in step["kills"] for v in k["placement"]["levelRows"]]
    _check(step["type"] == "kill" and todo["qty"] == len(targets) == len(points))
    sites = []
    for i, ((base, row), (kill, point), target) in enumerate(
            zip(targets, points, todo["targets"][1:], strict=True), offset):
        name_id, name, model = _NAMES[base]
        symbol = f"ENEMY{i}"
        record = records[symbol]
        _check(record["instruction"] == symbol and kill["bnpcBaseId"] == point["levelObject"] == target["id"] == base
               and ctx["raw"]["defines"][symbol]["value"] == target["layoutInstanceId"] == point["levelRow"] == row
               and point["territoryId"] == trigger["territory"] and point["levelType"] == 9
               and point["position"] == record["position"] and point["radius"] == record["radius"] == 6)
        site = _enemy(record, todo, base, row, trigger, "", name_id, name)
        enemy = site["enemy"]
        _check(enemy["model"] == model and enemy["scale"] == 1)
        if "radius" in trigger:
            enemy["radius"] = trigger["radius"]
        else:
            _check(kill["names"] == [dict(bnpcNameId=name_id, name=name)]
                   and _one(kill["observedNames"])["territoryNames"] == [name_id])
            if model == 0:
                enemy["human"] = True
        sites.append(site)
    stage = dict(seq=seq, op="kill", sites=sites, block="")
    if "radius" not in trigger:
        stage["triggers"] = [trigger]
    return stage


def _ridge(ctx, result, native, records):
    proof, ranges, _, pin, following, previous = native
    calls, raw = _script(ctx), ctx["raw"]
    for i, group in enumerate(proof["Waves"]):
        seq, head = i+2, 7+6*i
        marker = _one(v for v in ranges if v["InstanceId"] == group["Range"])
        _check(group["Stage"] == seq and group["Slot"] == 5+6*i
               and marker["InstanceId"] == raw["defines"][f"EVENTRANGE{i}"]["value"] == 5864385+i
               and marker["layer"] == "QST_HeaVna310" and marker["layerFile"] == "planevent"
               and marker["trigger"]["shape"] == "TriggerBoxShapeCylinder"
               and marker["transform"]["scale"][::2] == [3.8, 3.8]
               and calls[head] == _POP and all(calls[n] == _EMPTY for n in range(head+1, head+6)))
        keys = [f"EVENTRANGE{i}", *(f"ENEMY{4*i+j}" for j in range(4)), f"EOBJECT{i}"]
        kinds = ["range", "enemy", "enemy", "enemy", "enemy", "eobj"]
        _branches(raw, dict(seq=seq, interactions=[dict(actorKind=k, actorDefine=s)
                                                  for k, s in zip(kinds, keys, strict=True)]))
        trigger = dict(instance=marker["InstanceId"], territory=398, position=marker["position"],
                       radius=3.8, scenes=[head])
        result[seq] = _hunt(ctx, records, seq, 4*i, trigger, group["Targets"])
    # 19 is the departure, 20 plays movie 813 and 21 restores the screen
    # before the reward. The only quest PopRange is beside the next issuer.
    zone, pop, layer, position, yaw = pin
    target = _one(following["sites"])
    _check(_one(previous)["id"] == 67147 and zone == target["territory"] == 398
           and pop == raw["defines"]["POPRANGE0"]["value"] == 5856307 and layer == "QST_HeaVna310"
           and math.dist(position, target["position"]) < 3 and raw["defines"]["CUT_SCENE_N_01"]["value"] == 813)
    end = _one(result[-1]["sites"])
    site = validate_site(ctx, "npc", 1012625, 5856255, zone, end["position"], [19, 20, 21])
    _check(site["clips"] == [20] and not site["fade"])
    site.update(rewardScene=21, move=dict(territory=zone, pop=pop, position=list(position), yaw=yaw))
    result[-1] = dict(result[-1], sites=[site])


def _lookouts(ctx, result, native, records):
    from msq_steps import _qualification

    objects, action = native
    _qualification(ctx, 1)
    raw, calls = ctx["raw"], _script(ctx)
    _check(action["Name"] == "張望" and action["CastTime"] == 5 and raw["defines"]["EVENTACTION0"]["value"] == 50
           and calls[12] == _EMPTY)
    groups = ((), ((8045, 7021929), (8032, 7021930)), ((7569, 7005949),))
    _handlers(raw, [dict(enemies=g) for g in groups[1:]], [24, 43])
    for i, (seq, head, targets) in enumerate(zip((1, 2, 4), (12, 24, 43), groups, strict=True)):
        actor, row = 2009008+i, 7021337+i
        obj = _one(t for t in objects if t["eobjBaseId"] == actor)
        todo = _one(t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == seq)
        _check(obj["instanceId"] == row and obj["layer"] == "QST_StmBda616"
               and raw["defines"][f"EOBJECT{i}"]["value"] == actor and todo["levels"] == [row]
               and action["Name"] in todo["text"])
        trigger = validate_site(ctx, "eobj", actor, row, 620, obj["position"], [head, head+1])
        trigger["eventAction"] = 50
        if seq == 1:
            result[seq] = dict(seq=seq, op="wait", block="", sites=[trigger])
        else:
            slots = list(_listeners(ctx, seq, todo).values())
            _check(slots[0]["id"] == actor and [(t["id"], t["layoutInstanceId"]) for t in slots[1:]] == list(targets))
            result[seq] = _hunt(ctx, records, seq, 0 if seq == 2 else 2, trigger, targets)


def bind(ctx, route):
    from msq_batch import unbound_content, validate_stage

    try:
        q = ctx["id"]
        if q not in _REVIEW:
            return None
        seal, native, records = _evidence(ctx, route)
        _check(seal == _REVIEW[q][1])
        result = list(route)
        (_ridge if q == 67147 else _lookouts)(ctx, result, native, records)
        script = Counter(s["scene"] for s in ctx["raw"]["scenes"])
        for seq in _REVIEW[q][0]:
            index = -1 if seq == 255 else seq
            stage = result[index]
            validate_stage(ctx["definition"]["steps"][index], stage, script,
                           verified_hunt=stage if stage["op"] == "kill" else None,
                           verified_contact=stage if stage["op"] != "kill" else None)
        _check(not any(s["block"] for s in result) and not unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if ctx["id"] not in _REVIEW or type(seq) is not int or seq not in _REVIEW[ctx["id"]][0]:
            return False
        result = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        expected = result[-1 if seq == 255 else seq] if result else None
        return expected == stage and _digest(expected) == _digest(stage)
    except _ERRORS:
        return False
