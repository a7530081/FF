# E28 lane replay-msq-1: STATUS (2026-12-13)

Engineering data only. Nothing here was played in the client; no game, server or listener was started; main tree untouched (read-only git, writes only to this folder and a scratch directory outside the repo).

## Scope
First third of the 2.0 main story = the first n//3 = 72 of the 218 quests with `patch == "2.0"` in `data/original-client/catalogue/msq.json` order (orders 1-72, 65575 歡迎來到森林之都 ... 66043 海都與沙都). This is the same rule replay-msq-2 uses (it starts at index 72, order 73), so the folders do not overlap. (MEASURED: msq-2 `index.json` selection text + my computation.)

## Format
Adopted replay-msq-2's `e28-replay-quest/1` (no tool-walker folder exists; replay-real-host has no per-quest format, only scripted scenarios). Additions are in `tests/fixtures/e28-replay/msq-1/FORMAT.md`: `attune-aetheryte` op, `setup` block, `playableStepsMatch`.

## Deliverable
`replay-msq-1.patch`: 77 new files, 0 edits: 72 `tests/fixtures/e28-replay/msq-1/<id>.json`, `index.json`, `FORMAT.md`, and `tools/e28_replay/{build_msq1,check_msq1,test_check_msq1}.py`. `git apply --check` from the repo root: pass (MEASURED, this run). Applied to an empty scratch repo: checker and tests pass there.

## What I ran
- `build_msq1.py --root D:/Download/remake`: 72 fixtures.
- `check_msq1.py --root D:/Download/remake --fixtures <applied scratch> --rebuild`: PASS, 0 errors, 9 warnings (byte-identical rebuild).
- `test_check_msq1.py` (7 unit tests incl. mutation tests: wrong name, broken seqAfter chain, bad path ref, kill without name, missing fixture): OK.
- Checks inside the checker: selection equals the catalogue; names, previous quests, issuer/receiver equal the catalogue; accept(0)..report(255) with `seqAfter` chain; action numbering; path references resolve; actor ids appear in data/story scriptActors (warn only); attune ops equal the story's Aetheryte todos; `setup` equals the catalogue; kill BNpcName id/name consistent.
- Not run: any walker, host, game, suite.

## Contents (MEASURED by counting the fixtures)
Actions: talk-issuer 72, talk 196, interact-eobj 84, handover 37, attune-aetheryte 8, quest-battle 12, kill 15, enter-area 5, emote 1, range-listener 1. Source for all 72: `definitions-e25d.json` (INFERRED where the definition's `confidence` is not `structure`; each scene-bearing action carries `sceneBinding`/`sceneLabel`). Rewards come from the definition block; names are the TC sheet strings via the definition and the checker compares them with the catalogue and data/story.

## Labels
- MEASURED-live: only the questHandlerId rule for 66130 and 66105 (replay-real-host live_replay_data.py, log3) and the accept/NpcTrade return shapes cited from work/e28/live3.md:45,:79 and replay-real-host R3-R11. No fixture asserts client behaviour.
- INFERRED: step completion rule from `completesStep`; path walk (every completing action plus kill/emote/enter-area/quest-battle/attune, all-of for multi-target steps).
- OPEN (listed in each fixture's `open`/`gates` and as checker warnings):
  - 7 steps have no completing action in the definition: 66086 s1, 65856 s3, 66005 s4, 65939 s2, 65697 s3, 65950 s3, 65983 s2.
  - 66039 s1: the event-enemy kill has no BNpcName in the definition (BNpcBase 187, Level row 3952090); name left null, not invented.
  - 69390: playable.json differs from e25d in one kill's `spawnTerritories` only (`playableStepsMatch` false).

## Lane variants not folded in
Eight in-scope quests have other E27 lanes' definition overlays whose actions differ from e25d (found by rebuilding with them in scratch): 65665 (gap-data-3, gap-order-4), 65697 (gap-data-2, gap-order-4), 65856 (gap-data-5, gap-data-6), 65872 (gap-order-4), 65950 (gap-data-1), 66005 (gap-data-2), 66086 (gap-data-1). Several target exactly the OPEN steps above. Overlays are unmerged patches, so fixtures follow e25d; once those lanes merge, rebuild with `build_msq1.py --overlay <dir>` (supported, same as msq-2) and rerun the checker. Seven more quests (65575, 65621, 65659, 65923, 66087, 66106, 69389) have overlays of another shape (no per-step interactions), not comparable. `playable.json` is slimmer than e25d (drops areaRows/targetEobj) but carries the same actions for all other quests that are in it (39 match, 1 differs, 32 not listed).
