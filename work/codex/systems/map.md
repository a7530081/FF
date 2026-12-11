# 單機系統與離線開發順序

|系統|單人價值／離線程度|專案現況|最低驗收|
|---|---|---|---|
|坐騎與寵物|5／5|已接上並有檢查|從本機列載入擁有項，控制上下騎及召出收回；同時只能一隻|
|一般商店與兌換|5／5|已接上並有檢查|按商店、數量、貨幣與背包空間完成一次交易；多方買賣略過|
|傳送與以太之光|5／5|已接上並有檢查|已共鳴的目的地才可計價與傳送；以角色位置更新返回|
|製作|5／4|有零件沒接線|核對配方、材料及產量，工序成功或取消只結算一次；品質公式待證|
|採集|5／4|有零件沒接線|核對採集點與品項，接受合法品項並於成功後入包；刷新另驗|
|修理與魔晶石|5／4|有零件沒接線|只對可修裝備估價；確認後扣款與修復；魔晶石鑲嵌另按槽與裝備限制|
|成就與稱號|4／4|有零件沒接線|依已證事件累計，達標後發獎、指定稱號|
|房屋與庭具|4／4|完全沒有（所查規則與前端來源未見專用入口）|單人取得一處住宅，進出、擺放、旋轉與收回室內外家具|
|金蝶・九宮幻卡|4／4|有零件沒接線|建立牌組與 NPC 對手，判定合法放置、翻面、回合與勝負|
|天氣與時間|4／4|有可重算天氣的前端程式|從地區與時段取得天氣，跨時間邊界才更新|
|陸行鳥夥伴與運輸|4／3|有零件沒接線|夥伴召出、技能與經驗，租乘則按已開放路線到站|
|大國防聯軍與軍票|4／3|有零件沒接線|加入一個軍團，按條件晉階、添軍票與兌換|
|危命任務|4／3|完全沒有（所查規則與前端來源未見專用入口）|開始場次、目標、貢獻與一次性結算；單人縮放需另驗|
|釣魚|4／3|完全沒有（所查規則與前端來源未見專用入口）|先確認水域、魚餌與候選魚；沒有證據不設定咬鉤率|
|幻化、染色與投影|4／3|有零件沒接線|保留裝備外觀與顏色；套用後實物、外觀、染料各自更新|
|理符|4／3|有零件沒接線|接取、額度、目標、交回，按唯一任務場次發獎|
|掉落與寶箱|4／3|有零件沒接線|有來源的掉落放入寶箱，領取時先確認背包；單人不用投骰|
|金蝶・仙人微彩|4／3|完全沒有（所查規則與前端來源未見專用入口）|記錄刮格、選線與當日次數，防重複領獎|
|雇員與探險|4／3|有零件沒接線|設定單人雇員、存取物品並安排探險與一次性領取|
|表情與姿勢|3／4|已接上並有檢查|判定擁有與目標，播放並在允許任務才計數|
|圖鑑、樂譜與收藏|3／3|有零件沒接線|確認取得來源、解鎖圖鑑條目與重複獲得政策|
|金蝶・仙人仙彩|3／3|完全沒有（所查規則與前端來源未見專用入口）|登記四位彩券、按週比對中獎尾數並一次兌獎|
|尋寶與寶圖|3／3|完全沒有（所查規則與前端來源未見專用入口）|解圖、挖掘、遭遇與寶箱一次性領取；傳送門待測|
|友好部族|3／3|完全沒有（所查規則與前端來源未見專用入口）|接受日常、累積友好等級，依階級開放交易|
|金蝶・機台|3／2|完全沒有（所查規則與前端來源未見專用入口）|選機台、開始、判定及發獎，每場只能結算一次|
|青魔法|3／2|完全沒有（所查規則與前端來源未見專用入口）|從有證據的敵方行動學習並設為常用；機率不明時保留|
|金蝶・定時活動|3／2|完全沒有（所查規則與前端來源未見專用入口）|依場次倒數報名，保存目標及一次性結果|
|狩獵與通緝|3／2|完全沒有（所查規則與前端來源未見專用入口）|接取討伐單、辨認目標、累計並交回|
|金蝶・陸行鳥競賽|3／2|完全沒有（所查規則與前端來源未見專用入口）|保存坐騎、報名、路線與名次；NPC 競爭者與碰撞待驗|
|金蝶・萌寵之王|3／2|完全沒有（所查規則與前端來源未見專用入口）|選寵物、部署、目標與勝負；NPC 場次優先|
|金蝶・時尚品鑑|2／3|完全沒有（所查規則與前端來源未見專用入口）|按週載入主題、記錄每週已試次數與領獎|
|理髮、改名與自訂 NPC 對話|2／3|有零件沒接線|依 NPC 功能選項打開服務並確認，理髮與改名分別驗收|
|金蝶・空軍裝甲駕駛員|2／2|完全沒有（所查規則與前端來源未見專用入口）|沿既定路線射擊靶標、計算連擊與最終得分|
|金蝶・怪物投籃|2／2|完全沒有（所查規則與前端來源未見專用入口）|記錄投籃目標與蓄力，命中及連勝獎金待驗|
|金蝶・孤樹無援|2／2|完全沒有（所查規則與前端來源未見專用入口）|取得判定區間並在時限內操作|
|金蝶・從天而降的送貨人|2／2|完全沒有（所查規則與前端來源未見專用入口）|運送指定物至交付點並驗收|
|金蝶・舞蹈大師的特訓|2／2|完全沒有（所查規則與前端來源未見專用入口）|記錄該輪動作順序，核對角色輸入|
|金蝶・重擊伽美什|2／2|完全沒有（所查規則與前端來源未見專用入口）|計時停指針、分數及一次性發獎|
|金蝶・登高跳跳樂|2／2|完全沒有（所查規則與前端來源未見專用入口）|載入指定路線與收藏品，抵達終點後結算|
|金蝶・多瑪方城戰|2／2|完全沒有（所查規則與前端來源未見專用入口）|可對三個 NPC 進行一局並保存結算，規則與 AI 須有來源|
|郵件|2／2|完全沒有（所查規則與前端來源未見專用入口）|單人收件、已讀、領附件；收件人與附件共用交易規則|
|市場與交易|2／2|完全沒有（所查規則與前端來源未見專用入口）|單人可檢查物品、上架撤回；無其他玩家的成交須另訂設計|
|金蝶・礦脈探索|2／2|完全沒有（所查規則與前端來源未見專用入口）|選擇深度、檢查結果及結算|
|金蝶・莫古抓球機|2／2|完全沒有（所查規則與前端來源未見專用入口）|控制抓取位置、物件及結算|
|金蝶・必中一閃快刀斬魔|2／2|完全沒有（所查規則與前端來源未見專用入口）|記錄每輪站位，按已證範圍處理存活者|
|金蝶・暴風倖存者|2／2|完全沒有（所查規則與前端來源未見專用入口）|逐輪確認場地、擊退與出界|
|金蝶・強襲水晶塔|2／2|完全沒有（所查規則與前端來源未見專用入口）|接受擊打與回傳得分|

以主線工作完成後的單人使用頻率排序，分數同時考慮可在離線證實的部分。房屋與金蝶是指定包；另取商店、傳送、坐騎、製作、採集、修理六個高頻系統。多人專屬行為僅列出會阻礙原版流程的依賴。

程式基準 3c5cfe3。逐表對照本機 TC 的 EXH、EXD 主鍵及子列，再比 R10 結構；能由既有讀表工具安全取得的簡單列，另附原生值。參考欄名屬社群解讀。每個系統的獨立判定、來源檔與實機觀察列在下方。

## 坐騎與寵物

價值 5/5，主線旅行、補給或裝備循環會反覆使用。離線 5/5，已有可校核的目錄、規則或純狀態機。最低驗收為從本機列載入擁有項，控制上下騎及召出收回；同時只能一隻。
本機程式線索：work/original-client-run/bridge_front.py:35、work/original-client-run/test_mount_actions.py:1、src/Reimagined.Combat/ActorStatusEffects.cs:109、src/Reimagined.Combat/AdditionalEffects.cs:19。名稱或共用元件命中只提供調查位置。
- Mount：本機 451 個主鍵、451 列（含子列）。參考列數 451；欄數 本機／參考 54/54；表頭 SHA-256 一致；54/54 個具索引欄位的型別與偏移吻合。欄位 Singular、Plural、Adjective、PossessivePronoun、StartsWithVowel、Unknown0。樣本 參考→本機 #0 Order -1→-1；#0 ExitMoveDist 10→10；#0 ExitMoveSpeed 10→10。參考結構 legacy/r6/catalog/schema/Mount.json。
- Companion：本機 568 個主鍵、568 列（含子列）。參考列數 568；欄數 本機／參考 40/40；表頭 SHA-256 一致；40/40 個具索引欄位的型別與偏移吻合。欄位 Singular、Plural、Adjective、PossessivePronoun、StartsWithVowel、Unknown0。樣本 參考→本機 #0 HP 100→100；#0 Scale 100→100；#0 WanderingWait 8→8。參考結構 legacy/r6/catalog/schema/Companion.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：已解鎖坐騎與寵物、召喚狀態。先備為任務解鎖、角色所在地。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：選單解鎖、禁騎區、換區及重登。

