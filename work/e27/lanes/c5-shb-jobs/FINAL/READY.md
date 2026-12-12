# READY c5-shb-jobs

- **Verdict:** ready-data-only.
- **Version chosen:** ours. There is no `work/codex/takeover2/c5-shb-jobs`. The Codex `expansion-handoff/job-quests` material and its other clues stay clue data. The lane cross-checked them per id; see STATUS "One version".
- **Patch:** `FINAL/c5-shb-jobs-final.patch` (sha256 58aa98d7…). It was regenerated with `make_patch.py D:/Download/remake <scratch>`, which runs `build_c5_shb_jobs.py`. `git apply --check` from the repo root passes at HEAD 147766fd.
  - Against the reviewed patch, only the recorded `head` stamp changed, in 3 files. Every value is identical, so the data is stable at the current HEAD.
- **Files added: 81, all new.**
  - `data/original-client/quests/e27-shb-jobs/`: 59 `<questId>.json` drafts, plus `register.json`, `inventory.json` and `check_shb_jobs.py`.
  - `data/original-client/e27-shb-abilities/`: 17 `<JOB>.json`, plus `index.json` and `check_shb_abilities.py`.
- **Must-fix items:** none in REVIEW.md. The WAVE5 overlap with c5-shb-optional (7 ids) is resolved on the optional side. That FINAL patch drops those drafts and marks all 59 ids as owned by this lane.
- **Switch:** none, and the data is inert.
  - The drafts are `registered:false, enabled:false`.
  - `register.register` is empty.
  - The checker fails if any `src/*.cs`, `work/original-client-run/*.py` or `tools/*.py` names either folder.
- **Hooks:** none for the data. The host changes the integrator needs later are listed in STATUS §5. They are owner calls and none is done:
  - add GNB, DNC, DRK, MCH, AST, SAM, RDM and BLU to `ClientQuests.ClassJobIds`, plus the job-grant path;
  - role-category acceptance;
  - Combat kits for the 87 unimplemented Lv71-80 main actions.
- **Playable after integration:** 0. `register` is empty and 0 of 59 quests pass the rule.
  - **Closest are 4 要改 quests:**
    - 68746 PLD and 68752 BLM need their prerequisites (SB Lv70 chains 68111 / 68128, role chain end 68784 / 69164, MSQ 69190) and a non-inferred scene dispatch. The live check is STATUS §4.1-4.2.
    - 68761 GNB and 68762 DNC also need the job model (`ClassJobIds`).
  - **The other 55 are held.** Their blockers:

    | Blocker | Quests |
    |---|---|
    | Closed capabilities (mostly eobj-interact, event-action, event-enemies, quest-battle) | 50 |
    | Unserved territories | 38 |
    | Kill targets without a BNpcName binding | 23 |
    | QuestBattle ids 5029/5030/5033/5034 with no sheet row | 4 |

  - **Abilities:** 91 main Lv71-80 rows, 53 related rows and 60 traits. They are reference data, and Combat implements 4 of the main rows.
- **Checks run.** All in scratch: the FINAL patch was really applied onto a `git archive HEAD` tree outside the repo. Gitignored `data/story/jobquests` was copied in because the job-genre rule needs it, and the sheets were passed with `--exd`.
  - `check_shb_jobs.py --exd <TC exd> --selftest`: `PASS: 59 quest files, register []`, with 9/9 mutations caught.
  - `check_shb_abilities.py --exd <TC exd> --selftest`: `PASS: 17 jobs, 91 actions, 53 related, 60 traits`, with 9/9 mutations caught.
  - An independent `tools/job_audit/local_excel` spot-check matched 10/10: 10 random quest drafts (name) and 10 random actions (name and level).
  - Integration note: without `data/story/jobquests` (gitignored, local), `check_shb_jobs.py` fails with "quest file set differs". Run it in the real tree, where the folder exists.
- **Conflicts with other lanes:**
  - **c5-shb-optional:** the 7 shared draft ids 68746, 68752, 68761, 68762, 70309, 70310 and 70313 are resolved. Optional FINAL ships no draft for any of the 59 ids, and its checker compares `ownedByOtherLanes` with this lane's files.
  - **c5-sys-blue-mage:** references 70310-70312 as `previousQuest/requiredForQuest` gates. That is a reference, not a definition.
  - **c5-sys-achievements:** references 68746-68760 in `quest-complete` rules. Also a reference.
  - **c5-sb-jobs:** owns the SB prerequisites. There is no path overlap.
  - **Paths:** no other lane patch adds these paths (scripted scan).
