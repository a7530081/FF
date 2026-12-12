# 住宅僱員商店與正式 Gil 交易

台服住房僱員表有 115 個非空子列，男女角色對應 193 個相異 ENpcBase。當中 129 個 NPC 經 1,010 條原生選單路徑可到 57 個 GilShop，共 1,345 個非空 GilShopItem 子列。靜態證據足以直接開放的交易為 **0**。另 64 個 NPC 在這組 GilShop 關聯中沒有可核對的販售路徑。

|範圍|核對及處置|
|---|---|
|NPC 與選單|從 ENpcBase 欄 2–33 依實際值追 PreHandler 欄 2 的 Target 或 TopicSelect 欄 4–13 的 Shop，再對 GilShop 的完整列鍵。1,010 條全部有 GilShop.Unknown2=true，其中 494 條另有 PreHandler.Unknown1、12 條有店級任務前置。未知欄不作放行依據。|
|庫存及價格|以 shops.json 的 shop、商品陣列索引、原生 sub 與 Item ID 對回 GilShopItem 和 Item.PriceMid。每個商品的 GilShopItem 欄 8 都非零。193 筆條件式候選僅容許該欄為 100，仍要求宿主驗證此條件與真實販售價格。其餘涉及前置任務、成就、版本、特殊庫存或其他未知值的列維持 OPEN。候選涉及 117 個 NPC、432 條路徑、12 家店；商品是按店與子列計數。|
|住宅身分與互動|沿用 EstateWorld 的角色位置、房屋授權、EstateService 已指派僱員。核對室內、同一住宅與槽位、被指派的 NPC Base、服務端互動實例與距離；庭院雇員不能代替。|
|正式交易|在新購買入口比對路徑指紋、店、陣列索引、子列、物品、價格與本次授權，再呼叫既有 RunService.ShopBuy；餘額、裝袋及操作識別的重送行為由正式服務處理。正式 ShopBuy 本身只將店級任務前置記在 notes，不能直接把完整僱員選單交給它結帳。|

**真實商品、合成授權的重播。** NPC 1008837 的 ENpcData[0] 指向 PreHandler 3538946，Target 為 GilShop 262461。子列 0、正式陣列索引 0 的楓木原木（Item 5380）單價 2 Gil。正式服務收到同一操作兩次，測試角色只支付 4 Gil，餘額 30 降到 26，背包增加 2 件。另驗餘額不足、未僱用、錯宅、錯主、錯實例、超距離、撤銷互動及未證條件拒絕。測試提供合成的權威證明來驗證交接介面；實機沒有證實上述三欄的語義或這家商店在該宅已開放。

**套用與限制。** [staff-shops.patch](staff-shops.patch) 加入試驗用住宅檢查與 C# 購買入口，[allowed.json](allowed.json) 是要求額外證明的候選資料。預設停用。即使啟用，正式宿主仍須在角色交易期間鎖定並重新核對住宅、NPC、當前互動、權威可購買報價、確切路徑前置、店級旗標、商品狀態與無限供應；任一項沒有證據就拒絕。有限庫存、特殊貨幣、僱員轉售、正式跨程序授權與遊戲視窗仍 OPEN。宿主須使用服務端簽發且綁定購買意圖的操作識別；客戶端送來的布林值或商品編號不能構成上述證明。

從根目錄執行 `py -3 -B -X utf8 work/codex/systems/housing/staff-shops/verify.py` 可用本機 SDK 在專屬副本套入住宅五層與本層，重新建立虛構角色、載入正式商品表、執行相同購買。來源檔頭雜湊、逐路徑與逐商品非零欄位見 [evidence.json](evidence.json)，基準提交、測試路徑、8 個住宅拒絕情境與正式購買結果見 [verified.json](verified.json)。
