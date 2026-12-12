# E27 lane msq-b: status

Plan: `work/e26/plan/msq-b.md` (main story stations 47-76, quests 66246..66318, 31 quests, 15 not installed).
Deliverable: `0001-e27-b-msq-definitions.patch`. It contains new files only. `git apply --check` passed from the repo root at HEAD 2843b51 (lane start), 54662f0 and 6f3ec59 (last check); HEAD moved during the lane.
None of this has been played in the client. The tests below are engineering checks only.

## Result in one line

Of the 15 uninstalled quests, one can be served with today's capabilities: **66284 橋上的證言** (accept, three talks, report).
It is authored here with a corrected seq-1 scene mapping. The other 14 stay OPEN, and `register.json` gives the exact blocker for each.

## What the patch adds (all new files)

| File | Purpose |
|---|---|
| `data/original-client/quests/e27-b/66284.json` | Quest object in `playable.json` schema. It is the `definitions-e25d.json` record with the seq-1 interactions remapped. `gates` is emptied, and `needsTestGrant []` and `prerequisitesInList true` are set. An `e27b` provenance block is added. `order` is not set; the integrator sets it. |
| `data/original-client/quests/e27-b/scenes/66284.json` | Scene map (`original-client-quest-scenes/1`), copied from `scenes/66284.json`, with the seq-1 interactions rebuilt from the decoded script. The old values are kept in `e27bPrevious`, and the repeat scenes in `repeatScene` / `repeatSceneRecord`. |
| `data/original-client/quests/e27-b/register.json` | Registration list (1 quest) plus the OPEN list (14 quests with blockers), and the merge steps. |
| `tools/quest_e27b/build_e27b.py` | Rebuilds the two 66284 files from the repo data (definitions-e25d, scenes/66284.json, data/story/scenes/66284.json). It writes only to `--out`. |
| `tools/quest_e27b/check_e27b.py` | Checker against the local TC sheets (see below). |
| `tools/quest_e27b/test_e27b.py` | 17 unittest cases: checker positives and negatives, builder reproduction, front consumer, inertness. |

Switches: none. The patch is inert until registered. No code reads `e27-b/`; `test_nothing_reads_the_folder` asserts this for `src/` and `work/original-client-run/`.
`playable.json` and `scenes/66284.json` are untouched.

### Merge steps for the integrator (also in register.json `merge`)
1. Append `e27-b/66284.json` to `playable.json` `quests` and set `order`.
2. **Replace** `data/original-client/quests/scenes/66284.json` with `e27-b/scenes/66284.json`. `SceneDocs` reads only `scenes/<id>.json`, so without this step the generated order-dp scenes 5/6/7 would play.
3. Update the derived lists that still describe 66284 as order-dp or blocked: `scenes/index.json` and `playable-blocked-e25d.json` (coverage files too, if they are kept current).
4. Rerun `check_e27b.py --merged` and `test_e27b.py` with `E27B_MERGED=1`. Both modes were run here: 17 tests OK unmerged, 17 OK with 1 skipped merged.
5. Hazards:
   - `speaker-pair` ranks 0 in scene_flow and station_flow, so `work/e25c/tools/live_list.py` will list the three seq-1 talks as weak (rank < 2).
   - Regenerating `playable.json` with the e25c/e26 generators would drop this merge, because they read `definitions-e25d.json`.
   - Nothing reads `q['order']` in the front or the rules. The only reader found is `tools/story/build_enemy_bindings.py`, which uses its own msq data.

## Why 66284 was blocked, and the remap

The generator's only gate was "steps [1] are mapped by order alone (order-dp)". It mapped 悠閒的商人 1006204 to scene 5, 散漫的商人 1006205 to 6, and 多話的商人 1006206 to 7.

- MEASURED (`data/story/scenes/66284.json`, decode of `game_script/quest/007/gaiusa406_00748.luab`):
  - Speaker keys by scene: 2 NPCA, 3 NPCA, 4 NPCB, 5 NPCB, 6 NPCC, 7 NPCC, 9 NPCA, 10 NPCB, 11 NPCC.
  - Text sheet `quest/007/GaiUsa406_00748` rows NPCA_000_010/011, NPCB_000_020/021/022 and NPCC_000_030/031: scene 3 repeats the last line of scene 2, scene 5 is line 022, and scene 7 repeats 031.
  - `IsAnnounce` gates each merchant on its own flag (UI8AL / UI8BH / UI8BL for ACTOR1/2/3).
  - `GetTodoArgs` todo 0 = (UI8AH, 3).
