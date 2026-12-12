# 台服實機批次

## 三城第一場

三份各自從合法起始職的新角色開始。一份清單只走一城。每項括號沿用下列開關組；記錄同一 build、兩端開關、任務階段及失敗步驟。若當前 build 缺該入口，記錄缺口並保留 OPEN。

- **開場**：OF_OPENING=1、OF_SCENES_NEW=1。
- **入門**：開場組及 OF_QUEST_INTRO=1。七個變體使用的實作讀此開關；規格原擬的 OF_QUEST_TRIAL_CAPS=attune 不能代替。
- **海都首任**：開場組及 OF_QUEST_TRIAL=65643。自然驗收不用 OF_SCENE_PROBE；另行試播只驗畫面。
- **離場對照**：入門組及 OF_OPENING_EXIT=1，用於專測 EventFinish 後到達點；正常基線和此變體分開記錄。首次交付維持 OF_QUEST_INTRO_TRADE_AID 關閉。

### 利姆薩・羅敏薩・斧術士

1. 【開場】登入後核對起始區 181 與原始職業 斧術士；看到角色可移動再接任務。
2. 【海都首任】向 利斯弗洛（1001028）接 65643「歡迎來到海洋之都」，記錄接受與手冊更新。
3. 【海都首任】在階段 1 找古雷海法爾 1002732，先拒絕搭乘再重談。記錄場景、回傳值與原階段。
4. 【海都首任】同意搭乘後觀察升降梯、場景 11 與巴德龍；記錄實際發動者。場景 5、13 的畫面相同，僅以畫面無法定序。
5. 【海都首任】向 巴德龍（1002697）回報。核對 65643 完成與下一個任務標記。
6. 【入門】向 巴德龍（1002697）接 65644。確認場景 0 接 1，完成前不應出現新城互動。
7. 【入門】等接取事件結束，從 181 進 128，確認有畫面、角色可操作、手冊為階段 1。異常時另以離場對照組重測。
8. 【入門】在區域 129 調和乙太之光 8（實例 3693860），記下 handler、UI8BL 與其他兩項。
9. 【入門】再次互動同一乙太之光，核對其他目標仍待完成。
10. 【入門】到 128 找 布拉烏托塔（1000926）。記下對話與 UI8AL 變動。
11. 【入門】到 129 找 斯沃茲佈雷特（1001217）。交付視窗先取消，核對 UI8BH 與任務物品狀態。
12. 【入門】再交物品 2000104，記錄場景 4 的回傳、物品與 UI8BH。若要用輔助才能繼續，該項保留 OPEN。
13. 【入門】三項完成後核對階段是否剛好進到 255；記錄 UI 三個目標與獎勵前狀態。
14. 【入門】在 128 找 巴德龍（1000972）回報，核對場景 7、任務完成及獎勵。
15. 【入門】核對第三站 65998 的任務標記；重談前任務不得再次發獎，記下接下一站前的狀態。

### 格里達尼亞・槍術士

1. 【開場】登入後核對起始區 183 與原始職業 槍術士；看到角色可移動再接任務。
2. 【開場】向 貝爾特南（1001148）接 65575「歡迎來到森林之都」，記錄接受與手冊更新。
3. 【開場】向 繆恩（1001140）回報。核對 65575 完成與下一個任務標記。
4. 【入門】向 繆恩（1001140）接 65621。確認場景 0 接 50，完成前不應出現新城互動。
5. 【入門】等接取事件結束，從 183 進 132，確認有畫面、角色可操作、手冊為階段 1。異常時另以離場對照組重測。
6. 【入門】在區域 132 調和乙太之光 2（實例 3693652），記下 handler、UI8AL 與其他兩項。
7. 【入門】再次互動同一乙太之光，核對其他目標仍待完成。
8. 【入門】到 133 找 吉莉安（1000251）。記下對話與 UI8BH 變動。
9. 【入門】到 133 找 帕瑟蒙特雷（1000768）。交付視窗先取消，核對 UI8BL 與任務物品狀態。
10. 【入門】再交物品 2000074，記錄場景 3 的回傳、物品與 UI8BL。若要用輔助才能繼續，該項保留 OPEN。
11. 【入門】三項完成後核對階段是否剛好進到 255；記錄 UI 三個目標與獎勵前狀態。
12. 【入門】在 132 找 繆恩（1000100）回報，核對場景 5、任務完成及獎勵。
13. 【入門】核對第三站 65564 的任務標記；重談前任務不得再次發獎，記下接下一站前的狀態。
14. 【入門】回報者 1000100 若不可見，記錄區域與實例清單。另行測試伺服器生成時再區分原生放置與重複 NPC。

### 烏爾達哈・劍術士

1. 【開場】登入後核對起始區 182 與原始職業 劍術士；看到角色可移動再接任務。
2. 【開場】向 維蒙德（1003987）接 66130「歡迎來到沙漠之都」，記錄接受與手冊更新。
3. 【開場】向 莫莫蒂（1003988）回報。核對 66130 完成與下一個任務標記。
4. 【入門】向 莫莫蒂（1003988）接 66104。確認場景 0 接 50，完成前不應出現新城互動。
5. 【入門】等接取事件結束，從 182 進 130，確認有畫面、角色可操作、手冊為階段 1。異常時另以離場對照組重測。
6. 【入門】在區域 130 調和乙太之光 9（實例 3885037），記下 handler、UI8BL 與其他兩項。
7. 【入門】再次互動同一乙太之光，核對其他目標仍待完成。
8. 【入門】到 131 找 露露茨（1002277）。記下對話與 UI8AL 變動。
9. 【入門】到 131 找 塞塞羅加（1003908）。交付視窗先取消，核對 UI8BH 與任務物品狀態。
10. 【入門】再交物品 2000386，記錄場景 4 的回傳、物品與 UI8BH。若要用輔助才能繼續，該項保留 OPEN。
11. 【入門】三項完成後核對階段是否剛好進到 255；記錄 UI 三個目標與獎勵前狀態。
12. 【入門】在 130 找 莫莫蒂（1001353）回報，核對場景 8、任務完成及獎勵。
13. 【入門】核對第三站 66131 的任務標記；重談前任務不得再次發獎，記下接下一站前的狀態。

任務及目標依據為本機 intro-tour.json、definitions-e25d.json 與 roadmap.json。海都首任與入門開關來自 Claude 工作副本的 quest_trial／intro_tour；正式驗收需確認使用同一版。
## 利姆薩後續的 20 個場景觀察

先用利姆薩線，以下為第一批可準備的 20 個互動。遇到未實裝前置即記錄阻點；試播結果與自然互動紀錄分開。

1. 利姆薩第 1 站，任務 65643 階段 1、目標 1002732、互動 1。核對場景 [5, 13] 與回傳後階段。
2. 利姆薩第 7 站，任務 66002 階段 3、目標 1002640、互動 9。核對場景 [24] 與回傳後階段。
3. 利姆薩第 7 站，任務 66002 階段 4、目標 2001279、互動 11。核對場景 [31, 32] 與回傳後階段。
4. 利姆薩第 7 站，任務 66002 階段 5、目標 1002630、互動 13。核對場景 [33] 與回傳後階段。
5. 利姆薩第 8 站，任務 66003 階段 1、目標 1002629、互動 1。核對場景 [1] 與回傳後階段。
6. 利姆薩第 8 站，任務 66003 階段 2、目標 2001237、互動 2。核對場景 [2, 3, 4] 與回傳後階段。
7. 利姆薩第 8 站，任務 66003 階段 2、目標 2001238、互動 3。核對場景 [2, 3, 4] 與回傳後階段。
8. 利姆薩第 8 站，任務 66003 階段 2、目標 2001239、互動 4。核對場景 [2, 3, 4] 與回傳後階段。
9. 利姆薩第 10 站，任務 66005 階段 1、目標 1002633、互動 1。核對場景 [2] 與回傳後階段。
10. 利姆薩第 10 站，任務 66005 階段 2、目標 1002645、互動 2。核對場景 [3] 與回傳後階段。
11. 利姆薩第 10 站，任務 66005 階段 3、目標 1002646、互動 8。核對場景 [13] 與回傳後階段。
12. 利姆薩第 13 站，任務 65939 階段 1、目標 1003246、互動 1。核對場景 [1] 與回傳後階段。
13. 利姆薩第 13 站，任務 65939 階段 2、目標 2001260、互動 2。核對場景 [2] 與回傳後階段。
14. 利姆薩第 13 站，任務 65939 階段 2、目標 2001260、互動 3。核對場景 [6] 與回傳後階段。
15. 利姆薩第 16 站，任務 65951 階段 1、目標 1002456、互動 1。核對場景 [1] 與回傳後階段。
16. 利姆薩第 17 站，任務 65949 階段 2、目標 1002240、互動 2。核對場景 [2] 與回傳後階段。
17. 利姆薩第 17 站，任務 65949 階段 3、目標 1002463、互動 3。核對場景 [3] 與回傳後階段。
18. 利姆薩第 20 站，任務 66080 階段 2、目標 1003283、互動 2。核對場景 [5] 與回傳後階段。
19. 利姆薩第 22 站，任務 66081 階段 1、目標 1001029、互動 1。核對場景 [5] 與回傳後階段。
20. 利姆薩第 23 站，任務 66082 階段 1、目標 1000972、互動 2。核對場景 [3] 與回傳後階段。

同一角色固定起始城及軍團，假設可轉職、可重試、所有必要前置可完成，三城互斥至少需 3 條角色路線，排程已構造 3 條。每條的任務、互動及軍團見 JSON。22 批只是選擇每批最多 20 個時的分段；實際登入場數取決於阻擋及中斷。

其餘批次與逐候選試播參數見 [440 項觀察排程](round2-open/sessions.json)。


三城站號是各城路線中的位置。每個任務只排一次；不同起始職業依實際分支選擇。OPEN 的工作先找證據，逐步接受、推進與回報都應由同一場次支持。