## 一般商店與兌換

價值 5/5，主線旅行、補給或裝備循環會反覆使用。離線 5/5，已有可校核的目錄、規則或純狀態機。最低驗收為按商店、數量、貨幣與背包空間完成一次交易；多方買賣略過。
本機程式線索：src/Reimagined.Runs/ShopCatalog.cs:9、tests/Reimagined.Quests.Checks/Program.cs:18、src/Reimagined.OriginalFront/Program.cs:137、src/Reimagined.Runs/RunService.Quests.cs:18。名稱或共用元件命中只提供調查位置。
- GilShop：本機 1107 個主鍵、1107 列（含子列）。參考列數 1107；欄數 本機／參考 8/8；表頭 SHA-256 一致；8/8 個具索引欄位的型別與偏移吻合。欄位 Name、Icon、Quest、AcceptTalk、FailTalk、FestivalId。參考結構 legacy/r6/catalog/schema/GilShop.json。
- GilShopItem：本機 1106 個主鍵、16282 列（含子列）。參考列數 16282；欄數 本機／參考 10/10；表頭 SHA-256 一致；10/10 個具索引欄位的型別與偏移吻合。欄位 Item、QuestRequired[0]、QuestRequired[1]、AchievementRequired、StateRequired、Patch。參考結構 legacy/r6/catalog/schema/GilShopItem.json。
- SpecialShop：本機 1427 個主鍵、1427 列（含子列）。參考列數 1427；欄數 本機／參考 2051/2051；表頭 SHA-256 一致；2051/2051 個具索引欄位的型別與偏移吻合。欄位 Name、Item[0].ReceiveCount[0]、Item[0].ReceiveCount[1]、Item[0].CurrencyCost[0]、Item[0].CurrencyCost[1]、Item[0].CurrencyCost[2]。樣本 參考→本機 #1769472 Item[0].ReceiveCount[0] 1→1；#1769472 Item[0].ReceiveCount[1] 1→1；#1769472 Item[1].ReceiveCount[0] 1→1。參考結構 legacy/r6/catalog/schema/SpecialShop.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。已量測共用載體 server_zone 416 ItemInfo、server_zone 464 InventoryTransactionFinish；本系統的專用請求、回覆時序與欄位仍 OPEN。一般 GilShop 與 SpecialShop 分別驗收，後者涉及多貨幣及物品條件。
狀態與相依：貨幣與物品堆疊，共用物品交易紀錄。先備為物品、金錢、背包交易。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：購買取消、缺錢、滿包、刷新餘額。

## 傳送與以太之光

價值 5/5，主線旅行、補給或裝備循環會反覆使用。離線 5/5，已有可校核的目錄、規則或純狀態機。最低驗收為已共鳴的目的地才可計價與傳送；以角色位置更新返回。
本機程式線索：src/Reimagined.Runs/TravelFares.cs:3、tests/Reimagined.Travel.Checks/Program.cs:56。名稱或共用元件命中只提供調查位置。
- Aetheryte：本機 239 個主鍵、239 列（含子列）。參考列數 239；欄數 本機／參考 25/25；表頭 SHA-256 一致；25/25 個具索引欄位的型別與偏移吻合。欄位 Singular、Plural、Adjective、PossessivePronoun、StartsWithVowel、Unknown0。樣本 參考→本機 #1 Level[0] 1360027→1360027；#1 Level[1] 3785149→3785149；#1 Level[2] 3785150→3785150。參考結構 legacy/r6/catalog/schema/Aetheryte.json。
- Level：本機 59074 個主鍵、59074 列（含子列）。參考列數 59074；欄數 本機／參考 10/10；表頭 SHA-256 一致；10/10 個具索引欄位的型別與偏移吻合。欄位 X、Y、Z、Yaw、Radius、Object。樣本 參考→本機 #1034660 Object 1000003→1000003；#1034660 Map 1→1；#1034660 Territory 1→1。參考結構 legacy/r6/catalog/schema/Level.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：已共鳴清單、金額及所在地。先備為角色位置、金錢、已共鳴點。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：同區、跨區、取消或無錢後位置。

## 製作

價值 5/5，主線旅行、補給或裝備循環會反覆使用。離線 4/5，已有可校核的目錄、規則或純狀態機。最低驗收為核對配方、材料及產量，工序成功或取消只結算一次；品質公式待證。
本機程式線索：work/original-client-run/level_packets.py:244。名稱或共用元件命中只提供調查位置。
- Recipe：本機 14409 個主鍵、14409 列（含子列）。參考列數 14409；欄數 本機／參考 47/47；表頭 SHA-256 一致；47/47 個具索引欄位的型別與偏移吻合。欄位 RequiredQuality、Quest、Number、CraftType、ItemResult、Ingredient[0]。樣本 參考→本機 #0 Ingredient[6] -1→-1；#0 Ingredient[7] -1→-1；#0 DifficultyFactor 100→100。參考結構 legacy/r6/catalog/schema/Recipe.json。
- RecipeLevelTable：本機 800 個主鍵、800 列（含子列）。參考列數 800；欄數 本機／參考 11/11；表頭 SHA-256 一致；11/11 個具索引欄位的型別與偏移吻合。欄位 Quality、SuggestedCraftsmanship、Difficulty、Durability、ConditionsFlag、ClassJobLevel。樣本 參考→本機 #0 Quality 100→100；#0 SuggestedCraftsmanship 10000→10000；#0 Difficulty 100→100。參考結構 legacy/r6/catalog/schema/RecipeLevelTable.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。已量測共用載體 server_zone 416 ItemInfo、server_zone 835 UpdateInventorySlot；本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：材料、產物、職業進度及工序。先備為配方、物品、職業與交易。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：耐久、品質、取消及背包已滿。

## 採集

價值 5/5，主線旅行、補給或裝備循環會反覆使用。離線 4/5，已有可校核的目錄、規則或純狀態機。最低驗收為核對採集點與品項，接受合法品項並於成功後入包；刷新另驗。
本機程式線索：work/original-client-run/event_packets.py:45。名稱或共用元件命中只提供調查位置。
- GatheringItem：本機 2055 個主鍵、2055 列（含子列）。參考列數 2055；欄數 本機／參考 10/10；表頭 SHA-256 一致；10/10 個具索引欄位的型別與偏移吻合。欄位 Unknown0、SublimeVariant、Item、GatheringItemLevel、PerceptionReq、Unknown2。樣本 參考→本機 #1 Item 2→2；#1 GatheringItemLevel 1→1。參考結構 legacy/r6/catalog/schema/GatheringItem.json。
- GatheringPointBase：本機 1302 個主鍵、1302 列（含子列）。參考列數 1302；欄數 本機／參考 10/10；表頭 SHA-256 一致；10/10 個具索引欄位的型別與偏移吻合。欄位 GatheringType、Item[0]、Item[1]、Item[2]、Item[3]、Item[4]。樣本 參考→本機 #10 GatheringType 2→2；#10 Item[1] 138→138；#10 Item[2] 113→113。參考結構 legacy/r6/catalog/schema/GatheringPointBase.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。已量測共用載體 server_zone 416 ItemInfo、server_zone 835 UpdateInventorySlot；本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：採集圖鑑、道具、節點使用次數。先備為點位、職業、物品入包。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：節點可見性、品項、成功結果與刷新。

## 修理與魔晶石

價值 5/5，主線旅行、補給或裝備循環會反覆使用。離線 4/5，已有可校核的目錄、規則或純狀態機。最低驗收為只對可修裝備估價；確認後扣款與修復；魔晶石鑲嵌另按槽與裝備限制。
本機程式線索：src/Reimagined.Runs/ClientInventory.cs:34、work/original-client-run/inventory_packets.py:121。名稱或共用元件命中只提供調查位置。
- ItemRepairPrice：本機 101 個主鍵、101 列（含子列）。參考列數 101；欄數 本機／參考 1/1；表頭 SHA-256 一致；1/1 個具索引欄位的型別與偏移吻合。欄位 Unknown0。參考結構 legacy/r6/catalog/schema/ItemRepairPrice.json。
- ItemRepairResource：本機 9 個主鍵、9 列（含子列）。參考列數 9；欄數 本機／參考 1/1；表頭 SHA-256 一致；1/1 個具索引欄位的型別與偏移吻合。欄位 Item。樣本 參考→本機 #1 Item 5594→5594。參考結構 legacy/r6/catalog/schema/ItemRepairResource.json。
- Materia：本機 1410 個主鍵、1410 列（含子列）。參考列數 1410；欄數 本機／參考 33/33；表頭 SHA-256 一致；33/33 個具索引欄位的型別與偏移吻合。欄位 Item[0]、Item[1]、Item[2]、Item[3]、Item[4]、Item[5]。樣本 參考→本機 #1 Item[0] 5724→5724；#1 Item[1] 5725→5725；#1 Item[2] 5726→5726。參考結構 legacy/r6/catalog/schema/Materia.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。已量測共用載體 server_zone 416 ItemInfo、server_zone 835 UpdateInventorySlot；本系統的專用請求、回覆時序與欄位仍 OPEN。ItemRepairPrice 的欄位名稱未解析，不能僅從表值推出修理費率。
狀態與相依：耐久、裝備實例、鑲嵌槽、貨幣。先備為裝備實例、貨幣、材料。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：修理前後估價、物品身分及鑲嵌上限。

