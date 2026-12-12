# E27 lane replay-msq-3: STATUS (2026-12-12)

ENGINEERING DATA AND CHECKS ONLY. Nothing here was played in the original client, no game, server or listener was started, and the main tree was not written (only this lane folder).

## Result

99 per-quest fixtures for the last third of the 2.0 main story, plus `index.json` and a README with the format, in `replay-msq-3.patch` (104 new files: 100 JSON, README, 3 Python). `git apply --check` from the repo root passes (HEAD 2d0696eb, writer's edits present). The patch also applies to an empty scratch repo, and all checks pass on that copy.

- Range: `data/original-client/catalogue/msq.json`, expansion 0, orders 200-298 (298 quests in expansion 0, so the last third is 99). MEASURED: the catalogue lists patches 2.0 to 2.5 under expansion 0. I read "2.0 main story" as the whole ARR scenario. First quest order 200 is 66514 (反攻的佈局); last is 65964 (希望的燈火).
- 488 steps, 607 completion ops: talk 412, kill 80, interact-eobj 51, hand-over 19, duty 15, wait-at-location 9, emote 9, quest-battle 8, enter-area 4.
- Completion modes: any 443, all 35, count 10.
- Verdict: 98 complete (every step has an action), 1 partial: 70058 超越幻想，究極武器 seq 6 (target from the client-sheet listener, scene binding OPEN).
- 45 steps rest on order-dp scene bindings (INFERRED); they are listed per quest in `walkability.inferredBindingSteps`.
- 39 of the 99 quests use a lane's definition instead of definitions-e25d (field `source.definitions`): gap-cap-1/2/4, gap-data-1..6, gap-order-1/4/5/6, msq-c, msq2x-21-23, msq2x-24-25, msq2x-255, blk-msq-missing. Lane objects with another schema (gap-cap-3, which lacks `completesStep`) are skipped and e25d is used. `superseded*` patches are skipped.

## Sources (read-only)

| need | file | label |
|---|---|---|
| order, previous quests, issuer, receiver | data/original-client/catalogue/msq.json | MEASURED (Quest and ScenarioTree sheets) |
| steps, interactions, scene plans, kills, emote ids, areas | data/original-client/quests/definitions-e25d.json | MEASURED from sheets; scene binding per interaction `confidence`; completion mode INFERRED unless `modeBasis` says MEASURED |
| listeners, todos, items, cutscenes, quest battles, rewards | data/story/msq/quests/<id>.json | MEASURED (client sheet) |
| replaced definitions | work/e27/lanes/**/*.patch (new files only) | lane evidence, see each lane STATUS |

Format: the lane tool-walker folder does not exist (`ls work/e27/lanes`: only replay-real-host). replay-real-host replays wire payloads and has no per-quest format, so I defined `e28-replay-quest/1` (tests/fixtures/e28-replay/README.md) as an abstract op list, and `check_fixtures.walk` replays performed ops against the completion rules. The walker must map ops to its own actions. OPEN: adapt to the real tool-walker format when it exists.

## What I ran

All with `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`, in scratch `C:\Users\a7530081\AppData\Local\Temp\claude\s\190163945200\scratchpad\rm3`, reading the main tree read-only.

1. `build_fixtures.py --repo-root <repo> --out <scratch> --lanes work/e27/lanes`: 99 built, 98 complete, 1 partial, 39 lane overrides.
2. `check_fixtures.py --repo-root <repo> --fixtures <scratch>`: 99 fixtures, 488 steps, 607 ops, 0 errors. It checks: first step accept 0, last report 255, strictly increasing seq, thenSeq chain, evidence label on every op, no empty step without a recorded gap, hand-over items present, emote ids present; and an abstract perfect run completes while dropping the last action does not. Against the catalogue: name, order, level, previous quests, issuer, receiver. Against `data/story`: every NPC and event object exists in the quest's actors or listeners, hand-over items exist in `itemsUsed`, cutscene ids and quest battle ids match.
3. `test_fixtures.py`: 14 tests OK (with `REPLAY_MSQ3_REBUILD=1`, which rebuilds and compares equal to the committed files), both in the scratch build and on the patch applied into an empty scratch repo.
4. `git apply --check` of the patch from the repo root: pass; `git diff` of the main tree untouched by me.

## Findings

- The 99 quests have no raw Lua: `data/story` says stepLogic is unknown (provenance). The fixtures are from decoded sheets, listener rows and scene plans, not from scripts. INFERRED: how many distinct targets a multi-NPC step needs (`modeBasis` tells which).
- Quest battle ids 5060 (70057) and 5063 (70127) have no row in the installed QuestBattle sheet (data/story/msq/quest-battle-survey.json). The fixtures name the id from the quest's QUESTBATTLE param; the battle itself cannot be replayed from sheet data.
- 66057 seq 4 hand-over: the decoded trade list is empty; the item 帝國軍認證金鑰 (event item 2000773) comes from the quest's ITEM0 param, its use at this step is INFERRED (labelled in the op).
- Kill steps with sheet qty 0 count the identical event-enemy rows (qtyBasis says so).
- Emote steps: emote id 59 at 帝國軍百夫長 (66540) and others come from `step.emoteIds`; the required equipment is only in the journal text (`precondition`).
- The fixtures do not claim the client behaves this way. Live questions (cancel path of YesNo scenes, order-dp scene bindings) stay in the owning lanes' STATUS.

Not run: run-suites.sh, tools/suite/run.py, the game, any host or listener, .NET.
