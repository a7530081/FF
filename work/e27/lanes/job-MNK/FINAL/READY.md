# READY: job-MNK (2026-12-12, HEAD 147766fd; `git apply --check` re-run OK at 26eea7f6, which changes nothing under data, src, tools or tests)

## Verdict
**ready-data-only.** This is an inert inventory. `register` is empty, nothing loads the folder, and there is no switch.

## Codex version
**None.** `work/codex/takeover2/job-MNK/` does not exist, so ours is used.
- `takeover2/quest-66241` covers the OPEN prerequisite 66241 of 66657.
- I confirmed the name in the TC Quest sheet: row 66241 = 傳說中的武器工匠.
- The id belongs to that lane or side-thanalan. This lane keeps it as an external prerequisite.

## Fixes applied
REVIEW.md had no must-fix items, and my review found nothing to fix in the data.
- `build_job_mnk.py` regenerated against the scratch HEAD root: byte-identical to the old `stage/`.
- The FINAL patch equals the old `job-MNK.patch` except for `index` lines.
- STATUS.md says `ClientQuests.cs:101` in one place. It is now line 105. That is STATUS text only and not in the data.

## Files the patch adds
`FINAL/job-MNK.patch` adds 13 files and edits none. SHA-256: 1fb05f08b333409fc3f0aff40286bbc98985a11462ae86e5503d2c45f5155f06.
- `data/original-client/quests/e27-job-MNK/{66098,66102,66103,66597,66598,66599,66600,66601,66602,66657,67562}.json`
- `data/original-client/quests/e27-job-MNK/register.json` (FINAL/register.json is a copy)
- `data/original-client/quests/e27-job-MNK/check_job_mnk.py`. The checker sits inside the data folder. No loader globs that folder; I grepped src, tools, tests and work/original-client-run.

## Hooks and switch
- **Hooks the integrator must add:** none.
- **Switch:** none. The files are data only.
- **Note for later:** the job unlock (66597 武僧之證, `unlocksJob`) and the granted actions have no consumer in src. That is a future rule, not a hook of this lane.

## Playable after integration: 0
The served set is cutscene, guild-join, hand-over and scene-zone-move.

| id | name (TC) | Lv | capability still needed | live measurement / gate |
|---|---|---|---|---|
| 66098 | 點燃鬥魂 | 20 | event-enemies, quest-battle (QB 31) | BNpcBase 139 has no BNpcName; step 4 has no scene |
| 66102 | 烈火光明星，馳騁奔流星 | 25 | eobj-interact, quest-battle (QB 32) | step 3 order-dp |
| 66103 | 拳聖 | 30 | quest-battle (QB 33, 34) | QB 34 entry not aligned; step 3 order-dp |
| 66597 | 亡國的雷鳴 (unlocks MNK) | 30 | eobj-interact, quest-battle (QB 70) | EObj 2002439/2002440 scenes; QB 70 entry; does the 武僧之證 grant show |
| 66598 | 藍色的戰場 | 35 | eobj-interact, event-enemies | step 2 order-dp; kill BNpcName |
| 66599 | 不和的旋律 | 40 | eobj-interact, event-enemies | step 3 order-dp |
| 66600 | 脈輪的波紋 | 45 | eobj-interact, event-enemies | step 2 order-dp |
| 66601 | 無明的內地 | 45 | eobj-interact, event-enemies | BNpcBase 348/81/345 have no BNpcName; K2 OPEN |
| 66602 | 廢王的回歸 | 50 | eobj-interact, quest-battle (QB 71) | QB 71 entry is order-dp |
| 66657 | 復甦的上古武器（釋法來） | 50 | eobj-interact, instance-duty | step 1 order-dp; needs 66241 |
| 67562 | 全新的脈輪 | 50 | event-enemies | BNpcBase 777 has no BNpcName; K2 OPEN |

## Checks run
I used the venv python with `-I -B -X utf8`. The scratch copy is outside the repo: `git archive HEAD` of the quests data, ClientQuests.cs and event_flow.py, plus local copies of gitignored `data/story/jobquests` and `evidence/jobs`.

1. **Apply check.** `git apply --check FINAL/job-MNK.patch` from the repo root: OK.
2. **Real apply and checker.** I applied the patch for real in a clean scratch git, then ran `check_job_mnk.py --root .`: RESULT PASS (11 files, 0 registered, 11 held).
3. **Mutations, each rejected:**
   - name renamed: FAIL 1
   - held quest moved into register: FAIL 4
   - quest-battle added to both served sets: FAIL 11
4. **Independent TC-sheet spot-check.** I used `tools/store/exdio.py` on 23 entries, with 0 mismatches:
   - Quest: all 11
   - Action: 69, 70, 16473, 25762
   - Item: 3559, 3791, 5825
   - ENpcResident: 1001286, 1003890, 1013978
   - BNpcName: 1839 不悔拳手, 2024 乙太纏繞的水母

Not run: .NET, suites, client, server.

## Conflicts with other lanes defining the same ids
No lane registers any of these ids. Path collisions: none.
- **66098, 66102, 66103:** class-PGL also ships definitions (`e27-class-PGL/`). class-PGL's READY records the same overlap. Register each id from one source only; the class lane owns class quests below Lv30.
- **Held or listed only:** gap-data-2/3/4/6, gap-order-1/3/4/5/6 and gap-cap-4 list several ids as held, and c5-hw-jobs lists 67562.
- **67562:** c5-hw-jobs/FINAL/READY.md (line 72) lists 67562 under "First quests owned by other lanes (no second file here)", so this lane owns 67562; c5-hw-jobs ships no file for it.
- **WAVE3 note:** this lane's definitions are verbatim e25d copies, which is why WAVE3 counts them as "缺資料".
- **After integration:** if the served set changes, rerun `build_job_mnk.py <root>` and then the checker. The checker parses both served declarations by regex.
