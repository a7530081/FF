"""Exercise only the in-process Bridge. Use a freshly built offline host from this project's suite."""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SUITE = ROOT / "work/e27/suite"
FRONT = ROOT / "work/original-client-run"
sys.path[:0] = [str(ROOT / "tools/suite"), str(FRONT), str(Path(__file__).resolve().parent)]
sys.path.insert(0, str(Path(__file__).resolve().parent / "arr-continuation"))
import continuation
import content_profiles
import run
import arr_profile
import local_services
import service_queries
from dependencies.verify import ARTISAN_INTROS, ARTISAN_HANDINS

DLL = "Reimagined.OriginalFront.dll"
PRIMARY = SUITE / "integration-main/bin/Reimagined.OriginalFront/release" / DLL
ALL = """SERVICE_INDEX DUTY DUTY_DIFFICULTY EXPANSION_DUTIES SCENES_NEW QUEST_VARS QUEST_ALLOW_HANDOVER CLASS_CHANGE SOUL_CRYSTALS DOH DOH_INTRO DOH_FIELD CRAFT GATHER REPAIR HOUSING ESTATE SAUCER SAUCER_GAMES SAUCER_CARDS E27_EXPANSION_NPCS E27_HW_398 ADAPT_MAIL ADAPT_MAIL_STORE STORE E27_MARKET TRIBE TREASURE_HUNT E27_CHOCOBO_COMPANION E27_HUNTS E27_LEVES E27_GC COLLECTIONS E27_EMOTES E27_ACHIEVEMENTS E27_RETAINERS E27_GLAMOUR E27_WEATHER_TIME E27_FISHING E27_FATES E27_BLUE_MAGE APPEARANCE CHAPTERS FLIGHT_PROGRESS QUEST_ITEM_RECEIPTS QUEST_REPORT_TRADE QUEST_EMOTE HW_SUPPLY_397 HW_PATROL_401 QUEST_EOBJ QUEST_EOBJ_SPAWN QUEST_EVENT_ENEMIES EXPANSION_SCENE_PROOF""".split()
EXPANSION = (67125, 67127, 67132, 67136, 67149, 67178, 67778, 67891, 69546, 69549, 69550, 70062, 67122, 67129, 67121, 67128)
UNLOCK = (66235, 66957, 68553)
OPTIONAL_PACKS = ("DRK", "MCH", "AST", "SGE-B", "VPR-B", "SAM", "GNB", "RPR", "DNC", "PCT")
OPTIONAL = tuple(code.split("-")[0] for code in OPTIONAL_PACKS)
SERVICES = """quests duty difficultyChecks expansionDutyChecks inventory classChange soulChange travel
housing estate saucer crafting gathering repair mail store market tribes treasure companion""".split()
REJECTIONS = {
    "achievement-op": "unsupported-operation", "blue-book-op": "blue-book-operation-disabled",
    "cards-op": "cards-unknown-operation", "collection-op": "unknown-operation",
    "chapters-op": "chapters-operation",
    "flight-op": "flight-operation",
    "company-op": "company-invalid-operation-or-fields", "cosmetics-op": "cosmetics-message",
    "fates-op": "fates-invalid", "fishing-op": "fishing-unknown-operation", "hunts-op": "hunts-operation",
    "leves-op": "bad-op", "retainer-op": "retainer-request", "saucer-games-op": "unknown-operation",
    "weather-op": "bad-message", "appearance-op": "appearance-unknown-operation",
}
OBSERVE_FIRST = tuple(city + "-sastasha-check" for city in continuation.CITIES)
OBSERVE_NEXT = {f"{city}-{duty}-check": cfc
                for city in continuation.CITIES for duty, cfc in (("tamtara", 2), ("copperbell", 3))}
CITIES = (*arr_profile.PROFILES, *continuation.CORE, *OBSERVE_FIRST, *OBSERVE_NEXT)
STACKED = tuple("systems+" + name for name in CITIES if name.endswith(("-copperbell", "-coast")))
DELIVERY = {"delivery-one": (65741,), "delivery-all": ARTISAN_HANDINS,
            "delivery-invalid": (1,), "delivery-multistage": (66149,)}
JOB_TRIALS = {"job-brd": (66622, 66623), "job-invalid": (66623,), "job-no-monsters": (66622,)}
# zone, NPCs, requested ids, expected accepted ids. A bad selection disables
# the complete request. A closed terrain overlay excludes only its own route.
TERRAIN = {
    "field-off": (0, 1, (67125, 67149), (67125,)),
    "field-no-npcs": (1, 0, (67149,), ()),
    "field-no-quest": (1, 1, (), ()),
    "field-wrong-quest": (1, 1, (67125,), (67125,)),
    "field-duplicate": (1, 1, (67149, 67149), ()),
    "field-invalid": (1, 1, (67149, 99999), ()),
    "field-authorized": (1, 1, (67149,), (67149,)),
}
# Dialogue, a receipt and a three-target action can coexist, but the latter two
# have independent preconditions. No override to an explicitly disabled systems flag.
FIELD_TRIALS = dict(OF_HW_SUPPLY_397="1", OF_HW_PATROL_401="1", OF_QUEST_EOBJ="1",
                    OF_QUEST_EOBJ_SPAWN="1", OF_QUEST_EVENT_ENEMIES="1")
