# Codex 先開工的流程

> 12 月 11 日補充：第一個還原點上傳後，這裡的內容已對照過實際程式，修正在 code-check.md。做任務 5、6、7 之前先讀它的第 3 節，那三項的前提有變。

寫給先拿到整份說明的 Codex。擁有者決定先把整份文件交給你處理，Claude Code 的額度恢復後再接手實機線。
這份流程依對話紀錄與公開資料寫成，沒有對過實際磁碟。和磁碟不一致時以磁碟為準，並把差異寫進報告。和 AGENTS.md 衝突時以 AGENTS.md 為準，並告訴擁有者。

## 你的範圍

| 會做 | 不做 |
| --- | --- |
| 第一次上傳（第 1 段，中間停一次） | 啟動遊戲、送鍵盤滑鼠輸入、實機線 |
| 13 項離線任務（codex-tasks/01 到 13） | 直接改現有的程式與資料。要改的地方做成修補檔 |
| 三個狀態檔的草稿（放在 work/codex/state-drafts/） | 把狀態檔放到專案根目錄、換掉現行的 AGENTS.md |
| 給 Claude Code 的交接段落 | 安裝、下載、刪除、關閉程序 |

handbook.md 是整份專案說明，共兩千多行。它是背景資料，不是待辦清單：裡面的「下一步」、開發包、今晚流程與開工指令是寫給 Claude Code 的。你只做這一份列出的事。
需要背景時查對應章節：現況看「現況與數字」，卡點看「卡住的地方與解法」，規則看「專案規則」。

規則照 codex-tasks/00-common-rules.txt 的九條。只有兩處例外，都是擁有者在開工指令裡同意的：
- 第 1 段可以新增或修改 .gitignore，並建立第一個提交。
- 第 0 段把 docs/claude 與 tools/claude 取出到工作目錄。

沙箱擋住網路、本機監聽或子程序時，停下來請擁有者核准或回報，不要自行放寬沙箱設定。

## 第 0 段：檢查（幾分鐘）

1. `git status` 看摘要，不要列出全部檔案。
2. `python -m unittest discover -s tools/claude/tests`，確認工具在這台電腦上能跑。找不到 python 或測試失敗時，把訊息與失敗的測試名稱告訴擁有者，其餘照常進行，用不到工具的步驟改用人工檢查。
3. 確認 AGENTS.md 讀得到，記下它和 00-common-rules.txt 衝突的地方。

## 第 1 段：第一次上傳

照 drafts/upload-prompt.txt 做，排除清單用 drafts/gitignore-draft.txt。

- 第 3 步用 `python tools/claude/precommit_report.py --ignored-sizes --out work/codex/precommit.md`。結束代碼是 1 就還有不該上傳的東西，修正 .gitignore 後再跑，直到 0。
- 第 4 步把報告最上面的結論與三張表給擁有者看。**停**，等擁有者說可以。
- docs/claude 與 tools/claude 跟著第一個提交一起進去。
- upload-prompt.txt 最後一句「之後不要再做任何提交」，不包含開工指令同意的 work/codex 提交。
- 遊戲的執行檔、遊戲資料、整個 state 資料夾、素材包 nj4h96 都不可以進提交。拿不準的檔案一律排除並列給擁有者。

Claude Code 已經做過第一次上傳的話（git log 有「第一個還原點」），跳過這一段。

## 第 2 段：盤點與測試基線

依序做 codex-tasks/01-inventory.txt 與 02-baseline.txt。建置或測試被沙箱擋住時，把擋住的部分寫進報告，其餘照做。

## 第 3 段：三個狀態檔的草稿

1. 讀 work/codex/inventory/report.md 與 work/codex/baseline/baseline.md。
2. 對照 drafts 裡的 STATE.md、HANDOFF.md、TASKS.md，依盤點到的實際狀況修正，存成 work/codex/state-drafts/ 底下的同名檔案。TASKS.md 的順序先照 packages/README.md 的「依解開多少任務重排的順序」。
3. 在 work/codex/state-drafts/README.md 寫下草稿和磁碟不一致的地方，以及中斷的那條線留下什麼。

不要把這三個檔案放到專案根目錄，那一步由持有實機寫入權的一方做。

## 第 4 段：其餘離線任務

一次做一批，照這個順序。每項任務完成後照共用規則第 7、8 條更新報告並提交 work/codex。

| 批 | 任務 | 推理強度 | 說明 |
| --- | --- | --- | --- |
| 一 | 12、13 | medium | 排第一，因為結果決定實機線的先後與做法 |
| 二 | 4、11 | medium | 只讀。任務 11 只產生清單，刪除由擁有者自己動手 |
| 三 | 8、9 | medium | 任務 9 的備份工具已經寫好，只做審查與接法建議 |
| 四 | 3、10 | medium | 會建置與跑測試。Claude Code 正在實機測試時不要做，先問擁有者 |
| 五 | 5、6、7 | high | **停**：開始前請擁有者把推理強度調到 high |

第一批做完後，把 work/codex/state-drafts/TASKS.md 的順序依 work/codex/unlock/report.md 更新。

## 第 5 段：交接

1. 在 work/codex/REPORT.md 最上面加一段「給 Claude Code 的交接」：做完哪些、哪些修補檔等審核與套用（依風險排序）、狀態檔草稿在哪裡、需要擁有者決定的事。
2. 提交並推送 work/codex。
3. 向擁有者回報後**停**。

實機線不要開始。擁有者要你接手實機線時，會另外貼 drafts/codex-takeover-prompt.txt。

## 用量快用完時

先更新目前任務的 STATUS.md 與 work/codex/REPORT.md，寫清楚做到哪一步，再停。
