# Review of lane x-dt-1 (read-only)

Verdict: **integrate**

Engineering review only. Nothing was played in the client, and no suite, game or server was run.

## Checks
- `git apply --check 0001-e27-x-dt-1.patch` at HEAD e5349750: OK. `--numstat` shows 14 new files and 0 deletions. They sit in `data/original-client/quests/e27-x-dt-1/` (register, inventory, 10 drafts) and `tools/original-client/quests/e27_x_dt_1/` (check.py, test_check.py).
- Inert: register.json has registered/enabled/live=false, `quests` is empty, and each draft has registered=false and enabled=false. The checker scans src, tools and work/original-client-run and finds no code that reads the folder.
- No absolute paths, user names, network or process code in the patch (grep of the added lines). The checker finds the sheets relative to the repo root (`root.parent/FINAL FANTASY XIV TC/...`). The lane-only `build_xdt1.py` uses `subprocess` for local `git show`/`git -C` and names the sheet path in its docstring. It is not part of the patch.
- I applied the patch to an empty scratch repo. `check.py D:/Download/remake <applied lane>` reports 0 problems. `test_check.py <root> <lane>` reports 52 checks passed. Note: running it with only the root argument fails, because the default lane path does not exist until the patch is applied. The tests include 28 negative mutations, which do assert failures.
- Names spot-checked independently against the TC sheets, 33 entries, all verbatim:
  - 22 issuer/receiver ENpcResident names (every 4th quest, for example 歐吉卡・岑吉卡, 利努哈努, 瑪布露, 拉寇洛坷, 瑞笛洛珂, 柯納, 阿爾菲諾).
  - EventItem 2003479 羊駝絨 and 2003485 毛絨斗篷.
  - CFC 826 叢林激流生息河岸, 824 通天絕壁沃克佐莫山, 832 艷翼蛇鳥殲滅戰.
  - TerritoryType to PlaceName: 1185 圖萊尤拉, 1187 奧闊帕恰山, 1188 克扎瑪烏卡濕地, 1189 亞克特爾樹海, 1195 沃刻拉朵山, 1210 金凰大堂.
  - The checker itself re-verifies every quest name, level, previous quests, order key and ENpc target against the sheets.
- Nothing invented: no BNpcName or boss bindings are authored, and QB 5068 is marked as having no sheet row. Codex material is recorded as a clue only.
- STATUS.md is honest: everything is labelled MEASURED, INFERRED or OPEN, no client play is claimed, and the 0 registered / 42 OPEN figures match the data.

## Nits (no fix needed before integration)
- STATUS cites apply-check at HEAD 31931bf2. It also applies cleanly at the current HEAD e5349750.
- The test_check usage string could note that the lane argument is needed before the patch is applied.
