# READY: job-PLD (2026-12-12, HEAD 147766fd; `git apply --check` re-run OK at 26eea7f6, which changes nothing under data, src, tools or tests)

## Verdict
**ready-data-only.** This is an inert inventory. `register` is empty, nothing loads the folder, and there is no switch.

## Codex version
**None.** `work/codex/takeover2/job-PLD/` does not exist, so ours is used.
- `takeover2/quest-66241` covers the OPEN prerequisite 66241 of 66656. The name is confirmed in the TC Quest sheet.
- That id belongs to that lane or side-thanalan, not this one.

## Fixes applied
REVIEW.md had no must-fix items, and my review found nothing to fix. **There is no change to the patch.**
- The FINAL patch is byte-equal to the old `job-PLD.patch` apart from `index` lines.
- `build_job_pld.py` regenerated against the scratch HEAD root: byte-identical data.
- Housekeeping only: the working copy of `stage/.../check_job_pld.py` had CRLF from checkout (core.autocrlf). The old patch was already LF. I normalised the working copy to LF so a patch rebuilt from `stage/` stays LF.

## Files the patch adds
`FINAL/job-PLD.patch` adds 13 files and edits none. SHA-256: ef94f9f9ab40a946ed680d6c23a0730521421a22cadb4cf7ae0a77cf1215fff8.
- `data/original-client/quests/e27-job-PLD/{65799,65800,65801,66591,66592,66593,66594,66595,66596,66656,67568}.json`
- `data/original-client/quests/e27-job-PLD/register.json` (FINAL/register.json is a copy)
- `data/original-client/quests/e27-job-PLD/check_job_pld.py`. No loader globs that folder.

## Hooks and switch
- **Hooks the integrator must add:** none.
- **Switch:** none. The files are data only.
- **66595** already has a `playable.json` row (tier D). Do not add a second row.

## Playable after integration: 0

| id | name (TC) | Lv | capability still needed | live measurement / gate |
|---|---|---|---|---|
| 65799 | 蠢動的黑暗 | 20 | eobj-interact, quest-battle | steps 2, 3, 5 order-dp |
| 65800 | 利劍與鐵拳的交鋒 | 25 | event-enemies, quest-battle | step 5 has no scene; K2 OPEN |
| 65801 | 納爾札爾雙劍 | 30 | event-enemies, quest-battle (QB 23) | BNpcBase 1240/1241/1242 have no BNpcName; does QB 23 start from scene 11 |
| 66591 | 自由騎士的誓約 (unlocks PLD) | 30 | eobj-interact, event-enemies | 篝火鐵籠 scene; BNpcBase 18/19 names INFERRED; is the unlock gated only by 騎士之證 |
| 66592 | 敬仰的背影 | 35 | event-enemies | scene dispatch incomplete |
| 66593 | 失望、憤怒、責任 | 40 | event-enemies | BNpcBase 383 name INFERRED |
| 66594 | 勾心鬥角 | 45 | event-enemies | scene dispatch incomplete |
| 66595 | 各懷異心 | 45 | eobj-interact, quest-battle (QB 68) | already in playable.json, held |
| 66596 | 高舉騎士的聖劍 | 50 | eobj-interact, quest-battle (QB 69) | QB 69 entry is order-dp; step 1 order-dp |
| 66656 | 復甦的上古武器（無鋒劍柯塔納） | 50 | eobj-interact, instance-duty | step 1 order-dp; needs 66241 |
| 67568 | 尋找聖劍 | 50 | event-enemies | step 4 order-dp |

## Checks run
I used the venv python with `-I -B -X utf8`. The scratch copy is outside the repo: `git archive HEAD`, plus local gitignored `data/story/jobquests` and `evidence/jobs`.

1. **Apply check.** `git apply --check FINAL/job-PLD.patch` from the repo root: OK, no whitespace warnings.
2. **Real apply and checker.** I applied the patch for real in a clean scratch git, then ran `check_job_pld.py`: RESULT PASS (11 files, 0 registered, 11 held).
3. **Mutations, each rejected:**
   - name: FAIL 1
   - held quest moved into register: FAIL 5
   - quest-battle added to both served sets: FAIL 11
4. **Independent TC-sheet spot-check.** I used `tools/store/exdio.py` on 23 entries, with 0 mismatches:
   - Quest: all 11
   - Action: 27, 29, 30, 3542
   - Item: 2257, 2755, 3045
   - ENpcResident: 1001285, 1001739, 1003995
   - BNpcName: 1839, 1840

Not run: .NET, suites, client, server.

## Conflicts with other lanes defining the same ids
No lane registers any of these ids. Path collisions: none.
- **65799, 65800, 65801:** class-GLA holds these as blocker rows only. Its READY says "job-PLD owns the definition".
- **Held or listed only:** gap-order-3, gap-order-4, gap-data-1, gap-data-2, gap-data-6, gap-cap-2, gap-cap-3 and gap-cap-4 list various ids as held, and c5-hw-jobs lists 67568.
- **67568:** c5-hw-jobs/FINAL/READY.md (line 72) lists 67568 under "First quests owned by other lanes (no second file here)", so this lane owns 67568; c5-hw-jobs ships no file for it.
- **After integration:** if the served set changes, rerun the builder and then the checker.