## 成就與稱號

價值 4/5，單人收藏、成長或生活需求。離線 4/5，已有可校核的目錄、規則或純狀態機。最低驗收為依已證事件累計，達標後發獎、指定稱號。
本機程式線索：work/original-client-run/bridge_front.py:1848。名稱或共用元件命中只提供調查位置。
- Achievement：本機 3825 個主鍵、3825 列（含子列）。參考列數 3825；欄數 本機／參考 26/26；表頭 SHA-256 一致；26/26 個具索引欄位的型別與偏移吻合。欄位 Name、Description、Item、Key、Data[0]、Data[1]。樣本 參考→本機 #1 Key 11→11；#1 Data[0] 100→100；#1 Icon 2565→2565。參考結構 legacy/r6/catalog/schema/Achievement.json。
- Title：本機 819 個主鍵、819 列（含子列）。參考列數 819；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Masculine、Feminine、IsPrefix、Order。樣本 參考→本機 #1 Order 1→1。參考結構 legacy/r6/catalog/schema/Title.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：各成就計數、完成時間、頭銜及領獎。先備為角色事件與獎勵。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：完成提示、重複事件與稱號刷新。

## 房屋與庭具

價值 4/5，單人收藏、成長或生活需求。離線 4/5，已有可校核的目錄、規則或純狀態機。最低驗收為單人取得一處住宅，進出、擺放、旋轉與收回室內外家具。
在固定基準的規則、原版前端與測試中按 Housing 查找，未找到專用實作。
- HousingFurniture：本機 1690 個主鍵、1690 列（含子列）。參考列數 1690；欄數 本機／參考 15/15；表頭 SHA-256 一致；15/15 個具索引欄位的型別與偏移吻合。欄位 UsageParameter、CustomTalk、Item、ModelKey、HousingItemCategory、UsageType。樣本 參考→本機 #196609 Item 6601→6601；#196609 ModelKey 1→1；#196609 HousingItemCategory 13→13。參考結構 legacy/r6/catalog/schema/HousingFurniture.json。
- HousingYardObject：本機 378 個主鍵、378 列（含子列）。參考列數 378；欄數 本機／參考 15/15；表頭 SHA-256 一致；15/15 個具索引欄位的型別與偏移吻合。欄位 UsageParameter、CustomTalk、Item、ModelKey、HousingItemCategory、UsageType。樣本 參考→本機 #131072 HousingItemCategory 17→17。參考結構 legacy/r6/catalog/schema/HousingYardObject.json。
- HousingLandSet：本機 5 個主鍵、5 列（含子列）。參考列數 5；欄數 本機／參考 302/302；表頭 SHA-256 一致；302/302 個具索引欄位的型別與偏移吻合。欄位 LandSet[0].UnknownRange1、LandSet[0].PlacardId、LandSet[0].UnknownRange2、LandSet[0].InitialPrice、LandSet[0].PlotSize、LandSet[1].UnknownRange1。樣本 參考→本機 #0 LandSet[0].UnknownRange1 4387479→4387479；#0 LandSet[0].PlacardId 4387476→4387476；#0 LandSet[0].UnknownRange2 4508941→4508941。參考結構 legacy/r6/catalog/schema/HousingLandSet.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。土地表能描述地塊，本身未提供角色所有權或實例建立事件。
狀態與相依：土地、建物、庭具家具的實例及座標。先備為土地目錄、地區、物品與獨占操作。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：回區後位置、權限、庭具與室內邊界。

## 金蝶・九宮幻卡

價值 4/5，單人可重複遊玩，需獨立場次狀態。離線 4/5，已有可校核的目錄、規則或純狀態機。最低驗收為建立牌組與 NPC 對手，判定合法放置、翻面、回合與勝負。
本機程式線索：work/original-client-run/event_flow.py:61、work/original-client-run/test_event_flow.py:248。名稱或共用元件命中只提供調查位置。
- TripleTriadCardResident：本機 455 個主鍵、455 列（含子列）。參考列數 455；欄數 本機／參考 16/16；表頭 SHA-256 一致；16/16 個具索引欄位的型別與偏移吻合。欄位 Acquisition、Location、Quest、Unknown0、SaleValue、Order。樣本 參考→本機 #0 TripleTriadCardRarity 1→1。參考結構 legacy/r6/catalog/schema/TripleTriadCardResident.json。
- TripleTriadRule：本機 16 個主鍵、16 列（含子列）。參考列數 16；欄數 本機／參考 7/7；表頭 SHA-256 一致；7/7 個具索引欄位的型別與偏移吻合。欄位 Name、Description、Unknown0、Unknown1、Unknown2、Unknown3。參考結構 legacy/r6/catalog/schema/TripleTriadRule.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：卡牌圖鑑、牌組、金蝶幣。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：卡面方位、特殊規則、勝負與獎勵。

## 天氣與時間

價值 4/5，單人收藏、成長或生活需求。離線 4/5，已有可校核的目錄、規則或純狀態機。最低驗收為從地區與時段取得天氣，跨時間邊界才更新。
本機程式線索：work/original-client-run/weather_front.py:56、work/original-client-run/bridge_front.py:590、work/original-client-run/test_world_e19.py:56。名稱或共用元件命中只提供調查位置。
- WeatherRate：本機 172 個主鍵、172 列（含子列）。參考列數 172；欄數 本機／參考 16/16；表頭 SHA-256 一致；16/16 個具索引欄位的型別與偏移吻合。欄位 Weather[0]、Weather[1]、Weather[2]、Weather[3]、Weather[4]、Weather[5]。樣本 參考→本機 #0 Weather[0] 2→2；#0 Rate[0] 100→100。參考結構 legacy/r6/catalog/schema/WeatherRate.json。
- Weather：本機 203 個主鍵、203 列（含子列）。參考列數 203；欄數 本機／參考 7/7；表頭 SHA-256 一致；7/7 個具索引欄位的型別與偏移吻合。欄位 Name、Description、Unknown0、Unknown1、Unknown2、Unknown3。樣本 參考→本機 #1 Icon 60201→60201。參考結構 legacy/r6/catalog/schema/Weather.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。已量測共用載體 server_zone 233 WeatherChange；本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：時間基準；一般天氣可從純函式重算。先備為區域天氣率與遊戲時間。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：地區切換、跨時段與副本固定天氣。

## 陸行鳥夥伴與運輸

價值 4/5，單人收藏、成長或生活需求。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為夥伴召出、技能與經驗，租乘則按已開放路線到站。
本機程式線索：src/Reimagined.Server/TownPresence.cs:64、work/original-client-run/event_flow.py:62。名稱或共用元件命中只提供調查位置。
- Buddy：本機 2 個主鍵、2 列（含子列）。參考列數 2；欄數 本機／參考 8/8；表頭 SHA-256 一致；8/8 個具索引欄位的型別與偏移吻合。欄位 SoundEffect4、SoundEffect3、SoundEffect2、SoundEffect1、QuestRequirement2、QuestRequirement1。樣本 參考→本機 #1 QuestRequirement2 65536→65536；#1 QuestRequirement1 65536→65536。參考結構 legacy/r6/catalog/schema/Buddy.json。
- ChocoboTaxi：本機 326 個主鍵、326 列（含子列）。參考列數 326；欄數 本機／參考 5/5；表頭 SHA-256 一致；5/5 個具索引欄位的型別與偏移吻合。欄位 Location、Fare、Unknown0、TimeRequired、Unknown1。樣本 參考→本機 #0 Fare 80→80。參考結構 legacy/r6/catalog/schema/ChocoboTaxi.json。
- ChocoboTaxiStand：本機 93 個主鍵、93 列（含子列）。參考列數 93；欄數 本機／參考 9/9；表頭 SHA-256 一致；9/9 個具索引欄位的型別與偏移吻合。欄位 PlaceName、TargetLocations[0]、TargetLocations[1]、TargetLocations[2]、TargetLocations[3]、TargetLocations[4]。樣本 參考→本機 #1179648 TargetLocations[0] 1→1。參考結構 legacy/r6/catalog/schema/ChocoboTaxiStand.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：夥伴等級、技能、已開放運輸站。先備為角色資格、目錄與領取紀錄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：招喚、到站、提前下車與計費。

## 大國防聯軍與軍票

價值 4/5，單人收藏、成長或生活需求。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為加入一個軍團，按條件晉階、添軍票與兌換。
本機程式線索：src/Reimagined.Runs/ClientInventory.cs:59、src/Reimagined.Runs/ItemCatalog.cs:26。名稱或共用元件命中只提供調查位置。
- GrandCompany：本機 4 個主鍵、4 列（含子列）。參考列數 4；欄數 本機／參考 10/10；表頭 SHA-256 一致；10/10 個具索引欄位的型別與偏移吻合。欄位 Name、Unknown0、Unknown1、Unknown2、Unknown3、Unknown4。參考結構 legacy/r6/catalog/schema/GrandCompany.json。
- GrandCompanyRank：本機 20 個主鍵、20 列（含子列）。參考列數 20；欄數 本機／參考 11/11；表頭 SHA-256 一致；11/11 個具索引欄位的型別與偏移吻合。欄位 MaxSeals、RequiredSeals、IconMaelstrom、IconSerpents、IconFlames、QuestMaelstrom。樣本 參考→本機 #1 MaxSeals 10000→10000；#1 RequiredSeals 2000→2000；#1 IconMaelstrom 83001→83001。參考結構 legacy/r6/catalog/schema/GrandCompanyRank.json。
- GCShop：本機 4 個主鍵、4 列（含子列）。參考列數 4；欄數 本機／參考 1/1；表頭 SHA-256 一致；1/1 個具索引欄位的型別與偏移吻合。欄位 GrandCompany。參考結構 legacy/r6/catalog/schema/GCShop.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：陣營、階級、軍票與資格。先備為角色資格、目錄與領取紀錄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：選團、階級限制、付款與解鎖。

