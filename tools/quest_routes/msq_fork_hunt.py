"""TC GaiUse611. Three independent watches, each separated by two talks.

The on-disk trial and RunService.Fork agree on every Level row. Name IDs
retain their legacy candidate status. Only BNpcBase determines the model.
"""
from math import dist

import msq_batch as batch
import msq_hunt as hunt
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_landing import _digest, _terrain
from msq_object_hunt import _handlers, _listeners


# Raw quest, story, XDEF (including trial placements), dispatch, enemy
# bindings and original route. Recheck the TC event objects independently.
_SOURCE = "b7709d08db963b545246482a0847823028a27413e705f4c0ddb358b02b669e0e"
_LAYER = "c8ec31e58a57a85b2e4029aa3b9432d9c51ce886b4ebdcbebf70e86c00603e59"
# Sequence -> EObj, layout, first owner handler, ordered BNpcBases.
_WATCHES = {
    4: (2005065, 5607524, 6, (23, 23, 23)),
    7: (2005066, 5607529, 17, (130, 130, 24)),
    10: (2005067, 5607536, 28, (305, 305, 305, 305, 305)),
}
_ACTION = "EVENT_ACTION_WATCHGUARD_MIDDLE"
_ERRORS = (ValueError, TypeError, AttributeError, KeyError, IndexError, OSError, OverflowError)


def _objects(ctx):
    root = ctx["root"]
    _check(_terrain(root, 153) == ("f1f3", "bg/ffxiv/fst_f1/fld/f1f3", "field", "served-index", None, "existing"))
    geo = batch.read(root, "state/conversion-cache/territories/f1f3/scene/markers.json", 32 << 20)
    markers = [v for v in geo["markers"]["eventObjects"] if v["layer"] == "QST_GaiUse611"]
    _check(153 in geo["territoryTypes"] and _digest(markers) == _LAYER)
    table = batch.read(root, "work/codex/lookups/05-event-actions.json")
    action = _one(v for v in table["declared_parameter_ids"] if v["id"] == 56)
    _check(ctx["raw"]["defines"][_ACTION]["value"] == 56 and action["row"]["CastTime"] == 5
           and _one(u for u in action["uses"] if u["quest"] == 65959)["symbol"] == _ACTION
           and _one(v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == _ACTION) == 56)
    return markers, action["row"]


def _trigger(ctx, step, todo, index, markers, action):
    actor, row, _, _ = _WATCHES[step["seq"]]
    obj = _one(step["targetEobj"])
    level = _one(todo["levelDetails"])
    marker = _one(v for v in markers if v["InstanceId"] == row)
    _check(step["eventActionId"] == 56 and step["eventAction"] == action and action["Name"] in todo["text"]
           and actor == obj["eobjId"] == level["object"] == marker["nativeData"]["ParentData"]["BaseId"]
           == ctx["raw"]["defines"][f"EOBJECT{index}"]["value"]
           and marker["type"] == "EventObject" and marker["layerFile"] == "planevent"
           and marker["effectiveTemporary"] is False and marker["effectiveFestivalId"] == 0
           and level["levelType"] == 45 and level["territoryId"] == obj["territoryId"] == 153
           and level["levelId"] == obj["levelRow"] == obj["layoutInstanceId"] == row
           and todo["levels"] == [row] and dist(obj["position"], level["position"]) < .001
           and dist(marker["position"], obj["position"]) < .0001)
    point = sites._placement(ctx, "eobj", actor, row, 153, obj["position"])
    # arr_events.cast_done sends interact immediately after the cast.
    # ForkScene checks (56, -1, -1). Empty/pop ownership handlers aren't played.
    return dict(kind="eobj", actor=actor, instance=row, territory=153, position=point,
                scenes=[], clips=[], fade=False, eventAction=56)


