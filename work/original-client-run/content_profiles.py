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
_LATE_FLAGS = _STAGE_FLAGS["council"]
# An explicit observation profile for the first city convergence. Do not
# change normal progression, grant an unlock or auto-confirm duty entry.
_SASTASHA_CHECK = {f"{city}-sastasha-check": f"{city}-sastasha" for city in continuation.CITIES}
_NEXT_DUTY_CHECK = {f"{city}-{suffix}-check": (f"{city}-{suffix}", cfc, required)
                    for city in continuation.CITIES for suffix, cfc, required in (
                        ("tamtara", 2, ("65781", "66213")),
                        ("copperbell", 3, ("65781", "66213", "66196")))}
_PROBE_FLAGS = {"OF_DUTY_SASTASHA_GATE": "1", "OF_SASTASHA_PRESENCE": "1", "OF_E27_LOOT_COFFERS": "1",
                "OF_DUTY_EOBJ_HANDLER": "coral", "OF_DUTY_ENTER_ARG": "1"}
PROFILES = arr_profile.PROFILES + continuation.PROFILES + tuple(_CONTEST_BASE) + tuple(_SASTASHA_CHECK) + tuple(_NEXT_DUTY_CHECK)
_LOCK = "OF_QUEST_LOCK_INTERIM"

# Deliberately independent of preset expansion: a new switch needs review here.
_CITY_TRAVEL = {"OF_CITY_FLIGHT": "1", "OF_CITY_FLIGHT_CONFIRM": "1"}
KEYS = frozenset(_CITY_TRAVEL) | frozenset(_PROBE_FLAGS) | _LATE_FLAGS | frozenset("OF_" + key for key in """
AMBUSH BEACON CONTACT DUTY DUTY_BRAY_TRIAL DUTY_TITAN_TRIAL DUTY_COMBAT DUTY_MANOR_TRIAL DUTY_TOTO_TRIAL DUTY_WIRE
E27_GC FLOATING KEEPSAKE LIMSA_TOOLS MILKROOT MUSHROOMS OPENING
QB11 QB12 QB13 QB14 QB18_TRIAL QB24 QB35 QB36 QB38 QB39 QB44 QB45 QB46 QB47 QB48
QB57 QB57_NAMES QB58 QB58_NAMES QB59_CONTEST QB_PROMPT QUEST_ALLOW_HANDOVER QUEST_BATTLE
QUEST_CUTSCENE_FLAGS QUEST_EMOTE QUEST_EOBJ QUEST_EOBJ_SPAWN QUEST_EVENT_ENEMIES
QUEST_EXCHANGE QUEST_INTRO QUEST_LOCK_INTERIM QUEST_RANGE QUEST_RANGE_FALLBACK
QUEST_REPORT_TRADE QUEST_SCENE_FLAGS QUEST_SHIP_PARTS QUEST_TRADE_MULTI QUEST_TRIAL
QUEST_VARS QUEST_VARS_SEED ROOM_WARP SCENES_NEW SUPPLY SURVEY SYLPH_LETTER TAVERN WINE
""".split())
_OFF_ONLY = {"OF_ARR_LIVE_ULDAH", "OF_NO_QUESTS", "OF_NO_TRAVEL"}
_INPUTS = KEYS.union(_OFF_ONLY, local_services.SYSTEMS, {local_services.SELECTOR})


def _options(env):
    # Look at names only until a profile has been requested. Never read or echo
    # values from unrelated keys, including unknown names in guarded namespaces.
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
              or key in continuation._EXTRAS):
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


