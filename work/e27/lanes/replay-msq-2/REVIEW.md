# REVIEW replay-msq-2 (read-only, 2026-12-12)

Verdict: **integrate**

- Applies: `git apply --check` from repo root passes (an earlier run from the lane folder failed only because of the cwd); the patch is byte-identical to FINAL/replay-msq-2.patch.
- New files only: 78 `new file` entries, 0 modifications. 75 are under tests/fixtures/e28-replay/msq-2 (73 fixtures, index.json, FORMAT.md) and 3 are under tools/e28_replay (builder, checker, 7-test file).
- Inert/default-off: nothing in src/ reads the folder. HOOKS.md lists optional hooks (suite line, walker) only.
- No absolute user paths and no a7530081 or drive-letter strings in the patch. No http, socket or urllib. The only subprocess call is the checker's --rebuild, which runs the local builder.
- Selection: msq.json has 218 patch-2.0 quests. The middle slice starts at 66082 (order 73) and ends at 66347 (order 145). That matches the stated 73.
- Names: 10 spot-checked strings (4 quests, 6 NPC/BNpc) all occur verbatim in local data/original-client files. The files are quest-rewards, npcs/*.json, monster-skills, loot and the definitions. Not checked: the raw TC sheets directly, and tools/job_audit/check_enemy_names.py was not run (STATUS says so).
- Web values: none introduced. Inferred scene bindings and the OPEN items are labelled INFERRED/OPEN in the fixtures.
- Tests assert something: 1 positive check, 5 negative mutations that must produce errors, and 1 inertness test.
- STATUS is honest: it says nothing was played, the checker only checks consistency against the catalogue and definitions, and 66196 seq 4 has no completing action (a warning).

Notes (non-blocking):
- Fixtures from the msq-b and blk-msq-missing overlays are INFERRED. Run H3 to regenerate after those lanes merge.
- Run check_enemy_names.py after integration.
