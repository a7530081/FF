# 今晚的開工流程

**12 月 11 日 21 時起改看 now.md。** 這一份是資料上傳前寫的，階段 0 到 4 大多已由 Codex 做完，階段 5 的表已被 code-check.md 第 2 節取代。

寫給負責調度的 Claude Code。先讀完這一份，再讀 dispatch.md 的「Claude Code 這邊怎麼省額度」。
這裡和 AGENTS.md 衝突時以 AGENTS.md 為準，並告訴擁有者。這份流程依對話紀錄寫成，和磁碟不一致時以磁碟為準。12 月 11 日對照實際程式後的修正在 code-check.md。

你的角色是調度。自己只做三種事：機械性的 git 與檔案工作、審核與套用修補檔、實機線。量大的離線工作一律交給 Codex。
每個階段結束都用三到五行向擁有者回報，標了「停」的地方要等擁有者回覆。

全程規則：不安裝、不下載、不刪除。不碰 state/original-client 與 state/server-v31/careers.json。不用 17431 連接埠。只連本機。
遊戲安裝資料夾與素材包唯讀。電腦在上次中斷後重新開機過，沒有殘留程序，不必清場。

## 最先讀：對照實際程式後的修正

第一個還原點上傳後，docs/claude 的內容已經逐項對照過實際程式，結果在 code-check.md。**先讀那一份的第 2 節，再往下做。** 和這份流程衝突時以 code-check.md 為準。重點：

- 角色出生在主城，不在開場區，沒有「離開開場區」要做。過場動畫卡在能力清單，不是卡在播放。
- 順序：先套用 claude/offline-01 的小修正，再做過場動畫能力（三個主城的第一個主線任務都卡在這裡或場景順序）。事件敵人的規則端接線不必開遊戲，放在等實機的空檔做。依據是 Codex 算出的 work/codex/unlock/report.md。
- 前端與規則端的能力清單要同一批改，改完跑 `python tools/claude/check_capabilities.py`（在 claude/offline-01）。
- work/lane-flight 與 work/original-client-study 是執行時會用到的，搬移或刪除前看 code-check.md 第 6 節。
- 取回這一份：`git fetch origin claude/handbook`，再 `git checkout FETCH_HEAD -- docs/claude`。

## 開始前：Codex 是不是已經先做過

擁有者可能已經先把整份說明交給 Codex，流程在 codex-start.md。開始前先看兩處：`git log --oneline -5`，以及 work/codex/REPORT.md 最上面的「給 Claude Code 的交接」。

| 看到什麼 | 怎麼做 |
| --- | --- |
| git log 有「第一個還原點」 | 跳過階段 1 |
| work/codex/inventory 與 work/codex/baseline 已有報告 | 跳過階段 2 |
| work/codex/state-drafts/ 有三個狀態檔草稿 | 階段 3 改成審過這三份草稿再放到專案根目錄，不必重寫 |
| REPORT.md 列出已完成的任務 | 階段 4 只交出還沒做的任務。做完的只審核並套用修補檔 |
| Codex 還在跑 | 不重複它正在做的事。它在跑任務 2、3、10 時不開實機測試。第一次上傳只由一邊做 |

兩處都沒有東西，就照下面從階段 0 做起。

## 階段 0：檢查（幾分鐘）

1. `git status` 看摘要，不要列出全部檔案。
2. `python -m unittest discover -s tools/claude/tests`，確認工具在這台電腦上能跑。失敗的話把失敗的測試名稱告訴擁有者，其餘照常進行。
3. `python tools/claude/run_codex.py --check`，確認找得到 codex 而且模型可用。
   - 擁有者的 Claude Code 與 Codex 都是桌面版。工具在 PATH 找不到 codex 時，會再找命令列工具的預設安裝位置，以及 Codex 桌面版留在使用者資料夾的那一份，並印出用的是哪一個。
   - 找不到 codex：不要安裝。之後每一批改用 `--dry-run` 產生提示詞檔，請擁有者把檔案內容貼進 Codex。
   - 模型被拒絕：把訊息告訴擁有者，由他決定換哪個模型。
4. 找不到 git 或 python 時：桌面版在 Windows 不讀 PowerShell 的設定檔，PATH 要設在使用者或系統的環境變數。把訊息告訴擁有者，由他處理，不要自己改環境變數。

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

