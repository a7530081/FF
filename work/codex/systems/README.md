# 單人系統交付

完整系統、分數與逐表實測見 [系統地圖](map.md)。本表的實機項目數按場景分組；各包的驗收清單列出每組的正例、反例與重試。

|系統|離線進度|修補與基準|待實機項目|
|---|---|---|---|
|單人房屋|室內家具與庭具分區、所有權、收回及背包守恆已重播|[rules.patch](housing/rules.patch)，3c5cfe3|4|
|金碟遊樂場|基本幻卡含 NPC 選牌與九手結算、兩種彩券的本機規則已重播；獎金待驗|[rules.patch](gold-saucer/rules.patch)，3c5cfe3|4|
|一般商店與兌換|買回拒絕未知店號並保留金額及物品，Quests 47/47；兌換欄位仍 OPEN|[shops.patch](shops/shops.patch)，3c5cfe3|3|
|傳送與以太之光|拒絕跨區冒用網路起點，Travel 30/30；到達點待驗|[teleport.patch](teleport/teleport.patch)，b9e6691|3|
|坐騎與寵物|解除進水後殘留的騎乘狀態；Travel 31/31、寵物檢查 4/4|[mounts.patch](mounts/mounts.patch)，c4bdf6d|3|
|製作|以三份原生配方驗證扣料、產量、取消與失敗回滾，9/9|[crafting.patch](crafting/crafting.patch)，3c5cfe3|4|
|修理與魔晶石|NPC 修理、自行修理與一般孔位守門已重播；費率與禁忌鑲嵌待驗|[rules.patch](repair/rules.patch)，9966cff|4|
|採集|普通採集點、產物、拒絕與領取去重規則 14/14；機率與刷新 OPEN|[gathering.patch](gathering/gathering.patch)，586272e|3|
