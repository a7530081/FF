# READY: c5-ew-jobs

- **Verdict:** ready-data-only
- **Version chosen:** this lane. There is no `work/codex/takeover2/c5-ew-jobs`. Codex's `expansion-handoff/job-quests` and `ew-base/jobs-systems/jobs.json` are clue data only. They cover RPR/SGE and list the role quests only as `group: other`, without the class gate. Codex has no competing ability table.
- **Single owner of the 34 role quests:** 69638-69667 and 70115-70118. c5-ew-optional also wrote drafts for the same 34 ids. Following the WAVE5-SUMMARY 0.4 rule ("jobs lane wins"), the c5-ew-optional FINAL patch drops them. This lane's drafts are stricter: all 34 are 先留 here because the class gate is not enforced. c5-ew-optional had marked 7 of them 要改.
- **Regeneration:** `build_ew_jobs.py` was rerun at HEAD 5e744f74. The only difference from the lane patch is the `head` field in 3 files.
- **Files the patch adds** (73):
  - under `data/original-client/quests/e27-ew-jobs/`: `<id>.json` x46, `register.json`, `inventory.json`, `inventory.md`, `build_ew_jobs.py` and `check_ew_jobs.py`;
  - under `data/original-client/e27-ew-abilities/`: `index.json` and 21 `<ABBR>.json`.
- **Hooks the integrator must add before any quest of this lane is registered** (none is in the patch):
  1. `ClientQuests.AcceptBlock` / `CategoryJobs`: add ClassJobCategory 34, 142, 180, 181 and 186-190 (or read the ClassJobCategory sheet), plus a `ClassJobRequired` check. The admitted jobs are in each draft's `classGate.jobsAdmitted`.
  2. The `previousJoin` rule for 70115, whose real rule is OPEN.
  3. A job-unlock capability for 69603 and 69609: soul crystal 賢者之證 33355 / 奪魂者之證 33354 and the job change.
- **Switch name:** none. `register.json` has `quests: []` and `registered/enabled/live:false`, and nothing reads `e27-ew-jobs` or `e27-ew-abilities`.
- **Playable after integration:** 0 of 46 quests. All 46 still need hook 1 (class gate). Beyond that:
  - 10 need only served capabilities plus one more blocker each: 69603, 69606, 69612, 69644, 69647, 69648, 69653, 69659, 69660 and 70115. The extra blockers are NPC data for the territory, 69954 這個世界的末日 being reachable, or scene dispatch.
  - 36 need eobj-interact, 16 event-enemies with BNpcName binding and 10 quest battles (5048, 5050, 5052-5059).
  - Live measurements are in STATUS.md section 9: the role-quest class gate and first scene, 70115 join semantics, and the 69603/69609 job change.

  The ability tables (94 actions and 97 traits, Lv 81-90, installed 7.x values) are inert reference data. Using them in combat needs engine work and is not measured here.
- **Checks run** (scratch, outside the repo):
  - `git apply --check FINAL/c5-ew-jobs.patch` from the repo root: OK.
  - Applied in an empty git repo, `check_ew_jobs.py --selftest` (EWJ_ROOT = repo, read-only): 0 failures, 46 quests, register empty, 94/97 rows, 18 of 18 planted mistakes caught.
  - Independent spot-check via tools/store/exdio: 10 quest names, items 33355 and 33354, and quest 69954. 0 mismatches.
  - REVIEW.md checked 49 action and trait rows with no difference.
- **Conflicts:** the 34 role-quest ids are also drafted by c5-ew-optional, and the conflict is resolved in that lane's FINAL. No other lane patch adds these 46 ids. x-ew-2 drafts 69954, which this lane only references.

- **Recheck at a later HEAD:** `git apply --check` passed again at HEAD 39ef0c3f, the newest HEAD seen during this pass.
- **Codex tables checked:** `work/codex/takeover2/{wave2,wave3,waves45}/STATUS.md` have no row for this lane. No takeover2 folder carries this lane's name.
- **Full register scan:** I parsed every other `work/e27/lanes/*/register.json` and `*/FINAL/register.json` (JSON walk, not filenames) against this lane's ids. The only numeric hits are territory ids in blocker text, such as 796 天青鬥場 in c5-shb-jobs and 886 蒼天街 in c5-hw-optional. They are coincidences, not definitions, so there is no conflict.
