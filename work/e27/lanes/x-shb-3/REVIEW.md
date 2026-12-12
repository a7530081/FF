# REVIEW x-shb-3 (read-only review)

Verdict: integrate

- Patch applies: `git apply --check` OK.
- New files only: data/original-client/quests/e27-x-shb-3/{register.json,inventory.json} and tools/original-client/quests/e27_x_shb_3/{check.py,test_check.py}. Nothing existing is modified.
- Inert: the patch sets registered/enabled/live = false, and no code outside the lane names it.
- No absolute user paths, URLs or sockets in the patch. The only process code is `subprocess` git in the lane-folder build_xshb3.py, which is not in the patch. The checker reads the sibling `../FINAL FANTASY XIV TC/...` sheets by a relative path.
- Names: all 39 quest names equal Quest.Name in the TC sheet. All 352 other named entries were also compared. The 350 ENpc ids with the correct sheet (ENpcResident) match. The other 28 are 26 EObj ids (2xxxxxx) plus 2 pseudo entries, and I did not check them against EObjName or any other sheet.
- Nothing invented: unknown values are listed as OPEN. All 39 quests are open, and the STATUS counts agree with the register.
- The checker re-derives the slice from the sheets (157 quests, Quest.exh hash). test_check has 18 negative mutations. I did not run the suites, as instructed.
- STATUS.md is honest: it says nothing was played, and it labels MEASURED, INFERRED and OPEN.
- Minor, not blocking: the patch's check.py depends on the `../FINAL FANTASY XIV TC` sibling folder, as the other lanes do. The checker's own `-I` mode drops the cwd, so run it with the repo root as an argument.
