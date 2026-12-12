# 市場佈告板改為 NPC 模擬市場：設計（E27 adapt-market）

狀態：已寫好規則、資料和離線測試，沒有在原版用戶端跑過。標記說明：MEASURED 表示有本機表格、腳本或文件可查（附出處）；INFERRED 表示依社群資料或推理；IC 表示 implementation_choice，是我們自己選的；OPEN 表示還不知道。

## 決定（先看這裡）

1. **改編：市場改為單人用的 NPC 模擬市場。** 原版的市場佈告板（LogMessage 5756 的名稱）由真人玩家的僱員上架，買方也是真人。本專案只有一名玩家（AGENTS.md 2026-12-04 修正），使用者在 2026-12-12 決定採用「NPC 會互動的假交易市場」。改為：上架者是模擬的 NPC 僱員，買玩家貨的是模擬買家。其餘部分照原版：僱員代賣、交易稅、整筆購買、交易履歷。
2. **預設關閉。** `OF_E27_MARKET=1` 才會掛上，不設定時行為和現在完全相同。
3. **還沒有僱員時只能看和買。** 上架需要僱員（原版 LogMessage 491「要在市場出售物品請先對僱員進行登記。」）。僱員系統目前只有資料（c5-sys-retainers、open-retainer 兩個 lane），所以預設會拒絕上架。`OF_E27_MARKET_VIRTUAL_RETAINER=1` 會提供一名虛擬僱員，好讓賣東西的流程在僱員系統完成前就能試玩。這一項另外標為改編，預設也關閉。
4. **現在只能用聊天指令操作，原版視窗之後再接。** 原版是點市場佈告板（CustomTalk 720935，第 0 幕呼叫 `ItemSearchWidget`），然後打開用戶端自己的搜尋視窗。這個視窗與伺服器之間的封包格式還沒量測（見 STATUS.md 的封包表）。在量到之前，玩家用 `market ...` 聊天指令，做法和商城 lane 的 `store ...` 相同。結果用原版的 LogMessage 文字顯示，背包和 Gil 用 835 更新。量到封包後，同一套規則直接接上原版視窗，規則本身不用改。
5. **所有數值都由 Item 表推導，不自創物品、名稱或價格。** 公式見第 2 節，屬 IC。
6. **保證沒有套利迴圈。** 不論在模擬市場和 NPC 商店之間怎麼買低賣高，都只會虧錢。測試把每一列物品都檢查過，並模擬了 33 萬次套利循環，見第 4 節。

## 1. 原版行為與它被替換的部分

| 原版（出處） | 本設計 |
|---|---|
| 市場佈告板 EObj 帶 CustomTalk 720935 `CmnDefMarketBoardGridania_00039`，第 0 幕先執行 `isEnableMarketBoard`，再執行 `ItemSearchWidget`（MEASURED：data/story/scenes/custom/cmndefmarketboardgridania_00039.json）。`isEnableMarketBoard` 只擋 EObj 2010285 加任務 68817「奔走在諾弗蘭特的人們」這一種情況，其餘一律開放。 | 規則相同。現在先走聊天指令；放置佈告板 EObj 的資料不在本 lane 範圍（OPEN）。 |
| 上架者是其他玩家的僱員，名字由玩家自取。 | **改編**：上架者是模擬 NPC，賣家欄一律顯示 Addon 532「僱員」（MEASURED）。本機沒有僱員名字的資料表。唯一像名字的資料是 CharaMakeName（創角用的名字片段，共 50 欄，欄位意義沒有對照，很多格沒有中文），用途未經確認，所以不採用，列為 OPEN。 |
| 買方是其他玩家。 | **改編**：買方是模擬買家。歷史紀錄的買家名稱留空字串，因為沒有名字來源（OPEN）。 |
| 一次買下整筆上架（INFERRED，社群資料）。 | 相同。 |
| 賣出時繳交成交價的 5% 作為稅金（MEASURED：HowToPage_0_tc.exd「賣出道具時，成交價格的5%會作為稅金上繳。」）。各城市的減稅由 `GetMarketSellTaxRates` 和 `OnScene_MarketSellTaxRate` 決定（MEASURED 腳本呼叫：cmndefretainermarketregister_00581.json；open-retainer 的 script-calls 表）。 | 賣方扣 5%，取整方式為無條件捨去（IC）。城市減稅尚未實作（OPEN）。 |
| 購買確認窗有「間接稅（…%）」一行（MEASURED：Addon_0_tc.exd 的字串順序是 數量、單價、個、合計、間接稅、確定），稅率是參數。 | 買方稅率是設定值，預設為 0（OPEN）。防套利測試把兩邊稅率都設為 0，這是對玩家最有利、因此最嚴格的情況。 |
| 賣出的錢先進僱員帳戶（MEASURED：LogMessage 4578「市場中出售物品的貨款已經匯入僱員的帳戶。」），再從傳喚鈴領出。 | 相同：錢先記入 `RetainerGil`，用 `market collect` 領到身上（傳喚鈴尚未實作）。 |
| 每名僱員最多 20 筆上架（INFERRED，社群資料）。對應訊息是 LogMessage 4526（MEASURED）。 | 相同，可以調整。 |
| 無法購買自己僱員上架的道具（MEASURED LogMessage 468）。 | 相同。 |
| 耐久度低於 100% 的物品不能出售（MEASURED LogMessage 746「耐久度低於100%的物品無法出售。」）。 | 相同：裝備的耐久未滿時拒絕上架，所以「上架再撤回」不能拿來免費修理。 |
| 不能上架的物品（MEASURED LogMessage 742、4249）。 | 只收 ItemSearchCategory 大於 0 且不是 IsUntradable 的列（INFERRED 社群規則），共 16,412 列。其中 14,435 列在 items.json 裡，背包規則認得；其餘 1,977 列買的時候會因 unknown-item 被拒，等 items.json 擴充後才能買。 |

