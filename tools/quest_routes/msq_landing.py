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
    67169: ('HeaVna332_01633', 418, 'r2t1', 'QST_WARP_01', 'served-index',
            'bb2f455db2dbd56e34f005df5f89d5d7642fa4ca73d6736b44c60e533f1f7783',
            ((5827491, (111.128, 24.383, -8.102), -0.20859304),)),
    67769: ('HeaVnc103_02233', 418, 'r2t1', 'QST_WARP_01', 'served-index',
            'bb2f455db2dbd56e34f005df5f89d5d7642fa4ca73d6736b44c60e533f1f7783',
            ((5827491, (111.128, 24.383, -8.102), -0.20859304),)),
    68008: ('StmBda203_02472', 639, 'e3e1', 'QST_StmBda203', 'msq-packs',
            'a1da108a7ebedb8543ff638c4a200bfb7e242db3f5fcc922d1017bf60b355043',
            ((6843443, (-0.008, 0.024, 3.98), 3.12762737),)),
    68050: ('StmBda415_02514', 622, 'e3f3', 'QST_StmBda415_001', 'packs',
            '9eb33952e8cf9e5786bc140a78a1b36c3a4d280e630b3c25c4c06a5b37f1494d',
            ((6997740, (27.294, 114.905, 63.597), 1.78756001),)),
    68054: ('StmBda419_02518', 614, 'e3f2', 'QST_StmBda419', 'packs',
            '2324c9bbe08ca99b277ddd8b2105113cf9e300744b5869f921437c19e018e092',
            ((6903562, (175.031, 5.17, -419.36), -0.58031473),)),
    68501: ('StmBdb104_02965', 621, 'g3f3', 'QST_StmBdb104', 'packs',
            'f1136949757431e5f39e2c610126f32163a80bbe2640d6e81d8f2701642e3942',
            ((7074648, (784.73, 70.0, 639.9), 2.28778772),
             (7074650, (783.227, 70.0, 637.365), -1.25648046))),
    68608: ('StmBdd103_03072', 744, 'e3e7', 'QST_StmBdd103', 'msq-packs',
            '2f951a11b4035a36de119f58c9fd5c405c9046d1d5bb1abf525efcc8e7b732eb',
            ((7244810, (-0.005, 0.021, 5.994), 3.14008738),
             (7226900, (-0.156, 0.0, 16.242), 3.14159265))),
    68717: ('StmBdf103_03181', 744, 'e3e7', 'QST_StmBdf103', 'msq-packs',
            '2f951a11b4035a36de119f58c9fd5c405c9046d1d5bb1abf525efcc8e7b732eb',
            ((7226900, (-0.156, 0.0, 16.242), 3.14159265),
             (7737246, (0.039, 0.021, -0.413), -3.13345146))),
    68720: ('StmBdg101_03184', 621, 'g3f3', 'QST_StmBdg101', 'packs',
            'f1136949757431e5f39e2c610126f32163a80bbe2640d6e81d8f2701642e3942',
            ((7733734, (-537.283, 8.716, -16.324), 1.51849497),)),
    68826: ('LucKma209_03290', 820, 'n4t2', 'QST_LucKma209', 'msq-packs',
            'b3d3d46b69b09a2079567307608a80df7f62d12bbd35d548f5a8756655168078',
            ((7929719, (2.005, -5.096, -98.64), 2.78132703),)),
    68835: ('LucKma309_03299', 819, 'n4t1', 'QST_LucKma309_002', 'packs',
            'a092e5e96bb6b833d1065daec67ca795991b619ea6a1c825ea4131f3e9c732dc',
            ((7926816, (47.729, 36.198, -168.867), -0.6210976),)),
    68860: ('LucKmc103_03324', 817, 'n4f5', 'QST_LucKmc103_002', 'packs',
            '6f8ff2d1345cc9f6769381ea0a0fc3ad8a3185072a6fc5d960ed3df2225db744',
            ((7926739, (-720.692, 9.184, 681.794), 1.82106104), (7926696, (-38.773, -18.9, 334.302), 0.57843332))),
    69595: ('LucKmk102_04059', 402, 'a2f2', 'QST_LucKmk102_004', 'msq-packs',
            '8e10655e6436ea343057d17303e9e282758294fdad00764218dba76a34502783',
            ((8659079, (-519.131, -104.109, 142.463), -1.14554285),)),
    69902: ('AktKma110_04366', 962, 'k5t1', 'QST_AktKma110', 'packs',
            '5e77c5dbd06480531375dc3c48e17133e42717d8ffc6fb2216d706b3abeff5ff',
            ((8912364, (-0.013, 41.376, -144.875), 0.0),)),
    69904: ('AktKma112_04368', 957, 'm5f1', 'QST_AktKma112', 'msq-packs',
            'a0d65a7d3f1360d070addfa91869f907fc4d5515b3e3053a7ff9faa1407de75d',
            ((8949590, (193.792, 9.974, 591.596), 2.33759386),)),
    69944: ('AktKmc110_04408', 962, 'k5t1', 'QST_AktKmc110_004', 'packs',
            '5e77c5dbd06480531375dc3c48e17133e42717d8ffc6fb2216d706b3abeff5ff',
            ((8951429, (0.429, 2.511, -78.139), 0.0),)),
    69951: ('AktKmd107_04415', 957, 'm5f1', 'QST_AktKmd107', 'msq-packs',
            'a0d65a7d3f1360d070addfa91869f907fc4d5515b3e3053a7ff9faa1407de75d',
            ((8952282, (188.159, -24.995, 140.678), -1.28619862),
             (8952295, (-39.736, 26.294, -319.964), 1.54855382))),
    70070: ('AktKmh109_04534', 1056, 'm5d4', 'QST_AktKmh104', 'msq-packs',
            '6ba8a3635d4970b96308cf16f0694146b20b592ec08f4ad004e31035f0d63642',
            ((9159691, (110.247, -350.0, -72.528), 3.07393959),)),
    70207: ('AktKmj102_04671', 958, 'm5f2', 'QST_AktKmj102', 'msq-packs',
            'f18889ae852e67332706f0e13dc3496832f79116e38a619071744030da2c3c74',
            ((9723265, (530.543, -36.65, -183.367), 2.55253337),
             (9723274, (146.592, -20.104, 509.94), 2.02346306))),
    70212: ('AktKmj107_04676', 957, 'm5f1', 'QST_AktKmj107', 'msq-packs',
            'a0d65a7d3f1360d070addfa91869f907fc4d5515b3e3053a7ff9faa1407de75d',
            ((9553543, (-211.512, 15.155, 462.284), -2.49265758),)),
    70214: ('AktKmj109_04678', 963, 'm5t1', 'QST_AktKmi109', 'packs',
            '92ea54ed551642c09e5d4bdef7cf02455083ba1874cfae2ec645f238b47d390e',
            ((9438295, (-340.08, 55.0, -66.468), 2.36926736),)),
    70401: ('KinGma106_04865', 1188, 'y6f2', 'QST_KinGma106', 'packs',
            'cb0cd22d1cb63d7a4d7fcc068e11e84d430ef05e7046f3b961e6e1334d59f88e',
            ((10312802, (-288.687, 11.297, -793.984), -0.4019221),)),
    70407: ('KinGma112_04871', 1187, 'y6f1', 'QST_KinGma112', 'packs',
            '337a2caf4d38aa8d5a8eadd954aea8530b25295c6b329c5cd90fbc97df659e31',
            ((10265410, (495.339, -135.874, -390.49), -1.47966361), (10265411, (377.272, -156.296, -387.936), -1.93496587))),
    70413: ('KinGma118_04877', 1187, 'y6f1', 'QST_KinGma118', 'packs',
            '337a2caf4d38aa8d5a8eadd954aea8530b25295c6b329c5cd90fbc97df659e31',
            ((10273297, (271.862, -168.602, -453.198), 1.7287983),)),
    70432: ('KinGmb117_04896', 1185, 'y6t1', 'QST_KinGmb117', 'packs',
            'ef28ac06c884e58189a6d3a1e2f245ece0594fe2ff22349fb16f7c9149789a34',
            ((10306272, (-200.654, -14.999, 302.36), -0.00084934),)),
    70453: ('KinGmd106_04917', 1190, 'x6f1', 'QST_KinGmd106', 'packs',
            'ff0818839e2d52ae532d529a1b4cb321ba36b6f7e7567f556683686114963be6',
            ((10439793, (-362.382, 20.162, -90.346), 2.16598625),)),
    70454: ('KinGmd107_04918', 1190, 'x6f1', 'QST_KinGmd107', 'packs',
            'ff0818839e2d52ae532d529a1b4cb321ba36b6f7e7567f556683686114963be6',
            ((10501579, (287.808, -16.837, -538.715), 0.61882152),)),
    70464: ('KinGmd117_04928', 1191, 'x6f2', 'QST_KinGmd117', 'msq-packs',
            'b48c3b8c90c19a34eaf6f268a131fedc9794b053e2e0e49575ca44a29a437b1a',
            ((10412218, (-198.378, 30.0, -580.451), 0.47522545),)),
    70469: ('KinGme102_04933', 1186, 'x6t1', 'QST_KinGme102', 'msq-packs',
            'e7b9a96824a7ad7dc915b4d364521f5096f3b9dbd729646b13f894ab747d58a8',
            ((10413042, (-0.221, -6.05, 222.219), 3.11714871), (10465686, (-133.513, 0.183, -45.312), -1.26327931))),
    70786: ('KinGmg107_05250', 1207, 'x6e2', 'QST_KinGmg107_001', 'msq-packs',
            '5837a4bf706ae8209a816541bf69565adb9fbe85ad8ad5f9277892d9f6ccbb69',
            ((11041791, (1.316, 0.0, 10.416), -2.48872513),)),
    70838: ('KinGmh104_05302', 1186, 'x6t1', 'QST_KinGmh104_001', 'msq-packs',
            'e7b9a96824a7ad7dc915b4d364521f5096f3b9dbd729646b13f894ab747d58a8',
            ((11546905, (270.192, 50.75, 182.875), 0.0),)),
    70901: ('KinGmi102_05365', 1186, 'x6t1', 'QST_KinGmi102_001', 'msq-packs',
            'e7b9a96824a7ad7dc915b4d364521f5096f3b9dbd729646b13f894ab747d58a8',
            ((11859478, (-142.032, 19.7, 382.623), 1.74551465),)),
    70906: ('KinGmi107_05370', 1186, 'x6t1', 'QST_KinGmi107_002', 'msq-packs',
            'e7b9a96824a7ad7dc915b4d364521f5096f3b9dbd729646b13f894ab747d58a8',
            ((12084590, (20.448, 38.057, -383.652), 0.0),)),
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
    68501: (68502, "StmBdb105_02966", 1024125, 7074672, [775.62, 70.0, 639.454]),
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


