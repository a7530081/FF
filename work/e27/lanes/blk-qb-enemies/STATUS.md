# Lane blk-qb-enemies: BNpcName bindings for the enemies of the 2.x solo quest battles

Date 2026-12-12. This is a blocker lane. Only this folder was written. No game, server or listener was started. Only read-only git and `git apply --check` were used, and the trial apply was done in a scratch repo outside the tree. No archive was rescanned and nothing was downloaded. The nj4h96 index was opened read-only for one short query (`scenes` rows for w1f2).

## Deliverable
- `blk-qb-enemies.patch` adds 2 new files. `git apply --check` from the repo root at HEAD 990d16b7 returned rc 0. sha256 9df5b5dbe420fbf30e69c8bfc68ca9146afdbd2116779b689f72876d8b5b8412. The files:
  - `data/original-client/quest-battles/blk-qb-enemies/enemy-bindings.json` (schema `blk-qb-enemy-bindings/1`). It has flat rows keyed by `(questBattleId, levelRow, param)`. Key on all three: `(qb, levelRow)` alone is not unique for QB30 4081081 and QB94 5047099-5047101. Each row carries `bnpcNameId`, the TC `name`, `status`, `matchLevel`, `nameplateCheck: OPEN`, the Sapphire candidate, a summary of the observations, `helperLike`, `questTextHit`, the spec section 5 fields `evidenceTier` and `evidencePaths[]`, and notes. A copy of every referenced observation row is stored under `observations` (id, uuid, zone, base, nid, xyz, lastSeen, record sha256, sourceClass; the checker asserts `battle_npc_api_observation` for every one). The file sits in a subfolder, so the top-level `quest-battles/*.json` readers do not load it.
  - `tools/quest-battles/blk_qb_enemies/check_blk_qb_enemies.py` is the checker. Its modes are default (with sheets), `--no-sheets`, `--rescan` (re-reads the AkuTrack gz) and `--selftest` (7 mutations).
- `build_blk_qb_enemies.py` is the lane-only generator. It is not in the patch and writes only to `stage/` or `--out`.
- `run-check.txt` holds the output of the final checker run.

## What was run (MEASURED)
- The generator ran with the venv python and `-I -B -X utf8`. It produced 1589 rows across 98 battles: the 96 project QB files with enemy layouts plus QB87 and QB88 from the TC QuestBattle sheet. QB53 has 0 Level-row placements. 5060, 5061 and 5063 are InstanceContent and out of scope.
- `check_blk_qb_enemies.py --selftest --rescan` ran in `stage/`: issues 0, all 7 mutations caught, rc 0 (`run-check.txt`). The same checker with `--selftest` ran in the scratch apply of the patch: issues 0, rc 0. The applied JSON is identical to the stage copy apart from line endings (autocrlf).
- Not run: `tools/job_audit/check_enemy_names.py`. It reads the job-trial routes, not quest battles, and writes a report file (line 156), so running it would write into the main tree.

## Layout search (placement-name in client scene files)
- nj4h96 `index/assets.sqlite` `scenes`, read-only. All LGB scene JSONs under `.../fld/{f1f1,w1f1,s1f1,w1f2}/level/` were checked (bg, planevent, planlive, planmap, planner where present, sound, vfx). None contains the Level ids 3869528, 3872242, 4082418, 4077147 or 4077151, and none has a `BattleNPC` object type (MEASURED). This matches docs/research-sources.md: client scenes hold no quest-battle BNPC layout. The name therefore comes from the observation source below.

## Evidence chain per row
- Placement (MEASURED-local): TC Level row → X/Y/Z, `Object` (= BNpcBase) and `Territory`. The checker re-reads this from the installed sheet.
- Base (MEASURED-local): TC BNpcBase → ModelChara. This is kept separate and never used to decide a name.
- Name (REF-observation): AkuTrack public object observations (`work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz`, sha256 f5d351fa…78bb). These are BattleNpc rows with `zone_id` = TerritoryType, `base_id` and `nid` (BNpcName), seen in the international client in 2025-12..2026-12. The source is independent of the Sapphire 3.3 layout. The pack itself says `TW_7_3_verified: false`.
- Display text (MEASURED-local): TC BNpcName.Column0, copied verbatim. A row is never bound to an empty text.
- Soundness: no bound `position` row has more than one observed NameId for its base at more than 1 m (MEASURED).
- Rule: a row is `bound` in one of two ways.
  - `position`: the nearest observation of the same base inside the battle territory lies ≤ 5 m from the Level row, and no observation with another NameId lies within +1 m.
  - `territory-base`: every observation of that base in the territory has one NameId, and that NameId equals the Sapphire candidate.