## 2. 價格（IC-MKT-PRICE-1，implementation_choice）

輸入（MEASURED，TC Item 表，以 EXH 來源欄讀取）：PriceMid（欄 25）、PriceLow（欄 26）、StackSize（欄 20）、CanBeHq（欄 27）。另外取 shops.json 裡所有 GilShop 中最便宜的售價，記為 VendorMin。沒有商店賣的物品，VendorMin 記為 -1。

- 商店收購價：伺服器的 `RunService.ShopSell` 收 NQ 和 HQ 都付 PriceLow。為了保險，HQ 一律按 PriceLow 乘 1.1 再無條件進位來算，這樣將來若加上 HQ 加價也不會出漏洞。
- 基準價 B：
  - 有商店賣：B = VendorMin × 0.9，市場比商店略便宜。
  - 沒有商店賣：B = PriceMid × 1.5。
  - PriceMid 為 0：B = PriceLow × 4。
- HQ 基準價是 B × 1.3。
- 賣家最低價：AskFloor = max(B, 商店收購價 + 1, 2)。
- 賣家最高價：AskCeil = AskFloor 加上 AskFloor 的 60%。
- 模擬買家最高出價：BidCeiling = AskFloor × 0.95，一定小於 AskFloor。NQ 又一定小於 VendorMin。

例子（依公式由表格數值算出）：

| 物品 | 品質 | 價格區間（AskFloor～AskCeil） | 買家最高出價 |
|---|---|---|---|
| 黑鐵錠 5057 | NQ | 61～97 | 57 |
| 黑鐵錠 5057 | HQ | 80～128 | 76 |
| 治療劑 4551 | NQ | 25～40 | 23 |
| 火之碎晶 2 | NQ | 14～22 | 13 |

## 3. 模擬賣家、履歷與模擬買家

- **一個艾歐澤亞日是 4200 秒。** 公式 ET = unix × 144 / 7，和 work/original-client-run/weather_front.py 第 10–20 行相同。
- **亂數可重現。** 種子是 FNV-1a(世界種子, 種類, 物品, 日)，產生器是 SplitMix64，任何語言都能重做出同一串數字。
- **模擬上架（IC-MKT-ASK-1）。** 每個物品每天上架的方式如下：
  - 有 15% 的機率當天沒有人賣，否則有 1 到 12 筆。
  - 物品能做 HQ 時，每筆有 30% 是 HQ。
  - 數量從 1、2、3、5、10、12、20、30、50、99 中選一個，不超過該物品的 StackSize。
  - 單價 = AskFloor + (AskCeil − AskFloor) × u²，所以大多數價格貼近底價。
  - 玩家當天買走的編號會記下來，同一天不會再出現。換日之後整個清單重新產生。
