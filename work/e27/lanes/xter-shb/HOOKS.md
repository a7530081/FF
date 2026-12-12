# xter-shb HOOKS (one line each; the patch only adds files, nothing existing is edited)

Python = `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`. Run from the repo root.

1. Apply (13 new files, LF, `git apply --check` passes at HEAD 4c2b736e, no path overlap with any other lane patch under work/e27/lanes as of 2026-12-13):
   `git apply work/e27/lanes/xter-shb/xter-shb.patch`
2. Travel merge (needs the blk-npcs-shb travel supplements `zone-lines-shb.json`, `aetherytes-shb.json` in `data/original-client/travel/`, i.e. `blk-npcs-shb.patch` or its no-overlap variant applied first; takes every `zone-lines-*.json` / `aetherytes-*.json` / `territories-*.json` next to the base files, base wins, idempotent; also copies the teleport-fee inputs into `aetherytes.json teleportCost.inputsPerTerritory`):
   `$PY tools/e27/xter_shb/merge_travel_xter_shb.py`
   Why: `ClientTravel.Load` (src/Reimagined.Runs/ClientTravel.cs:50, 64, 74) reads only the three base file names; the host builds the catalog at src/Reimagined.OriginalFront/Program.cs:233-235.
   If xter-sb / xter-hw / xter-ew also stage `territories-<tag>.json`, run the same line once after all of them; a key that differs between two supplements stops the run (read the message).
3. Spawn datasets need NO code change: `data/original-client/spawns/<id>.json` is picked for any served field map (Program.cs:286-290). They load only after the pack is baked (item 5) because `ReadDatasetSpawns` calls `Stand(map.Collision, ...)` (FieldWorld.OriginalSpawns.cs:72, `Stand` per point).
4. Optional cosmetic label hook (the loader prints `legacy_layout_candidate` for every dataset placement, FieldWorld.OriginalSpawns.cs:99 and :108; for these files the truthful tier is `observation_cluster` with implementation_choice defaults). One line each, same expression:
   `{groupKey} legacy_layout_candidate;`  ->  `{groupKey} {group.GetProperty("bnpcBase").GetProperty("tier").GetString()};`
   (the tier string is present on every ambient group of every spawn file; the ARR files carry `legacy_layout_candidate` there, so their text does not change).
5. Bake (main-tree work, not done by this lane): the bgs n4f1..n4f6, n4t1, n4t2 (and the instance bgs of `served-index-xter-shb.json`) have no pack in `state/conversion-cache/territories`; after baking collision + `scene/markers.json`:
   `$PY tools/server/build_served_index.py` then `$PY tools/server/run_geometry_gate.py`. The expected rows (`intendedServed` field/town/indoor) are in `data/territories/served-index-xter-shb.json` for bake planning; nothing reads that file, so `served: null` rows never produce a catalog issue (Territories.cs:135 skips them).
6. Model bindings for the new BNpcBase ids: `$PY work/original-client-run/sheets/gen_bnpc_models.py` (its spawn glob at line 28 already picks up the new files).
7. Weather and flight: nothing to register. `data/original-client/weather/weather-rates.json` and `config/travel/flight.json` (loaded at src/Reimagined.OriginalFront/Program.cs:144 and src/Reimagined.Server/Program.cs:50) already hold all of 813-820 resp. groups 13-18; the checker re-derives both from the sheets.
8. Checks after integration (default arguments read the merged tree): 
   `$PY tools/e27/xter_shb/check_xter_shb.py` and `$PY tools/e27/xter_shb/test_xter_shb.py`
   Before integration, from a scratch apply: `--root D:/Download/remake --data <scratch> --travel <dir holding the shb zone-line/aetherytes supplements>`.
