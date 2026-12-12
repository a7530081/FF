# Review: open-grand-company
Verdict: integrate.
- git apply --check passes; 5 new files only, under data/original-client/e27-open-grand-company/; inert (checker asserts nothing in src/ or front imports it); register.json defaultEnabled=false.
- No network/process code. The builder holds the install path D:/Download/FINAL FANTASY XIV TC/... as a read-only sheet input (acceptable, builder only; REPO_ROOT overridable). No credentials or private data.
- Spot-check: 16 of 18 names are found verbatim in repo data (npcs/items/msq/shops): rank names 二等甲兵/二等牙兵/二等鬥兵/提督, quests 英雄之卵/前行之路/黃金谷掃蕩作戰/獄中鬥狼/法外紛爭, NPCs 人事負責人/補給負責人/拂曉血盟成員, seals items, 砂之家. 蛇將/鬥聖 come only from GCRank sheets (not in repo json; not re-read here).
- Values are cited; inferred ones (Column0 cap, Column1 cost basis) are labelled and the code refuses to guess the basis. Checker has 30 real assertions. STATUS honest about what ran (checker and builder only, no .NET or game). I did not re-run the checker.
- Optional notes: rank rows 10-19 cost 0 (3.0+ out of scope); the enlist effect of 66219-21 is INFERRED.