def _facing(points, target):
    # 68501: both positions are within 6 m of the first actor. Their facing
    # directions disambiguate them. This check never changes talk range.
    matches = []
    for i, (_, p, yaw) in enumerate(points):
        bearing = math.atan2(target[0] - p[0], target[2] - p[2])
        if math.dist(p, target) <= 8 and math.cos(yaw - bearing) >= math.cos(math.radians(7)):
            matches.append(i)
    return matches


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
             and place["position"] == issuer["position"] == position)
    matches = (_facing(points, position) if ctx["id"] == 68501 else
               [i for i, (_, p, _) in enumerate(points) if math.dist(position, p) <= 6])
    _require(matches == [1])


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


# Additional rows are exclusion witnesses only. No movement to either of
# these maps may be inferred from the first conversation.
_OTHER_MAPS = {
    68826: (
        (814, 'n4f2', 'msq-packs', 'bae054b13b082d83769134ce02e4d2e2a08dd78b5c3b091be1d9b84607c14f2e',
         (7984633, (171.842, 39.141, 618.569), -3.12881703)),
        (819, 'n4t1', 'packs', 'a092e5e96bb6b833d1065daec67ca795991b619ea6a1c825ea4131f3e9c732dc',
         (7929726, (44.112, 36.205, -183.615), 0.4315892)),
    ),
}


