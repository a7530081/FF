# blk-npcs-shb: NPC placement files, zone lines and aetherytes for the territories the x-shb lanes list as unserved

Engineering data only. Nothing was played in the original client; no game, server or listener was started. Nothing outside `work/e27/lanes/blk-npcs-shb/` was written (scratch outputs lived under the session scratchpad). Labels: MEASURED (sheet row, file:line, command output), INFERRED, OPEN.

## Result
- **Layout data is in the completed indices for every territory.** MEASURED: for all 47 unserved TerritoryType rows, `planevent.lgb`, `planmap.lgb`, `planlive.lgb` and `bg.lgb` of the bg exist (CRC32 of the lower-case path found in the installed 0200/0201/0202/0203 `.win32.index2` files; method of `tools/territory/npcs/build_npcs.py:85-97`, with the correct category file, not 040000). `planner.lgb` exists for 15 of the 36 bgs. **No territory is reported as "layout not in the indices".** The 123 plan-layer files (planevent, planmap, planlive for 36 bgs, plus 15 planner) were parsed through the existing `SceneBridge --full-markers` (one LGB per call, no archive scan): exit 0 and `errors` 0 on all 123 (`provenance/layer-runs.json`).
- **Patch `blk-npcs-shb.patch`:** 37 new files, 35 NPC files (`data/original-client/npcs/<T>.json`) + `travel/zone-lines-shb.json` + `travel/aetherytes-shb.json`. `git apply --check` from the repo root: OK; real apply in an empty scratch directory outside the repo: 37/37 files identical to `stage/` (modulo the CRLF that `core.autocrlf=true` writes). sha256 2c1a5336...c82c84.
- **Variant `blk-npcs-shb-no-overlap.patch`:** the same without the 7 paths that `blk-npcs-ew` also stages (621, 813, 815, 817, 819, 820, 844; 30 files). Use it if the ew patch is applied (see READY.md).
- **Coverage of the 47 unserved rows:** 35 file, 4 held in `overlap-hw/` (399, 402, 419, 463 belong to the HW slice; not in the patch), 8 OPEN without a file (below). Checker: `check_npcs_shb.py` 26/26.

## What was run (all read-only against the install and the repo)
1. `tools/run_layers.py`: SceneBridge per layer, 4 threads, 123 runs.
2. `tools/assemble_markers.py`: markers.json per bg with the categories and exit pairing of `tools/territory/build_scene.py` (step 4; no model conversion). Destination PopRanges of exits come from the destination bg's plan layers.
3. `tools/make_builder.py`: copy of `tools/territory/npcs/build_npcs.py` with CACHE/OUT/schemas/BGS redirected and the collision gate optional (`reach = {}`, so every `reachable` in `npc-src` is `evaluated:false`; nothing was baked). Output = `npc-src/<bg>.json` (kept in this lane, 20 MB).
4. `tools/make_generators.py` + `tools/make_level.py`: path-redirected copies of the two existing generators of `data/original-client/npcs/<T>.json`: `work/lane-events/tools/build_enpc_data.py` (canonical whole-bg file with npcs, aetherytes, eobjs, like 156.json) for the first TerritoryType of each bg, and `work/lane-world-data/tools/build_npcs_world.py` (mode `level`, `opening` for 877) for sibling TerritoryTypes of a shared bg. Level sheet projection regenerated from the TC sheet (59074 rows, the same count as `work/lane-world-data/build/level.json`).
5. `tools/build_travel_shb.py`: zone lines and aetherytes in the record shapes of `data/original-client/travel/zone-lines.json` / `aetherytes.json` (generator `tools/original-client/travel/build_travel_data.py:76-160`, ARR-only there).
6. `tools/assemble_stage.py`, `make_patch.py`, `check_npcs_shb.py`. Reproduction: run 1-6 in this order with scratch root `$S` (env `BLK_SCRATCH`, `BLK_BGS`, `BLK_CANON`, `BLK_CFG`; `provenance/plan.json` holds the maps).

