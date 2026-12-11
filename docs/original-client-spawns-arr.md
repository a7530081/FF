# Original-client spawn datasets, rest of A Realm Reborn (field, dungeons, trials, quest battles)

Owner: `work/spawn-data/` (`build_spawns_arr.py`, `check_spawns_arr.py`, `make_doc_tables.py`). Data: `data/original-client/spawns/<territoryId>.json` for 30 new territories, plus `work/spawn-data/{missing-models,comparison-arr,summary}.json`. Built 2026-12-06. Companion of [original-client-spawns.md](original-client-spawns.md) (same schema, same tiers).

**Everything here is an engineering check of data files. Nothing was spawned, rendered or played in the original client from these datasets. No placement is official; every source is a community or legacy export and every tier is labelled.** The 16 existing datasets, `bnpc-models.json`, all source code and `tools/` were not touched. ("Three lv-20 trials" in the task was read as the three ARR normal primal trials Ifrit, Titan and Garuda, whose CFC levels are 20, 34 and 44; say if something else was meant.) The server does not read these files yet.

## 1. What was built

30 territories (field 1, levelling dungeons 15, trials 3, quest-battle territories 11). Same file shape as the 16 field datasets: top-level `schemaVersion`, `tool`, `generated`, `territory`, `status`, `clientLayoutFinding`, `sources`, `fieldProvenance`, `ambient`, `candidateClusters`, `separate`, `counts`; plus one extension key `x_arr` (top level, and inside ambient entries, points and clusters). `check_spawns_arr.py` proves the rest of each file has exactly the key set of `134.json`.

