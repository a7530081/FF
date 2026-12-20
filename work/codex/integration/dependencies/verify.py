"""Offline identity check for selected external inputs. No imported game modules or writes."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys


ROOT = Path(__file__).absolute().parents[4]
LEGACY = "integration-external-v1"
V2 = "integration-external-v2"
V3 = "integration-external-v3"
V4 = "integration-external-v4"
V5 = "integration-external-v5"
V6 = "integration-external-v6"
V7 = "integration-external-v7"
V8 = "integration-external-v8"
V9 = "integration-external-v9"
V10 = "integration-external-v10"
V11 = "integration-external-v11"
V12 = "integration-external-v12"
V13 = "integration-external-v13"
V14 = "integration-external-v14"
V15 = "integration-external-v15"
V16 = "integration-external-v16"
V17 = "integration-external-v17"
V18 = "integration-external-v18"
V19 = "integration-external-v19"
V20 = "integration-external-v20"
PROFILE = "integration-external-v21"
PROFILES = (PROFILE, V20, V19, V18, V17, V16, V15, V14, V13, V12, V11, V10, V9, V8, V7, V6, V5, V4, V3, V2, LEGACY)
FILE_LIMIT = 32 * 1024 * 1024
TOTAL_LIMIT = 160 * 1024 * 1024
INDEX_LIMIT = 1024 * 1024


# Keep this allowlist independent of the inputs. Never interpret a filename from
# a plan, a manifest, a candidate ID or stdin as a local path.
CLIENT = "data/original-client"
JOBS = "data/jobs"
FRONT = "work/original-client-run"
INTEGRATION = "work/codex/integration"
# 397 and 401 already belong to the v20 inventory. Do not reclassify them.
AMBIENT_INPUTS = (
    f"{CLIENT}/ambient-expansion.json",
    *(f"{CLIENT}/e27-xter-hw/spawns/{zone}.json" for zone in (398, 399, 400, 402)),
    *(f"{CLIENT}/spawns-sb/{zone}.ambient.json" for zone in (612, 613, 614, 620, 621, 622)),
    *(f"{CLIENT}/spawns-shb/{zone}.json" for zone in range(813, 819)),
    *(f"{CLIENT}/ew-territories/spawns-ew/{zone}.json" for zone in range(956, 962)),
    *(f"{CLIENT}/spawns-dt/{zone}.json" for zone in range(1187, 1193)),
)
CONTINUATION = f"{INTEGRATION}/arr-continuation/continuation.py"
CHAIN = "data/story/msq/chain.json"
ENEMY_BINDINGS = "data/story/msq/enemy-bindings.json"
SCENE_PROOF = f"{INTEGRATION}/scene-review-5x/clips.json"
SCENE_PROOF_IDS = (69546, 69550)
STARTUP_FILES = ("Play-Original.ps1", f"{FRONT}/content_profile.ps1")
ARCADE_POINTS = "work/codex/systems/gold-saucer/round25-event/verified.json"
SAUCER_ROUTES = f"{INTEGRATION}/gold-activity/routes.json"
TERRAIN_PACKS = f"{INTEGRATION}/terrain-runtime/packs.json"
MSQ_PACKS = f"{INTEGRATION}/terrain-runtime/msq-packs.json"
MSQ_BATCH = f"{CLIENT}/quests/msq-batch"
CHAPTER_TRAVEL = {
    f"{CLIENT}/e27-blk-npcs-hw/aetherytes.json": "a1b2d64b5f201b296b09daf01f41098275a468cd5ffe15a4828ec78b0f9dd796",
    f"{CLIENT}/e27-xter-hw/travel-index-supplement.json": "155ad33f362f09793642b899b69e6e0c48657dfd8d31738e2f1be12944a0adbc",
    f"{CLIENT}/travel/aetherytes-sb.json": "b9604324fceb9d63414fc1d6991220af3c377efb0c102331939b2dbcca8e4b8f",
    f"{CLIENT}/travel/aetherytes-shb.json": "0d4efc5db4bc035859f08f6ffdec17bc5f966a382c28f58990c799addda605ee",
    f"{CLIENT}/travel/aetherytes-ew.json": "b2aaa8229d1aac3ea2458cf421d8bc27b511c0bcaef20535ba6c7da7e153cb4f",
    f"{CLIENT}/travel/aetherytes-dt.json": "30c710ae5a3b70d00b051b129f27aec171be9616ad010d9a93675248089150dd",
}
MSQ_VERSIONS = (("2x", 22), ("3x", 126), ("4x", 148), ("5x", 152), ("6x", 152), ("7x", 124))
V16_TERRAIN_EXISTING = (180, 398, 399, 402, 463, 478)
V16_TERRAIN_EXPANSION = (
    400, 613, 639, 681, 744, 759, 813, 814, 816, 818, 820, 829, 956, 957, 958, 960, 961, 987, 1024,
    1056, 1077, 1078, 1089, 1119, 1161, 1162, 1170, 1171, 1186, 1189, 1191, 1192, 1207, 1254, 1268, 1274, 1299,
)
MSQ_TERRAIN_ADDED = {
    428: "r2e3", 737: "g3d2", 738: "g3e6", 786: "e3ee",
    918: "n4da", 1160: "m5e7", 1206: "y6e3", 1220: "x6fa",
}
MSQ_TERRAIN_EXISTING = tuple(sorted((*V16_TERRAIN_EXISTING, 428)))
MSQ_TERRAIN_EXPANSION = tuple(sorted((*V16_TERRAIN_EXPANSION, *[i for i in MSQ_TERRAIN_ADDED if i != 428])))
# These are standalone, externally gated trials, not automatic completions
# in the overlapping MSQ batch. Preserve the table order for the joint digest.
HANDOFF_IDS = (65900, 65901, 65904, 65965, 65954, 65956, 65957, 65958, 65959, 65960, 65962, 65963)
HANDOFF_TABLES = tuple(f"{CLIENT}/quests/{folder}/{quest}.json"
                       for quest in HANDOFF_IDS for folder in ("trial", "trial/scenes"))
TIDAL_TABLES = (
    f"{CLIENT}/quests/trial/66897.json", f"{CLIENT}/quests/trial/scenes/66897.json",
    f"{CLIENT}/quests/scenes/66897.json", f"{CLIENT}/duties/blk-duty-bosses/boss-72.json",
    f"{CLIENT}/duties/result-contracts/72.json", f"{CLIENT}/bnpc-models-leviathan.json",
)
# Enumerate approved site territories here. Manifests never supply file names.
MSQ_SITE_ZONES = (
    128, 129, 130, 131, 132, 133, 134, 135, 137, 140, 141, 144, 145, 146,
    147, 152, 153, 155, 156, 180, 198, 205, 212, 351, 395, 397, 398, 399,
    400, 401, 402, 418, 419, 428, 433, 463, 478, 612, 613, 614, 620, 621,
    622, 628, 635, 639, 681, 737, 738, 744, 759, 786, 813, 814, 815, 816,
    817, 818, 819, 820, 829, 844, 918, 956, 957, 958, 959, 960, 961, 962,
    963, 987, 1024, 1056, 1077, 1078, 1089, 1119, 1160, 1161, 1162, 1170, 1171, 1185,
    1186, 1187, 1188, 1189, 1190, 1191, 1192, 1206, 1207, 1220, 1254, 1268, 1274, 1299,
)
ROUTE_INDEX = f"{CLIENT}/quests/expansion-routes.json"
# Source selection is compiled here. Never derive local filenames from either
# catalog, including a route that asks for an unexpected lane or territory.
ROUTE_LANES = {
    "e28-xdef-sb-1": (67984, 67985, 67988, 67990, 67992, 67998, 68007,),
    "e28-xdef-sb-3": (68053, 68057, 68063, 68067, 68075, 68077, 68081,),
    "e28-xdef-shb-2": (68877,),
    "e28-xdef-shb-3": (69298,),
    "e28-xdef-ew-2": (69937,),
    "e28-xdef-ew-4": (70287,),
    "e28-xdef-dt-1": (70416,),
}
ROUTE_NPCS = (612, 614, 620, 621, 622, 817, 844, 959, 1188)
BANQUET_TRIALS = (66348, 69401, 66357, 66358, 66368, 66384, 66386, 66391, 66392)
BANQUET_BASE = (66350, 66367, 69402, 66376, 66379, 66381, 66382)
# Fixed union of the 30 profiles, including each possible company route.
# Existing ARR_TRIALS covers the first 37 trial definitions and scene maps.
COAST_TRIALS = (
    66154, 66156, 66157, 66158, 66110, 65879, 66047, 66216, 66217, 66218,
    66246, 66251, 69394, 66255, 66260, 66274, 69398, 66050, 66280, 66282,
    66292, 66311, 66314, 66318, 69399, 66322, 66323, 66335, 66336, 66337, 66345, 66346,
)
COAST_FALLBACK = (66336, 66345, 66346)
COAST_BASE = (
    65564, 65575, 65621, 65644, 65659, 65660, 65712, 65737, 65808, 65839, 65864, 65865,
    65866, 65868, 65869, 65870, 65912, 65916, 65920, 65933, 65942, 65948, 65982, 65984,
    65998, 65999, 66001, 66004, 66045, 66046, 66049, 66052, 66079, 66086, 66104, 66105,
    66106, 66130, 66131, 66155, 66159, 66164, 66177, 66209, 66210, 66212, 66214, 66219,
    66220, 66221, 66225, 66226, 66245, 66261, 66273, 66279, 66283, 66284, 66293, 66297,
    66298, 66299, 66301, 66310, 66312, 66313, 66319, 69388, 69390, 69392, 69393, 69395,
    69396, 69397, 69400,
)
COAST_DUTIES = ((4, 1036), (2, 1037), (3, 1038), (56, 1045), (1, 1039), (6, 1040))
ARR_TRIALS = (
    66207, 65843, 65856, 66039, 69389, 65872, 66087, 66088, 66064,
    65981, 65711, 69391, 65665, 65913, 65915, 65917, 65923, 65697, 65983, 65985, 66043,
    65643, 65645, 66002, 66003, 66005, 65938, 65939, 65951, 65949, 65950, 66080, 66081, 66082,
    65781, 66213, 66196,
)
# QuestTrial.Resolve and quest_trial.load use other files for these IDs.
ARR_SPECIAL = (65981, 65665, 65917, 65923, 65697, 65983, 65645)
TRIAL_SCENES = (
    65843, 65856, 66039, 66087, 66064, 65711, 66043, 65643, 66002, 66005,
    65939, 65950, 66080, 66081, 66082, 65781, 66213, 66196,
)
ARR_LATE = (
    66514, 66516, 66517, 66518, 66519, 66520, 66522, 66537, 66538, 69407,
    66540, 66541, 66057, 66058, 70057, 66573, 69408, 69409, 70058,
)
LATE_OVERRIDES = (66519, 66540, 66541, 66057, 66058, 69408)
V1_TRIALS = (
    ("e28-xdef-hw-1", 67136), ("e28-xdef-hw-2", 67178), ("e28-xdef-hw-4", 67891),
    ("e28-xdef-shb-4", 69546), ("e28-xdef-shb-4", 69549), ("e28-xdef-shb-4", 69550),
    ("e28-xdef-ew-3", 70062),
)
PLACEMENT_TRIALS = (
    ("e28-xdef-hw-1", 67125), ("e28-xdef-hw-1", 67127), ("e28-xdef-hw-1", 67132),
    ("e28-xdef-hw-4", 67778),
)
TERRAIN_TRIALS = (("e28-xdef-hw-1", 67149),)
INTERACTION_TRIALS = (("e28-xdef-hw-1", 67122), ("e28-xdef-hw-1", 67129))
FIELD_TRIALS = (("e28-xdef-hw-1", 67121), ("e28-xdef-hw-1", 67128))
EXPANSION_TRIALS = (*V1_TRIALS, *PLACEMENT_TRIALS, *TERRAIN_TRIALS, *INTERACTION_TRIALS, *FIELD_TRIALS)
UNLOCK_TRIALS = (("e27-side-north", 66957), ("e27-side-thanalan", 68553), ("e27-side-thanalan", 66235))
ARTISAN_INTROS = (
    65720, 65674, 65721, 65827, 65722, 65809, 65723, 66144, 65724, 65641, 65725,
    66070, 65726, 66111, 65727, 65807, 65728, 66133, 65729, 65539, 66670, 66643,
)
# Single exchanges only. The separate multi-stage 66149 is not selected.
ARTISAN_HANDINS = (
    65741, 65675, 65676, 65828, 65829, 65830, 65810, 65811, 65812, 66146, 66147,
    65745, 65642, 65671, 66071, 66123, 66125, 66113, 66114, 66116, 65790, 65791,
    65793, 66135, 66136, 66138, 65744, 65540, 65541, 66644, 66645, 66646,
)
DUTIES = (1, 2, 3, 4, 6, 8, 11, 15, 16, 27, 32, 56, 57, 58, 59, 60, 61, 66, 72, 77, 79, 84, 830)
EXPANSION_DUTIES = {
    "hw": (31, 34, 37, 38, 39, 90, 171, 182, 219),
    "sb": (238, 239, 240, 241, 242, 247, 279, 537),
    "shb": (649, 651, 652, 656, 657, 676, 692, 714, 737, 746, 777),
    "ew": (786, 787, 789, 790, 792, 796, 802, 822, 823, 844, 869, 870, 886, 896, 949, 964),
    "dt": (824, 825, 826, 827, 829, 832, 1008, 1027, 1028, 1030, 1061),
}
BATTLES = (11, 12, 13, 14, 24, 35, 36, 38, 39, 44, 45, 46, 47, 48, 57, 58, 60, 61, 62, 63, 64, 65, 86, 5061)
NPC_ZONES = (
    128, 129, 130, 131, 132, 133, 135, 140, 144, 145, 152, 156, 198, 351, 418,
    419, 478, 628, 635, 759, 819, 820, 962, 963, 1053,
)
ROLES = "acn arc blm brd cnj drg gla lnc mnk mrd nin pgl pld rog sch smn thm war whm".split()
ACTION_JOBS = ROLES + "ast blu dnc drk gnb mch pct rdm rpr sam sge vpr".split()
V2_JOBS = {
    "DRK": ("catalog", "curated", "kit", "strategy", "spec-rotation"),
    "MCH": ("mch-catalog", "mch.curated", "mch.kit", "mch.strategy", "mch.spec-rotation"),
    "AST": ("astrologian", "ast", "ast.kit", "strategy", "ast.spec"),
    "SGE": ("sge-catalog", "curated/sge", "curated/sge.kit", "strategies/sge", "spec-rotations/sge"),
    "VPR": ("vpr-starter.tierA", "curated.vpr", "curated.vpr.kit", "strategies.vpr", "spec-rotations.vpr"),
}
OPTIONAL_JOBS = {
    **V2_JOBS,
    "SGE-B": tuple(f"tier-b/{stem}" for stem in V2_JOBS["SGE"]),
    "VPR-B": ("vpr-starter.tierB", *V2_JOBS["VPR"][1:]),
    "SAM": ("catalog.sam", "curated/sam", "curated/sam.kit", "strategies/sam", "spec-rotations/sam"),
    "GNB": ("gnb-catalog", "curated/gnb", "curated/gnb.kit", "strategies/gnb", "spec-rotations/gnb"),
    "RPR": ("rpr-kit", "curated/rpr", "curated/rpr.kit", "strategies/rpr", "spec-rotations/rpr"),
    "DNC": ("dnc-catalog", "curated/dnc", "curated/dnc.kit", "strategies/dnc", "spec-rotations/dnc"),
    "PCT": ("pct-catalog", "pct.curated", "pct.kit", "pct.strategy", "pct.spec-rotation"),
}
# Non-client, non-job inputs have exact names. No other files under these
# directories can become dependencies through a profile, environment or argument.
HOST_TABLES = (
    "config/dungeons/totorak-study.json", "config/dungeons/windcut-quarry.json",
    "config/dungeons/eight-party-drill.json", "config/job-trials.json", "config/story/battle-routes.json",
    "config/travel/field-hunts.json", "config/travel/fields.json", "config/travel/mounts.json",
    "config/travel/flight.json", "data/territories/served-index.json", "data/territories/travel-index.json",
    "data/territories/geometry-gate.json", "data/territories/npcs/station-proposals.json",
)
SAUCER_TABLES = (
    "tools/gold_saucer/catalog.json",
    "work/codex/systems/gold-saucer/round25-challenge/verified.json",
)


HW_INPUTS = (
    f"{INTEGRATION}/optional-stats/estimates.json",
    f"{CLIENT}/e27-level-cap/classjob.json", f"{CLIENT}/quests/hw-job-sites.json",
    *(f"data/story/scenes/{qid}.json" for qid in (67645, 67232, 67646, 67589, 67659, 67548)),
)
HW_INPUTS_DIGEST = "a2379bec65370ecb7a2b28eb171beaf55def0b91ab705e89b162f159724ddc9f"


def table(profile=PROFILE):
    if profile not in PROFILES:
        raise CheckError("Unknown input profile")

    def paths(base, stems):
        return [f"{base}/{stem}.json" for stem in stems]

    def client(stems):
        return paths(CLIENT, stems.split())

    def trials(entries, source):
        return [name for lane, qid in entries for name in (
            f"{CLIENT}/quests/{lane}/{qid}.json", f"{CLIENT}/quests/{lane}/scenes/{qid}.json",
            f"data/story/{source}/{qid}.json",
        )]

    groups = {
        "bridge": [f"{FRONT}/{name}.py" for name in (
            "arr_profile", "intro_tour", "quest_trial", "expansion_quests", "unlock_routes", "event_flow",
            "scene_flow", "bridge_front", "adapt_mail", "store_flow", "store_web", "inventory_flow",
            "e27_gold_saucer_front", "e27_housing_front", "e27_glamour_wire", "e27_teleport_wire",
            "e27_repair_materia_front", "e27_gathering_wire", "e27_crafting_flow", "e27_emotes_gate",
            "e27_loot_coffers_front", "e27_mounts_minions_front", "e27_treasure_hunt_front",
            "e27_beast_tribes_front", "e27_weather_time_duty", "travel_flow", "station_flow",
            "duty_flow", "range_flow", "weather_front", "e27_adapt_market_flow",
        )],
        "common": client("""
            level-health thm-progression
            items/items items/loot items/shops items/item-actions items/item-food items/stat-caps
            store/catalogue store/unlock-items e27-adapt-market/market-items
            quests/playable quests/quest-exp quests/quest-vars quests/range-triggers quests/scene-flags
            quests/trade-multi quests/station-trial quests/intro-tour quest-battles/instance-bindings
            travel/zone-lines travel/territories travel/aetherytes travel/warps travel/mounts travel/room-warps
            travel/flight-e17 travel/unlock-gates mounts/mount-actions
        """),
        "activities": [f"{INTEGRATION}/estate/catalog.json"] + client("""
            e27-sys-achievements/achievements e27-sys-beast-tribes/beast-tribes
            e27-sys-chocobo-companion/companion-rules e27-sys-collections/sightseeing
            e27-sys-emotes/emotes e27-sys-grand-company/register e27-sys-grand-company/gc-shop
            e27-open-grand-company/gc-table e27-sys-hunts/hunts-table e27-open-hunting-log/hunting-log
            e27-sys-leves/leve-journal e27-open-levequest/levemete-table e27-sys-retainers/ventures
            e27-sys-treasure-hunt/treasure-g1 e27-open-glamour/glamour-dossier
            e27-sys-glamour/glamour-items e27-open-dye/dye-table
            e27-open-materia/item-materia-slots e27-open-materia/materia-table
            systems/doh-stage1/stage1 systems/crafting/recipes.sample systems/gathering/points
            e27-sys-fishing/spots e27-sys-fishing/register quests/e27-doh-FSH/fsh-data weather/weather-rates
        """),
        "artisan-intros": [f"{INTEGRATION}/artisan-front/plans.json"] +
                          paths("data/story/scenes", ARTISAN_INTROS),
        "npcs": paths(f"{CLIENT}/npcs", NPC_ZONES),
        "arr": paths(f"{CLIENT}/quests/trial", (n for n in ARR_TRIALS if n not in ARR_SPECIAL)) +
               paths(f"{CLIENT}/quests/scenes", ARR_TRIALS) +
               paths(f"{CLIENT}/quests/trial/scenes", TRIAL_SCENES) +
               client("""
                   quests/e27-gap-data-2/65645 quests/e27-gap-cap-2/65917 quests/e27-gap-cap-2/65983
                   quests/e27-gap-cap-3/65923 quests/e27-gap-order-4/65665
                   quests/e27-gap-order-4/scenes/65665 quests/e27-gap-order-4/scenes/65697
                   quests/trial/ship-parts/65951 quests/spawn-groups-e25d
               """) +
               paths(f"{CLIENT}/quest-battles", (f"instance-qb{n}" for n in BATTLES)),
        "arr-late": paths(f"{CLIENT}/quests/scenes", ARR_LATE) +
                    paths(f"{CLIENT}/quests/trial", (n for n in ARR_LATE
                                                    if n not in (66514, 66516, 66520, 70057, 66573))) +
                    paths(f"{CLIENT}/quests/trial/scenes", LATE_OVERRIDES),
        "expansion-quests": [f"{INTEGRATION}/expansion-quest/plans.json",
                             f"{CLIENT}/e27-level-cap/quest-exp-1-100.json"] +
                            trials(V1_TRIALS, "msq/quests"),
        "unlocks": [f"{INTEGRATION}/unlock-routes/plans.json"] + trials(UNLOCK_TRIALS, "scenes"),
        "duties": client("""
            catalogue/duties e27-level-cap/duty-sync duties/index duties/director-4 duties/clear-exp
            duties/eobj-gimmicks duties/e27-2x-c/register duties/e27-2x-c/raid-entries
        """) + paths(f"{CLIENT}/duties", (f"cfc-{n}" for n in DUTIES)) +
            paths(f"{CLIENT}/duties/e27-2x-a", (f"duty-{n}" for n in range(17, 26))) +
            paths(f"{CLIENT}/duties/e27-2x-b", (26, 28, 29, 30)) +
            paths(f"{CLIENT}/duties/e27-2x-c",
                  (f"cfc-{n}" for n in (63, 64, 65, 67, 68, 73, 74, 75, 76, 78, 80, 81, 82, 85))),
        "expansion-duties": [
            f"{CLIENT}/duties/e27-{stage}/{name}.json" for stage, ids in EXPANSION_DUTIES.items()
            for name in ("register", *(f"cfc-{n}" for n in ids))
        ],
        "jobs": paths(JOBS, """
            catalog-manifest blackmage-v31 conjurer-starter marauder-starter archer-starter
            gladiator-starter job-promotions job-quests quest-rewards pugilist-starter lancer-starter
            rogue-starter arcanist-starter arcanist-rotation
        """.split()) + paths(f"{JOBS}/generated", (f"{job}/actions" for job in ACTION_JOBS)) +
            paths(JOBS, (template.format(job) for job in ROLES for template in (
                "curated/{}", "curated/{}.kit", "strategies/{}", "spec-rotations/{}",
            ))),
        "skill-options": paths(JOBS, """
            generated/mnk/traits spec-rotations-class/mrd spec-rotations-class/war
            spec-overlays/cnj spec-overlays/gla spec-overlays/pld spec-overlays/whm
            e28-kits/BLM/abilities e28-kits/BLM/spec-rotations
            e28-kits/WHM/abilities e28-kits/WHM/spec-rotations
            e28-kits/MNK/abilities e28-kits/MNK/kit e28-kits/MNK/spec-rotation
            e28-kits/WAR/catalog e28-kits/WAR/overlay e28-kits/WAR/curated/war
            e28-kits/WAR/curated/war.kit e28-kits/WAR/spec-rotations/war e28-kits/WAR/spec-rotations/mrd
        """.split()),
    }
    if profile != LEGACY:
        groups["bridge"].append(f"{FRONT}/artisan_routes.py")
        groups["npcs"].extend(paths(f"{CLIENT}/npcs", (397, 401, 433)))
        groups["expansion-quests"].extend(trials(PLACEMENT_TRIALS, "msq/quests"))
        groups["expansion-quests"].append("data/story/scenes/67778.json")
        groups["saucer"] = [*SAUCER_TABLES, f"{CLIENT}/items/quest-rewards.json"]
        packs = V2_JOBS if profile == V2 else OPTIONAL_JOBS
        # The two VPR variants intentionally share their four non-catalog files.
        groups["optional-jobs"] = [
            f"{JOBS}/e28-kits/{code.removesuffix('-B')}/{stem}.json"
            for code, stems in packs.items() for stem in (stems[:1] if code == "VPR-B" else stems)
        ] + [f"{JOBS}/role-actions/catalog-extension.json"]
        groups["host"] = [*HOST_TABLES, *client("opening/territories opening/exits travel/workshop-trial")]
    if profile not in (LEGACY, V2):
        groups["bridge"].extend(f"{FRONT}/{name}.py" for name in
                                ("service_queries", "local_services", "artisan_handins"))
        groups["artisan-handins"] = [f"{INTEGRATION}/artisan-front/handin-plans.json",
                                     *paths("data/story/scenes", ARTISAN_HANDINS)]
    if profile not in (LEGACY, V2, V3):
        # Reuse common item, quest and store tables, job actions, job-quests and
        # NPC layouts 128..133 and 145. inventory() rejects duplicate membership.
        groups["npcs"].extend(paths(f"{CLIENT}/npcs", (137, 153)))
        # Pin the union of opt-in routes, independently of the calling shell.
        # Check the reviewed overlay against the existing served index. The
        # host alone checks real collision, markers and Stand in both directions.
        groups["field-398"] = client("npcs/398 e27-xter-hw/served-expected")
        more_routes = (*TERRAIN_TRIALS, *INTERACTION_TRIALS)
        groups["expansion-quests"].extend(trials(more_routes, "msq/quests"))
        groups["expansion-quests"].extend(paths("data/story/scenes", (qid for _, qid in more_routes)))
        groups["duty-stats"] = client("trait-damage items/starter-and-progression")
        groups["fates"] = client("""
            e27-fate-1/register e27-fate-1/fates e27-fate-2/register e27-fate-2/fates
            e27-sys-fates/register e27-sys-fates/fates-2x
        """)
        groups["blue-book"] = client("e27-sys-blue-mage/spells e27-sys-blue-mage/pairs")
        groups["bard-events"] = client("quests/definitions-e25d quests/class-ARC-BRD spawns/137 spawns/145")
        groups["bard-events"].extend(paths("data/story/scenes", (66622, 66623)))
        groups["salon-prerequisites"] = paths(f"{CLIENT}/quests/e27-side-lanoscea", (66746, 67109))
        groups["bridge"].extend(f"{FRONT}/{name}.py" for name in (
            "event_packets", "inventory_packets", "e3_exp", "scene_flag_table", "trade_multi",
            "hit_timing", "duty_director", "duty_wire", "duty_sastasha", "event_abort",
        ))
        groups["npcs"].extend(paths(f"{CLIENT}/npcs", (
            134, 138, 139, 141, 146, 148, 154, 181, 182, 183, 204, 205, 210, 212,
        )))
        groups["coast-fields"] = paths(f"{CLIENT}/spawns", (
            134, 135, 138, 139, 140, 141, 146, 148, 152, 153, 154,
        ))
        groups["chapters"] = [f"{INTEGRATION}/chapters/index.json"]
        # FlightRequirementsFrom opens these two files. The separate travel
        # config and flight-e17 reference are already covered by host/common.
        groups["flight-progress"] = [
            f"{INTEGRATION}/flight-progress/main.json", f"{CLIENT}/travel/flight.json",
        ]
        groups["coast-quests"] = [
            CONTINUATION, CHAIN,
            *client("quests/guild-join-results quests/trial/scenes/65808"),
            *paths(f"{CLIENT}/quests/scenes", (*COAST_BASE, *COAST_TRIALS)),
            *paths(f"{CLIENT}/quests/trial", COAST_TRIALS),
            *paths(f"{CLIENT}/quests/trial/scenes", (q for q in COAST_TRIALS if q not in COAST_FALLBACK)),
        ]
        groups["coast-duties"] = [
            *paths(f"{CLIENT}/spawns/encounters", (zone for _, zone in COAST_DUTIES)),
            *client("""
                monster-hp-v3 monster-skills action-hit-frames
                spawns/encounters/1036.hp spawns/encounters/duty-hp-reference
                spawns/encounters/duty-hp-cohorts spawns/encounters/duty-cast-rules
                encounters/e28-arr-d1/cfc2-tam-tara encounters/e28-arr-d1/cfc3-copperbell
                encounters/e28-arr-d2/enc-1 encounters/e28-arr-d2/enc-6
            """),
        ]
    if profile in (V5, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15, V16, V17, V18, V19, V20, PROFILE):
        groups["bridge"].extend(f"{FRONT}/{module}.py" for module in
                                ("field_model_lookup", "expansion_fields"))
        groups["expansion-quests"].extend(trials(FIELD_TRIALS, "msq/quests"))
        groups["expansion-quests"].extend(paths("data/story/scenes", (qid for _, qid in FIELD_TRIALS)))
        # 397 is an opt-in ambient input. 401 is separate placement evidence
        # for the site index, not a replacement for the ambient spawn table.
        groups["expansion-fields"] = [
            f"{INTEGRATION}/expansion-sites/sites.json", ENEMY_BINDINGS,
            *client("e27-xter-hw/spawns/397 e27-xter-hw/spawns/401"),
        ]
        # 129/135, warps, territories and zone-lines already occur above.
        groups["mist-ferry"] = client("npcs/339 quests/e27-side-lanoscea/66750")
    if profile in (V6, V7, V8, V9, V10, V11, V12, V13, V14, V15, V16, V17, V18, V19, V20, PROFILE):
        groups["bridge"].append(f"{FRONT}/expansion_scene_proof.py")
        # The trial plan, XDEF, dispatch, MSQ and NPC tables already occur
        # above. Do not infer more paths from the clip table or from a glob.
        groups["scene-proof"] = [SCENE_PROOF, *paths("data/story/scenes", SCENE_PROOF_IDS)]
    if profile in (V7, V8, V9, V10, V11, V12, V13, V14, V15, V16, V17, V18, V19, V20, PROFILE):
        # Profile sources arr_profile, local_services and continuation, plus
        # station_flow, event_flow and scene_flow, already occur above.
        groups["startup"] = list(STARTUP_FILES)
        groups["bridge"].extend((f"{FRONT}/content_profiles.py", f"{FRONT}/qb_prompt.py"))
        # Flight desks in 128, 130, 132 and 144 and the Warp table are
        # already included. Only the return desk territory needs adding.
        groups["saucer"].extend((ARCADE_POINTS, SAUCER_ROUTES))
        groups["npcs"].append(f"{CLIENT}/npcs/388.json")
        groups["contest"] = [
            *client("""
                quest-battles/instance-qb59 quest-battles/59 quest-battles/e27-3/qb-59
                quest-battles/blk-qb-enemies/enemy-bindings quests/scenes/66347
            """),
            "data/story/msq/quests/66347.json", "data/story/scenes/66347.json",
        ]
        routes = [(lane, qid) for lane, ids in ROUTE_LANES.items() for qid in ids]
        groups["expansion-routes"] = [
            ROUTE_INDEX, *trials(routes, "msq/quests"),
            *paths("data/story/scenes", (qid for _, qid in routes)),
        ]
        groups["npcs"].extend(paths(f"{CLIENT}/npcs", ROUTE_NPCS))
        # Hash the small static manifest. The host checks geometry separately.
        groups["terrain"] = [TERRAIN_PACKS]
        groups["bridge"].append(f"{FRONT}/compiled_routes.py")
        # CFC 8 and the negative check for spawns/1041 are already pinned.
        groups["banquet"] = [
            *paths(f"{CLIENT}/quests/scenes", (*BANQUET_BASE, *BANQUET_TRIALS)),
            *paths(f"{CLIENT}/quests/trial", BANQUET_TRIALS),
            *client("quests/trial/scenes/66391 spawns/encounters/1041"),
        ]
    if profile in (V8, V9, V10, V11, V12, V13, V14, V15, V16, V17, V18, V19, V20, PROFILE):
        groups["titan"] = list(client("quests/trial/66393 quests/scenes/66393 spawns/encounters/1046"))
    if profile in (V9, V10, V11, V12, V13, V14, V15, V16, V17, V18, V19, V20, PROFILE):
        groups["aftermath"] = [
            *paths(f"{CLIENT}/quests/scenes", (66053, 69403, 66412, 66414)),
            *client("quests/trial/66053 quests/trial/66412 quests/trial/scenes/66412"),
        ]
    if profile in (V10, V11, V12, V13, V14, V15, V16, V17, V18, V19, V20, PROFILE):
        groups["highlands"] = [
            *paths(f"{CLIENT}/quests/scenes", (66054, 66419, 66420, 66422, 66423, 66425, 66426, 66433, 66446, 66447)),
            *paths(f"{CLIENT}/quests/trial", (66054, 66422, 66425, 66426, 66446, 66447)),
            *paths(f"{CLIENT}/quests/trial/scenes", (66054, 66422, 66425, 66426, 66447)),
        ]
    if profile in (V11, V12, V13, V14, V15, V16, V17, V18, V19, V20, PROFILE):
        groups["vigil"] = [
            *paths(f"{CLIENT}/quests/scenes", (66448, 69404, 66460, 66463, 69405, 66474, 66475, 66476, 66477, 66488)),
            *paths(f"{CLIENT}/quests/trial", (66448, 66463, 66475, 66476, 66477, 66488)),
            *paths(f"{CLIENT}/quests/trial/scenes", (66448, 66475, 66476, 66477, 66488)),
            *client("spawns/encounters/1042 npcs/155 spawns/155 quest-battles/60 quest-battles/61"),
        ]
        # Historical evidence only. These are not playable instance bindings.
        groups["vigil-evidence"] = client("quest-battles/e27-3/qb-60 quest-battles/e27-3/qb-61")
    if profile in (V12, V13, V14, V15, V16, V17, V18, V19, V20, PROFILE):
        groups["return"] = [
            *paths(f"{CLIENT}/quests/scenes", (66489, 66491, 66492, 66495, 66496, 66497, 66498, 66499)),
            *client("quests/trial/66492 quests/trial/scenes/66492"),
        ]
    if profile in (V13, V14, V15, V16, V17, V18, V19, V20, PROFILE):
        # The fourteen later stages already belong to the legacy inventory.
        groups["garuda"] = [
            *paths(f"{CLIENT}/quests/scenes", (66503, 69406, 66511, 66055, 66056)),
            *paths(f"{CLIENT}/quests/trial", (66503, 69406, 66055)),
            *paths(f"{CLIENT}/quests/trial/scenes", (66503, 69406, 66055)),
            *client("spawns/encounters/1047 spawns/156"),
            *paths(f"{CLIENT}/quest-battles", (86, 62, 63, 64, 65)),
        ]
        groups["garuda-evidence"] = client(
            "quest-battles/e27-4/qb-86 quest-battles/e27-3/qb-62 quest-battles/e27-3/qb-63 "
            "quest-battles/e27-3/qb-64 quest-battles/e27-3/qb-65")

    if profile in (V14, V15, V16, V17, V18, V19, V20, PROFILE):
        # v13 already pins the unmodified scene, both shared quest catalogs,
        # NPC maps (140, 152, 212), level sync, duty 77 and the QB5061 binding.
        groups["bridge"].append(f"{FRONT}/duty_finder.py")
        groups["archon"] = client("""
            quests/trial/70057 quests/trial/scenes/70057
            quest-battles/instance-qb5060 quest-battles/5060
        """)
        groups["archon-evidence"] = [
            *client("duties/e27-2x-b/865 e27-open-chocobo/unlock-quests"),
            "data/story/msq/quests/70057.json", "data/story/scenes/70057.json",
        ]
        groups["finale"] = client("""
            spawns/encounters/1043 spawns/encounters/1044 spawns/encounters/1048
            spawns/147 npcs/147 quest-battles/5061 quests/scenes/66711
        """)
        groups["finale-evidence"] = client("duties/e27-2x-b/867")
        groups["thunder"] = client("""
            quests/trial/69421 quests/trial/scenes/69421 quests/scenes/69421
            duties/blk-duty-bosses/boss-77 duties/result-contracts/77 encounters/e28-arr-d4/77
        """)
        groups["thunder-evidence"] = ["data/story/msq/quests/69421.json", "data/story/scenes/69421.json"]
        groups["duty-stats"].append(f"{CLIENT}/e27-level-cap/level-mods.json")
        groups["common"].extend(client("bnpc-models bnpc-models-trials"))
    if profile in (V15, V16, V17, V18, V19, V20, PROFILE):
        groups["dawn"] = client("""
            quests/trial/69410 quests/trial/scenes/69410
            quests/scenes/69410 quests/scenes/69411 quests/scenes/69412
            quests/scenes/69413 quests/scenes/66725
        """)
    if profile in (V16, V17, V18, V19, V20, PROFILE):
        # _checked_trials validates both scene sources. Only the trial
        # scene drives the opt-in escort. No duties are added to the profile.
        groups["escort"] = client("quests/trial/66726 quests/trial/scenes/66726 quests/scenes/66726")
        groups["bridge"].append(f"{FRONT}/msq_runtime.py")
        groups["terrain"].append(MSQ_PACKS)
        groups["msq-batch"] = paths(MSQ_BATCH, ("index", *(label for label, _ in MSQ_VERSIONS)))
        known = {name for values in groups.values() for name in values}
        groups["msq-npcs"] = [name for name in paths(f"{CLIENT}/npcs", MSQ_SITE_ZONES) if name not in known]
    if profile in (V17, V18, V19, V20, PROFILE):
        groups["crown"] = client("duties/result-contracts/66 bnpc-models-moogle")
    if profile in (V18, V19, V20, PROFILE):
        groups["bridge"].extend(f"{FRONT}/{module}.py" for module in ("arr_handoff", "arr_events"))
        groups["arr-handoff"] = list(HANDOFF_TABLES)
        groups["tidal"] = list(TIDAL_TABLES)
    if profile == PROFILE:
        groups["ambient-expansion"] = list(AMBIENT_INPUTS)
    if profile in (V20, PROFILE):
        groups["common"].extend(CHAPTER_TRAVEL)
    if profile in (V19, V20, PROFILE):
        groups["bridge"].extend(f"{FRONT}/{name}.py" for name in (
            "chara_lobby", "level_packets", "hw_job_view", "hw_quests"))
        groups["hw-qualification"] = list(HW_INPUTS)
    return groups


# Higher-precedence files would change which data the host/front uses.
# Only probe for presence. Never read a newly introduced override.
LEGACY_ABSENT = (
    f"{JOBS}/generated/overrides/actions.json",
    *(f"{CLIENT}/spawns/{zone}.json" for zone in range(1036, 1049)),
    *(f"{CLIENT}/quests/trial/scenes/{n}.json" for n in ARR_TRIALS
      if n not in TRIAL_SCENES and n not in (65665, 65697)),
    *(f"{CLIENT}/quests/trial/scenes/{n}.json" for n in ARR_LATE if n not in LATE_OVERRIDES),
    f"{FRONT}/store-web/data.json",
)
V4_ABSENT = (
    *LEGACY_ABSENT,
    # The server uses a field-specific spawn table as soon as one exists.
    *(f"{CLIENT}/spawns/{zone}.json" for zone in (397, 398)),
    *(f"{CLIENT}/quests/trial/scenes/{n}.json" for n in COAST_FALLBACK),
    *(f"{CLIENT}/spawns/encounters/{zone}.hp.json" for _, zone in COAST_DUTIES if zone != 1036),
)
V5_ABSENT = (*V4_ABSENT, f"{CLIENT}/spawns/401.json")
V6_ABSENT = V5_ABSENT
# 66347 already belongs to playable.json. The dispatcher refuses either override.
V7_ABSENT = (
    *V6_ABSENT, f"{CLIENT}/quests/trial/66347.json", f"{CLIENT}/quests/trial/scenes/66347.json",
    *(f"{CLIENT}/quests/trial/{qid}.json" for qid in BANQUET_BASE),
    *(f"{CLIENT}/quests/trial/scenes/{qid}.json" for qid in (*BANQUET_BASE, *BANQUET_TRIALS) if qid != 66391),
    f"{CLIENT}/spawns/encounters/1041.hp.json",
)


V8_ABSENT = (*V7_ABSENT, f"{CLIENT}/quests/trial/scenes/66393.json",
          f"{CLIENT}/spawns/encounters/1046.hp.json")


V9_ABSENT = (
    *V8_ABSENT,
    *(f"{CLIENT}/quests/trial/{qid}.json" for qid in (69403, 66414)),
    *(f"{CLIENT}/quests/trial/scenes/{qid}.json" for qid in (66053, 69403, 66414)),
)


V10_ABSENT = (
    *V9_ABSENT,
    *(f"{CLIENT}/quests/trial/{qid}.json" for qid in (66419, 66420, 66423, 66433)),
    *(f"{CLIENT}/quests/trial/scenes/{qid}.json" for qid in (66419, 66420, 66423, 66433, 66446)),
)


V11_ABSENT = (
    *V10_ABSENT,
    *(f"{CLIENT}/quests/trial/{qid}.json" for qid in (69404, 66460, 69405, 66474)),
    *(f"{CLIENT}/quests/trial/scenes/{qid}.json" for qid in (69404, 66460, 66463, 69405, 66474)),
    f"{CLIENT}/spawns/encounters/1042.hp.json",
)


V12_ABSENT = (
    *V11_ABSENT,
    *(f"{CLIENT}/quests/trial/{qid}.json" for qid in (66489, 66491, 66495, 66496, 66497, 66498, 66499)),
    *(f"{CLIENT}/quests/trial/scenes/{qid}.json" for qid in (66489, 66491, 66495, 66496, 66497, 66498, 66499)),
)


V13_ABSENT = (
    *V12_ABSENT,
    *(f"{CLIENT}/quests/trial/{qid}.json" for qid in (66511, 66056, 66514, 66516, 66520)),
    *(f"{CLIENT}/quests/trial/scenes/{qid}.json" for qid in (66511, 66056)),
    f"{CLIENT}/spawns/encounters/1047.hp.json",
)


# 70057 is the first trial to promote an existing negative probe into a
# required scene. Do not alter the exclusions, order or groupings of v1-v13.
ARCHON_SCENE = f"{CLIENT}/quests/trial/scenes/70057.json"
V14_ABSENT = (
    *(path for path in V13_ABSENT if path != ARCHON_SCENE),
    *(f"{CLIENT}/quests/trial/{n}.json" for n in (66573, 66711)),
    f"{CLIENT}/quests/trial/scenes/66711.json",
    *(f"{CLIENT}/spawns/{n}.json" for n in (374, 1049, 1052)),
    f"{CLIENT}/spawns/encounters/374.json",
    *(f"{CLIENT}/spawns/encounters/{n}.hp.json" for n in (374, 1043, 1044, 1048)),
)


DAWN_BASE = (69411, 69412, 69413, 66725)
V15_ABSENT = (
    *V14_ABSENT,
    *(f"{CLIENT}/quests/trial/{qid}.json" for qid in DAWN_BASE),
    *(f"{CLIENT}/quests/trial/scenes/{qid}.json" for qid in DAWN_BASE),
)


V16_ABSENT = V15_ABSENT
# FieldWorld.MoogleDuty accepts only the host-generated, isolated lineup.
V17_ABSENT = (
    *V16_ABSENT,
    *(f"{CLIENT}/spawns/{suffix}" for suffix in (
        "1067.json", "1067.hp.json", "encounters/1067.json", "encounters/1067.hp.json")),
)

# FieldWorld.LeviathanDuty uses its own two actors and rejects both
# world and encounter spawn overrides, including separate HP files.
ABSENT = (
    *V17_ABSENT,
    *(f"{CLIENT}/spawns/{suffix}" for suffix in (
        "281.json", "281.hp.json", "encounters/281.json", "encounters/281.hp.json")),
)


class CheckError(ValueError):
    pass


def absent(profile):
    if profile not in PROFILES:
        raise CheckError("Unknown input profile")
    if profile in (V18, V19, V20, PROFILE):
        return ABSENT
    if profile == V17:
        return V17_ABSENT
    if profile == V16:
        return V16_ABSENT
    if profile == V15:
        return V15_ABSENT
    if profile == V14:
        return V14_ABSENT
    if profile == V13:
        return V13_ABSENT
    if profile == V12:
        return V12_ABSENT
    if profile == V11:
        return V11_ABSENT
    if profile == V10:
        return V10_ABSENT
    if profile == V9:
        return V9_ABSENT
    if profile == V8:
        return V8_ABSENT
    if profile == V7:
        return V7_ABSENT
    if profile == V6:
        return V6_ABSENT
    if profile == V5:
        return V5_ABSENT
    return V4_ABSENT if profile == V4 else LEGACY_ABSENT


def validate_name(name):
    """Fail closed for Windows, including alternate streams and device names."""
    if not isinstance(name, str) or not name.isascii() or len(name) > 190:
        raise CheckError("Unsafe path")
    segments = name.split("/")
    for part in segments:
        if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", part) or part.endswith("."):
            raise CheckError("Unsafe path")
        stem = part.split(".", 1)[0].lower()
        if (stem in {"state", "credentials", "accounts", "password", "secret", "secrets"} or
                re.fullmatch("con|prn|aux|nul|(?:com|lpt)[0-9]", stem)):
            raise CheckError("Unsafe path")
    if name in (*HOST_TABLES, *SAUCER_TABLES, *STARTUP_FILES, CONTINUATION, CHAIN, ENEMY_BINDINGS, ARCADE_POINTS):
        return
    if name.startswith(FRONT + "/"):
        if name == FRONT + "/store-web/data.json":
            return  # negative probe only
        if len(segments) == 3 and name.endswith(".py"):
            return
    elif name.startswith((CLIENT + "/", JOBS + "/", "data/story/scenes/",
                          "data/story/msq/quests/", INTEGRATION + "/")) and name.endswith(".json"):
        return
    raise CheckError("Unsupported input")


def inventory(profile=PROFILE):
    entries = {}
    seen = set()
    for group, files in table(profile).items():
        for name in files:
            validate_name(name)
            if name.casefold() in seen or name == FRONT + "/store-web/data.json":
                raise CheckError("Unexpected or duplicate input")
            seen.add(name.casefold())
            entries[name] = group
    for name in absent(profile):
        validate_name(name)
        if name.casefold() in seen:
            raise CheckError("Duplicate override path")
        seen.add(name.casefold())
    return dict(sorted(entries.items()))


# A legacy negative probe may be a positive input today. A probe can only
# lstat a fixed path and must fail without opening the unexpected file.
PROBE_NAMES = frozenset(name for profile in PROFILES for name in absent(profile))
FILES = inventory()
V20_FILES = inventory(V20)
V19_FILES = inventory(V19)
V18_FILES = inventory(V18)
V17_FILES = inventory(V17)
V16_FILES = inventory(V16)
V15_FILES = inventory(V15)
V14_FILES = inventory(V14)
V13_FILES = inventory(V13)
V10_FILES = inventory(V10)
V11_FILES = inventory(V11)
V12_FILES = inventory(V12)
V9_FILES = inventory(V9)
V8_FILES = inventory(V8)
V7_FILES = inventory(V7)
V6_FILES = inventory(V6)
V5_FILES = inventory(V5)
V4_FILES = inventory(V4)
V3_FILES = inventory(V3)
V2_FILES = inventory(V2)
V1_FILES = inventory(LEGACY)


def selection(profile):
    if profile not in PROFILES:
        raise CheckError("Unknown input profile")
    return {PROFILE: FILES, V20: V20_FILES, V19: V19_FILES, V18: V18_FILES, V17: V17_FILES, V16: V16_FILES, V15: V15_FILES, V14: V14_FILES, V13: V13_FILES, V12: V12_FILES, V11: V11_FILES, V10: V10_FILES, V9: V9_FILES, V8: V8_FILES, V7: V7_FILES, V6: V6_FILES, V5: V5_FILES, V4: V4_FILES,
            V3: V3_FILES, V2: V2_FILES, LEGACY: V1_FILES}[profile]


def check_component(info, directory):
    if (stat.S_ISLNK(info.st_mode) or
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise CheckError("Redirected input")
    if directory:
        if not stat.S_ISDIR(info.st_mode):
            raise CheckError("Expected directory")
    elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= FILE_LIMIT:
        raise CheckError("Invalid file type, link count or size")


def inspect(name, probe=False):
    # This function only accepts the built-in list, never a path from a supplied index.
    if name not in (PROBE_NAMES if probe else FILES):
        raise CheckError("Unlisted input")
    path = ROOT
    parts = name.split("/")
    for i, part in enumerate(parts):
        path = path / part
        try:
            info = path.lstat()
        except FileNotFoundError:
            if probe:
                return None
            raise CheckError("Missing input " + name) from None
        except OSError:
            raise CheckError("Inaccessible input " + name) from None
        if probe and i == len(parts) - 1:
            raise CheckError("Unexpected override " + name)
        try:
            check_component(info, i < len(parts) - 1)
        except CheckError as error:
            raise CheckError(f"{error} {name}") from None
    return info


def unchanged(before, after):
    return (os.path.samestat(before, after) and before.st_size == after.st_size and
            before.st_mtime_ns == after.st_mtime_ns and before.st_nlink == after.st_nlink)


def file_hash(name, before):
    if name not in FILES:
        raise CheckError("Unlisted input")
    digest = hashlib.sha256()
    try:
        with (ROOT / name).open("rb") as source:
            opened = os.fstat(source.fileno())
            check_component(opened, False)
            if not unchanged(before, opened):
                raise CheckError("Changed before reading " + name)
            size = 0
            while block := source.read(1024 * 1024):
                size += len(block)
                if size > before.st_size:
                    raise CheckError("Growing input " + name)
                digest.update(block)
            if size != before.st_size or not unchanged(opened, os.fstat(source.fileno())):
                raise CheckError("Changed while reading " + name)
    except OSError:
        raise CheckError("Unreadable input " + name) from None
    return digest.hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def token(index):
    return hashlib.sha256(encoded(index).encode("ascii")).hexdigest()


def validate_release(release):
    if release is not None and not re.fullmatch(r"v2-[0-9a-f]{16}", release):
        raise CheckError("Expected v2 release ID")


def check_job_directories():
    # JobData.QuestLockedActions discovers every immediate directory. Only compare
    # names and attributes here. Never open an unexpected directory or its files.
    current = set()
    directory = ROOT / JOBS / "generated"
    try:
        with os.scandir(directory) as entries:
            for item in entries:
                info = item.stat(follow_symlinks=False)
                if stat.S_ISREG(info.st_mode) and not (
                        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                    continue
                check_component(info, True)
                current.add(item.name)
    except OSError:
        raise CheckError("Job directory unavailable") from None
    if current != set(ACTION_JOBS) | {"overrides"}:
        raise CheckError("Unexpected generated job directories")


def snapshot(release=None, profile=PROFILE):
    validate_release(release)
    selected = selection(profile)
    # Check every parent of this project before visiting any listed input.
    try:
        for directory in (*reversed(ROOT.parents), ROOT):
            check_component(directory.lstat(), True)
    except OSError:
        raise CheckError("Project root unavailable") from None
    for name in absent(profile):
        inspect(name, probe=True)
    metadata = {name: inspect(name) for name in selected}
    check_job_directories()
    if sum(m.st_size for m in metadata.values()) > TOTAL_LIMIT:
        raise CheckError("Total input limit")
    records = {
        name: dict(group=group, bytes=metadata[name].st_size, sha256=file_hash(name, metadata[name]))
        for name, group in selected.items()
    }
    for name in absent(profile):
        inspect(name, probe=True)
    for name, before in metadata.items():
        if not unchanged(before, inspect(name)):
            raise CheckError("Input changed during scan " + name)
    check_job_directories()
    return {"profile": profile, "release": release, "files": records, "absent": list(absent(profile))}


# Only the changed profile selector and seven bridge modules are eligible.
# Accept their bytes, never a caller-selected path, host, data file or index.
MIGRATION_STARTUP = f"{FRONT}/content_profile.ps1"
MIGRATION_FRONT = (
    *(f"{FRONT}/{module}.py" for module in (
        "content_profiles", "quest_trial", "event_flow", "station_flow", "bridge_front", "range_flow", "qb_prompt",
    )),
    MIGRATION_STARTUP,
)


def _migration_ids(old_release, expected_old_sha256, new_release):
    for release in (old_release, new_release):
        if type(release) is not str:
            raise CheckError("Expected v2 release ID")
        validate_release(release)
    if old_release == new_release:
        raise CheckError("Expected distinct release IDs")
    if type(expected_old_sha256) is not str or not re.fullmatch("[a-f0-9]{64}", expected_old_sha256):
        raise CheckError("Expected previous dependency digest")


def upgrade_from_v13(old_release, expected_old_sha256, new_release, prior_helpers):
    """Check v13 ancestry against a trusted pin and return a fresh v14 candidate.

    The old index is reconstructed in memory, never written or accepted as
    launch evidence. The new release needs its own audit and independent pin.
    """
    _migration_ids(old_release, expected_old_sha256, new_release)
    if type(prior_helpers) is not dict:
        raise CheckError("Expected previous helper bytes")
    previous = {}
    for name, raw in prior_helpers.items():
        if type(name) is not str or name not in MIGRATION_FRONT:
            raise CheckError("Unexpected previous helper")
        group = "startup" if name == MIGRATION_STARTUP else "bridge"
        if V13_FILES.get(name) != group or V14_FILES.get(name) != group:
            raise CheckError("Unexpected previous helper group")
        if type(raw) is not bytes or not 0 < len(raw) <= FILE_LIMIT:
            raise CheckError("Invalid previous helper bytes")
        previous[name] = dict(group=group, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())

    # v14 checks all current inputs and exclusions twice. Its mandatory
    # 70057 scene is the sole path which was forbidden by the v13 profile.
    current = snapshot(new_release, V14)
    files = {name: current["files"][name] for name in V13_FILES}
    files.update(previous)
    if sum(item["bytes"] for item in files.values()) > TOTAL_LIMIT:
        raise CheckError("Previous input limit")
    prior = dict(profile=V13, release=old_release, files=files, absent=list(V13_ABSENT))
    if token(prior) != expected_old_sha256:
        raise CheckError("Previous dependency digest mismatch")
    return current


# v14 added duty_finder to the seven bridge modules and startup selector.
# Only the two named static tables may differ, and only by the deltas below.
V14_MIGRATION_FRONT = (*MIGRATION_FRONT, f"{FRONT}/duty_finder.py")
SCH_STARTER = f"{JOBS}/arcanist-starter.json"
TRIAL_MODELS = f"{CLIENT}/bnpc-models-trials.json"
V14_MIGRATION_DATA = (SCH_STARTER, TRIAL_MODELS)
DELTA_LIMIT = 1024 * 1024


def _bound_table(name, record):
    """Bind a bounded second read to the raw bytes authenticated by snapshot()."""
    if (name not in V14_MIGRATION_DATA and name not in V16_MIGRATION_DATA and name not in V17_REVIEWED
            and name not in HANDOFF_TABLES and name not in TIDAL_TABLES and name not in HW_INPUTS
            and name not in CHAPTER_INPUTS and name not in CHAPTER_TRAVEL and name not in MSQ_FRONT_DIGEST
            and name not in AMBIENT_INPUTS):
        raise CheckError("Unlisted review target")
    before = inspect(name)
    try:
        with (ROOT / name).open("rb") as stream:
            opened = os.fstat(stream.fileno())
            check_component(opened, False)
            if not unchanged(before, opened):
                raise CheckError("Changed table during upgrade " + name)
            raw = stream.read(DELTA_LIMIT + 1)
            if (not unchanged(opened, os.fstat(stream.fileno())) or len(raw) != record["bytes"]
                    or hashlib.sha256(raw).hexdigest() != record["sha256"] or not unchanged(before, inspect(name))):
                raise CheckError("Changed table during upgrade " + name)
    except OSError:
        raise CheckError("Unreadable changed table " + name) from None
    return raw


def _check_table_delta(name, original, record):
    """Re-read only a pinned local table and bind it to the completed scan."""
    if (name not in V14_MIGRATION_DATA or record["bytes"] > DELTA_LIMIT
            or type(original) is not bytes or not 0 < len(original) <= DELTA_LIMIT):
        raise CheckError("Invalid changed table")
    raw = _bound_table(name, record)
    try:
        prior = json.loads(original, object_pairs_hook=unique)
        actual = json.loads(raw, object_pairs_hook=unique)
        if name == SCH_STARTER:
            scholar, = [j for j in prior["jobs"] if j["id"] == "SCH"]
            roles = scholar["requiredRoleAbilityIds"]
            if (roles[1:3] != ["sch.physick", "sch.succor"] or "sch.adloquium" in roles
                    or "sch.adloquium" not in scholar["allowedSkillIds"]):
                raise ValueError()
            roles.insert(2, "sch.adloquium")
        else:
            if set(prior["bases"]) != {"1439", "1872", "2987"}:
                raise ValueError()
            prior["bases"]["2989"] = {"modelChara": 418, "scale": 1.0, "modelType": 3}
        if encoded(prior) != encoded(actual):
            raise ValueError()
    except (ValueError, KeyError, TypeError, UnicodeError, RecursionError):
        raise CheckError("Unexpected table delta " + name) from None


def upgrade_from_v14(old_release, expected_old_sha256, new_release, prior_helpers, prior_data):
    """Return a v15 candidate only after authenticating v14 and both table edits."""
    _migration_ids(old_release, expected_old_sha256, new_release)
    if type(prior_helpers) is not dict or type(prior_data) is not dict:
        raise CheckError("Expected previous helper and table bytes")
    prior_helpers = prior_helpers.copy()
    prior_data = prior_data.copy()
    if set(prior_data) != set(V14_MIGRATION_DATA):
        raise CheckError("Expected both previous tables")
    previous = {}
    for inputs, allowed in ((prior_helpers, V14_MIGRATION_FRONT), (prior_data, V14_MIGRATION_DATA)):
        for name, raw in inputs.items():
            if type(name) is not str or name not in allowed:
                raise CheckError("Unexpected previous input")
            group = {MIGRATION_STARTUP: "startup", SCH_STARTER: "jobs", TRIAL_MODELS: "common"}.get(name, "bridge")
            if V14_FILES.get(name) != group or V15_FILES.get(name) != group:
                raise CheckError("Unexpected previous input group")
            limit = DELTA_LIMIT if name in V14_MIGRATION_DATA else FILE_LIMIT
            if type(raw) is not bytes or not 0 < len(raw) <= limit:
                raise CheckError("Invalid previous input bytes")
            previous[name] = dict(group=group, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())

    current = snapshot(new_release, V15)
    files = {name: current["files"][name] for name in V14_FILES}
    files.update(previous)
    if sum(item["bytes"] for item in files.values()) > TOTAL_LIMIT:
        raise CheckError("Previous input limit")
    prior = dict(profile=V14, release=old_release, files=files, absent=list(V14_ABSENT))
    if token(prior) != expected_old_sha256:
        raise CheckError("Previous dependency digest mismatch")
    for name in V14_MIGRATION_DATA:
        _check_table_delta(name, prior_data[name], current["files"][name])
    return current


# The v15 -> v16 route changes bridge code and the opt-in selector only.
# Keep duty_finder, qb_prompt and every v15 data table bound to the old pin.
V15_MIGRATION_FRONT = (
    MIGRATION_STARTUP,
    *(f"{FRONT}/{module}.py" for module in (
        "bridge_front", "content_profiles", "event_flow", "quest_trial", "range_flow", "station_flow",
    )),
)


def upgrade_from_v15(old_release, expected_old_sha256, new_release, prior_helpers):
    """Check the complete v15 predecessor and return an unpinned v16 candidate."""
    _migration_ids(old_release, expected_old_sha256, new_release)
    if type(prior_helpers) is not dict or len(prior_helpers) > len(V15_MIGRATION_FRONT):
        raise CheckError("Expected previous helper bytes")
    previous = {}
    for name, raw in prior_helpers.copy().items():
        if type(name) is not str or name not in V15_MIGRATION_FRONT:
            raise CheckError("Unexpected previous helper")
        group = "startup" if name == MIGRATION_STARTUP else "bridge"
        if V15_FILES.get(name) != group or V16_FILES.get(name) != group:
            raise CheckError("Unexpected previous helper group")
        if type(raw) is not bytes or not 0 < len(raw) <= FILE_LIMIT:
            raise CheckError("Invalid previous helper bytes")
        previous[name] = dict(group=group, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    current = snapshot(new_release, V16)
    files = {name: current["files"][name] for name in V15_FILES}
    files.update(previous)
    if sum(item["bytes"] for item in files.values()) > TOTAL_LIMIT:
        raise CheckError("Previous input limit")
    prior = dict(profile=V15, release=old_release, files=files, absent=list(V15_ABSENT))
    if token(prior) != expected_old_sha256:
        raise CheckError("Previous dependency digest mismatch")
    return current


# Scope is limited to the v16 selectors, bridge changes and reviewed JSON.
# An earlier file's bytes are supplied by the caller, never its location.
V16_MIGRATION_FRONT = (
    MIGRATION_STARTUP,
    *(f"{FRONT}/{module}.py" for module in (
        "bridge_front", "content_profiles", "duty_finder", "event_flow", "msq_runtime", "quest_trial",
    )),
)
V16_MIGRATION_DATA = {
    f"{CLIENT}/quests/trial/66726.json": "escort",
    f"{CLIENT}/quests/trial/scenes/66726.json": "escort",
    MSQ_PACKS: "terrain",
    **{f"{MSQ_BATCH}/{label}.json": "msq-batch" for label in ("index", *(v for v, _ in MSQ_VERSIONS))},
}
# Local reviewed source bytes, CRLF normalized as in the host. These are
# independent of the raw file hashes used to authenticate both snapshots.
V17_REVIEWED = {
    f"{CLIENT}/quests/trial/66726.json": "fcf9ae1d43970e9c3d1c28045ca4079f0e7b0a36df580976d1fa6fa8ad5b1af8",
    f"{CLIENT}/quests/trial/scenes/66726.json": "defb4afd921eb4e27114ebc71fe09b2f8c4f48019af9eef55aa1d0392aded312",
    f"{CLIENT}/bnpc-models-moogle.json": "4e6cc502987261baec6cc010dc192c7d97617d7c4175b15cf154031e1fb5ccd6",
    f"{CLIENT}/duties/result-contracts/66.json": "b6f678513a6a240b7b1e495d66229f0a4f78e62562a143d5822651182b57db14",
    MSQ_PACKS: "66063f20c9da8d1a1c2d9337c2b9ee0e0baaed6ca55137567b6f04a5e8d8b485",
    f"{MSQ_BATCH}/index.json": "42cc858d68d840668301a7b57d2407c704a1b0dd27fba80de93cbb20588d5bfd",
}


def _v17_payload(name, record):
    """Read a review target under the same identity, type and size checks as snapshot()."""
    if name not in V16_MIGRATION_DATA and name not in V17_REVIEWED:
        raise CheckError("Unlisted review target")
    if record["bytes"] > DELTA_LIMIT:
        raise CheckError("Invalid changed table")
    raw = _bound_table(name, record)
    return raw.replace(b"\r\n", b"\n")


def _check_v17_data(current):
    # The reviewed index fixes the six digests, never the filesystem paths.
    for name, digest in V17_REVIEWED.items():
        raw = _v17_payload(name, current["files"][name])
        if hashlib.sha256(raw).hexdigest() != digest:
            raise CheckError("Unexpected v17 source " + name)
        if name == f"{MSQ_BATCH}/index.json":
            try:
                index = json.loads(raw.decode("utf8"), object_pairs_hook=unique)
                if (set(index) != {"schema", "count", "versions"} or index["schema"] != 1
                        or index["count"] != 724 or len(index["versions"]) != len(MSQ_VERSIONS)):
                    raise ValueError()
                for (version, count), row in zip(MSQ_VERSIONS, index["versions"], strict=True):
                    if (set(row) != {"version", "count", "sha256"}
                            or (row["version"], row["count"]) != (version, count)):
                        raise ValueError()
                    segment = f"{MSQ_BATCH}/{version}.json"
                    content = _v17_payload(segment, current["files"][segment])
                    if hashlib.sha256(content).hexdigest() != row["sha256"]:
                        raise ValueError()
            except CheckError:
                raise
            except (ValueError, TypeError, KeyError, RecursionError):
                raise CheckError("Unexpected v17 batch") from None


def upgrade_from_v16(old_release, expected_old_sha256, new_release, prior_helpers, prior_data):
    """Authenticate v16 and the reviewed v17 batch, terrain and trial. Never update a pin."""
    _migration_ids(old_release, expected_old_sha256, new_release)
    if type(prior_helpers) is not dict or type(prior_data) is not dict:
        raise CheckError("Expected previous helper and table bytes")
    previous = {}
    for source, allowed in ((prior_helpers, V16_MIGRATION_FRONT), (prior_data, V16_MIGRATION_DATA)):
        if len(source) > len(allowed):
            raise CheckError("Unexpected previous input count")
        for name, raw in source.copy().items():
            if type(name) is not str or name not in allowed:
                raise CheckError("Unexpected previous input")
            if allowed is V16_MIGRATION_FRONT:
                group = "startup" if name == MIGRATION_STARTUP else "bridge"
                limit = FILE_LIMIT
            else:
                group = V16_MIGRATION_DATA[name]
                limit = DELTA_LIMIT
            if V16_FILES.get(name) != group or V17_FILES.get(name) != group:
                raise CheckError("Unexpected previous input group")
            if type(raw) is not bytes or not 0 < len(raw) <= limit:
                raise CheckError("Invalid previous input bytes")
            previous[name] = dict(group=group, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    current = snapshot(new_release, V17)
    files = {name: current["files"][name] for name in V16_FILES}
    files.update(previous)
    if sum(item["bytes"] for item in files.values()) > TOTAL_LIMIT:
        raise CheckError("Previous input limit")
    prior = dict(profile=V16, release=old_release, files=files, absent=list(V16_ABSENT))
    if token(prior) != expected_old_sha256:
        raise CheckError("Previous dependency digest mismatch")
    _check_v17_data(current)
    return current


# A v17 predecessor may substitute only existing selectors and bridge files.
# arr_events.py and arr_handoff.py are new inputs, never historical overrides.
V17_MIGRATION_FRONT = (
    MIGRATION_STARTUP,
    *(f"{FRONT}/{module}.py" for module in (
        "bridge_front", "content_profiles", "duty_finder", "event_flow",
        "quest_trial", "range_flow", "station_flow",
    )),
)
HANDOFF_DIGEST = "64bccf3cae8c1ccd63782256a1841e5680f9c6875f4454a9d9dd11c2fb2e9f64"
TIDAL_DIGEST = "8fb0e7c7db87cbfe26cdf6559095029d68fca7a2c34b5435af98015c3d0a2fb0"


def _check_v18_data(current):
    # The handoff loader concatenates its 12 pairs in source order. The
    # independent tidal review uses a NUL separator between the six inputs.
    for names, delimiter, expected, group in (
            (HANDOFF_TABLES, b"", HANDOFF_DIGEST, "arr-handoff"),
            (TIDAL_TABLES, b"\0", TIDAL_DIGEST, "tidal")):
        parts = []
        for name in names:
            record = current["files"][name]
            if record["group"] != group or record["bytes"] > 128 * 1024:
                raise CheckError("Unexpected v18 input " + name)
            raw = _bound_table(name, record)
            parts.append(raw.removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n"))
        if hashlib.sha256(delimiter.join(parts)).hexdigest() != expected:
            raise CheckError("Unexpected v18 source " + group)


def review_v17_upgrade(old_release, expected_old_sha256, new_release, prior_helpers):
    """Verify v17 before returning (candidate, diagnostic). No files are published."""
    _migration_ids(old_release, expected_old_sha256, new_release)
    if type(prior_helpers) is not dict or len(prior_helpers) > len(V17_MIGRATION_FRONT):
        raise CheckError("Expected previous helper bytes")
    previous = {}
    for name, raw in prior_helpers.copy().items():
        if type(name) is not str or name not in V17_MIGRATION_FRONT:
            raise CheckError("Unexpected previous helper")
        group = "startup" if name == MIGRATION_STARTUP else "bridge"
        if V17_FILES.get(name) != group or V18_FILES.get(name) != group:
            raise CheckError("Unexpected previous helper group")
        if type(raw) is not bytes or not 0 < len(raw) <= FILE_LIMIT:
            raise CheckError("Invalid previous helper bytes")
        previous[name] = dict(group=group, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())

    current = snapshot(new_release, V18)
    files = {name: current["files"][name] for name in V17_FILES}
    files.update(previous)
    if sum(item["bytes"] for item in files.values()) > TOTAL_LIMIT:
        raise CheckError("Previous input limit")
    prior = dict(profile=V17, release=old_release, files=files, absent=list(V17_ABSENT))
    if token(prior) != expected_old_sha256:
        raise CheckError("Previous dependency digest mismatch")
    _check_v18_data(current)
    # Every diagnostic path is taken from a built-in set. No prior bytes,
    # absolute paths, environment values or user data appear in the report.
    modified = sorted(p for p in V17_FILES if files[p] != current["files"][p])
    report = {
        "from": {"profile": V17, "release": old_release, "sha256": expected_old_sha256,
                 "files": len(V17_FILES), "absent": len(V17_ABSENT)},
        "to": {"profile": V18, "release": new_release, "sha256": token(current),
               "files": len(V18_FILES), "absent": len(ABSENT)},
        "changed": modified,
        "unchanged": len(V17_FILES) - len(modified),
        "added": sorted(V18_FILES.keys() - V17_FILES.keys()),
        "forbidden": sorted(set(ABSENT) - set(V17_ABSENT)),
    }
    return current, report


def upgrade_from_v17(old_release, expected_old_sha256, new_release, prior_helpers):
    """Return the verified, unpinned candidate using the existing migration API."""
    return review_v17_upgrade(old_release, expected_old_sha256, new_release, prior_helpers)[0]


V18_INPUT_CHANGES = (
    *(f"{FRONT}/{name}.py" for name in (
        "bridge_front", "event_flow", "quest_trial", "msq_runtime", "arr_events", "content_profiles")),
    f"{FRONT}/content_profile.ps1",
    *(f"{MSQ_BATCH}/{name}.json" for name in ("index", "3x", "4x", "5x", "6x", "7x")),
)
MSQ_CLIP_INDEX = "cc0afdbe9966439a2245475495945e154ac7b70bf36fe775d4ab97dac73522ff"
MSQ_AREA_INDEX = "a481cac0e0bb34953cd45a5428a535b282d4a9f95e867a7252784d8adf475422"


def upgrade_from_v18(old_release, expected_old_sha256, new_release, previous):
    """Keep every unchanged v18 input bound. Allow only the reviewed scene and bridge changes."""
    _migration_ids(old_release, expected_old_sha256, new_release)
    if type(previous) is not dict or set(previous) != set(V18_INPUT_CHANGES):
        raise CheckError("Unexpected v18 input set")
    current = snapshot(new_release, V19)
    files = {k: current["files"][k] for k in V18_FILES}
    for name in V18_INPUT_CHANGES:
        data = previous[name]
        if type(data) is not bytes or not 0 < len(data) <= FILE_LIMIT:
            raise CheckError("Invalid v18 input")
        files[name] = dict(group=V18_FILES[name], bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    prior = dict(profile=V18, release=old_release, files=files, absent=list(ABSENT))
    if token(prior) != expected_old_sha256:
        raise CheckError("Previous dependency digest mismatch")
    if sum(item["bytes"] for item in files.values()) > TOTAL_LIMIT:
        raise CheckError("Previous input limit")
    return _checked_career_catalog(current)


MSQ_AREA_CHANGES = (f"{FRONT}/msq_runtime.py",) + tuple(
    f"{MSQ_BATCH}/{name}.json" for name in ("index", "3x", "4x", "5x", "6x", "7x"))


def refresh_search_areas(old_release, expected_old_sha256, new_release, previous):
    """The v19 file set is unchanged. Bind all previous bytes and both catalog revisions."""
    _migration_ids(old_release, expected_old_sha256, new_release)
    if type(previous) is not dict or set(previous) != set(MSQ_AREA_CHANGES):
        raise CheckError("Unexpected area refresh set")
    current = snapshot(new_release, V19)
    payload = dict(current["files"])
    for name in MSQ_AREA_CHANGES:
        raw = previous[name]
        if type(raw) is not bytes or not 0 < len(raw) <= FILE_LIMIT:
            raise CheckError("Invalid previous chapter file")
        payload[name] = dict(group=FILES[name], bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    prior = dict(profile=V19, release=old_release, files=payload, absent=list(ABSENT))
    if token(prior) != expected_old_sha256 or sum(v["bytes"] for v in payload.values()) > TOTAL_LIMIT:
        raise CheckError("Unverified chapter inputs")
    runtime = f"{FRONT}/msq_runtime.py"
    old = previous[runtime].replace(b"\r\n", b"\n")
    index = f"{MSQ_BATCH}/index.json"
    if (hashlib.sha256(previous[index].replace(b"\r\n", b"\n")).hexdigest() != MSQ_CLIP_INDEX
            or old.count(MSQ_CLIP_INDEX.encode()) != 1
            or old.replace(MSQ_CLIP_INDEX.encode(), MSQ_AREA_INDEX.encode()) !=
               _bound_table(runtime, current["files"][runtime]).replace(b"\r\n", b"\n")):
        raise CheckError("Unexpected change outside the chapter index")
    return _checked_career_catalog(current)


MSQ_PREVIOUS_INDEX = "4ae171cf467c9bd03cf49b41ff3cdbb62bcb17aeb55a40e2ca84efa1a65291db"
MSQ_CURRENT_INDEX = "b02d764bae271ef745d8b51227e860e9d1e8a3892c629a72d5ae615cdbc32a5f"
CHAPTER_INPUTS = {
    f"{INTEGRATION}/terrain-runtime/packs.json": "934c88439e996a4eaf73b888d2c4be5115234285ff77d17f54896df7739878ed",
    f"{FRONT}/msq_runtime.py": "4174d0e30acfdfc9bce50253396f4eed035dc91326a953999d1c00b39db88e4b",
    f"{FRONT}/event_flow.py": "16227d7f53eedb0d676e0ac0b5b0ceaf7c538258ffd1d8349e8565476251f4bb",
    f"{FRONT}/bridge_front.py": "a1d651fab943ce029d9880790857d8c3540c7d45c440e5a7489715d55dfe16c7",
    f"{FRONT}/station_flow.py": "432555af29bab0f3e934008cb3db989cafa166046ead7be271c540a40f9fe1e0",
    f"{FRONT}/e27_teleport_wire.py": "7f71e98f826ac48fd3c8981fac989df3a10716ac7b0d5dfabb44ba8f5c1c501a",
}
V19_INPUT_CHANGES = tuple(CHAPTER_INPUTS) + MSQ_AREA_CHANGES[1:]


def upgrade_from_v19(old_release, expected_old_sha256, new_release, previous):
    """Only six travel inputs are new. Reconstruct every prior byte from the old pin."""
    _migration_ids(old_release, expected_old_sha256, new_release)
    if type(previous) is not dict or set(previous) != set(V19_INPUT_CHANGES):
        raise CheckError("Unexpected v19 input set")
    current = snapshot(new_release, V20)
    prior = {k: current["files"][k] for k in V19_FILES}
    for name in V19_INPUT_CHANGES:
        raw = previous[name]
        if type(raw) is not bytes or not 0 < len(raw) <= FILE_LIMIT:
            raise CheckError("Invalid old chapter data")
        prior[name] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), group=V19_FILES[name])
    original = dict(profile=V19, release=old_release, files=prior, absent=list(absent(V19)))
    if token(original) != expected_old_sha256 or sum(r["bytes"] for r in prior.values()) > TOTAL_LIMIT:
        raise CheckError("Unverified v19 inputs")
    for name, expected in ((f"{MSQ_BATCH}/index.json", MSQ_AREA_INDEX),
                           (f"{INTEGRATION}/terrain-runtime/packs.json", "8cc06ffb87d7f9ea52768aaf4577ca03beffe990a5de565f179bc4d0018c4a9d")):
        if hashlib.sha256(previous[name].replace(b"\r\n", b"\n")).hexdigest() != expected:
            raise CheckError("Unexpected prior chapter version " + name)
    for name, expected in {**CHAPTER_TRAVEL, **CHAPTER_INPUTS}.items():
        payload = _bound_table(name, current["files"][name]).replace(b"\r\n", b"\n")
        if hashlib.sha256(payload).hexdigest() != expected:
            raise CheckError("Unexpected chapter source " + name)
    return _checked_career_catalog(current, MSQ_CURRENT_INDEX)


# No new dependency profile is needed when the set of files is unchanged.
# Reconstruct the old digest from actual prior bytes. This also authenticates
# every shared file we did not edit, including terrain and the other helpers.
FIELD_LOOKUP = f"{FRONT}/field_model_lookup.py"
V20_LOOKUP_DIGEST = "cec46305fc1ef410f5a91358328da4a6765e9327788e4432998626e548e8834e"
MSQ_REFRESH = (FIELD_LOOKUP, f"{FRONT}/event_flow.py", f"{FRONT}/bridge_front.py", f"{MSQ_BATCH}/2x.json",
               f"{CLIENT}/ambient-expansion.json", *MSQ_AREA_CHANGES)
MSQ_FRONT_DIGEST = {name: CHAPTER_INPUTS[name] for name in MSQ_REFRESH if name in CHAPTER_INPUTS}
MSQ_FRONT_DIGEST[FIELD_LOOKUP] = "45e26201c4f15cef89ac920049a57823ca3e657f7431ab320fca5b3c63c9ed7e"
AMBIENT_DIGEST = "a8b2961eb23e6b63c2cd759887503ab92d29782bbddb975e7a2797a1e3fb6ae0"


def upgrade_from_v20(old_release, expected_old_sha256, new_release, previous):
    """Rebuild the exact v20 pin. Only the field lookup changed among its 1,367 files."""
    _migration_ids(old_release, expected_old_sha256, new_release)
    if type(previous) is not dict or set(previous) != {FIELD_LOOKUP}:
        raise CheckError("Unexpected v20 input set")
    raw = previous[FIELD_LOOKUP]
    if type(raw) is not bytes or not 0 < len(raw) <= DELTA_LIMIT:
        raise CheckError("Invalid previous field lookup")
    current = snapshot(new_release)
    files = {name: current["files"][name] for name in V20_FILES}
    files[FIELD_LOOKUP] = dict(group=V20_FILES[FIELD_LOOKUP], bytes=len(raw),
                               sha256=hashlib.sha256(raw).hexdigest())
    original = dict(profile=V20, release=old_release, files=files, absent=list(absent(V20)))
    if token(original) != expected_old_sha256 or sum(r["bytes"] for r in files.values()) > TOTAL_LIMIT:
        raise CheckError("Unverified v20 inputs")
    if hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != V20_LOOKUP_DIGEST:
        raise CheckError("Unexpected previous field lookup")
    return _checked_v21_catalog(current)


# Only the reviewed item and cosmetic catalog transition can
# update the chapter profile. The prior snapshot authenticates every other
# byte. No copy of the 32k-row table or save data is needed.
_QUEST_GEAR_TRANSITION = {
    f"{CLIENT}/items/items.json": (
        (7929655, "fc4eeacf0fa18b74bbec38d417caaeb226c0e0cf186b1a0e4e6dcb6d9f9f7ca8"),
        (7938367, "2db56fa00f8abafecec5297057b39228594037cf97db1db62099cdd99d32a9d9")),
    f"{CLIENT}/e27-sys-glamour/glamour-items.json": (
        (31697, "1b7fb95736de03e1d0bcab9bb1cf808cb9a1870ab54023d5be06ed4d90330252"),
        (31793, "e52c46480d9090c844abcfb6e7935f2f74db121780617511d9df25cca5c80c8d")),
}


def refresh_chapters(old_release, expected_old_sha256, new_release, previous, *, reward_gear=False):
    """Verify a catalog-only revision or a reviewed change to its shared event handlers."""
    _migration_ids(old_release, expected_old_sha256, new_release)
    if type(previous) is not dict or set(previous) != set(MSQ_REFRESH):
        raise CheckError("Unexpected chapter update set")
    current = snapshot(new_release)
    files = dict(current["files"])
    if reward_gear:
        for key, (before, after) in _QUEST_GEAR_TRANSITION.items():
            row = files[key]
            if reward_gear is not True or (row["bytes"], row["sha256"]) != after:
                raise CheckError("Unexpected quest gear catalog")
            files[key] = dict(group=FILES[key], bytes=before[0], sha256=before[1])
    for name, raw in previous.items():
        if type(raw) is not bytes or not 0 < len(raw) <= FILE_LIMIT:
            raise CheckError("Invalid previous chapter input")
        files[name] = dict(group=FILES[name], bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    prior = dict(current, release=old_release, files=files)
    if token(prior) != expected_old_sha256 or sum(r["bytes"] for r in files.values()) > TOTAL_LIMIT:
        raise CheckError("Unverified chapter inputs")
    old = previous[f"{MSQ_BATCH}/index.json"].replace(b"\r\n", b"\n")
    if hashlib.sha256(old).hexdigest() != MSQ_PREVIOUS_INDEX:
        raise CheckError("Unexpected previous chapter index")
    return _checked_v21_catalog(current)


def _checked_v21_catalog(current):
    for name, expected in MSQ_FRONT_DIGEST.items():
        payload = _bound_table(name, current["files"][name]).replace(b"\r\n", b"\n")
        if hashlib.sha256(payload).hexdigest() != expected:
            raise CheckError("Unexpected chapter source " + name)
    # Sign each path together with its LF-normalized digest. snapshot and
    # the reconstructed predecessor still authenticate the exact on-disk bytes.
    digests = {}
    for name in AMBIENT_INPUTS:
        payload = _bound_table(name, current["files"][name]).replace(b"\r\n", b"\n")
        digests[name] = hashlib.sha256(payload).hexdigest()
    if token(digests) != AMBIENT_DIGEST:
        raise CheckError("Unexpected ambient expansion data")
    return _checked_career_catalog(current, MSQ_CURRENT_INDEX)


def _checked_career_catalog(current, expected_index=MSQ_AREA_INDEX):
    _check_v18_data(current)
    parts = [_bound_table(k, current["files"][k]).replace(b"\r\n", b"\n") for k in HW_INPUTS]
    if hashlib.sha256(b"\0".join(parts)).hexdigest() != HW_INPUTS_DIGEST:
        raise CheckError("Unexpected HW input")
    name = f"{MSQ_BATCH}/index.json"
    index = _v17_payload(name, current["files"][name])
    if hashlib.sha256(index).hexdigest() != expected_index:
        raise CheckError("Unexpected chapter index")
    for expected, row in zip(MSQ_VERSIONS, json.loads(index)["versions"], strict=True):
        name = f"{MSQ_BATCH}/{expected[0]}.json"
        data = _v17_payload(name, current["files"][name])
        if (row["version"], row["count"]) != expected or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise CheckError("Unexpected chapter volume " + name)
    return current


def unique(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise CheckError("Duplicate index key")
    return record


def read_reference(source, release, expected, profile=PROFILE):
    selected = selection(profile)
    raw = source.read(INDEX_LIMIT + 1)
    if len(raw) > INDEX_LIMIT:
        raise CheckError("Index too large")
    try:
        index = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError, UnicodeError):
        raise CheckError("Invalid reference index") from None
    if (not isinstance(index, dict) or set(index) != {"profile", "release", "files", "absent"}
            or index["profile"] != profile or index["release"] != release or index["absent"] != list(absent(profile))
            or not isinstance(index["files"], dict) or set(index["files"]) != set(selected)):
        raise CheckError("Unexpected profile, release or input set")
    for name, group in selected.items():
        entry = index["files"][name]
        if (not isinstance(entry, dict) or set(entry) != {"group", "bytes", "sha256"}
                or entry["group"] != group or type(entry["bytes"]) is not int
                or not 0 < entry["bytes"] <= FILE_LIMIT or not isinstance(entry["sha256"], str)
                or not re.fullmatch("[a-f0-9]{64}", entry["sha256"])):
            raise CheckError("Invalid reference metadata for " + name)
    if token(index) != expected:
        raise CheckError("Reference digest mismatch")
    return index


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--profile", choices=PROFILES, default=PROFILE,
                        help="use a legacy profile only to recheck a previous index")
    parser.add_argument("--release", help="bind a v2 ID as a label, without accessing that release")
    parser.add_argument("--index", action="store_true", help="write the exact external index to stdout")
    parser.add_argument("--expect", help="require a pinned SHA-256 of the canonical index")
    parser.add_argument("--compare", action="store_true", help="also read the pinned index on stdin and list changes")
    args = parser.parse_args(argv)
    try:
        validate_release(args.release)
        if args.compare and not args.expect:
            raise CheckError("--compare requires --expect")
        if args.expect is not None and not re.fullmatch("[a-f0-9]{64}", args.expect):
            raise CheckError("Invalid expected digest")
        old = read_reference(sys.stdin.buffer, args.release, args.expect, args.profile) if args.compare else None
        current = snapshot(args.release, args.profile)
        digest = token(current)
        if args.expect and digest != args.expect:
            if old:
                for name in current["files"]:
                    if old["files"][name] != current["files"][name]:
                        print("Changed", name, file=sys.stderr)
            raise CheckError("External input digest mismatch")
        if args.index:
            print(encoded(current))
        else:
            print("MATCH" if args.expect else "SNAPSHOT", args.profile, args.release or "unbound",
                  len(current["files"]), "files", sum(item["bytes"] for item in current["files"].values()),
                  "bytes", len(current["absent"]), "absent", digest)
        return 0
    except CheckError as error:
        print("FAIL", error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