## 危命任務

價值 4/5，單人收藏、成長或生活需求。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為開始場次、目標、貢獻與一次性結算；單人縮放需另驗。
在固定基準的規則、原版前端與測試中按 FateEvent 查找，未找到專用實作。
- Fate：本機 2051 個主鍵、2051 列（含子列）。參考列數 2051；欄數 本機／參考 111/111；表頭 SHA-256 一致；111/111 個具索引欄位的型別與偏移吻合。欄位 Name、Description、Objective、StatusText[0]、StatusText[1]、StatusText[2]。樣本 參考→本機 #0 ScreenImageAccept 33→33；#0 ScreenImageComplete 34→34；#0 ScreenImageFailed 35→35。參考結構 legacy/r6/catalog/schema/Fate.json。
- FateProgressUI：本機 18 個主鍵、18 列（含子列）。參考列數 18；欄數 本機／參考 6/6；表頭 SHA-256 一致；6/6 個具索引欄位的型別與偏移吻合。欄位 Location、ReqFatesToRank2、ReqFatesToRank3、ReqFatesToRank4、DisplayOrder、Unknown0。樣本 參考→本機 #0 Location 813→813；#0 ReqFatesToRank2 6→6；#0 ReqFatesToRank3 60→60。參考結構 legacy/r6/catalog/schema/FateProgressUI.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：可選保留參與與結果；場內進度需定持久策略。先備為角色資格、目錄與領取紀錄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：加入、離開、同步等級與結算。

## 釣魚

價值 4/5，單人收藏、成長或生活需求。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為先確認水域、魚餌與候選魚；沒有證據不設定咬鉤率。
在固定基準的規則、原版前端與測試中按 Fishing 查找，未找到專用實作。
- FishParameter：本機 2160 個主鍵、2160 列（含子列）。參考列數 2160；欄數 本機／參考 14/14；表頭 SHA-256 一致；14/14 個具索引欄位的型別與偏移吻合。欄位 Text、Unknown_70_1、Unknown_70_2、Unknown_70_3、AchievementCredit、Item。樣本 參考→本機 #1 Item 4776→4776；#1 GatheringItemLevel 4→4；#1 FishingSpot 36→36。參考結構 legacy/r6/catalog/schema/FishParameter.json。
- FishingSpot：本機 493 個主鍵、493 列（含子列）。參考列數 493；欄數 本機／參考 25/25；表頭 SHA-256 一致；25/25 個具索引欄位的型別與偏移吻合。欄位 BigFishOnReach、BigFishOnEnd、BigFishOnRefresh、Item[0]、Item[1]、Item[2]。樣本 參考→本機 #0 PlaceName 950→950。參考結構 legacy/r6/catalog/schema/FishingSpot.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：魚類圖鑑、餌、漁獲與魚種紀錄。先備為環境、魚餌及背包。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：天氣、時間、咬鉤與提竿。

## 幻化、染色與投影

價值 4/5，單人收藏、成長或生活需求。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為保留裝備外觀與顏色；套用後實物、外觀、染料各自更新。
本機程式線索：work/original-client-run/inventory_packets.py:117、work/original-client-run/test_inventory_packets.py:41。名稱或共用元件命中只提供調查位置。
- Stain：本機 129 個主鍵、129 列（含子列）。參考列數 129；欄數 本機／參考 7/7；表頭 SHA-256 一致；7/7 個具索引欄位的型別與偏移吻合。欄位 InlineName、Name、Color、Shade、SubOrder、IsMetallic。樣本 參考→本機 #0 Shade 2→2；#0 SubOrder 1→1。參考結構 legacy/r6/catalog/schema/Stain.json。
- MirageStoreSetItem：本機 528 個主鍵、528 列（含子列）。參考列數 528；欄數 本機／參考 11/11；表頭 SHA-256 一致；11/11 個具索引欄位的型別與偏移吻合。欄位 MainHand、OffHand、Head、Body、Hands、Legs。樣本 參考→本機 #0 Head 1→1。參考結構 legacy/r6/catalog/schema/MirageStoreSetItem.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。已量測共用載體 server_zone 416 ItemInfo；本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：裝備外觀與染色槽、投影櫃與套裝。先備為角色資格、目錄與領取紀錄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：限制不符、雙染槽與換區顯示。

## 理符

價值 4/5，單人收藏、成長或生活需求。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為接取、額度、目標、交回，按唯一任務場次發獎。
本機程式線索：work/original-client-run/event_flow.py:61、work/original-client-run/event_packets.py:14。名稱或共用元件命中只提供調查位置。
- Leve：本機 1808 個主鍵、1808 列（含子列）。參考列數 1808；欄數 本機／參考 31/31；表頭 SHA-256 一致；31/31 個具索引欄位的型別與偏移吻合。欄位 Name、Description、ExpFactor、ExpReward、GilReward、LeveRewardItem。樣本 參考→本機 #0 PlaceNameStartZone 1→1；#0 IconCityState 20011→20011；#0 BGM 14→14。參考結構 legacy/r6/catalog/schema/Leve.json。
- BattleLeve：本機 229 個主鍵、229 列（含子列）。參考列數 229；欄數 本機／參考 183/183；表頭 SHA-256 一致；183/183 個具索引欄位的型別與偏移吻合。欄位 Time[0]、Time[1]、Time[2]、Time[3]、Time[4]、Time[5]。樣本 參考→本機 #65537 LeveData[0].BNpcName 1→1；#65537 LeveData[0].ToDoNumberInvolved 2→2；#65537 LeveData[0].ToDoParam[2] 2→2。參考結構 legacy/r6/catalog/schema/BattleLeve.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：進行中理符、額度及累計時間。先備為角色資格、目錄與領取紀錄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：取消、時間重置、交回與領獎。

## 掉落與寶箱

價值 4/5，單人收藏、成長或生活需求。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為有來源的掉落放入寶箱，領取時先確認背包；單人不用投骰。
本機程式線索：src/Reimagined.OriginalFront/DutyHost.cs:10、src/Reimagined.OriginalFront/InventoryHost.cs:87、src/Reimagined.OriginalFront/Program.cs:185、src/Reimagined.Runs/ClientDuties.cs:9。名稱或共用元件命中只提供調查位置。
- Treasure：本機 1909 個主鍵、1909 列（含子列）。參考列數 1909；欄數 本機／參考 12/12；表頭 SHA-256 一致；12/12 個具索引欄位的型別與偏移吻合。欄位 Unknown0、Unknown1、Unknown2、Unknown3、Unknown4、Unknown5。樣本 參考→本機 #1 SGB 1598→1598。參考結構 legacy/r6/catalog/schema/Treasure.json。
- ItemUICategory：本機 113 個主鍵、113 列（含子列）。參考列數 113；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Name、Icon、OrderMinor、OrderMajor。樣本 參考→本機 #1 Icon 60101→60101；#1 OrderMinor 6→6；#1 OrderMajor 1→1。參考結構 legacy/r6/catalog/schema/ItemUICategory.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。已量測共用載體 server_zone 416 ItemInfo；本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：寶箱身分、已領清單與背包。先備為遭遇結算、物品欄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：生成、稀有物品限制與滿包重試。

## 金蝶・仙人微彩

價值 4/5，單人可重複遊玩，需獨立場次狀態。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為記錄刮格、選線與當日次數，防重複領獎。
在固定基準的規則、原版前端與測試中按 Lottery 查找，未找到專用實作。
- GoldSaucerContent：本機 87 個主鍵、87 列（含子列）。參考列數 87；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Unknown0、ContentFinderCondition、Unknown2、TimeLimit。樣本 參考→本機 #0 TimeLimit 10→10。參考結構 legacy/r6/catalog/schema/GoldSaucerContent.json。
- LotteryExchangeShop：本機 13 個主鍵、13 列（含子列）。參考列數 13；欄數 本機／參考 134/134；表頭 SHA-256 一致；134/134 個具索引欄位的型別與偏移吻合。欄位 Name、LotteryExchangeParams[0].AmountAccepted、LotteryExchangeParams[0].ItemAccepted、LotteryExchangeParams[0].Unknown0、LotteryExchangeParams[0].Unknown1、LotteryExchangeParams[1].AmountAccepted。樣本 參考→本機 #3407874 LotteryExchangeParams[0].AmountAccepted 1→1；#3407874 LotteryExchangeParams[0].ItemAccepted 17341→17341；#3407874 LotteryExchangeParams[1].AmountAccepted 40→40。參考結構 legacy/r6/catalog/schema/LotteryExchangeShop.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。LotteryExchangeShop 是兌換資料；彩券獎金及分布另待證。
狀態與相依：號碼、期間、選線、已領取獎勵。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：購票限制、刮格、選線與兌獎時段。