| id | kind | bg | place | ambient groups | legacy points | observed clusters (of which same name as a legacy group) | distinct monsters | null-level placements | excluded Aku rows | ally groups moved out / hostility-undecided groups | packs (boss-hint) | Level rows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 180 | field | s1f6 | 拉諾西亞外地 | 26 | 170 | 16 (0) | 36 | 16 / 186 deduplicated | 328 | 0 / 12 | 0 (0) | 176 |
| 159 | dungeon | s1d3 | 放浪神古神殿 | 25 | 90 | 0 (0) | 21 | 0 / 90 deduplicated | 0 | 0 / 4 | 36 (3) | 0 |
| 171 | dungeon | r1r1 | 澤梅爾要塞 | 11 | 69 | 0 (0) | 10 | 0 / 69 deduplicated | 0 | 0 / 0 | 33 (0) | 0 |
| 172 | dungeon | r1r2 | 黃金谷 | 17 | 66 | 0 (0) | 15 | 0 / 66 deduplicated | 0 | 0 / 0 | 23 (3) | 0 |
| 1036 | dungeon | s1d1 | 沙斯塔夏溶洞 | 36 | 100 | 0 (0) | 15 | 0 / 100 deduplicated | 78 | 0 / 3 | 44 (4) | 0 |
| 1037 | dungeon | f1d1 | 塔姆・塔拉墓園 | 17 | 78 | 0 (0) | 15 | 0 / 78 deduplicated | 1 | 0 / 0 | 27 (6) | 0 |
| 1038 | dungeon | w1d1 | 銅鈴銅山 | 22 | 68 | 9 (5) | 20 | 9 / 72 deduplicated | 15 | 0 / 7 | 47 (12) | 0 |
| 1039 | dungeon | f1r1 | 托托・拉克千獄 | 15 | 80 | 3 (0) | 15 | 3 / 83 deduplicated | 3 | 0 / 0 | 52 (11) | 1 |
| 1040 | dungeon | f1d2 | 靜語莊園 | 18 | 89 | 9 (9) | 16 | 9 / 89 deduplicated | 5 | 0 / 0 | 33 (10) | 0 |
| 1041 | dungeon | s1d2 | 布雷福洛克斯野營地 | 25 | 80 | 7 (7) | 23 | 7 / 80 deduplicated | 6 | 0 / 4 | 52 (7) | 0 |
| 1042 | dungeon | r1d1 | 石衛塔 | 11 | 58 | 7 (2) | 9 | 7 / 63 deduplicated | 0 | 0 / 0 | 30 (8) | 0 |
| 1043 | dungeon | w1d4 | 帝國南方堡 | 33 | 158 | 95 (89) | 24 | 95 / 164 deduplicated | 94 | 1 / 2 | 73 (32) | 0 |
| 1044 | dungeon | w1d5 | 天幕魔導城 | 34 | 103 | 96 (85) | 28 | 96 / 114 deduplicated | 33 | 0 / 1 | 66 (12) | 0 |
| 1245 | dungeon | w1d2 | 日影地修練所 | 16 | 115 | 18 (18) | 14 | 18 / 115 deduplicated | 0 | 0 / 0 | 44 (18) | 0 |
| 1267 | dungeon | w1d3 | 喀恩埋沒聖堂 | 16 | 76 | 13 (13) | 16 | 13 / 76 deduplicated | 4 | 0 / 0 | 47 (8) | 0 |
| 1303 | dungeon | w1r1 | 樵鳴洞 | 24 | 97 | 22 (22) | 20 | 22 / 97 deduplicated | 1 | 0 / 0 | 54 (9) | 0 |
| 1045 | trial | w1fa | 炎帝陵 | 3 | 3 | 0 (0) | 2 | 0 / 3 deduplicated | 0 | 0 / 0 | 3 (1) | 0 |
| 1046 | trial | s1fa | 歐・葛莫羅火口神殿 | 3 | 3 | 1 (0) | 3 | 1 / 4 deduplicated | 0 | 0 / 0 | 2 (2) | 0 |
| 1047 | trial | r1fa | 呼嘯眼石塔群 | 5 | 8 | 0 (0) | 3 | 0 / 8 deduplicated | 0 | 0 / 1 | 5 (1) | 0 |
| 248 | questBattle | w1f2 | 中薩納蘭 | 1 | 1 | 0 (0) | 1 | 0 / 1 deduplicated | 0 | 0 / 0 | 1 (0) | 1 |
| 266 | questBattle | w1f3 | 東薩納蘭 | 5 | 10 | 0 (0) | 4 | 0 / 10 deduplicated | 0 | 0 / 1 | 5 (0) | 10 |
| 267 | questBattle | w1f1 | 西薩納蘭 | 3 | 4 | 0 (0) | 3 | 0 / 4 deduplicated | 0 | 0 / 1 | 1 (0) | 4 |
| 268 | questBattle | w1f3 | 東薩納蘭 | 3 | 7 | 0 (0) | 3 | 0 / 7 deduplicated | 0 | 0 / 0 | 1 (0) | 7 |
| 269 | questBattle | w1f1 | 西薩納蘭 | 6 | 8 | 0 (0) | 6 | 0 / 8 deduplicated | 0 | 0 / 4 | 3 (0) | 8 |
| 270 | questBattle | w1f2 | 中薩納蘭 | 3 | 8 | 0 (0) | 3 | 0 / 8 deduplicated | 0 | 0 / 1 | 3 (0) | 8 |
| 271 | questBattle | w1f2 | 中薩納蘭 | 8 | 16 | 0 (0) | 8 | 0 / 16 deduplicated | 20 | 5 / 0 | 4 (0) | 39 |
| 273 | questBattle | w1f1 | 西薩納蘭 | 3 | 4 | 0 (0) | 3 | 0 / 4 deduplicated | 0 | 1 / 0 | 1 (0) | 5 |
| 274 | questBattle | w1t1 | 烏爾達哈現世回廊 | 3 | 3 | 0 (0) | 3 | 0 / 3 deduplicated | 0 | 0 / 0 | 1 (0) | 3 |
| 317 | questBattle | f1f3 | 黑衣森林南部林區 | 5 | 39 | 0 (0) | 5 | 0 / 39 deduplicated | 0 | 0 / 1 | 1 (0) | 39 |
| 318 | questBattle | w1f4 | 南薩納蘭 | 8 | 10 | 0 (0) | 8 | 0 / 10 deduplicated | 0 | 0 / 3 | 2 (0) | 10 |