## Rule deltas against the two upstream generators (each is a decision, listed so it can be reverted)
- **issuer+target role (MEASURED defect carried over):** `build_enpc_data.py:96` tests `h["role"] in ("issuer","target","involved")`, which drops a base that both starts and ends a quest (role string `issuer+target`, produced by `build_npcs.py quest_ref`); `build_npcs_world.py:154` already uses the substring test. This lane uses the substring test. Effect on the canonical files before the next delta: 813 312->316, 814 343->357, 815 336->349, 816 211->227, 819 281->286.
- **Rescue of named actors on layers outside the upstream whitelist:** ShB layers such as `DKB_ENPC_001_HANDLER` (819), `PUB_BanDwa_001` (813), `PUB_BanPix_01` (816) are class `other`, skipped by the lane-events rule but handled through the quest-link branch by `build_npcs_world.py`. This lane applies that branch: named + a Quest link => `quest-gated`, `layerClassSource` starts with `rescued:` (22 entries; the checker requires a Quest handler on each). Named actors of those layers without a Quest link stay skipped (OPEN: 14 on PUB_BanDwa_001 minus the quest-linked ones, 17 DKB handler NPCs incl. 莫威爾, 科布蕾瓦 with TripleTriad; their policy would be `standing`/`decor` by the layer-set meaning, which is not interpreted anywhere).
- Level-only promotion (`levelOnlyNpcs` promoted into `npcs`, as `build_npcs_world.py` does for siblings) is NOT applied to canonical files, as in 156.json. `blk-npcs-ew` applies it and therefore has more entries on its 7 territories (see READY.md).

## Measured quality of the generated placements
- Names: all 2908 distinct ENpcBase names equal `ENpcResident.Singular`, all 1278 EObj names equal `EObjName.Singular`, re-read by the checker (not taken from the generator).
- Level join: 2570 placements carry `levelRow.match == instanceId` and agree with the Level sheet row (type 8, same base, <= 0.5 m). Level type-8 rows of the bg that have a file entry: 813 264/317, 814 340/375, 815 316/349, 816 222/272, 817 286/316, 818 118/123, 819 279/309, 820 108/116, 844 33/36, 842 8/12, 612 359/459, 621 232/326. The rest is MEASURED to be: marker present but skipped by rule (unnamed actor = no ENpcResident name; quest layer without a Quest link; class other without Quest link), none missing from the layout (0 "no marker" in 813-820).
- Spawn policy counts (standing/decor/quest-gated) per territory are in the table. `layerSets` stay raw, as in all existing files (implementation_choice).

## Territories
Columns: TerritoryType, bg, place (TerritoryType Column5 -> PlaceName, MEASURED in `work/map_inventory/territories.csv`), kind, NPC entries, EObjs, aetheryte crystals, standing/decor/quest-gated, x-shb lanes that list it unserved.

