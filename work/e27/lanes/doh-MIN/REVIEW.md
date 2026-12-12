# Review doh-MIN
Verdict: integrate (minor note).
- git apply --check OK; 17 new files only under data/original-client/quests/e27-doh-MIN/; nothing references the folder, so inert; 12 blocked quests carry status inert and unserved capability names.
- No network/process code. Only absolute path: check_doh_min.py TABLES = D:/Download/FINAL FANTASY XIV TC/... (read-only install sheets, same convention as other checkers; optional fix: allow env override).
- 10+ names (quests 採掘師阿達爾博塔女士, 紅銅色的寶物, 獸死留骨, 古代黑刃, 朱紅色的岩石因緣; NPCs 琳內特, 阿達爾博塔; items 風化十字鎬, 草布大地厚袍, 亞拉戈錫幣) found verbatim in data/story. Not re-run: checker/tests.
- STATUS.md is honest (nothing run in game; OPEN items labelled).