INTERACTIONS = {
    "actions-clips": (dict(OF_EXPANSION_SCENE_PROOF="1"), (67125,67122,69546,69550)),
    "actions-clips-off": (dict(OF_EXPANSION_SCENE_PROOF="0"), (67125,67122)),
    "actions-field": (FIELD_TRIALS, (67125,67122,67121,67128)),
    "actions-no-patrol": ({**FIELD_TRIALS, "OF_QUEST_EOBJ_SPAWN":"0"}, (67125,67122,67121)),
    "actions-no-supply": ({**FIELD_TRIALS, "OF_HW_SUPPLY_397":"0"}, (67125,67122,67128)),
    "actions-no-enemies": ({**FIELD_TRIALS, "OF_QUEST_EVENT_ENEMIES":"0"}, (67125,67122,67121)),
    "actions-all": (dict(OF_QUEST_EMOTE="1"), (67125, 67122, 67129)),
    "actions-no-emote": ({}, (67125, 67122)),
    "actions-no-seed": (dict(OF_QUEST_VARS_SEED="off", OF_QUEST_EMOTE="1"), (67125, 67129)),
    "actions-first": (dict(OF_QUEST_VARS_COMPLETE="first", OF_QUEST_EMOTE="1"), (67125, 67122)),
    "actions-neither": (dict(OF_QUEST_VARS_SEED="off"), (67125,)),
}
# These scenarios exercise the public resolver rather than constructing flags manually.
COMPILED = (67984,67985,67988,67990,67992,67998,68007,68053,68057,68063,
            68067,68075,68077,68081,68877,69298,69937,70287,70416)
# All 19 compiled trials need a projected sequence or an unconfirmed screen exit.
PROOF = frozenset((*COMPILED,69546,69550))
MIGRATED = {city + "-" + phase: (city + "-" + phase, None)
            for city in continuation.CITIES for phase in ("contest", "banquet", "titan", "aftermath", "highlands", "vigil", "return", "campfire", "wind", "breakout", "council")}
BATCH = "chapters-batch"
JOB_PROFILE = "chapters-jobs"
JOB_QUESTS = {67645, 67232, 67646, 67589, 67659, 67548}
MIGRATED.update({mode: (None, mode) for mode in content_profiles.CHAPTER_PROFILES})
MIGRATED.setdefault(BATCH, (None, BATCH))
MIGRATED.update({city + "-all-routes": (city + "-banquet", "chapters-scenes")
                 for city in continuation.CITIES})
# The first nine checks are selected independently of the broad systems preset.
# Keep an independent expectation of the switches the front sends to both children.
EARLY_CORE = dict(OF_DUTY_HP_REFERENCE="1", OF_DUTY_HP_ESTIMATES="1", OF_MOB_SKILLS="1",
                  OF_FIELD_ACTION_RANGE="1", OF_DUTY_COMPANION_DODGE="1")
DAWN_ROUTE = (69410, 69411, 69412, 69413, 66725)
TERMINAL = {"archon": (70057,), "finale": (70057, 69408, 69409, 70058)}
# The last four definitions are already part of the main catalog.
TERMINAL["dawn"] = TERMINAL["finale"] + DAWN_ROUTE[:1]
TERMINAL["escort"] = TERMINAL["dawn"] + (66726,)
TERMINAL["crown"] = TERMINAL["escort"]
MIGRATED.update({f"{city}-{phase}": (f"{city}-{phase}", None)
                 for city in continuation.CITIES for phase in TERMINAL})
THUNDER = "thunder-check"
THUNDER_PHASES = "thunder-phases-check"
THUNDER_CHECKS = (THUNDER, THUNDER_PHASES)
HANDOFF, TIDAL = "arr-handoff", "tidal-check"
HANDOFF_IDS = (65900, 65901, 65904, 65965, 65954, 65956, 65957, 65958, 65959, 65960, 65962, 65963)
NAMES = ("disabled", "combined", "systems", *CITIES, *STACKED, *DELIVERY, *JOB_TRIALS, *TERRAIN, *INTERACTIONS, *MIGRATED, *THUNDER_CHECKS, HANDOFF, TIDAL)


def csv(ids):
    return ",".join(map(str, ids))