| T | bg | place | file kind | NPCs | EObjs | crystals | policies | used by |
|---|---|---|---|---|---|---|---|---|
| 399 | d2f2 | 德拉瓦尼亞河谷地 | overlap-hw/ (not in patch) | 177 | - | - | - | x-shb-4 |
| 402 | a2f2 | 魔大陸阿濟茲拉 | overlap-hw/ (not in patch) | 135 | - | - | - | x-shb-4 |
| 419 | r2t2 | 伊修加爾德上層 | overlap-hw/ (not in patch) | 289 | - | - | - | x-shb-4 |
| 463 | d2e3 | 瑪托雅的洞穴 | overlap-hw/ (not in patch) | 18 | - | - | - | x-shb-4 |
| 612 | g3f1 | 基拉巴尼亞邊區 | canonical | 381 | 205 | 2 | 63/0/318 | x-shb-4 |
| 621 | g3f3 | 基拉巴尼亞湖區 | canonical | 252 | 64 | 2 | 33/0/219 | x-shb-3,4 |
| 813 | n4f1 | 雷克蘭德 | canonical | 322 | 125 | 2 | 80/0/242 | x-shb-1,2,3,4 |
| 814 | n4f2 | 珂露西亞島 | canonical | 357 | 162 | 3 | 61/0/296 | x-shb-1,3,4 |
| 815 | n4f3 | 安穆・艾蘭 | canonical | 349 | 181 | 3 | 62/0/287 | x-shb-1,2,3,4 |
| 816 | n4f4 | 伊爾美格 | canonical | 232 | 187 | 3 | 37/0/195 | x-shb-1,2,4 |
| 817 | n4f5 | 拉凱提卡大森林 | canonical | 315 | 214 | 2 | 41/0/274 | x-shb-2,4 |
| 818 | n4f6 | 黑風海 | canonical | 142 | 109 | 2 | 27/0/115 | x-shb-3,4 |
| 819 | n4t1 | 水晶都 | canonical | 297 | 50 | 8 | 74/2/221 | x-shb-1,2,3,4 |
| 820 | n4t2 | 遊末邦 | canonical | 189 | 36 | 5 | 87/0/102 | x-shb-1,3,4 |
| 821 | n4d2 | 多恩美格禁園 | canonical | 0 | 37 | 0 | 0/0/0 | x-shb-1 |
| 822 | n4d5 | 格魯格火山 | canonical | 0 | 19 | 0 | 0/0/0 | x-shb-3 |
| 823 | n4d3 | 奇坦那神影洞 | canonical | 0 | 51 | 0 | 0/0/0 | x-shb-2 |
| 836 | n4d4 | 馬利卡大井 | canonical | 0 | 22 | 0 | 0/0/0 | x-shb-3 |
| 837 | n4d1 | 水灘村 | canonical | 0 | 27 | 0 | 0/0/0 | x-shb-1 |
| 838 | n4d6 | 亞馬烏羅提 | canonical | 0 | 32 | 0 | 0/0/0 | x-shb-3 |
| 842 | l1e5 | 希爾科斯峽谷 | canonical | 8 | 3 | 0 | 1/0/7 | x-shb-1,3 |
| 844 | n4e1 | 觀星室 | canonical | 52 | 6 | 0 | 1/0/51 | x-shb-1,2,3,4 |
| 845 | n4fa | 妖精王舞場 | OPEN, no file | - | - | - | - | x-shb-2 |
| 846 | n4fb | 完璧王座 | canonical | 6 | 10 | 0 | 0/0/6 | x-shb-3 |
| 847 | n4fc | 末日亞馬烏羅提 | canonical | 0 | 14 | 0 | 0/0/0 | x-shb-3 |
| 859 | ec012 | 大圖帕薩禮拜堂 | canonical | 0 | 15 | 0 | 0/0/0 | x-shb-2 |
| 860 | ec013 | 安穆・艾蘭 | OPEN, no file | - | - | - | - | x-shb-2 |
| 861 | e0201 | 雷克蘭德 | OPEN, no file | - | - | - | - | x-shb-1 |
| 862 | e0202 | 雷克蘭德 | OPEN, no file | - | - | - | - | x-shb-2 |
| 863 | e0203 | 遊末邦 | sibling-level | 0 | 7 | 0 | 0/0/0 | x-shb-3 |
| 864 | e0204 | 珂露西亞島 | OPEN, no file | - | - | - | - | x-shb-3 |
| 877 | n4f1_opening | 雷克蘭德 | sibling-opening | 1 | 0 | 0 | 1/0/0 | x-shb-1 |
| 880 | n4fb_event | 完璧王座 | sibling-level | 1 | 1 | 0 | 0/0/1 | x-shb-3 |
| 881 | n4fc_event | 末日亞馬烏羅提 | sibling-level | 0 | 2 | 0 | 0/0/0 | x-shb-3 |
| 884 | n4d9 | 宇宙宮 | canonical | 0 | 44 | 0 | 0/0/0 | x-shb-3 |
| 893 | ec018 | 帝都魔導城 | canonical | 0 | 7 | 0 | 0/0/0 | x-shb-3 |
| 898 | n4da | 阿尼德羅追憶館 | canonical | 6 | 21 | 0 | 0/0/6 | x-shb-4 |
| 914 | ec021 | 試煉前室 | canonical | 0 | 18 | 0 | 0/0/0 | x-shb-4 |
| 916 | n4db | 漆黑決戰諾弗蘭特 | canonical | 0 | 21 | 0 | 0/0/0 | x-shb-4 |
| 918 | n4da_event | 阿尼德羅追憶館 | sibling-level | 1 | 4 | 0 | 0/0/1 | x-shb-4 |
| 922 | n4ff | 始皇寶座 | canonical | 0 | 5 | 0 | 0/0/0 | x-shb-4 |
| 931 | n4ff_event | 始皇寶座 | sibling-level | 0 | 1 | 0 | 0/0/0 | x-shb-4 |
| 932 | ec024 | 黑風海 | OPEN, no file | - | - | - | - | x-shb-4 |
| 933 | d4d1 | 瑪托雅工作室 | canonical | 0 | 45 | 0 | 0/0/0 | x-shb-4 |
| 938 | w4d1 | 帕戈爾贊 | canonical | 0 | 21 | 0 | 0/0/0 | x-shb-4 |
| 954 | ec025 | 歐・葛莫羅火口神殿 | OPEN, no file | - | - | - | - | x-shb-4 |
| 977 | ec027 | 加爾提諾平原周邊遺跡群 | OPEN, no file | - | - | - | - | x-shb-4 |

