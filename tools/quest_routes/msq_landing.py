"""Reviewed MSQ movements. Positions come from Quest/Level, never a client request.

Quest associations are inferred from local script, phase and placement evidence.
The host must still authorize the character and check collision before moving.
"""
import hashlib
import json
import math
from pathlib import Path

import msq_batch as batch
from msq_sites import validate_site


# Quest -> native name, territory, bg, planevent layer, reviewed terrain manifest,
# SHA-256 of its markers.json and ordered (Level row, Level position, marker yaw).
# Marker data is local-only. The independent test joins these pins to the actual
# matrices where available. Clean checkouts only need the reviewed manifests.
_MARKERS = {
    68008: ('StmBda203_02472', 639, 'e3e1', 'QST_StmBda203', 'msq-packs',
            'a1da108a7ebedb8543ff638c4a200bfb7e242db3f5fcc922d1017bf60b355043',
            ((6843443, (-0.008, 0.024, 3.98), 3.12762737),)),
    68860: ('LucKmc103_03324', 817, 'n4f5', 'QST_LucKmc103_002', 'packs',
            '6f8ff2d1345cc9f6769381ea0a0fc3ad8a3185072a6fc5d960ed3df2225db744',
            ((7926739, (-720.692, 9.184, 681.794), 1.82106104), (7926696, (-38.773, -18.9, 334.302), 0.57843332))),
    69595: ('LucKmk102_04059', 402, 'a2f2', 'QST_LucKmk102_004', 'msq-packs',
            '8e10655e6436ea343057d17303e9e282758294fdad00764218dba76a34502783',
            ((8659079, (-519.131, -104.109, 142.463), -1.14554285),)),
    69904: ('AktKma112_04368', 957, 'm5f1', 'QST_AktKma112', 'msq-packs',
            'a0d65a7d3f1360d070addfa91869f907fc4d5515b3e3053a7ff9faa1407de75d',
            ((8949590, (193.792, 9.974, 591.596), 2.33759386),)),
    69944: ('AktKmc110_04408', 962, 'k5t1', 'QST_AktKmc110_004', 'packs',
            '5e77c5dbd06480531375dc3c48e17133e42717d8ffc6fb2216d706b3abeff5ff',
            ((8951429, (0.429, 2.511, -78.139), 0.0),)),
    70212: ('AktKmj107_04676', 957, 'm5f1', 'QST_AktKmj107', 'msq-packs',
            'a0d65a7d3f1360d070addfa91869f907fc4d5515b3e3053a7ff9faa1407de75d',
            ((9553543, (-211.512, 15.155, 462.284), -2.49265758),)),
    70401: ('KinGma106_04865', 1188, 'y6f2', 'QST_KinGma106', 'packs',
            'cb0cd22d1cb63d7a4d7fcc068e11e84d430ef05e7046f3b961e6e1334d59f88e',
            ((10312802, (-288.687, 11.297, -793.984), -0.4019221),)),
    70407: ('KinGma112_04871', 1187, 'y6f1', 'QST_KinGma112', 'packs',
            '337a2caf4d38aa8d5a8eadd954aea8530b25295c6b329c5cd90fbc97df659e31',
            ((10265410, (495.339, -135.874, -390.49), -1.47966361), (10265411, (377.272, -156.296, -387.936), -1.93496587))),
    70432: ('KinGmb117_04896', 1185, 'y6t1', 'QST_KinGmb117', 'packs',
            'ef28ac06c884e58189a6d3a1e2f245ece0594fe2ff22349fb16f7c9149789a34',
            ((10306272, (-200.654, -14.999, 302.36), -0.00084934),)),
    70464: ('KinGmd117_04928', 1191, 'x6f2', 'QST_KinGmd117', 'msq-packs',
            'b48c3b8c90c19a34eaf6f268a131fedc9794b053e2e0e49575ca44a29a437b1a',
            ((10412218, (-198.378, 30.0, -580.451), 0.47522545),)),
    70469: ('KinGme102_04933', 1186, 'x6t1', 'QST_KinGme102', 'msq-packs',
            'e7b9a96824a7ad7dc915b4d364521f5096f3b9dbd729646b13f894ab747d58a8',
            ((10413042, (-0.221, -6.05, 222.219), 3.11714871), (10465686, (-133.513, 0.183, -45.312), -1.26327931))),
    70838: ('KinGmh104_05302', 1186, 'x6t1', 'QST_KinGmh104_001', 'msq-packs',
            'e7b9a96824a7ad7dc915b4d364521f5096f3b9dbd729646b13f894ab747d58a8',
            ((11546905, (270.192, 50.75, 182.875), 0.0),)),
}