# Reused event layers require an independent objective at the entrance.
# These checks establish a location only. The calling adapter owns the
# confirmation, the film and the decision to travel after its return.
_SHARED = {
    67169: ("QST_WARP_01", 3, 1011223, 5820725),
    67769: ("QST_WARP_01", 1, 1011223, 5820725),
    70070: ("QST_AktKmh104", 2, 1039632, 9160642),
    70214: ("QST_AktKmi109", 1, 1039649, 9228722),
}


def _shared_entrance(ctx, zone, layer, position):
    from msq_steps import _target

    expected, seq, npc, layout = _SHARED[ctx["id"]]
    step = ctx["definition"]["steps"][seq]
    actor, instance, territory, pos = _target(ctx, step, "npc")
    _require(layer == expected and step["seq"] == seq and step["type"] == "talk"
             and (actor, instance, territory) == (npc, layout, zone))
    if ctx["id"] == 70070:
        # 1050 and 1056 share this background. Only the indoor 1056 row
        # follows the conversation in 957. The player walks to the next NPC.
        depart = ctx["definition"]["steps"][1]
        _require(depart["seq"] == 1 and depart["type"] == "talk"
                 and _target(ctx, depart, "npc")[:3] == (1039627, 9160609, 957)
                 and pos == [106.622, -350.0, -78.543])
    else:
        _require(math.dist(pos, position) <= 6)


# A map is pinned once even when several quests reuse its gates. Full marker
# data is local-only. review_pops(ctx) reconstructs the pins from the conversion.
_PORT_MAPS = {
    129: ("s1t2", "bg/ffxiv/sea_s1/twn/s1t2", "town", "served-index",
          "5aa76e4a15fb87a784823010a12e681c801db73a94312791382cf2f44100b54b"),
    198: ("s1e4", "bg/ffxiv/sea_s1/evt/s1e4", "indoor", "served-index",
          "36c26106888b6d2bf27406353a56ef04b4466f5ace41b0d79690c73abb2aa3bb"),
    351: ("l1e1", "bg/ffxiv/lak_l1/evt/l1e1", "indoor", "served-index",
          "dac79cb835c3a7b7324a117809ddc253797bced662790efccaa04e3d03334a10"),
    962: ("k5t1", "bg/ex4/03_kld_k5/twn/k5t1", "town", "packs",
          "5e77c5dbd06480531375dc3c48e17133e42717d8ffc6fb2216d706b3abeff5ff"),
}

# Native ID, objective, arrival territory, journal Level, hint, radius, all
# quest PopRanges in sheet order. The hint and the landing are distinct.
_PORTS = {
    67135: ("HeaVna201_01599", 1, 198, 5866511, [-0.361, 1.604, -2.037], 3,
            ((198, 5866506, "QST_HeaVna201", (0.048, 1.604, 1.957), -3.11964179),)),
    69917: ("AktKmb102_04381", 2, 198, 9033359, [-1.171, 1.008, 4.684], 3,
            ((198, 4081378, "QST_ENPC_001", (0.011, 1.0, 5.42), -3.10136177),
             (129, 8538503, "QST_LucKmj109", (9.402, 21.0, -11.032), -0.67688322))),
    69893: ("AktKma101_04357", 2, 962, 8927140, [49.728, -16.247, 146.213], 1,
            ((351, 8928839, "QST_AktKma101", (0.039, 0.0, 2.916), 0.00056495),
             (962, 8927135, "QST_AktKma101", (51.416, -16.247, 146.285), -1.52259516))),
}


