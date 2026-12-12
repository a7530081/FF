# READY: c5-dt-optional (2026-12-12)

**Verdict: ready-data-only**

## Version chosen
- Codex version: none. There is no `work/codex/takeover2/c5-dt-optional/`, and no takeover2 wave or waves45 STATUS mentions this lane.
- Ours is used, with the must-fix from `../REVIEW.md` applied.
- Codex `dt-base/optional-quests/inventory.json` stays an id-set clue only. Its 359 new ids equal our 371 minus its 12 excluded ids, which are VPR/PCT quests that c5-dt-jobs now owns.

## Patch
`c5-dt-optional.patch` was rebuilt with `src/build_dt_optional.py` (the FINAL builder) against HEAD 875044fd.
- Between f61df076 and 39ef0c3f, only `work/codex/` changed, so the inputs are unchanged.
- `git apply --check` from the repo root: OK.
- It adds **329 new files**, all under `data/original-client/quests/e27-dt-optional/`:
  - `inventory.json` and `register.json`;
  - `build_dt_optional.py`, `check_e27_dt_optional.py` and `test_e27_dt_optional.py`;
  - `definitions/<id>.json` x324.
- Change from the lane's old patch:
  - the 47 definitions owned by c5-dt-jobs were dropped;
  - inventory and register gained `ownedBy` / `ownedByOtherLane`;
  - the scripts were updated as listed in REVIEW;
  - the other 324 definitions are byte-identical.

The `register.json` in this folder is a copy of the patched register. `src/` holds the FINAL builder, checker, tests and make_patch.

## Hooks and switch
- Hooks the integrator must add: none.
- Switch: none. The data is inert: `registered`, `enabled` and `live` are false, `quests` is empty, and no code reads the folder.

## Playable after integration: 0
- **0 of the 324 quests defined here are free of territory and capability blockers.**
  - Every one has scene dispatch open, because none has a `scene-map.json` entry.
  - All 324 also touch at least one territory without NPC data.
  - 195 also need a closed capability (eobj-interact, event-enemies, emote).
  - 12 need instance-duty: 70497, 70498, 70500, 70501, 70549, 70550, 70769, 70826, 70827, 70828, 70830, 70862 (Arcadion and Echoes of Vana'diel).
- **The capabilities and measurements still needed:**
  - NPC/territory datasets for the 56 unserved TerritoryType rows;
  - the eobj-interact and event-enemies capabilities;
  - a scene map for each quest, built offline with `tools/story/build_scene_map.py` and then confirmed in the client by scene capture;
  - for the 12 duty quests, the duty path.
- **Feature-unlock quests:** 32, listed in `register.featureUnlockQuests`.
  - 24 of them are the non-MSQ aether-current quests of c5-dt-currents.
- The 3 quests that were 要改 earlier (70358, 70363, 70384) are now counted under c5-dt-jobs.

## Checks run
Python venv `-I -B -X utf8`. The scratch copy is `git archive HEAD data src tools`, taken outside the repo.
- **Build.** `E27_DT_JOBS_PATCH=<jobs FINAL patch> build_dt_optional.py D:/Download/remake <scratch stage>`:
  - 371 optional, 47 owned by jobs, 324 defined here, 0 registrable.
  - The jobs-lane id set equals the role/new-job set (asserted).
  - The Codex clue comparison is True.
- **Real apply of the FINAL patch in scratch** (`E27_TABLES` set to the TC sheet folder):
  - `check_e27_dt_optional.py <scratch>`: FAIL 0.
  - `test_e27_dt_optional.py <scratch>`: passed 16, failed 0. That is 1 clean pass, 11 mutations (the 4 on 70384/70358 retargeted to 70575) and 4 new ownership mutations.
- **With the c5-dt-jobs FINAL patch also applied in scratch:**
  - the optional checker gives FAIL 0;
  - the jobs checker gives 0 problems.
  - Removing `e27-dt-jobs/70384.json` makes the optional checker FAIL ("c5-dt-jobs definition ids differ"), so the cross-lane assertion bites.
- **Against the real repo.** `check_e27_dt_optional.py D:/Download/remake <scratch lane dir>` (this includes the walk of `work/original-client-run`): FAIL 0.
- **Name spot-check.** 10 definitions and 5 territories were read with `tools/store/exdio`: 0 mismatches. Details are in REVIEW.md.

## Conflicts with other lanes
- **c5-dt-jobs: 47 shared ids.** Resolved: jobs wins, and no definition files for them are shipped here. Apply both FINAL patches; their paths do not collide.
- **c5-dt-currents:** the 24 non-MSQ current quests (70575 70587 70583 70591 70600 70617 70610 70621 70630 70646 70639 70650 70666 70674 70676 70680 70689 70692 70695 70696 70710 70712 70714 70715) have inert 先留 definitions here. This complements the currents data and does not duplicate it.
- **x-dt-1/2/3:** they own the 125 main-story quests, which this lane excludes. There is no overlap (all other lane `register*.json` files and `*.patch` were scanned).

## Final recheck
At HEAD 147766fd, `git apply --check` passed for all four c5-dt FINAL patches. Since f61df076 only `work/codex/` has changed. All four FINAL patches were applied together in one scratch tree and every lane checker passed there: currents fails 0, optional FAIL 0, jobs 0 problems, duties 0 issues.

## Note
The lane-root `STATUS.md` is superseded where it differs from this file: it still reports 要改 3 and 376 files. The FINAL figures are 要改 0 here, 324 definitions and 329 files in the patch.
