"""69983 / Once Forged. Two separate survey objects share the same position.

TC ENEMY0..4 supply placements. OnPopEnemy announces ENEMY1 and ENEMY3.
The order of enemy families (Apa, Sprites, Apas) follows the walkthrough
https://ffxiv.consolegameswiki.com/wiki/Once_Forged and TC model changes.
Names are TC BNpcName rows, not a captured Base-to-Name observation.
"""
from collections import Counter

from msq_area_evidence import _check, _one
from msq_hunt import _bindings, _EMPTY, _POP
from msq_landing import _digest
from msq_object_hunt import _enemy, _listeners
from msq_sites import _script, make_offer, make_report, validate_site


_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)
_SEAL = "db7340a12c76491b820f9df78bf016b648b87445ea244101915141b79770a600"
# Wave order. Repeated bases must retain separate Level instances.
_WAVES = (
    (13982, 1867, 11056, "旋渦阿帕斯", (8950544,)),
    (13981, 385, 11057, "旋渦元精", (8950546, 8950547)),
    (13980, 1867, 11056, "旋渦阿帕斯", (8950548, 8950549)),
)


def _survey(ctx, seq, actor, row, head, action):
    # Each EOBJECT is immediately followed by a TC 張望 EventAction (5s/2s).
    # EVENTACTION1 (實行) follows ENEMY0, not either survey object.
    step = ctx["definition"]["steps"][seq]
    target = _one(step["targetEobj"])
    point = _one(target["levelRows"])
    defs = ctx["raw"]["defines"]
    _check(target["eobjId"] == point["eobjObject"] == defs["EOBJECT0" if seq == 2 else "EOBJECT1"]["value"] == actor
           and point["levelRow"] == row and point["levelType"] == 45 and point["territoryId"] == 956
           and defs["EVENTACTION0" if seq == 2 else "EVENTACTION2"]["value"] == action)
    site = validate_site(ctx, "eobj", actor, row, 956, point["position"], [head, head+1])
    _check(site["scenes"] == [head, head+1] and not site["clips"] and site["fade"] == (seq == 3))
    return dict(site, eventAction=action)


def _hunt(ctx, records, trigger):
    todo = ctx["story"]["objectives"]["todos"][1]
    slots = _listeners(ctx, 2, todo)
    hooks = ctx["raw"]["hooks"]
    count = _one(v for v in hooks["GetTodoArgs"]["steps"]
                 if v.get("condition") == "not (p2 == 0) and p2 == 1")
    _check(todo["qty"] == 5 and slots[3]["id"] == trigger["actor"]
           and todo["levels"] == [trigger["instance"]] and list(slots) == list(range(3, 9))
           and count["method"] == "return" and count["args"] == [0, 0])
    notices = [v for v in hooks["OnPopEnemy"]["steps"] if v["method"] == "ScenarioMessage"]
    for i, call in zip((1, 3), notices, strict=True):
        _check(call["condition"].endswith(
            f"p0:IsContainEnemy(ENEMY{i}, p3, p4, p5, p6) == true"))
    sites = []
    for wave, (base, model, name_id, name, rows) in enumerate(_WAVES, 1):
        for row in rows:
            symbol = f"ENEMY{len(sites)}"
            listener = slots[4+len(sites)]
            _check(listener["id"] == base and listener["role"] == "enemy"
                   and listener["layoutInstanceId"] == ctx["raw"]["defines"][symbol]["value"] == row)
            site = _enemy(records[symbol], todo, base, row, trigger, "", name_id, name)
            _check(site["enemy"]["model"] == model)
            site["enemy"]["wave"] = wave
            sites.append(site)
    return dict(seq=2, op="kill", block="", triggers=[trigger], sites=sites)


def bind(ctx, route):
    """Require the entire reviewed route. Never advance on the trigger alone."""
    if ctx.get("id") != 69983:
        return None
    from msq_batch import unbound_content, validate_stage
    from msq_steps import _qualification

    try:
        binding = _bindings(ctx["root"])["69983"]
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(_digest([*docs, binding, route]) == _SEAL)
        calls = _script(ctx)
        _check(all(calls[n] == _EMPTY for n in range(5, 18, 2))
               and all(calls[n] == _POP for n in range(8, 17, 2))
               and calls[6][0]["method"] == "ScenarioMessage")
        trigger = _survey(ctx, 2, 2012225, 8950542, 5, 50)
        follow = _survey(ctx, 3, 2012442, 8962285, 17, 68)
        _check(trigger["position"] == follow["position"])
        result = list(route)
        result[2] = _hunt(ctx, binding["enemies"], trigger)
        result[3] = dict(seq=3, op="wait", block="", sites=[follow])
        script = Counter(v["scene"] for v in ctx["raw"]["scenes"])
        for seq in (2, 3):
            _qualification(ctx, seq)
            validate_stage(ctx["definition"]["steps"][seq], result[seq], script,
                           verified_hunt=result[2] if seq == 2 else None,
                           verified_contact=result[3] if seq == 3 else None)
        _check(not any(s["block"] for s in result) and not unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if ctx["id"] != 69983 or type(seq) is not int or seq not in (2, 3):
            return False
        result = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        return result is not None and result[seq] == stage and _digest(result[seq]) == _digest(stage)
    except _ERRORS:
        return False
