# 今晚的開工流程

寫給負責調度的 Claude Code。先讀完這一份，再讀 dispatch.md 的「Claude Code 這邊怎麼省額度」。
這裡和 AGENTS.md 衝突時以 AGENTS.md 為準，並告訴擁有者。這份流程依對話紀錄寫成，和磁碟不一致時以磁碟為準。

你的角色是調度。自己只做三種事：機械性的 git 與檔案工作、審核與套用修補檔、實機線。量大的離線工作一律交給 Codex。
每個階段結束都用三到五行向擁有者回報，標了「停」的地方要等擁有者回覆。

全程規則：不安裝、不下載、不刪除。不碰 state/original-client 與 state/server-v31/careers.json。不用 17431 連接埠。只連本機。
遊戲安裝資料夾與素材包唯讀。電腦在上次中斷後重新開機過，沒有殘留程序，不必清場。

## 階段 0：檢查（幾分鐘）

1. `git status` 看摘要，不要列出全部檔案。
2. `python -m unittest discover -s tools/claude/tests`，確認工具在這台電腦上能跑。失敗的話把失敗的測試名稱告訴擁有者，其餘照常進行。
3. `python tools/claude/run_codex.py --check`，確認找得到 codex 而且模型可用。
   - 找不到 codex：不要安裝。之後每一批改用 `--dry-run` 產生提示詞檔，請擁有者把檔案內容貼進 Codex。
   - 模型被拒絕：把訊息告訴擁有者，由他決定換哪個模型。

## 階段 1：第一次上傳（你自己做）

照 drafts/upload-prompt.txt 做，排除清單用 drafts/gitignore-draft.txt。兩處用工具代替人工檢查：

- 第 3 步改跑 `python tools/claude/precommit_report.py --ignored-sizes --out work/codex/precommit.md`。結束代碼是 1 就還有不該上傳的東西，修正 .gitignore 後再跑，直到 0。
- 第 4 步把這份報告最上面的結論與三張表給擁有者看。**停**，等擁有者說可以。

docs/claude 與 tools/claude 跟著第一個提交一起進去。

## 階段 2：盤點與測試基線（交給 Codex）

```
python tools/claude/run_codex.py --tasks 1 2
```

用背景執行，結束再看。它會印出最後回覆的前 40 行，過程紀錄不要讀。
沙箱擋住建置或測試時，Codex 會停下來回報。那一部分改由你跑：一次一個測試套件，輸出到新的資料夾。

## 階段 3：建立三個狀態檔（你自己做）

1. 讀 work/codex/inventory/report.md 與 work/codex/baseline/baseline.md 的結論段。
2. 對照 drafts 裡的 STATE.md、HANDOFF.md、TASKS.md，依實際狀況修正後建立在專案根目錄。
3. 回報：E25-A 留下什麼、測試現況、草稿與磁碟不一致的地方。**停**，等擁有者回覆。現行的 AGENTS.md 先不換。

## 階段 4：其餘離線任務（交給 Codex，分三批）

| 批 | 指令 | 能不能和實機線同時 |
| --- | --- | --- |
| 一 | `python tools/claude/run_codex.py --tasks 4 11` | 可以，只讀 |
| 二 | `python tools/claude/run_codex.py --tasks 5 6 7 --effort high` | 可以，只讀 |
| 三 | `python tools/claude/run_codex.py --tasks 8` | 可以 |
| 四 | `python tools/claude/run_codex.py --tasks 3 10` | 不可以，會建置與跑測試 |

一次只跑一批。每一批結束後：

1. 讀 work/codex/REPORT.md 新增的段落。
2. 有修補檔時先審再套用。會動到戰鬥或前端核心的修補檔，派一個最高階的子代理人審，只收結論。
3. 把 work/codex 提交並推送，訊息以「codex:」開頭。擁有者已在開工指令裡同意這一種提交。
4. 用三到五行回報擁有者，需要他決定的事列在最前面。

任務 9 的備份工具已經寫好（tools/claude/backup_save.py），不必交給 Codex。要不要在實機測試前自動備份存檔，問擁有者。
任務 11 的清單出來後，刪除由擁有者自己動手。

## 階段 5：實機線（只有這裡需要最高階模型）

依階段 3 的盤點接回 E25-A，順序照 TASKS.md。規則照 AGENTS.md 的實機測試段。

- 一次只做一條線、一個實機測試。每次實機測試前更新 HANDOFF.md。
- 實作某一包之前，先讀 packages 裡那一包與 research 裡對應的小節，不要重新查。
- 每完成一個里程碑：更新 STATE.md 與 HANDOFF.md，提交並推送主線（擁有者已同意里程碑提交時才做，否則先問）。

## 額度快用完時

照 HANDOFF.md 的交出步驟做完再停，並告訴擁有者：接下來用 drafts/codex-takeover-prompt.txt 讓 Codex 接手。
