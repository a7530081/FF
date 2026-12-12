# 副本交件與風脈歸屬

**MEASURED-static** [49 個交件端點](../duty-receivers/STATUS.md)中，11 個有原生任務風脈。可合成重播的 42 件內有 9 件，均無固定或選擇物品。**5 件的交件區與風脈歸屬區不同。** 宿主應以任務 ID 反查風脈區，不能只更新當前地圖。未啟用、未實機。

|任務|交件區|應更新區域|群組|風脈 ID|僅完成此任務時|
|---|---:|---|---:|---:|---:|
|67153 翻越靈峰|400|398 德拉瓦尼亞山麓地|2|2818063|1／9|
|67183 魔大陸的鑰匙|401|401 阿巴拉提亞雲海|5|2818108|1／9|
|67196 沉睡在禁書庫的論文|463|399 德拉瓦尼亞河谷地|3|2818078|1／9|
|68856 美餐一頓|816|816 伊爾美格|15|2818263|1／9|
|68876 奇坦那神影洞|817|817 拉凱提卡大森林|17|2818278|1／9|
|69157 我在這裡沉睡|815|815 安穆・艾蘭|14|2818248|1／9|
|69179 熄滅最後的光|880|814 珂露西亞島|16|2818233|1／9|
|69931 神之門|1024|958 加雷馬|22|2818339|1／9|
|70445 通往黃金鄉的道路|1185|1189 亞克特爾樹海|28|2818429|1／15|

另 67170 和 69973 雖有任務風脈，但尚無 255 回呼分支證據，保留 OPEN，不混入服務合成候選。其他 38 件在 AetherCurrent.Quest 沒有對應。

## 給宿主的接線規格

1. 沿用[預設關閉的 CurrentFlight](../flight-currents/README.md)。已核對角色、場次、交件角色及成功場景後，走正式 QuestComplete。確認操作已提交且同角色 ClientQuests.Completed 含該任務才重新讀取進度。階段 255 或已看見獎勵都不夠。
2. 以 [verified.json](verified.json) 的 zone 查 Progress。不要把任務風脈 ID 放進 AttunedAetherCurrentIds。此集合只記野外點。重送與重開從相同已完成集合重算，不能累加次數。
3. 以 AreaAllowsFlight 判斷群組是否齊全且不在副本。只完成表內一件不足以飛行。完整放行還要滿足既有坐騎及移動條件。缺資料、未啟用或回傳未知時不得直接開區。
4. 使用獨立合成角色。src/Reimagined.Runs/RunService.Quests.cs 第 267 行的測試輔助 QuestGrant 也會寫入 Completed。只讀取已完成集合無法區別是否真的交件。真實交件驗收須保留同次操作的成功回覆和重開前後進度，不能以預填結果代替。

## 重現與範圍

執行 `py -3 -B -X utf8 work/codex/expansion-handoff/duty-aether/verify.py`。唯讀核對本機 Quest、QuestRewardOther、AetherCurrent、AetherCurrentCompFlgSet、TerritoryType 與 PlaceName。另核對 config/travel/flight.json、舊版 native.json、seals.json、實際修補內的程式與校驗碼，以及 R10 的 world_views/flight_current_conditions.jsonl.gz 原始行號。各組使用槽位 0，其他非零槽位按原生欄位計算，不能假設所有槽位連續。

既有[全區重播](../flight-currents/verified.json)已涵蓋每組缺一條件的拒絕。此處只核對 49 個交件端點與舊版規則的關聯。主代理驗證 9 個候選、5 個跨區、2 個待查與 38 個無對應。**OPEN** 真實交件、客戶端 同步、跨區後的進度顯示及飛行狀態。
