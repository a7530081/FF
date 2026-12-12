# REVIEW xdef-ew-4 (read-only review, 2026-12-13)

Verdict: integrate-after-fix (minor wording fix only; data itself sound).

Checked
- git apply --check OK; 79 diffs, all `new file mode`, all under data/original-client/quests/e28-xdef-ew-4/; no absolute user paths or user names in the patch.
- Inert: register.json registered/enabled/live false, no code hook, no existing file edited; HOOKS.md steps are manual.
- Spot check, all 38 quests against data/story/msq/chain.json and data/story/msq/quests/<id>.json: name, level, issuer id/name, receiver id, reward gil all match (38/38). Reward items and NPC position of 70213 match the quest file. Chain position is the expansion-relative index (global order minus 754), consistent.
- Open-item arithmetic matches STATUS (7 with zero open; 310+3+4+2+2+1 = 322). The 4 cutscene-only quests (70206/70207/70281/70287) have no closed capability.
- Unresolved enemy BNpcNames (70208, 70275) are left empty/unresolved, not invented. No potency/recast/unlock-level content in this lane (n/a).
- test_check.py uses plain asserts on 16 planted mutations plus a clean run. I did not run check.py or the tests (review is no-suites); the lane's claimed pass is unverified by me.
- Web: STATUS says none was used; consistent, all datum are local sheets.
- STATUS is honest: nothing played, scene pins OPEN, INFERRED parts labelled.

Fix before integrating
- READY.md says the 4 cutscene-only quests "can be enabled now", but each has territories not in served-index.json (70206: 963; 70207: 958,963; 70281: 819,820; 70287: 962,963) with zone-not-served gates. Reword as "enable after the territory gate is cleared" (HOOKS.md step 3 already says so).
- Requires blk-npcs-ew applied first (stated). Overlaps x-ew-4 ids (stated; use one source).
