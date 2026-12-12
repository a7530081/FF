Review of duty-2.patch (read-only, 2026-12-12, HEAD f61df076)

Verdict: integrate-after-fix.

- Applies: `git apply --check` passes from the repo root. All hunks are new files.
- MUST FIX, contamination: the patch has 19 files, but STATUS.md describes 8. The other 11 are `data/original-client/quests/e27-job-BLM/*` (9 quests and register.json) and `tools/e27/check_job_blm.py`. Each is byte-identical to the job-BLM lane's patch (`job-BLM/0001-job-BLM-quest-definitions-and-checker.patch`), so they were picked up from the writer's untracked tree. If both patches went in, the second would fail. They are dropped from FINAL, and job-BLM keeps them.
- Inert: every cfc file has enabled=false, registered=false, completion.enabled=false and finalDeathBinding=null, and requires an OPEN final-boss death. Nothing reads `duties/e27-2/`. DutyHost and ClientDuties go through `duties/index.json`. The only globs under duties/ are on `result-contracts/` and are non-recursive. No recursive enumeration (rglob, `**/`, os.walk, AllDirectories) of duties/ exists in src/, tools/, tests/ or work/original-client-run/*.py.
- Names: an independent spot-check read the installed TC sheets directly (local_excel, not through the lane checker). Results: 6/6 boss BNpcName Column0 (2136 蓋烏斯・范・巴艾薩, 3044 芬里爾, 3374 幻龍米德加爾特, 2550 利維坦, 2832 拉姆, 2137 究極武器), 6/6 duty names against ContentFinderCondition and 6/6 unlock quest names against Quest. All verbatim.
- Values: the checker re-reads base, ModelChara and rank. Uncertain items are labelled INFERRED/OPEN. Duties 72 and 830 are held, and nothing looked invented.
- Tests: there are 7, and they assert on checker output with 6 negative mutations.
- Selection question in STATUS.md: settled. duty-1 has 6/8/57/11/58/15, duty-2 has 16/830/27/32/72/77 and duty-3 has 79/59/60/61/84. Together they cover all 17 with no gap or overlap.

Fixes applied in FINAL:
1. Drop the 11 job-BLM files.
2. TABLES can be overridden with $E27_EXD. The default is still the build_job_trials path.
3. The checker now also compares the duty tcName with ContentFinderCondition Column0 and the unlock quest tcName with Quest Column0. One negative test was added, for 8 tests in total.
