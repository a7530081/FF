"""68832, Culling Their Ranks. Three surveys with one quiet location.

TC Level 815 confirms actors 2009854..56 and just two ENEMY placements.
https://ffxiv.gamerescape.com/wiki/Culling_Their_Ranks lists Forgiven Cowardice.
TC has six identical translations. Row 8443 is the inferred display row in
the local 8441..8450 name run matching 10874..10883 (two coyotes, this
sinner, the following eaters, nightkin, bees, suspect and vulture). It is
not a live capture. Only the two specific Level instances grant kill credit.
"""
from collections import Counter
import json
import math

from msq_area_evidence import _check, _one
from msq_hunt import _bindings, _EMPTY, _POP
from msq_landing import _digest
from msq_object_hunt import _enemy
from msq_sites import _script, _zone_file, make_offer, make_report, validate_site


_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)
_SEAL = "9c6936dccf88ae2219a8dedae1daacc7a6e6ead4ca5f6f6813ae45847ad81807"
# Object, Level, listener slot, first scene, optional enemy Level.
_POINTS = ((2009854, 7926055, 0, 2, 7926419),
           (2009855, 7926057, 2, 6, None),
           (2009856, 7926060, 3, 8, 7926422))


def _hunt(ctx, objects, records, actions):
    raw, obj = ctx["raw"], ctx["story"]["objectives"]
    calls, hooks = _script(ctx), raw["hooks"]
    step = ctx["definition"]["steps"][1]
    todo = _one(t for t in obj["todos"] if t["completesSeq"] == 1)
    listeners = _one(s["listeners"] for s in obj["sequences"] if s["seq"] == 1)
    _check(step["type"] == "kill" and todo["qty"] == len(objects) == 3
           and _one(step["counters"]) == dict(todoIndex=0, var="UI8AH", max=3, label="client-lua-static")
           and hooks["GetTodoArgs"]["steps"][1]["args"] == [dict(expr="p1:GetQuestUI8AH(p0:GetQuestId())"), 3])
    action = raw["defines"]["EVENTACTION0"]["value"]
    _check(action == 50 and actions[1]["Name"] == "張望" and actions[1]["CastTime"] == 5
           and actions[1]["Name"] in todo["text"])
    triggers, sites = [], []
    for i, (actor, level, slot, head, enemy_row) in enumerate(_POINTS):
        marker = _one(v for v in objects if v["eobjBaseId"] == actor)
        _check(raw["defines"][f"EOBJECT{i}"]["value"] == listeners[slot]["id"] == actor
               and marker["instanceId"] == todo["levels"][i] == level and marker["layer"] == "QST_LucKma306"
               and calls[head] == _EMPTY)
        trigger = validate_site(ctx, "eobj", actor, level, 815, marker["position"], [head, head+1])
        trigger["eventAction"] = action
        triggers.append(trigger)
        if enemy_row is None:
            # No ENEMY listener between EOBJECT1 and EOBJECT2. The middle
            # survey seals its own byte even if it is visited first or last.
            _check(calls[head+1] == _EMPTY and listeners[slot+1]["id"] == 2009856)
            for hook in ("IsAcceptEvent", "IsAnnounce"):
                guard = hooks[hook]["steps"][2]
                _check(guard["args"] == [False] and guard["condition"].endswith(
                    "p3 == EOBJECT1 and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())"))
            trigger.update(searchOnly=True, searchCounter="UI8AL")
            continue
        symbol = f"ENEMY{len(sites)}"
        listener = listeners[slot+1]
        record = records[symbol]
        _check(calls[head+1] == calls[head+3] == _POP and calls[head+2] == _EMPTY
               and listener["role"] == "enemy" and listener["id"] == 10876
               and listener["layoutInstanceId"] == raw["defines"][symbol]["value"] == enemy_row
               and math.dist(record["position"], trigger["position"]) < record["radius"])
        site = _enemy(record, todo, 10876, enemy_row, trigger, "", 8443, "得到寬恕的懦弱")
        _check(site["enemy"]["model"] == 2524 and site["enemy"]["scale"] == 1)
        sites.append(site)
    return dict(seq=1, op="kill", block="", triggers=triggers, sites=sites, huntGroupCounter="UI8AH")


def bind(ctx, route):
    """Bind the reviewed three-location objective without changing either handoff."""
    from msq_batch import read, unbound_content, validate_stage
    from msq_steps import _qualification

    try:
        if ctx["id"] != 68832:
            return None
        binding = _bindings(ctx["root"])["68832"]
        table = json.loads(_zone_file(ctx, 815)[0].read_bytes())
        actors = {p[0] for p in _POINTS}
        objects = [v for v in table["eobjs"] if v["eobjBaseId"] in actors]
        lookup = read(ctx["root"], "work/codex/lookups/05-event-actions.json")
        actions = [v["row"] for v in lookup["declared_parameter_ids"] if v["id"] in (1, 50)]
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(table["territory"] == 815 and _digest([*docs, binding, route, objects, actions]) == _SEAL)
        _qualification(ctx, 1)
        stage = _hunt(ctx, objects, binding["enemies"], actions)
        script = Counter(s["scene"] for s in ctx["raw"]["scenes"])
        validate_stage(ctx["definition"]["steps"][1], stage, script, verified_hunt=stage)
        result = [route[0], stage, *route[2:]]
        _check(not any(s["block"] for s in result) and not unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if ctx["id"] != 68832 or type(stage["seq"]) is not int or stage["seq"] != 1:
            return False
        result = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        return result is not None and result[1] == stage and _digest(result[1]) == _digest(stage)
    except _ERRORS:
        return False
