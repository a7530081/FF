"""TC 68022, underwater instrument, timed pickup and one-stone report.

The Level 51 search hint is deliberately separate from the script's Level 5
point. The item hook changes quantity fields after the search. The trade
hook, rather than every displayed item, determines the actual payment.
"""
import json
import math

import msq_batch as batch
import msq_sites as sites
from msq_delivery import _branch, _check, _one, _reply, _LOOP, _SEQ
from msq_landing import _digest
from msq_report_trade import _listener, _transaction


# Script, Quest, XDEF, dispatch and pre-review route. Reject source drift.
_SOURCE = "d2da3c2c684a08352931627cee3c6ebe033d6bacd897fe355189603f92dde385"
_POINT = [-220.657, -192.474, 221.541]
_LAMP = 2002243
_STONE = 2002095


def _items(ctx):
    hooks = ctx["raw"]["hooks"]
    *entries, end = hooks["GetEventItems"]["steps"]
    _reply(end, [])
    fields = []
    for i, (seq, call) in enumerate(zip((0, 1, 2, 3, 255), entries, strict=True)):
        # The lamp remains visible in UI8BL after use. UI8BH can now
        # represent a stone, but the pickup still has to finish first.
        items = [("ITEM1", _STONE, "UI8BH"), ("ITEM0", _LAMP, "UI8BL")] if seq >= 3 else [
            ("ITEM0", _LAMP, "UI8BH")]
        args = []
        for key, _, field in items:
            args.extend([{"define": key}, {"expr": f"p1:GetQuest{field}(p0:GetQuestId())"}, seq == 2])
        _reply(call, args, _branch(_SEQ, i, finish=seq == 255))
        fields.append(dict(sequence=seq, label="client-lua-static",
                           items=[dict(define=k, eventItemId=n, var=v) for k, n, v in items]))
    _check(ctx["definition"]["items"]["eventItemVars"] == ctx["dispatch"]["eventItemVars"] == fields)
    usable, deny, end = hooks["IsEventItemUsable"]["steps"]
    _reply(usable, [True], _SEQ + " == SEQ_2 and p2:GetBaseId() == ACTOR6 and p3 == ITEM0")
    _reply(deny, [False])
    _reply(end, [])
    for seq, item in ((2, _LAMP), (3, _STONE), (255, _STONE)):
        step = _one(s for s in ctx["definition"]["steps"] if s["seq"] == seq)
        todo = _one(step["todos"])
        macro = _one(todo["textMacros"])
        _check(todo["qty"] == 1 and macro["sheet"] == "EventItem" and macro["id"] == item)


def _probe(ctx, ops):
    step = ctx["definition"]["steps"][2]
    hint = _one(step["areaRows"])
    _check(step["kinds"] == ["other:special"] and hint["territoryId"] == 613
           and (hint["levelRow"], hint["levelType"], hint["radius"]) == (6830083, 51, 203)
           and math.dist(hint["position"], _POINT) + 9 < hint["radius"])
    target = _one(d for d in ctx["dispatch"]["interactions"] if d["sequence"] == 2
                  and d["actor"]["id"] == 5010000)
    _check(target["actor"]["define"] == "ACTOR6" and target["actor"]["condition"] == [2, 613]
           and target["actor"]["listenerRow"] == 6 and target["headScene"] == 7)
    _reply(_one(c for c in ctx["raw"]["hooks"]["IsAcceptEvent"]["steps"]
                if c.get("condition") == _branch(_SEQ, 2) + " and p3 == ACTOR6"),
           [True], _branch(_SEQ, 2) + " and p3 == ACTOR6")
    _check([v["method"] for v in ops] == ["LoadMovePosition", "Distance", "SystemTalk"]
           + ["SystemTalk", "CancelEventScene"] * 4 + ["return"]
           and ops[0]["args"] == ops[1]["args"] == [{"define": "LOC_MARKER_01"}]
           and ops[1]["id"] == 1 and ops[1]["actor"] == "player")
    previous = []
    for i, limit in enumerate((9, 15, 23, 40, None)):
        condition = " and ".join(previous + ([f"ret#1 <= {limit}"] if limit else []))
        j = 2 if not i else 1 + 2*i
        _check(ops[j]["condition"] == condition
               and ops[j]["textKey"] == f"TEXT_STMBDA310_02486_SYSTEM_000_{94-i:03d}")
        if i:
            _check(ops[j+1]["condition"] == condition and ops[j+1]["args"] == [])
        if limit:
            previous.append(f"not (ret#1 <= {limit})")
    _reply(ops[-1], [])
    return dict(seq=2, op="probe", block="", sites=[dict(
        kind="probe", actor=5010000, instance=6980248, territory=613, position=_POINT.copy(),
        scenes=[7], clips=[], fade=False, probeItem=_LAMP, radius=9)])


