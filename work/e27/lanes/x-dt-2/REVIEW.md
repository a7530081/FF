# REVIEW: x-dt-2 (2026-12-12; written during the FINAL pass because the lane had none)

Verdict: **integrate-after-fix**. The only fixes needed were two documentation lines in the shipped builder, and FINAL/ applies them.

This is an engineering review only. No client was played, and no game, server or suite was run.

## Checked
- **Applies cleanly.** `git apply --check` of the original patch from the repo root at the current HEAD: OK. The FINAL patch also passes with `--whitespace=error`.
- **New files only.** 17 files, all under `data/original-client/quests/e27-x-dt-2/`: register.json, inventory.json, 11 drafts, inventory.md, territories.md, build_xdt2.py and check_xdt2.py. 0 deletions.
- **Inert.**
  - register.json has `registered`, `enabled` and `live` set to false, and `quests` is empty.
  - Every draft has `registered:false` and `enabled:false`, under the schema `e27-x-dt-2-definition-draft/1`, which is not the definitions-e25d schema.
  - No code reads the folder. I grepped src, work/original-client-run and tools for `e27-x-dt-2`: 0 hits.
  - No loader enumerates `data/original-client/quests/*` subfolders. `TradeTable.Discover` reads only the fixed file trade-multi.json. StoryQuests and DutyQuestResults enumerate other folders.
  - The new tools/suite/map.json maps the `data/original-client/quests/` prefix to the quest suites, so applying the patch only selects existing suites to rerun.
- **Rebuilt against the current tree.** `build_xdt2.py <repo> <scratch>` gives `slice 42 registered [] drafts [70440, 70441, 70446, 70447, 70453, 70454, 70464, 70468, 70471, 70473, 70477]`. Compared with the patch contents, every file is identical except the `head` field. That field records the build commit: 31931bf2 in the old patch, 4dbd7f33 now. The builder inputs (data/story, data/territories, data/original-client/npcs, duties/index.json, and the FrontServedCapabilities line of ClientQuests.cs) did not change in a way that affects the output. The working tree is clean for these inputs.
- **Checker.** `check_xdt2.py --selftest` on the copy applied in scratch, with XDT2_ROOT=repo and XDT2_DIR=the applied folder: `0 failures, 8 selftests caught`. Without --selftest: `0 failures`.
- **Names spot-checked directly against the installed TC sheets.** I read the sheets with tools/job_audit/local_excel.py, not through the lane builder. All 27 values are verbatim:
  - Quest, 8 rows: 70438 為守護笑容而戰, 70440 樹海之民——輝鱗族, 70446 新的黎明, 70453 薩卡圖拉爾鐵路公司, 70464 理王斯菲茵, 70471 必須守護的家人, 70477 不同的路, 70479 以手撫痛.
  - ENpcResident, 8 issuers/receivers: 1047569 洪姆・魯可, 1047572 / 1047588 烏克・拉瑪特, 1047601 霍比格族女性, 1046541 佩謝夸, 1047726 可露兒, 1046975 / 1046982 艾倫維爾.
  - JournalGenre 13 黃金遺產 and 14 黃金遺產終章.
  - ContentFinderCondition 829 神聖禁地深空天坑 (bg y6d3).
  - TerritoryType bg codes: 1189 y6f3, 1190 x6f1, 1191 x6f2.
  - PlaceName 亞克特爾樹海, 夏勞尼荒野 and 遺產之地 exist (rows 4507, 4508 and 4509).
  - The checker also re-derives every quest name, level, previous quest and ENpc name.
- **Patch label.** data/original-client/catalogue/msq.json gives patch 7.0 for all of 70438-70479 (ScenarioTree keys T_VER700_02_23 to T_VER700_04_12). That is consistent with work/e27/lanes/x-dt-3/CORRECTION-7x.md.
- **No invented content.** No BNpcName or boss binding is authored. QB 5069, 5070 and 5075 are listed as closed capabilities only. Codex dt-base is recorded as a clue only (`clueCodex`, order check).
- **Tests assert something.** The checker fails on 8 planted mistakes (selftest), and it re-derives the slice from the sheets.

## Fixes (applied in FINAL/x-dt-2-e27-definitions.patch, data unchanged)
1. The build_xdt2.py docstring named an absolute path (`D:/Download/FINAL FANTASY XIV TC/...`). It now says `<repo parent>/FINAL FANTASY XIV TC/...`. The code already used a path relative to the repo root.
2. The build_xdt2.py docstring said the clue was `work/codex/sb-base`, but the code reads `work/codex/dt-base` (quest-status.json, routes/main.json). The docstring is corrected.

## Notes (no block)
- The STATUS.md title calls the expansion "金曦". The TC JournalGenre name is 黃金遺產, and that is what every shipped file uses. 金曦 appears in no patched file.
- The STATUS.md patch base 31931bf2 is stale. FINAL is regenerated at the current HEAD.
- Place-name column identity (TerritoryType Column5 -> PlaceName) stays INFERRED, as the lane says. The values are verbatim.
