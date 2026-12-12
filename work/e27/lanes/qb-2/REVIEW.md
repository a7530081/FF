# Review: lane qb-2 (quest battles part 2, e27-2)

Date 2026-12-12. Read-only review. Nothing else in the tree was changed.

## Verdict: integrate

## Checks
- Patch applies. `git apply --check` from the repo root returns rc 0. It was also applied to an empty scratch git repo, and all 29 files landed there.
- Scope. 29 new files: 26 `qb-*.json` and `register.json` under `data/original-client/quest-battles/e27-2/`, plus the generator and checker under `tools/original-client/qb_e27_2/`. There are no `--- a/` hunks, so no existing file is edited.
- Inert. The data sits in a subfolder. As the qb-1 STATUS notes, `QuestBattleDef` and Quests.Checks read only numeric top-level `*.json` files. All 26 battles have `enterInstance.enemies = "none"` and `closedReason = enemies-unbound`, and no row is `bound`. The checker enforces this gate.
- Private data. No absolute user path, user name or drive path appears in the added lines. The only URLs are reference `sourceUrl` strings (bilibili footage), stored as data.
- Network and process code. The tools import only argparse, json, os, re, sys, copy, pathlib and the repo's read-only `common.py`. There is no socket, subprocess, urllib or http code.
- Names checked against the installed TC sheets, reading every row of every file through `work/quest-data/common.py` with `C.rd`:
  - 358 rows (307 enemies, 51 allies). For every candidate, `displayNameTC` equals BNpcName Column0. For every row, BNpcBase Column5 equals `identity.modelChara`, and the Level row has the stated Type and Object. 0 mismatches.
  - 12 random names compared directly, all verbatim. Examples: 狂暴的古卜 (940), 晨風息 艾爾斯托塔 (1495), 博伊爾斯托克斯一家的送貨員 (1950), 鉗蠍幫貞潔術士 (1305), 發怒的可可布希 (758), 目光敏銳的傭兵 (1956), 帝國箭鬥士 (995), 品行不端的傭兵 (1957), 啟明星號的操舵員 (1952), 強壯的襲擊者 (838), 群集黑豺 (833), 魔導先鋒 (269).
  - All 27 quest names match `data/story/quests/quests/<id>.json`.
  - Every candidate's param and BNpcName id appear in the matching legacy `data/original-client/quest-battles/<id>.json` (REF tier), with 0 misses. `open` rows carry no name.
- Values. Territory, CFC, sync, time limit, PopRange and Level come from the sheets and are labelled MEASURED. Reference levels are labelled REF. Waves and win/lose rules are labelled 改編, and the inferred items are listed as INFERRED. No uncited value was found.
- Tests. The checker's selftest makes 7 mutations, each expected to fail: bound-without-evidence, invented-name, open-with-name, opened-while-unbound, wrong-base, wrong-sync and wrong-territory. A clean copy must pass. These assert real gates. The suite was not rerun here, per the review rules. The 358-row sheet cross-check above was run independently.
- STATUS honesty. The status file is consistent with what was seen. It states that `check_enemy_names.py`, the LGB lookup and the client were not run. QB49 is excluded with a documented reason (plan line 2446: not a playable row). The QB26 overlap with qb-1 (QB2..QB26) is the declared boundary duplicate.

## Notes for the integrator (non-blocking)
1. QB26 is in both qb-1 and qb-2. Keep one copy. QB52 may also overlap qb-3, so check it there.
2. Naming. In each battle file `open: true` means *closed*, while `register.json` uses `closed`, and row `status: "open"` means unnamed. Consider renaming the battle-level field to `closed`, or documenting it in the spec, when the lanes are merged.
3. Tool placement differs between lanes: qb-2 uses `tools/original-client/qb_e27_2/`, qb-1 uses `tools/quest-battles/e27_1/`. Unify them when merging if a single location is wanted.
4. The checker needs the installed TC sheets (via `common.py`) and has no sheet-less mode. That is fine locally, but it is not a CI-portable check.
