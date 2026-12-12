# xter-dt REVIEW (read-only, 2026-12-13)

Verdict: integrate-after-fix (minor, non-blocking). Apply blk-npcs-dt first.

Verified
- sha256 matches STATUS (1b8a1327...eef4d); `git apply --check` from repo root passes (rc=0); 45 `new file mode`, 45 diffs, none touching existing files (data/ + tools/e27/xter_dt/ only).
- Inert: HOOKS.md lists no reader for any new path; spawns `ambient` ships empty; promote_observed.py is an opt-in switch with --undo.
- Tests assert: check_xter_dt.py (~90 assert/fail sites) re-reads TerritoryType/Weather/BNpcName sheets and cross-checks blk-npcs-dt; selftest plants 10 mistakes.
- STATUS is honest: tags MEASURED/INFERRED/OPEN, states nothing served, no client run, 36 unheld warps, 6 unresolved warp destinations, Mappy anchors observation-tier.
- Web-informed part (Mappy via Teamcraft cloud function, URL in the data) is labelled observation tier; the rest is local sheets.
- Sheet spot-check: I did NOT independently re-derive 12 values from the sheets in this review. I only confirmed that the checker does so, and that 1187 placeName is 奧闊帕恰山, which matches STATUS. Values (names, ids, potencies, recasts, unlock levels) are territory/travel data; no job-skill values are in scope.

Fix before/at integration
1. Absolute user paths: build_xter_dt.py, check_xter_dt.py (D:/Download/remake and the TC install path as defaults/constants). No user home or name leaks, but make them --repo/--exd arguments or env vars.
2. Mappy source URL is embedded in data files; fine as a source record, but keep it out of any runtime reader.
3. Hook 1 is not durable against a rerun of build_travel_index.py; prefer the TravelBook.Load concat alternative.
4. Spawn anchors are invented-by-rule (respawn 30 s, wander radius, passive aggro labelled implementation_choice); keep the promote switch OFF until the maps are baked.
