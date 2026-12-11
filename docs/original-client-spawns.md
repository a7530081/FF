# Original-client field monster spawns (ARR open-world maps)

Owner: `tools/original-client/` (`audit_client_layout.py`, `build_spawns.py`, `check_spawns.py`). Data: `data/original-client/spawns/<territoryId>.json` for the 16 ARR field maps 134, 135, 137, 138, 139, 140, 141, 145, 146, 147, 148, 152, 153, 154, 155, 156, plus `_client-layout-audit.json` and `_comparison.json`. Built 2026-12-06.

Everything here is an engineering check of data files. No monster was spawned in the original client from this dataset; the server (`FieldWorld.cs`) still reads `state/conversion-cache/territories/<bg>/spawns/spawns.json`, not these files.

## 1. What the installed TC client contains (measured)

Question: do the TC level files of the field maps hold monster (BattleNPC) placements?

**Answer: no, for ambient field monsters. The format supports BattleNPC records, but every level file the field maps load lists none. The `LVD_BNPC*` and `LVD_NM*` layers exist as empty shells.** One exception is a 12-object test layer, described below.

Evidence for 140 (w1f1), 141 (w1f2) and 145 (w1f3). Each `<bg>.lvb` was fetched alone through `AssetBridge --raw` (install read-only, no scan) and lists exactly six LGB files: `bg`, `planevent`, `planlive`, `planmap`, `sound`, `vfx` (all under `bg/ffxiv/wil_w1/fld/<bg>/level/`). Only the w1f3 LVB also lists `planner.lgb`; the planner files of w1f1 and w1f2 exist in the install but their LVBs do not reference them. Each LVB also references `<bg>.lcb` and `<bg>.svb`. Every LGB was hashed and its objects counted by type (`tools/scene_bridge/lgb_probe.py`, type 9 = BattleNPC, which agrees with SceneBridge/Lumina where they overlap).

| Territory | LVB bytes / sha256 (prefix) | bg | planevent | planmap | planlive | sound | vfx | planner |
|---|---|---|---|---|---|---|---|---|
| 140 w1f1 | 1,338 / 13170776 | 885,090 / bef96dec, 0 BNPC | 94,169 / c237c0fb, 0 | 39,600 / ef1c98a7, 0 | 2,062 / a22cef95, 0 | 30,113 / 64d86a66, 0 | 3,203 / 53ea85b9, 0 | 312 / 0f061a09, 0 (3 layers, no objects) |
| 141 w1f2 | 1,223 / 4191ce72 | 781,236 / cd3bdbe7, 0 | 72,526 / bdbf3e75, 0 | 32,634 / 4a751bfb, 0 | 1,651 / c787f428, 0 | 17,960 / b26e2b47, 0 | 6,469 / 33facad7, 0 | 5,304 / b4b5b911, **12** (layer `LVD_benchmark_01`) |
| 145 w1f3 | 1,242 / 974558fc | 897,880 / 088d2c33, 0 | 84,991 / 517f12dc, 0 | 26,961 / f7be22bb, 0 | 1,621 / d361699b, 0 | 31,995 / 41381c16, 0 | 3,085 / 8f7807f5, 0 | 220 / a9dfd5d6, 0 (2 layers, no objects) |

Full 64-character hashes are in `_client-layout-audit.json`.

