# REVIEW xdef-sb-2 (read-only review, 2026-12-13)

Verdict: integrate-after-fix

Checked
- Applies: `git apply --check` OK against current tree. Applied to an empty scratch repo: 85 files = 41 definitions + 41 scenes + register.json + check.py + test_check.py.
- New files only: 85 "new file mode 100644", all under data/original-client/quests/e28-xdef-sb-2/; no existing file touched.
- Inert: register.json registered/enabled/live all false; no src/tools code references e28-xdef-sb-2. HOOKS.md says blk-npcs-sb must be applied first (its patch exists in lanes/blk-npcs-sb and contains levelRow 6829505 used by 68019).
- Absolute user paths: none in the patch (grep for drive letters and /Users empty). The builder (not shipped) defaults TC to D:/Download/FINAL FANTASY XIV TC; harmless.
- Data spot-check: all 41 definitions compared with data/story/msq/chain.json (name, level, orderKey, chain position 42-82, prev list, issuer id and territory, receiver id): 0 mismatches. Ids are exactly chain slice 68217..68051. Totals match STATUS: 393 open items, 8 complete (68217 68019 68020 68023 68027 68028 68166 68037). No skill potency/recast/unlock-level data in this lane, so those checks do not apply.
- Web-informed: none; sources are client sheets and decoded scenes. Open items are explicit per quest; scene pins are marked candidate, not claimed as structure. Nothing invented seen (68034 QB 163 and 68051 QB 5008 are flagged as missing data).

Problem (must fix)
- check.py and test_check.py in the patch are 14/15-byte "# placeholder" files (lane src/check.py and src/test_check.py are the same). STATUS.md claims "check.py rc 0, test_check.py rc 0": that is vacuous, so the tests assert nothing, and HOOKS.md step 3 verifies nothing. The builder copies them from src/, so the fix goes there.
- Fix: adapt work/e27/lanes/xdef-sb-1/src/check.py and test_check.py (10 KB / 3.8 KB) to e28-xdef-sb-2 (slice ids, counts 41/8/393, schema string), regenerate the patch with make_patch.py, then correct the STATUS "Ran" line.

Minor
- READY.md and HOOKS.md agree with STATUS. 68498 belongs to slice 3 (single owner needed).