Placement counts: legacy points are Sapphire rows kept in `ambient[].points[]`; observed clusters are AkuTrack position clusters of pairs Sapphire does not place in an ambient layer with that (name, base) (`candidateClusters[]`). **Ambient and candidate clusters are alternatives in the remade dungeons, not additions**: the number in brackets is how many observed clusters belong to a name that is already in `ambient` under another BNpcBase (3.3-era base vs the base the live-era observation uses). The "deduplicated" total subtracts them. Each such group is flagged `x_arr.duplicatesLegacyAmbientByName`, and every file carries `x_arr.sectionRelation` with a warning; a loader reading both sections would populate those monsters twice. The server's loader (`FieldWorld.OriginalSpawns.cs`) reads `ambient` only. Null-level placements = every cluster (the source has no level) plus legacy points whose level is 0 (none occurred). HP is null for all placements (section 5). "Distinct monsters" counts BNpcName ids.

**Server-side caution:** `FieldWorld` resolves `data/original-client/spawns/<territoryId>.json` by territory id for any id that has a file. These new dungeon, trial and quest-battle files hold encounter placements in `ambient[]` (layer names `LVD_bnpc_*`, `QB_*`), not open-world monsters; whether the server should spawn them as field monsters there is a decision for its owner.

### Territory ids (from the TC sheets, not from older notes)

Sastasha 1036 (CFC 4), Tam-Tara 1037 (2), Copperbell 1038 (3), Halatali 1245 (7, `w1d2_re`), Toto-Rak 1039 (1), Haukke Manor 1040 (6), Brayflox 1041 (8), Qarn 1267 (9, `w1d3_re`), Stone Vigil 1042 (11), Cutter's Cry 1303 (12, `w1r1_re`), Dzemael 171 (13), Aurum Vale 172 (5), Wanderer's Palace 159 (10), Castrum Meridianum 1043 (15), Praetorium 1044 (16), Ifrit 1045 / Titan 1046 / Garuda 1047 (CFC 56-58, Lv 20/34/44 per CFC). The `x_arr.contentFinderCondition` block of each dungeon carries the ContentFinderCondition id, TC name and level range. Of the ARR field maps only 180 (Outer La Noscea, `s1f6`) was missing; the other 16 exist. Quest-battle territories: 248 (QB18, MSQ), 266-269 (QB40-43, THM/BLM class quests Lv15/20/25/30), 270 (QB37), 271 (QB38), 273 (QB39), 274 (QB44), 317/318 (QB73/74, THM/BLM Lv45/50). QB ids were resolved through TerritoryType's QuestBattle column in the TC sheet.

## 2. Sources and joins (all read-only)

| Source | Tier | Used for | Join |
|---|---|---|---|
| Sapphire @620aed1 legacy export via the pack (`sapphire_legacy_layouts`, `_patrol_points`) | `legacy_layout_candidate` | `ambient[]` points: base, name id, level, position, wander, pop interval, sense, path id | Sapphire `source_zone_code` == TC `TerritoryType.Name` with a trailing `_re` removed (e.g. `s1d1` = 1036 `s1d1_re`). The export carries a territory id only for a few zones (159, 171, 172, 180, ...). README says client 3.3; build unknown |
| AkuTrack API snapshot `battle_npc_observations.jsonl.gz` (643,591 BattleNpc rows) | `observation_cluster` | positions as seen, clustered per (BNpcName, BNpcBase) | `zone_id` = TerritoryType id, `base_id` = BNpcBase, `nid` = BNpcName id (cross-check: all 26 Sapphire ambient pairs of 180 also occur in Aku with the same name and base ids). Rows have no HP, level or hostility flag; collector version and patch unknown; `_TW_7_3_verified` false on every row |
| Level sheet type 9 rows (`tw_client_placement_references`) | `client_layout` | `separate.levelSheet[]` (176 rows in 180; 1-39 per quest-battle territory; 1 in 1039) | territory id; the row has no BNpcName, the twin by instance id in Sapphire supplies one |
| Retained f1d1 `planner.lgb` BattleNPC fields (pack v3, 170 rows, 0x80 prefix fields only) | `client_layout` | 1037 `x_arr.clientPlanner.rows` | territory family 1037. Name id is 0 in every row, so they are never placed; 1 row got a name through the same instance id in Sapphire, the rest carry only `globalNameCandidates` (not a binding) |
| `hunt_mark_catalog` | - | hunt-mark pairs moved to `separate.observedHuntMarks` | BNpcName id (none occurred in this batch) |
| TC sheets BNpcName (col 0), BNpcBase (cols Behavior, Battalion, LinkRace, Rank, Scale, ModelChara; checked equal to the pack masters on all 19,201 rows), TerritoryType, PlaceName, ContentFinderCondition | `client_sheet` | names (verbatim), base existence, place names, rank/battalion hints | direct |

