"""TC 69924. Three independent range ambushes and Jullus's closing movie.

https://www.thonky.com/final-fantasy-xiv/quests/the-last-bastion corroborates
two soldiers per circle, no item, and separate Alphinaud and Jullus scenes.
"""
import math

from msq_area_evidence import _check, _one
from msq_batch import read, unbound_content
from msq_hunt import _bindings, _branches, _counter, _EMPTY, _POP
from msq_landing import _digest, review_pops
from msq_object_hunt import _enemy
from msq_sites import make_offer, make_report, validate_site

_ERRORS = (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, OverflowError)
_SEAL = "374ca8054436774a865efd801c6cbef65f18021ec7b3e6f99d055eb58b242a95"
# TC Level type 49. Sequence, native listener slot, range, center, radius,
# owner-guarded attack announcement. Never use the radius-102 map hint.
_GROUPS = (
    (1, 2, 8950763, (168.134, 0.81487, 103.16), 5.97716, 4),
    (3, 14, 8950774, (300.991, 4.86984, 78.404297), 5.97715, 16),
    (6, 31, 8950789, (527.687988, 14.2426, -165.104004), 5.94446, 33),
)
# XDEF lists 29 identical TC labels. 10984 is a display choice consistent
# with 69929, not an observed NameId. The conflicting 14084 observation
# belongs to territory 956. Credit below always uses each 958 Level instance.
_LABEL = (10984, "被控制的帝國兵")
_ATTACK = [dict(_POP[0], args=[{"define": "LOG_MSG_POP_ENEMY_ATTACK_MESSAGE"}]), _POP[1]]


def _evidence(ctx, route):
    root = ctx["root"]
    native = _one(v for v in read(root, "work/codex/ew-base/patrol-proof/verified.json")["proof"]
                  if v["Id"] == 69924)
    records = _bindings(root)["69924"]["enemies"]
    landing = _one(review_pops(ctx).values())
    docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    _check(_digest([*docs, route, records, native, landing["pin"], landing["terrain"]]) == _SEAL)
    return native["Rows"], records, landing["pin"]


def _group(ctx, route, index, rows, records):
    from msq_steps import _qualification

    seq, slot, marker, position, radius, head = _GROUPS[index]
    raw, story, step = ctx["raw"], ctx["story"], ctx["definition"]["steps"][seq]
    _qualification(ctx, seq)
    listeners = _one(v["listeners"] for v in story["objectives"]["sequences"] if v["seq"] == seq)
    todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == seq)
    hint, local, count = _one(step["areaRows"]), _one(step["todos"]), _one(step["counters"])
    _check(route[seq]["block"] == step["type"] == "kill" and step["seq"] == seq
           and todo["qty"] == local["qty"] == 2 and todo["countableNum"] == 255 and not todo["standingBy"]
           and todo["index"] == local["index"] == count["todoIndex"] == listeners[0]["todoIndex"]
           and listeners[0]["role"] == "enemy-group" and listeners[0]["uint8A"] == 10
           and listeners[0]["id"] == todo["targets"][0]["id"] == 5000000 and len(todo["targets"]) == 3
           and all(v["role"] == "present" for v in listeners[3:]) and _LABEL[1] in todo["text"]
           and hint["levelType"] == 51 and hint["territoryId"] == 958 and todo["levels"] == [hint["levelRow"]]
           and math.dist(position, hint["position"]) < hint["radius"]
           and [seq, slot, 10, 5000000, marker, hint["levelRow"], 0, 0, 958] in rows)
    counter = _counter(raw, dict(local, counter=count["var"], counterMax=count["max"]))
    # Reconstruct the branch order from actual listeners. The guessed
    # dispatch heads assign the three pop announcements to ambient actors.
    range_key = f"EVENTRANGE{index}"
    parts = [dict(actorKind="range", actorDefine=range_key)]
    for v in listeners[1:]:
        actor = v.get("layoutInstanceId", v["id"])
        symbol = _one(p["instruction"] for p in story["questParams"] if p["value"] == actor)
        kind = {"BNpcBase": "enemy", "ENpcResident": "npc", "EObj": "eobj"}[v["kind"]]
        parts.append(dict(actorKind=kind, actorDefine=symbol))
    _branches(raw, dict(seq=seq, interactions=parts))
    _check(counter == "" and raw["defines"][range_key]["value"] == marker
           and all(raw["scenes"][n]["steps"] == _EMPTY for n in (head+1, head+2))
           and math.dist(position, _one(route[seq+1]["sites"])["position"]) < radius)
    trigger = dict(instance=marker, territory=958, position=position, scenes=[head])
    # XDEF groups by base and discards the second Level at 3 and 6. Require
    # the second native slot, its ENEMY symbol, ToDo target and placement.
    by_base = {k["bnpcBaseId"]: k for k in step["kills"]}
    _check(len(by_base) == len(step["kills"]) and set(by_base) == {v["id"] for v in listeners[1:3]})
    sites = []
    for i, v in enumerate(listeners[1:3]):
        key = f"ENEMY{index*2+i}"
        base, level = v["id"], v["layoutInstanceId"]
        record, target, source = records[key], todo["targets"][i+1], by_base[base]
        first = _one(source["placement"]["levelRows"])
        _check(v["role"] == target["role"] == "enemy" and v["uint8A"] == 5 and v["todoIndex"] == 255
               and target["id"] == base and target["layoutInstanceId"] == raw["defines"][key]["value"] == level
               and parts[i+1]["actorDefine"] == record["instruction"] == key
               and [seq, slot+i+1, 5, base, level, hint["levelRow"], 0, 0, 958] in rows
               and first["levelRow"] == next(r["layoutInstanceId"] for r in listeners[1:3] if r["id"] == base)
               and first["levelType"] == 9 and first["territoryId"] == 958
               and source["displayNameText"] == _LABEL[1] and len(source["names"]) == 29
               and _LABEL in [(n["bnpcNameId"], n["name"]) for n in source["names"]]
               and math.dist(position, record["position"]) < radius)
        site = _enemy(record, todo, base, level, trigger, counter, *_LABEL)
        enemy = site["enemy"]
        _check(record["identityEvidence"]["modelType"] == 1 and enemy["model"] == (548 if seq == 6 else 0))
        enemy["radius"] = radius
        if enemy["model"] == 0:
            enemy["human"] = True
        sites.append(site)
    _check(sites[0]["instance"] != sites[1]["instance"])
    return dict(seq=seq, op="kill", block="", sites=sites)


