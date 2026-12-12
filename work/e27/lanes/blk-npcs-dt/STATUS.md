# blk-npcs-dt STATUS (2026-12-12) - NPC placement data for the 7.0-7.3 territories

Evidence tags: MEASURED = read from a local sheet/file and re-checked by `check_blk_npcs_dt.py`; INFERRED = rule chosen here; OPEN = not determined.
Nothing was spawned or seen in the client. No game, server, listener, run-suites.sh or dotnet build was started; nothing was written outside this lane folder
and scratch (all intermediate trees live in the session scratch directory).

## Deliverable
- `blk-npcs-dt.patch` (git apply --check OK at HEAD 9e230bfa; applied into an empty scratch repo and re-checked, 0 failures). 70 NEW files, no edit of an existing file:
  - `data/original-client/npcs/<T>.json` x36 (schema `original-client-npcs/1`, same keys as the 2.0 files; `mode` and `levelOnly*` keys as in lane-world-data output)
  - `data/original-client/travel/zone-lines-dt.json`, `aetherytes-dt.json` (supplements, same entry shape as zone-lines.json / aetherytes.json)
  - `data/territories/npcs/<bg>.json` x32 (output of tools/territory/npcs/build_npcs.py; referenced by `generatedFrom.npcs` + sha256)
- Checker `check_blk_npcs_dt.py [--tree DIR] [--selftest]` (self-test: 5 planted mistakes, 5 caught). Generators: `stage1_source.py` (layout + build_npcs.py in scratch), `stage2_project.py`, `stage3_travel.py`, `territories.py`.
- Re-run: `python -I -B -X utf8 stage1_source.py <scratch>; stage2_project.py <scratch>; stage3_travel.py <scratch>` (outputs in `<scratch>/out`).

## Territory set (MEASURED)
Union of the territory tables of x-dt-1 (STATUS section 4), x-dt-2 (territories.md) and x-dt-3 (STATUS "Territory list"): 43 TerritoryType ids, all "NPC data NO / authority serves None".
The checker re-parses those three lane files and fails if one id is missing from `territories.py`. bg per id from `work/map_inventory/territories.csv` bg_path (not from the name:
1210 "ec050" uses bg y6e1, 1211/1212 use y6f3, 1213 uses x6t1, 1244 uses x6f1). 32 distinct bgs (30 Dawntrail y6*/x6* + Endwalker k5t1 for 962 and k5e1 for 987).