## 雇員與探險

價值 4/5，單人收藏、成長或生活需求。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為設定單人雇員、存取物品並安排探險與一次性領取。
本機程式線索：work/original-client-run/chara_lobby.py:35、work/original-client-run/event_packets.py:46、work/original-client-run/lobby_b.py:104、work/original-client-run/test_lobby_b.py:110。名稱或共用元件命中只提供調查位置。
- RetainerTask：本機 1104 個主鍵、1104 列（含子列）。參考列數 1104；欄數 本機／參考 14/14；表頭 SHA-256 一致；14/14 個具索引欄位的型別與偏移吻合。欄位 Experience、Unknown0、RetainerTaskParameter、VentureCost、MaxTimemin、RequiredItemLevel。樣本 參考→本機 #0 RetainerTaskParameter 1→1；#0 VentureCost 1→1；#0 RetainerLevel 1→1。參考結構 legacy/r6/catalog/schema/RetainerTask.json。
- RetainerTaskNormal：本機 972 個主鍵、972 列（含子列）。參考列數 972；欄數 本機／參考 8/8；表頭 SHA-256 一致；8/8 個具索引欄位的型別與偏移吻合。欄位 Item、GatheringLog、FishingLog、Quantity[0]、Quantity[1]、Quantity[2]。樣本 參考→本機 #1 Item 5291→5291；#1 Quantity[0] 5→5；#1 Quantity[1] 7→7。參考結構 legacy/r6/catalog/schema/RetainerTaskNormal.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：雇員、儲物、探險起迄與領取狀態。先備為角色資格、目錄與領取紀錄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：雇員出現、容量、時間與回收。

## 表情與姿勢

價值 3/5，單人收藏、成長或生活需求。離線 4/5，已有可校核的目錄、規則或純狀態機。最低驗收為判定擁有與目標，播放並在允許任務才計數。
本機程式線索：work/original-client-run/bridge_front.py:1845、work/original-client-run/test_e19_front.py:59。名稱或共用元件命中只提供調查位置。
- Emote：本機 321 個主鍵、321 列（含子列）。參考列數 321；欄數 本機／參考 25/25；表頭 SHA-256 一致；25/25 個具索引欄位的型別與偏移吻合。欄位 Name、UnlockLink、TextCommand、ActionTimeline[0]、ActionTimeline[1]、ActionTimeline[2]。樣本 參考→本機 #1 TextCommand 402→402；#1 ActionTimeline[0] 689→689；#1 ActionTimeline[2] 674→674。參考結構 legacy/r6/catalog/schema/Emote.json。
- EmoteCategory：本機 5 個主鍵、5 列（含子列）。參考列數 5；欄數 本機／參考 1/1；表頭 SHA-256 一致；1/1 個具索引欄位的型別與偏移吻合。欄位 Name。參考結構 legacy/r6/catalog/schema/EmoteCategory.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。已量測共用載體 server_zone 791 ActorControlTarget；本系統的專用請求、回覆時序與欄位仍 OPEN。現有動作回送已有測試，帶 NPC 目標的任務計分仍 OPEN。
狀態與相依：解鎖、常用及持續姿勢。先備為角色目標、任務狀態。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：目標身分、無目標、循環與取消。

## 圖鑑、樂譜與收藏

價值 3/5，單人收藏、成長或生活需求。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為確認取得來源、解鎖圖鑑條目與重複獲得政策。
本機程式線索：src/Reimagined.OriginalFront/StoreHost.cs:42、src/Reimagined.Runs/ClientStore.cs:10、src/Reimagined.Runs/RunService.Store.cs:34、tests/Reimagined.Store.Checks/Program.cs:63。名稱或共用元件命中只提供調查位置。
- Orchestrion：本機 789 個主鍵、789 列（含子列）。參考列數 789；欄數 本機／參考 2/2；表頭 SHA-256 一致；2/2 個具索引欄位的型別與偏移吻合。欄位 Name、Description。參考結構 legacy/r6/catalog/schema/Orchestrion.json。
- Adventure：本機 340 個主鍵、340 列（含子列）。參考列數 340；欄數 本機／參考 14/14；表頭 SHA-256 一致；14/14 個具索引欄位的型別與偏移吻合。欄位 Name、Impression、Description、Level、MinLevel、PlaceName。樣本 參考→本機 #2162688 Level 4876856→4876856；#2162688 PlaceName 27→27；#2162688 IconList 81501→81501。參考結構 legacy/r6/catalog/schema/Adventure.json。
- McGuffin：本機 9 個主鍵、9 列（含子列）。參考列數 9；欄數 本機／參考 1/1；表頭 SHA-256 一致；1/1 個具索引欄位的型別與偏移吻合。欄位 UIData。樣本 參考→本機 #1 UIData 1→1。參考結構 legacy/r6/catalog/schema/McGuffin.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：樂譜、探險與其他收藏 ID。先備為角色資格、目錄與領取紀錄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：圖鑑更新、獎勵與資料持久化。

## 金蝶・仙人仙彩

價值 3/5，單人可重複遊玩，需獨立場次狀態。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為登記四位彩券、按週比對中獎尾數並一次兌獎。
在固定基準的規則、原版前端與測試中按 JumboCactpot 查找，未找到專用實作。
- GoldSaucerTextData：本機 191 個主鍵、191 列（含子列）。參考列數 191；欄數 本機／參考 1/1；表頭 SHA-256 一致；1/1 個具索引欄位的型別與偏移吻合。欄位 Text。參考結構 legacy/r6/catalog/schema/GoldSaucerTextData.json。
- GoldSaucerContent：本機 87 個主鍵、87 列（含子列）。參考列數 87；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Unknown0、ContentFinderCondition、Unknown2、TimeLimit。樣本 參考→本機 #0 TimeLimit 10→10。參考結構 legacy/r6/catalog/schema/GoldSaucerContent.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：週次、票號、已領取狀態。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：跨週開獎及兌獎時段。

## 尋寶與寶圖

價值 3/5，單人收藏、成長或生活需求。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為解圖、挖掘、遭遇與寶箱一次性領取；傳送門待測。
在固定基準的規則、原版前端與測試中按 TreasureHunt 查找，未找到專用實作。
- TreasureHuntRank：本機 31 個主鍵、31 列（含子列）。參考列數 31；欄數 本機／參考 9/9；表頭 SHA-256 一致；9/9 個具索引欄位的型別與偏移吻合。欄位 Icon、ItemName、KeyItemName、InstanceMap、Unknown0、Unknown1。樣本 參考→本機 #0 Icon 60356→60356；#0 ItemName 6688→6688；#0 KeyItemName 2001087→2001087。參考結構 legacy/r6/catalog/schema/TreasureHuntRank.json。
- TreasureSpot：本機 31 個主鍵、1142 列（含子列）。參考列數 1142；欄數 本機／參考 3/3；表頭 SHA-256 一致；3/3 個具索引欄位的型別與偏移吻合。欄位 MapOffsetX、MapOffsetY、Location。參考結構 legacy/r6/catalog/schema/TreasureSpot.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：當前地圖、挖掘位置及寶箱領取。先備為角色資格、目錄與領取紀錄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：開寶箱觸發、取消與重試。

## 友好部族

價值 3/5，單人收藏、成長或生活需求。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為接受日常、累積友好等級，依階級開放交易。
在固定基準的規則、原版前端與測試中按 BeastTribe 查找，未找到專用實作。
- BeastTribe：本機 21 個主鍵、21 列（含子列）。參考列數 21；欄數 本機／參考 20/20；表頭 SHA-256 一致；20/20 個具索引欄位的型別與偏移吻合。欄位 Name、Plural、NameRelation、Adjective、PossessivePronoun、StartsWithVowel。樣本 參考→本機 #1 IconReputation 61901→61901；#1 Icon 65016→65016；#1 Level 4496854→4496854。參考結構 legacy/r6/catalog/schema/BeastTribe.json。
- BeastReputationRank：本機 9 個主鍵、9 列（含子列）。參考列數 9；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Name、AlliedNames、Color、RequiredReputation。樣本 參考→本機 #1 Color 56→56；#1 RequiredReputation 150→150。參考結構 legacy/r6/catalog/schema/BeastReputationRank.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：聲望、期間配額、任務與獎勵。先備為角色資格、目錄與領取紀錄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：跨日、升階、商品解鎖。

## 金蝶・機台

價值 3/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為選機台、開始、判定及發獎，每場只能結算一次。
在固定基準的規則、原版前端與測試中按 ArcadeMachine 查找，未找到專用實作。
- GoldSaucerArcadeMachine：本機 7 個主鍵、7 列（含子列）。參考列數 7；欄數 本機／參考 43/43；表頭 SHA-256 一致；43/43 個具索引欄位的型別與偏移吻合。欄位 Unknown0、Poor、Unknown1、Unknown2、Unknown3、Unknown4。樣本 參考→本機 #2359297 Poor 121502→121502；#2359297 Good 121501→121501；#2359297 Great 121501→121501。參考結構 legacy/r6/catalog/schema/GoldSaucerArcadeMachine.json。
- GoldSaucerContent：本機 87 個主鍵、87 列（含子列）。參考列數 87；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Unknown0、ContentFinderCondition、Unknown2、TimeLimit。樣本 參考→本機 #0 TimeLimit 10→10。參考結構 legacy/r6/catalog/schema/GoldSaucerContent.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：入場費、分數與獎勵。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：每個機台的時間窗及取消退費。