def _terrain(root, zone):
    """Return one playable map, excluding duty-only siblings of the same background."""
    _require(type(zone) is int and zone > 0)
    index = batch.read(root, "data/territories/served-index.json")
    _require(index["schema"] == 1)
    candidates = []
    for bg, city in index["territories"].items():
        if city["territoryId"] != zone or city["served"] not in ("town", "indoor", "field"):
            continue
        _require(city["collision"] is city["markers"] is True and zone in city["siblings"]
                 and city["siblingUses"][str(zone)] == city["intendedUse"])
        candidates.append((bg, "bg/" + city["bgPath"], city["served"], "served-index", None, "existing"))
    for table in ("packs", "msq-packs"):
        doc = batch.read(root, Path("work/codex/integration/terrain-runtime") / (table + ".json"))
        for p in doc["packs"]:
            if p["territoryId"] == zone and p["kind"] in ("town", "indoor", "field"):
                candidates.append((p["bgName"], p["bgPath"], p["kind"], table, p["markerSha256"],
                                   p.get("cache", "expansion")))
    result, = candidates
    bg, path, _, _, _, cache = result
    _require(cache in ("existing", "expansion") and bg.isascii() and bg.isalnum() and path.endswith("/" + bg))
    return result


def _pop_rows(ctx):
    definition, story, raw = ctx["definition"], ctx["story"], ctx["raw"]
    _require(type(ctx["id"]) is int and ctx["id"] == story["id"] == raw["questId"] == definition["questId"]
             and story["nativeId"] == raw["nativeId"] == definition["nativeId"])
    rows = definition.get("zone", definition)["popRanges"]
    sheet = story["content"]["popRanges"]
    _require(len(rows) == len(sheet) > 0)
    seen = {}
    for i, (row, record) in enumerate(zip(rows, sheet)):
        level = record["levelRow"]
        key, pop = f"POPRANGE{i}", record["id"]
        _require(type(pop) is int and pop > 0 and pop not in seen.values()
                 and row.get("instruction", row.get("define")) == record["instruction"] == key
                 and raw["defines"][key] == dict(define=key, value=pop)
                 and row["levelRow"] == level["levelId"] == pop and level["object"] == 0
                 and row.get("levelType", 40) == level["levelType"] == 40
                 and row["territoryId"] == level["territoryId"] and type(row["territoryId"]) is int
                 and row["position"] == level["position"] and len(row["position"]) == 3
                 and all(type(v) in (int, float) and math.isfinite(v) for v in row["position"] + level["position"]))
        seen[key] = pop
    params = [(p["instruction"], p["value"]) for p in story["questParams"] if p["instruction"].startswith("POPRANGE")]
    _require(len(params) == len(seen) and dict(params) == seen
             and {k for k in raw["defines"] if k.startswith("POPRANGE")} == seen.keys())
    return [r["levelRow"] for r in sheet]


def review_pops(ctx, pop=None):
    """Inspect known Level IDs without enabling a move. Pass batch.context(ROOT, q).

    Return the original marker and Level, plus map and point pins suitable for
    review. Read at most one local marker file per requested map, never glob.
    """
    root = ctx["root"]
    _require(root == batch.ROOT and (pop is None or type(pop) is int and pop > 0))
    result, maps = {}, {}
    for level in _pop_rows(ctx):
        row, zone = level["levelId"], level["territoryId"]
        if pop is not None and row != pop:
            continue
        if zone not in maps:
            bg, path, kind, table, sha, cache = _terrain(root, zone)
            folder = "state/conversion-cache/territories" if cache == "existing" else "work/codex/cache/territories"
            filename = root / folder / bg / "scene/markers.json"
            _require(filename.resolve(strict=True) == filename and 0 < filename.stat().st_size <= 32 << 20)
            data = filename.read_bytes()
            checksum = hashlib.sha256(data).hexdigest()
            _require(table == "served-index" or checksum == sha)
            doc = json.loads(data)
            _require(doc["bg"] == path and zone in doc["territoryTypes"])
            maps[zone] = ((bg, path, kind, table, checksum), doc["markers"]["popRanges"])
        terrain, markers = maps[zone]
        point, = (v for v in markers if v["InstanceId"] == row)
        matrix, position = point["matrix"], level["position"]
        _require(point["type"] == "PopRange" and point["layerFile"] == "planevent" and point["layer"]
                 and point["effectiveTemporary"] is False and point["effectiveFestivalId"] == 0
                 and len(matrix) == 16 and all(type(v) in (int, float) and math.isfinite(v) for v in matrix)
                 and math.dist(matrix[12:15], position) < .001 and math.dist(point["position"], position) < .001
                 and math.hypot(matrix[8], matrix[10]) > 0)
        yaw = round(math.atan2(matrix[8], matrix[10]), 8)
        result[row] = dict(level=dict(level, position=list(position)), marker=point, terrain=terrain,
                           pin=(zone, row, point["layer"], tuple(position), yaw))
    _require(result)
    return result


