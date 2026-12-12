# 66241 傳說中的武器工匠

**靜態資料已核對，未登記，實機 OPEN。** `quest-66241.patch` 僅新增 `data/original-client/quests/e27-quest-66241/{66241,register}.json`。自訂提案格式，非直接載入的可玩定義。任務與登記開關關閉，登記陣列為空。未更改前端、規則或共用清單。

## 已核對

- TC Quest 66241 的 1525 欄逐欄比對本機封存表及 EXD。R10 Quest 欄名只用作索引，先核對 EXH SHA-256、欄位型別及偏移。等級 50、類別 1、前置 70058。另有 66655 至 66663、67115 共十筆原生任務同時要求 66241 和各自職業前置。
- `data/story/scenes/66241.json` 的場景編號、步驟與角色對照地區 Level、ENpcResident、EventItem 和任務文字表。以下索引為解碼後的步驟 i。場景歸段為推定。

|階段|目標與本機資料|場景候選及驗收|
|---|---|---|
|0 接取|奈德里克・艾恩哈特 1005021，Level 4265812，區域 140|0 的步驟 1 提供，1 的步驟 6 接受。拒絕時不接取。|
|1 對話|槽 0 羅薇娜 1001304，Level 4374262，區域 156|2 的說話者 ROWENA。確認對話前後任務物品 2000987 及 BH。|
|255 交件|槽 1 蓋羅爾特 1003075，Level 4311940，區域 154|3 的步驟 4 處理事件道具交易，步驟 5 檢查結果 1。GetNpcTradeItemInfo 限終段 ACTOR2，ITEM0 羅薇娜的債權書 1 份。|
|255 回報|同一交件人|4 的步驟 6 領獎，成功走 7 至 11，取消走 12 CancelNpcTrade。1659 gil、ExpFactor 0、無物品或選獎。|

## OPEN

GetEventItems 在第 1 段和終段讀 BH，GetTodoArgs 讀 AL。兩者不可混用。仍缺債權書發給及扣除時點、場景分派順序、交易取消重試、重複回報不得再領獎與實機證據。核對時本機 `data/original-client/quests/playable.json` 沒有 70058 或 66241，勿繞過前置。

## 重跑

在本目錄執行 `py -3 -B -X utf8 verify.py`。須有儲存庫同層的本機表封存與台服素材。預設僅核對資料、SHA256SUMS 以及 `git apply --check --no-index --whitespace=error-all`，加 `--emit` 才會重製本目錄提案。沒有執行原始腳本、建置、套用或實機。
