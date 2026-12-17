"""Opt-in ARR offer presets shared with the offline city probe.

No startup, environment mutation or file access at import time. The caller passes
the same validated settings to both children before either one reads its flags.
"""
SELECTOR = "OF_ARR_PROFILE"
_IDS = "OF_QUEST_TRIAL"
_ORIGINS = ("uldah-envoy", "gridania-forest", "limsa-envoy")
# (suffix, trial quest, CFC, territory) in progression order.
_DUTIES = (("sastasha", 65781, 4, 1036), ("tamtara", 66213, 2, 1037), ("copperbell", 66196, 3, 1038))
PROFILES = tuple(name for origin in _ORIGINS
                 for name in (origin, *(origin.split("-")[0] + "-" + d[0] for d in _DUTIES)))

# The relevant Play-Trial defaults. The existing probe checks these against the launcher.
_COMMON = dict(OF_OPENING="1", OF_SCENES_NEW="1", OF_QUEST_INTRO="1",
               OF_QUEST_CUTSCENE_FLAGS="0", OF_QUEST_SCENE_FLAGS="1",
               OF_QUEST_VARS="1", OF_QUEST_ALLOW_HANDOVER="1", OF_QB_PROMPT="1",
               OF_QUEST_BATTLE="instance", OF_DUTY="1", OF_DUTY_WIRE="spawnid,acs-late")


def offer_presets():
    """Fresh probe settings. Intermediate checkpoints are private to the offer test."""
    configs = {"default": {}}

    def add(name, source, *ids, **flags):
        row = dict(configs[source], **flags)
        if ids:
            prior = row.get(_IDS)
            row[_IDS] = ",".join(([prior] if prior else []) + list(map(str, ids)))
        configs[name] = row

    add("uldah", "default", 66207, OF_QUEST_TRADE_MULTI="1", OF_QUEST_REPORT_TRADE="1")
    add("uldah-ore", "uldah", 65843, OF_SCENES_NEW="1", OF_QUEST_VARS="1",
        OF_QUEST_EOBJ="1", OF_QUEST_EOBJ_SPAWN="1", OF_QUEST_EVENT_ENEMIES="1")
    add("uldah-cookie", "uldah-ore", 65856, OF_QB18_TRIAL="1",
        OF_QUEST_VARS_SEED="1", OF_QUEST_ALLOW_HANDOVER="1")
    add("uldah-stone", "uldah-cookie", 66039)
    add("uldah-baron", "uldah-stone", 69389)
    add("uldah-captain", "uldah-baron", 65872, OF_QB39="1")
    add("uldah-envoy", "uldah-captain", 66087, 66088, 66064, OF_QB38="1", OF_ROOM_WARP="1")

    add("gridania-forest", "default", 65981, 65711, 69391, 65665, 65913, 65915,
        65917, 65923, 65697, 65983, 65985, 66043, OF_QB12="1", OF_ROOM_WARP="1",
        OF_QB14="1", OF_QUEST_EVENT_ENEMIES="1", OF_QB11="1", OF_QUEST_EOBJ="1",
        OF_QUEST_EOBJ_SPAWN="1", OF_QUEST_REPORT_TRADE="1")

    add("limsa", "default", 65643, OF_QB35="1", OF_QUEST_EOBJ="1")
    # Deliberately request these in reverse order in the separate ACN dependency probe.
    add("limsa-acn", "limsa", OF_QUEST_TRIAL="65645,65643")
    add("limsa-rescue", "limsa", 65645, 66002, 66003, OF_QUEST_EMOTE="1",
        OF_QUEST_EOBJ_SPAWN="1", OF_QUEST_ALLOW_HANDOVER="1", OF_QUEST_REPORT_TRADE="1",
        OF_QUEST_VARS="1", OF_SCENES_NEW="1")
    add("limsa-qb29", "limsa-rescue", 66005, 65938, OF_QUEST_BATTLE="instance",
        OF_DUTY="1", OF_QB_PROMPT="1", OF_QUEST_EVENT_ENEMIES="1")
    add("limsa-light", "limsa-qb29", 65939, 65951, 65949)
    add("limsa-ship", "limsa-light", OF_QUEST_SHIP_PARTS="1")
    add("limsa-qb24", "limsa-ship", 65950, OF_QB24="1")
    add("limsa-qb36", "limsa-qb24", 66080, OF_QB36="1")
    add("limsa-dinner", "limsa-qb36", 66081, OF_ROOM_WARP="1")
    add("limsa-envoy", "limsa-dinner", 66082)

    for origin in _ORIGINS:
        city = origin.split("-")[0]
        previous = origin
        for suffix, qid, _, _ in _DUTIES:
            name = city + "-" + suffix
            flags = {"OF_QB44": "1"} if suffix == "copperbell" else {}
            add(name, previous, qid, OF_DUTY="1", OF_DUTY_COMBAT="1", **flags)
            previous = name
    return configs


