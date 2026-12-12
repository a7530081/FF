# R10 的任務路線與實機證據覆蓋

台服 Quest 的 5,239 個具名 ID 與繁中名稱全數對上 R10 `modules/quest_execution/data/quest_progress_execution.jsonl.gz`，沒有重複。4,260 個任務有路線，合計 28,638 個步驟；另 979 個沒有步驟。5,239 個任務的 `official_server_progression_verified` 皆為 false。

| 資料片 | 有步驟 | 沒有步驟 |
|---|---:|---:|
|新生|1,245|537|
|蒼天|681|139|
|紅蓮|570|172|
|漆黑|618|109|
|曉月|651|21|
|黃金|495|1|

另一份 `modules/duties/data/required_cfc_evidence.jsonl.gz` 有 13 個副本。已按 CFC 編號、台服原生名稱及區域交叉核對，13 列的 `live_clears` 都是 0。此數字只說明這份驗收表收錄的紀錄。

**可立即採用的方式。** 先從路線找互動，再對回同一任務、階段、監聽列與原生腳本。例：任務 70058 在第 4523 行有階段 0、1、2、4、6、255，漏了 3、5、7；後三個已由本機腳本與監聽列核實地圖條件。[原生位置與條件](../../expansion-handoff/territory-callbacks/STATUS.md)

從根目錄執行 `py -3 -B -X utf8 work/codex/reference/task25-route-coverage/verify.py` 可重算。逐版步驟數、979 個沒有路線的 ID、13 個副本的 R10 行號及測試欄位均在 [verified.json](verified.json)。