- **Empty shells.** In planmap, w1f1 has `LVD_BNPC_01`-`04`, `LVD_BNPC_05_boss`, `LVD_BNPC_06` and `LVD_NM_01`; w1f2 has `LVD_BNPC_01`-`03`, `LVD_NM_01` and `LVD_ec061_BNPC`; w1f3 has `LVD_BNPC_01`-`03` and `LVD_NM_01`. All declare 0 objects. (Non-empty layers whose names contain BNPC hold only CollisionBox, EventObject, EventRange or PopRange objects: 138 `LVD_BNPC_06`, 152 `LVD_BNPC_Str_Syl_01`, 154 `QST_BNPC_001`.)
- **PopRange carries no monster reference.** SceneBridge dump of all PopRange objects (40 in w1f2, 33 in w1f1, 38 in w1f3): the only native fields are `PopType` (always 1), `Index` (0) and `InnerRadiusRatio` (0), plus relative vertices. No id.
- **EventNPC is ENpc, not monster.** 550/433/366 EventNPC objects in w1f1/w1f2/w1f3 carry ENpcBase ids 1,001,796+ (the 433 in w1f2 include 12 older-format ids 10033-10049 in the planner benchmark layer; see below). No BNpcBase-range id is used.
- **`.svb` is not a monster list.** `<bg>.svb` (SVB1 header + 12-byte entries: instance id, u32, float; sizes match exactly: 7,793 / 7,140 / 7,927 entries) holds ids of BG, SharedGroup and EventObject instances (99.8-99.99 % of the ids are objects of the bg/planevent/planmap/vfx LGBs). 0 of the Sapphire instance ids (457 / 679 / 504) appear in it, and 0 appear as an object id in any LGB.
- **The 12 benchmark BattleNPCs (w1f2 planner, `LVD_benchmark_01`).** Measured: instance ids 1368411-1368442, BNpcBase 2 / 14 / 26 (4 each), NameId 0, positions near (-66, -12.6, -8.8). This file uses a third, older layer layout (`file32+chunk8+layerheader2c`, reversed in docs/territory-pipeline.md); RelativePositions read as NaN, so Level (0), PopInterval (0), MoveAi, WanderingRange (10), NormalAI and ServerPathId are **unverified** readings. NameId 0 means no BNpcName binding is possible, so these stay test placements and are not in the dataset.
- **Other maps.** For all 16 maps the cached SceneBridge layers (bg, planevent, planmap, planlive, and planner where present) contain 0 BattleNPC markers in total. Sources and hashes are recorded per file in `_client-layout-audit.json` (`cachedLayers`). The raw read of sound/vfx/lvb/svb/lcb was done for 140/141/145 only; for the other 13 maps sound.lgb and vfx.lgb were not read (pending, low risk).
- **Different 7.x data in the client does exist for other things**: the Level sheet (type 9 rows, quest/event BNPC placements; section 3) and the BNPC layouts of dungeons (docs/territory-pipeline.md, f1d1 planner: 170 BattleNPC, NameId 0).
- **Not done.** The pack's LayoutAudit tool (Lumina-based) was neither built nor run: the project's own SceneBridge/AssetBridge did the single-file reads. Its description matches what was found: the parser supports BattleNPC, the files hold none.

Inference: the 7.x client no longer ships field-monster placements in these maps (they moved server-side), so every ambient placement below is a candidate from outside the client. Not proven; absence in the files listed is.

## 2. Sources and tiers

| Tier | Meaning | Used for |
|---|---|---|
| `client_layout` | read from the installed client | only the Level-sheet rows in `separate.levelSheet` (not LGB layout). Ambient entries: none |
| `legacy_layout_candidate` | raw value of the old PS3-era export, Sapphire @620aed1 (README: client 3.3) | base id, name id, level, position, rotation, wander range, pop interval, nonpop, sense/active type, server path id, link data |
| `observation_cluster` | Teamcraft Mappy observations | clusters of seen positions for monsters that have no legacy ambient entry; observed max HP |
| `implementation_choice` | project interpretation, the only place the server may need decisions | respawn seconds, wander radius in metres, aggro text, cluster radius (15 m) |
| `client_sheet` (label, not a placement tier) | plain TC sheet lookup | BNpcName text, BNpcBase row existence |

Nothing is labelled official or verified. Sapphire's hard-coded rules (20 s idle wait, 40 m leash, 75 degree vision cone, level-difference shrink) are not adopted and not stored.

The project's existing `spawns.json` tables and the pack's `sapphire_legacy_layouts` are **one source reached by two paths**: same file sha256 for every one of the 16 maps, same instance ids and same ambient pairs. Independent evidence is only Mappy, the Level sheet and the client layer-id match.

## 3. File schema

Top level: `schemaVersion`, `tool`, `generated`, `territory` (id, bg, place name, collision bounds and their source), `status`, `clientLayoutFinding`, `sources`, `fieldProvenance` (path pattern to source and tier), `ambient`, `candidateClusters`, `separate`, `counts`.

