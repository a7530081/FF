# REVIEW doh-ALC (read-only review, 2026-12-12)

Verdict: integrate-after-fix (minor).

Checked:
- `git apply --check doh-ALC.patch`: OK. Only 14 new files (8 definitions, register.json, alc-requirements.json, 4 files under tools/e27/doh_alc/). No existing file is modified.
- Inert: register is `[]`, and the closed tag `doh-class-alc` is outside FrontServedCapabilities. Nothing reads the folder at runtime.
- No network or process code found (grep for socket/urllib/requests/subprocess/Popen/http: none).
- Names: all 13 quest names match data/story/quests/quests/<id>.json verbatim. Item and NPC names spot-checked in local story data: 蒸餾水, 解毒藥, 蜂蠟, 泡鹼, 失明毒藥, 剛力之妙藥, 智力之祕藥 (in 67973), 弗里德烏里希. Not re-checked against the EXH sheets (the checker does that with sheets).
- Tests: 9 unittests with real assertions, including negative cases (tampered name, quantity, removed closed tag, forced registration).
- STATUS.md is honest: nothing run in the game or .NET, and the MEASURED/INFERRED/OPEN labels are clear.

Fixes:
1. alc_lib.py line ~13588 of the patch hardcodes the default `D:/Download/FINAL FANTASY XIV TC/...` exd and schema paths (env-overridable via E27_EXD and E27_SCHEMA). Make the paths required arguments or env-only, or use repo-relative defaults, so the file carries no absolute user path.
2. The checker's sheet checks were never run here. Rerun `check_doh_alc.py` after applying to confirm 100 checks and 0 failures.
