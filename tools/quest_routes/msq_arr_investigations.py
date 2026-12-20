"""Four ARR investigations from the TC trial catalog and arr_events.SCENES.

Keep the scene order and object identities used by Search65956Scene, ForkScene,
CrateTrade and BanquetScene. The two waits at the railway share a position.
"""
from math import dist

import msq_batch as batch
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_landing import _digest


# Raw handlers, Quest, trial definition, dispatch and the unmodified input route.
_SOURCES = {
    65956: "7cead439fd4eb0a539d90e42ab2940844d151f4a7e3915e91d30c1269866e3b7",
    65960: "f86403d7390283a04a191205eded83e61d0686891573f7549404475989181394",
    65901: "38102fc0675450f9c4a2113a635b611ed3f685036767aa5639a3216e8733ebe9",
    65962: "8edced066d73dcf4a53938469a08ede233072889cf0888b5604114815b5cc906",
}
# Sequence -> operation, object/NPC, Level row, scenes. Action and CastTime by Level row.
_STEPS = {
    65956: {1: ("wait", 2005060, 5607483, (3,)), 3: ("talk", 1010979, 5607484, (6,))},
    65960: {1: ("talk", 1010988, 5607545, (2,)), 2: ("wait", 2005068, 5607547, (3, 4))},
    65901: {1: ("wait", 2005113, 5581649, (5,)), 2: ("deliver", 1010850, 5578497, (9, 10))},
    65962: {2: ("wait", 2005069, 5608173, (8,)), 3: ("wait", 2005070, 5608174, (12,)),
            4: ("wait", 2005072, 5572886, (16,)), 255: ("complete", 1001353, 3146810, (19, 20))},
}
_CASTS = {5607483: (41, 10), 5607547: (56, 5), 5581649: (2, 2),
          5608173: (12, 5), 5608174: (13, 10), 5572886: (20, 1)}
_ERRORS = (ValueError, KeyError, IndexError, TypeError, AttributeError, OverflowError, OSError)


def _parameter(ctx, key, value):
    _check(ctx["raw"]["defines"][key]["value"] == value ==
           _one(v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == key))


def _trade(ctx, site, entry, seq):
    pickup, item = {65901: (1, 2001498), 65962: (4, 2001545)}[ctx["id"]]
    _parameter(ctx, "ITEM0", item)
    trade = _one(entry["tradeItems"])
    confirm = entry["playPlan"][1]["when"]
    _check(entry["handsOverItems"] and trade["eventItemId"] == item and trade.get("count", 1) == 1
           and (confirm["returnIndex"], confirm["op"], confirm["value"]) == (0, "==", 1)
           and entry["scenes"][0]["handsOverItems"] and entry["scenes"][1]["reward"] == (seq == 255))
    # GetEventItems names the slot during pickup. CrateTrade and BanquetScene
    # credit one item only after that scene has finished on the host.
    _check([(v["sequence"], v["items"]) for v in ctx["dispatch"]["eventItemVars"]] ==
           [(n, [dict(define="ITEM0", eventItemId=item, var="UI8BH")]) for n in (pickup, seq)])
    site["eventItem"] = item
    if seq == 255:
        site.update(heldFrom=255, rewardScene=20)


def _stage(ctx, step, following, actions):
    from msq_steps import _qualification

    seq = step["seq"]
    op, actor, row, scenes = _STEPS[ctx["id"]][seq]
    if seq != 255:
        _qualification(ctx, seq)
    kind = "eobj" if op == "wait" else "npc"
    target = _one(step["targetEobj" if kind == "eobj" else "targetEnpc"])
    zone = target["territoryId"]
    entry = _one(v for v in ctx["dispatch"]["interactions"] if v["sequence"] == seq)
    interaction = _one(step["interactions"])
    _parameter(ctx, entry["actor"]["define"], actor)
    _check(actor == target["eobjId" if kind == "eobj" else "enpcBaseId"] == entry["actor"]["id"]
           == interaction["actorId"] and entry["actor"]["listenerKind"] == kind
           and row == target["levelRow"] and entry["placement"] == interaction["placement"]
           == dict(territoryId=zone, levelRow=row) and entry["stepType"] == step["type"]
           and entry["nextSequenceOnComplete"] == following and entry["completesStep"]
           and not entry["startsQuestBattle"] and entry["playPlan"] == interaction["playPlan"]
           and tuple(v["scene"] for v in entry["playPlan"]) == scenes)
    todo = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == seq)
    local = _one(step["todos"])
    _check(local["qty"] == 1 and all(local[k] == todo[k] for k in ("qty", "index", "text")))
    level = _one(todo["levelDetails"])
    _check(level["territoryId"] == zone)
    # The hint circles for the crate and Tataru are not interactable Level rows.
    if level["levelType"] == 51:
        _check((ctx["id"], seq, level["levelId"]) in ((65901, 1, 5581546), (65956, 3, 5607486))
               and level["object"] == 0 and dist(level["position"], target["position"]) <= level["radius"])
    else:
        _check((level["object"], level["levelId"]) == (actor, row)
               and dist(level["position"], target["position"]) < .002)
    site = sites.validate_site(ctx, kind, actor, row, zone, target["position"], scenes)
    _check(site["scenes"] == list(scenes) and site["fade"] == entry["needsFadeOrZoneMove"]
           and site["clips"] == [v["scene"] for v in entry["scenes"] if v["isCutscene"]])
    if op == "wait":
        action, duration = _CASTS[row]
        record = _one(v for v in actions if v["id"] == action)
        use = _one(v for v in record["uses"] if v["quest"] == ctx["id"])
        _parameter(ctx, use["symbol"], action)
        _check(step["eventActionId"] == action and step["eventAction"] == record["row"]
               and record["row"]["CastTime"] == duration)
        site["eventAction"] = action
    if op in ("deliver", "complete"):
        _trade(ctx, site, entry, seq)
    return dict(seq=seq, op=op, sites=[site], block="")


def bind(ctx, route):
    """Return a complete route or leave every originally blocked step closed."""
    try:
        qid = ctx["id"]
        if type(qid) is not int or qid not in _STEPS or type(route) is not list:
            return None
        _check(ctx["root"] == batch.ROOT and ctx["definition"]["sceneMapFile"] == f"trial/scenes/{qid}.json")
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(_digest(docs + [route]) == _SOURCES[qid])
        actions = batch.read(ctx["root"], "work/codex/lookups/05-event-actions.json")["declared_parameter_ids"]
        result = list(route)
        for i, step in enumerate(ctx["definition"]["steps"]):
            if step["seq"] in _STEPS[qid]:
                _check(route[i]["op"] == "blocked")
                following = route[i+1]["seq"] if step["seq"] != 255 else None
                result[i] = _stage(ctx, step, following, actions)
        _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if type(seq) is int and seq in _STEPS.get(ctx["id"], ()):
            route = bind(ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
            if route:
                expected = _one(v for v in route if v["seq"] == seq)
                return stage == expected and _digest(stage) == _digest(expected)
    except _ERRORS:
        pass
    return False
