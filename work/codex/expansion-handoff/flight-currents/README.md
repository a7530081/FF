# 五個資料片的分區風脈

[玩家逐區清單](area-guide.md) 列出 30 個區域各自需要完成的任務、要調和的野外風脈，以及台服原生 Level 的世界座標。150 個任務條件中，34 個在本機主線路線表，另有 116 個主線以外的任務。同區條件全數達成才開放該區；其他地區的進度不能代替。

|資料片|區域|任務風脈|野外風脈|
|---|---:|---:|---:|
|蒼天|6|30|20|
|紅蓮|6|30|24|
|漆黑|6|30|24|
|曉月|6|30|24|
|黃金至 7.3|6|30|60|
|合計|30|150|152|

**已驗證的範圍。** R10 的 `world_views/flight_current_conditions.jsonl.gz` 有 303 列，逐一比對本機 AetherCurrentCompFlgSet 組號、槽位、區域、風脈 ID 與 AetherCurrent.Quest，303 列相符。五資料片使用其中 302 列。另 1 列屬新生共用組 19（區域 156、風脈 2818308、任務 70058），未套用本提案。R10 沒有提供本次交易判斷所需的野外放置身分；152 處皆另由原生 EObj.Data、Level 的物件／類型 45／區域／實際座標核對，每處在該區唯一。六個蒼天區域的 50 項也逐一對過既有蒼天提案。來源雜湊、精確座標與欄值在 [native.json](native.json)。

**既有實作與差異。** 現有 `config/travel/flight.json` 已含五版條件，本次沿用同一個檔案。自建世界的 `FieldFlight.Progress` 讀取自建主線與職業任務進度；正式原版角色另有 `Career.ClientQuests.Completed`。正式 TravelCatalog 預設載入 369 個區域，實際重播發現其中沒有這 30 個擴充野外區。原版 `FlightSync` 採里程碑／既有 FlightZones，單靠區域旗標不能證明全數風脈達成。

**新提案。** [flight-currents.patch](flight-currents.patch) 提供預設關閉的正式角色規則，及只在選用時建立的 TravelCatalog 副本。用原生 TerritoryType 和 TerritoryIntendedUse 核對新的 30 筆名稱、允許坐騎、同乘、返回及風脈組，選用副本共 399 區。原有目錄繼續使用 369 區。每區保存經原生資料產生的槽位成員校驗碼；配置缺少或更換條件時拒絕載入。

- 任務條件讀取同一角色正式任務的已完成集合；接取中、階段 255、同名物件或直接填入任務風脈 ID 都不能代替完成。
- 野外條件須由宿主確認角色、區域、EObj、Level、可互動距離及非副本狀態，才會新增至角色的 AttunedAetherCurrentIds。同一放置重送只計一次。
- `Progress` 回傳該區已完成數與總數；`AreaAllowsFlight` 用於 30 區的區域放行，`GrantZone` 在完整後一次性同步 FlightZones。在宿主整合時，這 30 區應先取得區域放行結果，再走原本坐騎與移動條件。若仍徑自沿用既有寬鬆放行，提案無法攔截該入口。其他區域及未啟用狀態會回傳未適用。

**重播。** 以 `b01a613e1bb50af468edb1f1cf1938ed678041e9` 建立獨立副本，套用補丁，以正式 TravelCatalog、Career、ClientQuestLog、ClientTravelState 和合成角色逐區驗證。302 項各做一次「其他全部完成、只缺這一項」的拒絕檢查；152 個野外點逐一測錯區、錯角色、錯物件、錯 Level、超距、在副本、停用及重送。也核對魔大陸阿濟茲拉的五個任務即可開區、舊區域旗標不能跳過條件，以及配置少一筆時拒絕載入。原版風脈視窗、場景實際互動、起飛動畫及重登保存未實測。[重播結果](verified.json)

從專案根執行 `py -3 -B -X utf8 work/codex/expansion-handoff/flight-currents/verify.py`。實機前仍需宿主接上原版任務完成、互動目標、飛行同步與移動入口。 