- In every row `nameplateCheck` is OPEN. Nothing was seen in the TC client.

## Results (MEASURED from the generated file)
- **Enemies: 1331.** 1234 are bound (1166 position, 68 territory-base), 18 candidate and 79 open.
  - Sapphire and the observation agree on 979 bound rows.
  - 247 bound rows have the observation as their only name source. 239 of them are in QB90-101, which had no name source before.
  - 8 bound rows replace the Sapphire name (QB78, below).
  - On 165 bound rows the TC name also appears in the quest's own text sheet (corroboration only).
- **Allies: 174 BNpc**, 167 bound and 7 open. 84 ENpc rows (`ally-enpc`) are open by definition, because no BNpcName applies to an ENpc.
- In 90 of 98 battles every non-helper enemy is bound. This includes QB37, QB18, QB15 and QB29.
  - QB37 (MEASURED observation): boss 945 布蘭伽 at 0.0 m from Level 4077147. All six adds are 942 布蘭伽的隨從, at 0.0 to 4.5 m. The ally 883 is 1377 帥氣的男子, also at its Level position.
- **The three known conflicts (QB15, QB18, QB29: 30 vs 750) are resolved to 30 泥土魔像.**
  - In zones 225, 248 and 272 base 549 is observed only with NameId 30. The nearest observations are 0.46 m (QB15, 3 observations), 0.0 m (QB18, a single observation) and 0.0 m (QB29, 3 observations) from the Level rows.
  - NameId 750 is not observed in any of the three zones.
  - 750 `？？？？` is kept as `scriptTalkName`: QuestBattle param BNPC_NAME_01 and the MASKEDMAGUS speaker label (plan section 3).
- **New conflict found: QB78** (base 1599, 8 rows). Sapphire gives 174 守衛軍狼. 13 observations at 0.0 to 3.5 m give 653 雪地白狼. The rows are bound to 653, and 174 is recorded as a superseded REF in `notes`. INFERRED: the name row was changed after 3.3.
- **QB87 and QB88** (relic battles, not in the project files):
  - The Level-row bases are observed in TerritoryType 368 `r1f1_battle` (CFC 74) and 369 `w1d2_battle` (CFC 75), at 0.4 to 2.2 m from the Level XYZ. TC Level.Territory 333 and 334 are empty rows.
  - Names: 2162 死化奇美拉, 1848 嘈雜的噪音, 2161 海德拉, 656 雙足飛龍.
  - These rows stay `candidate`, because the arena is INFERRED. Recorded in `qb8788Arena`.
- **QB53:** the 18 params are not Level rows, so per-param binding stays OPEN. The territory-288 observation set (10 base/name pairs, for example 2075 → 1493 先知 克・莉霞) is recorded in `qb53`.

## Remaining OPEN / candidate (enemies)
- **QB22** INIT_POP_01 and INIT_POP_02 (base 639): no observation, and the Sapphire name is 0. Web: https://consolegameswiki.com/wiki/On_Holy_Ground identifies the quest (On Holy Ground, GLA Lv25) but lists no enemies, so nothing was bound.
- **QB57** INIT_POP_3_THM_01 (base 1584): the Sapphire candidate is 68 嘆息之風精靈. The only observations of this base are 69, at 52 m from the row near the wave-1 rows. Kept OPEN, because a base can carry different names per placement.
- **QB58** INIT_POP_3ST_05 (base 1979): Sapphire only (蜥蜴人弓手), not observed, so it is a candidate.
- **QB90, QB91, QB92**: 8 rows whose single observed NameId sits 5.3 to 31 m from the row, so they are candidates (for example 受雇的弓術士 and 黃衫隊警備兵). The QB100 FIXED_POINT helper is also a candidate.
- **Helpers (79 open)**, for example the QB23/36/38 NOTAR rows, QB97/100 TARGET rows and QB76 KEEP_TARGETING: they are observed with NameId 108 or 0, and the TC text is empty. These are probably untargetable actors (INFERRED). No name is displayed for them.
- 33 bound rows are `helperLike` (for example the QB100 TOUMEI_RAITON rows, observed as 3172 無明之月海). Consumers should not count them as kill-wave enemies without a source.
- Not bound anywhere: level and HP, wave order and enemy actions (no source in this lane).
- OPEN for every row: the client nameplate check (wp-quest-battle.md L-5).
