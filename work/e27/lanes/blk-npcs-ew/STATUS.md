# blk-npcs-ew: NPC placement tables, zone lines and aetherytes for the 曉月 (6.x) territories

Lane writes only under work/e27/lanes/blk-npcs-ew/. Nothing was started or listened on; main tree untouched (git status unchanged by this lane).
Tags: MEASURED = read from a file/sheet in this run, INFERRED = rule of mine or analogy, OPEN = not resolved.

## 1. Scope (MEASURED)
Union of the territory tables of work/e27/lanes/x-ew-1..4/STATUS.md that have no `data/original-client/npcs/<id>.json`: **65 TerritoryType ids** (listed in
`check_blk_npcs_ew.py` WANTED; the checker's cross-check against the four tables found no difference). x-ew-2's table has no NPC-data column (all 16 unserved,
STATUS x-ew-2 section 4 says so), so 813, 970, 992, 1014, 1028, 1031 come from it. None of the 65 exists in data/original-client/npcs/ (37 files, ARR only).
Only 156/129/198/351 of the x-ew tables are served and are not touched.
Layout folder per id = TerritoryType Column1 (the `bg` column of the x-ew tables is Column0 = the TerritoryType name, e.g. ec029; its folder is m5f2).
65 ids -> 47 layout folders. Note for the x-ew authors: their tables say "Column5 -> PlaceName"; with the same reader Column5 is a different place (957 -> 169 永恆舊街) and the
displayed names (薩維奈島 = PlaceName 3709) come from Column9. Names in their tables are right, the column label is not.

## 2. Layout data is in the completed indices (MEASURED)
nj4h96 `index/assets.sqlite` table `scenes`: each of the 47 folders has `bg.lgb planevent.lgb planlive.lgb planmap.lgb sound.lgb vfx.lgb` (no `planner.lgb`, no `lcb`-only folders).
**Territories whose layout is not in the completed indices: none.** The `scenes` JSON of nj4h96 carries id/type/baseId/pos/rot/layer name but not layerSets, matrices, ExitRange
destinations, so the project generator's marker input was re-created from the LGBs: **SceneBridge (tools/scene_bridge, the project's own tool) was run once per LGB: 47 x 4 = 188
single-file reads (bg/planevent/planmap/planlive) plus 3 layers x 4 destination bgs (g3f1 g3f2 n4f2 n4f4) for zone-line pairing, reading the sqpack read-only, writing only to scratch.**
No archive scan, no extraction of models/textures, nothing under state/. The checker does not use that output: it re-derives from the nj4h96 `scenes` JSON.

## 3. What was produced (MEASURED counts)
| file | content |
|---|---|
| `stage/data/original-client/npcs/<T>.json` x 65 | schema `original-client-npcs/1`, key set identical to 156.json plus the world-data extras (`mode`, `levelOnlyNpcs`, `levelOnlyEobjs`, `unattributed`; same as work/lane-world-data/out/npcs, consumer-safe per its MERGE.md). 5330 NPC entries, 2151 EObj entries, 57 aetheryte markers |
| `stage/data/original-client/travel/zone-lines-ew.json` | 13 ExitRange records in the zone-lines.json record shape, all 13 paired with a destination PopRange (0 gaps) |
| `stage/data/original-client/travel/aetherytes-ew.json` | 60 Aetheryte sheet rows of the 65 territories (record shape of aetherytes.json), every row has an arrival position (PopRange marker or Level sheet row) |
| `blk-npcs-ew.patch` | the above as NEW files, LF, 7.5 MB. `git apply --check` on the main tree: OK. Applied in an empty scratch repo and checked there: 0 errors |
| `tools/` | make_markers.py, run_build_npcs.py, build_territory_files.py, build_travel_supplements.py (reproduction); `check_blk_npcs_ew.py` |
Existing zone-lines.json / aetherytes.json are not modified (supplements, as in the rule that the old files stay).

Pipeline (INFERRED to be the generator that produced 156.json, MEASURED that it reproduces the same key set):
SceneBridge layers -> markers.json (step 4 of tools/territory/build_scene.py, markers only) -> **tools/territory/npcs/build_npcs.py** (imported, globals CACHE/OUT/BGS/SUBSET/S.EXPANDED overridden to
scratch; stub empty gate-report so reachability is NOT computed) -> work/lane-world-data build_npcs_world.py logic (single/level modes) merged with work/lane-events build_enpc_data.py rule (canonical) -> `build_territory_files.py`.

Modes: `single` = bg holds one TerritoryType, `canonical` = primary TerritoryType of a shared bg (all markers, like 156), `level` = sibling TerritoryType (only placements whose Level row Territory == this id; others under `unattributed`).
Names: ENpcResident / EObjName TC rows (checker compares every entry). Positions/instance ids/baseIds: LGB instances (checker compares with nj4h96 `scenes`).

