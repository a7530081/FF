# 節點、採集品與實際庫存

由 GatheringPoint.Id 找 Base 及 TerritoryType，再從 GatheringPointBase.Item[0..7] 找 GatheringItem row，最後從 GatheringItem.Item 找真正的 Item row。out/points.json 的 slot 是原槽號，保留空槽的跳號；gatherRow 與 item 是兩種識別。extract.py 對照五份本機 EXH 的 SHA256 與各欄 offset/type，使用 R10 schema 作欄名線索。三點的類別名稱、品名與物品 ID 都讀自本機表。

| GatheringPoint | 區域／Base | 本機資料與處理 |
|---|---|---|
| 30013 | 148／11 | 普通採伐，採集槽 0 的 137 是庫存乳膠 5509；槽 1 的 133 是楓木原木 5380。驗證槽與採集 row 一致後，僅可信結果可入包。 |
| 30012 | 148／11 | 相同 Base 但有加成 row 5，不能因清單相同就沿用普通點結算。 |
| 32843 | 134／654 | 採掘、帶子分類與加成，採集 row 10377 是庫存道具 28766。未驗的可見性與加成保持待驗。 |

GatheringRules.Open 必須由 host 提供已驗證可見、可及的實例、實際區域、工具類別及剩餘次數；測試實例 100、200 是隔離測試身分。不得把 GatheringPoint 表 row 當地圖擺放或用戶端 actor ID。狀態 new→open→（pending slot）→open／depleted；關閉、逾時或離區改為 closed。Select 必須命中同一實例、未隱藏的槽號和 gathering row。相同 visit 只准有一個待結算嘗試，Resolve 比對 instance/attempt，再由 InventoryRules.Add 一次入包。零產量不加物、不更新發現紀錄。滿包拒絕保留原狀；後續只能重試同一已核定結果或關閉。不得讓客戶端自行決定產量或剩餘次數。

伺服器接線時將 GatherVisit 及角色共用 GatheringJournal 與物品欄一起放入 SaveStore 同一操作交易，並對斷線及重入建新 visit ID；phase、Point、Instance、Attempt、PendingSlot、Remaining 用來拒絕過期回報。圖鑑保存 GatheringItem row，不保存顯示名。現行補丁是序列化呼叫用的規則類別，沒有掛載網路、存檔及刷新排程。

表的 countColumn 與 gathering level 為原值；證據不足以用來推導概率、原生可採次數、重生、地形判定或可見條件。前端待驗欄位為 actor 實例、point/base、選擇的原始槽、結果與次數，以及關閉和庫存更新先後；opcode、位移及布局均 OPEN。不得將表 row 的任何數字用作封包編號。
