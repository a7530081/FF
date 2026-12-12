# READY: c5-dt-jobs (2026-12-12)

**Verdict: ready-data-only**

## Version chosen
Codex version: none. No `work/codex/takeover2/c5-dt-jobs/` exists, and no `takeover2/wave*` or `waves45` STATUS mentions the lane (grep). Ours is used. Codex `dt-base/routes/job-quests.json` stays an id cross-check only (12 ids, 0 name mismatches, recorded in `register.codexClue`).

## Patch
`c5-dt-jobs.patch` was regenerated with `build_dtjobs.py` against HEAD 5e744f74 (the data/src/tools trees are identical to f61df076; later commits touched only work/codex).
- Diff against the lane's old patch: only the embedded `head` string and three `ClientQuests.cs` line labels changed (101→105 FrontServedCapabilities, 355→367 CategoryJobs, 87→89 ClassJobIds; re-read at HEAD). The classification did not change.
- `git apply --check` from the repo root: OK.
- It adds 72 new files and touches no existing file:
  - `data/original-client/quests/e27-dt-jobs/<id>.json` x47 + `register.json`
  - `data/original-client/e27-dt-abilities/<JOB>.json` x21 + `index.json`
  - `tools/original-client/quests/e27_dt_jobs/check.py`, `test_check.py`

`register.json` here is a copy of the patched register.

## Hooks and switch
- Hooks the integrator must add: none. Nothing reads the two folders; the checker scans the code to prove it.
- Switch: none. This is data only: `register.quests` is empty, and every draft and the register say `registered/enabled/live=false`.

## Playable after integration: 0
The 7 要改 candidates and what each still needs. All 7 share these blockers: no e25d definition (steps and scene dispatch undecoded), the job model (`ClassJobIds` ends at NIN 30, and there are no keys for ClassJobCategory 186-190), and level cap 50 in the playable list builder.

| Quest | Name (TC) | Level | Extra needs |
|---|---|---|---|
| 70358 | 人與人之間 | 98 | scene map for the role quests |
| 70363 | 面對毒素，忍耐者與祛除者 | 96 | scene map for the role quests |
| 70360 | 海都毒果風波 | 90 | scene map; NPC data for an unserved territory |
| 70367 | 海域之爭 | 92 | scene map; NPC data for an unserved territory |
| 70368 | 兩個騙子 | 94 | scene map; NPC data for an unserved territory |
| 70376 | 間諜！盜賊團的大陰謀！ | 98 | scene map; NPC data for an unserved territory |
| 70384 | 自稱毒蛇劍士的男人 | 80 | VPR job grant (ClassJob 41, soul crystal); completion gate outside the sheet (70287, 70399); scene order is inferred |

The other 40 quests are 先留. They need the eobj-interact, event-enemies, quest-battle (10) or emote capabilities and/or unserved territories; the per-quest list is in `register.held`.

The 180 ability rows are a table only. 0 are implemented in Combat, and adding them is job-lane rule code.

Live measurements still needed (from STATUS section 6):
1. Offline probe `AcceptBlock(70384)` at Lv80 with no prerequisites done.
2. Scene-map builder over 70353-70383 and 70724-70727, then play 70358 in the client.
3. Capture the 70384/70390 turn-in packets before modelling ClassJob 41/42.
4. Quest LGB placement for the BNpcName of the kill steps.

## Checks run (Python venv `-I -B -X utf8`, scratch copy = `git archive HEAD data src tools` outside the repo)
- `build_dtjobs.py D:/Download/remake <scratch stage>`: 47 quests; servedOnly 7; owners {}; ability mismatch {}.
- Real apply of the FINAL patch in scratch.
  - `check.py <scratch>`: 47 quests, 180 rows, 0 problems.
  - `test_check.py <scratch>`: 17 checks passed (1 clean + 16 mutations rejected).
- Independent name spot-check with `tools/store/exdio`, a different reader from the lane's: 10 random quest names against the Quest sheet col 0 (70383 70370 70395 70386 70725 70375 70362 70377 70353 70376) and 10 random action names against Action col 0. 0 mismatches.
- ClientQuests.cs lines 89, 105 and 367 were re-read at HEAD and match the labels.

## Conflicts with other lanes
- **c5-dt-optional**: all 47 ids are also in its inventory, not only the 3 that WAVE5 names (70358, 70363, 70384).
  - Rule (WAVE5 section 0.4): jobs wins.
  - The FINAL c5-dt-optional patch no longer ships definition files for these 47. Its inventory keeps them with `ownedBy: c5-dt-jobs`.
  - Apply both FINAL patches; they do not collide on paths.
- **Other lanes**: no other lane's patch or register defines any of the 47 ids or writes `e27-dt-jobs` / `e27-dt-abilities` (scan of all `work/e27/lanes/*/register*.json` and `*.patch`). The x-dt-1/2/3 lanes own the main story only.

## Final recheck
At HEAD 147766fd, `git apply --check` passed for all four c5-dt FINAL patches. Since f61df076 only `work/codex/` has changed. All four FINAL patches were applied together in one scratch tree and every lane checker passed there: currents fails 0, optional FAIL 0, jobs 0 problems, duties 0 issues.
