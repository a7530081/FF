# READY: blk-npcs-ew

Verdict: data READY to apply (engineering data, nothing seen in the client). `git apply --check work/e27/lanes/blk-npcs-ew/blk-npcs-ew.patch` passes on the current main tree (new files only:
65 x data/original-client/npcs/<T>.json, data/original-client/travel/zone-lines-ew.json, data/original-client/travel/aetherytes-ew.json). Checker: `check_blk_npcs_ew.py --root <applied tree> --selftest` (0 errors, 14/14 planted mistakes caught).

Unblocks: the "territory-not-served" blocker (quest NPC / EObj / PopRange data of the territory) of the x-ew-1..4 slices for all 65 listed territories (e.g. 957 958 962 963 959 819 961 956 987 844 1024 ... the 曉月 fields, towns and quest areas). Layout data was present in the completed indices for all 47 layout folders (none missing).

Not unblocked / still needed by the integrator:
- Consumers: `bridge_front.py _events_build` opens the exact id, so no wiring is needed for NPC data; the two travel supplements are NOT read by anything yet (zone-lines.json/aetherytes.json are untouched) and need a loader or a merge.
- data/territories/served-index.json (authority "serves") is not changed; scene dispatch, capabilities, duty/QB data remain the x-ew blockers.
- Conflict to decide: work/lane-world-data/out/npcs (819, 962, 628, 971, 1185 level-only) vs these full files for 819 and 962; use these.
- Open: layerSets meaning, event-copy territories (1011 1014 1120 1027 1030 ...) hold 0-1 attributable NPCs, reachability not computed, 26 ids have no NPC entries by nature (duty arenas). Details in STATUS.md section 4-5.