## 4. Per-territory result (MEASURED, from out-npcs-summary)
- Towns/fields with real NPC populations: 819 n4t1 311 NPCs/8 aetherytes, 820 n4t2 194/5, 962 k5t1 393/7, 963 m5t1 279/9, 957 m5f1 489/3, 956 k5f1 427/3, 958 m5f2 453/2, 959 u5f1 351/2,
  960 u5f2 298/3, 961 n5f1 302/3, 813 n4f1 331/2, 815 n4f3 359/3, 817 n4f5 317/2, 621 g3f3 261/2, 635 g3t1 197/3.
- Event/instance areas with quest NPCs: 737 (22), 844 (55), 987 (40), 995 (7), 1024 (10), 1026 (2), 1031 (3), 1050 (27), 1056 (27), 1057 (2), 1070 (35), 1077 (25), 1078 (7), 1089 (37), 1097 (14), 1119 (14),
  1140 (1), 1159 (1), 1160 (6), 1161 (3), 1162 (21), 1164 (4), 1184 (4), 1027 (1).
- **26 ids have 0 NPC entries** (952 969 970 973 974 978 992 997 1010 1011 1012 1013 1014 1028 1029 1030 1071 1091 1092 1095 1120 1125 1126 1168 1177 1181): duty/trial arenas whose layout holds only unnamed or boss
  actors (EventNPC without ENpcResident name) and field "event copies" of a shared bg. Their files still carry EObjs. 1011/1014/1120/1027/1030/1177/1091 keep their unnamed-or-unattributable candidates under
  `unattributed` (33-34 each for the 958/961 copies). OPEN: whether an event copy of a field shows the canonical field's NPCs (layer-set meaning is not in the data).
- Skips (counts over all files): 2731 unnamed actors, 207 quest-layer NPCs without a quest link, 120 named actors on layers whose name matches no rule (see 5).

## 5. Rules of mine (INFERRED) and known gaps (OPEN)
1. The upstream layer-class rule is ARR-named (QST_ENPC_nnn, PUB_ENPC_nnn_HANDLER ...). In these layouts residents sit on `PUB_Akt*`, `DKB_ENPC_001(_HANDLER)`, `SNP_Akt*` ... layers. Rule used: layer name starting `PUB_`, ending `_HANDLER`
   or containing `_ENPC` -> generic (`layerClassSource` says "derived ... (INFERRED)", 102 entries); any other unclassified layer with a named base that has a quest link -> quest (7 entries); otherwise skipped (120 named actors, e.g. LVD_* phase layers).
2. layerSets are raw and not interpreted (as in 156.json): quest-gated NPCs spawn by quest state only; which layer set is active at which story phase is OPEN.
3. Reachability (collision gate) NOT computed: no collision pack for these bgs. A placement may stand where the consumer cannot reach.
4. 5226 of 5330 appearances are `complete`; kinds: human 4285, demihuman 688, monster 353, modelchara-type-4 4 (same kinds as the ARR files; type 4 is unexplained there too). Client rendering of any of them: not seen.
5. Aetheryte: 57 crystal/shard markers in the layouts versus 60 sheet rows (3 rows have a PopRange arrival but no Aetheryte marker, e.g. 956: 3 markers, 4 rows). Teleport fee rule/attunement flow unchanged (not part of this lane).
6. ExitRange: only 13 across the 47 bgs (EW fields are mostly aetheryte-connected). I did not look for a second mechanism (e.g. EventRange/warp events) that moves players between these zones.
7. Other TerritoryTypes on the same layout folders that no x-ew table lists (e.g. 686 687 659 861 862 877 860 872 876 871 874 875 863 1051 1115 993 996 998 1072 1096 1141 1169 1146 1217 1218) get no file.
8. work/lane-world-data/out/npcs already proposes level-only files for 819 and 962 (and 628 971 1185). **The integrator must pick one: these 65 files are the full versions (819 311 NPCs, 962 393 NPCs, with layout markers) and supersede the level-only ones.**
9. Not claimed: any client behaviour. Nothing was spawned; no packet was sent.

## 6. What was run
- `work/engine_route/dotnet10/dotnet.exe tools/scene_bridge/.../SceneBridge.dll <sqpack> <lgb> <scratch> --full-markers` (188 + 12 files; exit codes 0).
- `python -I -B -X utf8 tools/make_markers.py <work>`, `tools/run_build_npcs.py <work>` (5 s), `tools/build_territory_files.py <work>`, `tools/build_travel_supplements.py <work>`.
- `check_blk_npcs_ew.py --selftest`: 0 errors on 65 files (5330 NPC, 60 aetheryte, 13 zone lines), **14 of 14 planted mistakes caught** (wrong name, shifted position, wrong baseId, instance not in layout, territory field, quest-gated without ids, level-mode foreign territory, skip policy written, moved aetheryte, changed eobj base, moved zone-line destination, dropped aetheryte row, missing file, wrong counts).
- `git apply --check blk-npcs-ew.patch` on the main tree: OK; real apply only in an empty scratch repo.
Reproduce: SceneBridge layers into `<work>/cache/<bg>/scene/layers/<layer>.json`, `<work>/terr.json` ({id: {bg, bgPath}} from TerritoryType Column0/Column1), then the four tools in the order above.
