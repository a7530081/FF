"""TC 68875. A native key-item distance check, then a separate timed whistle.

The Level pins are rechecked against the local TC Level export in the test.
The compiler itself reads only project data. The server must check the actual
character position on use. Entering either circle alone grants no credit.
"""
import json
import math

import msq_batch as batch
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_landing import _digest, review_pops

# Script, Quest, XDEF, dispatch and original route before any corrections.
_SOURCE = "7527ae35f78581c7bd91a5777dce7ea41474483aa94800b1390d18ef70fec9f3"
_ERRORS = (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError, OverflowError)

# TC Level, lang 0, physical column order. The type-5 point and type-45
# object are co-located. Neither the type-51 map hint nor the point's .5
# layout radius is the script's success test.
_LEVEL = {
    7980324: (580.95, 18.7803, -43.01, 0., .5, 5, 0, 495, 0, 817),
    7928428: (564.742, 11.4712, -9.15747, 0., 105., 51, 0, 495, 0, 817),
    7928423: (580.95, 18.7803, -43.01, 0., 1., 45, 2009892, 495, 0, 817),
    7928432: (582.942, 18.3838, -58.9864, 1.64507, 1., 40, 0, 495, 0, 817),
}


def _lamp(ctx, ops):
    raw, story, definition = ctx["raw"], ctx["story"], ctx["definition"]
    hooks = raw["hooks"]
    step = definition["steps"][2]
    point = list(_LEVEL[7980324][:3])
    hint = _one(step["areaRows"])
    target = _one(v for v in step["interactions"] if v["actorId"] == 5010000)
    _check(step["kinds"] == ["other:special"] and target["actorDefine"] == "ACTOR10"
           and target["scenes"] == [12] and [x["id"] for x in _one(step["todos"])["textMacros"]]
           == [2002554, 2009892] and hint["levelRow"] == 7928428 and hint["territoryId"] == 817
           and hint["radius"] == 105 and math.dist(hint["position"], _LEVEL[7928428][:3]) < .001
           and math.dist(point, hint["position"]) + 15 < hint["radius"])
    _check(_one(story["itemsUsed"]) == dict(instruction="ITEM0", eventItemId=2002554, name="尋脈燈火"))
    items = hooks["GetEventItems"]["steps"]
    # UI8BH is a quantity. Only SEQ_2 is usable. No decrement can be
    # established from GetEventItems or a client-side cancellation.
    fields = [dict(sequence=n, items=[dict(define="ITEM0", eventItemId=2002554, var="UI8BH")],
                   label="client-lua-static") for n in (1, 2, 3, 4, 255)]
    _check(len(items) == 6 and items[-1]["args"] == []
           and definition["items"]["eventItemVars"] == ctx["dispatch"]["eventItemVars"] == fields
           and not definition["items"]["trade"] and not definition["items"]["tradeScenes"])
    for seq, op in zip((1, 2, 3, 4, "FINISH"), items[:-1], strict=True):
        _check(op["condition"].endswith(f" == SEQ_{seq}") and op["args"] == [
            {"define": "ITEM0"}, {"expr": "p1:GetQuestUI8BH(p0:GetQuestId())"}, seq == 2])
    usable = hooks["IsEventItemUsable"]["steps"]
    test = "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_2"
    _check([op["args"] for op in usable] == [[True], [False], []]
           and usable[0]["condition"] == test + " and p2:GetBaseId() == ACTOR10 and p3 == ITEM0"
           and hooks["GetConditionId"]["steps"][0]["args"] == [{"define": "EVENT_STATE_MOUNT_NORMAL"}]
           and any(v.get("condition", "").endswith(test + " and p3 == ACTOR10") and v["args"] == [True]
                   for v in hooks["IsAcceptEvent"]["steps"]))
    _check([v["method"] for v in ops] == ["LoadMovePosition", "Distance", "SystemTalk"]
           + ["SystemTalk", "CancelEventScene"] * 4 + ["return"]
           and ops[0]["args"] == ops[1]["args"] == [{"define": "LOC_MARKER_01"}]
           and ops[1]["actor"] == "player" and ops[1]["id"] == 1
           and ops[-1]["args"] == [] and not ops[-1].get("condition"))
    # Only 080 succeeds. Each of 081..084 cancels this SAME handler.
    previous = []
    for i, limit in enumerate((15, 20, 30, 50, None)):
        terms = [*previous, f"ret#1 <= {limit}"] if limit else previous
        condition = " and ".join(terms)
        j = 2 if not i else 1 + 2*i
        _check(ops[j]["condition"] == condition
               and ops[j]["textKey"] == f"TEXT_LUCKMC118_03339_SYSTEM_000_08{i}")
        if i:
            _check(ops[j+1]["condition"] == condition and ops[j+1]["args"] == [])
        if limit is not None:
            previous.append(f"not (ret#1 <= {limit})")
    return dict(seq=2, op="probe", block="", sites=[dict(
        kind="probe", actor=5010000, instance=7980324, territory=817, position=point,
        scenes=[12], clips=[], fade=False, probeItem=2002554, radius=15)])


