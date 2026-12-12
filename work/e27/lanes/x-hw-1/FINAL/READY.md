# x-hw-1 FINAL (2026-12-12, HEAD 26eea7f6)

## Verdict
ready-data-only. Review verdict was "integrate" (nits only). The folder is inert until the integrator performs the three merge steps below; then 1 quest is playable-candidate.

## Version chosen
- Codex alternative (work/codex/takeover2/x-hw-1): none exists. Codex `work/codex/hw-base` was only a clue (its 67136 is also the only fully placed quest, station 21); nothing taken.
- Ours, with one change: `check.py` reads the TC sheet folder from env `E27_EXD` when set (default unchanged: the installed D: path). This closes the REVIEW nit "machine-specific EXD path". Nothing else differs from the reviewed patch.

## Files the patch adds (FINAL/x-hw-1.patch, LF, 6 new files, modifies nothing; all under data/original-client/quests/e27-x-hw-1/)
67136.json, scenes/67136.json, inventory.json, register.json (copy in FINAL/), check.py, test_check.py

## Hooks the integrator must add
No code hooks and no HOOKS.md. Data merge only (register.json `merge`):
1. Append 67136.json to data/original-client/quests/playable.json `quests` and set `order`.
2. Copy scenes/67136.json to data/original-client/quests/scenes/67136.json (new file; no existing map).
3. Run `check.py --merged` (fails with 2 problems until 1 and 2 are done; that is expected).

## Switch
None. The scene dispatch path uses the existing OF_SCENES_NEW; the test path uses `--test-career-level 51`, OF_QUEST_TEST_AID=1 and `questgrant 67135`.

## Playable after integration: 1
- 67136 尋找勞班 (Lv51, talk-only, 緋桐 156 -> 胴割 145 -> 寶山 145). Hidden until the character is Lv51 and 67135 is completed (event_flow.py:387 compares mirror.level only; playable.json `selection.maxLevel` 50 is a builder filter, not enforced by the front, MEASURED by grep).
- Needs live measurement: the scene dispatch for step 1 / scene 3 is INFERRED (order-exact), never seen in the client. Shortest check = STATUS.md section 8.1 (talk to 緋桐, 胴割, 寶山 and log the EventStart scene ids; do the present-only actors 阿爾菲諾/緋桐 need spawning).
- The other 34 quests stay OPEN: 33 have no NPC table for 397, 401, 419 or 433; closed capabilities (event-enemies 10, eobj-interact 7, quest-battle 5, emote 1), unserved territories (398, 455-460, 479).

## Checks run (patch really applied into a fresh scratch git dir outside the repo, repo root D:/Download/remake as data source)
- `git apply --check FINAL/x-hw-1.patch` from the repo root at HEAD 26eea7f6: OK.
- `check.py`: 35 quests, 1 registered, 34 open, 0 problems (also with E27_EXD set).
- `test_check.py`: 0 failures (real data plus 19 mutations).
- Names: check.py re-reads Quest, ENpcResident, TerritoryType and PlaceName from the TC sheets; independent compare of all 35 inventory names with data/story/quests projections: 0 mismatches.
- Not rerun: the smoke-dotnet rules probe (lane folder only, not in the patch; 67136 data unchanged), game, server, run-suites.sh.

## Conflicts with other lanes
- No other register.json, patch or playable.json/definitions file defines 67136 or any slice quest (grep over work/e27/lanes/*/*.patch, */register.json, data/original-client/quests/*.json).
- Boundary: 67150 (position 35) is owned by x-hw-1 only; x-hw-2 FINAL no longer lists it. Tiling with the other slices: x-hw-2 36-70, x-hw-3 71-104, x-hw-4 105-138.