def _enemy(ctx, seq, slot, record, target, trigger, todo):
    row, base = slot["layoutInstanceId"], slot["id"]
    placement = target["eventEnemy"]["placement"]
    model = record["identityEvidence"]
    _check(slot["role"] == "enemy" and slot["kind"] == "BNpcBase" and slot["uint8A"] == 5
           and slot["todoIndex"] == 255 and target["todoIndex"] == todo["index"]
           and target["seq"] == seq and target["qty"] == 1 and target["counter"] is None
           and placement["levelType"] == record["levelRowType"] == 9
           and target["eventEnemy"]["levelRow"] == placement["levelId"] == row
           == record["layoutInstanceId"] == record["placementEvidence"]["levelRow"]
           == ctx["raw"]["defines"][record["instruction"]]["value"]
           and target["bnpcBaseId"] == placement["object"] == record["bNpcBaseId"]
           == record["bnpcBaseId"] == model["bnpcBaseRow"] == base
           and model["modelType"] == 3 and model["modelCharaId"] > 0 and model["scale"] > 0
           and record["territory"]["id"] == placement["territoryId"] == trigger["territory"]
           and dist(record["position"], placement["position"]) < .001
           and abs(record["yaw"] - placement["yaw"]) < .0001 and record["radius"] == placement["radius"]
           and record["todo"] == {k: todo[k] for k in ("index", "text", "qty")}
           and record["bnpcNameId"] in (None, target["bnpcNameId"]) and target["nameEvidence"])
    # WhiteTrail.TrailWave applies only to StrikeRoute. Each watch opens
    # all its own placements together and credits individual deaths.
    data = dict(nameId=target["bnpcNameId"], name=target["name"], model=model["modelCharaId"],
                scale=float(model["scale"]), yaw=float(placement["yaw"]), range=trigger["instance"],
                center=list(trigger["position"]), radius=float(placement["radius"]), counter="", scene=-1, wave=1)
    return dict(kind="enemy", actor=base, instance=row, territory=trigger["territory"],
                position=list(placement["position"]), scenes=[], clips=[], fade=False, enemy=data)


def bind(ctx, route):
    from msq_steps import _qualification

    try:
        if type(ctx["id"]) is not int or ctx["id"] != 65959 or type(route) is not list:
            return None
        _check(ctx["root"] == batch.ROOT)
        binding = hunt._bindings(ctx["root"])["65959"]
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(_digest(docs + [binding, route]) == _SOURCE)
        raw, story, definition = docs[:3]
        markers, action = _objects(ctx)
        _handlers(raw, [dict(enemies=v[3]) for v in _WATCHES.values()], [v[2] for v in _WATCHES.values()])
        result = list(route)
        trial = definition["trial"]["eventEnemies"]
        records = binding["enemies"]
        used = []
        for i, (seq, (actor, _, _, bases)) in enumerate(_WATCHES.items()):
            _qualification(ctx, seq)
            step = definition["steps"][seq]
            local = _one(step["todos"])
            todo = _one(t for t in story["objectives"]["todos"] if t["completesSeq"] == seq)
            _check(route[seq] == batch.blocked(seq, "station-proof") and step["type"] == "station-proof"
                   and not step["kills"] and not step["scenes"] and not step["interactions"]
                   and all(local[k] == todo[k] for k in ("index", "text", "qty"))
                   and todo["index"] == seq-1 and todo["qty"] == len(bases) and hunt._counter(raw, local) == "")
            obj, *slots = _listeners(ctx, seq, todo).values()
            _check(obj["id"] == actor and obj["kind"] == "EObj" and obj["todoIndex"] == seq-1
                   and tuple(v["id"] for v in slots) == bases)
            trigger = _trigger(ctx, step, todo, i, markers, action)
            enemies = []
            for slot in slots:
                key = f"ENEMY{len(used)}"
                record = records[key]
                _check(record["instruction"] == key)
                enemies.append(_enemy(ctx, seq, slot, record, trial[len(used)], trigger, todo))
                used.append(slot["layoutInstanceId"])
            result[seq] = dict(seq=seq, op="kill", sites=enemies, triggers=[trigger], block="")
        _check(len(used) == len(set(used)) == len(records) == len(trial)
               and used == [v["layoutInstanceId"] for v in story["enemies"]]
               and not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if ctx["id"] == 65959 and type(stage["seq"]) is int and stage["seq"] in _WATCHES:
            result = bind(ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
            expected = result[stage["seq"]] if result else None
            return stage == expected and _digest(stage) == _digest(expected)
    except _ERRORS:
        pass
    return False