# The second point belongs to the same layer. Require both the next interaction
# and the exact journal hint, plus the closing scene and next quest issuer.
# The pair only determines the locations. The caller must prove each trigger.
# Quest -> next actor, instance, hint, center, radius, closing scene, call digest.
_FIRST = {
    68860: (1029180, 7926563, 7928649, (-718.434, 9.073, 682.621), 103, 29,
            '4a113dd984f59cdd5a7926833f7e3c3b1b3128bcc3bdd6c44dea0e98574c4a0a'),
    70407: (1046548, 10265407, 10284568, (588.052, -125.093, -416.876), 102, 15,
            '8704e18780b1012f109699095ae0e445a04d7d68a7f5121626ba0157d8702ac5'),
    70469: (1048059, 10413026, 10413036, (0.26, -6.05, 232.306), 2, 11,
            '5d8b5b95feb071d49b50ccd4f9648315ab8d429f1cde4abc3f874c6c3a33e21e'),
}


# Next quest, native name, issuer, layout and Level sheet location.
_NEXT = {
    68860: (68861, "LucKmc104_03325", 1029194, 7926658, [-37.194, -18.92, 336.645]),
    70407: (70408, "KinGma113_04872", 1046552, 10265412, [374.502, -156.359, -389.212]),
    70469: (70470, "KinGme103_04934", 1048062, 10413051, [-136.407, 0.323, -44.216]),
}


def _require(ok):
    if not ok:
        raise ValueError("unverified quest landing")


