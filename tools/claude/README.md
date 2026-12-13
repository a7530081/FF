# tools/claude

只用 Python 標準函式庫的小工具，不必安裝任何東西。全部在專案根目錄執行。
除了 backup_save.py 加上 --apply 的時候，沒有一支會改動、搬動或刪除專案裡的檔案。報告只寫到你用 --out 指定的位置。

| 工具 | 做什麼 | 常用指令 |
| --- | --- | --- |
| precommit_report.py | 上傳前檢查：會提交哪些檔案、有沒有遊戲檔、存檔、大檔、疑似密碼 | `python tools/claude/precommit_report.py --ignored-sizes --out work/codex/precommit.md` |
| find_hardcoded_paths.py | 找出寫死的磁碟路徑，分成指向專案自己、素材包、使用者資料夾 | `python tools/claude/find_hardcoded_paths.py --out work/codex/paths/scan.md --json work/codex/paths/scan.json` |
| folder_sizes.py | 各資料夾大小、連結點、刪除候選被誰提到 | `python tools/claude/folder_sizes.py --refs tools/claude/cleanup_candidates.txt --out work/codex/cleanup/sizes.md` |
| backup_save.py | 把存檔複製到專案外面帶日期的資料夾，保留最近 10 份。預設只預演 | `python tools/claude/backup_save.py --dest <專案外的資料夾>` |
| validate_mob_data.py | 檢查第 10 包的技能表與時間軸檔 | `python tools/claude/validate_mob_data.py --self-test` |
| unlock_rank.py | 依「補上哪一項能多走通幾個任務」排出剩下工作的順序。輸入檔由 Codex 任務 12 產生，格式見 examples/unlock | `python tools/claude/unlock_rank.py work/codex/unlock/quests.json --out work/codex/unlock/rank.md` |
| patch_audit.py | 盤點一個資料夾裡所有修補檔對某個提交的狀態：可單獨套用、已在裡面、要先套前面的；並重放旁邊記錄的套用順序；加 `--commit-order 前綴` 會照修補檔第一次提交的先後重放，找回沒寫下來的順序。全程只讀 git 物件，不動工作目錄 | `python tools/claude/patch_audit.py --rev HEAD --root work/codex --md work/codex/patch-audit.md` |
| unlock_sim.py | 能力放行模擬：照 2.0 狀態表和可玩清單，算三座城主線現在連續走到第幾站、卡在哪個任務，以及放行哪一種能力或升格哪幾個任務（`--assume`）能多走幾站；另列出主線前幾站的安裝現況。只讀，結果是靜態推論 | `python tools/claude/unlock_sim.py --root . --md docs/claude/unblock/unlock-sim.md` |
| run_codex.py | 把 docs/claude/codex-tasks 的任務交給 Codex 非互動執行，只印摘要 | `python tools/claude/run_codex.py --tasks 1 2` |

測試：`python -m unittest discover -s tools/claude/tests`

注意事項

- 報告裡的 Windows 使用者資料夾路徑會把帳號名稱改寫成 `<使用者>`。
- 計算大小時不會進入連結點，只把連結點列出來。
- precommit_report.py 的結束代碼是 1 時，表示還有不該上傳的東西，不要提交。
- backup_save.py 的來源永遠只讀。它只會刪除目的地裡自己做的舊備份，而且只在加了 --apply 的時候。
- run_codex.py 只接受 read-only 與 workspace-write 兩種沙箱，找不到 codex 時不會安裝。找的順序是 --codex-bin、環境變數 CODEX_BIN、PATH、命令列工具的預設安裝位置、Codex 桌面版留在使用者資料夾的那一份，用到後兩種時會印出來源。
- unlock_rank.py 只做計算，結果準不準取決於輸入檔。「可玩」是任務自己不缺東西，「走得到」是前面一整串也都不缺。
- 這些工具是在 Linux 上寫與測的，還沒在這台 Windows 電腦上跑過。第一次用先跑一次測試。
