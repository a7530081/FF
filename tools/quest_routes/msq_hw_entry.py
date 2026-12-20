"""TC Heavensward gateways. Travel on confirmation, then run the zone listener."""
from typing import NamedTuple

import msq_batch as batch
import msq_sites as sites
from msq_arrival import LISTENER
from msq_delivery import _check, _one, _reply, _SEQ
from msq_landing import _digest, review_pops


class _Entry(NamedTuple):
    source: str  # Raw quest, story, XDEF, dispatch and original route.
    talks: tuple  # (actor, placement, source territory, scene), guard last.
    listener: int
    scene: int
    movies: tuple
    pin: tuple
    terrain: tuple


# NPCs and listener slots agree with RunService.HwGateway and QuestHost.
# The two Level 51 map hints stay at the guards. Destination coordinates
# come from the quest-specific Level 40 PopRange and the TC scene marker.
_ENTRIES = {
    67116: _Entry(
        "c46e1e3d021ef32dde21f789ecce9df8a2ed40ff410dcc831c90e4568d73304b",
        ((1012308, 5851848, 395, 2), (1012309, 5851901, 155, 5)), 6, 8, (786, 787),
        (418, 5851918, "QST_HeaVna101", (-1.15, 1.328, 93.702), -2.48711657),
        ("r2t1", "bg/ex1/01_roc_r2/twn/r2t1", "town", "served-index",
         "bb2f455db2dbd56e34f005df5f89d5d7642fa4ca73d6736b44c60e533f1f7783")),
    67119: _Entry(
        "edba73b03e025a73087b51ebb81cbf69c096ea93f00a5c38a851b6d9b9d65aa3",
        ((1012331, 5857233, 418, 2),), 2, 4, (791,),
        (397, 5856605, "QST_HeaVna104", (475.0, 225.002, 798.0), -3.14159257),
        ("r2f1", "bg/ex1/01_roc_r2/fld/r2f1", "field", "served-index",
         "624d96c932ecbf3b6036ab89ca271a4083653972a04f19141ea9cee82550a7be")),
}
_ERRORS = (KeyError, ValueError, TypeError, IndexError, AttributeError, OverflowError, OSError)


def _interaction(ctx, seq, actor, scene, trigger):
    row = _one(v for v in ctx["dispatch"]["interactions"]
               if v["sequence"] == seq and v["actor"]["id"] == actor)
    _check(row["headScene"] == scene and row["trigger"] == trigger)
    return row


def _talk(ctx, seq, contact, guard):
    actor, instance, territory, scene = contact
    step = ctx["definition"]["steps"][seq]
    npc = _one(step["targetEnpc"])
    _check(step["type"] == "talk" and step["kinds"] == ["talk"]
           and (npc["enpcBaseId"], npc["levelRow"], npc["territoryId"]) == contact[:3])
    row = _interaction(ctx, seq, actor, scene, "talk")
    site = sites.validate_site(ctx, "npc", actor, instance, territory, npc["position"], [scene])
    _check(not site["fade"] and not site["clips"])
    if guard:
        ask, cancel, end = sites._script(ctx)[scene][-3:]
        _check(row["confidence"] == "order-exact" and npc["role"] == "area-target"
               and ask["method"] == "YesNo" and ask["args"][-1] == {"define": "DEFAULT_NO"}
               and cancel["method"] == "CancelEventScene" and cancel["condition"] == f"ret#{ask['id']} == false")
        _reply(end, [])
        site["prompt"] = "direct"
    return site


def _arrival(ctx, entry, seq):
    raw, story = ctx["raw"], ctx["story"]
    step = ctx["definition"]["steps"][seq]
    guard = entry.talks[-1]
    hint = _one(step["areaRows"])
    _check(step["type"] == "unknown" and step["kinds"] == ["talk", "zone-arrival"]
           and hint["levelType"] == 51 and hint["territoryId"] == guard[2]
           and _one(step["targetEnpc"])["levelRow"] == guard[1]
           and not story["content"]["questBattles"] and not story["content"]["instanceContent"])
    order = [(s["seq"], v) for s in story["objectives"]["sequences"] for v in s["listeners"]]
    number, listener = order[entry.listener]
    row = _interaction(ctx, seq, LISTENER, entry.scene, "duty-entry")
    _check(number == seq and listener["id"] == LISTENER and listener["role"] == "content-result"
           and listener["todoIndex"] == seq - 1 and listener["uint8A"] == 15
           and row["actor"]["listenerRow"] == entry.listener and row["confidence"] == "order-exact")
    condition = " and ".join([f"not ({_SEQ} == SEQ_{n})" for n in range(1, seq)]
                             + [f"{_SEQ} == SEQ_{seq}", "p3 == BASE_ID_TERRITORY_TYPE"])
    for hook in ("IsAcceptEvent", "IsAnnounce"):
        _reply(_one(v for v in raw["hooks"][hook]["steps"] if v.get("condition") == condition), [True], condition)
    body = sites._script(ctx)[entry.scene]
    _check(body[0]["method"] == "BeginCutScene" and body[-2]["method"] == "EndCutScene"
           and tuple(_one(v["cutsceneIds"]) for v in body if v["method"] == "PlayCutScene") == entry.movies)
    _reply(body[-1], [])

    zone, pop, layer, point, yaw = entry.pin
    terrain = review_pops(ctx, pop)[pop]
    dest = _one(story["content"]["territoryParams"])
    _check(terrain["pin"] == entry.pin and terrain["terrain"] == entry.terrain
           and pop == raw["defines"]["POPRANGE0"]["value"] and layer == "QST_" + raw["nativeId"].split("_")[0]
           and guard[2] != zone == dest["territoryId"] == raw["defines"]["TERRITORYTYPE0"]["value"]
           and dest["bg"] == f"{entry.terrain[1][3:]}/level/{entry.terrain[0]}")
    move = dict(territory=zone, pop=pop, position=list(point), yaw=yaw)
    site = dict(kind="arrival", actor=LISTENER, instance=pop, territory=zone, position=list(point),
                scenes=[entry.scene], clips=[entry.scene], fade=False)
    return move, site


def bind(ctx, route):
    from msq_steps import _qualification

    try:
        if type(ctx["id"]) is not int or ctx["id"] not in _ENTRIES or type(route) is not list:
            return None
        entry = _ENTRIES[ctx["id"]]
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(ctx["root"] == batch.ROOT and _digest(docs + [route]) == entry.source)
        arrival = len(entry.talks) + 1
        for seq in range(1, arrival + 1):
            _check(route[seq] == batch.blocked(seq, "journey-required"))
            _qualification(ctx, seq)
        move, destination = _arrival(ctx, entry, arrival)
        _check(_one(route[arrival + 1]["sites"])["territory"] == move["territory"])
        result = list(route)
        for seq, contact in enumerate(entry.talks, 1):
            guard = seq == arrival - 1
            site = _talk(ctx, seq, contact, guard)
            if guard:
                site["move"] = move
            result[seq] = dict(seq=seq, op="talk", sites=[site], block="")
        result[arrival] = dict(seq=arrival, op="arrival", sites=[destination], block="")
        _check(not any(s["block"] for s in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if type(ctx["id"]) is int and ctx["id"] in _ENTRIES:
            seq = stage["seq"]
            if type(seq) is int and 1 <= seq <= len(_ENTRIES[ctx["id"]].talks) + 1:
                result = bind(ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
                return result is not None and stage == result[seq] and _digest(stage) == _digest(result[seq])
    except _ERRORS:
        pass
    return False
