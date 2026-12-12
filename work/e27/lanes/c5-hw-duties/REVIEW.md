# REVIEW: c5-hw-duties (2026-12-12, read-only)

Verdict: **integrate**

## Checks
- `git apply --check c5-hw-duties.patch` from repo root: OK. 12 files, all `new file` under `data/original-client/duties/e27-hw/`; no existing file touched. The `src/` copies of the checker and test, and the lane `register.json`, match the patch (line endings aside).
- Inert: every cfc file has `registration.enabled/registered:false`, `state:"registered-inert"`, `completion.enabled:false`, `finalDeathBinding:null`, and boss placement is OPEN. The checker fails on each of these (selftest mutations). Nothing in `src/` reads the subfolder: `DutyQuestResults` uses non-recursive `EnumerateFiles` and has no callers at HEAD, and `DutyHost` reads `clear-exp.json`.
- Paths and private data: the only absolute path is the env-overridable default `E27_TABLES` = the TC `named_tables/exd` folder in `check_e27_hw.py`. The same default already appears in `tools/job_audit/*.py`. No user names, no `C:\Users`, no network or process code.
- Names: I independently checked these against the installed TC sheets with `tools/job_audit/local_excel`. All matched verbatim.
  - 20 BNpcName Column0 entries: 3798, 3458, 3642, 4142, 3930, 3823, 3632, 4954, 5272, 1644, 5564, 3660, 3649, 3657, 3656, 4813, 4811, 4812, 4739, 3818.
  - 19 BNpcBase ModelChara/rank pairs: the 9 final bodies plus 4609/4917/5855/5856/5378/5379/5380/4423/4424/6052.
  - 17 CFC names: the 9 accepted, 86/169/88/141, 167/194/222 and 60.
  - 4 quest names: 67775, 67885, 67894 啟動歐米茄, 67881.
- Checker and test: in a scratch apply with `E27_REPO` set to the repo, `check_e27_hw.py --selftest` gave 9 files, 0 issues and 10/10 mutations detected; `test_e27_hw.py` passed 6/6. The checker re-derives each clear step from `data/story/msq/quests`, compares the CFC facts with `catalogue/duties.json`, and requires the final body to be a rank-2 non-helper base.
- Codex: `03-duty-results` is superseded, not copied. The clear steps are re-derived and the layout and coffer candidates are left unadopted. This is stated honestly in STATUS.md.
- Duplication: no other lane writes HW duty files. x-hw-4 only references CFC 171 as a closed `instance-duty` blocker. c5-shb-duties defers to this lane for e27-hw.
- No multi-human features. Companions are recruited AI by role, and that is marked as an owner decision.
- STATUS.md is honest: engineering data only, nothing played, inferred items labeled, held/open entries listed with what is missing.

## Nits (non-blocking)
- `check_e27_hw.py` sheet-checks only the 9 bound files. It does not check the names in `register.json` `heldOrOpen` / `soloBattlesOpen` (I spot-checked those: OK). Extend it when those duties are promoted.
- 要改 item for the integrator: before the HW credit for CFC 60 / quest 67881 can be added, `DutyQuestResults` must be keyed by (cfc, quest), because `contracts.Add(cfc, ...)` would throw on a second CFC 60 contract.
