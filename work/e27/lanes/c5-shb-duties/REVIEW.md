# REVIEW: c5-shb-duties (2026-12-12, read-only)

Verdict: **integrate**

## Checks
- **Patch applies.** `git apply --check c5-shb-duties.patch` from the repo root at HEAD 6834b1cc: OK. The sha256 is f0171528…2004, which matches STATUS.md.
  - The patch adds 14 new files, all under `data/original-client/duties/e27-shb/`, and touches no existing file.
  - The `src/` checker and test are identical to the patched copies once line endings are ignored.
- **Inert and default-off.** Every cfc file has `registration.enabled/registered:false`, state `registered-inert`, `completion.enabled:false`, `finalDeathBinding:null` and placement `OPEN`. `register.json` is also off. The checker fails on each of these.
  - Nothing in `src`, `tools` or `data` references `e27-shb`.
  - `DutyQuestResults` uses a non-recursive `EnumerateFiles`, so it does not reach the subfolder.
- **Paths and private data.** The only absolute path is the env-overridable `E27_TABLES` default, which points at the TC `named_tables/exd` folder. That default already appears in `tools/job_audit/*.py` and in the integrated c5-hw-duties lane.
  - The patch has no user names, no `C:\Users` and no `nj4h96` paths.
  - It has no socket, http or subprocess code.
- **Names, checked independently** with `tools/job_audit/local_excel` against the installed TC sheets. All matched verbatim:
  - 16 BNpcName Column0 entries: 8301, 8146, 8361, 8233, 8249, 8210, 9046, 9264, 9265, 9511, 9741, 10077, 8262, 8353, 8352, 9462.
  - 20 BNpcBase entries. The 11 final bodies are all rank 2 and none is ModelChara 480. The held pairs 10190/10191, 10491/10494, 10569/10570 and 11741/11742 are rank 2. 11741 and 11742 share ModelChara 2904, as STATUS says. Helper base 9020 is ModelChara 480, rank 0.
  - 6 CFC names: 676, 649, 657, 656, 738, 777.
- **Checker and test.** I applied the patch in scratch over a `git archive` of catalogue, msq quests and job_audit.
  - `check_e27_shb.py --selftest` gave 11 files, 0 issues, with 16/16 mutations detected.
  - `test_e27_shb.py` passed 7 of 7.
  - The checker re-derives each clear step from `data/story`, compares the CFC facts with `catalogue/duties.json`, checks names and bases against the sheets (held candidates included), and verifies that the stages differ when one quest carries two duties.
- **Codex.** `shb-base/duty-results` is not applied. Its clear steps were re-derived, its 656 Column38 = 257 is rejected as a conflict, and its `nj4h96` paths are excluded.
- **No duplication.** The lane uses the e27-hw schema and rule. No other shb lane (currents, jobs, optional, x-shb-1..4) writes duty files.
- **No multi-human features.** Companions are recruited AI by role, and Trust rows are listed.
- **STATUS.md is honest.** It covers engineering data only and says nothing was played. Inferred items are labelled, and the held, solo and field-QB entries are listed with what each one is missing.

## Nits (non-blocking)
- STATUS records the apply check at HEAD 66f6bf34. It still applies at 6834b1cc.
- `check_enemy_names.py` does not cover `data/original-client/duties`. The lane checker substitutes for it. Extend the shared check when duties get registered.
