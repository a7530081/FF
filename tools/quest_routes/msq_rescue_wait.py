"""Reviewed TC three-target rescue and spore interactions with timed action heads."""

import json
import math

from msq_area_evidence import _check, _one
from msq_landing import _digest
from msq_multi import _counter
from msq_object_evidence import _guards
from msq_sites import _zone_file, make_offer, make_report, validate_site
from msq_target_flags import Target, _branches, _targets


# Raw script, quest, expanded definition, dispatch, original stages. Order-dp
# sometimes assigned the first dialogue to a previous ambient listener.
_SOURCE = {
    68074: "015f17138c8e55180ea4e99ea9c6095fbc47008619801014cb6841074ab7c87c",
    69143: "d2b0f65f5a8f19abe02f7d71d645fb0e48b1be1a8716b92fcf09212c7b4c928b",
    68851: "22defc6525de5afc0af640d2dba375bc44bc1de47e69dd550e175571d8274ea2",
}

# Sequence, zone, action, layout layer, instances and dialogue witnesses.
# Each first speech has an empty action head immediately before it, then
# a repeat speech. The FINISH listener identifies the speaker independently.
_RESCUE = {
    68074: (2, 620, 35, "QST_StmBda612", (
        (6858773, Target(1020623, 13, "WOUNDEDRESISTANCESOLDIER", 31)),
        (7021967, Target(1023834, 16, "WOUNDEDRESISTANCESOLDIERB", 32)),
        (7021968, Target(1023835, 19, "WOUNDEDIMPERIALSOLDIER", 33)))),
    69143: (1, 813, 72, "QST_LucKmd101_002", (
        (7934336, Target(1030312, 6, "INJUREDC03607", 23)),
        (7934337, Target(1030313, 9, "INJUREDB03607", 24)),
        (7934338, Target(1030314, 12, "INJUREDA03607", 25)))),
}

_SPORES = ((2009830, 7929791, "UI8BL", 2), (2009831, 7929792, "UI8AL", 4),
           (2009832, 7929794, "UI8BH", 6))
_ERRORS = (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, OverflowError)


def _empty(calls, n):
    _check(_one(calls[n]) == dict(kind="return", method="return", args=[], i=0))


def _site(ctx, table, step, todo, index, actor, instance, scenes, action, layer):
    npc = ctx["id"] in _RESCUE
    zone = table["territory"]
    target, hint, area = todo["targets"][index], todo["levelDetails"][index], step["areaRows"][index]
    base = "enpcBaseId" if npc else "eobjBaseId"
    row = _one(v for v in table["npcs" if npc else "eobjs"] if v[base] == actor)
    pos = row["position"]
    _check(row["instanceId"] == instance and row["layer"] == layer
           and row["evidence"]["position"] == "client-layout" and target["id"] == actor
           and target["name"] == row["name"] and target["role"] == "area-target"
           and target["kind"] == ("ENpcResident" if npc else "EObj")
           and hint["territoryId"] == area["territoryId"] == zone
           and hint["levelType"] == area["levelType"] == 51 and hint["object"] == 0
           and hint["levelId"] == area["levelRow"] == todo["levels"][index]
           and area["todoIndex"] == todo["index"] and hint["position"] == area["position"]
           and hint["radius"] == area["radius"] > 0 and math.dist(pos, hint["position"]) <= hint["radius"])
    if npc:
        # 69143's definition has areaLabels only. Verify the actual Level and
        # quest handler against the shared layout even on this older sheet.
        script = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == actor)
        point = _one(script["placementCandidates"])
        src = (step["targetEnpc"] or step["areaLabels"])[index]
        handler = _one(v for v in row["handlers"] if v["kind"] == "Quest")
        _check(script["name"] == src["name"] == row["name"] and src["todoIndex"] == todo["index"]
               and src["enpcBaseId"] == point["object"] == actor and point["levelType"] == 8
               and point["levelId"] == row["levelRow"]["row"] == instance
               and point["territoryId"] == row["levelRow"]["territory"] == zone
               and math.dist(point["position"], pos) < .01 and row["spawn"]["policy"] == "quest-gated"
               and row["spawn"]["questIds"] == [ctx["id"]] and handler["evidence"] == "client-sheet"
               and handler["questId"] == handler["handlerId"] == ctx["id"])
    else:
        src = step["targetEobj"][index]
        _check(src["eobjId"] == actor and src["name"] == row["name"] == "火焰孢子"
               and src["role"] == target["role"] and src["todoIndex"] == todo["index"]
               and [v["levelRow"] for v in src["levelRows"]] == todo["levels"])
    site = validate_site(ctx, "npc" if npc else "eobj", actor, instance, zone, pos, scenes)
    _check(site["scenes"] == scenes and not site["fade"] and not site["clips"] and "move" not in site)
    return dict(site, eventAction=action)