## 青魔法

價值 3/5，單人收藏、成長或生活需求。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為從有證據的敵方行動學習並設為常用；機率不明時保留。
在固定基準的規則、原版前端與測試中按 BlueMage 查找，未找到專用實作。
- AozAction：本機 125 個主鍵、125 列（含子列）。參考列數 125；欄數 本機／參考 2/2；表頭 SHA-256 一致；2/2 個具索引欄位的型別與偏移吻合。欄位 Action、Rank。樣本 參考→本機 #1 Action 11383→11383；#1 Rank 4→4。參考結構 legacy/r6/catalog/schema/AozAction.json。
- AozActionTransient：本機 125 個主鍵、125 列（含子列）。參考列數 125；欄數 本機／參考 20/20；表頭 SHA-256 一致；20/20 個具索引欄位的型別與偏移吻合。欄位 Stats、Description、Icon、RequiredForQuest、PreviousQuest、Location。樣本 參考→本機 #1 Icon 72201→72201；#1 Location 81→81；#1 Number 25→25。參考結構 legacy/r6/catalog/schema/AozActionTransient.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：已學咒文、啟用咒文及常用組。先備為角色資格、目錄與領取紀錄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：學習條件、擊殺歸屬與設置技能。

## 金蝶・定時活動

價值 3/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為依場次倒數報名，保存目標及一次性結果。
在固定基準的規則、原版前端與測試中按 GFATE 查找，未找到專用實作。
- GFATE：本機 96 個主鍵、96 列（含子列）。參考列數 96；欄數 本機／參考 87/87；表頭 SHA-256 一致；87/87 個具索引欄位的型別與偏移吻合。欄位 GFATEParams[0].LGBPopRange、GFATEParams[0].Icon、GFATEParams[0].Unknown0、GFATEParams[0].Unknown1、GFATEParams[0].Unknown2、GFATEParams[1].LGBPopRange。樣本 參考→本機 #1 GFATEParams[0].LGBPopRange 4982056→4982056；#1 GFATEParams[0].Icon 71311→71311；#1 GFATEParams[1].LGBPopRange 4982056→4982056。參考結構 legacy/r6/catalog/schema/GFATE.json。
- GFateType：本機 9 個主鍵、9 列（含子列）。參考列數 9；欄數 本機／參考 1/1；表頭 SHA-256 一致；1/1 個具索引欄位的型別與偏移吻合。欄位 Unknown0。參考結構 legacy/r6/catalog/schema/GFateType.json。
- GFateDance：本機 11 個主鍵、11 列（含子列）。參考列數 11；欄數 本機／參考 2/2；表頭 SHA-256 一致；2/2 個具索引欄位的型別與偏移吻合。欄位 Unknown0、Unknown1。參考結構 legacy/r6/catalog/schema/GFateDance.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：金蝶幣及已領場次。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：報名窗、同步操作與中途離開。

## 狩獵與通緝

價值 3/5，單人收藏、成長或生活需求。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為接取討伐單、辨認目標、累計並交回。
在固定基準的規則、原版前端與測試中按 MobHunt 查找，未找到專用實作。
- MobHuntReward：本機 24 個主鍵、24 列（含子列）。參考列數 24；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 ExpReward、GilReward、CurrencyReward、Expansion。樣本 參考→本機 #1 GilReward 1000→1000；#1 CurrencyReward 8→8；#1 Expansion 1→1。參考結構 legacy/r6/catalog/schema/MobHuntReward.json。
- MobHuntTarget：本機 811 個主鍵、811 列（含子列）。參考列數 811；欄數 本機／參考 5/5；表頭 SHA-256 一致；5/5 個具索引欄位的型別與偏移吻合。欄位 Icon、Name、FATE、TerritoryType、PlaceName。樣本 參考→本機 #1 Icon 84001→84001；#1 Name 785→785；#1 TerritoryType 53→53。參考結構 legacy/r6/catalog/schema/MobHuntTarget.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：週間討伐單、計數與貨幣。先備為角色資格、目錄與領取紀錄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：換日／換週、命中與領取。

## 金蝶・陸行鳥競賽

價值 3/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為保存坐騎、報名、路線與名次；NPC 競爭者與碰撞待驗。
在固定基準的規則、原版前端與測試中按 ChocoboRace 查找，未找到專用實作。
- ChocoboRace：本機 61 個主鍵、61 列（含子列）。參考列數 61；欄數 本機／參考 2/2；表頭 SHA-256 一致；2/2 個具索引欄位的型別與偏移吻合。欄位 ChocoboRaceRank、ChocoboRaceTerritory。樣本 參考→本機 #1 ChocoboRaceRank 1→1；#1 ChocoboRaceTerritory 1→1。參考結構 legacy/r6/catalog/schema/ChocoboRace.json。
- ChocoboRaceAbility：本機 71 個主鍵、71 列（含子列）。參考列數 71；欄數 本機／參考 5/5；表頭 SHA-256 一致；5/5 個具索引欄位的型別與偏移吻合。欄位 Name、Description、Icon、Value、ChocoboRaceAbilityType。樣本 參考→本機 #1 Icon 70001→70001；#1 Value 1→1。參考結構 legacy/r6/catalog/schema/ChocoboRaceAbility.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：賽鳥、能力、能力道具與歷史名次。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：開跑、加速、技能、賽段及名次。

## 金蝶・萌寵之王

價值 3/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為選寵物、部署、目標與勝負；NPC 場次優先。
在固定基準的規則、原版前端與測試中按 Verminion 查找，未找到專用實作。
- MinionRules：本機 14 個主鍵、14 列（含子列）。參考列數 14；欄數 本機／參考 2/2；表頭 SHA-256 一致；2/2 個具索引欄位的型別與偏移吻合。欄位 Rule、Description。參考結構 legacy/r6/catalog/schema/MinionRules.json。
- MinionStage：本機 34 個主鍵、34 列（含子列）。參考列數 34；欄數 本機／參考 3/3；表頭 SHA-256 一致；3/3 個具索引欄位的型別與偏移吻合。欄位 Unknown0、Unknown1、Unknown2。參考結構 legacy/r6/catalog/schema/MinionStage.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：寵物、編隊、通關紀錄。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：場景載入、移動、攻擊及結算。

## 金蝶・時尚品鑑

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為按週載入主題、記錄每週已試次數與領獎。
在固定基準的規則、原版前端與測試中按 FashionCheck 查找，未找到專用實作。
- FashionCheckWeeklyTheme：本機 495 個主鍵、495 列（含子列）。參考列數 495；欄數 本機／參考 1/1；表頭 SHA-256 一致；1/1 個具索引欄位的型別與偏移吻合。欄位 Name。參考結構 legacy/r6/catalog/schema/FashionCheckWeeklyTheme.json。
- FashionCheckThemeCategory：本機 260 個主鍵、260 列（含子列）。參考列數 260；欄數 本機／參考 1/1；表頭 SHA-256 一致；1/1 個具索引欄位的型別與偏移吻合。欄位 Name。參考結構 legacy/r6/catalog/schema/FashionCheckThemeCategory.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：期間、穿著快照、得分與獎勵。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：主題顯示、配裝、評分與兌獎。

## 理髮、改名與自訂 NPC 對話

價值 2/5，單人收藏、成長或生活需求。離線 3/5，能核對資料，但結算流程需觀察。最低驗收為依 NPC 功能選項打開服務並確認，理髮與改名分別驗收。
本機程式線索：src/Reimagined.Server/TownPresence.cs:62、work/original-client-run/event_flow.py:61、work/original-client-run/event_packets.py:15、work/original-client-run/store_flow.py:83。名稱或共用元件命中只提供調查位置。
- CustomTalk：本機 959 個主鍵、959 列（含子列）。參考列數 959；欄數 本機／參考 79/79；表頭 SHA-256 一致；79/79 個具索引欄位的型別與偏移吻合。欄位 Script[0].ScriptInstruction、Script[0].ScriptArg、Script[1].ScriptInstruction、Script[1].ScriptArg、Script[2].ScriptInstruction、Script[2].ScriptArg。樣本 參考→本機 #720898 Script[0].ScriptArg 22→22；#720898 Script[1].ScriptArg 3902→3902；#720898 Script[2].ScriptArg 3903→3903。參考結構 legacy/r6/catalog/schema/CustomTalk.json。
- CharaMakeType：本機 32 個主鍵、32 列（含子列）。參考列數 32；欄數 本機／參考 3368/3368；表頭 SHA-256 一致；3368/3368 個具索引欄位的型別與偏移吻合。欄位 CharaMakeStruct[0].Menu、CharaMakeStruct[0].SubMenuMask、CharaMakeStruct[0].Customize、CharaMakeStruct[0].SubMenuParam[0]、CharaMakeStruct[0].SubMenuParam[1]、CharaMakeStruct[0].SubMenuParam[2]。樣本 參考→本機 #0 CharaMakeStruct[0].Menu 201→201；#0 CharaMakeStruct[0].Customize 3→3；#0 CharaMakeStruct[0].SubMenuParam[0] 265→265。參考結構 legacy/r6/catalog/schema/CharaMakeType.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。已量測共用載體 server_zone 502 EventPlay、server_zone 721 EventStart；本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：外觀選項、名稱、費用與操作紀錄。先備為角色資格、目錄與領取紀錄。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：預覽、取消及成功後角色資料。

