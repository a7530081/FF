"""Opt-in ARR continuation. Resolve and validate the same overlay for both processes.

The exported list stops *before* 66347. Never supply quest history, actor state,
levels, movement, items, battle results or an override of an unsupported capability.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
FRONT = ROOT / "work/original-client-run"
if str(FRONT) not in sys.path:
    sys.path.insert(0, str(FRONT))
import arr_profile
import local_services

SELECTOR = arr_profile.SELECTOR
IDS = "OF_QUEST_TRIAL"
CITIES = ("uldah", "gridania", "limsa")
# Each row extends the previous row. The second column is the last MSQ row
# on that path, not a quest that can be awarded by choosing this profile.
# Company alternatives are all loaded; only one branch can be taken.
STEPS = (
    ("camp", (65808,), (66154, 66156, 66157, 66158, 66110),
     "QUEST_EVENT_ENEMIES QUEST_REPORT_TRADE QUEST_ALLOW_HANDOVER QUEST_TRADE_MULTI QUEST_VARS "
     "QUEST_EOBJ QUEST_EOBJ_SPAWN QUEST_VARS_SEED QUEST_RANGE QUEST_RANGE_FALLBACK ROOM_WARP QUEST_EXCHANGE"),
    ("ifrit", (65879,), (65879,), "QB45"),
    ("companies", (66219, 66220, 66221), (66047, 66216, 66217, 66218), "QB46 QB47 QB48 E27_GC"),
    ("sylph", (69393,), (66246, 66251), "MILKROOT CONTACT QUEST_EMOTE"),
    ("sylph-rescue", (66261,), (69394, 66255, 66260), "MUSHROOMS SUPPLY QB57 QB57_NAMES=candidate"),
    ("wine", (66273,), (), "TAVERN KEEPSAKE WINE"),
    ("toto", (66279,), (66274, 69398, 66050), "SURVEY QB13 DUTY_TOTO_TRIAL"),
    ("wilred", (66319,), (66280, 66282, 66292, 66311, 66314, 66318),
     "SYLPH_LETTER BEACON AMBUSH QB58 QB58_NAMES=candidate"),
    ("manor", (66052,), (69399, 66322, 66323, 66335, 66336, 66337), "FLOATING DUTY_MANOR_TRIAL"),
    ("coast", (66346,), (66345, 66346), ""),
)
PROFILES = tuple(f"{city}-{step}" for city in CITIES for step, *_ in STEPS)
CORE = tuple(f"{city}-coast" for city in CITIES)
_DUTIES = ((65879, 56, 1045), (66050, 1, 1039), (66337, 6, 1040))
_SCENE_FALLBACK = {66336, 66345, 66346}
_BATTLES = ((65879, 45), (66216, 46), (66217, 48), (66218, 47), (66260, 57), (69398, 13), (66318, 58))
# Definitions, scenes and encounters are separate inputs. The source for one
# must not be inferred from either of the others.
_CITY_DEFAULTS = {
    "uldah": (66130, 66104, 66105, 66106, 66131, 66086, 65839, 69388, 66159, 65864, 65865,
              65866, 65868, 65869, 65870, 66164, 66177, 66209),
    "gridania": (65575, 65621, 65659, 65660, 65564, 65737, 69390, 65712, 65912, 65916, 65920,
                 65982, 65984, 66210),
    "limsa": (65644, 65998, 65999, 66079, 66001, 66004, 65933, 65942, 65948, 66225, 66226, 66210),
}
_DEFAULTS = {
    "camp": (66212, 66214, 66045, 66046, 66155, 65808),
    "companies": (66219, 66220, 66221),
    "sylph": (66049, 69392, 66245, 69393),
    "sylph-rescue": (66261,),
    "wine": (69395, 69396, 69397, 66273),
    "toto": (66279,),
    "wilred": (66283, 66284, 66293, 66297, 66298, 66299, 66301, 66310, 66312, 66313, 66319),
    "manor": (69400, 66052),
}
_SPECIAL = {
    65645: "quests/e27-gap-data-2/65645.json", 65665: "quests/e27-gap-order-4/65665.json",
    65697: "quest-battles/instance-qb14.json", 65917: "quests/e27-gap-cap-2/65917.json",
    65923: "quests/e27-gap-cap-3/65923.json", 65951: "quests/trial/ship-parts/65951.json",
    65981: "quest-battles/instance-qb11.json", 65983: "quest-battles/instance-qb12.json",
}
_CITY_ORDINARY = {65645, 65917, 65923, 65981, 65983, 66207, 66003, 69391, 65938, 65913,
                  65915, 69389, 65951, 65949, 65872, 65985, 66088}
_CITY_BATTLES = {"uldah": (38, 39), "gridania": (11, 12, 14), "limsa": (24, 35, 36)}


def _flags(spec):
    result = {}
    for option in spec.split():
        key, _, value = option.partition("=")
        result["OF_" + key] = value or "1"
    return result


def _template(name):
    if name not in PROFILES:
        raise ValueError("Unknown continuation profile")
    city, step = name.split("-", 1)
    copper = arr_profile.resolve({SELECTOR: city + "-copperbell"})
    target = dict(copper, OF_QUEST_LOCK_INTERIM="0")
    target[SELECTOR] = name
    if city == "limsa":
        # Match the reviewed three-item hand-in instead of the old two-count row.
        target["OF_LIMSA_TOOLS"] = "1"
    for stage, _, ids, flags in STEPS:
        target.update(_flags(flags))
        if ids:
            target[IDS] += "," + ",".join(map(str, ids))
        if stage == step:
            return copper, target
    raise ValueError("Missing stage")


# Match additional scalar switches outside the ARR namespace. An explicitly
# selected local service profile retains its own complete whitelist.
_EXTRAS = set().union(*(_flags(flags) for *_, flags in STEPS)) | {
    "OF_NO_TRAVEL", "OF_WORKSHOP_TRIAL", "OF_SPARK_REPORT", "OF_LIMSA_TOOLS",
    "OF_JOB_EVENT_TRIAL", "OF_EXPANSION_QUEST_TRIAL", "OF_UNLOCK_ROUTE_TRIAL", "OF_DOH_HANDIN",
}


def _options(env):
    scoped = arr_profile._options(env)
    options = {}
    for key in env:
        k = key.upper()
        if k not in scoped and k not in _EXTRAS and k not in local_services.SYSTEMS and k != local_services.SELECTOR:
            continue
        if k in options:
            raise ValueError("Duplicate continuation option " + k)
        options[k] = env[key]
    return options


def _check(env, applied, expected_profile=None):
    opts = _options(env)
    name = opts.get(SELECTOR, "")
    if expected_profile is not None and name != expected_profile:
        raise ValueError("Continuation profile changed")
    if not name:
        return {}, {}
    copper, target = _template(name)
    services = local_services.resolve(opts)
    if not applied and opts.get(IDS):
        raise ValueError("Do not combine a continuation with manual trial IDs")
    for key, value in opts.items():
        if key == local_services.SELECTOR or value == "":
            continue
        if key in ("OF_ARR_LIVE_ULDAH", "OF_NO_QUESTS", "OF_NO_TRAVEL") and value == "0":
            continue
        if key in target:
            if value == target[key]:
                continue
        elif key in services and value == services[key]:
            continue
        elif key in local_services.SYSTEMS and key not in _EXTRAS and not key.startswith("OF_DUTY"):
            continue
        raise ValueError("Conflicting continuation option " + key)
    if applied:
        for key, value in {**services, **target}.items():
            if opts.get(key) != value:
                raise ValueError("Required continuation option missing " + key)
    return copper, target


def resolve(env):
    """Return only the requested overlay. Does not touch the caller or os.environ."""
    return _check(env, False)[1]


def dependencies(name):
    _, target = _template(name)
    chosen = set(map(int, target[IDS].split(",")))
    city, stage = name.split("-", 1)
    defaults = set(_CITY_DEFAULTS[city])
    for step, *_ in STEPS:
        defaults.update(_DEFAULTS.get(step, ()))
        if step == stage:
            break
    required = {"quests/range-triggers.json", "quests/intro-tour.json", "quests/scene-flags.json",
                "quests/quest-exp.json", "quests/quest-vars.json", "quests/trade-multi.json",
                "quests/station-trial.json", "quests/trial/scenes/65808.json", "quests/playable.json",
                "quest-battles/instance-bindings.json"}
    absent = set()
    for qid in chosen | defaults:
        required.add(f"quests/scenes/{qid}.json")
    for qid in chosen:
        required.add(_SPECIAL.get(qid, f"quests/trial/{qid}.json"))
        if qid in (65665, 65697):
            required.add(f"quests/e27-gap-order-4/scenes/{qid}.json")
        elif qid in _SCENE_FALLBACK or qid in _CITY_ORDINARY:
            absent.add(f"quests/trial/scenes/{qid}.json")
        else:
            required.add(f"quests/trial/scenes/{qid}.json")
    for qb in (*_CITY_BATTLES[city], 44):
        required.add(f"quest-battles/instance-qb{qb}.json")
    for qid, qb in _BATTLES:
        if qid in chosen:
            required.add(f"quest-battles/instance-qb{qb}.json")
    for qid, cfc, zone in _DUTIES:
        if qid in chosen:
            required.update((f"duties/cfc-{cfc}.json", f"spawns/encounters/{zone}.json"))
            absent.add(f"spawns/{zone}.json")
    return tuple(sorted(required)), tuple(sorted(absent))


def validate(env, *, expected_profile=None, exists=None):
    """Validate an already merged profile, with optional paths relative to data/original-client."""
    copper, target = _check(env, True, expected_profile)
    if not target:
        return
    arr_profile.validate(copper, expected_profile=copper[SELECTOR], exists=exists)
    if exists is not None:
        required, absent = dependencies(target[SELECTOR])
        for key in required:
            if not exists(key):
                raise ValueError("Missing continuation dependency " + key)
        for key in absent:
            if exists(key):
                raise ValueError("Unexpected continuation override " + key)


def main():
    import os
    parser = argparse.ArgumentParser(description="Preview a continuation; does not run a game or host.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", action="store_true")
    group.add_argument("--profile", choices=PROFILES)
    args = parser.parse_args()
    if args.list:
        print(json.dumps(PROFILES))
        return
    env = _options(os.environ)
    if env.get(SELECTOR) not in (None, "", args.profile):
        parser.error("Another profile is already selected")
    env[SELECTOR] = args.profile
    try:
        overlay = resolve(env)
        merged = {**env, **overlay, **local_services.resolve(env)}
        validate(merged, expected_profile=args.profile, exists=lambda p: (ROOT / "data/original-client" / p).is_file())
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(overlay, sort_keys=True))


if __name__ == "__main__":
    main()
