# 本機商城、郵件與市場

已通過 218 個離線檢查點。測試使用新建的合成角色、既有本地資料和模擬連線物件。未連線、未啟動遊戲或網頁，未讀取玩家存檔。沿用原有開關，不變更預設。

## 本輪接線

- 商城的試穿報價與結帳共用 `ClientStore.cs` 的 `Quote`。已持有、已解鎖、寄送中、尚未簽領及不合裝備限制的部件均依同一規則處理。網頁會附上確認金額與品項，伺服器在扣款前重算。有變動就拒絕，背包滿改寄信也保留同一份確認。舊命令未帶報價時維持原單據格式。
- 郵件收到錯誤或缺漏單號時不領取、不刪信。只有明確整數 0 代表批次操作。信件轉入待領、背包滿、重開、簽領與使用後會同步持有判斷。不同合成角色無法讀取彼此信件。
- 預製商城資料包缺少 `work/original-client-run/store-web/data.json` 和圖示時，改從 `data/original-client/store/catalogue.json` 建立記憶體中的文字目錄。實際載入 638 項商品、551 項在售、214 套，59 套名稱空白以原編號顯示。預製檔若存在但損壞會回報錯誤。未生成圖示或另存商品資料。
- 本機模擬市場沿用既有規則。16,412 筆可交易資料中，背包認得 14,435 筆。其餘 1,977 筆購買時仍由 `src/Reimagined.Runs/RunService.E27AdaptMarket.cs:54` 回覆 `unknown-item`。這是資料缺口，無須玩家逐筆重測。

## 已驗證

| 範圍 | 離線檢查點 |
| --- | ---: |
| C# Store、AdaptMail | 30 + 13 |
| C# E27AdaptMarket、E27AdaptMarket.Glue | 13 + 5 |
| 前端 test_store_flow、test_store_hooks、test_adapt_mail、test_e27_adapt_market_flow | 60 + 26 + 18 + 35 |
| 本目錄 test_delivery.py、test_offer.cjs | 8 + 10 |

四個 C# 測試專案各自使用 `work/codex/integration/mail/obj/<套件>` 隔離輸出，本地套件來源為 `work/engine_route/nuget`。合成角色目錄由 `REIMAGINED_STORE_TMP`、`REIMAGINED_MAIL_TMP`、`E27_MARKET_TMP` 指向各自輸出下的暫存區。已涵蓋即時寫入與延後寫入、跨重開、背包滿後再領、舊命令、報價失效、同價不同品項及未知價格。未執行會啟動監聽的 `test_store_web.py`。

## 留待同場實機

1. 本機商城開啟時，選一套已有部分部件的服裝，確認列表、確認框和遊戲扣款相同。檢查文字目錄及購買後的持有標記是否立即更新。使用既有 `OF_STORE`、`OF_STORE_WEB`。
2. 接續在背包已滿時買一件需占用背包格子的解鎖道具，確認寄送提示、領取失敗仍保留，空出格子後用信箱配發、重登並使用。核對只扣一次、只領一次與解鎖顯示。涉及 `OF_STORE_MAIL`、`OF_ADAPT_MAIL`、`OF_ADAPT_MAIL_STORE`、`OF_ADAPT_MAIL_352`。原生清單與通知的實際畫面仍待驗。
3. 若同場啟用 `OF_E27_MARKET`，用一筆背包可辨識的商品核對交易後金額和格子同步。虛擬雇員掛賣僅在 `OF_E27_MARKET_VIRTUAL_RETAINER` 已開啟時核對。
