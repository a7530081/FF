# Lane qb-1: quest battles, part 1 of 4 (QB2..QB26)

Date 2026-12-12. Patch lane. Nothing in the main tree was changed except this folder. No game, server or listener was started. No archive was rescanned or re-extracted. Only read-only git was used.

## Deliverable

- `qb-1.patch`: new files only. `git apply --check work/e27/lanes/qb-1/qb-1.patch` from the repo root passed (rc 0) against HEAD f2baac1. sha256 544a1c2aa87a7aae4ffddd40638136945bdd6deeca7d787faee6ae2b475b8edf. It contains 28 files:
  - `tools/quest-battles/e27_1/build_e27_1.py`: the generator. It reads its inputs read-only and writes only to the folder given with `--out`, which is required.
  - `tools/quest-battles/e27_1/check_e27_1.py`: the checker, with `--selftest` and `--no-sheets` options.
  - `data/original-client/quest-battles/e27-1/qb-<id>.json`: 25 battle files (QB2..QB26).
  - `data/original-client/quest-battles/e27-1/register.json`: the lane register the integrator merges. No shared list is edited (index.json, playable.json, gating-class-quests.json and the numeric files are untouched).
- The split: work/e26/plan/questbattle-enemies.md section 2 has 97 `### QB` headings. Taken in listed order and split ceil(97/4), part 1 is the first 25: QB2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19 (65797 and 65824), 20, 21, 22, 23, 24, 25 and 26. If the coordinator splits 24/24/24/25, QB26 overlaps with lane qb-2. That overlap is harmless because the folders are separate. The generator asserts this order against the plan.

## Switches / inertness

- The data is inert. Nothing reads `quest-battles/e27-1/`. `QuestBattleDef` and Quests.Checks read only numeric `*.json` files at the top level of `quest-battles/` (`Directory.GetFiles(dir,"*.json")`, top directory only, `int.TryParse` on the stem; tests/Reimagined.Quests.Checks/Program.cs about lines 682 and 772).
- The data has no switch of its own. A consumer must gate on `OF_QUEST_BATTLE=instance` (spec section 6) and on `gate.spawnable`. All 25 battles are `status: closed` with `gate.spawnable: false`.

## File format (schema `e27-quest-battle-instance/1`, one per battle)

The fields follow wp-quest-battle.md sections 1, 3.2, 4.1, 4.4, 4.5 and 5:
- `sheet`: QuestBattle TimeLimit, LevelSync, QuestBattleScene and Quest link.
- `scriptParams`: every QuestBattleParams instruction and value, verbatim.
- `territory`: TerritoryType row, Bg, PlaceName and the host field candidates (same Bg).
- `contentFinderCondition`: the CFC row (ShortCode, ContentMemberType, ClassJobLevelSync).
- `levelSync`: the value and whether it agrees with the CFC.
- `start`: the PopRange rows (Level Type 40 in the battle territory) and the chosen row.
- `quests[]`: for each quest using the battle:
  - `promptStep`: the project entry, INFERRED.
  - `battleStep`: the sequenced quest-battle step with its ToDo, MEASURED, or null.
  - `unsequencedBattle`: the afterSeq from records.json, INFERRED.
  - `afterBattleStep`, the 5020000 seq, and the R10 `routeClue`, labelled as a clue.
- `enemies[]` and `allies[]` (BNpc only, Level Type 9). These are binding rows in the spec section 5 schema `{questBattleId,param,levelRow,bnpcBaseId,bnpcNameId:null,evidenceTier,evidencePaths[],status}`. Each row also carries separate blocks:
  - `placement`: the TC Level row (position, type, object, territory).
  - `identity`: BNpcBase Battalion/ModelChara and the ModelChara fields. This is identity only, never name evidence.
  - `nameCandidate`: the REF id, the TC name re-read verbatim, and the quest-text hits.
  - `displayName: null`.
- `eventNpcs[]`: allies.layout rows that are not BNpcs (Level Type 8 = ENpcResident). Their names are read verbatim from ENpcResident. Their combat role is OPEN.
- `nameParams`: BNPC_NAME_nn with the TC text. These are not used as bindings (plan section 3).
- `objectiveText`: QIB_TODO and SYSTEM "打倒…" rows (MEASURED text; using them as the win condition is INFERRED).
- `victory` / `defeat`: original OPEN. The adapted rule is taken from the project file (改編), plus the no-empty-win rule and the spec 3.2 rule that the quest is unchanged on loss.
- `waves.adaptedProposal` (改編; original order OPEN), `enemyActions` (candidates only), and `gate` (counts and spawnable false).
- `closedBecause[]`: the reasons the battle is closed.