def _rescue(ctx, route, calls, table, step, todo):
    from msq_steps import _script

    seq, _, action, layer, specs = _RESCUE[ctx["id"]]
    group = [target for _, target in specs]
    # IsAnnounce has only a shared threshold of 3. The host deduplicates
    # by target. Allocating a separate UI8 flag here would invent a field.
    rows = _targets(ctx, step, "UI8AL", group)
    names = _branches(ctx, seq, "UI8AL", group, rows)
    sites = []
    for i, (instance, target) in enumerate(specs):
        first, later = target.first, target.later
        _empty(calls, first-1)
        _script(ctx, [first])
        witness = _one(v for v in ctx["dispatch"]["interactions"]
                       if v["sequence"] == 255 and v["actor"]["id"] == target.actor)
        _check(witness["headScene"] == later and witness["actor"]["define"] == names[target.actor][0]
               and _one(witness["scenes"])["speakers"] == [target.speaker]
               and not witness["completesStep"])
        for n in (first, first+1, later):
            _check({v["speakerKey"] for v in calls[n] if v["kind"] == "talk" and v["actor"] == "target"}
                   == {target.speaker})
        repeat = _one(v["textKey"] for v in calls[first+1] if v["kind"] == "talk")
        ambient = _one(v["textKey"] for v in calls[later] if v["kind"] == "talk")
        # The imperial soldier's later speech quotes the original last line.
        _check(ambient == (repeat.replace("_100_054", "_000_054") if target.actor == 1023835 else repeat))
        sites.append(_site(ctx, table, step, todo, i, target.actor, instance,
                           [first-1, first], action, layer))
    route[seq] = dict(seq=seq, op="wait", counter="UI8AL", sites=sites, block="")


def _spores(ctx, route, calls, table, step, todo):
    from msq_steps import _qualification, _script

    raw = ctx["raw"]
    later = ctx["definition"]["steps"][3]
    last = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == 3)
    _qualification(ctx, 3)
    _check(_counter(ctx, step, todo) == "UI8AH" and last["qty"] == 1 and last["index"] == 2
           and _one(later["counters"]) == dict(todoIndex=2, var="UI8AL", max=0, label="client-lua-static"))
    _guards(raw, 1, ["EOBJECT0", "EOBJECT1", "EOBJECT2", "ACTOR0"], [v[2] for v in _SPORES])
    _guards(raw, 3, ["EOBJECT3", "ACTOR0"], ["UI8AL"])
    # Reconstruct the three pairs in listener order. The only other action
    # head precedes the western entrance's system line, after the NPC report.
    sites = []
    for i, (actor, instance, flag, head) in enumerate(_SPORES):
        _check(raw["defines"][f"EOBJECT{i}"]["value"] == actor)
        _empty(calls, head)
        _empty(calls, head+1)
        site = _site(ctx, table, step, todo, i, actor, instance, [head, head+1], 3, "QST_LucKmb114")
        sites.append(dict(site, flag=flag))
    _empty(calls, 10)
    _script(ctx, [11])
    old = _one(route[3]["sites"])
    _check(route[3]["op"] == "interact" and old["scenes"] == [11]
           and old["actor"] == raw["defines"]["EOBJECT3"]["value"] == 2009833
           and _one(v for v in calls[11] if v["method"] == "SystemTalk")["textKey"]
           == "TEXT_LUCKMB114_03315_SYSTEM_000_040")
    west = _site(ctx, table, later, last, 0, 2009833, 7929795, [10, 11], 1, "QST_LucKmb114")
    _check(west == dict(old, scenes=[10, 11], eventAction=1))
    route[1] = dict(seq=1, op="wait", counter="UI8AH", sites=sites, block="")
    route[3] = dict(seq=3, op="wait", sites=[west], block="")


def bind(ctx, route):
    """Return a replacement route only when both the evidence and all sites match."""
    from msq_batch import unbound_content
    from msq_steps import _qualification

    try:
        q = ctx["id"]
        if q not in _SOURCE:
            return None
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        raw, story, definition, dispatch = docs
        _check(q == raw["questId"] == story["id"] == definition["questId"] == dispatch["questId"]
               and definition["lane"] == "xdef-" + ctx["lane"] and _digest([*docs, route]) == _SOURCE[q])
        seq, zone, actions = (1, 816, [3, 1]) if q == 68851 else (*_RESCUE[q][:2], [_RESCUE[q][2]])
        step = definition["steps"][seq]
        todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == seq)
        _qualification(ctx, seq)
        _check(step["seq"] == seq and todo["qty"] == 3 and route[seq]["block"] == "special-objective"
               and [v for v in story["questParams"] if v["instruction"].startswith("EVENTACTION")]
               == [dict(instruction=f"EVENTACTION{i}", value=n) for i, n in enumerate(actions)]
               and [raw["defines"][f"EVENTACTION{i}"]["value"] for i in range(len(actions))] == actions)
        table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
        _check(table["territory"] == zone)
        calls = {v["scene"]: v["steps"] for v in raw["scenes"]}
        result = list(route)
        (_spores if q == 68851 else _rescue)(ctx, result, calls, table, step, todo)
        _check(not any(s["block"] for s in result) and not unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def resolve(ctx, route):
    result = bind(ctx, route)
    return result[2 if ctx["id"] == 68074 else 1] if result else None


def followup(ctx, route):
    result = bind(ctx, route) if ctx.get("id") == 68851 else None
    return result[3] if result else None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if ctx["id"] not in _SOURCE or stage.get("op") != "wait":
            return False
        route = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        return route is not None and any(s["op"] == "wait" and s == stage and _digest(s) == _digest(stage)
                                         for s in route)
    except _ERRORS:
        return False
