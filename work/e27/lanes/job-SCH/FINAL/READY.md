# READY: job-SCH (2026-12-12, HEAD 147766fd; `git apply --check` re-run OK at 26eea7f6, which changes nothing under data, src, tools or tests)

## Verdict
**ready-data-only.** This is an inert inventory. Every wrapper has `enabled`, `registered` and `live` set to false, `register` is empty, nothing loads the folder, and there is no switch.

## Codex version
**None.** `work/codex/takeover2/job-SCH/` does not exist, so ours is used.
- `takeover2/quest-66241` covers 66241, the second prerequisite of 66663. The name is confirmed in the TC Quest sheet.
- That id belongs to that lane or side-thanalan, not this one.

## Fixes applied
REVIEW.md had no must-fix items. Its optional follow-up was to rerun the checker after the ClientQuests.cs change. My review found a real gap behind that follow-up and fixed it.

**The problem.** `check_job_sch.py` and `build_job_sch.py` hardcoded the served set. The checker only tested that the four snapshot names appear inside `FrontServedCapabilities`. Adding a capability therefore went unnoticed: with quest-battle added to both sets, the old checker still said OK, although 66633, 66635, 66638 and 65997 would no longer be blocked.

**The fix.** Both tools now read the served set from the source files: `ClientQuests.cs` FrontServedCapabilities AND `event_flow.py` SUPPORTED_CAPABILITIES, the same rule the DRG/MNK/PLD lanes use. The checker then requires `inventory.json servedCapabilities` to equal that set, and otherwise fails with "rerun build_job_sch.py". The same mutation now fails with 6 failures.

The regenerated data is byte-identical to the old `stage/`. Only the two tools changed, both in the patch and in `stage/tools`.

## Files the patch adds
`FINAL/job-SCH.patch` adds 16 files and edits none. SHA-256: 9a86fc45188c6d5a6c1716386dbde0f5354be80e736018a95e4b802db2f01e84.
- `data/original-client/quests/e27-job-SCH/{65995,65996,65997,66049,66633,66634,66635,66636,66637,66638,66663,67207}.json`
- `data/original-client/quests/e27-job-SCH/inventory.json` and `register.json` (FINAL/register.json is a copy)
- `tools/e27/job_sch/build_job_sch.py` and `check_job_sch.py`

## Hooks and switch
- **Hooks the integrator must add:** none.
- **Switch:** none. The files are data only.
- **66633 and 66049** already have `playable.json` rows. Do not add second rows.
- **66049's file here** is a prerequisite record only. Its owner is the MSQ list.

## Playable after integration: 0

| id | name (TC) | Lv | capability still needed | live measurement / gate |
|---|---|---|---|---|
| 66633 | 被遺忘的學問 (unlocks SCH) | 30 | quest-battle (QB 83) | is it offered after 65997 + 66049; QB 83 entry scene; job-change prompt. Already in playable.json |
| 66634 | 找回失去的記憶 | 35 | eobj-interact | steps 1, 2 order-dp |
| 66635 | 現實化的怨恨 | 40 | quest-battle (QB 84) | QB enemy names and actions |
| 66636 | 還原古代設計 | 45 | eobj-interact, event-enemies | kill BNpcName null; do the hand-overs give apparel |
| 66637 | 軍事學治療法 | 45 | event-enemies | 復原 on wounded soldiers; K2 OPEN |
| 66638 | 新時代的學者 | 50 | quest-battle (QB 85) | step 1 order-dp |
| 66663 | 復甦的上古武器（萬辭全書） | 50 | eobj-interact, instance-duty | step 1 order-dp; needs 66241 |
| 67207 | 再會石綠湖 | 50 | eobj-interact, event-enemies | step 3 order-dp |
| 65995 | 固執的夾擊戰術 | 20 | eobj-interact, quest-battle (QB 52) | prerequisite 65994 is blocked |
| 65996 | 灑脫的佯攻戰術 | 25 | emote, eobj-interact, event-enemies | kill BNpcName null here. class-ACN binds 樹生蛞蝓 and notes that definitions-e25d repeats Level row 4264454 |
| 65997 | 巴術最高級命題的證明 | 30 | quest-battle (QB 53) | steps 4, 7 order-dp; system reward 217 is unnamed |

## Checks run
I used the venv python with `-I -B -X utf8`. The scratch copy is outside the repo: `git archive HEAD`, plus local gitignored `data/story/jobquests` and `evidence/jobs`.

1. **Regeneration.** `build_job_sch.py --root <scratch> --out <scratch>` (fixed version): 12 quests, register empty, data identical to the old stage.
2. **Apply check.** `git apply --check FINAL/job-SCH.patch` from the repo root: OK.
3. **Real apply and checker.** I applied the patch for real in a clean scratch git, then ran `tools/e27/job_sch/check_job_sch.py --root .`: OK.
4. **Mutations, each rejected:**
   - name: 1 failure
   - held quest moved into register: 3 failures
   - quest-battle added to both served sets: 6 failures. The old checker passed this one.
5. **Independent TC-sheet spot-check.** I used `tools/store/exdio.py` on 24 entries, with 0 mismatches:
   - Quest: all 12
   - Action: 185, 186, 188, 189
   - Item: 3050, 3581, 3800
   - ENpcResident: 1005235, 1005251, 1007846
   - BNpcName: 1830, 2055

Not run: .NET, suites, client, server.

## Conflicts with other lanes defining the same ids
No lane registers any of these ids. Path collisions: none.
- **65995, 65996, 65997:** also defined by job-SMN (`e27-job-SMN/`). WAVE2 says keep one copy. Since they are ACN class quests, register them from job-SMN or class-ACN, one source only. This lane's copies are records.
- **Held or listed only:** gap-cap-2, gap-cap-3, gap-cap-4, gap-order-1, gap-order-3, gap-order-4, gap-order-5 and gap-order-6 list various ids as held, and c5-hw-jobs lists 67207.
- **67207:** c5-hw-jobs/FINAL/READY.md (line 72) lists 67207 under "First quests owned by other lanes (no second file here)", so this lane owns 67207; c5-hw-jobs ships no file for it.
- **After integration:** if the served set changes, rerun `build_job_sch.py` and then the checker. The checker now fails until you do.