def _whistle(ctx, route, calls):
    from msq_steps import _target

    old = _one(route[3]["sites"])
    actor, instance, zone, pos = _target(ctx, ctx["definition"]["steps"][3], "eobj")
    _check((actor, instance, zone) == (2009892, 7928423, 817) and old["scenes"] == [23]
           and _one(calls[22]) == dict(kind="return", method="return", args=[], i=0)
           and math.dist(pos, _LEVEL[instance][:3]) < .001)
    table = json.loads(sites._zone_file(ctx, zone)[0].read_bytes())
    row = _one(v for v in table["eobjs"] if v["eobjBaseId"] == actor)
    _check(row["instanceId"] == instance and row["layer"] == "QST_LucKmc118"
           and row["evidence"]["position"] == "client-layout"
           and math.dist(row["position"], _LEVEL[7980324][:3]) < .001)
    point = _one(review_pops(ctx).values())["pin"]
    _check(point == (817, 7928432, "QST_LucKmc118", (582.942, 18.384, -58.986), 1.64506593))
    _, pop, _, position, yaw = point
    next_site = _one(route[4]["sites"])
    _check((next_site["actor"], next_site["instance"], next_site["scenes"]) == (1029554, 7928431, [32])
           and math.dist(position, _LEVEL[pop][:3]) < .001 and math.dist(position, next_site["position"]) < 3)
    site = sites.validate_site(ctx, "eobj", actor, instance, zone, pos, [22, 23])
    _check(site == dict(old, scenes=[22, 23], clips=[23]))
    move = dict(territory=zone, pop=pop, position=list(position), yaw=yaw)
    return dict(seq=3, op="wait", block="", sites=[dict(site, eventAction=30, move=move)])


def _probe_route(ctx, route):
    from msq_steps import _qualification, _script

    docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    raw, story, _, dispatch = docs
    _check(ctx["root"] == batch.ROOT and ctx["lane"] == "shb-2" and type(route) is list
           and _digest([*docs, route]) == _SOURCE and route[2] == batch.blocked(2, "objective-unknown"))
    for key, value in (("ITEM0", 2002554), ("ACTOR10", 5010000), ("LOC_MARKER_01", 7980324),
                       ("EOBJECT0", 2009892), ("EVENTACTION0", 30), ("POPRANGE0", 7928432)):
        _check(raw["defines"][key]["value"] == value ==
               _one(p["value"] for p in story["questParams"] if p["instruction"] == key))
    calls = sites._script(ctx)
    _qualification(ctx, 2)
    _qualification(ctx, 3)
    _script(ctx, [2, 23])
    _check([(n, _one(op["cutsceneIds"])) for n, ops in calls.items() for op in ops
            if op["method"] == "PlayCutScene"] == [(2, 2012), (23, 2013)]
           and [(v["scene"], v["role"]) for v in dispatch["unusedScenes"]] ==
           [(2, "cutscene"), (22, "empty-handler"), (41, "empty-handler"), (51, "empty-handler")])
    # Urianger's acceptance precedes movie 2012. The next listener is
    # Runar's ambient line 3. Emet-Selch gives the actual instructions in 4.
    old = _one(route[0]["sites"])
    _check(old["scenes"] == [0, 1] and _one(route[1]["sites"])["scenes"] == [4]
           and _one(op["speakerKey"] for op in calls[1] if op["method"] == "Talk") == "URIANGER"
           and _one(op["speakerKey"] for op in calls[3] if op["method"] == "Talk") == "RUNAR"
           and [op["textKey"].split("_")[-1] for op in calls[4] if op["method"] == "SystemTalk"] == ["064", "065"])
    offer = sites.validate_site(ctx, "npc", 1029249, 7927602, 817, old["position"], [0, 1, 2])
    _check(offer == dict(old, scenes=[0, 1, 2], clips=[2]))
    result = list(route)
    result[0] = dict(route[0], sites=[offer])
    result[2] = _lamp(ctx, calls[12])
    result[3] = _whistle(ctx, route, calls)
    _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
    return result


def probe_route(ctx, route):
    """Return the full projection for a probe-capable host, or None on drift."""
    try:
        if type(ctx["id"]) is int and ctx["id"] == 68875:
            return _probe_route(ctx, route)
    except _ERRORS:
        return None
    return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if ctx["id"] != 68875 or stage["seq"] not in (0, 2, 3):
            return False
        result = probe_route(ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
        return result is not None and any(s == stage and _digest(s) == _digest(stage) for s in result)
    except _ERRORS:
        return False


bind = probe_route
