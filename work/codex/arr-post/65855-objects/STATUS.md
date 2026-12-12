# 65855 的中段物件與任務戰鬥 28

**MEASURED-static** R10 可補第 3 至 6 階段四個調查點的身分。四個位置與本機 planevent.lgb 各相距不到 0.05 個地圖單位。第 6 階段另有同區同圖層的無名物件，與翻倒的貨車相距 0.3953。**OPEN** 既有 Listener 與 Level.Object 衝突依然存在。調查後的生成、勝利和寫回均未證明。

|階段|本機物件與物件編號|圖層 81634 實例|R10 路線行|距該路線點|現有選場候選|
|---|---|---:|---:|---:|---|
|3|裝乾花的罐子 2000296|3631743|1829|0.0412|6|
|4|裝果實的桶子 2000297|3631815|1830|0.0358|10|
|5|壞掉的木箱 2000298|3631817|1832|0.0413|14|
|6|翻倒的貨車 2000299|3631819|1833|0.0266|15|
|6|名稱空白 2001661|4102376|1833 只指向貨車|0.4106|17 後接 19|

- 本機 Quest、EObjName、Level、區域 135 地圖與專案 `data/original-client/npcs/135.json` 對上前四個實例。第五筆有原始配置和專案物件記錄，查不到同號 Level。四個 ToDo 的位置則都是 Type 51、Object 0。位置標記不能取代互動實例。
- 第 3 至 5 階段的 IsAcceptEvent 會分別處理 EOBJECT0–2 與 ENEMY0–2，IsAnnounce 只標示前者。原生三個 ConditionValue 為 3631814、3631816、3631818，R10 原始監聽列也相符。舊定義三個都用第一個。原生 Level.Object 依序為 12、2、179，均與 Listener 9 不符，維持[前次保留](../../arr-base/10-kill-binding/legacy-name-sync/spec.md)。
- R10 的 `modules/quests/data/route_steps.jsonl.gz` 第 1831 行只有步行點。第 1833 行將單人任務戰鬥標在貨車。專案 `definitions-e25d.json` 用 order-dp 把場景 15 配給貨車，17 和 19 配給 2001661。腳本解碼能核對 19 確有 YesNoQuestBattle、QUESTBATTLE0 對 28，不能單靠此證明哪個物件觸發。
- `modules/quest_execution/data/objective_gates.jsonl.gz` 第 761–763 行均未證明伺服器推進。相同目錄 `quest_progress_execution.jsonl.gz` 第 320 行在這四段都沒有原生寫入命令。保留全部五筆 allowAdvance=false。

## Claude Code 實機最少觀察

1. 第 3 至 5 階段逐次記下實際目標、對話回傳、是否生成、哪個實例完成時階段才變。避免把調查當成已結算。
2. 第 6 階段核對 3631819、4102376 的互動先後、UI8BH 和場景 19 出現時的實際目標，分開記錄拒絕提示與戰鬥 28 勝利後的階段。

重跑 `py -3 -B -X utf8 work/codex/arr-post/65855-objects/audit.py`。基準 8856b7e。[結果](verified.json) 含兩個原始檔案雜湊、LGB 位移、R10 行號與 55 項合成比對檢查。檢查器只識別物件，預設關閉，不會推進任何任務。沒有實機量測。