## Counts (MEASURED from the generated files; checker output)

- 25 battles, 25 closed, 0 open.
- 304 enemy placements: 0 bound, 281 candidate (REF name with TC text), 23 open (REF BNpcName 0: QB10 x1, QB22 x2, QB23 x20, which matches plan section 0).
- 42 BNpc allies: 0 bound.
- 9 event-NPC rows in QB8, QB14, QB18, QB22 and QB24. In QB18 all four are in territory 141 (host field), not in battle territory 248. Two of them, ENpcResident 1002956 and 1002953, have an empty Singular in TC, recorded verbatim.
- Closed reasons:
  - enemies-unbound: 25.
  - allies-unbound: 19.
  - prompt-actor-unconfirmed (L-1): 25.
  - 0x8006-director-packets-unmeasured (L-2): 25.
  - prompt-step-unplaced: 2 (QB3, QB10). Project entry is null because they are the second battle of 65612 and 65975.
  - no-PopRange-start-row: 1 (QB21, territory 255 has no Level Type 40 row).

## Evidence labels used

- **MEASURED**:
  - TC sheets QuestBattle, TerritoryType, ContentFinderCondition, PlaceName, Level, BNpcBase, BNpcName, ModelChara and ENpcResident (read via work/quest-data/common.py). For example, QB15 is TerritoryType 225, CFC 297, LevelSync 13, PopRange 3869510/3986548 and Level 3869528 Object 549, matching spec section 1.
  - Quest steps from work/quest-data/cache/records.json.
  - Quest text from data/story/quests/quests/<id>.json.
- **INFERRED**: prompt step alignment, start row choice (lowest PopRange row), host field by Bg, the minutes unit, the objective text as the win condition, and unsequenced battle placement.
- **REF**: name candidates (Sapphire layout via the project files) and the R10 route column.
- **OPEN**: every BNpcName binding, original waves, victory and defeat, the prompt actor, and all 0x8006 behaviour.

## What I ran

- The generator, against the repo (read-only inputs), writing to a scratch folder outside the repo. It self-checks the BNpcBase/ModelChara column map against the plan's values (549 -> 84 / battalion 4; 933, 885 -> 363; ModelChara 84 = 3/21/1/4).
- `check_e27_1.py --selftest`: OK.
  - It re-reads the TC sheets for every Level row, PopRange, CFC<->territory, LevelSync and verbatim name.
  - It proves the gate rejects 8 mutations: a name id on a candidate, a display name, bound without evidence, bound on BNpcBase/ModelChara only, an open battle with unbound rows, a closed battle that is spawnable, count drift, and an unknown status.
  - The first run caught 13 Level-row mismatches. Those were ENpc rows in allies.layout, which are now split into `eventNpcs`.
- `git apply --check` from the repo root: rc 0. I also applied the patch into an empty scratch git repo and reran the checker on the applied files: OK.
- Integrator command after applying: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/quest-battles/e27_1/check_e27_1.py --selftest`.

## Not run / could not run

- `tools/job_audit/check_enemy_names.py`: it writes a report into the main tree, and it does not read this folder. The integrator should run it after merging, if a consumer turns these rows into playable enemies. No row is playable today.
- The .NET suites: not needed, since no code consumer was written (the entry code belongs to the main-tree writer).
- LGB BNPC instance lookup for the 304+42 Level rows in the battle layer sets (spec section 5 "search still owed"). It was not done because the lane may not rescan, and I found no completed LGB index of these QB layer sets. This lookup is the only local route to a placement-to-name binding. Record it as OPEN.

## Questions only a live session can answer

1. The nameplate (name and level) of each candidate enemy and ally, under `names=candidate`, compared with `nameCandidate.nameTC` (L-5).
2. Which entity opens the prompt, and at which sequence, for each quest. This matters especially for QB3 and QB10 (no entry) and QB19/65797 (entry only in the plan text) (L-1).
3. Which PopRange row the client spawns at, where two rows exist; and QB21's start position, since there is no Type 40 row.
4. Whether the event NPCs (QB8 伊維因, QB14 庫普魯・叩波, QB22 阿爾迪斯, QB24 阿特比爾姆) appear and fight inside the instance.
5. The original wave order and triggers, and the victory and defeat behaviour. All adapted rules here are labelled 改編.

Top open item: no enemy has placement evidence for its BNpcName, so all 25 battles stay closed. The next step is an LGB BNPC-instance lookup in an existing index, or the L-5 nameplate check.