def _port(ctx, zone, marker, closing):
    q, d, story, raw = ctx["id"], ctx["definition"], ctx["story"], ctx["raw"]
    native, seq, dest, hint, center, radius, pins = _PORTS[q]
    _require(type(zone) is int and zone == (129 if closing else dest)
             and (not closing or q == 69917) and story["nativeId"] == ctx["dispatch"]["nativeId"] == native
             and ctx["dispatch"]["questId"] == q)
    for level, (tid, pop, _, pos, _) in zip(_pop_rows(ctx), pins, strict=True):
        _require((level["territoryId"], level["levelId"], level["position"]) == (tid, pop, list(pos)))
        bg, path, kind, table, sha, _ = _terrain(ctx["root"], tid)
        pin = _PORT_MAPS[tid]
        _require((bg, path, kind, table) == pin[:4] and (table == "served-index" or sha == pin[4]))
    param, = story["content"]["territoryParams"]
    _require([k for k in raw["defines"] if k.startswith("TERRITORYTYPE")] == ["TERRITORYTYPE0"]
             and [v["instruction"] for v in story["questParams"] if v["instruction"].startswith("TERRITORYTYPE")]
             == ["TERRITORYTYPE0"] and d["zone"]["territoryParams"] == [param] and param["territoryId"] == dest
             and param["instruction"] == "TERRITORYTYPE0" and param["bg"].split("/")[-1] == _PORT_MAPS[dest][0]
             and [v["value"] for v in story["questParams"] if v["instruction"] == "TERRITORYTYPE0"] == [dest]
             and raw["defines"]["TERRITORYTYPE0"] == dict(define="TERRITORYTYPE0", value=dest))
    step = d["steps"][seq]
    todo, = (v for v in story["objectives"]["todos"] if v["completesSeq"] == seq)
    area, = step["areaRows"]
    detail, = (v for v in todo["levelDetails"] if v["levelType"] == 51)
    gate, = step["targetEnpc"]
    actor, layout, position = ((1038570, 8927037, [-374.682, 7.98, 45.829]) if q == 69893
                               else (1001029, 4054953, [9.193, 20.981, -15.184]))
    place, = (p for a in story["scriptActors"] if a["id"] == actor for p in a["placementCandidates"])
    _require(step["seq"] == seq and step["type"] == "unknown" and step["kinds"] == ["talk", "zone-arrival"]
             and gate["enpcBaseId"] == place["object"] == actor and place["levelType"] == 8
             and gate["levelRow"] == place["levelId"] == layout and gate["territoryId"] == place["territoryId"] == 129
             and gate["position"] == place["position"] == position and todo["qty"] == 1
             and todo["index"] == area["todoIndex"] == gate["todoIndex"]
             and todo["levels"] == ([hint, layout] if q == 69893 else [hint])
             and (closing or marker == detail) and area["levelType"] == 51 and detail["object"] == 0
             and area["levelRow"] == detail["levelId"] == hint and area["territoryId"] == detail["territoryId"] == dest
             and area["position"] == detail["position"] == center and area["radius"] == detail["radius"] == radius)
    # Each trip has an explicit destination. Neither proximity nor a caller
    # requesting a different map can select a return or an unrelated point.
    (_, pop, _, coords, yaw), = (p for p in pins if p[0] == zone)
    _require(math.dist(coords, position if closing else center) <= 6)
    return dict(territory=zone, pop=pop, position=list(coords), yaw=yaw)


def _rescue_point(ctx, target, points):
    # Two movements before the report. The first pop is in the search
    # circle, not at its object or at the next NPC. Only the second pop
    # is within talk range of the report. Never infer a post-reward exit.
    from msq_steps import _target

    _, search, rescue, _, return_step, report = ctx["definition"]["steps"]
    _require([search["seq"], rescue["seq"], return_step["seq"], report["seq"]] == [1, 2, 4, 255]
             and search["type"] == "interact-eobj" and rescue["type"] == return_step["type"] == "talk"
             and report["type"] == "report"
             and _target(ctx, return_step, "npc")[:3] == (1039052, 8952288, 957))
    first, last = _target(ctx, rescue, "npc"), _target(ctx, report, "npc")
    _require(first == (1039051, 8952283, 957, [153.351, -35.599, 141.269])
             and last == (1039056, 8952292, 957, [-36.475, 25.657, -319.872]))
    todo, = (r for r in ctx["story"]["objectives"]["todos"] if r["completesSeq"] == 1)
    detail, = todo["levelDetails"]
    area, = search["areaRows"]
    center = [284.973, 6.777, 151.398]
    _require(detail["levelId"] == area["levelRow"] == 8952280 and detail["object"] == 0
             and detail["levelType"] == area["levelType"] == 51
             and detail["territoryId"] == area["territoryId"] == 957
             and detail["position"] == area["position"] == center and detail["radius"] == area["radius"] == 103
             and [i for i, (_, p, _) in enumerate(points) if math.dist(center, p) <= 103] == [0]
             and [i for i, (_, p, _) in enumerate(points) if math.dist(last[3], p) <= 6] == [1]
             and target in (first[3], last[3]))
    return 0 if target == first[3] else 1