- **交易履歷。** 往前最多推 30 天，每天 0 到 3 筆，單價落在區間的下半段。玩家自己的買賣紀錄併在一起，由新到舊列出 20 筆。
- **模擬買家（IC-MKT-SALE-1）。**
  - 每 1400 秒（艾歐澤亞 8 小時）結算一次。
  - 同一物品的玩家上架由便宜的先處理。
  - 單價超過 BidCeiling 的永遠賣不掉。
  - 比值 r = 單價 / BidCeiling：r ≤ 0.5 時，每次結算有 90% 機率賣出；r 從 0.5 到 1，機率從 90% 線性降到 20%。
  - 每個物品每天的需求量是當天模擬供給量的一半，至少 1 個。需求量不夠的那一筆不會賣出。
  - 擲骰只由（物品、結算時刻、價格分段、剩餘需求、品質）決定，和上架編號無關。所以重新上架、撤回、改價或重開視窗，都不能多擲一次骰。
  - 離線太久時，最多補算 432 次結算（7 天）。

## 4. 防套利（測試證明）

`tests/Reimagined.E27AdaptMarket.Checks` 對 market-items.json 的每一列、NQ 和 HQ 都檢查以下條件：

1. 買家最高出價小於賣家最低價。
2. 賣家最低價高於商店收購價。
3. NQ 的買家最高出價低於最便宜的商店售價。另外直接讀取目前的 shops.json，逐一比對 14,237 行有標價的商品，確認上述條件仍然成立。這樣將來商店資料重建時，若出現漏洞會被測試抓到。
   - HQ 不受商店售價限制。依據是 `RunService.ShopBuy` 只會加入 NQ（src/Reimagined.Runs/RunService.Quests.cs:305，`itemRules.Add` 沒有 HQ 參數）。
   - HQ 的買家出價可能高於 NQ 的商店售價，例如 1602 的 HQ 出價 167，商店售價 151。製作系統接上後，「買 NQ 材料、做成 HQ、賣給模擬買家」就可能變成賺錢的迴圈。這要由製作那邊的成本和成功率來檢查，目前列為 OPEN。
4. 連續 60 天、每天產生的所有模擬上架（共 5,446,621 筆）都落在價格區間內，所以「任何一天的最高出價」都低於「任何一天的最低售價」。

另外模擬了一名貪心的對手，所有稅率都設為 0。他對 6,601 個物品、每個 30 天，反覆嘗試三種套利：

- 買最便宜的一筆，再用買家能接受的最高價重新上架，等它賣掉。
- 買最便宜的一筆，賣給商店。
- 向最便宜的商店買進，再用買家最高出價上架。

共 331,256 次循環，沒有一次賺錢，最好的結果是虧 1 Gil。

用商店材料製作成品再賣，不在這個證明範圍內，因為沒有配方資料可以檢查。原版本來就能這樣賺錢，這裡只用每日需求上限壓住數量（OPEN，屬 IC）。

## 5. 保存

- **狀態。** 每個角色的狀態是 `Career.E27Market`（需要在 State.cs 加一行 HOOK，值為 null 時不寫出，所以舊存檔的位元組完全不變）。內容包括：自己的上架、當天已買走的模擬上架編號、已用掉的需求、最後結算時刻、僱員 Gil，以及最近 200 筆紀錄。
- **一次寫入。** 每個操作只在一次 `store.Mutate` 裡完成：先改背包、Gil 和市場狀態的複本，全部成功才寫回角色。任何一步被拒都不會改到東西。
- **重送不會重複。** 時間（unix 秒）也寫進收據內容，所以同一個操作編號重送時，會得到同樣的結果，不會重複扣錢（Glue 測試有驗）。

## 6. LogMessage 對應（文字 MEASURED，參數順序 INFERRED）

| 結果 | 列 |
|---|---|
| 買到（多個／單個） | 734「從市場購買了「」×…」／735 |
| Gil 不足／背包已滿／已有同樣的珍稀道具／自己僱員的道具 | 392／388／389／468 |
| 上架已不在或已換日 | 387 |
| 其他購買失敗 | 386 |
| 開始出售／沒有僱員／上架數已達上限／不能出售該道具／耐久未滿／其他 | 398／491／4526／742／746／490 |
| 停止出售／停止失敗 | 399／495 |
| 不能買賣該道具（查詢時） | 4249 |
| 已售出（給將來的通知用） | 745／748（尚未送出，參數順序 OPEN） |

## 7. 來源

- TC 表格：Item（欄 9/16/20/22/25/26/27）、Addon 532/548、LogMessage（上表）、HowToPage 0（稅文）。路徑：D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd，只讀。
- data/original-client/items/shops.json（GilShop 價格）、data/story/scenes/custom 的 4 份解碼腳本。
- 封包：data/original-client/opcodes-tc-7.3.json；Kawari 的參考名稱和大小（Global 版，不是 TC）在 work/original-client-study/web/kawari_opcodes.yml，詳見 STATUS.md。