|站號／分類|任務與操作|通過條件與先查位置|
|---|---|---|
|格1|65575 歡迎來到森林之都，核對 seq 0 accept，目標 1001148|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65575、steps[].seq／type。|
|利1|65643 歡迎來到海洋之都，核對 seq 0 accept，目標 1001028。記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏1|66130 歡迎來到沙漠之都，核對 seq 0 accept，目標 1003987|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66130、steps[].seq／type。|
|格2|65621 冒險者入門，核對 seq 1 attune-aetheryte，目標 1000251、1000768。量測仍缺的完成事件，共鳴能力|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表。|
|利2|65644 冒險者入門，核對 seq 1 attune-aetheryte，目標 1001217、1000926。量測仍缺的完成事件，共鳴能力|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表。|
|利2|65645 冒險者入門，核對 seq 1 deliver-item，目標 1001217、1000895。量測仍缺的完成事件，缺欄位|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表。|
|格2|65659 冒險者入門，核對 seq 1 attune-aetheryte，目標 1000197、1000768。量測仍缺的完成事件，共鳴能力|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表。|
|格2|65660 冒險者入門，核對 seq 1 attune-aetheryte，目標 1000323、1000768。量測仍缺的完成事件，共鳴能力|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表。|
|烏2|66104 冒險者入門，核對 seq 1 attune-aetheryte，目標 1002277、1003908。量測仍缺的完成事件，共鳴能力|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表。|
|烏2|66105 冒險者入門，核對 seq 1 attune-aetheryte，目標 1001286、1003908。量測仍缺的完成事件，共鳴能力|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表。|
|烏2|66106 冒險者入門，核對 seq 1 attune-aetheryte，目標 1002279、1003908。量測仍缺的完成事件，共鳴能力|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表。|
|格3|65564 前往烤餅練兵所，核對 seq 0 accept，目標 1000100|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65564、steps[].seq／type。|
|利3|65998 前往盛夏農莊，核對 seq 0 accept，目標 1000972|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65998、steps[].seq／type。|
|烏3|66131 前往烏爾達哈調車庫，核對 seq 0 accept，目標 1001353|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66131、steps[].seq／type。|
|格4|65737 傭兵之道，核對 seq 0 accept，目標 1000421|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65737、steps[].seq／type。|
|利4|65999 猛者的風度，核對 seq 0 accept，目標 1002626|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65999、steps[].seq／type。|
|烏4|66207 美味的慰勞品，核對 seq 1 deliver-item，目標 1004599、1004600、1004601。記錄同場事件開始及實際場景號，優先互動 1、2、3|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|格5|65981 追蹤可疑者，核對 seq 1 interact-eobj，目標 2000953。核對入口提示、最後波次、勝敗及返場後階段 QB11；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 2|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|利5|66079 海詞石窟的潛伏者，核對 seq 1 interact-eobj，目標 2001582。核對入口提示、最後波次、勝敗及返場後階段 QB35；量讀條取消、成功與不同實例計數|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表。|
|烏5|66086 大霸王樹下，核對 seq 2 quest-battle。核對入口提示、最後波次、勝敗及返場後階段 QB37；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏6|65839 預約的禮品，核對 seq 1 deliver-item，目標 1001455|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65839、steps[].seq／type。|
|利6|66001 海盜登陸，核對 seq 0 accept，目標 1002626|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66001、steps[].seq／type。|
|格6|69390 沙蚤的卵袋，核對 seq 1 kill|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69390、steps[].seq／type。|
|格7|65711 尋找測量器材，核對 seq 1 interact-eobj，目標 2000141、2000147、2000148、2000149。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|利7|66002 倒賣的疑惑，核對 seq 1 use-emote，目標 2001279、1002640。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 9、11、13|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏7|69388 備戰，核對 seq 0 accept，目標 1001541|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69388、steps[].seq／type。|
|烏8|65843 礦石狂，核對 seq 1 kill，目標 2000268、2000268。核對自然生成、死亡及重進區行為；量測仍缺的完成事件，缺欄位|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；E25d stepsTyped、原生 Quest ToDo 與階段表。|
|利8|66003 芳香的陸上勇者，核對 seq 2 interact-eobj，目標 2001237、2001238、2001239。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、3、4|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|格8|69391 森林面對的威脅，核對 seq 1 kill，目標 2000010。記錄同場事件開始及實際場景號，優先互動 2|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|格9|65665 牢獄之影，核對 seq 4 quest-battle。核對入口提示、最後波次、勝敗及返場後階段 QB15；記錄同場事件開始及實際場景號，優先互動 1、2、3、4、5、9|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏9|65856 成功的兩面，核對 seq 2 deliver-item，目標 1002948、1002949、1002950、1002951。核對入口提示、最後波次、勝敗及返場後階段 QB18；記錄同場事件開始及實際場景號，優先互動 6、9|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|利9|66004 海盜往事，核對 seq 1 kill|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66004、steps[].seq／type。|
|格10|65712 彎枝牧場的邀請，核對 seq 0 accept，目標 1000100|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65712、steps[].seq／type。|
|利10|66005 背叛的代價，核對 seq 5 quest-battle。核對入口提示、最後波次、勝敗及返場後階段 QB29；記錄同場事件開始及實際場景號，優先互動 1、2、8|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏10|66159 前往地平關，核對 seq 0 accept，目標 1001353|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66159、steps[].seq／type。|
|烏11|65864 寶石商人的憂鬱，核對 seq 0 accept，目標 1002065|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65864、steps[].seq／type。|
|格11|65912 制裁侵略者！，核對 seq 2 kill|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65912、steps[].seq／type。|
|利11|65933 前往天梯，核對 seq 0 accept，目標 1000972|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65933、steps[].seq／type。|
|格12|65913 蒼月茸的威脅，核對 seq 1 interact-eobj，目標 2000748、2000749、2000750、2000751。量讀條取消、成功與不同實例計數|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表。|
|利12|65938 土地的希望，核對 seq 1 kill，目標 2001255、2001256、2001257、2001258、2001259。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏12|66039 奪回娜夏孔雀石！，核對 seq 1 kill，目標 2001368、2001369、2001735。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏13|65865 嗡嗡嗡的傢伙們，核對 seq 1 kill|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65865、steps[].seq／type。|
|格13|65915 潛入牧場的黑影，核對 seq 2 interact-eobj，目標 2000689、2000688。量讀條取消、成功與不同實例計數|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表。|
|利13|65939 燈塔異狀，核對 seq 2 interact-eobj，目標 2001260、2001260。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、2、3|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏14|65866 貧民區的聯隊長，核對 seq 0 accept，目標 1002058|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65866、steps[].seq／type。|
|格14|65916 傳閱傳令信，核對 seq 1 deliver-item，目標 1001280|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65916、steps[].seq／type。|
|利14|65942 前往莫拉比造船廠，核對 seq 0 accept，目標 1001000|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65942、steps[].seq／type。|
|格15|65917 調查飛行的魔物，核對 seq 1 kill，目標 2001006。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|利15|65948 杳無音訊的造船師，核對 seq 0 accept，目標 1002238|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65948、steps[].seq／type。|
|烏15|69389 其名為屈伊伯龍男爵，核對 seq 1 kill，目標 2001740。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏16|65868 世代相傳的護身刀，核對 seq 0 accept，目標 1001605|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65868、steps[].seq／type。|
|格16|65920 無聲的警鐘，核對 seq 0 accept，目標 1000491|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65920、steps[].seq／type。|
|利16|65951 不見蹤影的造船師，核對 seq 2 kill，目標 2000769、2000770、2000771。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏17|65869 前往足跡谷，核對 seq 0 accept，目標 1002058|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65869、steps[].seq／type。|
|格17|65923 取回遺留的貨物，核對 seq 1 kill，目標 2001016、2001018、2001017、2001086、2001087、2001088、2001845。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|利17|65949 警惕海盜的目光，核對 seq 0 accept，目標 1002238。記錄同場事件開始及實際場景號，優先互動 2、3|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|格18|65697 蕾亞的遺物，核對 seq 5 deliver-item，目標 1000471。核對入口提示、最後波次、勝敗及返場後階段 QB14；記錄同場事件開始及實際場景號，優先互動 1、2、3、4、7|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏18|65870 下酒還得有魚肉，核對 seq 0 accept，目標 1002067|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65870、steps[].seq／type。|
|利18|65950 烈火中的勝利號，核對 seq 2 investigate，目標 1002651。核對入口提示、最後波次、勝敗及返場後階段 QB24；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏19|65872 銅刃之中的正義，核對 seq 0 accept，目標 1002071。核對入口提示、最後波次、勝敗及返場後階段 QB39；記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|格19|65982 不安的預兆，核對 seq 0 accept，目標 1000471|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65982、steps[].seq／type。|
|利19|66225 藍色的刺青，核對 seq 0 accept，目標 1002237|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66225、steps[].seq／type。|
|格20|65983 大樹之蔭下蠢動的黑暗，核對 seq 1 deliver-item，目標 1003061。核對入口提示、最後波次、勝敗及返場後階段 QB12；量讀條取消、成功與不同實例計數|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表。|
|利20|66080 雨燕塔殖民地的黑暗，核對 seq 1 deliver-item，目標 1003282。核對入口提示、最後波次、勝敗及返場後階段 QB36；記錄同場事件開始及實際場景號，優先互動 2|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏20|66164 落日下的銀胄團，核對 seq 0 accept，目標 1002058|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66164、steps[].seq／type。|
|格21|65984 祭典的準備，核對 seq 0 accept，目標 1003061|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65984、steps[].seq／type。|
|烏21|66087 至寶的暗影，核對 seq 1 deliver-item，目標 1004002。核對入口提示、最後波次、勝敗及返場後階段 QB38；量讀條取消、成功與不同實例計數|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表。|
|利21|66226 紳士淑女的嗜好，核對 seq 0 accept，目標 1003282|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66226、steps[].seq／type。|
|格22|65985 大御靈祭典，核對 seq 0 accept，目標 1000100。記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|利22|66081 後桅塔晚餐會，核對 seq 0 accept，目標 1000972。記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏22|66177 籌備晚餐會，核對 seq 0 accept，目標 1004002|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66177、steps[].seq／type。|
|格23|66043 海都與沙都，核對 seq 3 wait-at-location，目標 2001666、2001674。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 2、3、8、12、16、23|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|利23|66082 森都與沙都，核對 seq 3 wait-at-location，目標 2001668、2001675。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 2、3、8、12、16、23|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏23|66088 王宮的晚餐會，核對 seq 0 accept，目標 1001353。記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏24|66064 海都與森都，核對 seq 3 wait-at-location，目標 2001667、2001673。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 3、8、12、16、23|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|格24 利24|66210 海都的工作，核對 seq 0 accept，目標 1001821|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66210、steps[].seq／type。|
|烏26 格25 利25|65781 挑戰沙斯塔夏之人，核對 seq 4 instance-entry。核對入場、具名尾王、通關與原地返場 CFC4／區域 1036|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId。|
|烏25|66209 海都的工作，核對 seq 0 accept，目標 1002829|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66209、steps[].seq／type。|
|烏27 格26 利26|66212 森都的工作，核對 seq 0 accept，目標 1000972|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66212、steps[].seq／type。|
|烏28 格27 利27|66213 在塔姆塔拉的深處，核對 seq 2 instance-entry。核對入場、具名尾王、通關與原地返場 CFC2／區域 1037|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId。|
|烏29 格28 利28|66214 沙都的工作，核對 seq 0 accept，目標 1000100|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66214、steps[].seq／type。|
|烏30 格29 利29|66196 消失在銅鈴中的夢，核對 seq 3 instance-entry。核對入口提示、最後波次、勝敗及返場後階段 QB44；核對入場、具名尾王、通關與原地返場 CFC3／區域 1038；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏31 格30 利30|66045 拂曉血盟，核對 seq 0 accept，目標 1001353|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66045、steps[].seq／type。|
|烏32 格31 利31|66046 前往枯骨營地，核對 seq 0 accept，目標 1003783|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66046、steps[].seq／type。|
|烏33 格32 利32|66154 背後的同謀，核對 seq 1 kill，目標 2001663、2001664、2001665、2001866、1003942、1003943、1003944。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏34 格33 利33|66155 窮人的想法，核對 seq 1 deliver-item，目標 1003964|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66155、steps[].seq／type。|
|烏35 格34 利34|66156 救濟之光，核對 seq 2 interact-eobj，目標 2001657、2001657。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、3、5、7、9|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏36 格35 利35|66157 同謀之影，核對 seq 2 kill，目標 2001868、1003975。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏37 格36 利36|66158 空虛的財富，核對 seq 2 interact-eobj，目標 2001410。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏38 格37 利37|66110 消失之人的下落，核對 seq 0 accept，目標 1003929。記錄同場事件開始及實際場景號，優先互動 1、2、3、4、5|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏39 格38 利38|65808 生命、魔晶石，萬物的答案，核對 seq 1 deliver-item，目標 1001425|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65808、steps[].seq／type。|
|烏40 格39 利39|65879 凶猛火神伊弗利特，核對 seq 2 wait-at-location，目標 2001592。核對入口提示、最後波次、勝敗及返場後階段 QB45；核對入場、具名尾王、通關與原地返場 CFC56／區域 1045；量讀條取消、成功與不同實例計數|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId；steps[].targetEobj 及對應區域 npcs 表。|
|烏41 格40 利40|66047 英雄之卵，核對 seq 2 interact-eobj，目標 2001690、2001691、1001029。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 4、5|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏42 格41 利41|66216 前行之路（雙蛇黨），核對 seq 0 accept，目標 1004884。核對入口提示、最後波次、勝敗及返場後階段 QB46；記錄同場事件開始及實際場景號，優先互動 5|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏42 格41 利41|66217 前行之路（黑渦團），核對 seq 0 accept，目標 1004885。核對入口提示、最後波次、勝敗及返場後階段 QB48；記錄同場事件開始及實際場景號，優先互動 5|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏42 格41 利41|66218 前行之路（不滅隊），核對 seq 0 accept，目標 1004883。核對入口提示、最後波次、勝敗及返場後階段 QB47；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏43 格42 利42|66219 森林的意志給我指引，核對 seq 0 accept，目標 1002394|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66219、steps[].seq／type。|
|烏43 格42 利42|66220 直至大海吞噬一切，核對 seq 0 accept，目標 1002388|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66220、steps[].seq／type。|
|烏43 格42 利42|66221 為了財富為了國家，核對 seq 0 accept，目標 1002391|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66221、steps[].seq／type。|
|烏44 格43 利43|66049 青葉的思考，核對 seq 0 accept，目標 1005128|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66049、steps[].seq／type。|
|烏45 格44 利44|69392 花蜜之路，核對 seq 0 accept，目標 1000168|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69392、steps[].seq／type。|
|烏46 格45 利45|66245 另類的招呼，核對 seq 0 accept，目標 1000540|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66245、steps[].seq／type。|
|烏47 格46 利46|66246 誘人的特產，核對 seq 2 kill，目標 2001902、2001902。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏48 格47 利47|66251 初次接觸，核對 seq 3 use-emote，目標 1000580。記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏49 格48 利48|69393 輕快的問候，核對 seq 1 use-emote，目標 1000563、1000576、1000587|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69393、steps[].seq／type。|
|烏50 格49 利49|69394 林中摯友，核對 seq 2 kill，目標 2001913、2001914、2001915。記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏51 格50 利50|66255 陌生人，核對 seq 3 kill，目標 2001918、2002280。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏52 格51 利51|66260 克拉克希奧的決心，核對 seq 0 accept，目標 1000580。核對入口提示、最後波次、勝敗及返場後階段 QB57；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏53 格52 利52|66261 飄蕩的族長，核對 seq 0 accept，目標 1000580|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66261、steps[].seq／type。|
|烏54 格53 利53|69395 巴斯卡隆的規矩，核對 seq 0 accept，目標 1000590|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69395、steps[].seq／type。|
|烏55 格54 利54|69396 永不忘懷，核對 seq 2 deliver-item，目標 1001208|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69396、steps[].seq／type。|
|烏56 格55 利55|69397 佳釀，核對 seq 1 kill|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69397、steps[].seq／type。|
|烏57 格56 利56|66273 成熟的友情，核對 seq 0 accept，目標 1006193|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66273、steps[].seq／type。|
|烏58 格57 利57|66274 穿針引線，核對 seq 1 kill，目標 2001949、2001950、2001951、2001952、2001953。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏59 格58 利58|69398 浮出水面的犯人，核對 seq 2 kill，目標 2001954、1006201。核對入口提示、最後波次、勝敗及返場後階段 QB13；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 4|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏60 格59 利59|66050 千獄深處的響聲，核對 seq 2 instance-entry。核對入場、具名尾王、通關與原地返場 CFC1／區域 1039；記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏61 格60 利60|66279 巴斯卡隆的禮物，核對 seq 0 accept，目標 1000590|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66279、steps[].seq／type。|
|烏62 格61 利61|66280 蠻神拉姆，確認原生接取及完成條件。量測仍缺的完成事件，缺定義|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表。|
|烏63 格62 利62|66282 從森林歸來，確認原生接取及完成條件。量測仍缺的完成事件，缺定義|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表。|
|烏64 格63 利63|66283 不祥的感覺，核對 seq 0 accept，目標 1006688|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66283、steps[].seq／type。|
|烏65 格64 利64|66284 橋上的證言，核對 seq 0 accept，目標 1006196。記錄同場事件開始及實際場景號，優先互動 1、2、3|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏66 格65 利65|66292 佯動的狼煙，核對 seq 1 kill，目標 2001965、2001965。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏67 格66 利66|66293 向小阿拉米格出發，核對 seq 0 accept，目標 1006196|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66293、steps[].seq／type。|
|烏68 格67 利67|66297 外來者的奮鬥，核對 seq 1 deliver-item，目標 1006702、1006703、1006704|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66297、steps[].seq／type。|
|烏69 格68 利68|66298 故鄉之土重於金，核對 seq 0 accept，目標 1006217|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66298、steps[].seq／type。|
|烏70 格69 利69|66299 阿拉米格解放軍，核對 seq 0 accept，目標 1006688|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66299、steps[].seq／type。|
|烏71 格70 利70|66301 冷酷的森林聖靈，核對 seq 0 accept，目標 1000332|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66301、steps[].seq／type。|
|烏72 格71 利71|66310 獸角製藥帶來的緣份，核對 seq 1 kill|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66310、steps[].seq／type。|
|烏73 格72 利72|66311 異邦的羈絆，核對 seq 3 kill，目標 1006679。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏74 格73 利73|66312 再次光臨小阿拉米格，核對 seq 0 accept，目標 1000332|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66312、steps[].seq／type。|
|烏75 格74 利74|66313 秘密企圖，核對 seq 0 accept，目標 1006215|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66313、steps[].seq／type。|
|烏76 格75 利75|66314 威爾雷德的邀請，核對 seq 1 kill，目標 1006228。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏77 格76 利76|66318 小阿拉米格的大麻煩，核對 seq 1 investigate，目標 2001980、2001981、1006225、1007616、1007617。核對入口提示、最後波次、勝敗及返場後階段 QB58；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、3、4、5、9|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏78 格77 利77|66319 瞬間的返回，核對 seq 0 accept，目標 1006215|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66319、steps[].seq／type。|
|烏79 格78 利78|69399 浮村怪事，核對 seq 0 accept，目標 1006688。記錄同場事件開始及實際場景號，優先互動 1、2、4|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏80 格79 利79|69400 席茲之亂，核對 seq 1 kill|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69400、steps[].seq／type。|
|烏81 格80 利80|66323 怨念之岩，核對 seq 1 interact-eobj，目標 2001983、2001983。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、3、4、5、6、7|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏82 格81 利81|66322 眼中的災禍之光，核對 seq 1 kill，目標 2001982。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏83 格82 利82|66335 推理的熱情，核對 seq 1 kill，目標 2002462、1007541。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏84 格83 利83|66336 白百合的秘密，核對 seq 1 investigate，目標 1000100。量讀條取消、成功與不同實例計數|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表。|
|烏85 格84 利84|66337 達爾坦庫爾家的悲劇，核對 seq 1 interact-eobj，目標 2001999。核對入場、具名尾王、通關與原地返場 CFC6／區域 1040；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、3|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏86 格85 利85|66052 海都的仇敵，核對 seq 0 accept，目標 1006688|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66052、steps[].seq／type。|
|烏87 格86 利86|66345 泰蛋討伐勇武傳，核對 seq 1 kill，目標 2002033。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏88 格87 利87|66346 泰蛋討伐勇武後傳，核對 seq 1 kill，目標 2002034、2002633、2002634、2002635、2002636、2002637。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏89 格88 利88|66347 憤怒的風車看守人，核對 seq 0 accept，目標 1006264。核對入口提示、最後波次、勝敗及返場後階段 QB59|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps。|
|烏90 格89 利89|66348 維斯凱特的考驗，核對 seq 1 interact-eobj，目標 2002035、2002035。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、2|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏91 格90 利90|66350 艾奧傑亞的珍味，核對 seq 0 accept，目標 1006266|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66350、steps[].seq／type。|
|烏92 格91 利91|69401 堅鋼龜的巨蛋，核對 seq 1 kill，目標 2002646、2002043。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 3、5|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏93 格92 利92|66357 烏氏的試煉，核對 seq 1 interact-eobj，目標 2002044、2002044。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、2|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏94 格93 利93|66358 蟲肉很美味，核對 seq 1 kill。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、2|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏95 格94 利94|66367 回憶的土產酒，核對 seq 0 accept，目標 1004917|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66367、steps[].seq／type。|
|烏96 格95 利95|66368 布雷福洛克斯的乳酪，核對 seq 3 instance-entry。核對入場、具名尾王、通關與原地返場 CFC8／區域 1041|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId。|
|烏97 格96 利96|69402 美酒配佳餚，核對 seq 0 accept，目標 1006266|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69402、steps[].seq／type。|
|烏98 格97 利97|66376 夏馬尼・洛馬尼所追求的酒香，核對 seq 0 accept，目標 1006305|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66376、steps[].seq／type。|
|烏99 格98 利98|66379 酒神傳說，核對 seq 0 accept，目標 1006305|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66379、steps[].seq／type。|
|烏100 格99 利99|66381 密林中的男人，核對 seq 0 accept，目標 1006305|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66381、steps[].seq／type。|
|烏101 格100 利100|66382 蟲音繞梁，核對 seq 1 kill|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66382、steps[].seq／type。|
|烏102 格101 利101|66384 友情之果，核對 seq 1 interact-eobj，目標 2002059、2002060、2002061。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏103 格102 利102|66386 人的命運，酒的命運，核對 seq 1 deliver-item，目標 1006312。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏104 格103 利103|66391 永遠的海雄旅團，核對 seq 2 interact-eobj，目標 2002598、2002075、2002076、2002077、2002078、2002079、2002080、2002081、2002082。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 14、29、30|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏105 格104 利104|66392 口哨隨風，核對 seq 1 interact-eobj，目標 2002083、2002084、2002085。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏106 格105 利105|66393 憤怒土神泰坦，核對 seq 1 interact-eobj，目標 2002086。核對入場、具名尾王、通關與原地返場 CFC57／區域 1046；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏107 格106 利106|66053 陰雲籠罩，確認原生接取及完成條件。量測仍缺的完成事件，缺定義|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表。|
|烏108 格107 利107|69403 靜止的時間，核對 seq 1 deliver-item，目標 1033920|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69403、steps[].seq／type。|
|烏109 格108 利108|66412 寂靜的葬送，核對 seq 3 deliver-item，目標 1006362。記錄同場事件開始及實際場景號，優先互動 1、4|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏110 格109 利109|66414 落葉歸根，核對 seq 1 deliver-item，目標 1000580|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66414、steps[].seq／type。|
|烏111 格110 利110|66054 遠方來客，核對 seq 1 kill，目標 2002105。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏112 格111 利111|66419 尋找企業號，核對 seq 0 accept，目標 1006355|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66419、steps[].seq／type。|
|烏113 格112 利112|66420 越過那座高山，核對 seq 0 accept，目標 1006371|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66420、steps[].seq／type。|
|烏114 格113 利113|66422 冰雪大地，核對 seq 1 kill，目標 2002503、1006731。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 4、5|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏115 格114 利114|66423 狄蘭達爾家的作風，核對 seq 0 accept，目標 1006378|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66423、steps[].seq／type。|
|烏116 格115 利115|66425 回收遺失的貨物，核對 seq 1 kill，目標 2002261、2002111、2002110。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏117 格116 利116|66426 艾因哈特家遇難，核對 seq 0 accept，目標 1006382。記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏118 格117 利117|66433 四大名門，核對 seq 0 accept，目標 1006384|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66433、steps[].seq／type。|
|烏119 格118 利118|66446 洗清嫌疑，核對 seq 1 kill，目標 1006407。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 5、6、7、9|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏120 格119 利119|66447 線索，核對 seq 3 interact-eobj，目標 2002139、2002141、2002140、2002137、2002138、2002678、2002679、2002680。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、6、7、8、16|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏121 格120 利120|66448 異端審問，核對 seq 0 accept，目標 1006384。核對入口提示、最後波次、勝敗及返場後階段 QB60；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏122 格121 利121|69404 天上飛過之物，核對 seq 0 accept，目標 1006384|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69404、steps[].seq／type。|
|烏123 格122 利122|66460 冷淡的前哨，核對 seq 0 accept，目標 1006435|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66460、steps[].seq／type。|
|烏124 格123 利123|66463 炊事前線，核對 seq 1 kill，目標 2002158。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏125 格124 利124|69405 技術進步，核對 seq 1 kill|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69405、steps[].seq／type。|
|烏126 格125 利125|66474 異端審問官的側面，核對 seq 0 accept，目標 1006461|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66474、steps[].seq／type。|
|烏127 格126 利126|66475 埋藏在雪中的真相，核對 seq 1 kill，目標 2002170、2002322。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 3|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏128 格127 利127|66476 雪夜的回憶，核對 seq 1 investigate，目標 1006466。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、5、7|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏129 格128 利128|66477 對抗巨龍的歷史，核對 seq 0 accept，目標 1006444。核對入口提示、最後波次、勝敗及返場後階段 QB61；記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏130 格129 利129|66488 石衛塔霸主，核對 seq 3 instance-entry，目標 2002481。核對入場、具名尾王、通關與原地返場 CFC11／區域 1042；記錄同場事件開始及實際場景號，優先互動 1、2|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏131 格130 利130|66489 暴風突破口，核對 seq 0 accept，目標 1006492|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66489、steps[].seq／type。|
|烏132 格131 利131|66491 首席弟子，核對 seq 0 accept，目標 1006493|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66491、steps[].seq／type。|
|烏133 格132 利132|66492 翻越火牆，核對 seq 1 interact-eobj，目標 2002327、2002327。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、3、4、5|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏134 格133 利133|66495 真首席弟子，核對 seq 0 accept，目標 1006493|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66495、steps[].seq／type。|
|烏135 格134 利134|66496 停滯的航船，核對 seq 0 accept，目標 1006497|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66496、steps[].seq／type。|
|烏136 格135 利135|66497 幻影群島怪談，核對 seq 3 deliver-item，目標 1006501|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66497、steps[].seq／type。|
|烏137 格136 利136|66498 才、才不怕鬼！，核對 seq 0 accept，目標 1006497|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66498、steps[].seq／type。|
|烏138 格137 利137|66499 波濤之間，核對 seq 0 accept，目標 1006503|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66499、steps[].seq／type。|
|烏139 格138 利138|66503 瘋狂的歌聲，核對 seq 3 wait-at-location，目標 2002189、2002299、2002328。核對入口提示、最後波次、勝敗及返場後階段 QB86；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、9|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏140 格139 利139|69406 最後的偏屬性水晶，核對 seq 2 kill，目標 2002195、2002195。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏141 格140 利140|66511 企業號準備就緒！，核對 seq 0 accept，目標 1006710|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66511、steps[].seq／type。|
|烏142 格141 利141|66055 暴虐風神迦樓羅，核對 seq 2 instance-entry。核對入場、具名尾王、通關與原地返場 CFC58／區域 1047|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId。|
|烏143 格142 利142|66056 星星之火，核對 seq 0 accept，目標 1006730|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66056、steps[].seq／type。|
|烏144 格143 利143|66514 反攻的佈局，核對 seq 0 accept，目標 1007473|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66514、steps[].seq／type。|
|烏145 格144 利144|66516 帝國的動向，核對 seq 1 deliver-item，目標 1006517|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66516、steps[].seq／type。|
|烏146 格145 利145|66517 雪中的腳印，核對 seq 1 interact-eobj，目標 2002196、2002681、2002682、2002683、2002684、2002685。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、7、13、19、25、31|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏147 格146 利146|66518 尋找畢格斯，核對 seq 2 kill，目標 2002265。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏148 格147 利147|66519 重振旗鼓，核對 seq 0 accept，目標 1006520。核對入口提示、最後波次、勝敗及返場後階段 QB62；記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏149 格148 利148|66520 兵聚中央堡，核對 seq 0 accept，目標 1006528|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66520、steps[].seq／type。|
|烏150 格149 利149|66522 變裝潛入作戰，核對 seq 1 kill，目標 2002201。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 2|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏151 格150 利150|66537 帝國頻道阻塞干擾，核對 seq 1 kill，目標 2002231、2002231、2002233、2002233、2002230、2002230、2002232、2002232、2002234、2002234。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏152 格151 利151|66538 另一類軍禮，核對 seq 1 kill，目標 2002238、2002546。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏153 格152 利152|69407 另一類軍裝，核對 seq 1 kill。量讀條取消、成功與不同實例計數|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表。|
|烏154 格153 利153|66540 奪取魔導裝甲，核對 seq 1 use-emote，目標 1006709。核對入口提示、最後波次、勝敗及返場後階段 QB63；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 8、9|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏155 格154 利154|66541 魔導兵器所見之夢，核對 seq 3 deliver-item，目標 1006557。核對入口提示、最後波次、勝敗及返場後階段 QB64；記錄同場事件開始及實際場景號，優先互動 32|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏156 格155 利155|66057 逃離中央堡，核對 seq 2 use-emote，目標 1006567、1006568、1006569。核對入口提示、最後波次、勝敗及返場後階段 QB65；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 21|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏157 格156 利156|66058 王狼的最後通牒，核對 seq 0 accept，目標 1006573。記錄同場事件開始及實際場景號，優先互動 2|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏158 格157 利157|70057 賢者行軍行動，核對 seq 3 interact-eobj，目標 2002252。核對入口提示、最後波次、勝敗及返場後階段 QB5060；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 2、5|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏159 格158 利158|66573 通往決戰地點，核對 seq 0 accept，目標 1006578|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66573、steps[].seq／type。|
|烏160 格159 利159|69408 士氣如火，核對 seq 2 use-emote，目標 1006648、1006649、1006650。記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏161 格160 利160|69409 南方堡死戰，核對 seq 2 instance-entry。核對入場、具名尾王、通關與原地返場 CFC15／區域 1043|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId。|
|烏162 格161 利161|70058 超越幻想，究極武器，核對 seq 2 quest-battle，目標 2002544。核對入口提示、最後波次、勝敗及返場後階段 QB5061；核對入場、具名尾王、通關與原地返場 CFC16／區域 1044；核對入場、具名尾王、通關與原地返場 CFC830／區域 1048；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏163 格162 利162|66711 拂曉之所在，核對 seq 0 accept，目標 1006693|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66711、steps[].seq／type。|
|烏164 格163 利163|69410 追星，核對 seq 5 kill，目標 2002841。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏165 格164 利164|69411 母與子，核對 seq 0 accept，目標 1007739|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69411、steps[].seq／type。|
|烏166 格165 利165|69412 前往喪靈鐘，核對 seq 0 accept，目標 1006693|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69412、steps[].seq／type。|
|烏167 格166 利166|69413 黑衣森林的覺醒者，核對 seq 0 accept，目標 1006530|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69413、steps[].seq／type。|
|烏168 格167 利167|66725 善王駕到，核對 seq 0 accept，目標 1000168|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66725、steps[].seq／type。|
|烏169 格168 利168|66726 大逆不道，核對 seq 2 enter-area。核對入場、具名尾王、通關與原地返場 CFC66／區域 1067；量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、8、18|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId；steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏170 格169 利169|66727 邪惡的引路人，核對 seq 0 accept，目標 1006751|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66727、steps[].seq／type。|
|烏171 格170 利170|66728 白與黑，核對 seq 2 enter-area。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏172 格171 利171|69414 前往石之家，核對 seq 1 deliver-item，目標 1007478|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69414、steps[].seq／type。|
|烏173 格172 利172|69415 拂曉的使命，核對 seq 0 accept，目標 1007724。記錄同場事件開始及實際場景號，優先互動 3|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏174 格173 利173|66882 水晶失竊事件，核對 seq 2 kill，目標 2003561、2003562。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏175 格174 利174|66883 異邦的來訪者，核對 seq 2 enter-area。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 7|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏176 格175 利175|69416 安身之處，核對 seq 0 accept，目標 1008616|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69416、steps[].seq／type。|
|烏177 格176 利176|69417 多瑪的孩子們，核對 seq 0 accept，目標 1008623|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69417、steps[].seq／type。|
|烏178 格177 利177|66888 前往烏爾達哈，核對 seq 2 kill，目標 2003573、2003570。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 15|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏179 格178 利178|69418 新的開拓者，核對 seq 0 accept，目標 1008623|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69418、steps[].seq／type。|
|烏180 格179 利179|66892 兩位領袖，核對 seq 0 accept，目標 1008542|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66892、steps[].seq／type。|
|烏181 格180 利180|66894 逝於海中的生命，核對 seq 2 kill，目標 2003590。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、2|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏182 格181 利181|66895 超越之力與不滅之人，核對 seq 1 kill，目標 2003591、2003592。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏183 格182 利182|66896 利維坦討伐戰，核對 seq 0 accept，目標 1008803|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66896、steps[].seq／type。|
|烏184 格183 利183|66897 決戰利姆薩・羅敏薩，核對 seq 1 instance-entry。核對入場、具名尾王、通關與原地返場 CFC72／區域 281|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId。|
|烏185 格184 利184|66898 海都的地下組織，核對 seq 0 accept，目標 1001029|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66898、steps[].seq／type。|
|烏186 格185 利185|66899 混沌的漩渦，核對 seq 0 accept，目標 1008696|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66899、steps[].seq／type。|
|烏187 格186 利186|66978 暴雨將至，核對 seq 0 accept，目標 1008579|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66978、steps[].seq／type。|
|烏188 格187 利187|66979 追查難民暴動的原因，核對 seq 0 accept，目標 1008623。記錄同場事件開始及實際場景號，優先互動 1、2、3|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏189 格188 利188|69419 手握武器的人們，核對 seq 1 kill，目標 1009050。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 8|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏190 格189 利189|69420 黑手的下場，核對 seq 0 accept，目標 1009049|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69420、steps[].seq／type。|
|烏191 格190 利190|66982 前線計畫，核對 seq 0 accept，目標 1004576|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66982、steps[].seq／type。|
|烏192 格191 利191|66983 無盡的紛爭，核對 seq 0 accept，目標 1009057|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66983、steps[].seq／type。|
|烏193 格192 利192|66984 雷神拉姆，核對 seq 0 accept，目標 1008579|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66984、steps[].seq／type。|
|烏194 格193 利193|69421 制裁之雷，核對 seq 4 enter-area。核對入場、具名尾王、通關與原地返場 CFC77／區域 374；量讀條取消、成功與不同實例計數|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId；steps[].targetEobj 及對應區域 npcs 表。|
|烏195 格194 利194|66989 神靈歸位、靈魂輪迴，核對 seq 0 accept，目標 1009097|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66989、steps[].seq／type。|
|烏196 格195 利195|66992 絕不倒下，核對 seq 0 accept，目標 1008969。核對入口提示、最後波次、勝敗及返場後階段 QB89；記錄同場事件開始及實際場景號，優先互動 1|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏197 格196 利196|66993 先鋒組織，核對 seq 0 accept，目標 1009021。記錄同場事件開始及實際場景號，優先互動 3、4、5、9、10、11、12、18、19、20、21、22|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏198 格197 利197|66994 喧囂的街角，核對 seq 0 accept，目標 1008969|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=66994、steps[].seq／type。|
|烏199 格198 利198|66995 風霜驟臨，核對 seq 3 kill，目標 2004151。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 9|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏200 格199 利199|66996 艾奧傑亞的守護者，核對 seq 2 deliver-item，目標 1009141、1009142、1009143、1009144、1009145、1009146、1009147、1009148。記錄同場事件開始及實際場景號，優先互動 4、5、6、7、8、9|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏201 格200 利200|65588 抄寫師的陰影，核對 seq 0 accept，目標 1008969。記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏202 格201 利201|65589 第四分隊的危機，核對 seq 3 kill，目標 2004643、1009966。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 16|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏203 格202 利202|65590 來自皇都的特使，核對 seq 0 accept，目標 1010078|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65590、steps[].seq／type。|
|烏204 格203 利203|65593 生還者的證言，核對 seq 0 accept，目標 1009976|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65593、steps[].seq／type。|
|烏205 格204 利204|65598 嚴寒中的合作，核對 seq 0 accept，目標 1009977|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65598、steps[].seq／type。|
|烏206 格205 利205|65605 追蹤內鬼，核對 seq 1 wait-at-location，目標 2004652。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 16|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏207 格206 利206|65610 剿滅特別行動隊，核對 seq 1 kill，目標 2004894。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏208 格207 利207|65611 別有洞天，核對 seq 4 instance-entry。核對入場、具名尾王、通關與原地返場 CFC27／區域 1062|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId。|
|烏209 格208 利208|65613 雪原追擊，核對 seq 3 interact-eobj，目標 2004657、2004658、2004992、2004993。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 9|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏210 格209 利209|65614 交織的陰謀，核對 seq 0 accept，目標 1010191。記錄同場事件開始及實際場景號，優先互動 5|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏211 格210 利210|69422 隱蹤匿跡，核對 seq 0 accept，目標 1010010|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69422、steps[].seq／type。|
|烏212 格211 利211|69423 抄寫師捕捉作戰，核對 seq 0 accept，目標 1010018|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69423、steps[].seq／type。|
|烏213 格212 利212|65618 賢人穆恩布瑞達，核對 seq 1 wait-at-location，目標 2004661。量讀條取消、成功與不同實例計數|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表。|
|烏214 格213 利213|65620 冷若霜雪的冰神濕婆，核對 seq 4 instance-entry。核對入場、具名尾王、通關與原地返場 CFC79／區域 377|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId。|
|烏215 格214 利214|65622 銀白的女神殿騎士，核對 seq 0 accept，目標 1010042|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65622、steps[].seq／type。|
|烏216 格215 利215|65623 雲開霧散，核對 seq 0 accept，目標 1009976|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65623、steps[].seq／type。|
|烏217 格216 利216|65624 大鬥將的末路，核對 seq 0 accept，目標 1008969。核對入口提示、最後波次、勝敗及返場後階段 QB101；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏218 格217 利217|65625 寒冰的幻想，核對 seq 0 accept，目標 1010063|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65625、steps[].seq／type。|
|烏219 格218 利218|65899 艾奧傑亞的支柱，核對 seq 0 accept，目標 1008969。核對入場、具名尾王、通關與原地返場 CFC59／區域 292；核對入場、具名尾王、通關與原地返場 CFC60／區域 293；核對入場、具名尾王、通關與原地返場 CFC61／區域 294|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId。|
|烏220 格219 利219|65900 黑市交易，核對 seq 2 kill，目標 1010847。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；量測仍缺的完成事件，缺欄位|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；E25d stepsTyped、原生 Quest ToDo 與階段表。|
|烏221 格220 利220|65901 收繳來的武器，核對 seq 1 interact-eobj，目標 2005113、2005114。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏222 格221 利221|65902 前往密約之塔，核對 seq 3 instance-entry。核對入場、具名尾王、通關與原地返場 CFC32／區域 1063；記錄同場事件開始及實際場景號，優先互動 18|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏223 格222 利222|69424 穆恩布瑞達的秘策，核對 seq 0 accept，目標 1010858|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=69424、steps[].seq／type。|
|烏224 格223 利223|65904 帝國軍迎擊作戰，核對 seq 3 kill，目標 2005043。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏225 格224 利224|65905 迎戰尊嚴王，核對 seq 2 instance-entry。核對入場、具名尾王、通關與原地返場 CFC84／區域 426|同場確認正確目標、完成條件與更新後的階段；失敗先查 duties/cfc-<CFC>.json 的 final／exit 及任務 dutyClearCfcId。|
|烏226 格225 利225|65965 犧牲與誓言，核對 seq 1 interact-eobj，目標 2005045。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 5|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏227 格226 利226|65906 伊達的決心，核對 seq 2 deliver-item，目標 1001304|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65906、steps[].seq／type。|
|烏228 格227 利227|65907 來自伊修加爾德的請求，核對 seq 0 accept，目標 1010930|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65907、steps[].seq／type。|
|烏229 格228 利228|65908 邪龍狂嘯，核對 seq 0 accept，目標 1010951|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65908、steps[].seq／type。|
|烏230 格229 利229|65909 投身戰場，核對 seq 0 accept，目標 1010953|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65909、steps[].seq／type。|
|烏231 格230 利230|65927 召集義勇兵，核對 seq 0 accept，目標 1010896|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65927、steps[].seq／type。|
|烏232 格231 利231|65954 交錯的思緒，核對 seq 4 kill，目標 2005062。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏233 格232 利232|70127 皇都伊修加爾德保衛戰，核對 seq 2 quest-battle。核對入口提示、最後波次、勝敗及返場後階段 QB5063；記錄同場事件開始及實際場景號，優先互動 1、7；量測仍缺的完成事件，缺欄位|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表。|
|烏234 格233 利233|65956 塔塔露的憂鬱，核對 seq 1 interact-eobj，目標 2005060。量讀條取消、成功與不同實例計數|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表。|
|烏235 格234 利234|65957 進擊的塔塔露，核對 seq 3 interact-eobj，目標 2005073、2005121。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 4|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏236 格235 利235|65958 大家都愛塔塔露，核對 seq 3 kill，目標 2005064。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏237 格236 利236|65959 臨時護衛，核對 seq 4 kill，目標 2005065。核對自然生成、死亡及重進區行為|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow。|
|烏238 格237 利237|65960 乙太學者的再次調查，核對 seq 2 interact-eobj，目標 2005068。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏239 格238 利238|65961 慶功會為誰而開，核對 seq 0 accept，目標 1010897|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65961、steps[].seq／type。|
|烏240 格239 利239|65962 廢棄月臺的偶遇，核對 seq 2 wait-at-location，目標 2005069、2005071。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 11|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏241 格240 利240|65963 漫長的慶功會，核對 seq 0 accept，目標 1001353。記錄同場事件開始及實際場景號，優先互動 1、4|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan。|
|烏242 格241 利241|65964 希望的燈火，核對 seq 0 accept，目標 1006384|同場確認正確目標、完成條件與更新後的階段；失敗先查 definitions-e25d.json 的 questId=65964、steps[].seq／type。|
|職業|65557 百步穿楊的弓術士，核對 seq 2 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65558 融入自然的幻術士，核對 seq 2 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65559 開拓進取的槍術士，核對 seq 2 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65571 勇氣之卵石，核對 seq 1 kill，目標 2000966、2001847。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65582 雙眼與單弓，核對 seq 1 interact-eobj，目標 2000925、2000925、2000926、2000926、2000927、2000927、2000928、2000928、2000929、2000929、2000930、2000930、2000931、2000931、2000934、2000934。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65583 無懼的尖槍，核對 seq 1 kill，目標 2000908、2000908、2000909、2000909、2000910、2000910、2000911、2000911。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65584 土之試煉，核對 seq 2 kill，目標 2000883。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65591 實力的證明，核對 seq 2 kill，目標 2000919、2000919。核對入口提示、最後波次、勝敗及返場後階段 QB7；量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65592 命運的長槍，核對 seq 1 wait-at-location，目標 2000977。核對入口提示、最後波次、勝敗及返場後階段 QB8；核對入口提示、最後波次、勝敗及返場後階段 QB55；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 2、3；量測仍缺的完成事件，缺欄位；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65603 蕾伊・阿里亞珀的弓術訓練，核對 seq 2 interact-eobj，目標 2000936、2000936、2000937、2000937、2000938、2000938、2000939、2000939、2000940、2000940、2001171、2001171、2001173、2001173、2001174、2001174。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65604 西爾瓦爾的弓術訓練，核對 seq 2 interact-eobj，目標 2000941、2000941、2000942、2000942、2000943、2000943、2000944、2000944、2000945、2000945、2000946、2000946、2001179、2001179、2001180、2001180。核對入口提示、最後波次、勝敗及返場後階段 QB6；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65606 射向黑暗之箭，核對 seq 2 interact-eobj，目標 2000947、2000948、2000949。核對入口提示、最後波次、勝敗及返場後階段 QB5；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、3、4、6；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65607 霧中的歧路，核對 seq 3 wait-at-location，目標 2000951。核對入口提示、最後波次、勝敗及返場後階段 QB4；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 4；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65612 毫無迷惘的眼瞳，核對 seq 2 interact-eobj，目標 2000709。核對入口提示、最後波次、勝敗及返場後階段 QB2；核對入口提示、最後波次、勝敗及返場後階段 QB3；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、3；量測仍缺的完成事件，缺欄位；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65627 風之試煉，核對 seq 2 kill，目標 2000885。核對入口提示、最後波次、勝敗及返場後階段 QB54；量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、3、4、5；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65628 水之試煉，核對 seq 1 kill，目標 2000889、2000889。核對入口提示、最後波次、勝敗及返場後階段 QB16；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65629 希爾菲的試煉，核對 seq 1 kill，目標 2000891。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65637 如何加入雙劍士行會，核對 seq 0 guild-join-dialogue，目標 1009944。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65638 悄然聲息的雙劍士，核對 seq 0 accept，目標 1009944。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65640 雙劍於手，核對 seq 1 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65646 擊滅粉碎團，核對 seq 2 kill。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65662 中飽私腹，核對 seq 4 use-action-at-location。核對入口提示、最後波次、勝敗及返場後階段 QB90；記錄同場事件開始及實際場景號，優先互動 1、2、4、5、6、8；量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65667 百步穿楊的弓術士，核對 seq 0 accept，目標 1000197。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65668 開拓進取的槍術士，核對 seq 0 accept，目標 1000251。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65669 融入自然的幻術士，核對 seq 0 accept，目標 1000323。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65670 蕾伊・阿里亞珀的弓術訓練，核對 seq 2 interact-eobj，目標 2000955、2000955、2000956、2000956、2000957、2000957、2000958、2000958、2000959、2000959、2001175、2001175、2001177、2001177、2001178、2001178。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65679 勇氣之卵石，核對 seq 1 kill，目標 2000967、2001849。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65680 沉默的悲鳴，核對 seq 3 wait-at-location，目標 2004861、2004860。核對入口提示、最後波次、勝敗及返場後階段 QB91；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65681 以命換金，核對 seq 2 quest-battle。核對入口提示、最後波次、勝敗及返場後階段 QB92；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65682 消逝之星，核對 seq 2 use-action-at-location，目標 2004903。核對入口提示、最後波次、勝敗及返場後階段 QB93；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、10、22；量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65683 風之試煉，核對 seq 2 kill，目標 2001229。核對入口提示、最後波次、勝敗及返場後階段 QB54；量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、3、4、5；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65684 不動搖的決意，核對 seq 1 kill，目標 2004911、2004914、2004915。核對入口提示、最後波次、勝敗及返場後階段 QB94；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 5、14；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65690 黑市商人之死，核對 seq 1 kill，目標 2004913。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 9；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65691 觸手可及的勝利，核對 seq 1 interact-eobj，目標 2004863。核對入口提示、最後波次、勝敗及返場後階段 QB95；量讀條取消、成功與不同實例計數；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65713 如何加入劍術士行會，核對 seq 0 guild-join-dialogue，目標 1002277。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65714 如何加入格鬥士行會，核對 seq 0 guild-join-dialogue，目標 1001286。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65715 如何加入斧術士行會，核對 seq 0 guild-join-dialogue，目標 1000926。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65716 如何加入槍術士行會，核對 seq 0 guild-join-dialogue，目標 1000251。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65717 如何加入弓術士行會，核對 seq 0 guild-join-dialogue，目標 1000197。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65718 如何加入幻術士行會，核對 seq 0 guild-join-dialogue，目標 1000323。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65719 如何加入咒術士行會，核對 seq 0 guild-join-dialogue，目標 1002279。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65747 引導之杖，核對 seq 1 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65748 月與影，核對 seq 0 accept，目標 1009943。記錄同場事件開始及實際場景號，優先互動 5；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65749 刃與心，核對 seq 1 interact-eobj，目標 2004927、2004927、2005015。核對入口提示、最後波次、勝敗及返場後階段 QB96；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 2、3、10；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65750 術與印，核對 seq 0 accept，目標 1010140。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65751 朧與鴉，核對 seq 1 interact-eobj，目標 2004928、2004928、2005016。核對入口提示、最後波次、勝敗及返場後階段 QB97；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 2、3、10、11；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65752 忍與盜，核對 seq 0 accept，目標 1010139。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65753 靜與動，核對 seq 1 wait-at-location，目標 2004930。核對入口提示、最後波次、勝敗及返場後階段 QB98；量讀條取消、成功與不同實例計數；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65754 第一槍，核對 seq 1 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65755 緊繃的弓弦，核對 seq 1 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65768 攻與守，核對 seq 1 kill，目標 1010573。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 10、15、20、25；量測仍缺的完成事件，缺欄位；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65769 心與行，核對 seq 0 accept，目標 1010628。核對入口提示、最後波次、勝敗及返場後階段 QB99；記錄同場事件開始及實際場景號，優先互動 4；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65770 師與徒，核對 seq 5 wait-at-location，目標 2004935。核對入口提示、最後波次、勝敗及返場後階段 QB100；量讀條取消、成功與不同實例計數；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65771 主與僕，核對 seq 3 interact-eobj，目標 2005921。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 8、12、14；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65789 最強劍術士之路，核對 seq 2 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65792 粉碎戰斧的劍風，核對 seq 1 use-emote，目標 1003984、1003990、1003992、1003994。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 18；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65797 折斷長槍的劍光，核對 seq 1 kill，目標 1002296。核對入口提示、最後波次、勝敗及返場後階段 QB19；量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 6；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65798 箭雨中的勝機，核對 seq 1 kill，目標 2001430、2001432、2001433、2001431、1004224。核對入口提示、最後波次、勝敗及返場後階段 QB20；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 7；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65799 蠢動的黑暗，核對 seq 1 deliver-item，目標 1004140。核對入口提示、最後波次、勝敗及返場後階段 QB21；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 2、3、4、5、8；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65800 利劍與鐵拳的交鋒，核對 seq 1 kill，目標 1004225。核對入口提示、最後波次、勝敗及返場後階段 QB22；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65801 納爾札爾雙劍，核對 seq 2 kill，目標 2001435、2001455。核對入口提示、最後波次、勝敗及返場後階段 QB23；核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65821 最強劍術士之路，核對 seq 0 accept，目標 1002277。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65822 持劍在手，核對 seq 1 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65824 折斷長槍的劍光，核對 seq 1 kill，目標 1002296。核對入口提示、最後波次、勝敗及返場後階段 QB19；量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 4、8；量測仍缺的完成事件，缺欄位；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65846 壓制戰場的斧術士，核對 seq 0 accept，目標 1000926。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65847 壓制戰場的斧術士，核對 seq 2 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65848 豪邁的大斧，核對 seq 1 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65849 豪傑的試練與責任，核對 seq 3 interact-eobj，目標 2001480、2001480、2001481、2001481、2001482、2001482、2001493。核對入口提示、最後波次、勝敗及返場後階段 QB25；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、5、6、7、8、9、10、13、15、16、17、18、19、20、22、24、25；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65850 斧術的基石，核對 seq 1 kill。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65851 斧術的基石，核對 seq 1 kill。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65852 斧刃之聲，核對 seq 2 kill，目標 2000288。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、4、6、7、9；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65853 移動山脈庫加塔，核對 seq 5 kill，目標 2000289、2000290。核對入口提示、最後波次、勝敗及返場後階段 QB26；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、2、4、5、8、11；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65854 突破阻隔，核對 seq 0 accept，目標 1000927。核對入口提示、最後波次、勝敗及返場後階段 QB27；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65855 斬斷宿怨之日，核對 seq 3 kill，目標 2000296。核對入口提示、最後波次、勝敗及返場後階段 QB28；量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、2、3、12；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65880 瀕臨深淵的咒術士，核對 seq 0 accept，目標 1002279。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65881 瀕臨深淵的咒術士，核對 seq 2 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65882 釋放破壞的衝動，核對 seq 1 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65883 迫近之危，核對 seq 2 interact-eobj，目標 2001468、2001468。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 2、3；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65884 凋零之危，核對 seq 2 kill。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、2、5；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65885 凋零之危，核對 seq 2 kill。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 5；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65886 狂猛之危，核對 seq 4 wait-at-location，目標 2001470。核對入口提示、最後波次、勝敗及返場後階段 QB40；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 2、3、4、5、6、7、8；量測仍缺的完成事件，缺欄位；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65887 圍困之危，核對 seq 3 investigate，目標 1002322、1002323、1002324。核對入口提示、最後波次、勝敗及返場後階段 QB41；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、3、11、13；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65888 射向深淵的光，核對 seq 3 deliver-item，目標 1001708。核對入口提示、最後波次、勝敗及返場後階段 QB42；記錄同場事件開始及實際場景號，優先互動 2、3、4；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65889 膽小之人的勇氣，核對 seq 1 deliver-item，目標 1004070、1004096、1004094。核對入口提示、最後波次、勝敗及返場後階段 QB43；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 16；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65974 功勳卓越之人，核對 seq 2 kill，目標 2000963、2000963。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、7、9、10、12、15；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65975 勇氣的證明，核對 seq 1 interact-eobj，目標 2000924、2001842。核對入口提示、最後波次、勝敗及返場後階段 QB9；核對入口提示、最後波次、勝敗及返場後階段 QB10；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1；量測仍缺的完成事件，缺欄位；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65976 心為森所惑，核對 seq 0 accept，目標 1000692。核對入口提示、最後波次、勝敗及返場後階段 QB56；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65977 領悟自然，核對 seq 1 kill，目標 2000899。核對入口提示、最後波次、勝敗及返場後階段 QB17；核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65987 如何加入巴術士行會，核對 seq 0 guild-join-dialogue，目標 1000895。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65988 戰場上的謀略，核對 seq 0 accept，目標 1000895。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65989 戰場上的謀略，核對 seq 2 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65990 魔導書與魔紋，核對 seq 1 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65991 創造現實的魔紋，核對 seq 1 kill。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 4；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65992 策劃戰術的關鍵，核對 seq 1 kill。核對入口提示、最後波次、勝敗及返場後階段 QB50；記錄同場事件開始及實際場景號，優先互動 2；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65993 策劃戰術的關鍵，核對 seq 1 kill。核對入口提示、最後波次、勝敗及返場後階段 QB50；記錄同場事件開始及實際場景號，優先互動 2；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65994 淒慘的臨檢戰術，核對 seq 2 kill，目標 2001896、1005211。核對入口提示、最後波次、勝敗及返場後階段 QB51；量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、9；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65995 固執的夾擊戰術，核對 seq 6 wait-at-location，目標 2002010。核對入口提示、最後波次、勝敗及返場後階段 QB52；量讀條取消、成功與不同實例計數；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65996 灑脫的佯攻戰術，核對 seq 3 interact-eobj，目標 2001892、2001893、2001894。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、2、4、5、6、14；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|65997 巴術最高級命題的證明，核對 seq 1 deliver-item，目標 1005251。核對入口提示、最後波次、勝敗及返場後階段 QB53；記錄同場事件開始及實際場景號，優先互動 9、17；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66068 疾風迅雷的格鬥士，核對 seq 0 accept，目標 1001286。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66069 疾風迅雷的格鬥士，核對 seq 2 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66089 一擊，核對 seq 1 kill。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66090 堅若磐石，核對 seq 1 interact-eobj，目標 2001280、2001281、2001282、2001283、2001285。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66091 疾風迅雷，核對 seq 1 interact-eobj，目標 2001718、2001718、2001719、2001719、2001720、2001720、2001721、2001721、2001722、2001722、2001514、2001515、2001516、2001517、2001518。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、3、4、5、6、7、8、9、10；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66094 鬥魂不再，核對 seq 1 kill。核對入口提示、最後波次、勝敗及返場後階段 QB30；量讀條取消、成功與不同實例計數；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66098 點燃鬥魂，核對 seq 2 kill，目標 2001389、2001389、2001390、2001390、2001391、2001391。核對入口提示、最後波次、勝敗及返場後階段 QB31；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66102 烈火光明星，馳騁奔流星，核對 seq 3 interact-eobj，目標 2001522、2001522、2001523、2001523、2001524、2001524、2001525、2001525。核對入口提示、最後波次、勝敗及返場後階段 QB32；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 3、4、5、6、7、8、9、10；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66103 拳聖，核對 seq 2 kill。核對入口提示、最後波次、勝敗及返場後階段 QB33；核對入口提示、最後波次、勝敗及返場後階段 QB34；記錄同場事件開始及實際場景號，優先互動 5；量測仍缺的完成事件，缺欄位；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66121 傳說中的戰技，核對 seq 2 investigate，目標 1007067、1004349、1006550。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 4、5、6；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66234 疾風迅雷，核對 seq 1 interact-eobj，目標 2001798、2001798、2001799、2001799、2001800、2001800、2001801、2001801、2001790、2001791、2001792、2001793、2001794、2001795、2001802、2001802。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、3、4、5、6、7、8、15、16、25；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66585 責任與使命，核對 seq 2 investigate，目標 2002300、1006763。核對入口提示、最後波次、勝敗及返場後階段 QB66；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66586 破壁，核對 seq 2 kill，目標 2002301、2002302、2002303、2002304、2002305、2002306。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 3；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66587 原始熔岩，核對 seq 2 kill，目標 2002307。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、7；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66588 英雄巡禮，核對 seq 1 kill，目標 2002308、2002309、2002310。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66589 較量，核對 seq 1 kill，目標 2002312、2002319。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66590 頂級戰士，核對 seq 0 accept，目標 1006746。核對入口提示、最後波次、勝敗及返場後階段 QB67；記錄同場事件開始及實際場景號，優先互動 1、4；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66591 自由騎士的誓約，核對 seq 2 kill，目標 2002344。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 3、4；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66592 敬仰的背影，核對 seq 1 kill，目標 2002346。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66593 失望、憤怒、責任，核對 seq 1 kill，目標 2002347。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66594 勾心鬥角，核對 seq 1 kill，目標 2002348、2002349、2002350、2002351。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66595 各懷異心，核對 seq 1 wait-at-location，目標 2002356。核對入口提示、最後波次、勝敗及返場後階段 QB68；量讀條取消、成功與不同實例計數；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66596 高舉騎士的聖劍，核對 seq 2 enter-area，目標 2002359、2002714。核對入口提示、最後波次、勝敗及返場後階段 QB69；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66597 亡國的雷鳴，核對 seq 2 interact-eobj，目標 2002439、2002439。核對入口提示、最後波次、勝敗及返場後階段 QB70；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 2、3、4；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66598 藍色的戰場，核對 seq 1 kill，目標 2002441、2002441。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 3；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66599 不和的旋律，核對 seq 2 kill，目標 2002443、2002443。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 5；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66600 脈輪的波紋，核對 seq 1 kill，目標 2002445、2002445。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 3；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66601 無明的內地，核對 seq 2 interact-eobj，目標 2002548、2002447、2002448。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 10；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66602 廢王的回歸，核對 seq 1 enter-area，目標 2002449、2002450。核對入口提示、最後波次、勝敗及返場後階段 QB71；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66603 龍眼，核對 seq 5 kill，目標 2002420、2002422。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 3、5、7；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66604 戰神之槍，核對 seq 1 kill，目標 1007856。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66605 無法抹消的爪痕，核對 seq 1 kill，目標 1007857。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66606 雙龍邂逅，核對 seq 1 wait-at-location，目標 2002423。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66607 邪龍之聲，核對 seq 1 kill，目標 2002425。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66608 蒼天之龍騎士，核對 seq 1 enter-area，目標 2002426。核對入口提示、最後波次、勝敗及返場後階段 QB72；量讀條取消、成功與不同實例計數；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66609 罪人的低語，命運的神諭，核對 seq 1 kill，目標 2002533。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 2、3、4；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66610 預言的時刻，獻祭的鮮血，核對 seq 1 kill，目標 2002534。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 2、3；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66611 他鄉的知己，異族的友人，核對 seq 3 kill，目標 2002535。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 8、9、20、21；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66612 勸誘的迷霧，陰沉的門扉，核對 seq 1 interact-eobj，目標 2002433。核對入口提示、最後波次、勝敗及返場後階段 QB73；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、3；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66613 求索的旅途，綢繆的出路，核對 seq 1 interact-eobj，目標 2002434、2002434、2002435、2002435、2002436、2002436。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、2、3、4、5、6、13、14；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66614 黑魔的引導，法師的真實，核對 seq 2 enter-area，目標 2002438。核對入口提示、最後波次、勝敗及返場後階段 QB74；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66615 偉人的後繼者，核對 seq 0 accept，目標 1000692。核對入口提示、最後波次、勝敗及返場後階段 QB75；記錄同場事件開始及實際場景號，優先互動 1；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66616 森林的哀嘆，核對 seq 1 kill，目標 2002392、2002393。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66617 角尊的榮譽，核對 seq 2 kill，目標 2002394、2002395。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66618 偉人的足跡，核對 seq 1 interact-eobj，目標 2002396、2002396、2002397、2002397、2002398、2002398。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、2、3、4、5、6、8、14、15；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66619 惡徒的報應，核對 seq 3 kill，目標 2002403、2002407。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 1、2；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66620 鎮撫的儀式，核對 seq 1 interact-eobj，目標 2002408、2002526。核對入口提示、最後波次、勝敗及返場後階段 QB76；量讀條取消、成功與不同實例計數；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66621 詩與弓交織的旋律，核對 seq 3 interact-eobj，目標 2002364。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 2、3、5；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66622 弓兵的戰歌，核對 seq 1 kill，目標 2002366。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66623 光陰神的境地，核對 seq 1 kill，目標 2002365。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66624 罪孽深重的愚者，核對 seq 1 interact-eobj，目標 2002367、2002367。核對入口提示、最後波次、勝敗及返場後階段 QB77；量讀條取消、成功與不同實例計數；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66625 渴求淨罪之地，核對 seq 1 interact-eobj，目標 2002527、2002528、2002529、2002530。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66626 生命的讚歌，核對 seq 1 interact-eobj，目標 2002373、2002373。核對入口提示、最後波次、勝敗及返場後階段 QB78；量讀條取消、成功與不同實例計數；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66627 業火的召喚，核對 seq 0 accept，目標 1000909。核對入口提示、最後波次、勝敗及返場後階段 QB79；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66628 大地的召喚，核對 seq 0 accept，目標 1006756。核對入口提示、最後波次、勝敗及返場後階段 QB80；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66629 黑色召喚士的暗影，核對 seq 1 kill，目標 1006788。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66630 亞拉戈裝束，核對 seq 1 investigate，目標 1006725。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66631 烈風的召喚，核對 seq 0 accept，目標 1006756。核對入口提示、最後波次、勝敗及返場後階段 QB81；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66632 邪道與正道，核對 seq 1 investigate，目標 1006793。核對入口提示、最後波次、勝敗及返場後階段 QB82；量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 5；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66633 被遺忘的學問，核對 seq 0 accept，目標 1000895。核對入口提示、最後波次、勝敗及返場後階段 QB83；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66634 找回失去的記憶，核對 seq 1 interact-eobj，目標 2002379、2002380、2002381、2002382。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 6；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66635 現實化的怨恨，核對 seq 0 accept，目標 1006757。核對入口提示、最後波次、勝敗及返場後階段 QB84；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66636 還原古代設計，核對 seq 1 kill，目標 2002715、2002385。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 12；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66637 軍事學治療法，核對 seq 2 kill，目標 1007844、1007843、1007842、1007841、1007840。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66638 新時代的學者，核對 seq 0 accept，目標 1006757。核對入口提示、最後波次、勝敗及返場後階段 QB85；記錄同場事件開始及實際場景號，優先互動 1；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 quest-battles/<QB>.json 的 entry／adaptedProposal 及對應任務 steps；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66639 黃玉的魔紋，核對 seq 0 accept，目標 1000909。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66655 復甦的上古武器（勇悍斧），核對 seq 1 interact-eobj，目標 2002491。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66656 復甦的上古武器（無鋒劍柯塔納），核對 seq 1 interact-eobj，目標 2002492。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66657 復甦的上古武器（釋法來），核對 seq 1 interact-eobj，目標 2002493。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66658 復甦的上古武器（穿心槍蓋博爾格），核對 seq 1 interact-eobj，目標 2002494。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66659 復甦的上古武器（星塵杖），核對 seq 1 interact-eobj，目標 2002495。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66660 復甦的上古武器（酒神杖），核對 seq 1 interact-eobj，目標 2002496。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66661 復甦的上古武器（月神之弓），核對 seq 1 interact-eobj，目標 2002497。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66662 復甦的上古武器（綠瞳列傳），核對 seq 1 interact-eobj，目標 2002498。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|66663 復甦的上古武器（萬辭全書），核對 seq 1 interact-eobj，目標 2002499。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|67115 復甦的上古武器（吉光），核對 seq 1 interact-eobj，目標 2003951。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|67207 再會石綠湖，核對 seq 2 kill，目標 2005518。量讀條取消、成功與不同實例計數；核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|67214 塵封的禁書，黑色的秘術，核對 seq 0 accept，目標 1006752。核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|67225 飛躍極限，核對 seq 1 kill，目標 2005704、1013437。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|67249 一路向西，核對 seq 4 kill，目標 1014207。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|67255 不淨之物，核對 seq 3 kill，目標 2005852、1013605。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 4、5；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|67562 全新的脈輪，核對 seq 3 kill，目標 1013977。核對自然生成、死亡及重進區行為；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|67568 尋找聖劍，核對 seq 3 kill，目標 2005978、2005977。核對自然生成、死亡及重進區行為；記錄同場事件開始及實際場景號，優先互動 10；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 spawn-groups-e25d.json 的 questId／seq／levelRow；scenes/<任務>.json 的 interactions[].headScene／playPlan；職業來源表的 requirements 及 rewards，對照角色更新。|
|職業|67636 亞拉戈的遺物，核對 seq 0 accept，目標 1006756。量讀條取消、成功與不同實例計數；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|65630 禍起沙斯塔夏，核對 seq 3 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|65632 聖堂中的陷阱，核對 seq 3 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|65893 滴水之恩，核對 seq 1 deliver-item，目標 1010809。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|65894 挑戰未知的工匠，核對 seq 1 deliver-item，目標 1006971。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|65895 激情與夢想，核對 seq 1 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|65896 慈母手中物，核對 seq 1 deliver-item，目標 1006981。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|65966 古堡凶影，核對 seq 3 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|65967 血染古神殿，核對 seq 3 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66060 超越幻想，究極武器，核對 seq 2 instance-entry，目標 2002544。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66211 挑戰沙斯塔夏之人，核對 seq 3 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66233 日影地修練所的邀請，核對 seq 0 accept，目標 1005021。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66236 我的專屬陸行鳥（雙蛇黨），核對 seq 1 deliver-item，目標 1000136。記錄同場事件開始及實際場景號，優先互動 3；量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66237 我的專屬陸行鳥（黑渦團），核對 seq 1 deliver-item，目標 1001027。記錄同場事件開始及實際場景號，優先互動 3；量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66238 我的專屬陸行鳥（不滅隊），核對 seq 1 deliver-item，目標 1001978。記錄同場事件開始及實際場景號，優先互動 3；量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66300 埋在聖堂中的疑惑，核對 seq 0 accept，目標 1005021。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66406 古神殿的陰影，核對 seq 0 accept，目標 1006340。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66457 獻給親愛的戰友，核對 seq 1 interact-eobj，目標 2001019、2001019。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1；量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66515 調查澤梅爾要塞，核對 seq 0 accept，目標 1006382。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66550 黃金之谷，核對 seq 0 accept，目標 1005021。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66572 賢者行軍行動，核對 seq 3 interact-eobj，目標 2002252。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 4；量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66664 來自北方的協助請求（黑渦團），核對 seq 2 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66665 來自北方的協助請求（雙蛇黨），核對 seq 2 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66666 來自北方的協助請求（不滅隊），核對 seq 2 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66667 黃金谷掃蕩作戰（黑渦團），核對 seq 2 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66668 黃金谷掃蕩作戰（雙蛇黨），核對 seq 2 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66669 黃金谷掃蕩作戰（不滅隊），核對 seq 2 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66671 古堡惡靈，核對 seq 0 accept，目標 1005021。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66672 南方堡死戰，核對 seq 1 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66677 神秘地圖，核對 seq 1 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66718 埋沒聖堂的尋石之旅，核對 seq 2 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66744 魅惑航路的歌聲，核對 seq 0 accept，目標 1005525。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66751 食人莊園，核對 seq 0 accept，目標 1005523。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66752 逝於銅鈴銅山，核對 seq 0 accept，目標 1005524。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66925 腐朽魔都，核對 seq 0 accept，目標 1000692。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66946 挑戰日影地修練所，核對 seq 0 accept，目標 1005524。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|66947 再次陷入困境的盟友，核對 seq 0 accept，目標 1006975。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|67060 靈殿昏暗的深處，核對 seq 1 interact-eobj，目標 2004329。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號，優先互動 1、3；量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|67061 夙願得償，核對 seq 3 instance-entry。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|67062 霧過天晴破艦島，核對 seq 3 instance-entry，目標 2004334。量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
|其他|67096 培育陸行鳥的秘訣，核對 seq 1 interact-eobj，目標 2004432、2004433、2004434、2004435、2004436。量讀條取消、成功與不同實例計數；記錄同場事件開始及實際場景號；量測仍缺的完成事件，能力還沒對應；核對職業限制、前置、獎勵與解鎖|同場確認正確目標、完成條件與更新後的階段；失敗先查 steps[].targetEobj 及對應區域 npcs 表；scenes/<任務>.json 的 interactions[].headScene／playPlan；E25d stepsTyped、原生 Quest ToDo 與階段表；職業來源表的 requirements 及 rewards，對照角色更新。|