def _landing(ctx, zone, *, target=None, marker=None, closing=False):
    try:
        q, raw, story, definition = ctx["id"], ctx["raw"], ctx["story"], ctx["definition"]
        if q in _PORTS:
            return _port(ctx, zone, marker, closing)
        native, dest, bg, layer, manifest, checksum, points = _MARKERS[q]
        _require(type(q) is int and type(zone) is int and zone == dest
                 and q == story["id"] == raw["questId"] == definition["questId"]
                 and all(v["nativeId"] == native for v in (story, raw, definition))
                 and (q in _SHARED or layer.startswith("QST_" + native.split("_")[0])))
        _require(ctx["dispatch"]["questId"] == q and ctx["dispatch"]["nativeId"] == native)
        if q in _SHARED:
            _shared_entrance(ctx, zone, layer, points[0][1])
        directory = Path("work/codex/integration/terrain-runtime")
        if manifest == "served-index":
            # 418 is a base town. The original served index identifies its
            # canonical territory and siblings but carries no marker digest.
            # Compare the pinned marker SHA to the conversion in the local test.
            index = batch.read(ctx["root"], "data/territories/served-index.json")
            city = index["territories"][bg]
            _require(index["schema"] == 1 and q in (67169, 67769) and city["territoryId"] == zone == 418
                     and city["served"] == "town" and city["markers"] is city["collision"] is True
                     and city["bgPath"] == "ex1/01_roc_r2/twn/r2t1" and city["intendedUse"] == 0
                     and city["siblings"] == [418, 458, 700] and city["siblingUses"][str(zone)] == 0)
        else:
            pack, = (v for v in batch.read(ctx["root"], directory / (manifest + ".json"))["packs"]
                     if v["territoryId"] == zone)
            _require(pack["bgName"] == bg and pack["markerSha256"] == checksum
                     and pack["kind"] in ("field", "town", "indoor"))
            if q == 70070:
                _require(pack["kind"] == "indoor" and pack["pops"].count(9159691) == 1)
        if q == 67169:
            # This HW revision stores Level rows directly on the definition.
            # Do not generalize the fallback to other schemas.
            town, = (v for v in definition["territories"] if v["territoryType"] == zone)
            pop, = definition["popRanges"]
            _require(definition["schema"] == "e28-xdef-hw-2-quest/1" and "zone" not in definition
                     and town["bg"] == bg and pop["levelType"] == 40 and pop["radius"] == 2
                     and pop["define"] == "POPRANGE0" and "instruction" not in pop)
            source = dict(territoryParams=[], popRanges=[dict(pop, instruction=pop["define"])])
        else:
            source = definition["zone"]
        other = _OTHER_MAPS.get(q, ())
        locations = [(zone, p) for p in points]
        for territory_id, name, table, sha, point in other:
            pack, = (v for v in batch.read(ctx["root"], directory / (table + ".json"))["packs"]
                     if v["territoryId"] == territory_id)
            _require(pack["bgName"] == name and pack["markerSha256"] == sha
                     and pack["kind"] in ("field", "town", "indoor") and territory_id != zone)
            locations.append((territory_id, point))
        refs = {f"POPRANGE{i}": row for i, (_, (row, _, _)) in enumerate(locations)}
        territories = source["territoryParams"]
        _require(territories == story["content"]["territoryParams"])
        if q in (68008, 68608, 68717, 68860, 69904, 70070, 70401, 70407, 70469):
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
        _require(len(rows) == len(sheet) == len(locations) and (not closing or q in _NEXT))
        for i, (map_id, (pop, position, _)) in enumerate(locations):
            row, level = rows[i], sheet[i]["levelRow"]
            _require(row["instruction"] == sheet[i]["instruction"] == f"POPRANGE{i}"
                     and row["levelRow"] == sheet[i]["id"] == level["levelId"] == pop
                     and level["levelType"] == 40 and level["object"] == 0
                     and row["territoryId"] == level["territoryId"] == map_id
                     and row["position"] == level["position"] == list(position)
                     and all(type(x) in (int, float) for x in row["position"] + level["position"]))
        index = 1 if closing else 0
        if q == 69951:
            index = _rescue_point(ctx, target, points)
        elif q == 68826:
            # The only Eulmore point is 8.34 m from the next NPC. Require
            # the exact Level position. The player still walks into range.
            from msq_steps import _target
            depart, arrive = definition["steps"][1:3]
            _require(depart["seq"] == 1 and arrive["seq"] == 2
                     and depart["type"] == arrive["type"] == "talk"
                     and _target(ctx, depart, "npc")[:3] == (1027549, 7796144, zone)
                     and _target(ctx, arrive, "npc") == (1029839, 7929717, zone, target)
                     and target == [5.738, -5.105, -106.1]
                     and [i for i, (tid, _) in enumerate(locations) if tid == zone] == [0])
        elif q == 68501:
            from msq_steps import _target
            _, depart, arrive, report = definition["steps"]
            _require([depart["seq"], arrive["seq"], report["seq"]] == [1, 2, 255]
                     and _target(ctx, depart, "npc")[:3] == (1024105, 7074635, zone)
                     and _target(ctx, report, "npc")[:3] == (1024112, 7074646, zone))
            actor, layout, territory, pos = _target(ctx, arrive, "npc")
            _require((actor, layout, territory) == (1024107, 7074640, zone)
                     and pos == [788.418, 69.993, 637.385] and (closing or target == pos)
                     and _facing(points, pos) == [0])
            _next_issuer(ctx, zone, points)
        elif q == 68608:
            # The other marker is the shared entrance 7226900, also used in
            # 68717. Both following contacts use the same room actor.
            from msq_steps import _target
            _, depart, arrive, report = definition["steps"]
            _require([depart["seq"], arrive["seq"], report["seq"]] == [1, 2, 255]
                     and _target(ctx, depart, "npc")[:3] == (1025104, 7235782, 614)
                     and _target(ctx, arrive, "npc") == _target(ctx, report, "npc")
                     == (1024999, 7227008, zone, target) and target == [0.218, 0.0, -3.096]
                     and [i for i, (pop, _, _) in enumerate(points) if pop != 7226900] == [0]
                     and math.dist(points[0][1], target) < math.dist(points[1][1], target))
        elif q == 68717:
            # POPRANGE0 is the shared QST_WARP room entrance. Only the
            # quest-layer POPRANGE1 falls within talk range of the report.
            from msq_steps import _target
            _, depart, report = definition["steps"]
            _require(depart["seq"] == 1 and report["seq"] == 255 and report["type"] == "report"
                     and _target(ctx, depart, "npc")[:3] == (1026261, 7592853, 614)
                     and _target(ctx, report, "npc") == (1025597, 7350474, zone, target)
                     and target == [0.211, 0.021, -2.984]
                     and [i for i, (_, p, _) in enumerate(points) if math.dist(target, p) <= 6] == [1])
            index = 1
        elif q == 70207:
            # Two distinct intermediate locations. POPRANGE0 is at the first
            # objective. Only POPRANGE1 matches the second Alisaie actor.
            from msq_steps import _target
            for i, (seq, actor, instance) in enumerate(((1, 1044231, 9553077), (4, 1045227, 9723266))):
                step = definition["steps"][seq]
                npc, layout, territory, pos = _target(ctx, step, "npc")
                _require((step["seq"], npc, layout, territory) == (seq, actor, instance, zone)
                         and [j for j, (_, p, _) in enumerate(points) if math.dist(pos, p) <= 6] == [i]
                         and (i == 0 or target == pos))
            index = 1
        elif len(points) > 1:
            _pair(ctx, zone, points, target, marker, closing)
        pop, position, yaw = points[index]
        return dict(territory=zone, pop=pop, position=list(position), yaw=yaw)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError) as exc:
        raise ValueError("unverified quest landing") from exc


