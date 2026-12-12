# Review doh-ARM

Verdict: integrate

- `git apply --check` is OK at HEAD. The patch adds 23 new files and edits no existing file, and every path is under `data/original-client/quests/e27-doh-ARM/` or `tools/e27-doh-arm/`.
- `register` is `[]`, and 65722 is only listed as `conditional`. Nothing loads the folder, so the files are inert.
- I found no network or process code (no http, socket or subprocess). The only absolute path is the read-only install path `D:/Download/FINAL FANTASY XIV TC` in `_sheets.py`, which is project-level and not private data.
- All 14 quest names match `data/story` verbatim. Item names are read from the Item sheet by the lane's own reader; 黃銅開面盔, 青銅小圓盾, 黑鐵重盾, 白鋼鏈甲 and 白鋼煎鍋 are not in `data/story`, so I did not verify those against the sheet myself.
- The tests make real assertions, including forced registration and a tampered name, both of which must fail. I did not run them.
- STATUS.md is honest: it says it is an engineering check only and lists the INFERRED and OPEN items.
- Minor, not blocking: the 鑄甲匠 vs 甲冑師 name note is already recorded in STATUS.md.