def settings(name):
    if name in (HANDOFF, TIDAL):
        base = {content_profiles.SELECTOR: name, **arr_profile._COMMON}
        selected = {**base, **content_profiles.resolve(base)}
        if name == HANDOFF:
            route = content_profiles.arr_handoff
            if route.IDS != HANDOFF_IDS or not route.enabled(selected) or selected != {**base, **route.FLAGS}:
                raise ValueError("Changed ARR handoff or unrelated features")
        elif selected != dict(base, OF_QUEST_TRIAL="66897", OF_QUEST_LOCK_INTERIM="0", OF_ROOM_WARP="1",
                              OF_DUTY_COMBAT="1", OF_DUTY_LEVIATHAN_TRIAL="1", OF_EXPANSION_TERRAIN="1",
                              OF_DUTY_WIRE="spawnid,acs-late,finder,finder-929"):
            raise ValueError("Unexpected tidal selection or automatic assistance")
        return selected
    if name in OBSERVE_NEXT:
        original = name.removesuffix("-check")
        base = {content_profiles.SELECTOR: name, **arr_profile._COMMON}
        overlay = content_profiles.resolve(base)
        expected = content_profiles.resolve({**base, content_profiles.SELECTOR: original})
        cfc = OBSERVE_NEXT[name]
        wire = f"spawnid,acs-late,finder,finder-929,finder-only-{cfc}"
        combat = {**EARLY_CORE, "OF_DUTY_CAST_TRIAL": "1"}
        if cfc == 3:
            combat["OF_COPPERBELL_ARENA"] = "1"
        if overlay != {**expected, **combat, "OF_DUTY_WIRE": wire, "OF_CITY_FLIGHT": "1", "OF_CITY_FLIGHT_CONFIRM": "1"}:
            raise ValueError("Unexpected follow-up duty or city travel settings")
        return {**base, **overlay}
    if name in OBSERVE_FIRST:
        base = {content_profiles.SELECTOR: name, **arr_profile._COMMON}
        overlay = content_profiles.resolve(base)
        expected = content_profiles.resolve({**base, content_profiles.SELECTOR: name.removesuffix("-check")})
        if overlay != {**expected, **EARLY_CORE, "OF_DUTY_SASTASHA_GATE": "1", "OF_SASTASHA_PRESENCE": "1",
                       "OF_E27_LOOT_COFFERS": "1", "OF_DUTY_WIRE": "spawnid,acs-late,finder",
                       "OF_DUTY_ENTER_ARG": "1", "OF_DUTY_EOBJ_HANDLER": "coral"}:
            raise ValueError("First duty profile drift")
        return {**base, **overlay}
    if name in THUNDER_CHECKS:
        base = {content_profiles.SELECTOR: name, **arr_profile._COMMON}
        selected = {**base, **content_profiles.resolve(base)}
        expected = dict(base, OF_QUEST_TRIAL="69421", OF_QUEST_LOCK_INTERIM="0",
                        OF_DUTY_WIRE="spawnid,acs-late,finder,finder-929,finder-only-77",
                        OF_DUTY_COMBAT="1", OF_DUTY_THUNDER_TRIAL="1", OF_EXPANSION_TERRAIN="1",
                        OF_QUEST_RANGE="1", OF_QUEST_RANGE_FALLBACK="1")
        if name == THUNDER_PHASES:
            expected["OF_THUNDER_PHASES"] = "1"
        if (selected != expected or any(selected.get(k) != "1" for k in ("OF_DUTY", "OF_SCENES_NEW"))):
            raise ValueError("Unexpected thunder selection or replay aid")
        return selected
    if name == "disabled":
        return {}
    if name in MIGRATED:
        city, chapters = MIGRATED[name]
        selection = {local_services.SELECTOR: "systems"}
        if city:
            selection[content_profiles.SELECTOR] = city
        if chapters:
            selection[content_profiles.CONTENT] = chapters
        selected = {**selection, **content_profiles.resolve(selection)}
        if name == JOB_PROFILE:
            expected = dict(settings(BATCH), OF_CONTENT_PROFILE=JOB_PROFILE,
                            OF_CLASS_CHANGE="1", OF_SOUL_CRYSTALS="1", OF_HW_JOBS="1",
                            OF_HW_ENTRY="1", OF_HW_QUALIFICATION="1", OF_HW_QUESTS="1",
                            OF_OPTIONAL_JOBS="MCH,DRK,AST")
            if selected != expected:
                raise ValueError("Job selection changed chapter prerequisites")
        elif name == BATCH:
            prior = settings("chapters-scenes")
            if (selected != {**prior, content_profiles.CONTENT: BATCH, "OF_MSQ_BATCH": "1"} or
                    any(selected.get(k) != "1" for k in ("OF_EXPANSION_TERRAIN", "OF_SCENES_NEW",
                                                         "OF_E27_EXPANSION_NPCS"))):
                raise ValueError("Batch route changed existing chapter prerequisites")
        elif selected.get("OF_MSQ_BATCH"):
            raise ValueError("Batch route enabled by another selection")
        if city and city.partition("-")[2] in TERMINAL:
            origin, _, phase = city.partition("-")
            if phase == "crown":
                escort = settings(origin + "-escort")
                if selected != {**escort, content_profiles.SELECTOR: city, "OF_DUTY_MOOGLE_TRIAL": "1",
                                "OF_EXPANSION_TERRAIN": "1", "OF_DUTY_WIRE": "spawnid,acs-late,finder,finder-929"}:
                    raise ValueError("Crown must add only the local field, terrain and standard finder to Escort")
                return selected
            if phase == "escort":
                dawn = settings(origin + "-dawn")
                if selected != {**dawn, content_profiles.SELECTOR: city, "OF_MOOGLE_ESCORT": "1",
                                "OF_QUEST_TRIAL": dawn["OF_QUEST_TRIAL"] + ",66726"}:
                    raise ValueError("Escort must add only quest 66726 and its own gate to Dawn")
                return selected
            if selected.get("OF_MOOGLE_ESCORT"):
                raise ValueError("Escort enabled before its route")
            prior = settings(origin + "-council")
            additions = TERMINAL[phase]
            required = ("OF_QB5060", "OF_QUEST_EOBJ", "OF_QUEST_EOBJ_SPAWN", "OF_QUEST_VARS",
                        "OF_QB_PROMPT", "OF_DUTY_COMBAT", "OF_SCENES_NEW")
            if phase in ("finale", "dawn"):
                required += ("OF_DUTY_CASTRUM_TRIAL", "OF_DUTY_PRAETORIUM_TRIAL", "OF_DUTY_ULTIMA_TRIAL", "OF_QB5061")
            if phase == "dawn":
                required += ("OF_DAWN", "OF_CHASE", "OF_QUEST_RANGE", "OF_QUEST_RANGE_FALLBACK", "OF_QUEST_EVENT_ENEMIES",
                             "OF_QUEST_VARS_SEED")
            elif selected.get("OF_CHASE") or selected.get("OF_DAWN"):
                raise ValueError("Chase service leaked into earlier route")
            if (selected.get("OF_QUEST_TRIAL") != prior["OF_QUEST_TRIAL"] + "," + csv(additions)
                    or any(selected.get(k) != "1" for k in required)
                    or selected.get("OF_QUEST_LOCK_INTERIM") != "0"
                    or any(selected.get(k) != v for k, v in prior.items()
                           if k not in (content_profiles.SELECTOR, "OF_QUEST_TRIAL"))):
                raise ValueError("Council handoff changed or incomplete")
        return selected
    if name in INTERACTIONS:
        return dict(OF_LOCAL_SERVICES="systems", OF_E27_EXPANSION_NPCS="1",
                    OF_EXPANSION_QUEST_TRIAL="67125,67122,67129,67121,67128,69546,69550", **INTERACTIONS[name][0])
    if name in TERRAIN:
        terrain, npcs, requested, _ = TERRAIN[name]
        return dict(OF_LOCAL_SERVICES="systems", OF_E27_HW_398=str(terrain), OF_E27_EXPANSION_NPCS=str(npcs),
                    OF_EXPANSION_QUEST_TRIAL=csv(requested))
    if name in JOB_TRIALS:
        return dict(OF_LOCAL_SERVICES="systems", OF_JOB_EVENT_TRIAL=csv(JOB_TRIALS[name]),
                    OF_QUEST_LOCK_INTERIM="0", OF_QUEST_EVENT_ENEMIES="0" if name == "job-no-monsters" else "1",
                    OF_QUEST_EOBJ="1", OF_QUEST_EOBJ_SPAWN="1")
    if name in DELIVERY:
        return {local_services.SELECTOR: "systems", "OF_DOH_HANDIN": csv(DELIVERY[name])}
    if name == "systems" or name in STACKED:
        city = settings(name.split("+")[1]) if name in STACKED else {}
        # Only pass the selector. Both processes must expand the same exact service list.
        env = {**city, local_services.SELECTOR: "systems"}
        if city:
            profile = name.split("+")[1]
            module = continuation if profile in continuation.PROFILES else arr_profile
            module.validate({**env, **local_services.resolve(env)}, expected_profile=profile)
        return env
    if name == "combined":
        return dict({f"OF_{flag}": "1" for flag in ALL}, OF_QUEST_LOCK_INTERIM="0", OF_OPTIONAL_JOBS=csv(OPTIONAL_PACKS),
                    OF_EXPANSION_QUEST_TRIAL=csv(EXPANSION), OF_UNLOCK_ROUTE_TRIAL=csv(UNLOCK))
    module = continuation if name in continuation.PROFILES else arr_profile
    env = module.resolve({module.SELECTOR: name})
    data = ROOT / "data/original-client"
    module.validate(env, expected_profile=name, exists=lambda rel: (data / rel).is_file())
    return env