## 階段 4：其餘離線任務（交給 Codex，分五批）

| 批 | 指令 | 能不能和實機線同時 |
| --- | --- | --- |
| 一 | `python tools/claude/run_codex.py --tasks 12 13` | 可以，只讀。排第一，因為它的結果決定階段 5 的順序與做法 |
| 二 | `python tools/claude/run_codex.py --tasks 4 11` | 可以，只讀 |
| 三 | `python tools/claude/run_codex.py --tasks 5 6 7 --effort high` | 可以，只讀 |
| 四 | `python tools/claude/run_codex.py --tasks 8` | 可以 |
| 五 | `python tools/claude/run_codex.py --tasks 3 10` | 不可以，會建置與跑測試 |

第一批結束後讀兩個檔案的最上面一段：work/codex/unlock/report.md（先做哪三項）與 work/codex/lookups/report.md（八項查表的摘要表）。
不必等第一批，階段 5 的第 1 項可以同時開始。

一次只跑一批。每一批結束後：

1. 讀 work/codex/REPORT.md 新增的段落。
2. 有修補檔時先審再套用。會動到戰鬥或前端核心的修補檔，派一個最高階的子代理人審，只收結論。
3. 把 work/codex 提交並推送，訊息以「codex:」開頭。擁有者已在開工指令裡同意這一種提交。
4. 用三到五行回報擁有者，需要他決定的事列在最前面。

任務 9 的備份工具已經寫好（tools/claude/backup_save.py），不必交給 Codex。要不要在實機測試前自動備份存檔，問擁有者。
任務 11 的清單出來後，刪除由擁有者自己動手。

## 階段 5：實機線（只有這裡需要最高階模型）

依階段 3 的盤點接回 E25-A。規則照 AGENTS.md 的實機測試段。

順序照下面這張表，它依「新角色每做完一項能多走到多少任務」排，數字是依紀錄估的。
work/codex/unlock/report.md 出來後，它的順序和這張表不同時以它為準，並告訴擁有者。TASKS.md 照這個順序改寫。

| 順序 | 做什麼 | 先讀 | 動工前先量 |
| --- | --- | --- | --- |
| 1 | 第 2 包加上離開開場區域，先做一個城市 | packages/pack-02.md、research/02、research/08 | live-measurements.md 第一、二段 |
| 2 | 第 1 包：事件敵人 | packages/pack-01.md、research/01 | 第三段 |
| 3 | 第 4 包：物件互動與抵達區域 | packages/pack-04.md、research/05 | 第四段。第一項實驗最先做，它決定這一包的大小 |
| 4 | 第 6 包：任務戰鬥，先做通一場 | packages/pack-06.md、research/06 | 第五段 |
| 同時 | 第 3 包的記錄模式 | packages/pack-03.md | 邊玩邊記 |
| 5 | 第 5 包：副本進場與通關回報 | packages/pack-05.md、research/03 | |
| 6 | 57 個職業任務的技能解鎖 | research/06 的技能解鎖段、work/codex/lookups/report.md 第 1 項 | 第五段 |
| 7 | 第 7 包 | packages/pack-07.md、research/05 | 第四段 |
| 8 | 第 8 包 | packages/pack-08.md、research/07 | 第六段 |

第 1、2 項範圍都小，可以排在同一晚。handbook.md 的「第二輪查證後補上的解法」那張表，每個卡點都有具體解法與驗證方式，卡住時先查它。

- 一次只做一條線、一個實機測試。每次實機測試前更新 HANDOFF.md。
- 實作某一包之前，先讀 packages 裡那一包與 research 裡對應的小節，不要重新查。research 的內容是社群來源，沒有在這個專案或 7.3 上驗證過，照著做之前先量 live-measurements.md 裡對應的項目。
- 量到的結果標 MEASURED 寫回 STATE.md，並在 live-measurements.md 把那一項打勾。
- 每完成一個里程碑：更新 STATE.md 與 HANDOFF.md，提交並推送主線（擁有者已同意里程碑提交時才做，否則先問）。

## 額度快用完時

照 HANDOFF.md 的交出步驟做完再停，並告訴擁有者：接下來用 drafts/codex-takeover-prompt.txt 讓 Codex 接手。