## 金蝶・空軍裝甲駕駛員

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為沿既定路線射擊靶標、計算連擊與最終得分。
在固定基準的規則、原版前端與測試中按 GFateRideShooting 查找，未找到專用實作。
- GFateRideShooting：本機 4 個主鍵、4 列（含子列）。參考列數 4；欄數 本機／參考 1/1；表頭 SHA-256 一致；1/1 個具索引欄位的型別與偏移吻合。欄位 ContentEntry。樣本 參考→本機 #1 ContentEntry 2883639→2883639。參考結構 legacy/r6/catalog/schema/GFateRideShooting.json。
- ContentFinderCondition：本機 1066 個主鍵、1066 列（含子列）。參考列數 1066；欄數 本機／參考 98/98；表頭 SHA-256 一致；98/98 個具索引欄位的型別與偏移吻合。欄位 Name、NameShort、LevelingRoulette、HighLevelRoulette、MSQRoulette、GuildHestRoulette。樣本 參考→本機 #0 AcceptClassJobCategory 108→108。參考結構 legacy/r6/catalog/schema/ContentFinderCondition.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：場次、命中與連擊。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：CFC640 的車速、靶標、命中。

## 金蝶・怪物投籃

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為記錄投籃目標與蓄力，命中及連勝獎金待驗。
在固定基準的規則、原版前端與測試中按 MonsterToss 查找，未找到專用實作。
- GoldSaucerArcadeMachine：本機 7 個主鍵、7 列（含子列）。參考列數 7；欄數 本機／參考 43/43；表頭 SHA-256 一致；43/43 個具索引欄位的型別與偏移吻合。欄位 Unknown0、Poor、Unknown1、Unknown2、Unknown3、Unknown4。樣本 參考→本機 #2359297 Poor 121502→121502；#2359297 Good 121501→121501；#2359297 Great 121501→121501。參考結構 legacy/r6/catalog/schema/GoldSaucerArcadeMachine.json。
- GoldSaucerContent：本機 87 個主鍵、87 列（含子列）。參考列數 87；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Unknown0、ContentFinderCondition、Unknown2、TimeLimit。樣本 參考→本機 #0 TimeLimit 10→10。參考結構 legacy/r6/catalog/schema/GoldSaucerContent.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：場次、連勝數與獎勵。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：蓄力、命中與連勝。

## 金蝶・孤樹無援

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為取得判定區間並在時限內操作。
在固定基準的規則、原版前端與測試中按 OutOnALimb 查找，未找到專用實作。
- GoldSaucerArcadeMachine：本機 7 個主鍵、7 列（含子列）。參考列數 7；欄數 本機／參考 43/43；表頭 SHA-256 一致；43/43 個具索引欄位的型別與偏移吻合。欄位 Unknown0、Poor、Unknown1、Unknown2、Unknown3、Unknown4。樣本 參考→本機 #2359297 Poor 121502→121502；#2359297 Good 121501→121501；#2359297 Great 121501→121501。參考結構 legacy/r6/catalog/schema/GoldSaucerArcadeMachine.json。
- GoldSaucerContent：本機 87 個主鍵、87 列（含子列）。參考列數 87；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Unknown0、ContentFinderCondition、Unknown2、TimeLimit。樣本 參考→本機 #0 TimeLimit 10→10。參考結構 legacy/r6/catalog/schema/GoldSaucerContent.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：場次、剩餘時限與得分。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：操作範圍與時間。

## 金蝶・從天而降的送貨人

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為運送指定物至交付點並驗收。
在固定基準的規則、原版前端與測試中按 GoldSaucerCourier 查找，未找到專用實作。
- GFATE：本機 96 個主鍵、96 列（含子列）。參考列數 96；欄數 本機／參考 87/87；表頭 SHA-256 一致；87/87 個具索引欄位的型別與偏移吻合。欄位 GFATEParams[0].LGBPopRange、GFATEParams[0].Icon、GFATEParams[0].Unknown0、GFATEParams[0].Unknown1、GFATEParams[0].Unknown2、GFATEParams[1].LGBPopRange。樣本 參考→本機 #1 GFATEParams[0].LGBPopRange 4982056→4982056；#1 GFATEParams[0].Icon 71311→71311；#1 GFATEParams[1].LGBPopRange 4982056→4982056。參考結構 legacy/r6/catalog/schema/GFATE.json。
- GoldSaucerTalk：本機 511 個主鍵、511 列（含子列）。參考列數 511；欄數 本機／參考 28/28；表頭 SHA-256 一致；28/28 個具索引欄位的型別與偏移吻合。欄位 Message、ChoicesText[0]、ChoicesText[1]、ChoicesText[2]、ChoicesText[3]、ChoicesText[4]。樣本 參考→本機 #16 ActionTimeline 764→764。參考結構 legacy/r6/catalog/schema/GoldSaucerTalk.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：場次、物件與交付。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：取得、掉落及失敗後重試。

## 金蝶・舞蹈大師的特訓

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為記錄該輪動作順序，核對角色輸入。
在固定基準的規則、原版前端與測試中按 GFateDance 查找，未找到專用實作。
- GFateDance：本機 11 個主鍵、11 列（含子列）。參考列數 11；欄數 本機／參考 2/2；表頭 SHA-256 一致；2/2 個具索引欄位的型別與偏移吻合。欄位 Unknown0、Unknown1。參考結構 legacy/r6/catalog/schema/GFateDance.json。
- GoldSaucerTalk：本機 511 個主鍵、511 列（含子列）。參考列數 511；欄數 本機／參考 28/28；表頭 SHA-256 一致；28/28 個具索引欄位的型別與偏移吻合。欄位 Message、ChoicesText[0]、ChoicesText[1]、ChoicesText[2]、ChoicesText[3]、ChoicesText[4]。樣本 參考→本機 #16 ActionTimeline 764→764。參考結構 legacy/r6/catalog/schema/GoldSaucerTalk.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：場次、答對輪數、獎勵。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：動作序列與時限。

## 金蝶・重擊伽美什

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為計時停指針、分數及一次性發獎。
在固定基準的規則、原版前端與測試中按 GilgameshMachine 查找，未找到專用實作。
- GoldSaucerArcadeMachine：本機 7 個主鍵、7 列（含子列）。參考列數 7；欄數 本機／參考 43/43；表頭 SHA-256 一致；43/43 個具索引欄位的型別與偏移吻合。欄位 Unknown0、Poor、Unknown1、Unknown2、Unknown3、Unknown4。樣本 參考→本機 #2359297 Poor 121502→121502；#2359297 Good 121501→121501；#2359297 Great 121501→121501。參考結構 legacy/r6/catalog/schema/GoldSaucerArcadeMachine.json。
- GoldSaucerContent：本機 87 個主鍵、87 列（含子列）。參考列數 87；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Unknown0、ContentFinderCondition、Unknown2、TimeLimit。樣本 參考→本機 #0 TimeLimit 10→10。參考結構 legacy/r6/catalog/schema/GoldSaucerContent.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：場次、指針落點及獎勵。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：停止時刻與得分。

## 金蝶・登高跳跳樂

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為載入指定路線與收藏品，抵達終點後結算。
在固定基準的規則、原版前端與測試中按 GFateClimbing 查找，未找到專用實作。
- GFateClimbing：本機 15 個主鍵、15 列（含子列）。參考列數 15；欄數 本機／參考 2/2；表頭 SHA-256 一致；2/2 個具索引欄位的型別與偏移吻合。欄位 Unknown0、Unknown1。參考結構 legacy/r6/catalog/schema/GFateClimbing.json。
- ContentFinderCondition：本機 1066 個主鍵、1066 列（含子列）。參考列數 1066；欄數 本機／參考 98/98；表頭 SHA-256 一致；98/98 個具索引欄位的型別與偏移吻合。欄位 Name、NameShort、LevelingRoulette、HighLevelRoulette、MSQRoulette、GuildHestRoulette。樣本 參考→本機 #0 AcceptClassJobCategory 108→108。參考結構 legacy/r6/catalog/schema/ContentFinderCondition.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：參與場次、收藏與完賽。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：CFC600 入場、跳躍及終點。

## 金蝶・多瑪方城戰

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為可對三個 NPC 進行一局並保存結算，規則與 AI 須有來源。
在固定基準的規則、原版前端與測試中按 Mahjong 查找，未找到專用實作。
- GoldSaucerContent：本機 87 個主鍵、87 列（含子列）。參考列數 87；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Unknown0、ContentFinderCondition、Unknown2、TimeLimit。樣本 參考→本機 #0 TimeLimit 10→10。參考結構 legacy/r6/catalog/schema/GoldSaucerContent.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。GoldSaucerContent 可供查內容入口，沒有對局規則。
狀態與相依：場次、座位、點數與局況。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：選座、摸打牌、和牌、NPC 回合。

