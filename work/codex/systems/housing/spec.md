# 單人住宅

MEASURED-static。HousingFurniture 原始欄 7、HousingYardObject 欄 6 都是偏移 8 的 uint32；與 Item row 聯結後讀欄 9 的繁中名稱。sample.json 記錄兩張 EXH 雜湊，與 R10 legacy/r6/catalog/schema 下同名 JSON 第 19 行一致。保留非零項目 1,609 及 351。HousingLandSet 的 5 列只代表土地組，不能拿列號充當單塊土地 ID。

INFERRED。由場景端提供已確認的空地集合與玩家身分。取得一塊空地後，外界→庭院→室內，可以原路返回。展示物以獨立 token 識別，記錄所屬區域、Item、位置 xyz 與方向。放置時要求同一所有人、區域目錄相符、背包數量足夠與幾何驗證通過，收回時反向入帳。將完整狀態與背包變更放在同一儲存交易；離線模型只供單人順序呼叫，沒有存檔寫入。錢與任務資格由交易入口驗證，不能直接依單機模型授予真實所有權。

OPEN。進出系統腳本見 data/story/scenes/system/warp_warphousingenterhouse.json 與 warp_warphousingexithouse.json 第 1 行。能辨認接受事件，尚缺區域交接、土地標示、座標界線、家具上限與成功回應。請求及回覆 opcode、欄位偏移、寬度與時序均 OPEN，暫無前端 patch。多人抽籤、競標、部隊與訪客不在此模型；若原版等待資格或訪客權限回應，該入口可能卡住，需實測。
