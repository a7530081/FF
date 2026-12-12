# Review doh-BSM

Verdict: integrate (minor note below).

- `git apply --check` passes. The patch adds only new files, all under `data/original-client/quests/e27-doh-BSM/` and `tools/e27-doh-bsm/`. No `enabled`, `registered` or `live` flag is true, and `register` is empty, so nothing loads it.
- The patch contains no private data. The only absolute path is the read-only install default, `D:/Download/FINAL FANTASY XIV TC`, which `E27_BSM_INSTALL` can override. There is no network code. The only process call is `subprocess.run` in `gen_inputs.py`, which runs the repo's own e25 builder in a scratch directory.
- Names: I checked 23 against local data and all were found. They were 鍛造師 (ClassJob 9), 布瑞賽爾, 費茲阿爾, 庫斯維布, 繆麗爾, 蘭多沃夫, 斯密德海穆爾, 13 item names and 6 quest titles. 如何加入鍛造師行會 is in `data/story/jobquests/BSM.json` and `data/story/quests/quests/65721.json`. The rest are in `catalogue/job-quests.json`, `npcs/*.json`, `items/items.json` and `items/shops.json`.
- The 17 tests contain about 40 assert statements, and the checker recomputes values from the Lua and the sheets. I did not re-run them.
- STATUS.md says plainly that nothing ran in a client or server, and it lists the 1 mismatch, 2 gaps and 4 open items it found in the Codex packs.
- Note: `E27_BSM_INSTALL` and `E27_BSM_ROOT` must be set when the tools run outside the repo. Four tests skip when the install path is missing.