def _digest(calls):
    data = json.dumps(calls, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _next_issuer(ctx, zone, points):
    following, native, actor, instance, position = _NEXT[ctx["id"]]
    filename = f"{following}.json"
    story = batch.read(ctx["root"], batch.STORY / "msq/quests" / filename)
    definition = batch.read(ctx["root"], batch.QUESTS / ("e28-xdef-" + ctx["lane"]) / filename)
    issuer, place = definition["issuer"], story["issuer"]["placement"]
    _require(story["id"] == definition["questId"] == following
             and story["nativeId"] == definition["nativeId"] == native
             and [v["id"] for v in story["requirements"]["previousQuests"]]
             == definition["requirements"]["previous"] == [ctx["id"]]
             and story["issuer"]["kind"] == "ENpcResident" and place["levelType"] == 8
             and story["issuer"]["id"] == place["object"] == issuer["enpcBaseId"] == actor
             and place["levelId"] == issuer["levelRow"] == instance
             and place["territoryId"] == issuer["territoryId"] == zone
             and place["position"] == issuer["position"] == position
             and [i for i, (_, p, _) in enumerate(points) if math.dist(position, p) <= 6] == [1])


def _pair(ctx, zone, points, target, marker, closing):
    from msq_steps import _target

    q = ctx["id"]
    npc, layout, hint, center, radius, tail, digest = _FIRST[q]
    steps = ctx["definition"]["steps"]
    actor, instance, territory, pos = _target(ctx, steps[3], "npc")
    _require(steps[3]["seq"] == (255 if q == 70407 else 3)
             and (actor, instance, territory) == (npc, layout, zone))
    # 70407 continues on foot from its large destination area to the report.
    # Both pops are outside talk range, so only that area identifies the first.
    if q == 70407:
        _require(steps[3]["type"] == "report" and pos == [400.312, -155.522, -383.186]
                 and all(math.dist(pos, p) > 6 for _, p, _ in points))
    else:
        _require([i for i, (_, p, _) in enumerate(points) if math.dist(p, pos) <= 6] == [0])
    objective, = (t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == 2)
    detail, = objective["levelDetails"]
    area, = steps[2]["areaRows"]
    _require(closing or (target == pos and marker == detail))
    _require(steps[2]["seq"] == 2 and detail["object"] == 0
             and objective["levels"] == [hint] and detail["levelId"] == area["levelRow"] == hint
             and detail["levelType"] == area["levelType"] == 51
             and detail["territoryId"] == area["territoryId"] == zone
             and detail["position"] == area["position"] == list(center)
             and detail["radius"] == area["radius"] == radius)
    # In 70469 the journal prompt is 10.10 m from the arrival, outside its
    # two-metre display circle. This check never widens the interaction radius.
    limit = 10.1 if q == 70469 else radius
    _require([i for i, (_, p, _) in enumerate(points) if math.dist(p, center) <= limit] == [0])
    final, = (v for v in ctx["dispatch"]["interactions"] if v["sequence"] == 255 and v["completesStep"])
    handler, = (v for v in ctx["raw"]["scenes"] if v["scene"] == tail)
    report, = (v for v in steps[-1]["interactions"] if v["completesStep"])
    _require(steps[-1]["seq"] == 255 and report["actorId"] == final["actor"]["id"]
             and final["headScene"] == report["headScene"] == tail
             and handler["handler"] == f"OnScene{tail:05d}" and _digest(handler["steps"]) == digest)
    _next_issuer(ctx, zone, points)


def _landing(ctx, zone, *, target=None, marker=None, closing=False):
    try:
        q, raw, story, definition = ctx["id"], ctx["raw"], ctx["story"], ctx["definition"]
        native, dest, bg, layer, manifest, checksum, points = _MARKERS[q]
        _require(type(q) is int and type(zone) is int and zone == dest
                 and q == story["id"] == raw["questId"] == definition["questId"]
                 and all(v["nativeId"] == native for v in (story, raw, definition))
                 and layer.startswith("QST_" + native.split("_")[0]))
        _require(ctx["dispatch"]["questId"] == q and ctx["dispatch"]["nativeId"] == native)
        source = definition["zone"]
        directory = Path("work/codex/integration/terrain-runtime")
        pack, = (v for v in batch.read(ctx["root"], directory / (manifest + ".json"))["packs"]
                 if v["territoryId"] == zone)
        _require(pack["bgName"] == bg and pack["markerSha256"] == checksum
                 and pack["kind"] in ("field", "town", "indoor"))
        refs = {f"POPRANGE{i}": row for i, (row, _, _) in enumerate(points)}
        territories = source["territoryParams"]
        _require(territories == story["content"]["territoryParams"])
        if q in (68008, 68860, 69904, 70401, 70407, 70469):
            refs["TERRITORYTYPE0"] = zone
            territory, = territories
            _require(territory["instruction"] == "TERRITORYTYPE0" and territory["territoryId"] == zone
                     and territory["bg"].split("/")[-1] == bg)
        else:
            _require(territories == [])
        prefixes = ("POPRANGE", "TERRITORYTYPE")
        params = [(v["instruction"], v["value"]) for v in story["questParams"]
                  if v["instruction"].startswith(prefixes)]
        _require(len(params) == len(refs) and dict(params) == refs
                 and {k for k in raw["defines"] if k.startswith(prefixes)} == refs.keys()
                 and all(raw["defines"][k] == dict(define=k, value=v) for k, v in refs.items()))
        rows, sheet = source["popRanges"], story["content"]["popRanges"]
        _require(len(rows) == len(sheet) == len(points) and (not closing or q in _NEXT))
        for i, (pop, position, _) in enumerate(points):
            row, level = rows[i], sheet[i]["levelRow"]
            _require(row["instruction"] == sheet[i]["instruction"] == f"POPRANGE{i}"
                     and row["levelRow"] == sheet[i]["id"] == level["levelId"] == pop
                     and level["levelType"] == 40 and level["object"] == 0
                     and row["territoryId"] == level["territoryId"] == zone
                     and row["position"] == level["position"] == list(position)
                     and all(type(x) in (int, float) for x in row["position"] + level["position"]))
        if len(points) > 1:
            _pair(ctx, zone, points, target, marker, closing)
        pop, position, yaw = points[1 if closing else 0]
        return dict(territory=zone, pop=pop, position=list(position), yaw=yaw)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError) as exc:
        raise ValueError("unverified quest landing") from exc


def landing(ctx, zone, *, target=None, marker=None):
    """Get the reviewed scene destination. Multiple points require independent witnesses."""
    return _landing(ctx, zone, target=target, marker=marker)


def exit_landing(ctx, zone):
    """Get a distinct closing destination corroborated by the next quest issuer."""
    return _landing(ctx, zone, closing=True)