- MEASURED (Quest sheet row 66284): listeners seq 1 = 1006204, 1006205, 1006206 in that order (QuestListenerParams[0..2]), and seq 255 = 1006196, 1006204, 1006205, 1006206.
- INFERRED:
  - The generated 5/6/7 mapping contradicts the decoded script. It gives two merchants the single speaker NPCC (scenes 6 and 7), and it uses NPCB's repeat scene 5 as a first talk.
  - New mapping: ACTOR1 1006204 → scene 2 (repeat 3), ACTOR2 1006205 → 4 (repeat 5), ACTOR3 1006206 → 6 (repeat 7). It uses the same IsAcceptEvent / listener order that gave the existing order-exact report talks 9/10/11 = NPCA/NPCB/NPCC. Confidence label `speaker-pair` (scene_flow rank 0).
- OPEN: the actual merchant-to-scene dispatch in the client. The repeat scenes 3/5/7 are recorded in the data, but no code plays them. With today's rules the quest is at seq 255 after the first merchant (open item 1), so a second merchant talk would match the non-completing report talks 9/10/11. That is read from the data, not run.

## Checker (`check_e27b.py --defs <dir> --repo-root <repo>`)

It reads the sheets through `tools/story/_msq_schema.py` with the same schemas as `tools/story/build_msq.py`, filtered to the rows it needs. No rescan or extraction. It checks:
- Every key that `QuestCatalog.LoadCore` reads is present.
- Quest sheet: Name verbatim, Id, ClassJobLevel[0], PreviousQuest/PreviousQuestJoin, IssuerStart/IssuerLocation, TargetEnd.
- Rewards: GilReward, ExpFactor, Reward[]/ItemCountReward[] and OptionalItemReward[]/OptionalItemCountReward[]; item names verbatim from Item Column9; categoryName = ClassJobCategory Column0.
- Every NPC: ENpcResident Singular verbatim, and the Level row exists with Object, Territory and position (within 0.01) matching.
- Every step target is a QuestListenerParams listener of that sequence.
- ToDo texts equal the `TODO_nn` rows of the text sheet, and journalText is a `SEQ_` row.
- Every scene id exists in the decoded script, and the step interactions agree with the scene map.
- One speaker key per actor and no key shared by two actors.
- Capabilities are within `FrontServedCapabilities`, parsed from `ClientQuests.cs`. There are no kills, EObj, quest battle, trade or duty, and no order-dp or generator gates left.
- Chain: previous is in `playable.json` or registered earlier.
- OPEN quests have no definition file, and their names are verbatim from the sheet.

Run result: `ok 66284 橋上的證言: 3 steps, 7 NPC placements checked; 0 error(s)`.
Negative test: the generator's own 66284 mapping fails the speaker rule and the order-dp rule.

## What I ran

All runs were in the scratch directory `C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/msqb`. Python is `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`.
- `git apply --check work/e27/lanes/msq-b/0001-e27-b-msq-definitions.patch` from the repo root passes.
- The patch was applied into an empty scratch directory. The result is identical to the build tree apart from CRLF: the system gitconfig has core.autocrlf=true, so git apply writes CRLF; the reproduction test normalises line ends.
- `check_e27b.py`: 0 errors.
- `test_e27b.py` (E27B_REPO_ROOT=repo, E27B_DEFS=applied dir): **17 tests OK**. With E27B_MERGED=1: 17 OK, 1 skipped.
- Front consumer: `QuestPlans(scenes_new=True)` is built on an in-memory copy of `playable.json` plus 66284, with `SceneDocs` on the e27-b scene map.
  - `scene_interaction` heads: seq 0 → 0; seq 1 → 1006204: 2, 1006205: 4, 1006206: 6; seq 255 → 8.
  - No step is `scenesBlocked`.
  - `_available` is True only with 66283 completed and level ≥ 24.
