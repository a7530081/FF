# 修理與魔晶石

## 接入範圍

- `OF_REPAIR=1` 才由 `Program.cs` 建立 `RepairMateriaRunsAdapter.Attach`。關閉時維持既有行為。
- `RepairMateriaRunsAdapter.Session.Observe` 只接受所在區域、唯一的常駐修理工、CustomTalk 720915、正確的場景物件類型與位置。沿用 QuestHost 的六單位距離保護。戰鬥、死亡返回、換區、坐騎與副本中拒絕。對話通知本身不產生報價。
- 伺服器確認對話並取得可信價格後，才可從 `OfferAfterVerifiedDialogue` 建立一次性報價。前端只能確認這份報價的完整目標集合。金額由伺服器計算。未提供實際對話或報價來源的版本保留 `dialogue-open`、`fee-open`，不扣款。
- `RunService.Repair.cs` 在寫入前核對所有權、物品資料、槽位、數量、品質、耐久及版本。每次最多 64 件、30 秒內確認是本地保護。任何存檔版本變動都要求重新報價，以防物品換掉再放回。只向已核對的目標恢復 30000 耐久，保留未選裝備，不降低超過上限的耐久。
- 交易在同一份物品欄副本扣款、修理、同步金幣並保存收據。主機等待持久化後才回覆，穿戴中裝備會重新計算角色能力。舊報價無法跨角色或服務重啟使用。金幣顯示以角色餘額為準，避免重新載入後工作欄位暫為 0。

## 魔晶石唯讀預檢

- `RepairMateriaCatalog.cs` 以伺服器物品欄核對兩個槽位、物品編號及數量，再對照 `data/original-client/e27-open-materia/` 的兩份表與 `data/original-client/items/items.json`。兩份表用正規化換行後的 SHA-256 限定已核對版本。若內容改變，須重新驗證才能顯示預覽。
- `materia-table.json` 的 234 種石頭中，156 種有正加值。13 種屬性各 12 級，逐筆比對本機物品類別、名稱、裝等，以及[國際版社群表的屬性、數值與裝等門檻](https://ffxiv.consolegameswiki.com/wiki/Types_of_Materia)。以各石頭的裝等判斷，例如果是 IV 級，戰鬥類最低裝等 70，生產與採集類 55。其餘 78 種零值石頭沒有預覽。這些門檻尚待台服實機確認。
- `item-materia-slots.json` 取 Item 第 86 欄的一般孔位總數。17,410 筆有孔資料中，5,357 筆能對上本機物品表，其中 4,541 筆有可用裝備類別與裝等，另 816 筆資料不足。第 87 欄不推定禁斷規則。物品表對得上的 209 筆零孔資料均拒絕。
- 可信的組合會附上 `preview`，包含 `readOnly=true`、品級 `grade`（1 至 12）、屬性編號 `baseParamId`、預估基礎加值 `estimatedBaseValue`、最低與現有裝等 `minimumItemLevel`、`gearItemLevel`、一般孔位總數 `totalStandardSlots`。裝等不足回覆 `materia-item-level`，達標仍回覆 `materia-open`。兩者都維持 `accepted=false` 和 `changed=[]`，不消耗石頭、不變更能力、不寫入角色。
- `ClientInventory.cs` 的物品實例尚無鑲嵌狀態，`remainingSlots` 和 `effectiveValue` 固定為 `null`。[官方 2.5 更新說明](https://jp.finalfantasyxiv.com/lodestone/topics/detail/0c86131c8b8221931248db41d5baf0ee34279e33) 記載一般 PvE 裝等同步時，單件裝備裝等低於或等於同步上限仍保留加成。缺少鑲嵌資料與裝備能力上限時，預檢不計算同步後數值。

## 離線驗證

在專案根目錄執行 `& ./work/codex/integration/repair/Run-Checks.ps1`。使用專案既有 SDK 和本機套件來源，編譯輸出與全新的測試角色只放在本目錄的 `.artifacts/`。不啟動遊戲或監聽服務。主機自測也可呼叫 `RepairMateriaTransactionChecks.Run`。

關閉與開啟外觀開關 `OF_E27_GLAMOUR` 各通過 48 項檢查，包含既有回覆格式、修理保留染色與外觀、拒絕偽造價格和目標、逾時、位置與角色切換、存檔回滾、兩次同時確認只扣一次、重開檔、耐久歸零後只修一件，以及魔晶石預檢不消耗物品。測試的 17、9、7 Gil 僅為測試輸入，未列入伺服器價格。既有前端離線測試 `e27_repair_materia_test.py` 10 項、`test_inventory_flow.py` 51 項皆通過。

魔晶石專項請在專案根目錄執行 `& ./work/codex/integration/repair/Check-Materia.ps1`。本次以本機 SDK 在 `work/e27/suite/results/materia-<GUID>/` 獨立建置，僅使用新建的測試角色。外觀開關關閉、開啟各通過 6,357 項（既有修理 48 項與新增預檢 6,309 項）。涵蓋逐顆石頭的裝等邊界、裝備資料完整性、假造欄位、重複請求、兩種保存模式及重開後核對物品和餘額。未啟動遊戲，未重跑前端測試。

## 需補證據

| 項目 | 最少觀察 |
| --- | --- |
| 修理工對話和付款 | 記下同一 NPC 對話開啟、取消、再次開啟、確認單件與多件的順序和選擇欄位。對照每件物品等級、前後耐久、顯示報價及扣款餘額。既有 ItemRepairPrice 只有欄值，仍缺索引與折扣對應。 |
| 畫面同步 | 比較修理前後及重登時裝備耐久、金幣欄與破損裝備能力是否一致。 |
| 自行修理 | 需確認生產職業資格、暗物質用量和耐久上限，缺少規則時維持 `self-repair-open`。 |
| 魔晶石 | 需先完成裝備實例的鑲嵌欄位保存及移動、解鎖條件、裝備相容性與能力上限。實機只需補正常鑲嵌、取消、拔除及失敗時的訊息與材料變化，禁斷不得套用一般成功規則。 |

`test_condition.py` 另檢查現有前端的登入和更新封裝。原始前端五種裝備案例均把 0 寫成 30000。`zero-condition.patch` 為未套用的獨立差異，僅針對穿戴中與兵裝庫內的裝備。沒有物品種類證據的背包資料、空槽及靈魂水晶保留原處理。
