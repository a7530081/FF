# REVIEW xter-sb (read-only review, 2026-12-13)

Verdict: **integrate** (two minor nits, neither blocks).

Checked
- `git apply --check` passes; sha256 matches READY.md (34fc20aa...). 22 files, all `--- /dev/null` (new only), none modify existing files.
- Inert: no existing loader reads `spawns-sb/`, `*-sb.json` or `tools/e27/xter_sb`. Only hook S1 (OF_SB_SPAWNS, default off) and H1 (manual merge) change behaviour, and both are in HOOKS.md, not in the patch. `ambient: []` in the six dataset files.
- Spot-check of 12 BNpcName ids (2 clusters per field, 612/613/614/620/621/622, seeded sample) against the installed TC BNpcName sheet via tools/job_audit/local_excel: 12/12 names equal Column0 (e.g. 5681 追蹤蟻獅, 7313 天之土偶, 5725 阿巴拉提亞米諾陶洛斯, 6794 朵塔兒族戰士). The checker also compares every id.
- Web-informed parts are labelled: Mappy (teamcraft_mappy_live) is tier `observation_cluster`, with `implementation_choice` for respawn/wander/aggro. No "official" label. flyingAllowed/milestone are null, recorded as gaps, not invented. STATUS lists OPEN and INFERRED items and says nothing was seen in the client.
- Tests assert something: check_xter_sb.py has error-producing checks (names vs sheet, weather equals weather-rates, flight currents equal flight.json, no asserted milestone, tier whitelist, id ranges) plus a selftest that plants mistakes (19 reported caught; I did not rerun it).
- STATUS is honest: it says serving is blocked by missing g3*/e3*/o3* packs, and that check_enemy_names.py was not run.

Nits
1. Absolute paths in tools: build/check hardcode `D:/Download/FINAL FANTASY XIV TC/...` and a fallback `D:/Download/remake/...` (check_xter_sb.py sheet_names/weather fallback; builder EXD). Data files are clean (only the getMappyData URL). Prefer env var/argument.
2. 621 overlap with xter-ew (spawns-ew/621.json): keep one, never both. Mappy sightings include non-hostile/underwater rows unfiltered (stated in STATUS), so use as candidates only.

Not verified by me: unlock levels/potencies/recasts (not applicable, no skill data in this lane); territory travel-flag rows and 369-row ARR parity were not rerun.
