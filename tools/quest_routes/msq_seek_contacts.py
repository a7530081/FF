"""67130. Keep the native menu cancellation, successful search and trade together."""
import json
import math

import msq_batch as batch
import msq_sites as sites
from msq_collection_chain import Report, _objective, _transaction, _voices
from msq_delivery import _check, _one, _reply
from msq_landing import _digest
from msq_report_trade import _hooks


# Raw script, story, XDEF, dispatch and unmodified route, including bystanders.
_SOURCE = "bae64ed17b1ab070f70eacc2feb402a7437cb496d40fc14606c4ef1aaa579dcc"
_ERRORS = (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, OverflowError)
_REPORT = Report(2001574, 4, 1012364, 5857542, "ACTOR5", "HONOROIT", 28)
_CRYSTALS = (2005412, 2005413, 2005414, 2005415, 2005416, 2005417, 2005492)


def _menu(ctx, script):
    from msq_steps import _target

    step, todo, _ = _objective(ctx, 2, [1012354], "talk")
    target = _target(ctx, step, "npc")
    interaction = _one(v for v in step["interactions"] if v["completesStep"])
    _check(target[:3] == (1012354, 5857463, 401) and todo["levels"] == [target[1]]
           and interaction["actorId"] == target[0] and interaction["scenes"] == [6]
           and interaction["nextSequenceOnComplete"] == 3 and _voices(script, 6) == {"EMMANELLAIN"})
    calls = script[6]
    menu = _one(v for v in calls if v["method"] == "Menu")
    cancel = _one(v for v in calls if v["method"] == "CancelEventScene")
    conditions = [None, "ret#5 == 1", "not (ret#5 == 1) and ret#5 == 2",
                  "not (ret#5 == 1) and not (ret#5 == 2)"]
    _check(menu["actor"] == cancel["actor"] == "quest" and menu["id"] == 5
           and not menu.get("condition") and len(menu["args"]) == len(menu["texts"]) == 4
           and [v.get("condition") for v in calls if v["method"] == "Talk"] == conditions
           and cancel["condition"] == conditions[-1] and not cancel["args"]
           and [v["actor"] for v in calls if v["method"] == "WalkOut"] == ["target", "$0"])
    # Answers 1 and 2 finish normally. The native handler cancels all others.
    # There is no server-side numeric answer in the scene return.
    _reply(_one(v for v in calls if v["method"] == "return"), [])
    site = sites.validate_site(ctx, "npc", *target, [6])
    _check(site["scenes"] == [6] and not site["fade"] and not site["clips"])
    return dict(seq=2, op="talk", sites=[dict(site, prompt="normal")], block="")