def _check_extension(q):
    qid = q["questId"]
    battles = [(s["seq"], s["questBattleId"]) for s in q["steps"] if s.get("questBattleId")]
    if qid in _BATTLE_SOURCES:
        seq, qb, zone = _BATTLE_SOURCES[qid]
        doc = json.loads(_dependency(f"quest-battles/{qb}.json", 2*1024*1024))
        if (battles != [(seq, qb)] or doc["questBattleId"] != qb
                or doc["quest"]["id"] != qid or doc["quest"]["nativeId"] != q["nativeId"]
                or doc["territory"]["territoryTypeIds"] != [zone]):
            raise ValueError(f"Invalid quest battle source for {qid}")
    elif battles:
        raise ValueError(f"Unexpected quest battle for {qid}")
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


def _banquet_trials(base, phase):
    """Check the entire next stage before adding any trial to the requested list."""
    previous = 66347
    additions = []
    try:
        segment = _SEGMENTS[phase]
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
            if duties != {66368: [(3, 8)], 66393: [(2, 57)], 66488: [(3, 11)], 66055: [(2, 58)]}.get(qid, []):
                raise ValueError(f"Unexpected duty requirement for {qid}")
            expected = ("data/original-client/" + override) if source == "trial-scene" else scene
            if q["sceneMapFile"] != expected or _exists(override) != (source == "trial-scene"):
                raise ValueError(f"Ambiguous scene source for {qid}")
            for path in (["quests/" + scene, override] if source == "trial-scene" else ["quests/" + scene]):
                doc = json.loads(_dependency(path, 256*1024))
                if (doc["questId"] != qid or doc["nativeId"] != q["nativeId"]
                        or doc["schema"] != "original-client-quest-scenes/1" or not doc["interactions"]):
                    raise ValueError(f"Mismatched scene for {qid}")
            if qid in _EXTENSION_IDS:
                _check_extension(q)
            if qid == 66412:
                _check_recovery_targets(q, doc)
            previous = qid
        _check_bray()
        if phase != "banquet":
            _check_titan()
        if phase in _STAGE_FLAGS:
            _check_vigil()
    except (KeyError, TypeError, json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError("Malformed ARR continuation source") from exc
    return additions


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
        raise ValueError("Vigil switches must come from a named profile")
    if _TITAN in options:
        raise ValueError("The Titan switch must come from a named profile")
    if _BRAY in options:
        raise ValueError("The Brayflox switch must come from a named profile")
    if options.get(_LOCK, "") not in ("", "0"):
        raise ValueError("Temporary skill grants conflict with ARR progression")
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
    if not overlay.keys() <= KEYS:
        raise ValueError("Unapproved ARR setting")
    overlay[_LOCK] = "0"
    return {k: v for k, v in overlay.items() if options.get(k) != v}


# Chapters share the same launch boundary. They never grant their own prerequisites.
CONTENT = "OF_CONTENT_PROFILE"
CHAPTER_PROFILES = ("chapters", "chapters-scenes")
_CHAPTER_BASE = dict.fromkeys(("OF_" + name for name in """
EXPANSION_ROUTES EXPANSION_TERRAIN SCENES_NEW E27_EXPANSION_NPCS E27_HW_398
QUEST_ALLOW_HANDOVER QUEST_ITEM_RECEIPTS QUEST_VARS QUEST_REPORT_TRADE QUEST_EMOTE
HW_SUPPLY_397 HW_PATROL_401 QUEST_EOBJ QUEST_EOBJ_SPAWN QUEST_EVENT_ENEMIES
""".split()), "1")
_CHAPTER_BASE[_LOCK] = "0"
CHAPTER_KEYS = frozenset(_CHAPTER_BASE) | {"OF_EXPANSION_QUEST_TRIAL", "OF_EXPANSION_SCENE_PROOF"}


def _chapters(env):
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
    proof = mode == "chapters-scenes"
    wanted[expansion_quests.SWITCH] = ",".join(str(i) for i in expansion_quests.ALLOWED
                                                if proof or i not in expansion_quests.proof.QUESTS)
    wanted[expansion_quests.proof.SWITCH] = str(int(proof))
    if wanted.keys() != CHAPTER_KEYS or not _exists("quests/expansion-routes.json"):
        raise ValueError("Chapter index is unavailable")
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
