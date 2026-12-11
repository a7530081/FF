# 傳送與以太之光

MEASURED-static：修補基準記錄於 README。RunService.Travel.cs:109–140 分為 TeleportQuery 和 TeleportCommit，查詢驗證已共鳴、可列入目的地、抵達點、戰鬥及金額。查詢只記角色的待傳送 ID；提交重新檢查再扣款、寫入角色位置、清待辦。TeleportCancel 清待辦；當主機拒絕抵達，TravelRefund 是獨立操作，沿用操作回條以避免重複退款。位置與金額持久化，待施法狀態在記憶體。

MEASURED-static：同群的 Aethernet 呼叫與收費傳送分開處理。新增覆核起點所屬區域。主機 ctx.Territory 優先，缺值時取角色已存位置；不符便在移動前拒絕。目的區可以不同，但兩端須已共鳴、網路群組相同且目的地有抵達座標。對應 RunService.Travel.cs:211 的正常入口。OPEN：同區域內距離判斷不在本層，原版操作距離需測量。

MEASURED-static：Aetheryte 239 列。Territory 是原生區域，AethernetGroup 是群組，PlaceName、RequiredQuest 是關聯編號。四個 Level 參照欄有 552 個不同非零值，這份本機 Level 只可對回 27 個；樣本附相符的座標、Type、Object，沒有用未解列生成抵達點。INFERRED：網內不扣錢、回城免收費及既有費率為專案規則。原註記的 CT 202 查詢、ACS 203 回應與 CT 204 取消見 RunService.Travel.cs:95、109、120。OPEN：沒有新增封包欄或替舊號碼做實機認證。
