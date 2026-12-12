# 67747 其名聖靈武器

**MEASURED-static** 90b6ccb 的 EventFlow、SceneRun 與 RunService 在隔離副本配合候選資料重播。合成角色從接取 NPC 對話開始，前端自行選到場景 0，肯定後正式接取自然到 255，才接場景 1。換至交件 NPC 的獨立區域情境，前端選到場景 2，肯定後完成。淨增 1,071 Gil，同一操作重送與另一個新操作都不會多付。**INFERRED** 場景分配與合成回覆。**OPEN** 原版場景順序、實際往返、NPC 顯示與同場實機結果。

## 來源與反例

- 本機 Quest 67747、Level 5900430 及 6084431、任務檔兩筆 sceneMarker 都對到原生位置。羅薇娜在 478，1013713。阿爾達希爾在 402，1016135。回報監聽列只有後者對上唯一目標。可核對 [來源雜湊與端點](verified.json) 及 [原生函式](../optional-talk-route/sources.json)。
- R10 的 `modules/quest_execution/data/quest_progress_execution.jsonl.gz` 第 2212 行用本機腳本雜湊與兩個端點核對。該列只支持接取和交件對象，伺服器驗證欄為假。OnScene0 有 QuestOffer、1 有 QuestAccepted、2 有 QuestReward 和 QuestCompleted。沒有把這些呼叫當成原版選場證據。
- 42 個職業依原生 ClassJobCategory 107 逐一比對，允許 13 個。缺前置、未滿 60、錯擺位、僅 NPC 基底編號、另一角色、取消、空回傳和非零狀態均不能透過提案取得不當進度。空白合成角色只給騎士 60 級與已完成 67205，未注入 67747 的階段或完成狀態。
- 只加入候選場景圖卻略過擺位檢查時，既有前端遇到未解析目標仍會依任務預設目標播放場景 0。這是候選測試的對照組。先經 route.dispatch 後同一輸入被拒。正式接取和完成前另以 RelicGate 檢查，不能只新增場景檔。

## 交接與重跑

1. 在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/hw-base/relic-scene-route/verify.py`。重新核對來源，產生 [修補檔](relic-route.patch)，只在新副本試套。SDK 離線建置後由標準輸入輸出銜接前端與 C#。試跑不依賴未提交的載入器。
2. 修補檔只新增 tools/relic-scene-route 下的資料與檢查器，未註冊。隔離測具自行把單一候選加到副本，顯式啟用新場景模式。正式補冊保持關閉。兩個擺位是測具的 NpcTable 輸入，沒有製作整區目錄。
3. 交由 Claude Code 以同一個預設關閉條件掛接場景與規則，從當前對話解析擺位及區域，缺值時拒絕。先驗實際接取場景及回覆，再核對區域 402 的回報者、職業切換條件與單次發獎。切換區域、完整宿主與原版客戶端未執行。