OPEN rows (845, 860, 861, 862, 864, 932, 954, 977): no file written. MEASURED: the Level sheet has no type-8 row for these TerritoryTypes (860 and 932 have no Level row at all; 861 has types 40/5 only; 862 40/9/5; 864 40/5), and `data/original-client/quests/index-by-territory.json` has no entry for them. They are instanced variants of fields (n4f3, n4f1, n4f2, n4f6) or reused bgs. Which of the parent bg's layer-set actors are present in the instance is not in the data (layer sets are not interpreted). A file with 0 NPCs would flip the "territory has NPC data" check while the actors are missing, so none is shipped. Nearest data: the parent files 813/815/814/818 (all layers, layer sets raw).

## Zone lines and aetherytes
- `zone-lines-shb.json`: 17 ExitRange markers of n4f1 (4), n4f2 (5), n4f3, n4f4, n4f5, n4t1, n4t2 (1 each), g3f1 (2), g3f3 (1); all 17 have a destination position (paired PopRange from the destination bg), 0 gaps. Four n4f2 exits have `destTerritory 0` with ExitType 2 (same-territory exit; INFERRED meaning). The dungeon, trial and event bgs have no ExitRange marker.
- `aetherytes-shb.json`: 35 Aetheryte sheet rows whose Territory is one of the staged territories (including aethernet shards), each with an arrival PopRange position; 0 without arrival. Names equal PlaceName (TC) verbatim (checker). Fees stay the project rule (GAP as in `aetherytes.json`).
- Crystal markers also sit in the NPC files (`aetherytes[]`, 813: 2, 814: 3, 815: 3, 816: 3, 817: 2, 818: 2, 819: 8, 820: 5).

## OPEN
1. Instanced field variants (above) and 399/402/419/463 (HW slice, built here only as a cross-check in `overlap-hw/`).
2. Instance and dungeon bgs (n4d*, n4b*, n4fc, n4ff, z3b1, d4d1, w4d1 ...) produce files with EObjs only: their placed actors are layer class `other` without Quest link or unnamed. The in-duty actors and bosses are not NPC placements (encounter data, lane blk-duty-bosses).
3. Whether the client plays the quest scenes on these files: unmeasured. `served-index.json` is untouched: a file existing is not a territory being served.
4. `event-npc` derivation (x-shb-1 section 4 note): decidable now for the staged territories; not decided here.
