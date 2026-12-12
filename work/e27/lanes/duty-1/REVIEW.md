Review of duty-1.patch (read-only).

Verdict: integrate-after-fix (minor).

- Applies: `git apply --check` passes. Only new files under data/original-client/duties/e27-1/, tools/e27/ and tests/E27Duty1/. Nothing else touched.
- Inert: every JSON has registered=false and finalDeathBinding=null, and nothing reads the folder. The checker also enforces both.
- No network or process code. The only absolute path is the read-only install sheet directory in `check_duty_bosses.py` (`TABLES`, overridable with `--tables`); that is a small portability issue.
- Names: in a scratch tree the checker compared all 6 boss BNpcName rows (422, 1279, 1801, 1680, 1644, 2118) with the TC sheet and reported 6 checked, 0 issues. Six duty and quest names (石衛塔霸主, 達爾坦庫爾家的悲劇, 布雷福洛克斯的乳酪, 憤怒土神泰坦, 對龍城塞石衛塔, 南方堡死戰) were found in the repo's catalogue/duties.json or msq.json. The checker never tests tcName or quest names against the sheets.
- Values: bases, ModelChara and ranks are checked against the sheet. Every uncertain claim carries a tier label (INFERRED/OPEN), and none looked invented.
- Tests: all 6 pass in the scratch tree. They assert on checker output, including 3 negative cases. They need local_excel.py plus copies of the encounter files and result contracts, which the patch does not carry.
- STATUS.md is honest: it lists what was not run (no .NET, game or in-repo run).

Fixes before integration:
1. Make the checker's TABLES default come from an env var or a repo config instead of a hardcoded path (or document it).
2. Add a tcName check against the sheet or catalogue, or drop the claim that the names are verified.
3. Rerun the checker and tests in the real tree after applying the patch.

Notes: duties 8 and 15 are correctly held OPEN (no base chosen). Duties 57 and 58 are only CANDIDATE.
