# Review: side-north

Verdict: integrate-after-fix (minor)

Checked (read-only):
- `git apply --check` passes (rc 0). All 112 new files are under data/original-client/quests/e27-side-north/ (patch headers inspected).
- Inert: STATUS says nothing reads e27-* folders and register.json is not merged. Not re-grepped, taken from STATUS.
- Names: all 91 quest names in inventory.json appear byte-verbatim in the raw TC Quest_*_tc.exd. 13 kill BNpcName names (駿鷹, 微火, 短尾雕, 毛絲栗鼠, 駿雕, 泥沼蠑螈, 野生巨鱷 and others) appear verbatim in BNpcName_0_tc.exd. Inventory name and level match data/story/quests-index.json for 91 of 91 rows.
- Tests: test_check_defs.py has 22 cases (baseline plus 21 mutations) that assert. Not run, per the read-only rule.
- STATUS.md is honest: it says nothing was played, labels INFERRED and OPEN items, and gives the shortest live measurement.

Fixes before integrating:
1. pipeline/*.py and build_defs.py default to "D:/Download/..." absolute paths (env overrides exist). Move the defaults to arguments or env only. No user name or private data was found.
2. Run check_defs.py and test_check_defs.py once on integration, since they were not run in this review.
3. When merging register.json, mind the 14 chain-blocked quests (their prerequisites are held) and the OF_QUEST_ALLOW_HANDOVER=1 requirement for 66470, 66532 and 66957.
