# c5-sys-market 已由 adapt-market 取代

第五波原線只有 STATUS 與 REVIEW。五項均不併入，沒有舊線修補可套。WAVE5-SUMMARY 第 0 節第 3 點已取代原線所稱「尚無擁有者決定」。以 d1e77a40 為核對基準，兩條新版線都仍缺 REVIEW，維持關閉，未整合、未實機。

| 範圍 | 選版及證據 | 待確認 |
|---|---|---|
| 市場 | adapt-market 的 NPC 模擬交易板屬改編。core 7 個新增檔，glue 4 個新增檔。OF_E27_MARKET 與 OF_E27_MARKET_VIRTUAL_RETAINER 分開，後者提供虛擬僱員。 | 原版交易板開啟、查詢、購買請求及回覆仍 OPEN。聊天操作不能證明原生視窗可用。 |
| 郵件 | adapt-mail 的系統及 NPC 來信共 9 個新增檔，不提供玩家互寄。既有商城信仍歸 ClientStore 的 Mailbox。OF_ADAPT_MAIL 系列見 verified.json。 | 清單與狀態封包、RequestMailbox 未確認。原線另記商城物品轉信後未領取期間可能重購，待確認。 |
| 舊規則 | work/codex/systems/solo-round3/market/ 下的掛單與搜尋留作參考，不引入第二套規則。稅率文字、空板答覆及離線重播均未採納。 | docs/original-client-features.md 第 147、231、233 行為存根與回覆線索。docs/original-client-protocol.md 第 107 行有 544 尺寸衝突，docs/original-client-inventory-packets.md 第 246 行未命名區段不足以推定版面。 |

## 核對方式

在本資料夾執行 `py -3 -I -B -X utf8 verify.py`。SHA256SUMS 是基準 Git 物件中所讀文件與三份候選修補的 SHA-256，使用儲存庫相對路徑。驗證只讀取基準快照，核對舊線五項、新增檔數、目的檔互斥與開關名稱。未執行原線程式，未驗證接線、預設值的執行效果或原版封包。此盤點不代替新版的獨立審查。
