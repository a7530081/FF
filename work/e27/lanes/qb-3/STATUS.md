# Lane qb-3: quest battles part 3 of 4 (QB52-QB75)

Date 2026-12-12. Patch lane. Nothing in the main tree was changed. Outputs live only in this folder.

## What it does
It adds inert data files for the 24 battles of part 3 of `work/e26/plan/questbattle-enemies.md` section 2, plus a checker. Each file holds the territory, CFC, level sync, time limit, PopRange start candidates, the quests and the quest step the battle belongs to, the displayed objective text, enemy and ally placements and victory/defeat conditions. The enemy rows follow the row schema of `work/e26/specs/wp-quest-battle.md` section 5: param, levelRow, `base.bnpcBaseId`, bnpcNameId, evidenceTier, evidencePaths, status. Placement evidence (`placementEvidence`, always null) is kept apart from BNpcBase/ModelChara (`base`, model and battalion only). Every battle is `status: closed`. No entry code was written.

Part split (MEASURED from the plan): section 2 has 97 `### QB` headers. Four parts, as even as possible with the larger part first, give 25/24/24/24. Part 3 is headers 50-73: QB52, 53, 54 ... 75 (plan lines 1134-1670).

## Files
- `qb-3-quest-battles.patch`: new files only. `git apply --check` passes from the repo root (exit 0). It contains 26 files and 23379 lines:
  - `data/original-client/quest-battles/e27-3/qb-<52..75>.json` (24)
  - `data/original-client/quest-battles/e27-3/register.json`: the list the integrator merges. It records the part rule, files, territories, quests and per-battle counts. No shared list or index is edited.
  - `tools/quest-battles-e27/check_qb_e27_3.py`: the checker. It has three modes: default (structure plus TC sheets), `--offline` and `--selftest` (six mutations, each must be caught).
- `build_qb_e27_3.py` (lane only, not in the patch): the generator. It reads everything read-only and writes only to `--out`.
- `make_patch.py` (lane only): builds the new-file diff from the scratch tree.

## Switch
None needed. Nothing loads `quest-battles/e27-3/` until the integrator registers it. Even after that, every battle is `closed` and every enemy is `candidate` or `open`, never `bound`. The spec's gate (`QuestBattleInstanceHost` spawns only `status: bound`) therefore spawns nothing. `names=candidate` (a test aid) is the only way to see candidates. The checker fails if a battle is not closed while any enemy, ally or the prompt is unbound, and also if a row is `bound` without `placementEvidence`.

## Counts
- 24 battles, 24 closed. Enemy placements: 346, of which 322 are `candidate` and 24 are `open`. Of the open ones, 16 are QB53 params that are not TC Level rows and 8 are QB72 rows where the REF layout has BNpcName 0. Allies and other actors: 88 (BNpc allies plus ENpc rows with status `enpc-level`).
- Battle step: only QB65 / 66057 has its own quest-battle sequence (seq 6, MEASURED in records.json). For the other 23 the seq is null (the after-seq placement is INFERRED). QB60, QB61 and QB73 have no quest-battle step at all (MEASURED absence; the step is recorded as `OPEN`).
- Start: territories with 0 PopRange (Type 40) rows: QB53, 56, 68, 70, 72, 73, 75. Their start is OPEN. The others list every candidate and choose none.

## Evidence labels used in the files
- MEASURED (TC sheets read this session through `work/quest-data/common.py`):
  - QuestBattle Quest/TimeLimit/LevelSync/QuestBattleScene and all params (up to 1000 slots; QB67 has more than 64).
  - TerritoryType with QuestBattle = id; Name, Bg, PlaceName text, CFC.
  - The CFC cross-reference: TerritoryType, Content = QB, ClassJobLevelSync = LevelSync.
  - Level rows: Territory, Type, Object, position.
  - BNpcName text, verbatim for every candidate id.
  - BNpcBase battalion and ModelChara.
  - ENpcResident Singular.
  - Quest text objective rows (`QIB*TODO*` keys) and BATTLETALK keys from `data/story/quests/quests/<id>.json`.
- REF: the candidate BNpcName id (Sapphire 3.3 layout, through the project files `quest-battles/<id>.json`). Also the QB53 reference names, quoted from plan line 1163; each text was re-read from BNpcName and all 16 match.
- INFERRED: the time-limit unit (minutes), wave groups taken from param names, helper flags (param name, ModelChara 480, Battalion 0), and the step placement for seq-null battles.
- 改編: the project's adaptedProposal and winLose, copied with their own labels.
- OPEN: original win/defeat rules, wave order, enemy levels, action owner and timing, prompt actor, and the start row.

## What I ran
- Generator into scratch (`%TEMP%/.../scratchpad/qb3out`).
- The checker against the scratch tree, with the TC sheets: 0 issues.
- `git apply --check` from the repo root: OK.
- `git apply` into an empty scratch folder (`qb3apply`), then the checker in three modes there:
  - default, using `--project D:/Download/remake` for the sheet reader: 0 issues, exit 0;
  - `--offline`: 0 issues;
  - `--selftest`: ok, every mutation caught.

## What I did not run
- `tools/job_audit/check_enemy_names.py`. It walks the playable routes only, and these files are not registered. The integrator should rerun it after merging.
- No .NET build (no .NET code). No game, server or listener. No `run-suites.sh`. No live check of any name.

## Top open items / questions only a live session can answer
1. Name binding for 346 enemy placements. None has placement evidence apart from the REF layout. The cached scene layers have no BNPC layer (plan 4.1). The binding needs either the LGB BNPC instance of the battle's layer set or a client nameplate (wp-quest-battle L-5). Until then every battle stays closed.
2. QB53: its 18 INIT params are not TC Level rows and its territory 288 has 0 PopRange rows. Where the client takes the placements from is OPEN.
3. Which entity opens each prompt (L-1). Example conflict: for QB52 the project entry is seq 5 / 1005215 克・莉霞, while records.json seq 5 lists 1005217 圖比爾蓋姆 and the R10 route clue says seq 6 / 2002010. Also open: which sequence the log shows during and after the battle (L-3); for QB60, 61 and 73 there is no step at all.
4. The start PopRange row where several exist (QB60 has 6, QB69 has 5), and the start for the 7 territories that have none.
5. Wave order, monster levels and DEF_ACTION owner and timing for every battle. Also whether allies (Battalion 0 BNpc rows) and the ENpc rows appear in the battle.