# Restrict only the relevant namespaces. Never copy or emit unrelated environment values.
_SCOPED = ("OF_ARR_", "OF_QUEST_", "OF_QB", "OF_DUTY", "OF_TEST_", "OF_SELFTEST_")
_OTHER = {"OF_NO_QUESTS", "OF_SCENES_NEW", "OF_OPENING", "OF_TRIAL_SCENE_FLAGS",
          "OF_PREGRANT", "OF_INV_TEST_KIT", "OF_OPENING_TESTAID_EXIT", "OF_ROOM_WARP",
          "OF_SCENE_PROBE"}


def _options(env):
    values = {}
    for key in env:
        k = key.upper()
        if k.startswith(_SCOPED) or k in _OTHER:
            if k in values:
                raise ValueError("Duplicate ARR option: " + k)
            values[k] = env[key]
    return values


def _checked(env, *, applied, expected_profile=None):
    opts = _options(env)
    name = opts.get(SELECTOR, "")
    if expected_profile is not None and name != expected_profile:
        raise ValueError("ARR profile changed before startup")
    if name == "":
        return {}
    if name not in PROFILES:
        raise ValueError("Unknown ARR profile. Use --list for supported names.")
    target = {SELECTOR: name, **_COMMON, **offer_presets()[name]}
    # When both profiles are present, check explicit service switches against
    # their own complete whitelist. Never allow a service to override a city.
    services = {}
    if env.get("OF_LOCAL_SERVICES"):
        import local_services
        services = local_services.resolve(env)
        if applied and any(env.get(k) != v for k, v in services.items()):
            raise ValueError("Incomplete local service profile")
    if not applied and opts.get(_IDS):
        raise ValueError("Do not combine OF_QUEST_TRIAL with an ARR profile")
    for key, value in opts.items():
        if value == "" or (key in ("OF_ARR_LIVE_ULDAH", "OF_NO_QUESTS") and value == "0"):
            continue
        if key not in target and value == services.get(key) and key in services:
            continue
        if key not in target or value != target[key]:
            raise ValueError("Conflicting ARR option: " + key)
    if applied:
        for key, value in target.items():
            if opts.get(key) != value:
                raise ValueError("Required ARR option missing: " + key)
    return target


def resolve(env):
    """Return only the selected overlay, or {} when disabled. Never update env."""
    return _checked(env, applied=False)


def validate(env, *, expected_profile=None, exists=None):
    """Validate a merged environment. Optional exists(path) is relative to data/original-client."""
    target = _checked(env, applied=True, expected_profile=expected_profile)
    if not target or exists is None:
        return
    ids = set(map(int, target[_IDS].split(",")))
    for _, qid, cfc, territory in _DUTIES:
        if qid not in ids:
            continue
        for path in (f"quests/trial/{qid}.json", f"quests/trial/scenes/{qid}.json",
                     f"duties/cfc-{cfc}.json", f"spawns/encounters/{territory}.json"):
            if not exists(path):
                raise ValueError("Missing ARR dependency: " + path)
        if exists(f"spawns/{territory}.json"):
            raise ValueError(f"Ambiguous ARR encounter source for territory {territory}")


def main():
    import argparse
    import json
    import os
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Preview an ARR preset without launching anything.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--list", action="store_true", help="List the supported profile names")
    group.add_argument("--profile", choices=PROFILES, help="Preview one preset, overriding the selector only")
    args = parser.parse_args()
    if args.list:
        print(json.dumps(PROFILES))
        return
    try:
        env = _options(os.environ)
        if args.profile:
            env[SELECTOR] = args.profile
        patch = resolve(env)
        data = Path(__file__).resolve().parents[2] / "data" / "original-client"
        validate({**env, **patch}, exists=lambda relative: (data / relative).is_file())
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(patch, sort_keys=True))


if __name__ == "__main__":
    main()
