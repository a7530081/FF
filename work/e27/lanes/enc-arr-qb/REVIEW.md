# REVIEW enc-arr-qb (read-only)

Verdict: integrate-after-fix (one cosmetic fix; otherwise good).

- Applies: `git apply --check` rc 0 at 182ae008; patch sha256 matches STATUS (6b3aa001...58de3).
- New files only: all +++ paths under data/original-client/encounters/e28-arr-qb/ and tools/quest-battles/e28_arr_qb/; no `--- a/` entries; no product fix.
- Inert: nothing reads the folder; no switch in the patch (OF_QB_ENCOUNTERS proposed, default off, in HOOKS.md).
- Network: none (no http/socket/urllib in patch).
- Absolute paths: no user-profile paths, but 99 data files carry `"sources.sheets": "D:/Download/FINAL FANTASY XIV TC/..."` and the generator/checker hard-code ROOT/EXD/fallback `D:/Download/remake`. FIX: make the data field a relative label (e.g. "TC named_tables/exd") and take roots from args/env.
- Names: spot-checked 10 BNpcName ids (998, 2088, 3135, 830, 1305, 608, 2083, 1394, 1927, 1887) against installed TC sheet via common.S.read: all verbatim matches.
- Labels: MEASURED/REF/INFERRED/OPEN/改編/web-sourced labels used consistently; boss HP OPEN with labelled fallback, nothing invented; only one web page cited, nothing adopted.
- Tests: checker re-reads TC sheets, 0 issues on 99 files, 15/15 mutations caught (run-check.txt); I did not re-run it (read-only brief).
- STATUS: honest (not client-verified, runtime_ready=false, QB-prompt hang recorded, HP/loot/most win conditions OPEN).
