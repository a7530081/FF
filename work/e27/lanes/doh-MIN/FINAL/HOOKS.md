# HOOKS doh-MIN (integrator)
1. `git apply work/e27/lanes/doh-MIN/FINAL/doh-MIN.patch` (17 new files).
2. Optional registration of 65728 and 66133 only (the `servable` list of register.json, re-derivable with `check_doh_min.py`): they are in the e25d definition shape with `sceneMapFile: null`; produce `data/original-client/quests/scenes/65728.json` and `66133.json` (scene_mapper cannot see crafter/gatherer quests: records.json has none; follow doh-WVR's `scenes/65725.json` / `66070.json` as the pattern) and merge through work/e24/quest-tools/merge_install.py.
3. Class model (shared with adapt-crafting-gathering A1/A2): `ClassJobIds["MIN"] = 16`, `CategoryJobs["採掘師"] = ["MIN"]`.
4. After any change to ClientQuests.cs FrontServedCapabilities or event_flow.py SUPPORTED_CAPABILITIES the checker's `servedCapabilities` check fails on purpose: regenerate the register.