def batch_catalog():
    """Compare the pinned data to the pre-migration ID set, independently of the host."""
    import msq_runtime
    rows = msq_runtime.load_manifest(ROOT / "data/original-client/quests/msq-batch")
    # SHA-256 of ascending decimal IDs joined by commas. The original gap
    # inventory excludes all already registered routes, including compiled ones.
    if (len(rows) != 724 or 66726 not in rows or
            hashlib.sha256(csv(sorted(rows)).encode("ascii")).hexdigest() !=
            "53035985e1628edcbf6dcfdc3db666beae0bc920a68eb3351f139be9dc31ff8c"):
        raise ValueError("changed MSQ batch identity")
    return {qid: row for qid, row in rows.items() if qid != 66726}


def check_batch(evidence, rows, available_maps, require):
    """Count offer candidates separately from live maps, accepts, progress and payouts."""
    if not isinstance(evidence, dict):
        require(False, "missing MSQ batch report")
        return
    require(type(evidence.get("loaded")) is int and evidence["loaded"] == len(rows) == 723
            and evidence.get("held") == [66726], "MSQ batch coverage or reserved escort")
    slots, missing = evidence.get("slots"), evidence.get("missingTerrain")
    for ids in (slots, missing):
        if (not isinstance(ids, list) or any(type(q) is not int for q in ids) or
                ids != sorted(set(ids))):
            require(False, "MSQ batch IDs not unique and ordered")
            return
    offers = {}
    for qid, row in rows.items():
        first = row["steps"][0]
        if first["seq"] == 0 and first["op"] == "accept" and len(first["sites"]) == 1:
            site = first["sites"][0]
            if site["scenes"] and len(site["position"]) == 3:
                offers[qid] = site["territory"]
    require(type(evidence.get("served")) is int and evidence["served"] == len(slots) > 0,
            "MSQ served count or no usable offers")
    active, outside = set(slots), set(missing)
    require(active.isdisjoint(outside) and active | outside == offers.keys(),
            "MSQ blocked offer, unavailable map or missing entry counted incorrectly")
    # Every candidate in a territory must agree about map availability. Cross-check
    # maps already observed by the same host probe without assuming a full install.
    visible = {offers[q] for q in active if q in offers} | available_maps
    require(all(offers.get(q) not in visible for q in outside),
            "MSQ same territory reported as both mounted and missing")