def _seek(ctx, script, prior):
    step, todo, _ = _objective(ctx, 4, [_CRYSTALS[0]], "interact-eobj")
    params = [(p["instruction"], p["value"]) for p in ctx["story"]["questParams"]]
    _check(params[6:9] == [("EOBJECT0", 2005412), ("EVENT_ACTION_SEEK_UPPER_LONG", 55), ("ITEM0", 2001574)]
           and params[10:12] == [("EOBJECT1", 2005413), ("EVENT_ACTION_SEEK_UPPER_MIDDLE", 54)]
           and ctx["raw"]["defines"]["EVENT_ACTION_SEEK_UPPER_LONG"]["value"] == 55
           and ctx["raw"]["defines"]["EVENT_ACTION_SEEK_UPPER_MIDDLE"]["value"] == 54)
    # The XDEF marks every system message non-completing. Only EOBJECT0
    # is an area-target in the native ToDo. The other six are present only.
    listeners = _one(v["listeners"] for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == 4)
    objects = [v for v in step["interactions"] if v["listenerKind"] == "eobj"]
    _check([(v["id"], v["role"]) for v in listeners if v["id"] in _CRYSTALS] ==
           [(actor, "present" if i else "area-target") for i, actor in enumerate(_CRYSTALS)]
           and _one(step["targetEobj"])["eobjId"] == 2005412
           and _one(_one(step["todos"])["textMacros"])["id"] == _REPORT.item)
    for i, (actor, n, entry) in enumerate(zip(_CRYSTALS, (12, 16, 18, 20, 22, 24, 26), objects, strict=True)):
        _check(entry["actorDefine"] == f"EOBJECT{i}" and entry["actorId"] == actor
               and entry["scenes"] == [n+1] and entry["pinned"])
        _reply(_one(script[n]), [])
        msg = _one(v for v in script[n+1] if v["method"] == "SystemTalk")
        _check(not msg.get("condition") and ("並沒有很多水" if i else "水泉湧而出") in msg["text"])
        _reply(_one(v for v in script[n+1] if v["method"] == "return"), [])
    hint = _one(todo["levelDetails"])
    table = json.loads(sites._zone_file(ctx, 401)[0].read_bytes())
    row = _one(v for v in table["eobjs"] if v["eobjBaseId"] == 2005412)
    _check(row["layer"] == "QST_HeaVna115" and row["instanceId"] == prior["instance"] == 5857545
           and prior["actor"] == 2005412 and prior["scenes"] == [13]
           and hint["levelId"] == 5857726 and hint["territoryId"] == prior["territory"] == 401
           and hint["levelType"] == 51 and math.dist(row["position"], hint["position"]) < hint["radius"])
    site = sites.validate_site(ctx, "eobj", 2005412, 5857545, 401, prior["position"], [12, 13])
    _check(site["scenes"] == [12, 13] and not site["fade"] and not site["clips"])
    # TC EventAction 55 takes 10 s. No 5 s action 54 may grant the crystal.
    return dict(seq=4, op="wait", sites=[dict(site, eventAction=55)], block="")


def _report(ctx, script):
    from msq_steps import _qualification, _target

    _qualification(ctx, 255)
    step = ctx["definition"]["steps"][-1]
    target = _target(ctx, step, "npc")
    trade = _one(v for v in step["interactions"] if v["completesStep"])
    first, next_scene = trade["playPlan"]
    when = next_scene["when"]
    _check(target[:3] == (_REPORT.actor, _REPORT.instance, 401) and trade["actorId"] == target[0]
           and trade["actorDefine"] == _REPORT.define and trade["handsOverItems"]
           and _one(trade["tradeItems"])["eventItemId"] == _REPORT.item
           and first["scene"] == next_scene["playAfter"] == 28 and next_scene["scene"] == 29
           and (when["returnIndex"], when["op"], when["value"]) == (0, "==", 1))
    _transaction(ctx, script, _REPORT, 29)
    held = _hooks(ctx, _REPORT.item, _REPORT.first, _REPORT.define)
    site = sites._location(ctx, False, [28, 29])
    _check(held == 255 and site == sites.validate_site(ctx, "npc", *target, [28, 29])
           and not site["clips"] and not site["fade"])
    site.update(eventItem=_REPORT.item, heldFrom=held, rewardScene=29)
    return dict(seq=255, op="complete", sites=[site], block="")


def bind(ctx, route):
    """Expose the three reviewed changes atomically, leaving all other stages alone."""
    try:
        if type(ctx["id"]) is not int or ctx["id"] != 67130 or type(route) is not list:
            return None
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(ctx["root"] == batch.ROOT and _digest(docs + [route]) == _SOURCE
               and route[2] == batch.blocked(2, "scene-choice")
               and route[-1] == batch.blocked(255, "site-report-handover"))
        script = sites._script(ctx)
        result = list(route)
        result[2] = _menu(ctx, script)
        result[4] = _seek(ctx, script, _one(route[4]["sites"]))
        result[-1] = _report(ctx, script)
        _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    """Only certify exact, changed stages against the original route."""
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if ctx["id"] == 67130 and type(seq) is int and seq in (2, 4, 255):
            base = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
            result = bind(ctx, base)
            return result is not None and _digest(result[-1 if seq == 255 else seq]) == _digest(stage)
    except _ERRORS:
        pass
    return False