## 郵件

價值 2/5，單人收藏、成長或生活需求。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為單人收件、已讀、領附件；收件人與附件共用交易規則。
在固定基準的規則、原版前端與測試中按 MoogleLetter 查找，未找到專用實作。
- DeliveryQuest：本機 25 個主鍵、25 列（含子列）。參考列數 25；欄數 本機／參考 1/1；表頭 SHA-256 一致；1/1 個具索引欄位的型別與偏移吻合。欄位 Quest。樣本 參考→本機 #0 Quest 67017→67017。參考結構 legacy/r6/catalog/schema/DeliveryQuest.json。
- ItemUICategory：本機 113 個主鍵、113 列（含子列）。參考列數 113；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Name、Icon、OrderMinor、OrderMajor。樣本 參考→本機 #1 Icon 60101→60101；#1 OrderMinor 6→6；#1 OrderMajor 1→1。參考結構 legacy/r6/catalog/schema/ItemUICategory.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。DeliveryQuest 是配送任務資料，不能據此建立郵件格式。
狀態與相依：信件、附件、讀取與領取狀態。先備為物品託管、角色識別。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 1–3 檔、前端 1–3 檔。
實機需觀察：郵差 UI、附件已領、滿包後重試。

## 市場與交易

價值 2/5，單人收藏、成長或生活需求。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為單人可檢查物品、上架撤回；無其他玩家的成交須另訂設計。
在固定基準的規則、原版前端與測試中按 MarketBoard 查找，未找到專用實作。
- ItemSearchCategory：本機 101 個主鍵、101 列（含子列）。參考列數 101；欄數 本機／參考 6/6；表頭 SHA-256 一致；6/6 個具索引欄位的型別與偏移吻合。欄位 Name、Icon、Category、Order、ClassJob、Unknown0。樣本 參考→本機 #1 Icon 60102→60102。參考結構 legacy/r6/catalog/schema/ItemSearchCategory.json。
- ItemUICategory：本機 113 個主鍵、113 列（含子列）。參考列數 113；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Name、Icon、OrderMinor、OrderMajor。樣本 參考→本機 #1 Icon 60101→60101；#1 OrderMinor 6→6；#1 OrderMajor 1→1。參考結構 legacy/r6/catalog/schema/ItemUICategory.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。已量測共用載體 server_zone 416 ItemInfo；本系統的專用請求、回覆時序與欄位仍 OPEN。ItemSearchCategory 支持分類，掛單與撮合尚缺證據。
狀態與相依：掛單、託管物品、成交紀錄。先備為物品與金錢託管。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：搜尋、上架、撤回與稅金。

## 金蝶・礦脈探索

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為選擇深度、檢查結果及結算。
在固定基準的規則、原版前端與測試中按 FinerMiner 查找，未找到專用實作。
- GoldSaucerArcadeMachine：本機 7 個主鍵、7 列（含子列）。參考列數 7；欄數 本機／參考 43/43；表頭 SHA-256 一致；43/43 個具索引欄位的型別與偏移吻合。欄位 Unknown0、Poor、Unknown1、Unknown2、Unknown3、Unknown4。樣本 參考→本機 #2359297 Poor 121502→121502；#2359297 Good 121501→121501；#2359297 Great 121501→121501。參考結構 legacy/r6/catalog/schema/GoldSaucerArcadeMachine.json。
- GoldSaucerContent：本機 87 個主鍵、87 列（含子列）。參考列數 87；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Unknown0、ContentFinderCondition、Unknown2、TimeLimit。樣本 參考→本機 #0 TimeLimit 10→10。參考結構 legacy/r6/catalog/schema/GoldSaucerContent.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：深度、場次及獎勵。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：深度回報與重試。

## 金蝶・莫古抓球機

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為控制抓取位置、物件及結算。
在固定基準的規則、原版前端與測試中按 MooglePaw 查找，未找到專用實作。
- GoldSaucerArcadeMachine：本機 7 個主鍵、7 列（含子列）。參考列數 7；欄數 本機／參考 43/43；表頭 SHA-256 一致；43/43 個具索引欄位的型別與偏移吻合。欄位 Unknown0、Poor、Unknown1、Unknown2、Unknown3、Unknown4。樣本 參考→本機 #2359297 Poor 121502→121502；#2359297 Good 121501→121501；#2359297 Great 121501→121501。參考結構 legacy/r6/catalog/schema/GoldSaucerArcadeMachine.json。
- GoldSaucerContent：本機 87 個主鍵、87 列（含子列）。參考列數 87；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Unknown0、ContentFinderCondition、Unknown2、TimeLimit。樣本 參考→本機 #0 TimeLimit 10→10。參考結構 legacy/r6/catalog/schema/GoldSaucerContent.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：場次、所抓物與獎勵。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：橫縱軸操作與中獎。

## 金蝶・必中一閃快刀斬魔

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為記錄每輪站位，按已證範圍處理存活者。
在固定基準的規則、原版前端與測試中按 GFateRoulette 查找，未找到專用實作。
- GFateRoulette：本機 11 個主鍵、11 列（含子列）。參考列數 11；欄數 本機／參考 1/1；表頭 SHA-256 一致；1/1 個具索引欄位的型別與偏移吻合。欄位 Unknown0。參考結構 legacy/r6/catalog/schema/GFateRoulette.json。
- GFATE：本機 96 個主鍵、96 列（含子列）。參考列數 96；欄數 本機／參考 87/87；表頭 SHA-256 一致；87/87 個具索引欄位的型別與偏移吻合。欄位 GFATEParams[0].LGBPopRange、GFATEParams[0].Icon、GFATEParams[0].Unknown0、GFATEParams[0].Unknown1、GFATEParams[0].Unknown2、GFATEParams[1].LGBPopRange。樣本 參考→本機 #1 GFATEParams[0].LGBPopRange 4982056→4982056；#1 GFATEParams[0].Icon 71311→71311；#1 GFATEParams[1].LGBPopRange 4982056→4982056。參考結構 legacy/r6/catalog/schema/GFATE.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：場次、回合與結果。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：方向、範圍及退場。

## 金蝶・暴風倖存者

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為逐輪確認場地、擊退與出界。
在固定基準的規則、原版前端與測試中按 GoldSaucerSurvivor 查找，未找到專用實作。
- GFATE：本機 96 個主鍵、96 列（含子列）。參考列數 96；欄數 本機／參考 87/87；表頭 SHA-256 一致；87/87 個具索引欄位的型別與偏移吻合。欄位 GFATEParams[0].LGBPopRange、GFATEParams[0].Icon、GFATEParams[0].Unknown0、GFATEParams[0].Unknown1、GFATEParams[0].Unknown2、GFATEParams[1].LGBPopRange。樣本 參考→本機 #1 GFATEParams[0].LGBPopRange 4982056→4982056；#1 GFATEParams[0].Icon 71311→71311；#1 GFATEParams[1].LGBPopRange 4982056→4982056。參考結構 legacy/r6/catalog/schema/GFATE.json。
- GoldSaucerTalk：本機 511 個主鍵、511 列（含子列）。參考列數 511；欄數 本機／參考 28/28；表頭 SHA-256 一致；28/28 個具索引欄位的型別與偏移吻合。欄位 Message、ChoicesText[0]、ChoicesText[1]、ChoicesText[2]、ChoicesText[3]、ChoicesText[4]。樣本 參考→本機 #16 ActionTimeline 764→764。參考結構 legacy/r6/catalog/schema/GoldSaucerTalk.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：場次、存活及結果。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：攻擊範圍與出界時序。

## 金蝶・強襲水晶塔

價值 2/5，單人可重複遊玩，需獨立場次狀態。離線 2/5，輸入時機、互動或對手行為缺少本機實錄。最低驗收為接受擊打與回傳得分。
在固定基準的規則、原版前端與測試中按 CrystalTowerStriker 查找，未找到專用實作。
- GoldSaucerArcadeMachine：本機 7 個主鍵、7 列（含子列）。參考列數 7；欄數 本機／參考 43/43；表頭 SHA-256 一致；43/43 個具索引欄位的型別與偏移吻合。欄位 Unknown0、Poor、Unknown1、Unknown2、Unknown3、Unknown4。樣本 參考→本機 #2359297 Poor 121502→121502；#2359297 Good 121501→121501；#2359297 Great 121501→121501。參考結構 legacy/r6/catalog/schema/GoldSaucerArcadeMachine.json。
- GoldSaucerContent：本機 87 個主鍵、87 列（含子列）。參考列數 87；欄數 本機／參考 4/4；表頭 SHA-256 一致；4/4 個具索引欄位的型別與偏移吻合。欄位 Unknown0、ContentFinderCondition、Unknown2、TimeLimit。樣本 參考→本機 #0 TimeLimit 10→10。參考結構 legacy/r6/catalog/schema/GoldSaucerContent.json。

封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。本系統的專用請求、回覆時序與欄位仍 OPEN。
狀態與相依：場次、擊打位置及獎勵。先備為金蝶幣、場次與獎勵帳。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 3–6 檔、前端 2–4 檔。
實機需觀察：命中區與分數。