## Layout data: nothing missing from the indices (MEASURED)
All 43 ids have bg.lgb / planevent.lgb / planmap.lgb in the completed index (`assets.sqlite`, `raw/lgb/ex5/...`, csv has_* all True). For every one of the 32 bgs planevent.lgb and planmap.lgb were
read through the project's existing `tools/scene_bridge/SceneBridge.dll --full-markers` (the single-file Lumina lookup build_scene.py uses; install read-only; DOTNET_CLI_HOME in scratch; exit 0 for all 64 files).
The reported source sha256 of each of the 64 lgb files equals the sha256 of the nj4h96 raw copy (checker, provenance step) - so the data is tied to the completed extraction. No archive was scanned or extracted.
Not available (and not needed for NPC data): collision/terrain caches and scene packs of these bgs were not built (state/conversion-cache has none for y6*/x6*/k5*). Consequence: `reachable.evaluated=false`
in the stage-1 source files (build_npcs.py's existing "not evaluated" branch, reason text changed to say so).

## Method (what was run)
1. Stage 1: copied tools/territory/npcs (+transport _sheets, story _msq_schema, local_excel) into a scratch root (the tools derive ROOT from their own path, so output lands there);
   SceneBridge planevent+planmap per bg; merged markers.json with build_scene.py's MARKER_CATEGORIES; ran the UNMODIFIED logic of `build_npcs.py --bgs ...` with two asserted edits to the COPY:
   EXTRA_BGS += lane bgs; the collision gate-report read replaced by `reach = {}`. Result: 5,045 EventNPC markers, 4,987 distinct ENpcBase, quest join hits 530 issuer / 521 target / 291 msq-chain.
2. Stage 2: projection to `original-client-npcs/1` with the policy rules of `work/lane-events/tools/build_enpc_data.py` (the producer of the 2.0 files: standing / decor / quest-gated / skip, RESIDENT_LAYER,
   ACTIONABLE handlers, appearance gear10/customize26) plus the "issuer+target role counts" fix and the test-layer rescue of `lane-world-data/build_npcs_world.py` (both only extend, none contradicts).
   Names re-read from ENpcResident (build aborts on mismatch). Level type 8 rows of T not covered by a marker are listed in `levelOnlyNpcs`; named ones with a known ENpcBase appearance are promoted to `npcs`.
3. Stage 3: zone lines (ExitRange + paired PopRange) and Aetheryte rows with the logic of tools/original-client/travel/build_travel_data.py on the stage-1 markers.

## Results (MEASURED, per `stage2-summary.json`)
36 files / 3,195 placements. Large: 1185 圖萊尤拉 378, 1186 九號解決方案 275, 1187 325, 1188 356, 1189 355, 1190 248, 1191 278, 1192 272, 962 393, 1207 89, 1299 63.
Dungeon/trial territories (1167, 1193, 1194, 1195, 1199, 1202, 1208, 1242, 1266, 1270, 1292) have 0 named NPC placements (every marker is an unnamed actor) but carry their event objects.
Zone lines 16 (all with destination PopRange: 1185->1188, 1187->1185/1188, 1188->1185/1187, 1190->1185/1191, 1191->1190/1186, 1186->1191, plus 6 same-territory ExitType 2 pairs in 1187).
Aetherytes 46 rows (Endwalker 962 x2, Dawntrail 44): all have an arrival PopRange; main aetherytes and shards with crystal markers listed, gate shards (225-229, 237) have a Level but no crystal marker.
x-dt coverage test (checker, MEASURED): the three x-dt inventories (re-built from their lane scripts) reference 830 issuer/receiver/step-target ENpc placements in these territories; 830 are present in the matching file at the same Level row, 0 unresolved.

## Withheld on purpose (7 ids, no file)
1210, 1211, 1212, 1213, 1244, 1312 (quest-duty/event copies of a shared bg) and 1221 (event copy of x6fb): no Level type 8 row of the sheet names that TerritoryType and the layout cannot say which placements belong to the copy.
A file would only make the territory look served with zero NPCs. MEASURED: 0 Level type 8 rows. OPEN: where quest-battle NPCs of QB 5068/5070 (1210/1211) come from (instance-content scripts, not the Level sheet).
For comparison the shared-bg primary row (1170, 1186, 1189, 1190, 1195, ...) gets all placements of the bg except those whose Level row names a sibling (INFERRED rule, recorded in `evidence.territory`); event copies that do have Level rows (1219, 1220, 1254, 1275) get exactly those.

## INFERRED / OPEN (not claimed)
- Which bg placements are present in a copy territory, and `layerSets` meaning: raw, not interpreted (same as 2.0 files).
- `layerClass` rule of build_npcs.py was written for ARR names; here PUB_ENPC_nnn(_HANDLER/_STORY) -> generic, QST_*/QB_* -> quest, other names -> "other" (only kept when a quest link exists; 1 y6f2 marker skipped for that reason).
- `eobjs[].questUses` is empty: data/original-client/quests/index-by-territory.json has no Dawntrail territory (the 2.0 files fill it from there).
- 186 Level type 8 rows (all unnamed ENpcResident) are listed in `levelOnlyNpcs` unplaced (no name = no actor in the 2.0 rule).
- `data/territories/npcs/<bg>.appearance.json` (tools/territory/npcs/build_appearance_manifest.py) not produced; the appearance block inside each npcs entry is complete from ENpcBase.
- Existence of these files does not make a territory "served" (data/territories/served-index.json, scene/collision packs and arrival POPs for the server are separate and not built for y6*/x6*).
- Nothing was observed in the client.
