# docs/claude 是什麼

這個資料夾是在專案外面整理出來的說明與指令，給接手的 Claude Code、Codex 與擁有者看。
除了 code-check.md 以外，全部依對話紀錄與公開資料寫成，沒有對過實際磁碟。code-check.md 是 12 月 11 日對照第一個還原點的程式寫的。和磁碟上的事實不一致時，以磁碟為準，並把差異記下來。
和 AGENTS.md 衝突時，以 AGENTS.md 為準。

## 從哪裡開始

| 你是誰 | 先讀 |
| --- | --- |
| 今晚負責調度的 Claude Code | tonight.md，再讀 code-check.md 第 2 節，然後 dispatch.md |
| 先拿到整份說明的 Codex | codex-start.md，照它一段一段做。handbook.md 只當背景查 |
| 被交付單項任務的 Codex | 你收到的提示詞已經完整，不必再讀別的 |
| 要實作某一包功能 | packages/README.md 的「依解開多少任務重排的順序」，再讀那一包、research 裡對應的小節、live-measurements.md 裡對應的一段 |
| 擁有者 | dispatch.md 的前兩節 |

## 內容

| 路徑 | 內容 |
| --- | --- |
| tonight.md | 今晚的開工流程，分階段，寫給負責調度的一方 |
| code-check.md | 第一個還原點上傳後對照實際程式的修正，附行號。和其他檔案衝突時以它為準 |
| codex-start.md | 擁有者先把整份說明交給 Codex 時的流程：上傳、13 項離線任務、狀態檔草稿、交接 |
| dispatch.md | 誰做什麼、用哪個模型、怎麼省額度、兩邊都是桌面版時要注意的事 |
| handbook.md | 專案總整理全文：目標、架構、時間線、現況、搬移清單、卡點解法、交接 |
| packages/ | 12 個功能包的規格與驗收，一包一檔。pack-10-data-format.md 是第 10 包的資料格式 |
| research/ | 公開原始碼查證，共 8 節，實作前先讀對應小節。05 到 08 是 12 月 11 日第二輪補的：物件互動與抵達區域、任務戰鬥與技能解鎖、商店與血量與隊友、離開開場區域 |
| live-measurements.md | 要在 7.3 實機量測的項目總表，依功能包的先後排，共 46 項。research 裡的說法都還沒在實機驗證，照著做之前先量 |
| codex-tasks/ | 交給 Codex 的共用規則與 13 項離線任務，純文字，一項一檔 |
| drafts/ | 草稿：新版 AGENTS.md、STATE.md、HANDOFF.md、TASKS.md、上傳指令、排除清單、接手指令、派工範本、先交給 Codex 時貼的開工指令（codex-kickoff.txt）、今晚給 Claude Code 的開工指令（claude-code-kickoff.txt，另有取不回檔案時用的舊版 claude-code-kickoff-fallback.txt） |

drafts 裡的檔案都是草稿，刻意不放在專案根目錄。要對照實際狀況修正後，才由持有實機寫入權的一方放到根目錄。
換掉現行的 AGENTS.md 是擁有者的決定。

## 工具

tools/claude 裡有幾支只用標準函式庫的 Python 工具，都是只讀或預設預演。用法見 tools/claude/README.md。
