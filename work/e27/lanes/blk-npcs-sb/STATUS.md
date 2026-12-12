# Lane blk-npcs-sb STATUS (2026-12-12, HEAD 9e230bfa)

Scope: NPC placement tables `data/original-client/npcs/<T>.json` (schema `original-client-npcs/1`), zone lines and aetherytes for the 50 territories that x-sb-1..4 list as unserved (union of their territory tables; 292/399/144 are the non-SB rows those lanes also list). Nothing was started, scanned or extracted; only the completed nj4h96 index (assets.sqlite + raw/lgb) and TC sheets were read.

## Patch (`blk-npcs-sb.patch`, sha256 in READY.md)
56 NEW files, LF only, `git apply --check` passes on the repo; also applies to an empty scratch repo, where `check_blk_npcs_sb.py` gives 0 errors and the selftest catches 10/10 planted mistakes (`run-check.txt`).
- `data/original-client/npcs/<T>.json` x50 (compact JSON, 5.2 MB total).
- `data/original-client/travel/zone-lines-sb.json` (46 exit ranges, all with a destination PopRange) and `aetherytes-sb.json` (43 Aetheryte-sheet rows, all with an arrival position). Same record schema as `zone-lines.json` / `aetherytes.json`; new files, not edits (merge note in READY).
- `data/original-client/npcs-sb-report.json` (per bg: territories, owner, marker count, per-file layout state, sha256 of the intermediate source docs) and `npcs-sb-summary.json` (counts per territory).
- `tools/original-client/npcs_sb/check_blk_npcs_sb.py` + `sblayout.py` (raw LGB reader).
The builder `build_blk_npcs_sb.py` is in the lane folder, not in the patch: `build_blk_npcs_sb.py <repo> <out> <scratch>` is deterministic (two runs, identical sha256 of the whole tree) and takes 7 s.

## How the data was made (MEASURED unless marked)
1. Layout: `sblayout.py` reads `raw/lgb` of `planevent/planmap/planlive.lgb` of each bg through assets.sqlite (layouts from tools/scene_bridge/Program.cs and nj4h96/batch_scene.py). Checked against the cached SceneBridge output of s1t2: ExitRange (TerritoryType, DestInstanceId, ReturnInstanceId, direction, exit type), Aetheryte BaseId/BoundInstanceID and the instance matrix equal the cache for all 4 exits and 4 aetherytes.
2. A synthetic scene cache (markers.json/layers shape) is written to scratch and `tools/territory/npcs/build_npcs.py` is run on it unchanged, through `exec` with CACHE/OUT/EXPANDED redirected (anchors asserted). Parity on ARR s1t2 using only nj4h96 inputs: 211/211 placements equal the committed `data/territories/npcs/s1t2.json` in base id, name, title, layer, class, yaw, function, role, levelRow (positions within 1e-3), all 211 `bases` records byte-equal. The committed file has 173 more placements because s1t2 also has planner.lgb layers; the SB bgs have no planner.lgb in the index.
3. Final files follow the rules of `work/lane-world-data/tools/build_npcs_world.py` (re-implemented, not imported): names verbatim from ENpcResident; policy standing/decor/quest-gated/skip; level-only rows promoted only when the same ENpcBase is in a built bg. On s1t2 -> 129, 125 of 155 entries equal the committed 129.json entry (policy, base, name, handlers, appearance), 2 differ in questIds, 30 are not in the old file (INFERRED reason: the old file was built with the earlier lane rules; not investigated).
4. Territory attribution (INFERRED rule, recorded in each entry's `evidence.territory`): a bg with one TerritoryType is `single`; with several, the open-world/town/event row (IntendedUse 0/1, else 15/7/23/3, lowest id) is `owner` and takes every layout placement unless its Level row names another territory; the other rows (instances/battle copies: 634 685 757 797 665 659 670 671 686 687 688 403 1146 830) are `level` mode and hold only placements with a Level row of that territory. Those files are therefore mostly empty (quest-battle actors of those territories are Level-row-only placements, listed in `levelOnlyNpcs`).
5. `layerSets` are the true ids read from the layer's LayerSetReferencedList (Program.cs:142,155-159).

## Finding about the existing data (MEASURED)
In every existing `data/original-client/npcs/*.json` and `data/territories/npcs/*.json` the `layerSets` value equals the layer's InstanceObjectCount, not a layer-set id: Program.cs:158 reads the id list at `old + LayerSets` (offset relative to the layer start) while the list sits at `listPointer + LayerSets`. Example: layer PUB_ENPC_001_HANDLER (id 255854) of s1t2 has 2 instances and cached layerSets [2]; the real list holds 73530 (shared by many layers). Harmless for the current spawn policy (layerSets are not interpreted) but any future use of layerSets is wrong until `tools/scene_bridge` is fixed and `build_scene.py` rerun. My files carry the true ids; they therefore differ in meaning from the 22+ committed ones.

## Counts
50 files, 3,431 NPC entries (standing/decor/quest-gated), 1,710 eobjs, 36 aetheryte markers (`npcs-sb-summary.json`). Largest NPC tables: 613 465, 628 423, 622 403, 614 395, 612 383, 620 330. travel/aetherytes-sb.json: 43 Aetheryte-sheet rows (17 teleport-listed, 26 shards) incl. 628 (1 aetheryte + 8 shards), 759, 144.

## Layout not in the completed indices (MEASURED: report.json)
- g3e3 (684 基拉巴尼亞湖區 instance) and e3e9 (769 終末焦土): `planevent.lgb` raw is a 46-byte stub; both files have 0 NPCs, 0 eobjs.
- All `planlive.lgb` raws of the small evt/dun bgs are 45-byte stubs (only planlive objects are lost, no NPCs).
- 4 bgs have a valid planevent with no EventNPC at all (e3fa 674, g3fb 679, g3fa 719, g3e4 727): files hold only eobjs. Instance/dungeon bgs (o3d1, e3d2, e3d3, g3d1, g3d4, e3d7, g3d5, e3fd) have 4-15 EventNPC markers, all unnamed in ENpcResident (all skipped as unnamed), so their files hold 0 NPCs.
- 2 of x-sb lanes' territories sit on bgs shared with ARR/HW (292 w1fa, 399 d2f2, 144 w1eb) and were built the same way.
No territory is entirely missing; whether the zones' terrain/collision/scene models are converted (state/conversion-cache has no g3*/e3*/o3* folder) is OPEN and separate from this lane.

## OPEN / INFERRED
- Pop conditions (PopWeather, time, MoveAi, wander range, routes, chair markers) of EventNPC are not parsed (the final schema does not carry them); `reachable` evaluation is not run (no collision for these bgs).
- Which layer sets are active at which quest step is unknown (as for ARR).
- ExitType 2 `LVD_WaterRange_01` ranges (26, all in bg e3f1 = 紅玉海) have TerritoryType 0 in the layout and a destination PopRange inside the same bg; INFERRED to be in-zone dive transitions, marked `destKind` same-territory.
- Overlapping files in sibling lanes (see READY).
- Not seen in the client: nothing here claims zones load or NPCs appear.