def landing(ctx, zone, *, target=None, marker=None):
    """Get the reviewed scene destination. Multiple points require independent witnesses."""
    return _landing(ctx, zone, target=target, marker=marker)


def exit_landing(ctx, zone):
    """Get the reviewed return point or closing destination by the next issuer."""
    return _landing(ctx, zone, closing=True)


# Quest, step -> next step, source kind, actor, layout, source zone, scene,
# original clip ID, next NPC layout, exact unmodified OnScene calls.
_MOVES = {
    (68054, 2): (255, "npc", 1021692, 6872586, 614, 7, None, 6843948,
                 "b3fe7fe9c713cef82dba95b337d97b91ac8205ea5d5ba318aa141854b39e8149"),
    (70207, 3): (4, "npc", 1044241, 9553107, 958, 16, 2970, 9723266,
                 "4a9e593ac924a5c083e114993c720d6764bdd1c9ae271dd1e224151ead9f0ffe"),
    (70454, 2): (3, "npc", 1046986, 10441262, 1190, 5, None, 10441271,
                 "d55a8e5164b9636404a09bbf94b4cccef3b1865b103cd073aa0734278f8e8e8f"),
    (69595, 3): (255, "npc", 1036342, 8658775, 419, 15, 2479, 8659017,
                 "08d6fcac62b71653568e79978b82812da80e687594ec5f046f9d713e254bea69"),
    (70432, 2): (3, "npc", 1046940, 10306226, 1185, 17, 3306, 10306227,
                 "8996ca4e28b329f2eae7b39d768b1d4e9255270fba0843fb30e387b9caec9b7f"),
    (70464, 2): (255, "npc", 1047397, 10412211, 1191, 8, 3349, 10412219,
                 "9a03fc797cba63813c81bbf1fa0d156888b38d2b5664c0331f9cafe61db1d9ba"),
    (70838, 3): (255, "eobj", 2014675, 11546853, 1186, 11, 3578, 11547051,
                 "9ec7c7c3707ddbe2fbbde75c083ae7cf70211de3c2cc26694ce671d0e60c8992"),
}


_PREVIOUS = {68054: 68053, 70207: 70206, 70454: 70453}

# A single unassigned scene lies between the objective and its ambient NPC.
# Bind it to the talk only if both dispatch indices, the continuation and the
# next objective agree. The host still receives just one completed talk.
_TAILS = {
    68054: ("cutscene", 1020519, [173.785, 5.17, -417.38],
            "a06b9e044196e3a7c494c7f15b937dd961f06862ce36c21f7f95a08005a5665c"),
    70454: ("talk", 1046988, [302.968, -15.641, -514.672],
            "ddc78ae4b1aff9a88732ef60938a112216464925720c986504b314c8370b3aa3"),
}


def _definition_ready(index):
    state = index["readiness"]
    return (state["mappedForPlay"] is True and state["mappedButUnconfirmed"] is False
            and not state["stepsWithoutMapping"] and not state["stepsWithOrderDpOnly"]
            and not index["noScene"])