- `ambient[]` (one per BNpcName + BNpcBase pair that Sapphire places on `LVD_BNPC*` layers):
  - `groupKey` `<territory>.ambient.<name>.<base>`; `bnpcBase`, `bnpcName.id`, `bnpcName.tcName`, `levelRange`: each `{value, source, tier}`. `tcName` is read from the installed TC BNpcName sheet, column 0.
  - `points[]` (one per legacy instance): `instanceId`, `position` [x, y, z] (world, Y up), `rotationRad`, `level`, `layer`, `layerGroupId`, `wanderingRangeRaw`, `popIntervalRaw`, `nonpopRaw`, `invalidRepopRaw`, `horizontalPopRangeRaw`, `aggroRaw` (`activeType`, `sense`, `senseRange`, `senseRangeRate`, `senseTerritoryRange`), `moveAiRaw`, `normalAiRaw`, `behaviorTerritoryRangeRaw`, `serverPathId`, `linkRaw`, `dropItemRaw`, `qualityFlags`, `sourceRow`; `patrol` when a server path id is set (`points` is null when the path export lacks it). Every point field is tier `legacy_layout_candidate`, source `sapphire_33_reference`, as stated once in `fieldProvenance`.
  - `interpreted`: `respawnSeconds`, `wanderRadiusM`, `aggro`, each `{byRawValue | byAssumedValue, tier: implementation_choice, rule}`.
  - `hp`: `{value: [{level, distinctMaxHp, minMaxHp, maxMaxHp, records, sourceFlags}], levelsWithoutObservation}`, tier `observation_cluster`. Joined on (territory, base, name, level, fate 0). A level without a group stays null/listed, never filled.
  - `observedInMappy`: row count and levels.
- `candidateClusters[]`: Mappy-only pairs (fate 0, no quality flag that voids identity, not a hunt mark, not Sapphire-non-ambient). `groupKey` `obs:<territory>:<name>:<base>`; `clusters[]` with `clusterId` `obs:<t>:<base>:<name>:<n>`, `centroid`, `members`, `memberRadiusM`, `levels`, `observationIds`; `wanderRadiusM`, `respawnSeconds`, `aggro` are null with source; `hp`.
- `separate` (never ambient): `legacyFate`, `legacyQuest`, `legacyGuard`, `legacyTrainingDummy`, `legacyOther` (group keys as in `tools/territory/build_spawns.py` `categorize`), `ambientWithoutBnpcNameBinding`, `levelSheet` (Level type 9 rows, tier `client_layout`, with their legacy twin by instance id; the row carries no BNpcName), `observedHuntMarks` (pairs found in `hunt_mark_catalog`), `observedPairsOnlyInSapphireNonAmbient`, `observedFateRows` (Mappy rows with a FATE id; counts only).

Excluded Mappy rows: duplicates, zero or unknown name, zero level, zero base, non-positive HP (counted in `_comparison.json` `droppedByFlag`). Rows with `hp_above_int32_review` keep their position and lose nothing; their HP group keeps its source flag.

## 4. Comparison (measured, per `_comparison.json`)

All 16 maps: Sapphire 7,544 rows; ambient name/base pairs 475; Level type 9 rows 1,342; Mappy rows 8,492 of which 537 have a FATE id and 7,276 are kept.

