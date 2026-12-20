"""TC 69171. Two successive object-triggered encounters, with independent kills."""

from collections import Counter
import json
import math

from msq_area_evidence import _check, _one
from msq_hunt import _bindings, _counter, _EMPTY, _POP
from msq_landing import _digest
from msq_object_hunt import _enemy, _listeners
from msq_sites import _zone_file, make_offer, make_report, validate_site


# Pin the script, Quest, XDEF, dispatch, enemy records, unchanged route and
# the two quest-layer object layouts. The Level 51 hints overlap. They must
# never be used to select either object, spawn enemies or grant a kill.
_SOURCE = "4b9877bd9f197ee4035340255515c9e6fbd0fc8e0e8ce990697edd05c8aa8ea6"
_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)

# Stage -> trigger base, layout, listener row, first scene, ToDo work byte,
# enemy symbol / base / Level / unique XDEF name pair / BNpcBase model.
# Names are community pair evidence. Level and model are client-sheet data.
_GROUPS = {
    2: (2010094, 7943544, 3, 5, "UI8AL", (
        ("ENEMY0", 10862, 7943546, 8430, "得到寬恕的妒忌", 2524),)),
    3: (2010095, 7943545, 6, 10, "", (
        ("ENEMY1", 10863, 7943548, 8431, "得到寬恕的偷竊", 2560),
        ("ENEMY2", 10864, 7943549, 8432, "得到寬恕的情欲", 2686))),
}


def _popup(raw, head):
    # The owner test is the same as the ordinary pop log. This quest shows
    # a ScenarioMessage instead. Its callback has no success or death value.
    empty, message = raw["scenes"][head:head+2]
    line, end = message["steps"]
    key = "TEXT_LUCKME106_03635_SYSTEM_000_050"
    _check(empty["scene"] == head and empty["steps"] == _EMPTY
           and message["scene"] == head + 1 and line["method"] == "ScenarioMessage"
           and line["actor"] == "quest" and line["kind"] == "popup_message"
           and line["condition"] == _POP[0]["condition"] and line["args"] == [{"define": key}]
           and line["textKey"] == key and line["text"] == "食罪靈飛來了！" and end == _POP[1])


def _stage(ctx, seq, row, records):
    from msq_steps import _qualification

    raw = ctx["raw"]
    actor, instance, slot, head, field, enemies = _GROUPS[seq]
    step = ctx["definition"]["steps"][seq]
    todo = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == seq)
    _qualification(ctx, seq)
    slots = _listeners(ctx, seq, todo)
    local, count = _one(step["todos"]), _one(step["counters"])
    _check(step["seq"] == seq and step["type"] == "kill" and step["kinds"] == ["interact-eobj", "kill"]
           and local["index"] == todo["index"] == count["todoIndex"] == seq-1
           and local["qty"] == todo["qty"] == len(enemies) and local["text"] == todo["text"]
           and count["label"] == "client-lua-static" and not todo["standingBy"]
           and _counter(raw, dict(index=todo["index"], counter=count["var"], counterMax=count["max"])) == field)
    listener = slots.pop(slot)
    source, area = _one(step["targetEobj"]), _one(step["areaRows"])
    hint, placement = _one(todo["levelDetails"]), _one(source["npcTable"])
    symbol = f"EOBJECT{seq-2}"
    _check(listener["id"] == source["eobjId"] == row["eobjBaseId"] == raw["defines"][symbol]["value"] == actor
           and listener["role"] == source["role"] == "area-target" and listener["kind"] == "EObj"
           and listener["todoIndex"] == source["todoIndex"] == todo["index"]
           and placement["instanceId"] == row["instanceId"] == instance
           and row["layer"] == placement["layer"] == "QST_LucKme106"
           and row["evidence"]["position"] == "client-layout" and placement["status"] == "ok-area-contained"
           and hint["levelType"] == area["levelType"] == 51 and hint["object"] == 0
           and hint["levelId"] == area["levelRow"] == placement["areaLevelRow"]
           and hint["territoryId"] == area["territoryId"] == placement["territory"] == 814
           and hint["position"] == area["position"] and math.dist(row["position"], hint["position"]) < hint["radius"])
    _popup(raw, head)
    trigger = validate_site(ctx, "eobj", actor, instance, 814, row["position"], [head, head+1])
    _check(not trigger["fade"] and not trigger["clips"] and trigger["scenes"] == [head, head+1])
    sites = []
    for i, (spec, kill) in enumerate(zip(enemies, step["kills"], strict=True), 1):
        key, base, level, name_id, name, model = spec
        _popup(raw, head + i*2)
        listener, record = slots.pop(slot+i), records[key]
        point = _one(kill["placement"]["levelRows"])
        _check(kill["todoIndex"] == todo["index"] and kill["listenerRows"] == [slot+i]
               and kill["nameStatus"] == "pair-unique-community"
               and kill["names"] == [dict(bnpcNameId=name_id, name=name)]
               and listener["role"] == "enemy" and listener["uint8A"] == 5 and listener["todoIndex"] == 255
               and listener["id"] == kill["bnpcBaseId"] == point["levelObject"] == base
               and listener["layoutInstanceId"] == point["levelRow"] == raw["defines"][key]["value"] == level
               and point["levelType"] == 9 and point["territoryId"] == 814 and point["listenerRow"] == slot+i
               and point["position"] == record["position"] and point["radius"] == record["radius"] > 0
               and record["instruction"] == key and record["identityEvidence"]["modelCharaId"] == model)
        sites.append(_enemy(record, todo, base, level, trigger, field, name_id, name))
    _check(not slots)
    return dict(seq=seq, op="kill", block="", triggers=[trigger], sites=sites)


def bind(ctx, route):
    """Replace both kills atomically. Refuse changed evidence or other objectives."""
    from msq_batch import unbound_content, validate_stage

    try:
        if ctx["id"] != 69171:
            return None
        raw, story, definition, dispatch = docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        binding = _bindings(ctx["root"])["69171"]
        table = json.loads(_zone_file(ctx, 814)[0].read_bytes())
        objects = [v for v in table["eobjs"] if v["eobjBaseId"] in (2010094, 2010095)]
        _check(raw["questId"] == story["id"] == definition["questId"] == dispatch["questId"] == 69171
               and definition["lane"] == "xdef-" + ctx["lane"] and table["territory"] == 814
               and _digest([*docs, binding, route, objects]) == _SOURCE
               and [s["seq"] for s in route if s["block"] == "kill"] == [2, 3])
        # EVENTACTION0=68 and EVENTACTION1=1 occur as declarations only.
        # Neither hook nor handler binds a timed action to a specific target.
        result = list(route)
        script = Counter(v["scene"] for v in raw["scenes"])
        for seq, row in zip(_GROUPS, objects, strict=True):
            stage = _stage(ctx, seq, row, binding["enemies"])
            validate_stage(definition["steps"][seq], stage, script, verified_hunt=stage)
            result[seq] = stage
        _check(not any(s["block"] for s in result) and not unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if ctx["id"] != 69171 or stage["op"] != "kill" or stage["seq"] not in _GROUPS:
            return False
        route = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        return route is not None and stage == route[stage["seq"]] and _digest(stage) == _digest(route[stage["seq"]])
    except _ERRORS:
        return False
