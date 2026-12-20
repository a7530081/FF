"""Resolve named route overlays for both children before either one starts.

Run with -I -S -B. No arguments prints only changed route settings as JSON.
--keys and --list display the output allowlist and the supported selectors.
The existing service selector is expanded by each child, never exported here.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
import sys

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parents[1]

def _data_directory(root):
    # The isolated launcher shares exactly one project data tree. Never trust
    # an arbitrary environment root or resolve every child link as legitimate.
    data = root / "data"
    if (root.parent.parts[-3:] == ("work", "codex", "cache")
            and re.fullmatch(r"live-[0-9a-f]{8}", root.name)):
        expected = root.parents[3] / "data"
        if data.resolve(strict=True) != expected or expected.resolve(strict=True) != expected:
            raise ValueError("Unexpected isolated data directory")
        data = expected
    return data / "original-client"


_DATA = _data_directory(_ROOT)

# Reuse both existing menus. New stages extend an already validated coast route.
sys.path[:0] = [str(_HERE), str(_HERE.parent / "codex/integration/arr-continuation")]
try:
    import arr_profile
    import arr_handoff
    import continuation
    import local_services
    import expansion_quests
finally:
    del sys.path[:2]

SELECTOR = arr_profile.SELECTOR
_CONTEST = "OF_QB59_CONTEST"
_TITAN = "OF_DUTY_TITAN_TRIAL"
_BRAY = "OF_DUTY_BRAY_TRIAL"
# Ordered extensions reuse the preceding profile. Keep the older city-camp
# and limsa-rescue names independent.
_EXTENSIONS = {
    "campfire": (((66503, "trial-scene"), (69406, "trial-scene"), (66511, "base")), ("QB86",)),
    "wind": (((66055, "trial-scene"), (66056, "base"), (66514, "base"), (66516, "base")),
             ("DUTY_GARUDA_TRIAL", "SPARK_REPORT")),
    "breakout": (((66517, "trial"), (66518, "trial"), (66519, "trial-scene"), (66520, "base"),
                  (66522, "trial"), (66537, "trial"), (66538, "trial"), (69407, "trial")), ("QB62",)),
    "council": (((66540, "trial-scene"), (66541, "trial-scene"), (66057, "trial-scene"),
                 (66058, "trial-scene")), ("QB63", "QB64", "QB65", "WORKSHOP_TRIAL")),
    "archon": (((70057, "trial-scene"),), ("QB5060",)),
    "finale": (((66573, "base"), (69408, "trial-scene"), (69409, "trial"), (70058, "trial"),
                (66711, "base")), ("DUTY_CASTRUM_TRIAL", "DUTY_PRAETORIUM_TRIAL",
                                   "DUTY_ULTIMA_TRIAL", "QB5061")),
    "dawn": (((69410, "trial-scene"), (69411, "base"), (69412, "base"), (69413, "base"),
              (66725, "base")), ("DAWN", "CHASE")),
    "escort": (((66726, "trial-scene"),), ("MOOGLE_ESCORT",)),
    "crown": ((), ("DUTY_MOOGLE_TRIAL",)),
}
_CONTEST_BASE = {f"{city}-{stage}": f"{city}-coast"
                 for stage in ("contest", "banquet", "titan", "aftermath", "highlands", "vigil", "return", *_EXTENSIONS) for city in continuation.CITIES}
# chain.json rows 145..160. The old segment replay uses these trial IDs as a
# continuation of the coast. Only 66391 overrides the ordinary scene file.
BANQUET = (
    (66348, "trial"), (66350, "base"), (69401, "trial"), (66357, "trial"),
    (66358, "trial"), (66367, "base"), (66368, "trial"), (69402, "base"),
    (66376, "base"), (66379, "base"), (66381, "base"), (66382, "base"),
    (66384, "trial"), (66386, "trial"), (66391, "trial-scene"), (66392, "trial"),
)
AFTERMATH = ((66053, "trial"), (69403, "base"), (66412, "trial-scene"), (66414, "base"))
HIGHLANDS = (
    (66054, "trial-scene"), (66419, "base"), (66420, "base"), (66422, "trial-scene"),
    (66423, "base"), (66425, "trial-scene"), (66426, "trial-scene"), (66433, "base"),
    (66446, "trial"), (66447, "trial-scene"),
)
VIGIL = (
    (66448, "trial-scene"), (69404, "base"), (66460, "base"), (66463, "trial"),
    (69405, "base"), (66474, "base"), (66475, "trial-scene"), (66476, "trial-scene"),
    (66477, "trial-scene"), (66488, "trial-scene"),
)
RETURN = ((66489, "base"), (66491, "base"), (66492, "trial-scene"), (66495, "base"),
          (66496, "base"), (66497, "base"), (66498, "base"), (66499, "base"))
_VIGIL_FLAGS = frozenset(("OF_QB60", "OF_QB61", "OF_DUTY_VIGIL_TRIAL"))
_TITAN_ROUTE = BANQUET + ((66393, "trial"),)
_SEGMENTS = {"banquet": BANQUET, "titan": _TITAN_ROUTE,
             "aftermath": _TITAN_ROUTE + AFTERMATH,
             "highlands": _TITAN_ROUTE + AFTERMATH + HIGHLANDS,
             "vigil": _TITAN_ROUTE + AFTERMATH + HIGHLANDS + VIGIL,
             "return": _TITAN_ROUTE + AFTERMATH + HIGHLANDS + VIGIL + RETURN}
_STAGE_FLAGS = {"vigil": _VIGIL_FLAGS, "return": _VIGIL_FLAGS}
_previous = "return"
for _stage, (_quests, _flags) in _EXTENSIONS.items():
    _SEGMENTS[_stage] = _SEGMENTS[_previous] + _quests
    _STAGE_FLAGS[_stage] = _STAGE_FLAGS[_previous].union("OF_" + f for f in _flags)
    _previous = _stage
_LATE_FLAGS = _STAGE_FLAGS["crown"] | {"OF_DUTY_THUNDER_TRIAL", "OF_THUNDER_PHASES", "OF_DUTY_LEVIATHAN_TRIAL"}
_TIDAL = "tidal-check"
_THUNDER = ("thunder-check", "thunder-phases-check")
# An explicit observation profile for the first city convergence. Do not
# change normal progression, grant an unlock or auto-confirm duty entry.
_SASTASHA_CHECK = {f"{city}-sastasha-check": f"{city}-sastasha" for city in continuation.CITIES}
_NEXT_DUTY_CHECK = {f"{city}-{suffix}-check": (f"{city}-{suffix}", cfc, required)
                    for city in continuation.CITIES for suffix, cfc, required in (
                        ("tamtara", 2, ("65781", "66213")),
                        ("copperbell", 3, ("65781", "66213", "66196")))}
_PROBE_FLAGS = {"OF_DUTY_SASTASHA_GATE": "1", "OF_SASTASHA_PRESENCE": "1", "OF_E27_LOOT_COFFERS": "1",
                "OF_DUTY_EOBJ_HANDLER": "coral", "OF_DUTY_ENTER_ARG": "1"}
PROFILES = arr_profile.PROFILES + continuation.PROFILES + tuple(_CONTEST_BASE) + tuple(_SASTASHA_CHECK) + tuple(_NEXT_DUTY_CHECK) + _THUNDER + (_TIDAL,) + (arr_handoff.PROFILE,)
_LOCK = "OF_QUEST_LOCK_INTERIM"

# Deliberately independent of preset expansion: a new switch needs review here.
_CITY_TRAVEL = {"OF_CITY_FLIGHT": "1", "OF_CITY_FLIGHT_CONFIRM": "1"}
# The dedicated finder profiles need the verified combat tables even when
# the caller has not requested the separate, much wider systems profile.
_EARLY_CORE = frozenset(("OF_DUTY_HP_REFERENCE", "OF_DUTY_HP_ESTIMATES",
                         "OF_MOB_SKILLS", "OF_FIELD_ACTION_RANGE", "OF_DUTY_COMPANION_DODGE"))
_EARLY_COMBAT = _EARLY_CORE | {"OF_DUTY_CAST_TRIAL", "OF_COPPERBELL_ARENA"}
_EARLY_CAST_FILES = {2: "encounters/e28-arr-d1/cfc2-tam-tara.json",
                     3: "encounters/e28-arr-d1/cfc3-copperbell.json"}
KEYS = arr_handoff.DEDICATED | frozenset(_CITY_TRAVEL) | frozenset(_PROBE_FLAGS) | _EARLY_COMBAT | _LATE_FLAGS | frozenset("OF_" + key for key in """
AMBUSH BEACON CONTACT DUTY DUTY_BRAY_TRIAL DUTY_TITAN_TRIAL DUTY_COMBAT DUTY_MANOR_TRIAL DUTY_TOTO_TRIAL DUTY_WIRE
E27_GC EXPANSION_TERRAIN FLOATING KEEPSAKE LIMSA_TOOLS MILKROOT MUSHROOMS OPENING
QB11 QB12 QB13 QB14 QB18_TRIAL QB24 QB35 QB36 QB38 QB39 QB44 QB45 QB46 QB47 QB48
QB57 QB57_NAMES QB58 QB58_NAMES QB59_CONTEST QB_PROMPT QUEST_ALLOW_HANDOVER QUEST_BATTLE
QUEST_CUTSCENE_FLAGS QUEST_EMOTE QUEST_EOBJ QUEST_EOBJ_SPAWN QUEST_EVENT_ENEMIES
QUEST_EXCHANGE QUEST_INTRO QUEST_LOCK_INTERIM QUEST_RANGE QUEST_RANGE_FALLBACK
QUEST_REPORT_TRADE QUEST_SCENE_FLAGS QUEST_SHIP_PARTS QUEST_TRADE_MULTI QUEST_TRIAL
QUEST_VARS QUEST_VARS_SEED ROOM_WARP SCENES_NEW SUPPLY SURVEY SYLPH_LETTER TAVERN WINE
""".split())
_OFF_ONLY = {"OF_ARR_LIVE_ULDAH", "OF_NO_QUESTS", "OF_NO_TRAVEL", "OF_THUNDER_REPLAY"}
_INPUTS = KEYS.union(_OFF_ONLY, local_services.SYSTEMS, {local_services.SELECTOR})


def _options(env):
    # Look at names only until a profile has been requested. Never read or echo
    # values from unrelated keys, including unknown names in guarded namespaces.
    if any(key.upper() == "OF_DUTY_LEVIATHAN_TRIAL" for key in env):
        raise ValueError("The Leviathan duty switch requires a named profile")
    if any(key.upper() == "OF_DUTY_MOOGLE_TRIAL" for key in env):
        raise ValueError("The Moogle duty switch requires a named profile")
    if any(key.upper() == _CONTEST for key in env):
        raise ValueError("The contest switch must come from a named profile")
    names = [key for key in env if key.upper() == SELECTOR]
    if len(names) > 1:
        raise ValueError("Duplicate ARR selector")
    if not names:
        return {}
    name = env[names[0]]
    if name == "":
        return {}
    if name not in PROFILES:
        raise ValueError("Unknown ARR profile")
    options = {SELECTOR: name}
    for raw in env:
        key = raw.upper()
        if key == SELECTOR:
            continue
        if key in _INPUTS:
            if key in options:
                raise ValueError("Duplicate content setting")
            value = env[raw]
            if key in _OFF_ONLY and value not in ("0", ""):
                raise ValueError("Conflicting content setting")
            options[key] = value
        elif (key.startswith(arr_profile._SCOPED) or key in arr_profile._OTHER
              or key in continuation._EXTRAS or name.endswith(("-escort", "-crown")) and key.startswith("OF_MOOGLE_")):
            raise ValueError("Unsupported content setting")
    return options


def _exists(relative):
    # Only fixed project dependencies requested by the named presets are probed.
    path = _DATA / relative
    if Path(relative).anchor or not path.is_relative_to(_DATA) or ".." in path.parts or path.resolve() != path:
        raise ValueError("Invalid content dependency")
    return path.is_file()


def _dependency(relative, limit):
    if not _exists(relative):
        raise ValueError("Missing profile dependency: " + relative)
    with (_DATA / relative).open("rb") as source:
        raw = source.read(limit + 1)
    if not 0 < len(raw) <= limit:
        raise ValueError("Invalid profile dependency size")
    return raw


def _validate_contest():
    # The binding is pinned identically to QuestBattlePrompt. The scene contains
    # the seq 1 prompt for battle 59 and the distinct seq 255 reward interaction.
    for path, digest in (
        ("quest-battles/instance-qb59.json", "ed18945897a8eacd18780e12430515c7214f9e8632ca28704cb965938724a1e6"),
        ("quests/scenes/66347.json", "fcb39daabb49ab1ae8d014ecbf6249ed66427197a41d36cbf925be7b224a41df"),
    ):
        raw = _dependency(path, 8192)
        if hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != digest:
            raise ValueError("Unreviewed contest dependency: " + path)
    if _exists("quests/trial/66347.json") or _exists("quests/trial/scenes/66347.json"):
        raise ValueError("Unexpected contest override")
    # Quest 66347 already lives in the base catalogue. It does not belong in
    # OF_QUEST_TRIAL or in the ordinary defeat-all battle bindings.
    try:
        base = json.loads(_dependency("quest-battles/instance-bindings.json", 1024*1024))
        quests = json.loads(_dependency("quests/playable.json", 4*1024*1024))
        matches = [row for row in quests["quests"] if row["questId"] == 66347]
        if (not isinstance(base["battles"], list)
                or any(b["questBattleId"] == 59 or b["questId"] == 66347 for b in base["battles"])
                or len(matches) != 1 or matches[0]["requirements"]["previous"] != [66346]
                or matches[0]["sceneMapFile"] != "scenes/66347.json"
                or [b["questBattleId"] for b in matches[0]["questBattles"]] != [59]
                or "quest-battle" not in matches[0]["capabilities"]):
            raise ValueError("Ambiguous or mismatched contest route")
    except (KeyError, TypeError, json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError("Malformed contest catalogue") from exc
    return quests["quests"]


def _check_bray():
    # Match the host's CFC 8 clearance path. Multiple distinct NPC bases
    # have the same display name. Only the upper placement can issue credit.
    if _exists("spawns/1041.json"):
        raise ValueError("Ambiguous Brayflox encounter source")
    doc = json.loads(_dependency("duties/cfc-8.json", 1024*1024))
    duty = doc["duty"]
    if ((duty["cfc"], duty["territoryType"], duty["bg"], duty["unlock"]["msqQuest"]["id"],
         duty["totalPlayers"], duty["levelRequired"]) != (8, 1041, "s1d2", 66368, 4, 32)
            or [(b["role"], b["bnpcNameId"]) for b in doc["bosses"]] != [("final", 1279)]):
        raise ValueError("Mismatched Brayflox duty")
    data = json.loads(_dependency("spawns/encounters/1041.json", 1024*1024))
    target = [(g["bnpcBase"]["value"], g["bnpcName"]["id"]["value"], p["layer"])
              for g in data["ambient"] for p in g["points"] if p["instanceId"] == 3977791]
    if (data["territory"]["territoryType"] != 1041 or data["territory"]["bg"] != "s1d2"
            or data["x_arr"]["contentFinderCondition"]["contentFinderConditionId"] != 8
            or target != [(428, 1279, "LVD_BNPC_02")]):
        raise ValueError("Mismatched Brayflox target")


_EXTENSION_IDS = frozenset(qid for rows, _ in _EXTENSIONS.values() for qid, _ in rows)
_BATTLE_SOURCES = {66503: (3, 86, 330), 66519: (2, 62, 304), 66540: (2, 63, 308),
                   66541: (10, 64, 309), 66057: (5, 65, 305)}


_FINAL_BATTLES = {
    # Independent host bindings, never generic defeat-all entries.
    # quest: seq, battle, cfc, zone, level, arrivals, LF binding hash
    70057: (3, 5060, 865, 1049, 49, [(4, 140)],
            "2b05d85e6c0970a07962e51d45f69ae15fe66ad797a4cf19918faf3f876e3ded"),
    70058: (6, 5061, 867, 1052, 50, [(3, 1053), (5, 1053), (7, 212)],
            "90c632927c7502064b9bd06f0e0386f167f869ae4a7157d13664d9b9b69b6f22"),
}


def _check_trial_actors(expected):
    bases = json.loads(_dependency("bnpc-models-trials.json", 64*1024))["bases"]
    for base, model, kind in expected:
        row = bases[str(base)]
        # Base 1872 uses the humanoid customization path with model 0.
        if ((row["modelChara"], row["modelType"]) != (model, kind) or len(row["gear"]) != 10
                or kind == 1 and len(row["customize26"]) != 26):
            raise ValueError(f"Incomplete trial actor {base}")
    return bases


def _check_final_battle(q, battles, scene):
    qid = q["questId"]
    seq, qb, cfc, zone, level, arrivals, digest = _FINAL_BATTLES[qid]
    binding = _dependency(f"quest-battles/instance-qb{qb}.json", 8192)
    regular = json.loads(_dependency("quest-battles/instance-bindings.json", 1024*1024))
    meta = json.loads(_dependency(f"duties/e27-2x-b/{cfc}.json", 64*1024))
    d = meta["duty"]
    if (hashlib.sha256(binding.replace(b"\r\n", b"\n")).hexdigest() != digest
            or any(b["questBattleId"] == qb or b["questId"] == qid for b in regular["battles"])
            or battles != [(seq, qb)] or [b["questBattleId"] for b in q["questBattles"]] != [qb]
            or [(s["seq"], s["arrivalTerritory"]) for s in q["steps"] if s.get("arrivalTerritory")] != arrivals
            or (meta["cfc"], meta["entryRequirements"]["quest"]["id"], d["instanceContentRow"],
                d["territoryType"], d["party"]["totalPlayers"], d["levelRequired"], d["levelSync"])
            != (cfc, qid, qb, zone, 1, level, 50)):
        raise ValueError(f"Invalid solo battle source for {qid}")
    if qid == 70057:
        _check_trial_actors(((1439, 546, 1), (1872, 0, 1)))
        expected = [(0, 1006690, [0, 1]), (1, 1006578, [2]), (2, 1006633, [3]),
                    (3, 2002252, [7]), (4, 5020000, [11]), (255, 1006578, [12])]
        sites = [(t["territoryId"], t["eobjId"], t["levelRow"])
                 for s in q["steps"] if s["seq"] == 3 for t in s["targetEobj"]]
        if (_scene_rows(scene, (0, 1, 2, 3, 4, 255)) != expected or sites != [(140, 2002252, 4301817)]
                or not _exists("npcs/140.json") or not _exists("npcs/212.json")):
            raise ValueError("Incomplete Archon entry or return")
    else:
        actors = json.loads(_dependency("npcs/1053.json", 256*1024))["npcs"]
        if ([(a["enpcBaseId"], a["instanceId"]) for a in actors if a["enpcBaseId"] == 1039201]
                != [(1039201, 9164247)] or not _exists("travel/zone-lines.json") or not _exists("npcs/147.json")):
            raise ValueError("Incomplete finale staging area")


def _scene_rows(scene, sequences):
    return [(i["sequence"], i["actor"]["id"], [s["scene"] for s in i["scenes"]])
            for i in scene["interactions"] if i["sequence"] in sequences]


# These opt-in duties are not normal entries in duties/index.json. Validate
# their individual files and placements before exposing any part of a route.
_LATE_DUTIES = {
    15:  (1043, "w1d4", 15, 69409, 4, 90),
    16:  (1044, "w1d5", 86, 70058, 4, 120),
    830: (1048, "w1d5", 20082, 70058, 4, 60),
    72:  (281, "o1fa", 20017, 66897, 8, 60),
    77:  (374, "f1fb", 20022, 69421, 8, 60),
}
_FINAL_TARGETS = {
    15: [(4248226, 1882, 557, 6, "LVD_bnpc_mboss_02"),
         (4248840, 1883, 2116, 6, "LVD_bnpc_mboss_03"),
         (4249676, 2027, 2118, 6, "LVD_bnpc_boss"),  # alternate, no death credit
         (4302710, 1438, 2118, 2, "LVD_bnpc_boss")],
    16: [(4304853, 1972, 2134, 6, "LVD_bnpc_mboss_01"),
         (4305469, 1437, 2135, 2, "LVD_bnpc_mboss_01"),
         (4305650, 1441, 2136, 2, "LVD_bnpc_mboss_01"),
         (4305720, 1976, 2143, 2, "LVD_bnpc_boss_02")],  # QB5061 source
    830: [(4305689, 1974, 2137, 2, "LVD_bnpc_boss_01"),
          (4305719, 1975, 2137, 2, "LVD_bnpc_boss_02")],
}


def _check_late_duties(*cfcs):
    index = json.loads(_dependency("duties/index.json", 256*1024))
    if any(row["cfc"] in cfcs for row in index["duties"]):
        raise ValueError("Trial duty already in default catalogue")
    for cfc in cfcs:
        zone, bg, instance, quest, size, minutes = _LATE_DUTIES[cfc]
        doc = json.loads(_dependency(f"duties/cfc-{cfc}.json", 1024*1024))
        d = doc["duty"]
        if (_exists(f"spawns/{zone}.json") or (d["cfc"], d["territoryType"], d["bg"],
                d["instanceContentRow"], d["unlock"]["msqQuest"]["id"], d["totalPlayers"],
                d["levelRequired"], d["levelSync"], d["timeLimitMin"], doc["bosses"])
                != (cfc, zone, bg, instance, quest, size, 50, 50, minutes, [])):
            raise ValueError(f"Mismatched trial duty {cfc}")
        source = f"spawns/encounters/{zone}.json"
        if cfc in (72, 77):
            if _exists(source):
                raise ValueError(f"Ambiguous trial encounter source for {cfc}")
            if cfc == 72:
                seen = {(o["bnpcBase"], o["bnpcNameId"]) for o in doc["observedOnlyNames"] if o["rows"] > 0}
                if (_exists("spawns/281.hp.json") or _exists("spawns/encounters/281.hp.json")
                        or not {(2663, 2550), (2694, 2551)} <= seen):
                    raise ValueError("Missing Leviathan head or tail")
            continue
        data = json.loads(_dependency(source, 1024*1024))
        expected = _FINAL_TARGETS[cfc]
        ids = {row[0] for row in expected}
        actors = sorted((p["instanceId"], g["bnpcBase"]["value"], g["bnpcName"]["id"]["value"],
                         g["x_arr"]["bnpcBaseSheet"]["value"]["rank"], p["layer"])
                        for g in data["ambient"] for p in g["points"] if p["instanceId"] in ids)
        if (actors != expected or data["territory"]["territoryType"] != zone
                or data["territory"]["bg"] != bg
                or data["x_arr"]["contentFinderCondition"]["contentFinderConditionId"] != cfc):
            raise ValueError(f"Mismatched trial encounter {cfc}")


# Sequence, territory, ENpcBase, placement and first scene. A dialogue at
# another location or a repeat line cannot stand in for a progress target.
_DAWN_TARGETS = {
    69410: ((0, 212, 1006693, 4497337, 0), (1, 212, 1007722, 4497327, 2),
            (2, 137, 1006273, 4258385, 3), (3, 137, 1006309, 4258213, 5),
            (3, 137, 1006306, 4258196, 6), (4, 137, 1006305, 4258062, 7),
            (6, 137, 1007738, 4500963, 13), (255, 137, 1007752, 4497680, 14)),
    69411: ((0, 137, 1007739, 4497684, 0), (255, 212, 1006693, 4497337, 4)),
    69412: ((0, 212, 1006693, 4497337, 0), (1, 212, 1006693, 4497337, 3),
            (255, 156, 1006530, 4264514, 4)),
    69413: ((0, 156, 1006530, 4264514, 0), (1, 140, 1003785, 3985698, 2),
            (2, 212, 1006693, 4497337, 4), (255, 132, 1000168, 1141151, 6)),
    66725: ((0, 132, 1000168, 1141151, 0), (1, 205, 1003027, 3877984, 2),
            (255, 133, 1000692, 1170796, 8)),
}


def _check_dawn_placements():
    required = {}
    for targets in _DAWN_TARGETS.values():
        for _, zone, actor, row, _ in targets:
            required.setdefault(zone, set()).add((actor, row))
    for zone, targets in required.items():
        doc = json.loads(_dependency(f"npcs/{zone}.json", 1024*1024))
        placed = [(a["enpcBaseId"], a["instanceId"]) for a in doc["npcs"]]
        if doc["territory"] != zone or any(placed.count(pair) != 1 for pair in targets):
            raise ValueError(f"Missing or ambiguous Dawn actor in {zone}")
        if zone == 137 and [(a["eobjBaseId"], a["instanceId"]) for a in doc["eobjs"]
                            if a["instanceId"] == 4500970] != [(2002841, 4500970)]:
            raise ValueError("Mismatched chase object")


def _check_dawn(q, scene):
    qid = q["questId"]
    targets = _DAWN_TARGETS[qid]
    actors = [(s["seq"], t["territoryId"], t["enpcBaseId"], t["levelRow"])
              for s in q["steps"] for t in s["targetEnpc"]]
    expected = [(seq, actor, head) for seq, _, actor, _, head in targets]
    mapped = [(i["sequence"], i["actor"]["id"], i["headScene"])
              for i in scene["interactions"] if i["completesStep"]]
    actions = [(s["seq"], i["actorId"], i["headScene"]) for s in q["steps"]
               for i in s["interactions"] if i["completesStep"]]
    steps = {s["seq"]: s for s in q["steps"]}
    if (q["level"] != 50 or actors != [t[:4] for t in targets] or mapped != expected or actions != expected
            or [s["seq"] for s in q["steps"]] != [*range(len(steps) - 1), 255]
            or len(steps) != len({s[0] for s in targets}) + int(qid == 69410)):
        raise ValueError(f"Incomplete Dawn targets for {qid}")
    if qid == 69412:
        # This handover must be attached to the report, not the previous talk.
        for records in (steps[255]["interactions"], scene["interactions"]):
            if [(i["headScene"], [t["eventItemId"] for t in i["tradeItems"]])
                    for i in records if i["handsOverItems"]] != [(4, [2002997])]:
                raise ValueError("Unexpected Dawn handover")
        if _scene_rows(scene, (255,)) != [(255, 1006530, [4, 5])]:
            raise ValueError("Missing Dawn handover response")
    if qid != 69410:
        return
    # Entering the range alone is not a win. Require the reviewed enemy
    # placement and keep the three warning/denial lines non-progressing.
    triggers = json.loads(_dependency("quests/range-triggers.json", 256*1024))["rows"]
    ranges = [r for r in triggers if r["questId"] == qid]
    step = steps[5]
    if (q["trial"]["switch"] != "OF_CHASE" or step["type"] != "station-proof"
            or [(t["qty"], t["counter"]) for t in steps[3]["todos"]] != [(2, "UI8AL")]
            or [(t["territoryId"], t["eobjId"], t["levelRow"]) for t in step["targetEobj"]]
            != [(137, 2002841, 4500970)] or ranges != [step["eventRange"]]
            or [(r["seq"], r["territory"], r["levelRow"], r["eventType"], r["shape"], r["serverEffect"])
                for r in ranges] != [(5, 137, 8308399, 10, "cylinder", "none")]
            or _scene_rows(scene, (5,)) != [(5, 1007738, [8]), (5, 2002841, [10]), (5, 1006305, [12])]):
        raise ValueError("Mismatched Dawn chase trigger")
    enemies = [(e["bnpcBaseId"], e["bnpcNameId"], e["eventEnemy"]["levelRow"],
                e["eventEnemy"]["placement"]["territoryId"], e["eventEnemy"]["placement"]["object"])
               for e in q["trial"]["eventEnemies"]]
    models = json.loads(_dependency("bnpc-models.json", 1024*1024))["bases"]
    if enemies != [(320, 687, 4500980, 137, 320)] or models["320"]["modelChara"] != 198:
        raise ValueError("Missing Dawn chase enemy")


def _check_crown_tail(q, scene, steps):
    # The shared data can describe the continuation without authorizing it.
    # Entry, return and report each need a different server confirmation.
    if (q["trial"]["continuation"] != {
            "switch": "OF_DUTY_MOOGLE_TRIAL", "fromSequence": 7, "cfcId": 66,
            "territoryId": 1067, "arrivalTerritory": 152, "reportSequence": 255}
            or (steps[7]["listener"], steps[7]["territoryId"], steps[7]["instanceContentRow"],
                steps[8]["listener"]) != (5010000, 1067, 20011, 5020000)
            or any(s.get("dutyClearCfcId") != (66 if s["seq"] == 7 else None)
                   or s.get("arrivalTerritory") != (152 if s["seq"] == 8 else None) for s in q["steps"])
            or steps[7]["interactions"] or steps[7]["scenes"]
            or any(steps[i]["targetEnpc"] for i in (7, 8))
            or [r["sequence"] for r in scene["interactions"] if r["sequence"] not in range(7)] != [8, 255]):
        raise ValueError("Invalid Moogle entry or return gate")
    for seq, actor, trigger, head in ((8, 5020000, "duty-entry", 32), (255, 1007862, "talk", 35)):
        actions = steps[seq]["interactions"]
        mapped = [r for r in scene["interactions"] if r["sequence"] == seq]
        if (len(actions) != 1 or len(mapped) != 1 or actions[0].get("actorId") != actor
                or mapped[0]["actor"]["id"] != actor or mapped[0].get("nextSequenceOnComplete") is not None
                or _scene_rows(scene, (seq,)) != [(seq, actor, [head])]
                or [(s.get("scene"), s.get("reward"), s.get("completed")) for s in steps[seq]["scenes"]]
                != [(head, seq == 255, seq == 255)]
                or any(r.get("trigger") != trigger or r.get("headScene") != head
                       or r.get("completesStep") is not (seq == 255)
                       or [p["scene"] for p in r.get("playPlan", ())] != [head] for r in actions + mapped)):
            raise ValueError("Unexpected Moogle arrival or report action")
    people = [q["receiver"], *steps[255]["targetEnpc"]]
    if (len(people) != 2 or any((r["territoryId"], r["enpcBaseId"], r["levelRow"]) != (153, 1007862, 4307834)
                                for r in people)):
        raise ValueError("Unexpected Moogle report actor")


def _check_crown_sources():
    # CFC 66 already has an index entry, unlike the earlier unlisted trials.
    index = json.loads(_dependency("duties/index.json", 256*1024))
    entries = [(d["territoryType"], d["totalPlayers"], d["file"]) for d in index["duties"] if d["cfc"] == 66]
    doc = json.loads(_dependency("duties/cfc-66.json", 1024*1024))
    duty = doc["duty"]
    if (entries != [(1067, 8, "cfc-66.json")] or _exists("spawns/1067.json")
            or _exists("spawns/encounters/1067.json") or not _exists("monster-hp-v3.json")
            or (duty["cfc"], duty["territoryType"], duty["instanceContentRow"], duty["bg"],
                duty["unlock"]["msqQuest"]["id"], duty["totalPlayers"], duty["levelRequired"],
                duty["levelSync"], duty["timeLimitMin"]) != (66, 1067, 20011, "f1fa", 66726, 8, 50, 50, 60)):
        raise ValueError("Invalid Moogle duty or conflicting encounter")
    result = json.loads(_dependency("duties/result-contracts/66.json", 8192))
    if ((result["cfc"], result["territory"], result["quest"], result["partySize"],
         result["clearSequence"]) != (66, 1067, 66726, 8, [7])
            or result["registered"] is not False or result["finalDeathBinding"] is not None
            or result["objectives"] != [
                {"seq": 7, "result": 5010000, "territories": [1067], "acceptsClear": True},
                {"seq": 8, "result": 5020000, "territories": [152], "acceptsClear": False}]):
        raise ValueError("Invalid Moogle result contract")
    actors = {row["base"] for boss in doc["bosses"] for row in boss["bossMod"]["actors"].values()}
    observed = {(r["bnpcBase"], r["bnpcNameId"]) for r in doc["observedOnlyNames"] if r["rows"] > 0}
    bases = json.loads(_dependency("bnpc-models-moogle.json", 64*1024))["bases"]
    digest = hashlib.sha256(json.dumps(bases, sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest()
    if (any(14620 + i not in actors or (14620 + i, 718 + i) not in observed for i in range(8))
            or digest != "327e928deeb7dce5e6fd41c1e7ba36e061ab3fcabe308a4f9ef6351071e7b400"):
        raise ValueError("Unverified Moogle party or model")
    npc = json.loads(_dependency("npcs/153.json", 1024*1024))
    if (npc["territory"] != 153 or
            [(r["enpcBaseId"], r["instanceId"]) for r in npc["npcs"]].count((1007862, 4307834)) != 1):
        raise ValueError("Missing or ambiguous Moogle report placement")


def _check_escort(q, scene, *, crown=False):
    """The ordinary escort stops at 7 even when the shared tail is installed."""
    trial = q["trial"]
    steps = {step["seq"]: step for step in q["steps"]}
    tail = (7, 8, 255)
    if (q["nativeId"] != "GaiUse116_01190" or q["level"] != 50 or q["questBattles"]
            or trial["switch"] != "OF_QUEST_TRIAL + OF_MOOGLE_ESCORT" or trial["stopAt"] != 7
            or trial["blocked"] != ["CFC 66", "report", "reward"]
            or [(i["cfcId"], i["territoryId"]) for i in q["instances"]] != [(66, 1067)]
            or [s["seq"] for s in q["steps"]] != [*range(9), 255]
            or [s["type"] for s in q["steps"]] != ["accept", "talk", "enter-area", "talk", "escort",
                                                       "talk", "interact-eobj", "instance-entry", "instance-entry", "report"]
            or q["instances"][0]["levelRequired"] != 50):
        raise ValueError("Invalid escort boundary before CFC 66")
    if "continuation" in trial:
        _check_crown_tail(q, scene, steps)
    elif (crown or any(s.get("dutyClearCfcId") is not None or s.get("arrivalTerritory") is not None for s in q["steps"])
          or any(steps[seq]["scenes"] or steps[seq]["interactions"] for seq in tail)
          or any(i["sequence"] not in range(7) for i in scene["interactions"])):
        raise ValueError("Unreviewed escort continuation")
    if crown:
        _check_crown_sources()
    # The three host responses at step four cannot be chained into a win.
    expected = [(0, 1000692, [0, 1], None), (1, 1008275, [2], None), (2, 5000000, [3], None),
                (3, 1008276, [8], None), (4, 2003347, [9], "arrived"),
                (4, 2003347, [10], "waiting-or-lost"), (4, 1008276, [17], "retry"),
                (5, 1008277, [20], None), (6, 2003046, [24, 25], None)]
    actions = [(s["seq"], i["actorId"], i) for s in q["steps"] if s["seq"] < 7 for i in s["interactions"]]
    mapped = [(i["sequence"], i["actor"]["id"], i) for i in scene["interactions"] if i["sequence"] < 7]
    for rows in (actions, mapped):
        if ([(seq, actor, [a["scene"] for a in row["playPlan"]], row.get("hostBranch"))
             for seq, actor, row in rows] != expected or
                any(row["headScene"] != scenes[0] or row["completesStep"] is not (seq != 4)
                    for (seq, _, row), (_, _, scenes, _) in zip(rows, expected))):
            raise ValueError("Mismatched escort scene or outcome")
    if (_scene_rows(scene, range(7)) != [r[:3] for r in expected] or steps[4]["scenes"]
            or steps[2]["rangeLevelRow"] != 4500856):
        raise ValueError("Unexpected automatic escort progression")
    guard = trial["escort"]
    if (guard["rangeProgress"] is not False or
            (guard["territoryId"], guard["guardLevelRow"], guard["arrivalLevelRow"], guard["wardLevelRow"])
            != (152, 4515258, 4550125, 4516242)):
        raise ValueError("Unconfirmed escort actor or destination")
    # The range listener is a counter at sequence 2. The six range hints at
    # sequence 4 cannot prove arrival, combat credit or a duty registration.
    ranges = json.loads(_dependency("quests/range-triggers.json", 256*1024))["rows"]
    active = [(r["seq"], r["territory"], r["eventType"], r["levelRow"], r["counter"], r["serverEffect"])
              for r in ranges if r["questId"] == 66726 and r["serverEffect"] != "none"]
    hints = [r["levelRow"] for r in ranges if r["questId"] == 66726 and r["seq"] == 4 and r["territory"] == 152]
    if (active != [(2, 152, 10, 4500856, "UI8AL", "set-counter")]
            or hints != guard["rangeLevelRows"] or len(set(hints)) != 6):
        raise ValueError("Unexpected escort trigger")
    variables = json.loads(_dependency("quests/quest-vars.json", 2*1024*1024))["quests"]
    rows = [r for r in variables if r["questId"] == 66726]
    targets = [(s["seq"], t["kind"], t["id"], t["var"])
               for r in rows for s in r["seqs"] for t in s.get("targets", [])]
    if (len(rows) != 1 or rows[0]["nativeId"] != q["nativeId"] or targets != [
            (2, "eventrange", 4500856, "UI8AL"), (4, "eobj", 2003347, "UI8AL"),
            (5, "enpc", 1008277, "UI8AL"), (6, "eobj", 2003046, "UI8AL")]):
        raise ValueError("Mismatched escort counters")
    # The optional report actor in 153 is checked separately. Bind the approach to
    # their exact placements in 133 and 152, including the retry at step 4.
    people = [(s["seq"], t["territoryId"], t["enpcBaseId"], t["levelRow"])
              for s in q["steps"] if s["seq"] != 255 for t in s["targetEnpc"]]
    objects = [(s["seq"], t["territoryId"], t["eobjId"], t["levelRow"])
               for s in q["steps"] for t in s["targetEobj"]]
    if (people != [(0, 133, 1000692, 1170796), (1, 133, 1008275, 4491746), (3, 152, 1008276, 4491855),
                   (4, 152, 1008276, 4491855), (5, 152, 1008277, 4491865)] or
            objects != [(4, 152, 2003347, 4550125), (6, 152, 2003046, 4516242)]):
        raise ValueError("Mismatched escort targets")
    for zone in (133, 152):
        doc = json.loads(_dependency(f"npcs/{zone}.json", 1024*1024))
        npcs = [(n["enpcBaseId"], n["instanceId"]) for n in doc["npcs"]]
        eobjs = [(o["eobjBaseId"], o["instanceId"]) for o in doc["eobjs"]]
        if (doc["territory"] != zone or any(npcs.count(p[2:]) != 1 for p in people if p[1] == zone)
                or any(eobjs.count(p[2:]) != 1 for p in objects if p[1] == zone)):
            raise ValueError(f"Missing or ambiguous escort placement in {zone}")


def _check_extension(q, scene, *, crown=False):
    qid = q["questId"]
    battles = [(s["seq"], s["questBattleId"]) for s in q["steps"] if s.get("questBattleId")]
    if qid in _FINAL_BATTLES:
        _check_final_battle(q, battles, scene)
    elif qid in _BATTLE_SOURCES:
        seq, qb, zone = _BATTLE_SOURCES[qid]
        doc = json.loads(_dependency(f"quest-battles/{qb}.json", 2*1024*1024))
        if (battles != [(seq, qb)] or doc["questBattleId"] != qb
                or doc["quest"]["id"] != qid or doc["quest"]["nativeId"] != q["nativeId"]
                or doc["territory"]["territoryTypeIds"] != [zone]):
            raise ValueError(f"Invalid quest battle source for {qid}")
    elif battles:
        raise ValueError(f"Unexpected quest battle for {qid}")
    if qid in _DAWN_TARGETS:
        _check_dawn(q, scene)
    if qid == 66726:
        _check_escort(q, scene, crown=crown)
    if qid != 66055:
        return
    doc = json.loads(_dependency("duties/cfc-58.json", 1024*1024))
    d = doc["duty"]
    if (_exists("spawns/1047.json") or (d["cfc"], d["territoryType"], d["bg"],
            d["unlock"]["msqQuest"]["id"], d["totalPlayers"], d["levelRequired"],
            d["levelSync"], doc["bosses"]) != (58, 1047, "r1fa", 66055, 4, 44, 46, [])):
        raise ValueError("Mismatched Garuda duty")
    data = json.loads(_dependency("spawns/encounters/1047.json", 1024*1024))
    # Same name, two different placements. Only the first is credited by ClientDuties.
    named = sorted((p["instanceId"], g["bnpcBase"]["value"]) for g in data["ambient"]
                   if g["bnpcName"]["id"]["value"] == 1644 for p in g["points"])
    if (named != [(4246177, 239), (4246419, 1570)] or data["territory"]["territoryType"] != 1047
            or data["x_arr"]["contentFinderCondition"]["contentFinderConditionId"] != 58):
        raise ValueError("Mismatched Garuda placements")


def _check_vigil():
    if _exists("spawns/1042.json"):
        raise ValueError("Ambiguous Stone Vigil encounter source")
    doc = json.loads(_dependency("duties/cfc-11.json", 1024*1024))
    d = doc["duty"]
    if ((d["cfc"], d["territoryType"], d["bg"], d["unlock"]["msqQuest"]["id"],
         d["totalPlayers"], d["levelRequired"], d["levelSync"]) != (11, 1042, "r1d1", 66488, 4, 41, 43)
            or [(b["role"], b["bnpcNameId"]) for b in doc["bosses"]] != [("final", 1680)]):
        raise ValueError("Mismatched Stone Vigil duty")
    data = json.loads(_dependency("spawns/encounters/1042.json", 1024*1024))
    zone = data["territory"]
    if (zone["territoryType"], zone["bg"], data["x_arr"]["contentFinderCondition"]["contentFinderConditionId"]) != (1042, "r1d1", 11):
        raise ValueError("Mismatched Stone Vigil arena")
    # Same-name actors also occur outside the final encounter.
    target = [(g["bnpcBase"]["value"], g["bnpcName"]["id"]["value"],
               g["x_arr"]["bnpcBaseSheet"]["value"]["rank"], p["layer"])
              for g in data["ambient"] for p in g["points"] if p["instanceId"] == 4001014]
    if target != [(1455, 1680, 2, "LVD_boss")]:
        raise ValueError("Unconfirmed Stone Vigil final")


def _check_titan():
    # Match DutyCatalog.RankedCandidate without fixing an inferred BNpcBase ID.
    if _exists("spawns/1046.json"):
        raise ValueError("Ambiguous Titan encounter source")
    doc = json.loads(_dependency("duties/cfc-57.json", 1024*1024))
    d = doc["duty"]
    if (d["cfc"], d["territoryType"], d["bg"], d["unlock"]["msqQuest"]["id"],
            d["totalPlayers"], d["levelRequired"], d["levelSync"], doc["bosses"]) != (
            57, 1046, "s1fa", 66393, 4, 34, 36, []):
        raise ValueError("Mismatched Titan duty")
    data = json.loads(_dependency("spawns/encounters/1046.json", 1024*1024))
    zone = data["territory"]
    if (zone["territoryType"], zone["bg"], data["x_arr"]["contentFinderCondition"]["contentFinderConditionId"]) != (1046, "s1fa", 57):
        raise ValueError("Mismatched Titan arena")
    rows = data["ambient"]
    named = [g for g in rows if g["bnpcName"]["id"]["value"] == 1801]
    ranked = [g for g in named if g["x_arr"]["bnpcBaseSheet"]["value"]["rank"] == 2]
    if len(named) != 2 or len(ranked) != 1 or len(ranked[0]["points"]) != 1:
        raise ValueError("Ambiguous Titan target")
    group = ranked[0]
    instance = group["points"][0]["instanceId"]
    model = group["x_arr"]["bnpcBaseSheet"]["value"]["modelChara"]
    seen = group["x_arr"]["observedInAku"]["clusters"]
    if (min(instance, model, group["bnpcBase"]["value"]) <= 0 or not seen
            or any(o["members"] <= 0 or o["x_arr"]["modelCharaIdSeen"] != [model] for o in seen)
            or sum(p["instanceId"] == instance for g in rows for p in g["points"]) != 1):
        raise ValueError("Unconfirmed Titan placement")


def _check_recovery_targets(quest, scene):
    # Two separate collections. Reject missing, duplicate or cross-phase actors.
    by_seq = {step["seq"]: step for step in quest["steps"]}
    for seq, expected in ((2, [1006345, 1006346, 1006347, 1006348]),
                          (4, [1006344, 1006349, 1006350, 1006351]),
                          (3, [1006362]), (5, [1006362])):
        step = by_seq[seq]
        actions = [i for i in scene["interactions"] if i["sequence"] == seq]
        if (sorted(t["enpcBaseId"] for t in step["targetEnpc"]) != expected
                or sorted(i["actor"]["id"] for i in actions) != expected):
            raise ValueError(f"Unexpected 66412 targets at {seq}")
        if seq in (3, 5) and (step["type"] != "deliver-item" or
                              not any(s["handsOverItems"] for s in actions[0]["scenes"])):
            raise ValueError(f"Missing 66412 handover at {seq}")


def _checked_trials(base, segment, previous, *, crown=False):
    additions = []
    for qid, source in segment:
        trial = f"quests/trial/{qid}.json"
        scene = f"scenes/{qid}.json"
        override = "quests/trial/" + scene
        matches = [q for q in base if q["questId"] == qid]
        if source == "base":
            if len(matches) != 1 or _exists(trial):
                raise ValueError(f"Ambiguous base quest {qid}")
            q = matches[0]
        else:
            if matches:
                raise ValueError(f"Unexpected base quest {qid}")
            q = json.loads(_dependency(trial, 256*1024))
            additions.append(str(qid))
        req = q["requirements"]
        # Parallel branches after 66522 meet again at 66540.
        parents = {66538: [66522], 66540: [66537, 69407]}.get(qid, [previous])
        if (q["questId"] != qid or req["previous"] != parents or req["previousJoin"] != "all"):
            raise ValueError(f"Broken prerequisite for {qid}")
        duties = [(s["seq"], s["dutyClearCfcId"]) for s in q["steps"] if s.get("dutyClearCfcId")]
        if duties != {66368: [(3, 8)], 66393: [(2, 57)], 66488: [(3, 11)], 66055: [(2, 58)],
                      69409: [(2, 15)], 70058: [(2, 16), (4, 830)],
                      66726: [(7, 66)] if qid == 66726 and "continuation" in q["trial"] else []}.get(qid, []):
            raise ValueError(f"Unexpected duty requirement for {qid}")
        expected = ("data/original-client/" + override) if source == "trial-scene" else scene
        if qid in (66897, 69410, 69421):
            expected = "trial/" + scene
        if q["sceneMapFile"] != expected or _exists(override) != (source == "trial-scene"):
            raise ValueError(f"Ambiguous scene source for {qid}")
        for path in (["quests/" + scene, override] if source == "trial-scene" else ["quests/" + scene]):
            doc = json.loads(_dependency(path, 256*1024))
            if (doc["questId"] != qid or doc["nativeId"] != q["nativeId"]
                    or doc["schema"] != "original-client-quest-scenes/1" or not doc["interactions"]):
                raise ValueError(f"Mismatched scene for {qid}")
        if qid in _EXTENSION_IDS:
            _check_extension(q, doc, crown=crown)
        if qid == 66897:
            _check_tidal(q, doc)
        if qid == 69421:
            _check_thunder(q, doc)
        if qid == 66412:
            _check_recovery_targets(q, doc)
        previous = qid
    return additions


def _banquet_trials(base, phase):
    """Check the entire next stage before adding any trial to the requested list."""
    try:
        additions = _checked_trials(base, _SEGMENTS[phase], 66347, crown=phase == "crown")
        if phase in ("finale", "dawn", "escort", "crown"):
            _check_late_duties(15, 16, 830)
        if phase in ("dawn", "escort", "crown"):
            _check_dawn_placements()
        _check_bray()
        if phase != "banquet":
            _check_titan()
        if phase in _STAGE_FLAGS:
            _check_vigil()
    except (KeyError, TypeError, json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError("Malformed ARR continuation source") from exc
    return additions


def _check_thunder(q, scene):
    # Match QuestRules.ThunderReady. The two result listeners go through
    # ThunderDuty, never the general dutyClearCfcId shortcut.
    instances = [(i["cfcId"], i["territoryId"], i["levelRequired"]) for i in q["instances"]]
    steps = [(s["seq"], s["type"], [n["enpcBaseId"] for n in s["targetEnpc"]]) for s in q["steps"]]
    if (q["trial"]["switch"] != "OF_DUTY_THUNDER_TRIAL" or instances != [(77, 374, 50)]
            or q["questBattles"] or q["level"] != 50
            or (q["issuer"]["enpcBaseId"], q["receiver"]["enpcBaseId"]) != (1009097, 1009097)
            or steps != [(0, "accept", [1009097]), (1, "talk", [1009098]), (2, "talk", [1033555]),
                         (3, "talk", [1009119]), (4, "enter-area", []), (5, "instance-entry", []),
                         (6, "instance-entry", []), (255, "report", [1009097])]
            or any(s.get("dutyClearCfcId") is not None for s in q["steps"])):
        raise ValueError("Unexpected Thunder progression")
    _check_late_duties(77)
    ranges = json.loads(_dependency("quests/range-triggers.json", 256*1024))
    hints = [(r["seq"], r["territory"], r["levelRow"], r["eventType"], r["counter"], r["shape"], r["threshold"])
             for r in ranges["rows"] if r["questId"] == 69421]
    if (hints != [(4, 152, 8361398, 10, "UI8AL", "cylinder", 1)] or not _exists("npcs/152.json")
            or [(s["seq"], s["rangeLevelRow"]) for s in q["steps"] if s.get("rangeLevelRow")] != [(4, 8361398)]
            or [(s["seq"], s["arrivalTerritory"]) for s in q["steps"] if s.get("arrivalTerritory")] != [(6, 152)]
            or _scene_rows(scene, (4, 5, 6, 255)) != [(4, 5000000, [11, 12]), (6, 5020000, [18]),
                                                       (255, 1009097, [20])]):
        raise ValueError("Incomplete Thunder approach or return")
    result = json.loads(_dependency("duties/result-contracts/77.json", 8192))
    rows = [(o["seq"], o["result"], o["territories"], o["acceptsClear"]) for o in result["objectives"]]
    if ((result["cfc"], result["territory"], result["quest"], result["partySize"], result["clearSequence"])
            != (77, 374, 69421, 8, [5])
            or rows != [(5, 5010000, [374], True), (6, 5020000, [152], False)]):
        raise ValueError("Mismatched Thunder result contract")
    bosses = json.loads(_dependency("duties/blk-duty-bosses/boss-77.json", 64*1024))
    encounter = json.loads(_dependency("encounters/e28-arr-d4/77.json", 128*1024))
    for doc, header in ((bosses, bosses), (encounter, encounter["duty"])):
        targets = [(b["role"], b["bnpcNameId"], [(c["bnpcBase"], c["modelChara"], c["rank"])
                                                for c in b["creditBases"]]) for b in doc["bosses"]]
        if (header["cfc"], header["territoryType"], targets) != (77, 374, [("final", 2832, [(2987, 345, 2)])]):
            raise ValueError("Mismatched Thunder boss binding")
    hp = json.loads(_dependency("monster-hp-v3.json", 256*1024))
    if [r["baseObserved"] for r in hp["maxHpByLevel"] if r["level"] == 50] != [2589]:
        raise ValueError("Missing Thunder HP reference")


def _check_tidal(q, scene):
    # Only the duty result advances sequence 1. This trial has no arrival
    # listener. The player must travel to the actual report actor in 198.
    if (q["nativeId"] != "GaiUse217_01361" or q["level"] != 50 or q["requirements"]["categoryId"] != 142
            or q["trial"]["switch"] != "OF_DUTY_LEVIATHAN_TRIAL" or q["questBattles"]
            or [(i["cfcId"], i["territoryId"], i["levelRequired"]) for i in q["instances"]] != [(72, 281, 50)]
            or [(s["seq"], s["type"]) for s in q["steps"]] != [(0, "accept"), (1, "instance-entry"), (255, "report")]
            or any(s.get("dutyClearCfcId") is not None or s.get("arrivalTerritory") is not None for s in q["steps"])
            or q["steps"][1]["interactions"] or q["steps"][1]["scenes"]
            or q["trial"]["requires"] != "OF_QUEST_TRIAL=66897"
            or (q["steps"][1]["listener"], q["steps"][1]["territoryId"], q["steps"][1]["instanceContentRow"])
            != (5010000, 281, 20017)):
        raise ValueError("Invalid Leviathan quest or result sequence")
    expected_actions = [(0, 1008693, "talk-issuer", [0, 1], True), (255, 1002694, "talk", [15], True),
                        (255, 1001029, "talk", [17], False)]
    actions = [(s["seq"], i["actorId"], i) for s in q["steps"] for i in s["interactions"]]
    mapped = [(i["sequence"], i["actor"]["id"], i) for i in scene["interactions"]]
    for rows in (actions, mapped):
        if (len(rows) != len(expected_actions) or any(
                (phase, actor, row["trigger"], [p["scene"] for p in row["playPlan"]]) != (seq, npc, trigger, plan)
                or row["headScene"] != plan[0] or row["completesStep"] is not advances
                for (phase, actor, row), (seq, npc, trigger, plan, advances) in zip(rows, expected_actions))):
            raise ValueError("Invalid Leviathan interaction")
    if _scene_rows(scene, (0, 255)) != [(s, npc, plan) for s, npc, _, plan, _ in expected_actions]:
        raise ValueError("Invalid Leviathan scene map")
    # The guard offers entry on explicit agreement. It never completes the quest.
    guard = json.loads(_dependency("npcs/129.json", 1024*1024))
    warps = json.loads(_dependency("travel/room-warps.json", 128*1024))
    exits = [(r["instanceId"], r["baseId"], r["territory"], r["destTerritory"], r["popRange"])
             for r in warps["records"] if r["warpRow"] == 131123]
    if (guard["territory"] != 129 or exits != [(4179320, 2001835, 198, 129, 4169071)]
            or [(r["enpcBaseId"], r["instanceId"]) for r in guard["npcs"]].count((1001029, 4054953)) != 1):
        raise ValueError("Unverified Admiral's Bridge access")
    rewards = q["rewards"]
    if ((rewards["gil"], rewards["expFactor"], rewards["optionalItems"]) != (2908, 20, [])
            or [(r["itemId"], r["count"]) for r in rewards["items"]] != [(7060, 5)]):
        raise ValueError("Unexpected Leviathan rewards")
    expected = [(0, 135, 1008693, 4629181), (255, 198, 1002694, 4087076)]
    if [(s["seq"], n["territoryId"], n["enpcBaseId"], n["levelRow"])
            for s in q["steps"] for n in s["targetEnpc"]] != expected:
        raise ValueError("Unexpected Leviathan quest placements")
    for seq, zone, actor, instance in expected:
        doc = json.loads(_dependency(f"npcs/{zone}.json", 1024*1024))
        found = [n for n in doc["npcs"] if (n["enpcBaseId"], n["instanceId"]) == (actor, instance)]
        role = "issuer" if seq == 0 else "target"
        if (doc["territory"] != zone or len(found) != 1
                or [h.get("role") for h in found[0]["handlers"] if h.get("questId") == 66897] != [role]
                or (seq == 0 and (found[0]["spawn"]["policy"] != "quest-gated"
                                  or 66897 not in found[0]["spawn"]["questIds"]))
                or seq == 255 and found[0]["spawn"]["policy"] != "standing"):
            raise ValueError("Missing Leviathan quest actor")
    _check_late_duties(72)
    result = json.loads(_dependency("duties/result-contracts/72.json", 8192))
    if ((result["cfc"], result["territory"], result["quest"], result["partySize"],
         result["clearSequence"]) != (72, 281, 66897, 8, [1])
            or result["registered"] is not False or result["finalDeathBinding"] is not None
            or result["objectives"] != [{"seq": 1, "result": 5010000, "territories": [281], "acceptsClear": True}]):
        raise ValueError("Unexpected Leviathan result contract")
    bosses = json.loads(_dependency("duties/blk-duty-bosses/boss-72.json", 64*1024))
    if ((bosses["cfc"], bosses["territoryType"], bosses["instanceContentRow"]) != (72, 281, 20017)
            or [(b["role"], b["bnpcNameId"]) for b in bosses["bosses"]] != [("final", 2550)]
            or 2551 not in {b["bnpcNameId"] for b in bosses["notSequenced"]}
            or (4600253, 2663, 2550) not in {(p["layoutInstanceId"], p["bnpcBase"], p["bnpcNameId"])
                                            for p in bosses["bosses"][0]["legacyLayoutRows"]}):
        raise ValueError("Unexpected Leviathan head or tail binding")
    models = json.loads(_dependency("bnpc-models-leviathan.json", 8192))["bases"]
    if models != {"2663": {"modelChara": 305, "scale": 4.5, "modelType": 3},
                  "2694": {"modelChara": 642, "scale": 4.5, "modelType": 3}}:
        raise ValueError("Missing or unreviewed Leviathan model")


def _tidal(env, options):
    # A standalone selector, with no city chain or synthetic prerequisites.
    if any(raw.upper().startswith(("OF_MSQ_", "OF_LEVIATHAN_", "OF_MOOGLE_", "OF_HW_"))
           or raw.upper().startswith("OF_EXPANSION_") and raw.upper() != "OF_EXPANSION_TERRAIN"
           or raw.upper() == CONTENT and env[raw] for raw in env):
        raise ValueError("Leviathan requires a separate selection")
    services = local_services.resolve(options)
    wanted = dict(arr_profile._COMMON, OF_QUEST_TRIAL="66897", OF_QUEST_LOCK_INTERIM="0",
                  OF_DUTY_LEVIATHAN_TRIAL="1", OF_DUTY_COMBAT="1", OF_EXPANSION_TERRAIN="1", OF_ROOM_WARP="1")
    for key, value in options.items():
        if not value or key in _OFF_ONLY or key in (SELECTOR, local_services.SELECTOR):
            continue
        if key == continuation.IDS or value != wanted.get(key, services.get(key)):
            raise ValueError("Conflicting Leviathan option")
    try:
        base = json.loads(_dependency("quests/playable.json", 4*1024*1024))
        _checked_trials(base["quests"], ((66897, "trial-scene"),), 66896)
    except (KeyError, TypeError, IndexError, json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError("Malformed Leviathan trial source") from exc
    wanted["OF_DUTY_WIRE"] = "spawnid,acs-late,finder,finder-929"
    if not wanted.keys() <= KEYS or any(wanted.get(k) != "1" for k in ("OF_SCENES_NEW", "OF_QUEST_VARS", "OF_DUTY")):
        raise ValueError("Incomplete Leviathan settings")
    return {k: v for k, v in wanted.items() if options.get(k) != v}


def _thunder(options):
    # A single post-ARR duty. Never inherit a starting city or grant 66984,
    # the character level, gear or an unlock from a continuation profile.
    services = local_services.resolve(options)
    wanted = dict(arr_profile._COMMON, OF_QUEST_TRIAL="69421", OF_QUEST_LOCK_INTERIM="0",
                  OF_DUTY_THUNDER_TRIAL="1", OF_DUTY_COMBAT="1", OF_QUEST_RANGE="1",
                  OF_QUEST_RANGE_FALLBACK="1", OF_EXPANSION_TERRAIN="1")
    for key, value in options.items():
        if not value or key in _OFF_ONLY or key in (SELECTOR, local_services.SELECTOR):
            continue
        if key == continuation.IDS or value != wanted.get(key, services.get(key)):
            raise ValueError("Conflicting Thunder option")
    try:
        base = json.loads(_dependency("quests/playable.json", 4*1024*1024))
        _checked_trials(base["quests"], ((69421, "trial-scene"),), 66984)
        actors = _check_trial_actors(((2987, 345, 3),))
        if options[SELECTOR] == "thunder-phases-check":
            # This add has no equipment or customization data. The single-boss
            # comparison route must remain usable without a 2989 entry.
            add = actors.get("2989")
            if (add != {"modelChara": 418, "scale": 1.0, "modelType": 3}
                    or type(add["modelChara"]) is not int or type(add["modelType"]) is not int
                    or type(add["scale"]) not in (float, int)):
                raise ValueError("Mismatched Thunder reinforcement model")
            wanted["OF_THUNDER_PHASES"] = "1"
    except (KeyError, TypeError, json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError("Malformed Thunder trial source") from exc
    wanted["OF_DUTY_WIRE"] = "spawnid,acs-late,finder,finder-929,finder-only-77"
    if not wanted.keys() <= KEYS:
        raise ValueError("Unapproved Thunder setting")
    return {k: v for k, v in wanted.items() if options.get(k) != v}


def _handoff(env, options):
    # This is an independent selection, never a chapter extension or a source
    # of predecessor, inventory, duty or quest battle credit.
    services = local_services.resolve(options)
    compatible = {**arr_profile._COMMON, **services, **arr_handoff.FLAGS}
    for raw in env:
        key = raw.upper()
        if (key.startswith(("OF_MSQ_", "OF_EXPANSION_", "OF_HW_", "OF_MOOGLE_"))
                or key in ("OF_JOB_EVENT_TRIAL", "OF_UNLOCK_ROUTE_TRIAL", "OF_ARTISAN_ROUTE_TRIAL",
                           "OF_MARSHAL", "OF_PILLARS", "OF_E27_EXPANSION_NPCS")
                or key == CONTENT and env[raw]):
            raise ValueError("Handoff requires a separate selection")
    for key, value in options.items():
        if key in (SELECTOR, local_services.SELECTOR) or key in _OFF_ONLY:
            continue
        if key == continuation.IDS or key in arr_handoff.DEDICATED or value and value != compatible.get(key):
            raise ValueError("Conflicting handoff option")
    if not arr_handoff.enabled({**options, **arr_handoff.FLAGS}):
        raise ValueError("Incomplete handoff settings")
    arr_handoff.validate(_dependency)
    return {k: v for k, v in arr_handoff.FLAGS.items() if options.get(k) != v}


def _arr(env):
    """Pure overlay relative to the initial environment. Resolve exactly once."""
    options = _options(env)
    if not options:
        return {}
    selected = options[SELECTOR]
    next_duty = _NEXT_DUTY_CHECK.get(selected)
    name = next_duty[0] if next_duty else _SASTASHA_CHECK.get(selected, _CONTEST_BASE.get(selected, selected))
    if options.keys() & (_PROBE_FLAGS.keys() | _CITY_TRAVEL.keys()):
        raise ValueError("Dedicated duty checks require the named selection")
    provider = continuation if name in continuation.PROFILES else arr_profile
    if _LATE_FLAGS.intersection(options):
        raise ValueError("Late switches must come from a named profile")
    if _TITAN in options:
        raise ValueError("The Titan switch must come from a named profile")
    if _BRAY in options:
        raise ValueError("The Brayflox switch must come from a named profile")
    if options.get(_LOCK, "") not in ("", "0"):
        raise ValueError("Temporary skill grants conflict with ARR progression")
    if selected == arr_handoff.PROFILE:
        return _handoff(env, options)
    if arr_handoff.DEDICATED.intersection(options):
        raise ValueError("Handoff options require the named selection")
    if selected == _TIDAL:
        return _tidal(env, options)
    if selected in _THUNDER:
        if any(raw.upper() == CONTENT and env[raw] for raw in env):
            raise ValueError("Thunder requires a separate session")
        return _thunder(options)
    request = {**options, SELECTOR: name}
    if provider is arr_profile:
        # The original 12 presets predate this switch. Keep their validator
        # unchanged and enforce the stricter skill requirement in this dispatcher.
        request.pop(_LOCK, None)
    services = local_services.resolve(request)
    overlay = provider.resolve(request)
    if any(request.get(k) and k not in services and k not in overlay and k not in _OFF_ONLY
           for k in continuation._EXTRAS):
        raise ValueError("Conflicting continuation switches")
    merged = {**request, **services, **overlay}
    provider.validate(merged, expected_profile=name, exists=_exists)
    if overlay.pop(SELECTOR, None) != name or {_BRAY, _CONTEST, _TITAN}.intersection(overlay):
        raise ValueError("Unapproved ARR profile output")
    if _EARLY_COMBAT.intersection(overlay):
        raise ValueError("Unexpected combat setting in base route")
    if selected in _SASTASHA_CHECK or next_duty:
        # Only the service preset may have expanded these before selection.
        # Never override an explicit off or accept an unrelated arena option.
        if not services and any(options.get(k) for k in _EARLY_COMBAT):
            raise ValueError("Conflicting early duty combat setting")
        duty = next_duty[1] if next_duty else 4
        files = ["monster-skills.json", "spawns/encounters/duty-hp-reference.json",
                 "spawns/encounters/duty-hp-cohorts.json"]
        overlay.update(dict.fromkeys(_EARLY_CORE, "1"))
        if duty in _EARLY_CAST_FILES:
            files.extend(("spawns/encounters/duty-cast-rules.json", _EARLY_CAST_FILES[duty]))
            overlay["OF_DUTY_CAST_TRIAL"] = "1"
        if duty == 3:
            overlay["OF_COPPERBELL_ARENA"] = "1"
        for path in files:
            if not _exists(path):
                raise ValueError("Missing early duty combat dependency: " + path)
    if selected in _SASTASHA_CHECK:
        if (merged.get("OF_DUTY_WIRE") != "spawnid,acs-late" or merged.get("OF_DUTY_COMBAT") != "1"
                or "65781" not in merged[continuation.IDS].split(",")):
            raise ValueError("First duty dependencies are incomplete")
        overlay.update(_PROBE_FLAGS)
        overlay["OF_DUTY_WIRE"] = "spawnid,acs-late,finder"
    if next_duty:
        # Keep eligibility checks intact. City desks require the envoy pass, a confirmation and payment.
        _, cfc, required = next_duty
        if (merged.get("OF_DUTY_WIRE") != "spawnid,acs-late" or merged.get("OF_DUTY_COMBAT") != "1"
                or merged.get("OF_DUTY") != "1"
                or not set(required).issubset(merged[continuation.IDS].split(","))
                or (cfc == 3 and merged.get("OF_QB44") != "1")):
            raise ValueError("Incomplete follow-up duty selection")
        overlay.update(_CITY_TRAVEL)
        overlay["OF_DUTY_WIRE"] = f"spawnid,acs-late,finder,finder-929,finder-only-{cfc}"
    if selected in _CONTEST_BASE:
        base = _validate_contest()
        overlay[_CONTEST] = "1"
        phase = selected.split("-", 1)[1]
        if phase in _SEGMENTS:
            overlay[continuation.IDS] += "," + ",".join(_banquet_trials(base, phase))
            overlay[_BRAY] = "1"
            if phase != "banquet":
                overlay[_TITAN] = "1"
            if phase in _STAGE_FLAGS:
                overlay.update(dict.fromkeys(_STAGE_FLAGS[phase], "1"))
            if phase in ("dawn", "escort", "crown"):
                required = ("OF_SCENES_NEW", "OF_QUEST_ALLOW_HANDOVER", "OF_QUEST_EVENT_ENEMIES",
                            "OF_QUEST_VARS", "OF_QUEST_VARS_SEED", "OF_QUEST_RANGE", "OF_QUEST_RANGE_FALLBACK")
                if any(merged.get(key) != "1" for key in required):
                    raise ValueError("Incomplete Dawn route")
                if phase in ("escort", "crown") and (merged.get("OF_QUEST_EOBJ") != "1" or
                                          merged.get("OF_QUEST_EOBJ_SPAWN") != "1" or
                                          merged.get("OF_DUTY_WIRE") != "spawnid,acs-late"):
                    raise ValueError("Incomplete escort route or unexpected duty selection")
                if phase == "crown":
                    if (merged.get("OF_DUTY") != "1" or merged.get("OF_DUTY_COMBAT") != "1"
                            or options.get("OF_EXPANSION_TERRAIN", "1") != "1"
                            or overlay[continuation.IDS].split(",").count("66726") != 1):
                        raise ValueError("Incomplete Moogle duty selection")
                    overlay["OF_EXPANSION_TERRAIN"] = "1"
                    overlay["OF_DUTY_WIRE"] = "spawnid,acs-late,finder,finder-929"
    if not overlay.keys() <= KEYS:
        raise ValueError("Unapproved ARR setting")
    overlay[_LOCK] = "0"
    return {k: v for k, v in overlay.items() if options.get(k) != v}


# Chapters share the same launch boundary. They never grant their own prerequisites.
CONTENT = "OF_CONTENT_PROFILE"
_BATCH_PROFILE = "chapters-batch"
_BATCH_SWITCH = "OF_MSQ_BATCH"
_JOB_PROFILE = "chapters-jobs"
_JOB_SWITCHES = dict(OF_HW_JOBS="1", OF_HW_ENTRY="1", OF_HW_QUALIFICATION="1", OF_HW_QUESTS="1",
                     OF_OPTIONAL_JOBS="MCH,DRK,AST", OF_CLASS_CHANGE="1", OF_SOUL_CRYSTALS="1")
CHAPTER_PROFILES = ("chapters", "chapters-scenes", _BATCH_PROFILE, _JOB_PROFILE)
_CHAPTER_BASE = dict.fromkeys(("OF_" + name for name in """
EXPANSION_ROUTES EXPANSION_TERRAIN SCENES_NEW E27_EXPANSION_NPCS E27_HW_398
QUEST_ALLOW_HANDOVER QUEST_ITEM_RECEIPTS QUEST_VARS QUEST_REPORT_TRADE QUEST_EMOTE
HW_SUPPLY_397 HW_PATROL_401 QUEST_EOBJ QUEST_EOBJ_SPAWN QUEST_EVENT_ENEMIES
""".split()), "1")
_CHAPTER_BASE[_LOCK] = "0"
_CHAPTER_KEYS = frozenset(_CHAPTER_BASE) | {"OF_EXPANSION_QUEST_TRIAL", "OF_EXPANSION_SCENE_PROOF"}
CHAPTER_KEYS = _CHAPTER_KEYS | {_BATCH_SWITCH} | set(_JOB_SWITCHES)


def _check_batch_manifest():
    # The actual launcher must verify the pinned volumes before either child
    # starts. Keep selector enumeration and in-process overlay resolution pure.
    sys.path.insert(0, str(_HERE))
    try:
        import msq_runtime
        import compiled_routes
    except ImportError:
        raise ValueError("Missing chapter batch runtime") from None
    finally:
        del sys.path[0]
    # The ordinary reserved_ids() consults the process environment. The
    # overlay is not applied yet, so check the compiled catalog directly.
    raw = _dependency("quests/expansion-routes.json", 2_000_000).replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != compiled_routes.MANIFEST_SHA256:
        raise ValueError("Unreviewed compiled chapter routes")
    reserved = set(expansion_quests.ALLOWED) | {r["questId"] for r in json.loads(raw)["quests"]}
    rows = msq_runtime.load_manifest(_DATA / "quests/msq-batch")
    steps = rows.get(66726, {}).get("steps", [])
    if (len(rows) != 724 or [s["seq"] for s in steps] != [*range(9), 255]
            or any(s["op"] != "blocked" or s["sites"] or s["block"] != "reserved-escort" for s in steps)
            or rows.keys() & reserved):
        raise ValueError("Unexpected batch coverage or dedicated route collision")


def _chapters(env):
    if any(key.upper() == _BATCH_SWITCH for key in env):
        raise ValueError("The batch switch must come from a named profile")
    selectors = [k for k in env if k.upper() == CONTENT]
    if len(selectors) > 1:
        raise ValueError("Duplicate content selector")
    mode = env[selectors[0]] if selectors else ""
    if not mode:
        return {}
    if mode not in CHAPTER_PROFILES:
        raise ValueError("Unknown chapter profile")
    wanted = dict(_CHAPTER_BASE)
    # Reuse the reviewed selection. The scene gate owns the extra routes in both catalogs.
    proof = mode in ("chapters-scenes", _BATCH_PROFILE, _JOB_PROFILE)
    wanted[expansion_quests.SWITCH] = ",".join(str(i) for i in expansion_quests.ALLOWED
                                                if proof or i not in expansion_quests.proof.QUESTS)
    wanted[expansion_quests.proof.SWITCH] = str(int(proof))
    if wanted.keys() != _CHAPTER_KEYS or not _exists("quests/expansion-routes.json"):
        raise ValueError("Chapter index is unavailable")
    if mode in (_BATCH_PROFILE, _JOB_PROFILE):
        if any(wanted.get(key) != "1" for key in ("OF_SCENES_NEW", "OF_E27_EXPANSION_NPCS", "OF_EXPANSION_TERRAIN")):
            raise ValueError("Incomplete chapter batch")
        wanted[_BATCH_SWITCH] = "1"
    if mode == _JOB_PROFILE:
        if any(k.upper() == SELECTOR and env[k] for k in env):
            raise ValueError("Job qualification needs a standalone chapter selection")
        for raw in env:
            key = raw.upper()
            if (key in _JOB_SWITCHES.keys() - set(local_services.SYSTEMS)
                    or key in ("OF_FIELD_DRAFT", "OF_QUEST_EXP_V0") and env[raw] not in ("", "0")
                    or key in ("OF_PLAYER_STATS", "OF_LEVEL_HP") and env[raw] not in ("", "1")):
                raise ValueError("Conflicting career qualification option")
        wanted.update(_JOB_SWITCHES)
    guarded = {}
    for raw in env:
        k = raw.upper()
        if k in _OFF_ONLY | {"OF_PREGRANT", "OF_INV_TEST_KIT", "OF_OPENING_TESTAID_EXIT"}:
            if env[raw] not in ("", "0"):
                raise ValueError("Incompatible chapter aid")
        elif k in {"OF_QUEST_TRIAL", "OF_QUEST_VARS_COMPLETE", "OF_EXPANSION_QUEST_TRIAL"}:
            if env[raw]:
                raise ValueError("Manual quest selection conflicts with chapters")
        elif k == "OF_QUEST_VARS_SEED" and env[raw] not in ("1", ""):
            raise ValueError("Conflicting quest variables")
        elif k in wanted or k in local_services.SYSTEMS or k == local_services.SELECTOR:
            if k in guarded or k in wanted and env[raw] not in (wanted[k], ""):
                raise ValueError("Conflicting chapter setting")
            guarded[k] = env[raw]
        elif mode in (_BATCH_PROFILE, _JOB_PROFILE) and (k.startswith(("OF_MSQ_", "OF_MOOGLE_", "OF_HW_"))
                                         or k in _LATE_FLAGS or k in (_TITAN, _BRAY)):
            raise ValueError("Unsupported manual batch setting")
        elif k.startswith(("OF_TEST_", "OF_SELFTEST_", "OF_EXPANSION_")):
            raise ValueError("Unreviewed chapter setting")
    local_services.resolve(guarded)
    return {k: v for k, v in wanted.items() if guarded.get(k) != v}


def resolve(env):
    # Validate the original request independently. Neither menu can smuggle
    # adjustments through the other menu's validation or replace a shared key.
    current = _arr(env)
    chapters = _chapters(env)
    if any(current[k] != chapters[k] for k in current.keys() & chapters.keys()):
        raise ValueError("Incompatible route profiles")
    return {**current, **chapters}


def main(argv):
    try:
        if not argv:
            result = resolve(os.environ)
            if _BATCH_SWITCH in result:
                _check_batch_manifest()
        elif argv == ["--keys"]:
            result = sorted(KEYS | CHAPTER_KEYS)
        elif argv == ["--chapters"]:
            result = CHAPTER_PROFILES
        elif argv == ["--list"]:
            result = PROFILES
        else:
            raise ValueError("Expected no arguments, --keys, --chapters or --list")
    except (OSError, RuntimeError, ValueError) as error:
        # Validation messages contain fixed descriptions and known option names.
        # Do not expose OS paths from file-system exceptions.
        message = str(error) if isinstance(error, ValueError) else "Dependency check failed"
        print("Content profile refused:", message, file=sys.stderr)
        return 2
    print(json.dumps(result, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
