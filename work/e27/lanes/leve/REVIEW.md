# Review: leve lane (leve-0001.patch)

Verdict: integrate-after-fix (minor).

- git apply --check OK; 7 new files, all under data/original-client/e27-leve/; register.json enabled:false, capabilities [], openLeves []; nothing reads the data.
- 14 random BNpcName slots re-read from the installed TC sheet: 14/14 verbatim. The checker re-reads all 191 leves, BattleLeve, Level and reward rows and asserts every entry (not vacuous).
- STATUS.md is honest (spawn tiers are candidate data, open items listed, mutation test caught 2 of 3 and says so).
- No network or process code. The only absolute path is the TC_EXD default (D:/Download/FINAL FANTASY XIV TC/...) in build_e27_leve.py and check_e27_leve.py, and it can be overridden by an env var. No private data.

Fixes before integrating:
1. Both scripts depend on work/lane-leves/schemas, work/lane-leves/leves.json and tools/story/_msq_schema outside the lane. Check these exist on the integration branch, or the checker cannot run.
2. Add a name-mutation case on a monster slot to the mutation test, so name checking is shown to be caught.
3. Optionally make the TC_EXD default repo-relative or document it.
