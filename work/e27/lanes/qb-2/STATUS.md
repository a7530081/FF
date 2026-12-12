# Lane qb-2: quest battles, part 2 of 4 (e27-2)

Date 2026-12-12. This is a patch lane. The main tree was not changed. The only thing written is this folder.

## What it does
For each battle in part 2 of `work/e26/plan/questbattle-enemies.md` (section 2 order), it adds a new instance-data file in the format of `work/e26/specs/wp-quest-battle.md`. That format covers the 4.1 enter-instance fields, the 4.4 win and lose rules, and the section 5 per-enemy binding schema. Each file contains:
- the territory, CFC, level sync and time limit;
- the PopRange start;
- the quest steps;
- the enemy and scripted-ally rows, each bound to a BNpcName row, with the placement evidence kept apart from BNpcBase/ModelChara and from the name;
- the victory and defeat conditions.

The patch contains no entry code.

**Every battle stays CLOSED.** No placement has name-binding evidence and no client nameplate has been seen, so there are 0 `bound` rows. The prompt actor is unconfirmed for every battle: `promptNpc` and `promptEobj` are left unset, which gives the spec refusal `prompt-actor-unconfirmed`.

## Split
- 97 battles (QB2..QB101 as listed in section 2). They are split with numpy.array_split into 4 parts of 25/24/24/24.
- Part 2 is positions 26-49: QB27-QB48 plus QB50 and QB51, 24 **core** battles.
- **Boundary** battles QB26 and QB52 are also included and marked `split: boundary`. They are the items that change lanes if a neighbouring lane split by ceil chunks (25/25/25/22) or by 24/24/24/25. Including them means no battle falls between lanes. Remove the duplicate when merging.

## Files (patch `qb-2-quest-battles-part2.patch`, 29 new files, no edits to existing files)
- `data/original-client/quest-battles/e27-2/qb-<id>.json` x26
- `data/original-client/quest-battles/e27-2/register.json`: split, per-battle counts and the closed reason. The integrator merges this file; no shared list or index is touched.
- `tools/original-client/qb_e27_2/build_qb_e27_2.py`: the read-only generator. With `--out <root>` it writes; without it, it does a dry run. `QB_E27_PROJECT` overrides the repo root.
- `tools/original-client/qb_e27_2/check_qb_e27_2.py`: the checker. `--selftest` mutates copies of the data and expects each gate to fail.

## Switches
Nothing reads `e27-2/` until the integrator registers it, so the data is inert. Even after registration, the spec gate keeps the enemy spawn at `enterInstance.enemies = "none"` and leaves the battle closed. That holds until every enemy and ally row is `bound` and the prompt actor is confirmed. The checker enforces this.

## Counts
- 26 battles: 24 core and 2 boundary.
- 307 enemy rows: 279 `candidate`, 28 `open`, 0 `bound`.
- 51 scripted-ally rows: 48 `candidate`, 3 `open`.
- 28 enemy rows are helper suspects (QB36: 10, QB38: 18; all are NOTAR params with BNpcName 0 in the reference layout). They are excluded from kill waves.
- 10 battles have more than one PopRange row.
- 1 battle has a BNPC_NAME param: QB29 BNPC_NAME_01=750 `？？？？`. It is recorded as a script-name param and is NOT used as a displayed name (plan section 3).

## Evidence labels
- MEASURED (installed TC sheets, read this session through `work/quest-data/common.py`):
  - TerritoryType row with `QuestBattle == id` (one row per battle), its ContentFinderCondition with `TerritoryType` echoing back and `ContentMemberType 1` (solo), and `ClassJobLevelSync`;
  - QuestBattle `Quest`, `TimeLimit` and `LevelSync`, plus the BNPC_NAME params;
  - Level rows: PopRange rows are Type 40 in the battle territory; every enemy and ally row is Type 9 with `Object == bnpcBaseId` (307 + 51 rows, 0 mismatches);
  - BNpcBase Column5 (ModelChara) and Column1 (Battalion);
  - BNpcName Column0, whose text is copied verbatim;
  - quest TC text hits for the candidate name (`data/story/quests/quests/<q>.json` text).
- REF (clue tier): the candidate BNpcName id and level come from the Sapphire 3.3 legacy layout, via `data/original-client/quest-battles/<id>.json`. `routeClue` comes from the R10 Questionable route column of the plan master table.
- INFERRED:
  - the player start is the first PopRange row;
  - timeLimitS = minutes × 60;
  - the low bits of `handler` = the QB id;
  - the mapping from prompt scene to sequence (`promptStepCandidates`; records.json has no scene→seq map for most quests).
- 改編 (adaptation): waves come from the project adaptedProposal. For win and lose: every bound non-helper enemy defeated wins; KO, time limit, stalemate or abandon loses; `seq=late` applies no quest effect on a loss.
- OPEN:
  - every name binding (placement name evidence and client nameplate);
  - the prompt actor;
  - the original wave order, enemy levels and actions;
  - which PopRange row the client uses;
  - the step that follows the win for quests without their own quest-battle step (19 of 26 battles).

## What I ran
- Generator run into a scratch tree, then `check_qb_e27_2.py --root <scratch> --selftest`: 0 issues, 8/8 selftests PASS, `RESULT OK`.
- `git apply --check work/e27/lanes/qb-2/qb-2-quest-battles-part2.patch` from the repo root: clean (rc 0).
- Applied the patch to an empty scratch git repo. The checker passed there, and a rebuild from the applied generator matched the patch data byte for byte, apart from the CRLF that autocrlf adds on checkout.

## Not run / cannot run
- `tools/job_audit/check_enemy_names.py`. It reads config routes, not this folder, and no row is `bound`, so no displayed name exists yet.
- The LGB BNPC-instance lookup for these Level rows (spec section 5, "search still owed"). No completed LGB-instance index was found among the paths in `placement.searched`, and the lane rule forbids rescans.
- No game, server, .NET build or front test was run.

## Questions only a live session can answer
1. L-1, per quest: which NPC or EObj opens the Yes/No window. Candidates per battle are in `quests[].promptStepCandidates`, `projectEntry` and `routeClue`. They are not reconciled here.
2. L-5: the target-bar nameplate and level of each enemy placement. The 28 BNpcName-0 helper rows of QB36/QB38: are they untargetable?
3. L-3: the quest sequence after a win for battles with no quest-battle step of their own (for example QB27, QB28, QB30-34, QB39-43, QB46-52).
4. Multi-PopRange battles (10): which start row the client uses.
5. Scripted allies (51 rows; see `register.json` scriptedAllies): the displayed names and whether they fight.