def _pickup(ctx, script):
    from msq_steps import _target

    obj = _one(t for t in _listener(ctx, 3) if t["completesStep"])
    _check(obj["actor"]["define"] == "EOBJECT0" and obj["actor"]["listenerRow"] == 11
           and obj["headScene"] == 14 and obj["nextSequenceOnComplete"] == 255)
    actor, instance, zone, pos = _target(ctx, ctx["definition"]["steps"][3], "eobj")
    _check((actor, instance, zone, pos) == (2007920, 6830082, 613, _POINT))
    placed = _one(v for v in json.loads(sites._zone_file(ctx, zone)[0].read_bytes())["eobjs"]
                  if v["eobjBaseId"] == actor)
    _check(placed["instanceId"] == instance and placed["layer"] == "QST_StmBda310"
           and placed["evidence"]["position"] == "client-layout"
           and math.dist(placed["position"], pos) < .001)
    # Inferred ordering, as in 68875. The dispatch assigns 14 and leaves
    # the adjacent empty 13 unused. The only action parameter follows
    # EOBJECT0. The exact client event order still needs a live check.
    _check(ctx["dispatch"]["unusedScenes"] == [{"scene": 13, "role": "empty-handler"}])
    for n in (13, 14):
        _reply(_one(script[n]), [])
    params = [p["instruction"] for p in ctx["story"]["questParams"]]
    _check(params[params.index("EOBJECT0")+1] == "EVENTACTION0"
           and [k for k in params if k.startswith("EVENTACTION")] == ["EVENTACTION0"])
    actions = batch.read(ctx["root"], "work/codex/lookups/05-event-actions.json")["declared_parameter_ids"]
    action = _one(v["row"] for v in actions if v["id"] == 2)
    _check(action["Name"] == "實行" and action["CastTime"] == 2)
    site = sites.validate_site(ctx, "eobj", actor, instance, zone, pos, [13, 14])
    _check(not site["fade"] and not site["clips"])
    return dict(seq=3, op="wait", block="", sites=[dict(site, eventAction=2)])


def _report(ctx, script):
    from msq_steps import _target

    # The generated display list also contains ITEM0. The trade function
    # has only ITEM1 x1 and returns success exclusively for ret#13 == 1.
    hooks = ctx["raw"]["hooks"]
    row, end = hooks["getNpcTradeItemInfo"]["steps"]
    _reply(row, [{"expr": "{1={1=ITEM1, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]"}],
           _branch("p2", 4, finish=True) + " and p3 == ACTOR2")
    _reply(end, [])
    first, second, result, end = hooks["GetNpcTradeItems"]["steps"]
    for i, op in enumerate((first, second)):
        _check(op["method"] == "getNpcTradeItemInfo" and op["id"] == i and op["actor"] == "p0"
               and op["args"] == [_LOOP, {"param": 1}, {"param": 2}]
               and op["condition"] == _branch("p1", 4, finish=True) + " and p2 == ACTOR2"
               + " and for loop" * (i+1))
    _reply(result, [{"expr": "{1=ret#1[?loop-var]}"}])
    _reply(end, [])
    entry = _one(t for t in _listener(ctx, 255) if t["completesStep"])
    _check(entry["actor"]["define"] == "ACTOR2" and entry["headScene"] == 19
           and [v["scene"] for v in entry["scenes"]] == [19, 20])
    _transaction(ctx, script, 19, "ALISAIE", entry)
    actor, instance, zone, pos = _target(ctx, ctx["definition"]["steps"][-1], "npc")
    _check((actor, instance, zone) == (1019978, 6830086, 613))
    site = sites.validate_site(ctx, "npc", actor, instance, zone, pos, [19, 20])
    _check(not site["fade"] and not site["clips"])
    return dict(seq=255, op="complete", block="", sites=[dict(
        site, rewardScene=20, eventItem=_STONE, heldFrom=255)])


def _route(ctx, route):
    from msq_steps import _qualification

    docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    _check(ctx["root"] == batch.ROOT and ctx["lane"] == "sb-2" and type(route) is list
           and _digest([*docs, route]) == _SOURCE)
    for key, value in (("ACTOR2", 1019978), ("ACTOR6", 5010000), ("ITEM0", _LAMP), ("ITEM1", _STONE),
                       ("LOC_MARKER_01", 6980248), ("EOBJECT0", 2007920), ("EVENTACTION0", 2)):
        _check(ctx["raw"]["defines"][key]["value"] == value ==
               _one(p["value"] for p in ctx["story"]["questParams"] if p["instruction"] == key))
    for seq in (2, 3, 255):
        _qualification(ctx, seq)
    _items(ctx)
    script = sites._script(ctx)
    result = [*route[:2], _probe(ctx, script[7]), _pickup(ctx, script), _report(ctx, script)]
    _check(not batch.unbound_content(ctx, result) and not any(s["block"] for s in result))
    return result


def bind(ctx, route):
    try:
        if type(ctx["id"]) is int and ctx["id"] == 68022:
            return _route(ctx, route)
    except (AttributeError, IndexError, KeyError, OSError, OverflowError, TypeError, ValueError):
        return None
    return None