def _continued(ctx, step, target, head, next_layout):
    import msq_steps as st

    q, definition, dispatch, raw = ctx["id"], ctx["definition"], ctx["dispatch"], ctx["raw"]
    role, npc, position, digest = _TAILS[q]
    n = head + 1
    spare = [dict(scene=n, role=role)]
    entries = [v for v in dispatch["interactions"] if v["sequence"] == step["seq"]]
    next_step = definition["steps"][step["seq"] + 1]
    following, = (v for v in dispatch["interactions"] if v["sequence"] == next_step["seq"] and v["completesStep"])
    _require(dispatch["unusedScenes"] == definition["sceneDispatch"]["unusedScenes"] == spare
             and not step.get("candidateScenes") and not step.get("unpinnedAmbient")
             and [v["headScene"] for v in entries] == [v["headScene"] for v in step["interactions"]]
             == [v["scene"] for v in step["scenes"]] == [head, n+1]
             and entries[1]["completesStep"] is False and entries[1]["confidence"] == "join"
             and following["headScene"] == n+2 and following["actor"]["id"] == npc
             and st._target(ctx, next_step, "npc") == (npc, next_layout, target[2], position))
    for links in (dispatch["interactions"], (v for s in definition["steps"] for v in s["interactions"])):
        for link in links:
            _require(n != link["headScene"] and n not in [p["scene"] for p in link["playPlan"]]
                     and n not in [s["scene"] if isinstance(s, dict) else s for s in link["scenes"]])
    st._script(ctx, [head])
    tail, = (v for v in raw["scenes"] if v["scene"] == n)
    calls = tail["steps"]
    _require(tail["handler"] == f"OnScene{n:05d}" and tail["params"] == ["quest", "player", "target"]
             and _digest(calls) == digest and calls[-1]["method"] == "return" and not calls[-1]["args"])
    if q == 68054:
        # The invitation to enter is followed by the only movie. Both TC
        # sheets repeat its identical reference. Play the scene just once.
        key = "NCUT_EVENT_04130"
        st._script(ctx, [n])
        _require(raw["defines"][key]["value"] == 1448
                 and [v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == key] == [1448, 1448]
                 and all([v["cutsceneId"] for v in src["cutscenes"] if v["instruction"] == key] == [1448, 1448]
                         for src in (ctx["story"], definition)))
    else:
        # Both scenes bind the same companion. Preserve the entire client
        # menu. Its result is neither returned nor used to branch or cancel.
        menu, = (v for v in calls if v["kind"] == "menu")
        _require(menu["method"] == "Menu" and len(menu["texts"]) == 3 and not menu.get("condition")
                 and not any("ret#" in str(v) or st._uses_result(v.get("args"), menu["id"]) for v in calls)
                 and all(v["kind"] in st._PRESENTATION or v is menu for v in calls)
                 and all(v["kind"] == "camera" for v in calls if v.get("condition")))
        for key, value in (("BIND_ACTOR_00496", 10441263), ("LOC_POS_ACTOR0", 10654414)):
            _require(raw["defines"][key]["value"] == value
                     and [v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == key] == [value])
    site = validate_site(ctx, "npc", *target, [head, n])
    _require(site["scenes"] == [head, n] and site["clips"] == ([n] if q == 68054 else [])
             and site["fade"] is (q == 70454))
    site["move"] = landing(ctx, target[2])
    return site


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
             and entry["confidence"] == ("join" if q in _TAILS else
                                         "order-dp" if q in (69595, 70432) else "order-exact")
             and not dispatch.get("override") and not dispatch.get("previousBuildDisagreements")
             and cross["readable"] is True and cross["orderConsistent"] is True
             and not cross["violations"] and not (cross.get("conflicts") if q == 70207 else cross["conflicts"])
             and all(v["hasCutscene"] is (clip is not None) and v["needsFadeOrZoneMove"] is False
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
    _require(handler["handler"] == f"OnScene{n:05d}" and _digest(calls) == digest)
    if q in _PREVIOUS:
        _require(batch.criteria(ctx)["previous"] == [_PREVIOUS[q]]
                 and cross == ctx["definition"]["sceneDispatch"]["crossCheck"]
                 and _definition_ready(ctx["definition"]["sceneDispatch"])
                 and handler["params"] == ["quest", "player", "target"]
                 and not dispatch["noScene"] and not step.get("candidateScenes")
                 and [v["actor"]["define"] for v in dispatch["interactions"] if v["sequence"] == seq] == names)
    if q in _TAILS:
        _require(entry["scenes"][0]["role"] == "talk" and not entry["scenes"][0]["cutscenes"])
        return dict(seq=seq, op="talk", sites=[_continued(ctx, step, target, n, next_layout)], block="")
    film, = (v for v in calls if v["method"] == "PlayCutScene")
    key = film["args"][0]["define"]
    _require(entry["scenes"][0]["role"] == "cutscene"
             and entry["scenes"][0]["cutscenes"] == [dict(define=key, id=clip)]
             and all([v["cutsceneId"] for v in source["cutscenes"] if v["instruction"] == key] == [clip]
                     for source in (ctx["story"], ctx["definition"])))
    site = validate_site(ctx, kind, *target, [n])
    destination, = steps[seq+1]["targetEnpc"]
    _require(site["clips"] == [n] and site["fade"] is False and destination["levelRow"] == next_layout)
    if q == 70207:
        _require(not dispatch["unusedScenes"] and not ctx["definition"]["sceneDispatch"]["unusedScenes"]
                 and raw["defines"][key]["value"] == clip and destination["territoryId"] == zone
                 and destination["position"] == [150.051, -20.208, 509.909])
        site["move"] = landing(ctx, zone, target=destination["position"])
    else:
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
