# Review duty2x-b (2026-12-12, read-only)
Verdict: integrate.
- git apply --check passes; 11 NEW files, all under data/original-client/duties/e27-2x-b, tools/e27/duty2x_b, tests/E27Duty2xB.
- Default-off: registered=false (7/7 + register), finalDeathBinding=null, completion OPEN; nothing reads the folder.
- No network/process code; no user paths except the read-only TC install path (D:/Download/FINAL FANTASY XIV TC/...) hardcoded in build/check tools (acceptable, same convention as other tools; REMAKE_ROOT override exists only for the repo).
- Spot-check vs BNpcName/CFC sheets: 7 CFC names + 15 BNpcName rows (3065,3071,3075,3014,3015,3013,2904,3272,3274,3275,3280,3091,3093,3095,3097) all verbatim incl. the internal space; 3274/3275 both 夜魔人 (left OPEN, honest).
- Checker asserts sheet equality; 8 tests incl. 6 negatives. STATUS.md honest (patch numbers marked INFERRED, 0/7 clear triggers OPEN).
- Notes (non-blocking): patch tier 2.4/2.5 is inferred; 28 final-boss placement relies on legacy Sapphire row.