def validate(name, result):
    state = result["attached"]
    checks = result["checks"]
    failures = []

    def require(ok, label):
        if not ok:
            failures.append(label)

    for key in ("invalid", "payment", "estate-refuse", "unknown-duty", "entry", "register",
                "flight-unknown", "flight-invalid", "flight-spoof", "flight-player", "flight-grant", "flight-type",
                "chapter-player", "chapter-inject", "chapter-unknown", "chapter-wrong-type"):
        require(checks[key]["accepted"] is False, "unsafe acceptance " + key)
    for key in ("quests", "inventory", "travel"):
        require(state[key] is True, "missing " + key)
    registered = set(state["registeredJobs"])
    reviewed = {r["job"]: r for r in state["reviewedJobs"]}
    careers = {"AST": (33, 67548, 8840), "DRK": (32, 67589, 8839), "MCH": (31, 67232, 8574)}
    active = set(careers) if name == JOB_PROFILE else set()
    require(registered.intersection(OPTIONAL) == active, "unexpected optional job registration")
    require(len(state["registeredJobs"]) == len(registered) == 19 + len(active), "unexpected battle job count")
    require(set(reviewed) == (set(OPTIONAL) if name == "combined" else active)
            and len(reviewed) == len(state["reviewedJobs"]), "unexpected review jobs")
    for job, row in reviewed.items():
        if job in active:
            require((row["classJobId"], row["questId"], row["soulCrystalItemId"]) == careers[job],
                    "job qualification identity " + job)
        require(row["reviewOnly"] is (job not in active) and row["classJobId"] > 0 and row["questId"] > 0
                and row["soulCrystalItemId"] > 0, "missing job evidence " + job)
        if job in ("DRK", "MCH", "AST"):
            require(row["requiredLevel"] == 50 and row["startingLevel"] == 30, "job level mixup " + job)
    system_mode = name == "systems" or name in STACKED or name in DELIVERY or name in JOB_TRIALS or name in TERRAIN or name in INTERACTIONS or name in MIGRATED
    expected_switches = list(local_services.SYSTEMS) if system_mode else []
    require(result["serviceProfile"] == expected_switches, "service profile drift")
    city, chapters = MIGRATED.get(name, (None, None))
    require(result["terrain398"] == (bool(chapters) or name in ("combined", "field-authorized")), "unrequested or missing field 398")
    require(result["contest"] is bool(city), "contest gate did not match profile")
    coast = bool(city) or name.split("+")[-1] in continuation.CORE
    terminal = city.partition("-")[2] if city else ""
    crown = terminal == "crown"
    escort = crown or terminal == "escort"
    dawn = escort or terminal == "dawn"
    # This report describes the host's admitted route, not an unlock or clear.
    expected_escort = dict(quest=66726, territory=152, guard=4515258, arrival=4550125,
                           ward=4516242, stopAt=255 if crown else 7)
    require(result.get("moogleEscort") == (expected_escort if escort else None),
            "escort field, placement, or stop boundary")
    finale = dawn or terminal == "finale"
    require(result.get("dawnRoute") == (list(DAWN_ROUTE) if dawn else None),
            "Dawn host chain, event enemies or service gate")
    archon = terminal in TERMINAL
    require(result.get("archonBound", False) is archon, "Archon trial, arena or quest binding")
    require(result.get("archonReturn") == ({"territory": 140, "pop": 9169125} if archon else None),
            "Archon return missing or leaked")
    early = name in OBSERVE_FIRST or name in OBSERVE_NEXT
    copper = OBSERVE_NEXT.get(name) == 3
    wind = bool(city and (city.endswith(("-wind", "-breakout", "-council")) or terminal in TERMINAL))
    vigil = wind or bool(city and city.endswith(("-vigil", "-return", "-campfire")))
    titan = vigil or bool(city and city.endswith(("-titan", "-aftermath", "-highlands")))
    banquet = titan or bool(city and city.endswith("-banquet"))
    fields = {b["cfc"]: b for b in result["battlefields"]}
    require(len(fields) == len(result["battlefields"]), "duplicate field")
    require(all(not b.get("moogleBound") and b.get("moogleRoster") is None
                for cfc, b in fields.items() if not crown or cfc != 66), "unexpected Moogle field binding")
    require(result.get("arrHandoff", False) is (name == HANDOFF), "ARR handoff host callbacks or gate")
    require(all(not row.get("tidalBound") and row.get("tidalRoster") is None
                for cfc, row in fields.items() if name != TIDAL or cfc != 72), "unexpected tidal field binding")
    if name not in (BATCH, JOB_PROFILE):
        require(result.get("msqBatch") is None, "unexpected MSQ batch activation")
    if name == "disabled":
        require(not fields, "unexpected duty maps")
    else:
        required_fields = {1, 2, 3, 4, 56} | ({6} if coast else set()) | ({8} if banquet else set())
        if finale:
            required_fields.update((15, 16, 830))
        if crown:
            required_fields.add(66)
        if name == TIDAL:
            required_fields.add(72)
        if name in THUNDER_CHECKS:
            required_fields.add(77)
        if wind:
            required_fields.add(58)
        if vigil:
            required_fields.add(11)
            stone = fields.get(11, {})
            require(stone.get("territory") == 1042 and [f["site"] for f in stone.get("finals", ())] == [4001014],
                    "Stone Vigil final mismatch")
        if titan:
            required_fields.add(57)
        require(set(fields) == required_fields, "real field membership")
        # Check the serialized, materialized templates. Flags alone do not verify a data file,
        # the floor adjustment, original placement HP or an attached cast schedule.
        expected = ({1: (72,57,1,10948), 2: (78,78,1,6329), 3: (66,53,2,10582),
                     4: (100,3,0,5869), 56: (3,1,0,12800)} if system_mode else
                    {1: (72,0,0,570), 2: (78,0,0,340), 3: (65,0,0,370),
                     4: (100,0,0,5869), 56: (3,0,0,420)})
        if early:
            # One process mounts all five base fields. A finder check never opts in
            # to historical HP, and the extra floor is specific to Copperbell.
            casts = int(name in OBSERVE_NEXT)
            expected = {1: (72,56,casts,570), 2: (78,78,casts,6329),
                        3: (66,53,2,10582) if copper else (65,52,casts,10582),
                        4: (100,3,0,5869), 56: (3,1,0,12800)}
        if finale:
            expected.update({15: (158,79,1,108500), 16: (103,63,1,94000), 830: (2,2,0,244634)})
            for cfc, zone, site in ((15,1043,4302710), (16,1044,4305650), (830,1048,4305719)):
                field = fields.get(cfc, {})
                require(field.get("territory") == zone and [f["site"] for f in field.get("finals", ())] == [site],
                        "wrong finale field or credited target " + str(cfc))
        if crown:
            # 66 is already in the duty index. Verify the live field, not a new registration.
            # Placements and health are local estimates, not client observations.
            court = fields.get(66, {})
            actions = ([870, 29216], [870, 29215], [872, 29211], [29187], [872], [29213],
                       [870, 29214, 29207], [872, 29217, 29210, 29209, 29196, 29208])
            roster = [dict(site=906614620+i, baseId=14620+i, nameId=718+i,
                           hp=349520 if i == 7 else 12940, actions=actions[i]) for i in (7, *range(7))]
            require(court.get("territory") == 1067 and court.get("placements") == 8 and
                    court.get("finals") == [] and court.get("adjustedFloor") is False and
                    court.get("hpOverrides") == court.get("castKits") == 0,
                    "Thornmarch terrain, roster size or unexpected generic boss credit")
            require(court.get("moogleBound") is True and court.get("moogleRoster") == roster,
                    "Thornmarch host field, identity, health or action schedule")
        if name == TIDAL:
            # Same estimated health on two templates. Runtime sharing needs a combat replay.
            tidal = fields.get(72, {})
            require(tidal.get("territory") == 281 and tidal.get("placements") == 2 and
                    tidal.get("finals") == [] and tidal.get("adjustedFloor") is False and
                    tidal.get("hpOverrides") == tidal.get("castKits") == 0,
                    "wrong tidal field or generic victory source")
            require(tidal.get("tidalBound") is True and tidal.get("tidalRoster") == [
                dict(site=907202663, baseId=2663, nameId=2550, hp=349520, boss=True, actions=[1853]),
                dict(site=907202694, baseId=2694, nameId=2551, hp=349520, boss=False, actions=[1857])],
                "missing tidal pair, quest binding, entry, landing or Admiral room")
        if name in THUNDER_CHECKS:
            thunder = fields.get(77, {})
            phases = name == THUNDER_PHASES
            # This encounter has one locally bound actor. Generic boss credit must
            # stay empty. CFC 60 supplies a same-level comparison, not a CFC 77
            # measurement. The local estimate is round(2589 * 135 / 10) * 10.
            require(thunder.get("territory") == 374 and thunder.get("finals") == [] and
                    thunder.get("placements") == (4 if phases else 1) and thunder.get("adjustedFloor") is False and
                    thunder.get("hpOverrides") == thunder.get("castKits") == 0,
                    "thunder field or unsupported generic completion")
            require(thunder.get("thunderBound") is True and thunder.get("thunderTarget") ==
                    {"site": 4712010, "hp": 349520, "actions": [2446, 2274, 2275]},
                    "missing local thunder target, combat binding, HP or action schedule")
            # Independently retain the one-actor control. Guardians are local trial
            # placements and stay held until the encounter crosses its threshold.
            manifest = thunder.get("thunderPhases")
            expected_phase = dict(trigger=60, judgment=2279, guardians=[
                dict(site=site, baseId=2989, nameId=2833, held=True, actions=[2282])
                for site in (907729891, 907729892, 907729893)])
            require(manifest == (expected_phase if phases else None),
                    "thunder phase threshold, held guardians, judgment or comparison leak")
        if wind:
            expected[58] = (8, 1, 1, 47300)
            require(fields.get(58, {}).get("territory") == 1047 and
                    [f["site"] for f in fields[58].get("finals", ())] == [4246177], "wrong Garuda placement")
        if vigil:
            expected[11] = (55, 51, 2, 47684)
        if titan:
            arena = fields.get(57, {})
            expected[57] = (3, 1, 0, 26070)
            require(arena.get("territory") == 1046 and arena.get("placements") == 3
                    and [f["site"] for f in arena.get("finals", ())] == [4039257], "Titan placement drift")
        if banquet:
            bray = fields.get(8, {})
            expected[8] = (80,66,0,31845)
            require(bray.get("territory") == 1041 and
                    [f["site"] for f in bray.get("finals", ())] == [3977791], "unverified Brayflox")
        if coast:
            expected[6] = (89,58,2,13204) if system_mode else (89,0,0,710)
        for cfc, (placements, overrides, kits, hp) in expected.items():
            field = fields.get(cfc, {})
            require((field.get("placements"),field.get("hpOverrides"),field.get("castKits")) ==
                    (placements, overrides, kits), "template drift " + str(cfc))
            require(field.get("adjustedFloor") is ((system_mode or copper) and cfc == 3), "arena floor " + str(cfc))
            require([hp] == [f["hp"] for f in field.get("finals", ())], "unique final and health " + str(cfc))
            if cfc in (6, 56):
                site = 4126276 if cfc == 56 else 3632938
                require([site] == [f["site"] for f in field.get("finals", ())], "alternate credited as final")
    if name != "disabled":
        count = 14 if finale else 11 if wind else 10 if vigil else 9 if titan else 8 if banquet else 7 if coast or name == TIDAL or name in THUNDER_CHECKS else 6
        require(state["dutyDefinitions"] == count, "unexpected duty registrations")
    if name == "combined" or system_mode:
        require(all(checks[key]["accepted"] is True for key in ("flight", "flight-quest-only", "flight-field"))
                and checks["flight-unknown"]["reason"] == "flight-unknown"
                and all(checks[key]["reason"] == "flight-invalid"
                        for key in ("flight-invalid", "flight-spoof", "flight-player", "flight-grant", "flight-type")),
                "flight progress coverage or invalid evidence")
        require(checks["chapters"]["total"] == 1035 and checks["chapter-last"]["accepted"] is True,
                "chapter coverage")
        require(checks["chapter-unknown"]["reason"] == "chapters-unknown" and
                all(checks[key]["reason"] == "chapters-invalid"
                    for key in ("chapter-player", "chapter-inject", "chapter-wrong-type")), "untrusted chapter input")
        require(143 <= result["chapterRegistered"] <= state["questDefinitions"], "chapter registration counts")
        require(all(checks[key]["reason"] == "saucer-counter-required" for key in ("remote-exchange", "remote-ticket")),
                "remote saucer write did not stop at counter check")
        require(set(service_queries._ACTIVITIES) == {r.removesuffix("-op") for r in state["activities"]},
                "activity query topic drift")
        require(all(type(state[k]) is bool for k in service_queries._MODULES), "service field type drift")
        require(checks["progress"]["entries"] == (["AST", "DRK", "MCH"] if name in ("combined", JOB_PROFILE) else []),
                "optional entry status or order")
        require(set(checks["progress"]["keys"]) == set(service_queries._PROGRESS) and
                checks["progress-player"]["reason"] == "service-invalid-query", "invalid progress projection")
        for topic, route in service_queries._ROUTES.items():
            key = {"duties": "difficulty", "artisan": "actions", "activities": "index", "jobs": "index"}.get(topic, topic)
            reply = checks[key]
            require(reply["type"] == route.result and reply["op"] == route.op and reply["accepted"] is True,
                    "front query mismatch " + topic)
        for key in SERVICES:
            require(state[key] is True, "service not mounted " + key)
        for key in ("index", "estate", "saucer", "saucer-after", "actions", "difficulty", "expansions",
                    "missing-field", "known-field"):
            require(checks[key]["accepted"] is True, "rejected " + key)
        require(state["artisanClasses"] == 11, "artisan classes")
        for group, count in (("extreme", 41), ("savage", 60), ("ultimate", 6)):
            q = checks[group]
            require(q["accepted"] is True and q["total"] == count and q["op"] == "list",
                    "duty filter error " + group)
        require(checks["weather-before-ready"]["reason"] == "weather-zone-pending",
                "weather visible before zone loading")
        for key in ("company", "weather", "retainer", "fishing"):
            require(checks[key]["accepted"] is True, "activity status rejected " + key)
        require(result["difficultyRows"] == 252 and result["expansionRows"] == 72, "duty reference counts")
        require(set(REJECTIONS) == set(state["activities"]), "optional routes")
        for route in state["activities"]:
            require(checks[route]["accepted"] is False and checks[route]["reason"] == REJECTIONS.get(route) and route in REJECTIONS,
                    "operation check " + route)
        extra = set(EXPANSION + UNLOCK) if name == "combined" else set()
        if name in INTERACTIONS:
            extra.update(INTERACTIONS[name][1])
            require(result["chapterRegistered"] == 143 + len(extra), "chapter interaction registration")
        if name in TERRAIN:
            extra.update(TERRAIN[name][3])
            require(result["chapterRegistered"] == 143 + len(extra), "chapter field registration")
        if name == "combined":
            require(result["chapterRegistered"] == 143 + len(EXPANSION), "combined chapter count")
        if name == "job-brd":
            extra.update(JOB_TRIALS[name])
        if name in STACKED:
            extra = set(map(int, settings(name)["OF_QUEST_TRIAL"].split(",")))
            require(set(result["requested"]) == extra, "stacked city selection")
        selections = set()
        if name in MIGRATED:
            if chapters:
                selections.update(EXPANSION + COMPILED)
                if chapters == "chapters":
                    selections.difference_update(PROOF)
                extra.update(selections)
                if name in (BATCH, JOB_PROFILE):
                    rows = batch_catalog()
                    mounted = {f.get("territory") for f in fields.values()}
                    if result["terrain398"]:
                        mounted.add(398)
                    check_batch(result.get("msqBatch"), rows, mounted, require)
                    require(not result["requested"] and len(state["trialIds"]) == len(set(state["trialIds"]))
                            and set(rows).isdisjoint(set(ARTISAN_INTROS) | extra),
                            "duplicate trial, explicit injection or route collision")
                    extra.update(rows)
            if city:
                trial = {int(s) for s in settings(name)["OF_QUEST_TRIAL"].split(",")}
                require(set(result["requested"]) == trial, "city trial selection")
                extra.update(trial)
            require(result["chapterRegistered"] == 143 + len(extra), "combined route count")
        if name == JOB_PROFILE:
            require(extra.isdisjoint(JOB_QUESTS), "career quest route collision")
            extra.update(JOB_QUESTS)
        approved = set(DELIVERY[name]) if name in ("delivery-one", "delivery-all") else set()
        trial_ids = set(state["trialIds"])
        require(trial_ids == set(ARTISAN_INTROS) | extra | approved, "trial identity and admission")
        if archon:
            require(len(result["requested"]) == len(extra) and len(state["trialIds"]) == len(trial_ids)
                    and not trial_ids.intersection((66573, 66711, 69421, *DAWN_ROUTE[1:])),
                    "duplicate or misplaced terminal trial")
        if escort:
            require(result["requested"][-1:] == [66726] and 66726 in trial_ids and (66 in fields) == crown,
                    "escort not attached or unverified Thornmarch enabled")
        require(state["artisanDelivery"] == bool(approved), "hand-in host mismatch")
        require(state["questDefinitions"] == 189 + len(trial_ids), "unexpected loaded definitions")
        if system_mode:
            requested = set(TERRAIN[name][3]) if name in TERRAIN else (
                set(INTERACTIONS[name][1]) if name in INTERACTIONS else set())
            require(trial_ids.intersection(EXPANSION + COMPILED + UNLOCK) == requested | selections,
                    "trial leaked into service preset")
    elif name == "disabled":
        for key in ("duty", "difficultyChecks", "expansionDutyChecks", "estate", "saucer", "repair", "gathering", "crafting", "soulChange", "store", "market", "mail"):
            require(state[key] is False, "default service unexpectedly live " + key)
        require(not state["trialIds"] and not state["activities"] and not state["artisanClasses"]
                and not state["artisanDelivery"], "default trials")
        for key in ("index", "progress", "estate", "saucer", "actions", "difficulty", "expansions",
                    "company", "weather", "retainer", "fishing", "extreme", "savage", "ultimate", "fates", "blue-book", "appearance", "chapters", "flight", "flight-quest-only", "flight-field"):
            require(checks[key]["accepted"] is False, "enabled off " + key)
    else:
        expected = set(map(int, settings(name)["OF_QUEST_TRIAL"].split(",")))
        require(set(result["requested"]) == expected, "profile parser")
        require(state["duty"] is True, "no duty route")
        require(set(state["activities"]) == ({"company-op"} if coast else set()), "unrequested optional systems")
        require(set(state["trialIds"]) <= expected, "unexpected trial ids")
        # Unknown data or missing prerequisites cannot silently make a shorter profile pass.
        require(expected <= set(state["trialIds"]), "missing trials " + csv(sorted(expected - set(state["trialIds"]))))
        if name in (HANDOFF, TIDAL):
            ids = HANDOFF_IDS if name == HANDOFF else (66897,)
            require(result["requested"] == list(ids) and set(state["trialIds"]) == set(ids),
                    "profile order, prerequisite injection or missing attachment")
        if early or name in THUNDER_CHECKS or name in (HANDOFF, TIDAL):
            require(state["questDefinitions"] == 189 + len(expected) and len(state["trialIds"]) == len(expected)
                    and len(result["requested"]) == len(expected), "unregistered or duplicate duty trials")
            require(not any(state[k] for k in ("housing", "saucer", "store", "market")),
                    "unrelated systems enabled by finder route")
            if early:
                for cfc, zone, site in ((2,1037,1332316), (3,1038,2790304), (4,1036,3978771)):
                    field = fields.get(cfc, {})
                    require(field.get("territory") == zone and [f["site"] for f in field.get("finals", ())] == [site],
                            "wrong early field or credited target " + str(cfc))
    return failures


