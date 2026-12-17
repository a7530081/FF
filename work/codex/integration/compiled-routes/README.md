# 資料片對話路線的編譯與驗證

**19 條路線均完成離線重播，全部受場景驗證開關限制。** 一般章節設定不會把它們交給玩家。只在明確啟用 `chapters-scenes` 且已有資格時接入。這次驗證了 19 個任務各自的規則與位置，以及一組相鄰任務的銜接。完整路線仍需實機確認。

## 同一份任務資料供兩端使用

[產生工具](../../../../tools/quest_routes/build.py)取[原始候選](../expansion-gaps/quests.json)並逐筆核對任務、接取限制、主線前置、NPC、實例、場景、物品和獎勵。24 筆進入審查，19 筆通過，5 筆保留。每次產生[路線清單](../../../../data/original-client/quests/expansion-routes.json)後，用 SHA-256 固定輸入版本。[主機](../../../../src/Reimagined.Runs/ExpansionQuestTrials.Compiled.cs)與[前端](../../../original-client-run/compiled_routes.py)均核對清單和各自來源。不符合的路線不得登記，也不能透過另一個選擇器插入。

- `chapters` 保留原有 14 筆。開啟場景試驗後，原有 16 筆加這批 19 筆，共 35 筆。要和新生、其他功能合用，兩端都要經[同一組設定](../../../original-client-run/content_profiles.py)。
- 15 筆沿用原場景，4 筆需補順序。另有 17 筆共 24 個互動以淡出結束，當中 67988 和 70287 也有補順序。取聯集後，19 筆都要開啟場景試驗。條件式淡出或返回後才執行的淡入不當成可靠結尾。以一次點擊實際播放的最後一個畫面指令判斷，不能借下一位 NPC 的淡入。
- [逐站證據](../story-coverage/current.json)列出任務、階段、場景和指令序號。已收到完整回覆僅能證明伺服器收到了事件。玩家看到正常畫面、能繼續移動與交談仍待實機。沒有把公開攻略當成本機封包或畫面證據。

## 公開流程與台服檔案交叉比對

下表的場景號與指令序號都取自本地 `data/story/scenes/<任務號>.json`，前置與交件對象查 `data/story/msq/quests/<任務號>.json`。[檢查程式](../../../../tools/quest_routes/scene_audit.py)核對原文、對象與播放順序。公開資料用於確認角色、先後與過場存在。

|任務|查到的流程|資料面判定|
|---|---|---|
|67984|[官方任務表](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/b2207492f5b/)與[流程](https://www.thonky.com/final-fantasy-xiv/quests/the-promise-of-a-new-beginning)均可核對康拉德及回報。|同一次回報先播 9 再播 10。過場 1383，淡出後可在同一互動找到淡入。|
|67988|[交付對象及過場](https://www.thonky.com/final-fantasy-xiv/quests/signed-sealed-to-be-delivered)與勞班的回報相符。|回報 5 接 6，過場 1385。音樂有收尾，場景 6 指令 144 仍是淡出。|
|69298|[官方資料](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/2ebfac07c79/)與[流程資料](https://ffxiv.gamerescape.com/wiki/The_Way_Home)可核對任務及回報人物。|回報 2 接 3，過場 2233，獎勵成功後才完成。|
|70287|[流程](https://www.thonky.com/final-fantasy-xiv/quests/when-one-door-closes)記載兩次交談在不同位置。|第 1 段 2 接 3。場景 3 在 71 淡入、222 淡出，之後必須能另找可露兒。回報 4、5、6 的過場 3180 不能證明前一次已復原。70328 僅影響對話。|

### 仍保留的五筆

|任務|公開流程比對|暫不接入的條件|
|---|---|---|
|68054|[飛燕的返回行程](https://ffxiv.gamerescape.com/wiki/The_Hour_of_Reckoning)|7 後還有 8 與過場 1448。需確定轉場和 614 區落點的先後，不能只靠交件點。|
|69158|[琳的任務](https://ffxiv.gamerescape.com/wiki/More_than_a_Hunch)|8 是可選互動。9 的獎勵取消、重試及成功後 10 的過場要有獨立確認。|
|70413|[佩魯佩魯族段落](https://www.thonky.com/final-fantasy-xiv/quests/knowing-the-pelupelu)|須區分 70406 完成狀態，確認 8 接 9、過場 3284 和 1187 區私人場景。|
|70446|[開始與回報的演出](https://www.thonky.com/final-fantasy-xiv/quests/dawn-of-a-new-tomorrow)|接取 0、1、2 及回報 3、4 需要分開處理。交件後私人場景的切換待查。|
|70454|[村落移動及再次交談](https://www.thonky.com/final-fantasy-xiv/quests/one-with-nature)|5 接 6 有跨移動延續音樂的指令，須先核對 1190 區位置、8 和 12 的接續。|

## 本機量測

測試批次 `compiled-routes-811a46db7c394122ab3cccb372ed59da`，目錄在 `work/codex/cache/`。包含規則及實際地形兩種重播，共 7,834 項檢查。每種都完成 19 個任務，核對 65 個位置、55 個可選獎勵、2,190 次拒絕、40 次重新讀取與 19 次放棄重接。32 種開關組合都已驗證。同角色連續交件為 67984 接 67985，其他起點合計需要 18 個預置前置。未模擬完整步行和所有前置。

|比較範圍|逐筆或重讀|共用索引或批次|
|---|---:|---:|
|[19 筆登記](CatalogCost.cs)每輪配置|412,064 B|27,888 B|
|登記耗時中位數，暖身 3 輪、交錯 21 對|297.1 μs|17.8 μs|
|65 個位置各自查 NPC 表與按區域共用讀取|65 次|14 次|
|[查詢已選 ID](measure_front.py)，9 對各 200 次的中位數|88.2635 ms|0.1123 ms|

登記前 189 筆，兩種方法都得到同一組 208 筆及 16 組別名。前端只快取不變的 ID 組合，開關仍每次判定，正式載入還要重新驗證檔案。各項是分開量測的局部成本，不可相加。未測幀率、整體啟動時間或網路延遲。

## 重跑

在專案根目錄以 PowerShell 7 執行。使用本機既有環境，不開監聽。第一步只核對產物，重新產生時才使用 `--write`，並審查兩端固定摘要。

```powershell
$py = 'work/original-client-study/venv/Scripts/python.exe'
& $py -I -S -B -X utf8 tools/quest_routes/build.py
& $py -I -S -B -X utf8 tools/quest_routes/test_scene_audit.py
& $py -B -X utf8 work/original-client-run/test_compiled_routes.py
& $py -I -S -B -X utf8 work/codex/integration/compiled-routes/measure_front.py
& ./work/codex/integration/compiled-routes/check.ps1
```
