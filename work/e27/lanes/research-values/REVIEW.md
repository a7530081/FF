# REVIEW research-values (read-only)
Verdict: integrate (docs/research only, no code to apply).
- Files: STATUS.md + proposed-corrections.json (valid JSON, 12 items). No patch, so apply/inert/default-off are N/A; nothing product-affecting.
- No absolute user paths, no network use besides web page reads for identification (labelled web-sourced, to verify).
- Spot-checks: FieldMonsterHp.cs 75-85 (x3 factor, 108 at Lm2/Lp3) matches; WeaknessSeconds=100 at Program.cs:3099 matches; spawns/141.json contains 屈伊伯龍家侍衛 and 傭人; quest-exp.json, OF_QUEST_EOBJ_CAST (station_flow.py:57) exist. Sheet-row claims (Status 43/44, EventAction, LogMessage) not re-dumped here (no live read).
- Nothing invented: unknowns recorded OPEN; STATUS is honest (no live run, proposals only).
- Minor: STATUS says 'ParamGrow 15 columns' and TC string rows are unverified by this review; the Sapphire 3.3 layout caveat is noted.