def probe(name, host, work):
    log = work / (name + ".log")
    env = run.base_env()
    env.update(settings(name), OF_PARALLEL_WALK_GRAPH="1", DOTNET_DbgEnableMiniDump="0",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true", TMP=str(work), TEMP=str(work))
    # A second safety argument makes an older host run its own self-test, never its server loop.
    cmd = [run.DOTNET, str(host), "--project-root", str(ROOT), "--integration-check", "--self-test"]
    with log.open("wb") as fp:
        proc = subprocess.run(cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                              stdout=fp, stderr=subprocess.STDOUT, timeout=270)
    lines = log.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    rows = [json.loads(line[15:]) for line in lines if line.startswith("SERVICE_REPORT ")]
    if proc.returncode != 0 or len(rows) != 1:
        return {"name": name, "errors": ["Missing report or failure " + str(proc.returncode)]}
    row = rows[0]
    return {"name": name, "errors": validate(name, row), **row}


def run_scenarios(pool, check, only):
    """Gate a full run on the two batch profiles and their disabled baseline."""
    names = list(dict.fromkeys(only or NAMES))
    if set(names) != set(NAMES):
        return list(pool.map(check, names))

    # Finish this group before submitting any other processes. A release
    # can supply all names via --only in a different order. Keep that order
    # in checks.json and reuse the original reports and logs exactly once.
    first = (BATCH, JOB_PROFILE, "chapters-scenes")
    rows = dict(zip(first, pool.map(check, first), strict=True))
    if any(row["errors"] for row in rows.values()):
        return [rows[name] for name in names if name in rows]
    remaining = [name for name in names if name not in rows]
    rows.update(zip(remaining, pool.map(check, remaining), strict=True))
    return [rows[name] for name in names]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", type=Path, default=PRIMARY)
    parser.add_argument("--only", choices=NAMES, action="append")
    parser.add_argument("--workers", choices=(1, 2, 3), type=int, default=2)
    args = parser.parse_args()
    host = args.host.resolve(strict=True)
    if host.name != DLL or not host.is_relative_to(SUITE.resolve()):
        parser.error("Use the project suite host")
    base = SUITE / "results"
    base.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=base, prefix="services-"))
    print(work.relative_to(ROOT), flush=True)
    modules = sorted(host.parent.glob("Reimagined.*.dll"))

    def hashes():
        return {m.name: hashlib.sha256(m.read_bytes()).hexdigest() for m in modules}
    start = hashes()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows = run_scenarios(pool, lambda name: probe(name, host, work), args.only)
    if start != hashes():
        raise SystemExit("Host changed during verification")
    for r in rows:
        print(r["name"], r["errors"] or "PASS", r.get("attached", {}).get("questDefinitions"),
              "quests", r.get("attached", {}).get("dutyDefinitions"), "duties")
    out = {"modules": start, "scenarios": rows}
    (work / "checks.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    failures = sum(bool(r["errors"]) for r in rows)
    print("SERVICE CHECKS %d/%d" % (len(rows)-failures, len(rows)))
    return int(failures != 0)


if __name__ == "__main__":
    raise SystemExit(main())