# Quest, step -> next step, source kind, actor, layout, source zone, scene,
# original clip ID, next NPC layout, exact unmodified OnScene calls.
_MOVES = {
    (69595, 3): (255, "npc", 1036342, 8658775, 419, 15, 2479, 8659017,
                 "08d6fcac62b71653568e79978b82812da80e687594ec5f046f9d713e254bea69"),
    (70432, 2): (3, "npc", 1046940, 10306226, 1185, 17, 3306, 10306227,
                 "8996ca4e28b329f2eae7b39d768b1d4e9255270fba0843fb30e387b9caec9b7f"),
    (70464, 2): (255, "npc", 1047397, 10412211, 1191, 8, 3349, 10412219,
                 "9a03fc797cba63813c81bbf1fa0d156888b38d2b5664c0331f9cafe61db1d9ba"),
    (70838, 3): (255, "eobj", 2014675, 11546853, 1186, 11, 3578, 11547051,
                 "9ec7c7c3707ddbe2fbbde75c083ae7cf70211de3c2cc26694ce671d0e60c8992"),
}


def _scene(ctx, step, following):
    import msq_steps as st

    q, seq, raw, dispatch = ctx["id"], step["seq"], ctx["raw"], ctx["dispatch"]
    nxt, kind, actor, instance, zone, n, clip, next_layout, digest = _MOVES[q, seq]
    steps = ctx["definition"]["steps"]
    typ = "talk" if kind == "npc" else "interact-eobj"
    _require(type(seq) is int and type(following) is int and steps[seq] is step
             and steps[seq+1]["seq"] == nxt == following and step["type"] == typ
             and step["kinds"] == [typ] and not step["alsoTypes"]
             and not any(step.get(k) for k in ("kills", "areaRows", "followAreas", "attunes",
                 "emotes", "eventActionId", "eventActions", "actionIds", "emoteIds", "tradeItems",
                 "questBattleId", "eventItem", "dutyClearCfcId", "standingBy", "special")))
    st._qualification(ctx, seq)
    target = st._target(ctx, step, kind)
    _require(target[:3] == (actor, instance, zone)
             and st._witness(ctx, step, kind, actor, nxt) == [n])
    entry, = (v for v in dispatch["interactions"] if v["sequence"] == seq and v["completesStep"])
    link, = (v for v in step["interactions"] if v["completesStep"])
    cross = dispatch["e28"]["crossCheck"]
    _require(link["pinned"] is (q != 70432)
             and entry["confidence"] == ("order-dp" if q in (69595, 70432) else "order-exact")
             and not dispatch.get("override") and not dispatch.get("previousBuildDisagreements")
             and cross["readable"] is True and cross["orderConsistent"] is True
             and not cross["violations"] and not cross["conflicts"]
             and all(v["hasCutscene"] is True and v["needsFadeOrZoneMove"] is False
                     and not v.get("isAcceptConflict") for v in (entry, link)))
    listeners = st._objective_listeners(ctx, seq, entry)
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    st._verify_hook(raw, seq, names)
    # 69595 has a separate, unaligned ambient listener after the objective.
    missing = [v["actor"]["define"] for v in dispatch["noScene"] if v["sequence"] == seq]
    _require(missing == (["ACTOR6"] if q == 69595 else [])
             and names[0] == entry["actor"]["define"] and len(names) == len(listeners)
             and [v for v in names if v not in missing] == [v["actorDefine"] for v in step["interactions"]]
             and all(raw["defines"][k]["value"] == v["id"] for k, v in zip(names, listeners)))
    handler, = (v for v in raw["scenes"] if v["scene"] == n)
    calls = handler["steps"]
    film, = (v for v in calls if v["method"] == "PlayCutScene")
    key = film["args"][0]["define"]
    _require(handler["handler"] == f"OnScene{n:05d}" and _digest(calls) == digest
             and entry["scenes"][0]["role"] == "cutscene"
             and entry["scenes"][0]["cutscenes"] == [dict(define=key, id=clip)]
             and all([v["cutsceneId"] for v in source["cutscenes"] if v["instruction"] == key] == [clip]
                     for source in (ctx["story"], ctx["definition"])))
    site = validate_site(ctx, kind, *target, [n])
    destination, = steps[seq+1]["targetEnpc"]
    _require(site["clips"] == [n] and site["fade"] is False and destination["levelRow"] == next_layout)
    site["move"] = landing(ctx, destination["territoryId"])
    return dict(seq=seq, op="talk" if kind == "npc" else "interact", sites=[site], block="")


def resolve(ctx, step, following, reason):
    """Only complete a reviewed movement gap. Missing movie tails remain blocked by the batch compiler."""
    if reason != "scene-movement":
        return None
    try:
        return _scene(ctx, step, following)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError):
        return None
