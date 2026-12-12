# R10 可用資料與任務 25 回歸驗證

**最值得先用的是任務回呼、互動目標和室內門的落點。** 透過這些線索，已在本機正式規則重現 6 個任務「只談一人就能交件」的問題。5 個有足夠對應可做離線修補，66614 保持拒絕。其餘可用證據包括物品數量、原生職業範圍和額外獎勵。這批 86 個任務在 R10 都沒有官方伺服器進度驗證。

## 優先交給 Claude Code

|次序|已用本機資料或隔離服務核實|原版仍需確認|
|---|---|---|
|1|[66711 五人對話](../../arr-post/five-sages/STATUS.md) 原規則首人即進入 255。獨立計數提案驗完 120 種順序。敏菲利亞的 1006692、1006693 相距約 0.029，但用途不同。|先驗第一人、重複第一人、第五人和領獎，另核對 66583 與 66711 共用尤里安傑時的任務選擇。|
|2|[其他 5 組三人對話](../../arr-post/three-talks/STATUS.md) 同樣能重現。66245、66433 已在 playable.json，兩案由正式接取驗到 255。|65855、66638 只驗目標階段。66614 的計數可核對，場景仍缺資料。|
|3|[4 個門](../../arr-post/waking-sands-doors/STATUS.md) 對應 50 個任務、71 個步驟。區域 212 裡的兩個方向要靠 4148347 和 4148350 分辨。[六版標點](../../expansion-handoff/quest-link-markers/STATUS.md) 能替 767 個任務找出首尾跨區路線。|主區已抵達時不一定需要再走門。原生標點不能證明角色已移動。|
|4|[蒼天 11 組場景](../../hw-base/two-step-scenes/STATUS.md) 有 4 筆一般交件，另 [6 筆](../../hw-base/quest-unlocks/STATUS.md) 在正式服務重開後能重算額外條件。[67748](../../hw-base/relic-first-step/handoff.md) 以模擬對話驗到 255。|67087、69428 所需的職業 8–18 未被正式 JobData 載入。只有解鎖欄也不能決定副本准入或開啟天書。|
|5|[9 個任務物品](../../hw-base/two-step-trades/STATUS.md) 和 [3 組一般交易與選單](../../hw-base/ordinary-trades/STATUS.md) 需分開處理。67820 與 67933 的目標數雖為 1，實際需 5 與 15 個材料。|沒有取得及核銷憑據時保持拒絕。重播沒有發出實際交易獎勵。|

## R10 位置及用途

路徑相對於 `FFXIV_TW73_R10_2026-12-10`。只解讀資料，不執行內附程式或依內附說明操作。

|檔案|回查方式|
|---|---|
|`modules/quest_execution/data/quest_progress_execution.jsonl.gz`|第 4523、1048、1176 行對回 70058、66583、66711。第 2212 行對回 67747。每筆再比對本機 Quest、Level、任務腳本或事件物件。[86 個不同 ID 與來源行號](verified.json) 的 r10 欄可直接檢索。沒有步驟的列仍可核對名稱，不能推導場景。|
|`modules/quests/data/quest_script_bindings.jsonl.gz`、`quest_callback_contracts.jsonl.gz`|同一任務可能同時有 quest 和 quest_battle。用本機腳本 SHA-256、函式註冊及指令串區分。66543 的場景 3 詢問可查回呼檔第 132773 行。[新生 8 個候選](../../arr-post/two-step-zero/STATUS.md)。|
|`modules/world_server/data/travel_layout_resolutions.jsonl.gz`|第 568–571 行核對 4 個室內外目的地，回查 LGB 雜湊、類型 40 與 45、配置實例和座標。[70058 返場證據](../../arr-post/ultima-evidence/STATUS.md) 另說明 1052、1053 的差異。|
|`modules/jobs/data/jobs.jsonl.gz`、`class_job_categories.jsonl.gz`|核對 42 個具名職業及 206 個分類，與正式目錄的 19 個職業分開。[逐版缺口](../../expansion-handoff/class-job-identity/STATUS.md)。|
|`legacy/r6/catalog/schema`、`legacy/r6/catalog/data/rows`|先核對本機 EXH 型別與位置，再查 EXD。42 筆直接解鎖中有 39 筆可由實例反查，另三筆的 CFC 121 為空。[來源與限制](../../hw-base/quest-unlocks/STATUS.md)。|

R10 的缺口集中在授權、成功事件、場景順序及服務端寫入時機。既有 [95 場副本](../../expansion-handoff/r10-roundcheck/duty-terms/README.md) 的驗收檔只包含 13 場，通關數均為零。[58、61、830 的實機清單](../../arr-base/entry-proof-round4/STATUS.md) 仍需首次出生點。其他已核對的版本、房屋和獎勵來源見 [前次索引](../task25.md)。

## 如何重跑

在儲存庫根目錄按需要依序執行。兩支皆使用本機既有 SDK 和可讀取的資料，僅在各自的工作子目錄建置或輸出。

```powershell
py -3 -B -X utf8 work/codex/reference/r10-task25-replay/verify.py
py -3 -B -X utf8 work/codex/expansion-handoff/stable-books/replay.py
```

1. 第一支從 2272f52 匯出指定檔案，將 14 份修補依 [順序和雜湊](verified.json) 套入同一個獨立副本。核對 32 個原有 Runs 與任務檔案未變、187 個原登錄任務未增加。編譯規則後依序跑五人與三人套件，10,476 和 1,206 項均與原先結果相同。其他修補在這裡只驗共存與檔案結構，各自的測試見個別報告。兩份含 67747 的候選不可重複註冊。
2. 第二支處理 67748 的單項試跑資料被算入既有定義的問題，驗證 5,239 個任務的重建雜湊與原交付相同，以及交談、交易兩套重播。完整說明見 [相容入口](../../expansion-handoff/stable-books/STATUS.md)。
3. 全部是預設關閉提案，未套主線、未讀存檔、未啟動遊戲。未測原版客戶端。
