# 購地後建造房屋與進入私人住宅

舊版 [combined-estate](../combined-estate/combined.patch) 在取得土地後可直接從庭院進屋。這一層在[個人購地](../round25-prices/STATUS.md)之後加入持證、核對土地、確認建造和核對室內目的地。預設關閉，未註冊到主程式，未讀存檔或啟動遊戲。

## MEASURED-static

- 台服 `custom/001/ComDefHousingOfficer_00136` 第 42–44、67–70 列要求先購地，在購入的土地上持有與住宅區和面積相符的房產證書，並由選單建造。Addon 6312 指向 HousingPreset，6313 提及拆屋返還房產證書，6314 提及未持有證書。
- 45 個有名稱的 HousingPreset 各由 1 個 Item.AdditionalData 指向。這些 Item 的 ItemUICategory 都是 64。逐筆核對品名、Description 的有效住宅區與尺寸、HousingSize 及屋頂、牆、窗、門四個非零零件欄。每住宅區每種大小有 3 張可選證書。例如 Item 6320 對應 HousingPreset 262145，住宅區 339、小型。HousingPreset.PlaceName 是另一組編號，沒有用它直連住宅區 TerritoryType。
- 沿用前層查詢重新對照 5 份住宅區原始 planmap.lgb 的 300 個門牌和 HousingLandSet 的地塊大小。R10 僅用作欄位與列號提示。驗證本機 EXH 的欄位型別、位移，並把 HousingPreset、HousingIndoorTerritory、Item 的選定欄位與 R10 對照。各表比對欄與壓縮資料行號見 [verified.json](verified.json)。

|住宅區|小屋|公館|別墅|
|---|---:|---:|---:|
|339 海霧村|282|283|284|
|340 薰衣草苗圃|342|343|344|
|341 高腳孤丘|345|346|347|
|641 白銀鄉|649|650|651|
|979 穹頂皓天|980|981|982|

**INFERRED** 以相同 TerritoryType.PlaceNameZone、住宅區用途 13、室內用途 14、PlaceName 私人住宅全名及 HousingIndoorTerritory.Unknown0 的 0、1、2 交叉配對。這 15 個目的地只能用來核對宿主確認的抵達資訊。未推定傳送座標或自動切區。1249–1251 無地名且 PlaceNameZone 為 0，保留 OPEN。

## 隔離重播

從專案根目錄執行 `py -3 -B -X utf8 work/codex/systems/housing/round25-transition/verify.py`。依 verified.json 的順序在本目錄臨時副本檢查並套用 7 層，最後以 [construction.patch](construction.patch) 新增 construction.py 與 permit_map.json。證書表每列依序是 Item、HousingPreset、住宅區、房型、室內區域。

主工作線隔離重播通過 17,235 次檢查。300 個門牌 × 45 張證書的 13,500 組中，900 組符合，12,600 組不符。每張證書分別驗證直接購入及中選領地各一次，共 90 次建造與進出。每次以庭具 6686、室內家具 6601 測試擺放、入倉、取出與數量守恆。失敗時檢查餘額、證書、建物、位置及家具狀態不變。測試地價 413 Gil、抽選時間、物件位置與抵達資訊全部合成。

## 宿主接線與 OPEN

- 由宿主建立 ConstructionWorld 並明示啟用 enabled 與 construction_enabled。透過前層 PersonalSales 執行個人購地。進出時由宿主確認當次角色、分區、地塊、門牌與目的地，建立 Site 後呼叫 travel。進入自有庭院後，另由宿主核准 build 的證書與樣式。請勿由客戶端提供核准值，拒絕時不得回退到舊服務繞過檢查。
- **INFERRED** 建造時以同一把鎖將一張證書從庫存轉附到該筆產權，防止重送重扣。保守限制未建造時不可擺放庭具或操作倉庫。這兩項是離線模型規則，實機扣除時點與空地可用權限待核對。僅在單次記憶體生命週期內保留，產權異動與重登後需宿主重新驗證。
- **OPEN** 當期地價、證書購買價與來源、實際室內落點、拆屋與搬遷、產權持久化、公會和訪客未納入。實機驗收需比對空地進屋、錯地區或錯尺寸證書、取消與重送、落區、回庭院、重登後證書與家具數量。
