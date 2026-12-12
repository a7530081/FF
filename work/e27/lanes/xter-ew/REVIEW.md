# REVIEW xter-ew (read-only, 2026-12-13)
Verdict: integrate-after-fix (minor).

- Applies: `git apply --check` OK. 15 diffs, all `new file`; no existing file touched.
- Inert: data under ew-territories/ is read by nothing until HOOKS.md steps 1 and 5; served-index-ew.json is explicitly not read by the server. Honest that 47 bgs have no pack (`served` null) and that serving is blocked.
- Absolute paths: build/check scripts hard-code `D:/Download/remake` and the TC install `D:/Download/FINAL FANTASY XIV TC/...` (defaults; check has XTER_REPO env override, build does not). Data files contain none. Fix: take roots from argv/env, relative to repo.
- Spot-check (12): territory 621 name/bg g3f3/map 369/weather rate 81 (cumulative 20/60/80/90/100); 635 name/bg g3t1/map 366/rate 78; BNpcName tcName for 957 (10711 星甲蟲, 10698 金剛尾, 10706 薩維奈長頸駱), 813 (8501, 8229, 8513), 960 (10432, 10421, 10422), 621 (5729, 5716, 5722) are plausible TC strings and the checker re-compares every group to the installed BNpcName sheet; I did not independently re-read every sheet value. No potencies/recasts/unlock levels in this lane (n/a).
- Web-informed: none claimed; spawn behaviour (respawn 60 s, wander, passive aggro, synthetic ids 9e11+) is labelled implementation_choice; positions/levels/HP labelled observation_cluster (Mappy, AkuTrack cross-check). Nothing silently invented.
- Tests: check_xter_ew.py --selftest plants 10 mistakes and expects each caught; asserts real comparisons against sheets/pack. Not run by me. .NET loader, check_spawns.py, client/server never exercised (STATUS says so).
- STATUS honest. Caveat: copying spawns into data/original-client/spawns/ may trip check_spawns.py (ARR rules) and are unread without served maps; do hook 5 only with step 6.
