"""67774. Two visits to the guard, separated by Hilda's hand-over."""
import math

import msq_batch as batch
import msq_delivery as delivery
import msq_landing as landing
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_room_routes import _line, _movie
from msq_single_contact import _announce


# Raw handlers and hooks, Quest, definition, inferred dispatch and untouched stages.
_PIN = "8f03ce1bbb6529c65118dcbb9042eb8116eb0a4e86e8564543985abea628181e"
_ERRORS = (KeyError, ValueError, TypeError, OSError, AttributeError, IndexError, OverflowError)
_POINTS = ((428, 5821838, "QST_WARP_01", (-0.007, 0.014, 7.578), 3.14159265),
           (418, 5827491, "QST_WARP_01", (111.128, 24.383, -8.102), -0.20859304))


def _visit(ctx, route, calls, guard):
    # On the first visit the guard actually returns a boolean. Only his
    # positive reply leads into 428. Scene 4 ends inside, before the talk
    # outside with Thancred. Both destinations have reviewed planevent rows.
    room, street = (_one(route[i]["sites"]) for i in (1, 2))
    _check((room["actor"], room["instance"], room["territory"]) == (1013183, 5861241, 428)
           and room["scenes"] == [4] and room["fade"] and not room["clips"]
           and [v["method"] for v in calls[4][-5:]] ==
           ["FadeOut", "WaitForFade", "Wait", "Skip", "return"]
           and (street["actor"], street["instance"], street["territory"]) == (1016583, 6185296, 418))
    rows = _one(v["listeners"] for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == 1)
    _check([(v["id"], v["role"], v["todoIndex"]) for v in rows[:2]] ==
           [(room["actor"], "target", 0), (guard[0], "present-indexed", 0)])
    _line(ctx, calls[5], "TEMPLEKIGHTGATE_000_030", "艾默里克總騎士長")
    _line(ctx, calls[5], "Q1_000_031", "總騎士長室", "YesNo")
    _check([v["args"] for v in calls[5] if v["method"] == "return"] == [[{"result": 4}], []]
           and calls[5][-3]["id"] == 4 and calls[5][-3]["method"] == "YesNo")
    pins = tuple(v["pin"] for v in landing.review_pops(ctx).values())
    _check(pins == _POINTS and math.dist(pins[1][3], street["position"]) < 6)
    entry, exit_move = (dict(territory=z, pop=p, position=list(pos), yaw=yaw)
                        for z, p, _, pos, yaw in pins)
    gate = sites.validate_site(ctx, "npc", *guard, [5])
    _check(not gate["clips"] and not gate["fade"])
    return dict(route[1], departure=dict(gate, move=entry), sites=[dict(room, move=exit_move)])


def _delivery(ctx, calls):
    from msq_steps import _target
    step = ctx["definition"]["steps"][4]
    target = _target(ctx, step, "npc")
    group = [v for v in ctx["dispatch"]["interactions"] if v["sequence"] == 4]
    link = _one(v for v in step["interactions"] if v["completesStep"])
    delivery._listener(ctx, step, group, target, False)
    item = delivery._item(ctx, step, 5, group[0], link, False)
    _check(target[:3] == (1012251, 5860637, 418) and item == 2001945
           and link["actorDefine"] == "ACTOR8" and link["scenes"] == [18, 19]
           and link["playPlan"] == group[0]["playPlan"] and link["nextSequenceOnComplete"] == 5)
    # Only the accepted hand-over returns [1]. The second speaker is bound
    # here in the Brume, distinct from the other Thancred at the report.
    _line(ctx, calls[13], "LUCIA_000_146", "將信件交給希爾妲")
    trade, success, cancel = calls[18][-3:]
    _check(trade["method"] == "NpcTrade" and trade["id"] == 11
           and trade["args"] == [{"define": "NPC_TRADE_INVENTORY_MODE_EVENT"}, None, None, 1])
    delivery._reply(success, [{"result": 11}], "ret#11 == 1")
    delivery._reply(cancel, [])
    bound = ctx["raw"]["defines"]["LOC_ACTOR10"]["value"]
    actor = _one(v for v in ctx["definition"]["sceneActors"] if v["levelRow"] == bound)
    _check(bound == 6184909 and actor["enpcBaseId"] == group[2]["actor"]["id"] == 1016584
           and actor["territoryId"] == 418 and calls[19][0]["args"] == [{"define": "LOC_ACTOR10"}]
           and [(v["actor"], v["speakerKey"]) for v in calls[19] if v["method"] == "Talk"] ==
           [("target", "HILDA")] * 2 + [("$0", "THANCRED")] * 2)
    site = sites.validate_site(ctx, "npc", *target, [18, 19])
    _check(not site["clips"] and not site["fade"])
    return dict(seq=4, op="deliver", block="", sites=[dict(site, eventItem=item)])


def _film(ctx, calls, guard):
    # Here No cancels locally. A normal empty reply continues to the movie
    # in the same event. No second boolean return or playable room transfer.
    _line(ctx, calls[30], "TEMPLEKIGHTGATE_000_221", "各位請進")
    _line(ctx, calls[30], "Q3_000_223", "總騎士長室", "YesNo")
    ask, cancel, result = calls[30][-3:]
    _check(ctx["dispatch"]["unusedScenes"] == [dict(scene=30, role="talk")]
           and ask["method"] == "YesNo" and ask["id"] == 8
           and cancel["method"] == "CancelEventScene" and cancel["condition"] == "ret#8 == false"
           and result["method"] == "return" and not result["args"])
    _movie(ctx, calls[31], 1149)
    site = sites.validate_site(ctx, "npc", *guard, [30, 31])
    _check(site["clips"] == [31] and not site["fade"])
    return dict(seq=6, op="talk", block="", sites=[dict(site, prompt="normal")])


def bind(ctx, route):
    try:
        if type(ctx["id"]) is not int or ctx["id"] != 67774:
            return None
        from msq_steps import _qualification, _target, _verify_hook
        _check(ctx["lane"] == "hw-4" and type(route) is list and
               landing._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")] + [route]) == _PIN)
        for seq in (1, 4, 6):
            _qualification(ctx, seq)
            if seq != 4:
                names = [v["actor"]["define"] for v in ctx["dispatch"]["interactions"] if v["sequence"] == seq]
                _verify_hook(ctx["raw"], seq, names)
                _announce(ctx["raw"], seq, names)
        guard = _target(ctx, ctx["definition"]["steps"][6], "npc")
        _check(guard[:3] == (1011223, 5820725, 418))
        calls = sites._script(ctx)
        out = list(route)
        out[1] = _visit(ctx, route, calls, guard)
        out[4] = _delivery(ctx, calls)
        out[6] = _film(ctx, calls, guard)
        _check(not any(st["block"] for st in out) and not batch.unbound_content(ctx, out))
        return out
    except _ERRORS:
        return None


def matches(ctx, stage):
    try:
        if ctx["id"] != 67774 or stage["seq"] not in (1, 4, 6):
            return False
        from msq_steps import make_steps
        result = bind(ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
        return result is not None and landing._digest(stage) == landing._digest(result[stage["seq"]])
    except _ERRORS:
        return False
