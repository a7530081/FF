# READY: job-DRG (2026-12-12, HEAD 147766fd; `git apply --check` re-run OK at 26eea7f6, which changes nothing under data, src, tools or tests)

## Verdict
**ready-data-only.** This is an inert inventory. `register` is empty, nothing loads the folder, and there is no switch.

## Codex version
**None.** `work/codex/takeover2/job-DRG/` does not exist, so ours is used. One related Codex lane exists:
- `takeover2/quest-66241` covers 66241 傳說中的武器工匠, the second prerequisite of 66658. This lane lists 66241 as OPEN under `outsideRangePrerequisites`.
- I checked the name against the TC Quest sheet (row 66241 col 0 = 傳說中的武器工匠, native id SubWil142_00705). Codex's claimed prerequisite 70058 also exists in the sheet as 超越幻想，究極武器.
- The id belongs to that lane or side-thanalan. It is not taken into this lane, and the OPEN note here stays.

## Fixes applied
REVIEW.md had no must-fix items. One fix came from my own review:
- `build_lane.py` hardcoded the label `event_flow.py:374`. `SUPPORTED_CAPABILITIES` is now on line 376.
- The builder now derives both labels from the files (`line_of`). The `ClientQuests.cs:105` label was still correct.
- The only data change is 66658.json `e27.blockers[hand-over-needs-switch].label`, which now reads `event_flow.py:376`.
- `stage/` was refreshed to the regenerated output.

## Files the patch adds
`FINAL/job-DRG.patch` adds 11 files and edits none. SHA-256: cc33373e18d509cb03693d2dab8d3d6bf6557cc0b1e9375d9fa95a7e88a8175a.
- `data/original-client/quests/e27-job-DRG/{65975,66603,66604,66605,66606,66607,66608,66658,67225}.json`
- `data/original-client/quests/e27-job-DRG/register.json` (FINAL/register.json is a copy)
- `tests/e27-job-DRG/check_job_drg.py`

## Hooks and switch
- **Hooks the integrator must add:** none.
- **Switch:** none. The files are data only: no loader reads `e27-job-DRG/`, there is no `playable.json` row and no `OF_*` flag.
- **66608** already has a `playable.json` row (tier D). Do not add a second row.

## Playable after integration: 0
Every quest needs a capability that is not served. The served set is cutscene, guild-join, hand-over and scene-zone-move (ClientQuests.cs:105 and event_flow.py:376).

| id | name (TC) | Lv | capability still needed | live measurement still needed |
|---|---|---|---|---|
| 65975 | 勇氣的證明 | 30 | eobj-interact, quest-battle (QB 9, 10) | QB entry, waves and timer; EObj 2001842/2001843 placement |
| 66603 | 龍眼 (unlocks DRG) | 30 | event-enemies | what EObj 2002421/2002422 do; nameplate of 翼蜥母體; order-dp scenes. gap-order-4 has an order-cleared scene map for 66603 |
| 66604 | 戰神之槍 | 35 | event-enemies | nameplate 馴養的死亡凝視 (pairing INFERRED) |
| 66605 | 無法抹消的爪痕 | 40 | event-enemies | nameplates 流浪禍蛛蠍 / 流浪靈蛛蠍 |
| 66606 | 雙龍邂逅 | 45 | eobj-interact, event-enemies | gear hand-outs at steps 4/6/8; event items 2000814/2000815; order-dp |
| 66607 | 邪龍之聲 | 45 | event-enemies | step 1 「吹〔…〕」 use-item; event item 2000824 |
| 66608 | 蒼天之龍騎士 | 50 | eobj-interact, quest-battle (QB 72) | QB 72 entry and waves (already in playable.json, held) |
| 66658 | 復甦的上古武器（穿心槍蓋博爾格） | 50 | eobj-interact, instance-duty (6 duties); hand-over needs OF_QUEST_ALLOW_HANDOVER=1 | "as DRG / equipped" checks; also needs 66241 |
| 67225 | 飛躍極限 | 50 | event-enemies | ENpc 1013437 placement; 部落高速飛龍 nameplate |

Granted actions, unchanged: 猛槍 85, 跳躍 92, 迴避跳躍 94, 死天槍 86, 龍翼滑翔 36951 and 龍炎衝 96.

## Checks run
I used the venv python with `-I -B -X utf8`. The scratch copy is outside the repo: `git archive HEAD data/original-client/quests src/Reimagined.Runs/ClientQuests.cs work/original-client-run/event_flow.py`, plus local copies of `data/story/jobquests/*.json` and `evidence/jobs/*.json`. Both of those folders are gitignored local data.

1. **Regeneration.** `build_lane.py` ran against the scratch HEAD root. The output is byte-identical to the old `stage/` except the label fix. The patch differs from the old one in that one line only.
2. **Apply check.** `git apply --check FINAL/job-DRG.patch` from the repo root: OK.
3. **Real apply and checker.** I applied the patch for real in a clean scratch git, then ran `tests/e27-job-DRG/check_job_drg.py --root .`: 365 passed, 0 failed.
4. **Mutations, each rejected:**
   - renamed a name in 66603: 2 failed
   - put a quest into register: 2 failed
   - added quest-battle to both served sets: 3 failed
5. **Independent TC-sheet spot-check.** I used `tools/store/exdio.py`, not the lane's reader, on 32 entries, with 0 mismatches:
   - Quest: all 9
   - Action: 92, 94, 96, 36951
   - Item: 1885, 2753, 3827
   - ENpcResident: 1003075, 1007564, 1013437
   - BNpcName: 2029-2037, 4085, 1843-1845

   The BNpcName rows carry these strings, but the pairing to the event enemies is still INFERRED.
6. **Inertness.** No reader of `e27-job-*` or of recursive globs over `data/original-client/quests` was found in src, tools, tests or work/original-client-run.

7. **Checker location.** `tests/e27-job-DRG/` holds only a Python file, not a csproj. `work/e14/run-suites.sh` and `tools/suite/` (untracked, someone else's work in progress) were read, not run. Neither enumerates `tests/*/` expecting a project; `tools/suite/map.json` maps known `tests/Reimagined.*` prefixes only. No hook is needed. If the suite later rejects unmapped paths, map this prefix to no suite.

Not run: .NET, suites, client, server, `check_enemy_names.py`.

## Conflicts with other lanes defining the same ids
No other lane registers any of these ids. Path collisions: none.
- **65975:** class-LNC ships `e27-class-LNC/65975.json`. Register it from one source only. class-LNC owns the LNC class chain.
- **66603:** gap-order-4 ships `e27-gap-order-4/66603.json` and `scenes/66603.json` with the order gate cleared statically. Take its scene map when 66603 is registered.
- **Held or listed only:** 66604 (gap-cap-4), 66605 (gap-data-4), 66608 (gap-cap-4, playable.json), 66658 (gap-order-5).
- **67225:** c5-hw-jobs/FINAL/READY.md (line 72) lists 67225 under "First quests owned by other lanes (no second file here)", so this lane owns 67225; c5-hw-jobs ships no file for it.
- **Prerequisites not in this lane:** 66241 belongs to side-thanalan or Codex quest-66241. 65974 and 66049 are owned elsewhere.
- **After integration:** if another lane changes FrontServedCapabilities or SUPPORTED_CAPABILITIES, rerun `build_lane.py` and then the checker. The checker fails on a changed served set by design.
