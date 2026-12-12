# Review msq-c (1 patch)
Verdict: integrate-after-fix (minor).
- Applies at HEAD 389ce32 (git apply --check OK); new files only under data/original-client/quests/e27-c/ and tools/quest-e27c/; register.json enabled/registered/live all false; nothing reads e27-c/.
- No network/process code; only absolute path is a D:/Download/FINAL FANTASY XIV TC mention in a docstring (check_e27c, ~patch line 3478) - harmless, optionally genericise.
- Re-ran in scratch (applied patch, E27C_ROOT=repo, E27C_DIR=scratch): check_e27c 0 failures (names/speakers/Level rows verified against sheets); test_e27c 38 passed 0 failed. Names spot-checked (10): quest names, 弗朗塞爾, 奧爾什方, 巴薩羅繆, 敏菲利亞, 艾麗艾諾拉, 寂靜的魔道士, 伊爾伯德 all present in local data.
- Fixes: (1) STATUS.md says HEAD 5e996d4, now 389ce32 - update; (2) tests/checker need E27C_DIR when run outside the repo, document it; (3) speaker-key to NPC joins are INFERRED (65614 DOORMANLOTUS, 66058 scene 5 head label reference) - confirm in client before enabling; (4) integrator must rebuild scene-flags table and carry e27c.changes into build_scenes OVERRIDES (already noted).
