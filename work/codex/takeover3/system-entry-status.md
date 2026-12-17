# 玩家系統接入與驗收 · 2026-12-17

[最新分項清單](../integration/system-matrix/README.md)逐列區分 16 項部分操作、24 項預檢、5 項規則和 2 項歷史活動。請配合[同一候選核對](../integration/README.md)查閱。住宅的[步行](../integration/mist-landing/README.md)與[渡輪](../integration/mist-gate/README.md)已分別驗證，沒有把完成 66750 當成購地授權。

以下按原版客戶端入口與實際操作分類。每一列都要另查目前啟動方式有沒有開啟，離線通過不代表玩家能完成整個流程。玩家只需看 [集中實測](live-batch-next.md)。

|系統|目前證據|仍要處理|
|---|---|---|
|一般 NPC 商店|第四場實機能買、賣、回購。即使本地回購快取已丟失，收到明確空清單也送出十列清空。11 項重播通過|買回後清單是否立即更新待看畫面|
|水晶商城|OF_STORE=1 且存在 catalogue.json 才掛載本地改編商城。另有頁面和網頁選項。五個 EXD 頁面只放本機。待配送與未領郵件都納入持有判斷，測試含套裝只扣未持有品項金額、重開、逐件核對兵裝庫和防重領|未驗收玩家開窗、購買及收件全程，沒有連官方商店或進行付款|
|郵件|OF_ADAPT_MAIL=1 有改編指令及領取測試，OF_ADAPT_MAIL_STORE 另控商城信件接收。缺單號不會領全部|原版未讀圖示、分類、收件清單和操作待接|
|市場|OF_E27_MARKET=1 的 NPC 模擬，新增參數範圍與拒絕交易不更新金幣、背包的驗證|不能視作原版玩家間市場交易|
|房屋|OF_HOUSING=1 可按實際快取註冊海霧村 339 的船運落點 4664433，核對兩出口及 135 回程。340、341 補落點但缺碰撞地圖，拒絕進入|船需 66750。已驗 135 的 4387469 配對到 339 的 4323020 步行落點。缺 66750 初訪到達事件與戶區選擇。購地、室內與擺設未接|
|金碟|OF_SAUCER=1 辨識九宮幻卡對話，記錄挑戰。已驗每週獎券尾數、迷你獎券揭格及限定派彩規則，防重複結算和溢位。沒有正式排程和派彩資料|對戰介面、金碟幣顯示與持久化、小遊戲仍缺完整入口|
|製作、採集、釣魚、雇員、修理、坐騎寵物、旅行|094724-fast 對應離線檢查通過|製作僅部分配方。各入口、原版畫面與跨區保存尚未全面驗收|

## 本輪修正與仍待實機項目

- 新候選 v2-fd0b5a1cef398391，v2-a7m_sbcc 主機 408/408，七檔複驗，未切換服務。隊友在原版移動會打斷施法的模式下，施法期間暫停隊形微調，脫困檢查仍優先。未驗實機。

- 海霧村候選 v2-7e598c35ed9fc4cc 已核對七個主機檔案，v2-k0gq2fbm 自測 408/408。海霧村首次步行和船運落點分開，兩個方向都檢查站立地面和反向觸發範圍。參考 [國際版住宅區說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/03843d6bf7ba69adc37d7955ff7af43f3c43828a)，實際入口編號以台服換區表及本機碰撞地形為準。未驗原版換區。
- d2d8d0a2。一般商店新增 215 個已有物品的主手戰鬥定義，依職業和裝備等級篩選，無自動授予。101927-fast 任務 61/61，檢查重複載入、原定義保存、職業相容、武器威力。補回 e25c、e25d 歷史任務基準後通過。

- f0e97c66、38ff4fc3。v2-r_lxupnk 主機 408/408，新候選 v2-835daf736e4fdfec 七個檔案複驗完成，未啟用。前端 Python 由專案另外載入。Store 25/25、AdaptMail 11/11、世界 83/83。天氣表由舊目錄補回本機且核對雜湊。
- 沙斯塔夏筆記和珊瑚互動新增 6 組檢查，限制當場顏色、顯示狀態與事件配對，取消與過期回覆不推進。離場隊伍清除含 4/8 人、早到或缺少空名單。仍需觀察原版是否送出互動、離場 HUD 是否消失。
- [66750 任務資料](../../../data/original-client/quests/e27-side-lanoscea/66750.json) 步驟為空。[場景](../../../data/story/scenes/66750.json) 提供 NPC 與交件依據，[換區表](../../../data/original-client/travel/zone-lines.json) 提供步行入口。保留船的前置條件。
- 特職已具資格與水晶規則。66103 雙戰鬥、沙蠕蟲數量與 66597 戰後階段仍待核對，不能用合成角色裝卸水晶當作自然轉職成功。

## 參照和驗收條件

- [繁中商城道具領取](https://www.ffxiv.com.tw/web/store/item_redemption_guide.aspx) 要能從郵件通知進到主城郵差莫古利再領取。以 [台服配送說明](https://www.ffxiv.com.tw/web/news/news_content.aspx?id=2Q9w001YBBWe) 核對特典與商城分類容量，不能用一般郵件上限代替。
- [國際版購地指南](https://na.finalfantasyxiv.com/lodestone/playguide/contentsguide/housing_land/) 將土地取得、抽籤及退款與進區分開驗。住宅區移動不能充當所有權證據。
- [國際版金碟](https://na.finalfantasyxiv.com/lodestone/playguide/contentsguide/goldsaucer/) 和 [九宮幻卡](https://na.finalfantasyxiv.com/lodestone/playguide/contentsguide/goldsaucer/tripletriad/) 分開驗解鎖、卡片登錄、牌組、挑戰與結算。另驗 [機台小遊戲](https://na.finalfantasyxiv.com/lodestone/playguide/contentsguide/goldsaucer/minigames/) 操作與退出。國際版僅作參照。
- 7.3 任務 70907 的 [本機提案](../dt-base/duty-results/README.md) 第 2 段為 1028、第 4 段為 1061，分別對照 [官方四人副本資料](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/abbf8a4eef4/) 與 [八人討伐資料](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/8fc44efcf27/)。階段先後依本機任務，不將單一通關回報套用兩次。

## 離線證據

- work/e27/suite/results/20261217-094724-fast 十二組通過，包含資料與測試工具檢查。房屋 22/22、金碟 29/29。
- 095003-fast 商城頁面誤讀舊產物。補齊五個相符檔案後，095252-fast 十組通過，其中一般商店和前一輪重疊。不含需視窗或監聽的測試。
- 伺服器來源見 [HousingHost](../../../src/Reimagined.OriginalFront/E27/HousingHost.cs)、[GoldSaucerHost](../../../src/Reimagined.OriginalFront/E27/GoldSaucerHost.cs)、[主機註冊](../../../src/Reimagined.OriginalFront/Program.cs)與 [前端](../../original-client-run/bridge_front.py)。

- v2-0lc0u9ur/selftest.log 主機 397/397 通過，候選 v2-80e2df905d394bb7 七個檔案已複驗，未切換服務。