def _report(ctx, route, pin):
    raw, story = ctx["raw"], ctx["story"]
    scenes, report = raw["scenes"], route[-1]
    site, prior = _one(report["sites"]), _one(route[10]["sites"])
    area, pop, layer, position, yaw = pin
    # The order-DP assignment puts 57 on an unannounced ambient listener.
    # 53 is Alphinaud's local performance. 54/55 are ambient lines and the
    # silent actor ACTOR29 has empty slots 56/62 before and after the film.
    # 57 continues event BGM and 58 stops it immediately before the reward.
    extra = _one(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == 57)
    _check(prior["actor"] == 1039890 and prior["scenes"] == [53] and prior["fade"]
           and extra["sequence"] == 10 and extra["actor"]["define"] == "ACTOR29"
           and extra["confidence"] == "order-dp" and not extra["completesStep"]
           and all(scenes[n]["steps"] == _EMPTY for n in (56, 62))
           and all(_one(t for t in s["listeners"] if t["id"] == 1042035)["role"] == "present"
                   for s in story["objectives"]["sequences"] if s["seq"] in (10, 255))
           and site["actor"] == 1039892 and site["instance"] == 8950820 and site["scenes"] == [58]
           and site["territory"] == area == 958 and layer == "QST_AktKmb109"
           and raw["defines"]["POPRANGE0"]["value"] == pop == 9036098
           and math.dist(position, site["position"]) < 11)
    film, finish = scenes[57]["steps"], scenes[58]["steps"]
    _check(_one(v for v in film if v["method"] == "PlayCutScene")["cutsceneIds"] == [2631]
           and any(v["method"] == "ContinueEventBGM" for v in film)
           and [v["method"] for v in finish[:5]] == ["StopEventBGM", "FadeOut", "FadeIn", "QuestReward", "QuestCompleted"]
           and finish[4]["condition"] == "ret#3")
    pair = validate_site(ctx, "npc", site["actor"], site["instance"], area, site["position"], [57, 58])
    _check(not pair["fade"] and pair["clips"] == [57])
    # Timing inferred from this quest's sole local PopRange immediately
    # outside the carriage. Do not move or settle on the film alone.
    move = dict(territory=area, pop=pop, position=list(position), yaw=yaw)
    return dict(report, sites=[dict(pair, rewardScene=58, move=move)])


def _bind(ctx, route):
    raw = ctx["raw"]
    rows, records, pin = _evidence(ctx, route)
    _check(len(records) == 6 and raw["defines"]["LOG_MSG_POP_ENEMY_ATTACK_MESSAGE"]["value"] == 5391
           and [s["scene"] for s in raw["scenes"] if s["steps"] == _ATTACK] == [4, 16, 33]
           and not any(k in raw["hooks"] for k in ("GetEventItems", "IsEventItemUsable")))
    result = list(route)
    for i, (seq, *_) in enumerate(_GROUPS):
        result[seq] = _group(ctx, route, i, rows, records)
    result[-1] = _report(ctx, route, pin)
    _check(not any(s["block"] for s in result) and not unbound_content(ctx, result))
    return result


def bind(ctx, route):
    try:
        if ctx["id"] == 69924:
            return _bind(ctx, route)
    except _ERRORS:
        return None
    return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if ctx["id"] != 69924 or type(seq) is not int or seq not in (1, 3, 6, 255):
            return False
        result = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        return result is not None and _digest(result[-1 if seq == 255 else seq]) == _digest(stage)
    except _ERRORS:
        return False
