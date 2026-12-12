# REVIEW enc-x2-d2 (read-only review, 2026-12-13)
Verdict: integrate

- Applies: `git apply --check` passes. 23 files, all new (no `--- a/` lines); no main-tree files touched.
- Inert: 18 per-duty files all `"enabled": false`; no `true` for enabled/registered/runtimeReady; nothing reads the folder (HOOKS.md).
- Paths: absolute `D:/Download/...` only as env-overridable defaults (E28_REPO, E28_TABLES) in tools/tests. Same convention as sibling tools; non-blocking nit. No user-profile paths.
- Network: none in code. Only GarlandTools GitHub URLs as data provenance strings. Loopback n/a.
- Names: all 28 non-null boss tcNames match BNpcName Column0 verbatim (read with tools/job_audit/local_excel.py). 10-boss spot-check (棘刺殼蝦 3014, 麥迪森原船長 3015, 利維坦 2550, 奧爾特羅斯 3047, 杜彭 3046, 審理神代言者 3075, 迦樓羅 1644, 泰坦 1801, 吉爾伽美什 2665) OK. 10 abilities spot-checked against Action (大地重壓, 激震, 呵呵！！, 光輝炎柱, 撕裂斧, 羽槍, 吸引, 河童之歌, 攻擊, 烈風刃): all match.
- Honesty: CFC 29 boss has bnpcName null (3274/3275 left OPEN, not guessed). Tier labels MEASURED/REF/INFERRED/OPEN used. BossMod/cactbot/Garland values labelled REF, unverified TW. Fallback labelled 改編. HP left OPEN, nothing invented. Gamer Escape 403 recorded with no value adopted.
- Tests: unittest runs checker (structure plus sheet re-read plus 7 selftest mutations that must be caught); asserts return code 0 and no MISSED. Meaningful. Sheet test skips when repo lacks local_excel.py.
- STATUS: consistent with the patch (29 boss rows, 112 abilities); states not run: .NET, game, check_enemy_names.py.
- Integrator TODO: run tools/job_audit/check_enemy_names.py after hooking; resolve CFC 29 name row; live-check HP, death->clear, nameplates.
