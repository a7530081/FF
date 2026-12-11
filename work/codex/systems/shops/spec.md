# 商店與兌換

MEASURED-static：普通商店經 QuestHost.Handle 的 shop-op 進入 ShopBuy、ShopSell 或 ShopBuyback。購買檢查店號、列索引、單價、數量及金額，於背包副本同時完成付款及加物才存入角色。出售以格位取出原堆疊並增加金額，保留最多十筆角色買回列。買回成功消耗一列並恢復物品，離開區域清除清單。入口見 src/Reimagined.OriginalFront/QuestHost.cs:114、src/Reimagined.Runs/RunService.Quests.cs:279、338、352。商店 questGate 僅記錄備註，任務門檻判定尚待原版對照。

MEASURED-static：本補丁在同一個 ShopBuyback 入口先驗證商店已載入、shopId 存在，再讀買回列。以不存在的商店請求時，金額、買回列均保持原值，隨後以有效商店買回可成功。沿用專案既有角色共用清單，跨有效商店是否應共享待測。資料具耐久的裝備買回仍可能以新品耐久入袋。

MEASURED-static：GilShop 為 1107 列，Name、Quest 表示名稱及任務連結。GilShopItem 共 1106 個主列、16282 個子列；sub 是店內子列，Item 為物品、QuestRequired 為表內兩個任務欄。SpecialShop 有 1427 列，樣本只採 EXH 實體 Column0 的原文。提供的 SpecialShop schema 展開 2052 欄，台服 EXH 為 2051 欄，兌換配方、貨幣種類、品質與條件未能以此 schema 證實。OPEN：一般兌換不得據此扣款。實測前需以相同店號對回完整台服欄序與每一列的耗用、獲得數量。

MEASURED-static：專案註解記載一般出售 EventReturn 486 與 [2, container, slot]，事件回應在 work/original-client-run/event_flow.py:1089–1102。INFERRED：出售整疊，普通買回 [3,index] 尚待實機測量。OPEN：兌換選單、封包欄位與結算前後順序。沒有新增前端封包草稿。
