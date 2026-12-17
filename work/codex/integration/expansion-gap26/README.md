# 67126 登艇與 67127 接取核對

**67126「雲上的騎兵團」尚未登錄。67127 的接取點已對上。** 抵達 401 之後仍須完成指定過場、對話和回報。67126 的回報和 67127 的接取使用同一個 NPC 實例。這輪只查資料、現有規則與測試，沒有啟用任務、授予前置或跑客戶端。

[主線原始表](../../../../data/story/msq/quests/67126.json)和[轉換表](../../../../data/original-client/quests/e28-xdef-hw-1/67126.json)要求等級 50、職業類別 142、完成 67118。67119 與 67126 是兩支，67125 不是這一支的前置。[67133](../../../../data/story/msq/quests/67133.json)才要求 67125 和 67132 均已完成。[官方任務頁](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/bc979e21d1c/)亦列福爾唐伯爵府與 517 Gil。經驗依本機係數 400 計算，不將官網的顯示值寫死。

## 為何尚未進主機試驗

- 轉換表第 416、422、1217 行同時記錄 `type=unknown`、`zone-arrival` 和 `openCount=0`。[場景對照](../../../../data/original-client/quests/e28-xdef-hw-1/scenes/67126.json)第 208–240、400–438、470–506、857 行顯示第 1 段尚缺完成對照，場景 3、6、7 均不直接宣告完成階段。只看 `definition.complete` 會漏掉這個缺口。
- [主機清單](../../../../src/Reimagined.Runs/ExpansionQuestTrials.cs)的 Reviewed、[前端清單](../../../original-client-run/expansion_quests.py)的 ALLOWED 和[路線表](../expansion-quest/plans.json)均缺 67126。主機的一般對話路線不接受額外的 `scene-zone-move`，前端檢查 `completesStep`。[現有拒絕案例](../../../original-client-run/test_expansion_quests.py)第 417 行仍會把混入 67126 的選取視為無效。接入時需保留對未審核 ID 的拒絕測試。
- [先前抵達測試](../../hw-base/arrival-routes/STATUS.md)驗的是合成回執。[當時的計畫](../../hw-base/arrival-routes/verified.json)把第 2 段的來源人員記為監聽列 5，另由 `travel` 指明目的區監聽列 4。兩者要分開處理。

## 本機核對與建議條件

|段落|本機可核對的資料|後續處理|
|---|---|---|
|接取|433 區，1012329 @ 5853073，場景 0 → 1|角色接受後進第 1 段。|
|離府|433 的 2005334 @ 5822002，Warp 131195 → 419 的 5827750|433 的場景沒有步行出口。通用 [Warp 表](../../../../data/original-client/travel/warps.json)第 3990 行有此資料，[房門清單](../../../../data/original-client/travel/room-warps.json)與工坊補表未列此門。反方向是 419 的 1011217 @ 5583546，Warp 131192 → 433 的 5822004。|
|第 1 段|419 的 1012353 @ 5857242，監聽列 1，場景 3|[場景資料](../../../../data/story/scenes/67126.json)顯示 YesNo 預設為否，拒絕會取消事件，結尾沒有明確肯定數值。需核對正常結束與取消的差別。5857263 是搜尋範圍。|
|第 2 段|來源仍可能有 1012353 的場景 7，監聽列 5。抵達監聽列 4 對應 5020000、場景 6、過場 793|同一問題的場景 7 會回傳選項。何時重試仍 OPEN。不能要求玩家連續做兩次肯定，也不能把第二次對話當作抵達。|
|任務落點|401 的 POPRANGE0 = 5858677，QST_HeaVna111 層。[索引](../../../../data/original-client/e27-xter-hw/territories.json)第 3555 行與實際場景矩陣一致|建議先核對同角色同次派送、目的落點和過場回執，重送只計一次。IsAcceptEvent 與 IsAnnounce 都在第 2 段接受 BASE_ID_TERRITORY_TYPE。此處的 duty-entry 是表內標籤，未列任務戰鬥。|
|第 3 段|401 的 1012351 @ 5857447，場景 10|完成後進 255，場景 11 是另一位角色。|
|回報與下一站|401 的 1011952 @ 5811436，場景 12|先完成 67126，再由同一實例提供 [67127](../../../../data/story/msq/quests/67127.json) 的 0 → 1。兩次操作應各自獨立。[官方下一站](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/bf6ad306ff0/)和[流程攻略](https://www.thonky.com/final-fantasy-xiv/quests/onwards-and-upwards)亦支持同地再交談。|

**有一組同名同座標的 NPC。** [419 NPC 表](../../../../data/original-client/npcs/419.json)中，常駐接待員 1011211 @ 5583054 與任務接待員 1012353 @ 5857242 座標完全相同。前者掛一般 Warp 131188，後者掛任務 67126。[顯示邏輯](../../../original-client-run/event_flow.py)第 482–507 行會分別考慮常駐與任務層。建議只在該任務適用階段切換同位人物，離開此階段或放棄時恢復常駐人物。需防止一般交通、旁人對話與取消事件誤推進。

一般飛艇落點 5835987 與任務落點 5858677 相距 **2.5792** 個座標單位。419 另有出口 5866200、5866213 通往 401 的 5866155、5866152。落點相近或進了同區都不足以證明已完成這次任務派送。依[主機讀圖方式](../../../../src/Reimagined.Server/Territories.cs)核對三張地圖的 markers 與矩陣，未測落地碰撞或行走。

## 外部交叉核對與實機待辦

[日文流程](https://game8.jp/ff14/288233)和[英文流程](https://www.thonky.com/final-fantasy-xiv/quests/onwards-and-upwards)都只列一次登艇手續。R10 的 `modules/quest_execution/data/` 內，`objective_gates.jsonl.gz` 第 3422–3424 行與 `quest_runtime_catalog.jsonl.gz` 第 1591 行支持離府、登艇確認和抵達後對話。路線沒有獨立第 2 段操作。`quest_progress_execution.jsonl.gz` 第 1591 行和這兩份表都沒有證實實際伺服器轉階。R10 在 255 另列水晶交感，本機任務條件沒有此要求，不加為回報前置。

**等門與登艇流程接入才排實機。** 同一場先確認離府能到 419、接待員可選且未重疊。先取消一次再重試，觀察是否仍停在原段及第二次是否觸發場景 7。確認後比對換區前後的任務段、場景 6／793 的開始與結束、抵達位置和下一位 NPC 是否可交談。回報一次後觀察能否直接接到 67127。毋須另外為經驗量或普通交感安排測試。

## 重跑

從專案根目錄執行以下命令。移除 `--r10` 後只核對專案內的表和既有靜態地圖。工具不載入伺服器或遊戲，不寫檔。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/codex/integration/expansion-gap26/verify.py --r10 --self-test
```

本輪拒絕了 52 個在記憶體內改動的反例，涵蓋前置、角色、監聽列、過場、落點、普通飛艇、離府和下一個接取點。此數字只代表[靜態檢查器](verify.py)能辨識資料偏差。主機與客戶端行為仍待測。
