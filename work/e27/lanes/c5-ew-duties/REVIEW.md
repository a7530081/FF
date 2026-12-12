# REVIEW: c5-ew-duties (read-only review, 2026-12-12)

Verdict: **integrate**

## Checks
- `git apply --check c5-ew-duties.patch` from the repo root at HEAD 6b6b0b52: OK.
- New files: the patch has 19 `+++` targets, all under `data/original-client/duties/e27-ew/` (16 cfc json, register.json, check_e27_ew.py, test_e27_ew.py). No existing file is modified and there are no hooks.
- Inert: every duty has `registration.registered/enabled:false`, `completion.enabled:false` and `finalDeathBinding:null`, and placement is `OPEN`. The checker and tests fail if any of these changes. Nothing reads `duties/e27-ew`.
- Paths and private data: the added lines contain no user or private paths. The only absolute path is the checker's default `E27_TABLES`, which points at the read-only TC named_tables folder. Existing tools such as tools/check_duty_data.py and tools/original-client/build_spawns.py use the same default, and it can be overridden by env. The `D:\...` string in selftest is a mutation input that the checker is meant to reject.
- Network and processes: there is no socket, subprocess or HTTP code in the checker or test.
- Names (independent spot-check, my own script reading BNpcName/BNpcBase/ContentFinderCondition through tools/job_audit/local_excel.py):
  - all 16 duty names match the CFC sheet verbatim;
  - all 16 final-boss names match BNpcName Column0 verbatim;
  - all 16 final bases match BNpcBase Column3 (ModelChara), with Column10 = 2;
  - 26 further mid-boss and same-name bodies were checked with no mismatch.
  
  That is 58 entries in total; the minimum asked for was 12.
- work/codex: the 18 clear steps are re-derived from data/story/msq/quests and the checker enforces them. Codex material is used only as corroboration (candidates.md, stages.md). The bosses:[] duty-results set is explicitly superseded and not adopted.
- Second rule set: none. The death-credit rule matches DutyQuestResults.cs (`Sequences.Contains(progress.Seq)`), and `replay()` is only an offline reference.
- Multi-human: none. Companions are recruited AI by role.
- Tests: 6 unittest cases assert inertness, the current data, mutation detection, single-credit replay and no cross-credit across two duties of one quest. The selftest has 13 mutations.
- STATUS.md: honest. It says nothing was played and no server was run, and it labels MEASURED, INFERRED and OPEN items separately.

## Notes for the integrator (not blocking)
- Do not apply Codex `work/codex/ew-base/duty-results` alongside this lane.
- STATUS flags that c5-hw-duties `replay()` credits from `completesSeq - 1`. This is a possible off-by-one relative to this lane and DutyQuestResults.cs. Align the two before either replay is used as a reference.
- 783, 785 and the 8 solo quest battles stay held, as listed.