Not used: the pack's Mappy and HP-group tables (Mappy covers none of these territories; HP groups cover none), Sapphire hard-coded AI rules, any client scan or extraction.

### 2a. Schema notes (values that differ from the 16 field files)

Key sets equal `134.json` except `x_arr`. Value types are compared per path with the union of the 16 files by `check_spawns_arr.py`; the deviations are exactly these (all deliberate, none read by `FieldWorld.OriginalSpawns.cs`, which dereferences `territory.territoryType`, `ambient[].bnpcName/bnpcBase/groupKey/hp.value/points[]` fields): `territory.collisionBounds` and `collisionBoundsSource` are `null` in 6 files without a baked collision cache (159, 171, 172, 1245, 1267, 1303); `clientLayoutFinding.battleNpcObjectsInLevelLgb` and `.audit` are `null` (client level files not read); `ambient[].levelRange.value` is `null` when every Sapphire level of the group is 0; `hp.value` is `null` with `levelsWithoutObservation` listing the point levels (the existing meaning: levels without an HP observation); `separate.legacyOther[].bnpcName.tcName.value` / `levelSheet[].legacyTwin.tcName` may be `null` for name id 0. `candidateClusters[].clusters[].observationIds` are strings `aku:<id>` (the 16 files use Mappy's string ids); `levels` is empty for every cluster.

## 3. Rules applied

- **Names.** Every placement, cluster, hunt/non-ambient entry and planner binding carries a BNpcName id and the text of TC BNpcName column 0, verbatim. Rows with name id 0, or a BNpcName row with no TC text, are never placed: they go to `x_arr.excluded[]` (Aku) or `separate.ambientWithoutBnpcNameBinding` (Sapphire). BNpcBase, ModelChara and material variant are separate facts (`x_arr.bnpcBaseSheet`).
- **Clustering (Aku).** Greedy leader clusters of 15 m (same as the field datasets, `implementation_choice`) per (name, base), duplicates (same rounded position) dropped (counted in `x_arr.akuDuplicateRowsDropped`). Each cluster keeps `members`, `memberRadiusM`, `spreadP90M`, `extentM`, `roamCandidate` (extent at least 30 m, `implementation_choice`). Pairs that Sapphire also places in an ambient layer keep the Sapphire points as the placement and the Aku clusters under `ambient[].x_arr.observedInAku.clusters`.
- **Exclusions (Aku).** Base 0, name 0, name without text, BNpcBase missing, training dummy (BNpcName 541 木人, seen in 1036, 1037, 1039, 1040, 1041, 1044, 1267, 1303: base 11744; an assertion in the check forbids it in ambient/clusters), and pairs with `BNpcBase.Battalion != 4` that Sapphire does not place in an ambient layer (409 of 475 pairs in the 16 field files have battalion 4; hostility semantics are unverified, so this is a weak "probably allied/neutral" hint). The resulting list contains, for example, 黑渦團二等甲兵, 運貨陸行鳥, 無助的車夫 (180). All reasons and pairs are in `x_arr.excluded[]`.
- **Allies and story NPCs inside Sapphire ambient layers.** Quest-battle and dungeon layers also hold non-enemies, and battalion cannot split them (the 180 kobold groups, the Brayflox boss 阿傑特 and the Sastasha phase-2 pirates are non-4 as well). Moved out of `ambient[]` into `x_arr.excludedAllyCandidates[]` (full entry and points kept, label INFERRED, basis = name given as ally in `docs/main-scenario.md` or same layer as a documented ally): 桑克瑞德 (271), 老騎士帕帕夏恩 (271), 近衛騎士歐文 (271), 銀胄團近衛騎士 (271), 正直者 弗弗魯帕 (273), 希德 (1043). **Left in ambient but flagged `x_arr.hostilityUndecided`** (battalion != 4, no way to decide here): 尋寶的冒險者 (159, 4 entries), 帥氣的男子 (270), 第269團募緣修士 韃札 (317, 318), 孤高的卡札古・春 and 樂觀的德佐爾・梅羅克 (318), 不戰自勝的布雷福洛克斯 and 哥布林尋路人 (1041), 阿傑特 (1041), the Copperbell boss-layer groups with battalion 11/0/5 (1038), 43式迫擊砲, 魔導裝載爪 (1043), 海德林 (1044), 石塔 (1047), the 12 Amalj'aa/kobold groups (180), the phase-2 pirates (1036) and the enemy-looking quest-battle names with battalion 0 (266, 267, 269: the 可可 bosses and 強壯的劍術士). Per-file counts are in `summary.json` (`hostilityUndecidedGroups`).
- **Hunt marks and FATE.** 180 has three hunt-mark pairs (巫刻獵鷲 B, 角祖 A, 牛頭黑神 S; 210 Aku rows), moved to `separate.observedHuntMarks` (the catalog's name id is an int equal to Aku `nid`; 0 rows match in the other 29 territories). Aku BattleNpc rows have no FATE id: FATE-only monsters in 180 are recognised only through Sapphire FATE layers (`separate.legacyFate`, 29 rows). The 1-2 row Aku-only groups in 180 (護領鵜鶘, 首領螳螂, ...) cannot be told apart from FATE, leve or event spawns.
- **Dungeon grouping hints.** `x_arr.packs[]`: single-linkage at 12 m (3D, `implementation_choice`), separately for the legacy points (`...:legacy:packNNN`) and the observed clusters (`...:obs:packNNN`); each placement carries `x_arr.packId`. Boss hint: `INFERRED` from the Sapphire layer name (`boss`, `mboss`) and/or `BNpcBase.Rank >= 2`. Rank semantics are unverified; e.g. in Sastasha the hint lands on 麥迪森船長 (rank 6), 銳牙夸爾 (rank 6) and 海虎牙 鄧恩 (rank 2), which agree with the dungeon's bosses, but this is a plausibility check by name, not evidence.
- **Level / HP.** Level only from the Sapphire row (3.3-era value, `legacy_layout_candidate`); never from Aku. HP is `null` with an explanatory note everywhere. The server's `implementation_choice` level/HP rules remain the fallback; the CFC level range per dungeon sits in `x_arr.contentFinderCondition`.
- **Collision bounds.** Taken from `state/conversion-cache/territories/<bg>/collision/manifest.json` where the project already baked it (24 of 30: 180, 248, 266-271, 273, 274, 317, 318, 1036-1047), otherwise `null` (159, 171, 172, 1245, 1267, 1303); positions are checked against bounds only where they exist (0 outside).

## 4. Comparison of the sources (measured)

| id | Sapphire rows | Aku rows (dedup dropped) | Aku pairs also in Sapphire | Aku-only pairs | same name, other base | nearest-Sapphire-point median / p90 (m) | excluded reasons |
|---|---|---|---|---|---|---|---|
| 180 | 365 | 2234 (29) | 26 | 10 | 0 | 5.13 / 28.26 (n=1541) | battalion_not_4_and_not_in_a_legacy_ambient_layer 328 |
| 159 | 90 | 780 (40) | 25 | 0 | 0 | 9.99 / 36.57 (n=740) | - |
| 171 | 69 | 0 (0) | 0 | 0 | 0 | None / None (n=0) | - |
| 172 | 108 | 0 (0) | 0 | 0 | 0 | None / None (n=0) | - |
| 1036 | 103 | 1098 (79) | 36 | 0 | 0 | 12.52 / 46.67 (n=941) | bnpc_name_row_without_tc_text 72, training_dummy_by_name 3, bnpc_base_zero 3 |
| 1037 | 78 | 985 (74) | 17 | 0 | 0 | 10.27 / 36.0 (n=910) | training_dummy_by_name 1 |
| 1038 | 68 | 531 (58) | 10 | 4 | 3 | 7.7 / 28.02 (n=402) | battalion_not_4_and_not_in_a_legacy_ambient_layer 15 |
| 1039 | 117 | 916 (25) | 14 | 1 | 0 | 46.68 / 164.45 (n=871) | bnpc_name_zero 2, training_dummy_by_name 1 |
| 1040 | 89 | 726 (49) | 12 | 4 | 4 | 8.01 / 29.16 (n=634) | training_dummy_by_name 5 |
| 1041 | 81 | 1310 (60) | 23 | 2 | 2 | 11.29 / 33.81 (n=1228) | training_dummy_by_name 6 |
| 1042 | 74 | 948 (52) | 6 | 4 | 2 | 5.68 / 27.67 (n=695) | - |
| 1043 | 180 | 771 (75) | 0 | 22 | 21 | None / None (n=0) | bnpc_name_row_without_tc_text 62, bnpc_base_zero 2, battalion_not_4_and_not_in_a_legacy_ambient_layer 30 |
| 1044 | 112 | 769 (149) | 0 | 22 | 18 | None / None (n=0) | bnpc_base_zero 2, training_dummy_by_name 1, battalion_not_4_and_not_in_a_legacy_ambient_layer 30 |
| 1245 | 135 | 931 (13) | 7 | 8 | 8 | 13.73 / 30.5 (n=783) | - |
| 1267 | 76 | 686 (31) | 9 | 7 | 7 | 7.18 / 36.41 (n=589) | training_dummy_by_name 4 |
| 1303 | 102 | 595 (0) | 15 | 10 | 10 | 7.74 / 50.06 (n=503) | training_dummy_by_name 1 |
| 1045 | 3 | 21 (6) | 3 | 0 | 0 | 2.01 / 15.02 (n=15) | - |
| 1046 | 3 | 65 (4) | 3 | 1 | 0 | 13.69 / 25.56 (n=47) | - |
| 1047 | 8 | 130 (13) | 5 | 0 | 0 | 33.98 / 49.54 (n=117) | - |
| 248 | 1 | 1 (0) | 1 | 0 | 0 | 0.0 / 0.0 (n=1) | - |
| 266 | 10 | 19 (0) | 5 | 0 | 0 | 3.59 / 13.19 (n=19) | - |
| 267 | 4 | 10 (0) | 3 | 0 | 0 | 2.36 / 14.3 (n=10) | - |
| 268 | 7 | 10 (0) | 3 | 0 | 0 | 0.0 / 17.1 (n=10) | - |
| 269 | 8 | 9 (0) | 6 | 0 | 0 | 0.0 / 0.0 (n=9) | - |
| 270 | 8 | 14 (0) | 3 | 0 | 0 | 5.95 / 23.33 (n=14) | - |
| 271 | 39 | 73 (0) | 13 | 0 | 0 | 6.46 / 16.54 (n=53) | bnpc_name_row_without_tc_text 20 |
| 273 | 5 | 8 (0) | 4 | 0 | 0 | 0.0 / 7.41 (n=8) | - |
| 274 | 3 | 12 (1) | 3 | 0 | 0 | 3.5 / 10.49 (n=11) | - |
| 317 | 39 | 26 (0) | 5 | 0 | 0 | 0.36 / 12.95 (n=26) | - |
| 318 | 10 | 29 (0) | 8 | 0 | 0 | 4.85 / 14.05 (n=29) | - |

- **Axes.** Median distance from an Aku observation to the nearest Sapphire point of the same pair is 0-14 m everywhere there is overlap, 33.98 m in Garuda 1047 and 46.68 m in Toto-Rak 1039 (multi-floor map, or a later layout; unresolved). Same-pair distance does not give a density.
- **1043 Castrum Meridianum / 1044 Praetorium: no (name, base) pair is common to Sapphire and Aku.** The BNpcName ids are the same (most Aku-only pairs have a Sapphire ambient entry with the same name and another BNpcBase; the column "same name, other base" above gives the counts), so the live-era observation uses other BNpcBase rows than the 3.3 export. Positions of the two sources were therefore never compared there. The same pattern, weaker, appears in 1245, 1267, 1303, 1040 and 1038. Whichever BNpcBase the installed client uses for these placements is unknown; both are listed and the model generator should cover both.
- **171 Dzemael and 172 Aurum Vale have no Aku rows** under these ids; only the Sapphire layout exists. Their Sapphire rows include 42 gimmick-layer rows in 172 (kept in `separate.legacyOther`).
- **Version.** The Sapphire export is 3.3-era and the Aku collector patch is unknown; the remade dungeons (`*_re`) may have different layouts from both. Do not read agreement as proof.

## 5. Gaps (per source, not filled)

- No HP source for any of these territories (the community HP-group table covers the 16 field maps and some later territories only). No level for observed clusters; no verified respawn, aggro, leash or patrol path (patrol: 156 ambient/legacy points name a server path id; the pack's path export resolves 145 and misses 8 (the remaining ids belong to non-ambient groups); resolved paths are in `points[].patrol.points`, per-territory numbers in `comparison-arr.json` `patrolPaths`; patrol positions are as unverified as the points).
- Client layout: not measured here. The pack (v3) states only two `planner.lgb` files hold BattleNPC objects (f1d1, 170 rows with name id 0; the w1f2 planner, 12 rows) and that no other dungeon level file has any; this was not re-checked. 169 of the 170 f1d1 rows therefore have no BNpcName (only candidates), so Tam-Tara's placements come from Sapphire and Aku.
- Hard-mode dungeons (387, 373, 349, 360, 362, 361, 363, 365, 367, 188, 189, ...), Snowcloak 1062, the primal extreme and hard trials and the later quest-battle territories were not built.
- Verified in the client: nothing.

## 6. Model coverage

`work/spawn-data/missing-models.json` lists the BNpcBase ids that occur in the new datasets (ambient, moved-out allies, observed, non-ambient, hunt, legacy `separate`, Level rows, planner) and are absent from `data/original-client/bnpc-models.json`: 540 of 563 distinct bases (ModelChara, scale and the territories/names that use each base are in the file). It is a to-do for rerunning `work/original-client-run/sheets/gen_bnpc_models.py` (not edited). Some of the 540 occur only in `x_arr`/separate lists, not in ambient placements.

## 7. Checks

`python -I -B -X utf8 work/spawn-data/check_spawns_arr.py --selftest` (venv python `work/original-client-study/venv/Scripts/python.exe`): 30 files, 0 issues; the self-test mutates a copy (changed name, bad tier, duplicate instance id, count mismatch, key outside `x_arr`, unknown base, invented HP) and requires each to be rejected (7/7); the new dummy/ally/battalion-flag/section-relation/value-type rules were exercised by real findings during the build (observation ids typed int, null names) but have no negative self-test. It checks: name == installed TC BNpcName column 0 (the rule of `tools/job_audit/check_enemy_names.py`, which reads fixed config paths and cannot take these files, so an equivalent check was written; it was not run on them), BNpcBase exists, key-set parity with `134.json` apart from `x_arr`, unique instance/cluster ids, allowed tiers, no unnegated "official", finite positions inside cached bounds, level/HP discipline, labels on boss hints and bindings, no training dummy or documented ally in ambient, a `hostilityUndecided` flag on every non-battalion-4 ambient group, consistent section-relation markers, and value types per path against the union of the 16 field files (documented deviations only). `tools/original-client/check_spawns.py` was not run on the new files (it requires a matching server `spawns.json` and bounds for every file).

## 8. Rebuilding

```
work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/spawn-data/build_spawns_arr.py [territoryId ...]
work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/spawn-data/check_spawns_arr.py --selftest
work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/spawn-data/make_doc_tables.py
```

The builder refuses to overwrite a file it did not write.


## 2026-12-06 位置調整

副本、討伐戰與任務戰鬥的 29 個檔案已移到 `data/original-client/spawns/encounters/`。原因：伺服器會把 `spawns/<territoryId>.json` 自動當成野外怪載入，而這些檔案是遭遇戰配置（且部分檔案的 `candidateClusters` 與 `ambient` 重複同一批怪），需要另寫副本載入規則後才能使用。野外圖 `180.json` 留在原位。`work/spawn-data/` 的產生與檢查程式若重跑，輸出路徑需相應調整。
