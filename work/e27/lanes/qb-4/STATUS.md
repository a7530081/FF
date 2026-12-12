# Lane qb-4: quest battles, part 4 of 4 (E27 patch lane)

Date 2026-12-12. Patch lane: nothing in the main tree was changed. Deliverable: `work/e27/lanes/qb-4/qb-4.patch` (one unified diff, 27 new files, 0 edits to existing files). `git apply --check work/e27/lanes/qb-4/qb-4.patch` from the repo root: exit 0.

## What it does
For each quest battle in part 4 of `work/e26/plan/questbattle-enemies.md` section 2, it writes one data file in the instance-mode shape of `work/e26/specs/wp-quest-battle.md`. Each file holds the territory and CFC, the level sync, the PopRange start, the enemy, ally and other-actor lists with bindings, the victory, defeat and timeout rules, and the quest steps the battle belongs to. The battle split follows the plan's listed order.
- Split: there are 97 `### QBn` headings. `numpy.array_split` gives parts of 25/24/24/24, so part 4 is headings 74-97: QB76-86, 89-101 (24 battles). With ceil-sized parts (25/25/25/22) part 4 would start at QB78. Starting at QB76 covers both conventions, so lane qb-3 may overlap on QB76-77 but nothing is left uncovered. The coordinator should confirm the convention.
- Every battle has `status: closed`. No enemy is bound (0 of 417), so nothing spawns.
- The enemy shape follows AGENTS.md. `placement` is the TC Level row (MEASURED) and carries no name. `base` is BNpcBase -> ModelChara/Battalion (MEASURED) and is kept separate. `name` is a REFERENCE candidate whose text is re-read verbatim from TC BNpcName.Singular; `bnpcNameId` is always null. `binding` uses the spec section 5 schema with `status` candidate or open. `candidateBnpcNameId` is an added field, because the spec's `names=candidate` TEST AID needs the id.

## Files (all new)
- `data/original-client/quest-battles/e27-4/qb-<id>.json` x24 (schema `e27-quest-battle-instance/1`)
- `data/original-client/quest-battles/e27-4/register.json`: the part ids, a per-battle summary and `bindingsForInstanceBindingsJson` (557 rows: 417 enemies, 62 allies and 78 others). The integrator appends these rows to the spec's `instance-bindings.json`. `playable` is `[]`.
- `tools/quest-battles/e27_4/build.py`: the generator (read only; writes only to `--out`)
- `tools/quest-battles/e27_4/check.py`: the checker (exit 1 on any issue; `--no-sheets` runs only the structural checks)
No shared list, index, playable.json, `FrontServedCapabilities` or entry code is touched.

## Switches
Inert. No code reads `e27-4/`. Instance mode (`OF_QUEST_BATTLE=instance`, which the main-tree writer owns) would spawn only `status: bound` rows, and none exist. `candidate` rows spawn only under the TEST AID `OF_QB_WIRE names=candidate`.

## Counts (MEASURED from the generated files; the checker re-verified them against the sheets)
- 24 battles. Quests: 66620 66624 66626 66627 66628 66631 66632 66633 66635 66638 66503 66992 65662 65680 65681 65682 65684 65691 65749 65751 65753 65769 65770 65624.
- 417 enemy placements: 144 `candidate` (REF name with TC text) and 273 `open`. The 273 are 272 with no name source (QB90-101, 2.x patch ROG/NIN/第七星曆) plus 1 REF BNpcName 0 (QB76 INIT_POP_KEEP_TARGETING).
- 62 ally placements and 78 other actors. 56 rows are flagged `helperLike` (plan section 4.3, INFERRED).
- For 11 enemy rows the candidate TC name also appears in the quest's own text sheet (MEASURED text; the link to the Level row is INFERRED).
- Level sync: QuestBattle.LevelSync equals CFC.ClassJobLevelSync for all 24 (MEASURED).
- Start: 8 battles have no Level Type 40 (PopRange) row in their territory: QB76, 77, 78, 79, 81, 82, 84, 101 (MEASURED absence in the TC Level sheet, 59074 rows read). Their `start` is null and the start point is OPEN. For the other 16 the first row is taken; this choice is INFERRED.
- Prompt step: QB90 has no aligned prompt sequence (project entry `confidence: none`; R10 route seq 6 / 1010213 is a clue only). Every battle also carries `prompt-actor-unconfirmed`, since L-1 has not been run.

## Evidence labels
- MEASURED (TC sheets under `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`, read through `work/quest-data/common.py` and `tools/story/_msq_schema.py`):
  - TerritoryType.QuestBattle/ContentFinderCondition/Bg/PlaceName
  - CFC ShortCode/TerritoryType/ContentMemberType (1 = solo for all)/ClassJobLevelSync
  - QuestBattle TimeLimit/LevelSync/QuestBattleScene
  - Level rows: Type 9 in the battle territory, Object = BNpcBase, checked for all 417 enemies
  - BNpcBase ModelChara/Battalion
  - BNpcName text
  - quest steps (`work/quest-data/cache/records.json`, built earlier from the Quest sheet)
- REFERENCE: the name candidates (Sapphire 3.3 layout via `quest-battles/<qb>.json nameCandidate`).
- INFERRED:
  - prompt/battle/after step alignment
  - TimeLimit unit (minutes)
  - the PopRange start choice
  - wave grouping by param name
  - helper flags
- 改編: the victory rule (all listed waves defeated, boss last), defeat (player KO), timeout = defeat, and the adapted wave order.
- OPEN:
  - every BNpcName binding
  - the original victory/defeat conditions and wave order
  - enemy levels and actions
  - the start point for 8 battles
  - the prompt actor for all 24 battles and the prompt sequence for QB90

## What I ran
- `build.py --project D:/Download/remake --out <scratch>`, then `check.py` against the output with sheets: ok, 0 issues. Also ran it with `--no-sheets`: ok.
- Negative test: one candidate's text was set to a false name and one row was marked bound. The checker reported both issues and exited 1.
- I applied the patch with `git apply` into an empty scratch directory outside the repo and ran the applied `check.py` there: ok. The applied files are byte-identical to the scratch sources.
- `git apply --check` from the repo root: exit 0.

## Not run
- `tools/job_audit/check_enemy_names.py`: it scans other routes, and no `bound` row exists for it to check.
- No .NET build, game, server or listener was run. No rescan or re-extraction was done. The LGB BNPC instance lookup for these Level ids, which the spec says is still owed, was not done.

## Questions only a live session can answer
1. L-1: which entity opens each prompt, and the Yes return shape. QB90 has no aligned sequence.
2. L-5: the displayed nameplate for each enemy (this is what promotes `candidate` to `bound`), plus enemy levels.
3. L-2: where the client places the player in the 8 territories that have no PopRange row (QB76-79, 81, 82, 84, 101), and which PopRange row is used where several exist (QB85, 90, 91, 93, 95, 97, 98).
4. The original wave order and win condition. Several battles look like escort or defense fights from their text: QB76's 長老樹 escort lines, QB101's companions. In those battles "kill all" may be wrong.