- Rules side: I copied `src/Reimagined.Runs/*.cs` to scratch and built a probe console with work/engine_route/dotnet and a private `--artifacts-path` (0 warnings, 0 errors).
  - `QuestCatalog.Load` on the merged copy loads 188 quests.
  - 66284: steps 0 accept, 1 talk (qty 0, 3 targets), 255 report; capabilities [].
  - `Reachable(66284)` is False, because 66283 is not reachable (its chain still needs 66282).
  - `Accept` → seq 1. `Talk(1006204)` → **seq 255 after the first merchant**. `Talk(1006205)` → `not-a-talk-step`.
  - Installed precedent 66313 秘密企圖 (step 1: qty 0, 4 targets): `Talk(1006221)` → seq 255, the same early end.

Not run: the game, any server or listener, `work/e14/run-suites.sh`, or the repo's own test suites. No git writes were made.

## Open items

1. **Top item (rules gap, shared, not in this lane's files): the step ends after the first merchant.**
   - Cause: seq 1 has ToDo `qty 0` on the sheet (ToDoQty 0; `counterMax 3` comes from lua GetTodoArgs). `ClientQuests.cs` `Talk` → `Credit(..., Math.Min(st.Qty, ...))` therefore advances on the first merchant.
   - The original needs all three (GetTodoArgs (UI8AH, 3); the ToDo text 和跨天橋的商人們談談).
   - The same gap affects installed quests with qty 0 and counterMax > 1: 66313 (4; engineering probe run, see above), and from the data only (INFERRED) 66379 (2), 66474 (4), 66496 (3), 66499 (3) and 66155 seq 2 (qty 1, counterMax 3).
   - I kept the sheet value verbatim and did not patch the rules. Suggested fix for the integrator: use `todos[].counterMax` (client-lua-static) as the quantity when `qty` is 0. That is one rule, with the affected quests rerun.
2. The chain is cut before 66284. Natural play cannot reach it, because 66283 is offered only after 66282 從森林歸來 (OPEN) ← 66280 蠻神拉姆 (OPEN). A test grant of 66283 (`questgrant`) is needed to try it.
3. The 14 OPEN quests, with blockers re-derived from the `definitions-e25d.json` steps (full text in `register.json` `open`):
   - 66246: event-enemies, EObj, trade.
   - 66251: emote.
   - 69394: EObj ×3, INFERRED kill names, trade.
   - 66255: event-enemies, EObj, range, trade.
   - 66260: QB57, unmapped seq 3.
   - 66274: event-enemies, EObj ×5.
   - 69398: QB13, K2, unmapped seq 4.
   - 66050: duty CFC 1.
   - 66280: no definition, untyped 5010000, emote, EObj.
   - 66282: no definition; seq 2 is a 5020000 content-result "enter 砂之家" with no served path. No installed quest has a 5010000/5020000 step. The installed arrival steps (enter-area 66608, wait-at-location 66094 and 66595) all use an EObj target under the closed eobj-interact capability. scene-zone-move quests change zone by a scene fade, not by a territory-entry listener.
   - 66292: event-enemies, EObj, trade.
   - 66311 and 66314: event-enemies K2.
   - 66318: QB58, EObj, hand-over.
4. The seq-1 talk order-dp in 66246, 66251, 69394 and 66050 could probably be resolved by the same speaker-pair method. It was not done, because those quests stay closed for other reasons.
5. `expAmount` is null (formula not recovered). The reward 鮭魚粉染劑 ×3 (item 5743) is checked against Quest Reward[0]/ItemCountReward[0] and Item Column9.

## Questions only a live session can answer

- With 66283 granted at level 24 and OF_SCENES_NEW=1, does talking to 悠閒的商人 / 散漫的商人 / 多話的商人 play scenes 2 / 4 / 6 with the matching merchant's lines (NPCA / NPCB / NPCC text)?
- Does the client show the to-do counter 0/3 → 1/3? Today the rules jump to seq 255 after one talk (open item 1).
- On a second talk to the same merchant before the step ends, does the original play the repeat scene (3/5/7)? And does the quest marker (IsAnnounce per-merchant flags UI8AL/UI8BH/UI8BL) disappear from a merchant already talked to?
- Report: after scene 8 (reward 鮭魚粉染劑 ×3), do the merchants' scenes 9/10/11 play as non-completing talks?
