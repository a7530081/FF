# Review job-BLM: verdict integrate
- git apply --check OK; 11 new files only (9 quest json in data/original-client/quests/e27-job-BLM, register.json with register [], tools/e27/check_job_blm.py). Nothing reads the folder, so it is inert; no network/process code.
- Names: 10 quest names (incl. 66241) and 11 kill BNpcName rows (1213, 2038, 2039, 242, 1833-1835) match the TC sheets verbatim (read via tools/job_audit/local_excel). Unnamed bases 182/1935/1936 are left unbound as stated.
- Checker re-run on a staged copy with --names: PASS, registered []. It asserts bodies against definitions-e25d, served capabilities against ClientQuests.cs, reachability and names.
- STATUS.md is honest (no suites/client; inferred pairings labelled).
- Minor, non-blocking: checker hard-codes the D:/Download/FINAL FANTASY XIV TC sheet path (read-only, skipped if absent), consistent with project convention.