- **Project server table vs Sapphire:** identical for all 16 (same file sha256, same instance ids, same ambient pairs and counts). Not independent.
- **Client layer ids vs Sapphire groups:** a Sapphire group id equals a client layer id in 100 % of the cases where the id exists in the client; the name then also matches. Matches per map (groups total): 140 35/35, 141 29/30, 145 44/45, 134 30/31, 135 30/31, 137 37/37, 138 67/67, 139 21/21, 146 61/61, 147 21/21, 148 44/45, 152 56/58, 153 44/46, 154 37/39, 155 77/77, 156 32/32 (the unmatched groups have no layer with that id in the cached layers, never a different name). This shows the legacy export used the same layer ids, not that its positions or counts are current.
- **Level sheet vs Sapphire (instance id equal):** 988 of 1,342 rows have the same id in Sapphire; 973 of them have the same BNpcBase and 15 do not (154: 12, 155: 3; e.g. row 4890723 sits on Sapphire quest group `QST_BanIxa101` with another base). Position distance: median 0.0 m, maximum 24.3 m (155). The 354 unmatched rows are not in the legacy export (for 140, the 9 rows have instance ids above 6.8 million, per docs/territory-spawns.md; the other maps were not classified).
- **Mappy vs Sapphire, same (base, name) pair:** all 475 ambient Sapphire pairs but 21 are observed (21 never observed: 138 17, 145 2, 146 1, 154 1). For the 6,738 observations of paired monsters, the nearest Sapphire point of the same pair is at median 3.5-4.0 m per map (p90 5.4-5.9 m); 6,709 are within 30 m, 8 beyond 100 m (146: 5, 153: 2, 155: 1). The observed level lies inside the Sapphire level range for all but 14 rows (146: 6, 153: 7, 155: 1). The tight distances show the axes are right and Mappy and Sapphire describe the same spots; they do not give a density (Mappy dedupes per session).
- **In one source only (ambient candidate pairs):** 143 Mappy-only pairs became 295 observation clusters (140: 28 pairs/88 clusters, 145: 22/49, 155: 24/49, 146: 19/39, 156: 17/23, 137: 9/16, others fewer; 138 and 141 none). 24 Mappy pairs are hunt marks and 89 are in Sapphire only in FATE/quest/other groups; both are moved to `separate`. 167 Mappy pairs are absent from Sapphire altogether (includes the hunt marks and clustered pairs).
- **Patrols:** 13 ambient points (146: 7, 148: 3, 153: 2, 156: 1) carry a server path id; none of those paths is in the pack's path export (`patrol.points` is null). One more id in 152 belongs to a FATE group. No other map sets a path id.
- **Names:** every ambient and observed name equals the installed TC BNpcName text; 0 differences against the pack's snapshot text.

## 5. HP

HP is observed maximum HP per (territory, base, name, level, fate 0) from `stats_monster_hp_context_groups_community` (Mappy). It is not a player-formula value, not a spawn parameter, and has no sample count or patch. Levels without a group stay null.

## 6. Checks

`python -I -B -X utf8 tools/original-client/check_spawns.py` validates every entry: displayed name equals the installed TC BNpcName row, BNpcBase row exists, positions are inside the baked collision bounds (+2 m), instance ids and cluster ids are unique, tiers are in the allowed set, no unqualified use of "official", ambient groups equal the server's current `spawns.json` (pairs and counts). It was verified to reject a changed name, an out-of-bounds position, a duplicate instance id and a wrong tier. Result: 16 maps, 0 issues.

`tools/job_audit/check_enemy_names.py` was not run for these files: it reads fixed paths (config/dungeons, field-hunts, job trials, quest battles, `state/conversion-cache/**/spawns.json`) and writes `evidence/enemies/tc-display-names.json`; it does not see `data/original-client/`. `check_spawns.py` repeats its rule (name equals BNpcName column 0). The Sapphire groups behind these files are the same ones the existing check already covers through `spawns.json`.

## 7. Gaps (per territory, what is still missing)

- All 16 maps: no client placement for ambient monsters; no verified respawn unit or value; no aggro or leash rules from a TC source (sense numbers are legacy values with project interpretation); no skill list per monster; no drop table; no EXP values; patrol paths only partly exportable. Quest/FATE spawn conditions are not modelled.
- 140/141/145: FATE and NM groups exist in the legacy file only as listed in `separate`; 140's named monsters (hunt marks 2) and NM/boss layers have no placement at all.
- 138, 141: no Mappy-only pairs (nothing to add from observation). 138: 17 of 52 ambient pairs never observed.
- Not verified in the original client: nothing was run there. Level or HP differences between 3.3-era export and 7.3 are unknown.

## 8. Rebuilding

```
python -I -B -X utf8 tools/original-client/audit_client_layout.py --raw --scratch <scratch dir>
python -I -B -X utf8 tools/original-client/build_spawns.py [territoryId ...]
python -I -B -X utf8 tools/original-client/check_spawns.py
```

`--raw` reads single files through `tools/engine_route/AssetBridge/bin/Release/net10.0/AssetBridge.dll --raw` and `work/scene_bridge_variant/out/SceneBridge.dll` (both .NET 10, `work/engine_route/dotnet10/dotnet.exe`); run `dotnet build-server shutdown` afterwards. The pack folder and the install are read-only inputs.
