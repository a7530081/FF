# 金碟機台的離線計時練習

**六種機台、十二個位置已接入正式主機，八條交通完成離線往返。** [練習模組](../../../../src/Reimagined.OriginalFront/SaucerArcadePracticeActivity.cs)只接收開始、按鍵、查詢與離開。伺服器決定時間、身分、任務資格和位置。練習不扣入場費，不發放貨幣、成就或獎勵。

## 已核對的部分

- [144 區的既有位置與計分表](../../systems/gold-saucer/round25-event/verified.json)有四種機台、各兩個位置。[原本的結算規則](../../../../src/Reimagined.Runs/RunService.SaucerArcade.cs)已能核對擺位、進球數與等級，原本沒有練習輸入。測試僅比對其中兩個純函式，不進行入場或結算交易。
- [388 區的既有位置與難度表](../../systems/gold-saucer/round25-challenge/verified.json)有兩種機台、各兩個位置。[原活動入口](../../../../src/Reimagined.OriginalFront/SaucerGamesActivityRules.cs)已有難度和機台檢查。練習維持原有三種難度、採掘次數和速度順序。
- [官方機台介紹](https://na.finalfantasyxiv.com/lodestone/playguide/contentsguide/goldsaucer/minigames/)可核對六種操作類型。[社群資料表](https://ffxiv.consolegameswiki.com/wiki/Gold_Saucer)與[操作說明](https://latetothepartyfinder.com/ffxiv-gold-saucer-minigames-guide/)只作時間及操作方向的交叉參考。台服的實際判定時間、價格與操作介面尚待確認。

|場地|機台列|兩個位置|練習規則|
|---|---|---|---|
|144|2359297 怪物投籃|5038690、5572104|30 秒，每次命中一分。零分、1 到 2、3 到 4、5 以上分為四級|
|144|2359298 莫古抓球機|5460148、5646183|15 秒先停橫軸、後停縱軸，區分大小球和未命中|
|144|2359299 強襲水晶塔|5460142、5646182|15 秒內一次，接近右端較高|
|144|2359300 重擊伽美什|5460149、5646184|15 秒內一次，接近中央較高|
|388|2359301 礦脈探索|6099249、6154928|60 秒，三種難度分別有 4、5、6 次機會|
|388|2359302 孤樹無援|6099247、6154927|60 秒，練習可揮 10 次，速度由快至慢|

**練習估值**　按鍵間隔 180 毫秒，計時表採 0 至 1000 的尺度。投籃目標隨機落在 200 至 800，容差 65。兩種打擊項目和採集練習的三級容差為 35、100、200。能量從 100 開始，按距離降低 100、40、15，歸零才通過。兩球的中心、半徑、速度、練習時限、週期及臨界值都是測試設定，不作台服實測值使用。無追加挑戰、加倍、週次或跨場延續。

## 主機介面

[正式活動註冊](../../../../src/Reimagined.OriginalFront/BridgeServices.cs)已接入計時練習與停用時的回覆。角色離開機台、換區、切換角色或中止事件時清除練習票。成功開始練習才會接替另一項活動，查詢和錯誤輸入不會影響桌遊。

1. `OF_SAUCER`、`OF_SAUCER_GAMES`、`OF_SAUCER_PRACTICE` 三個開關都等於 1，兩份驗證表的內容摘要相符。預設關閉。
2. 角色與操作來源一致，位置、角色紀錄及領獎紀錄都已完成 65970。不得處於戰鬥、副本、換區、坐騎、死亡回程、其他活動或付費遊戲中。
3. 伺服器座標恰好在一個機台四公尺內。四公尺沿用現有練習的工程容差。角色或區域異動、失去資格、計時倒退時，立即放棄該次練習。
4. 這個入口屬於現有的本機 [ActivityRouter](../../../../src/Reimagined.OriginalFront/ActivityRouter.cs)，不變更用戶端封包。所有動作帶 `type=saucer-practice-op`、非負整數 `ctx` 及 `op`，回覆為 `saucer-practice-result`。除下表外不接受自填分數、目標、費用、時間、身份或座標。

|操作|可加欄位|效果|
|---|---|---|
|`status`|無|附近機台發出十秒有效的開始票。進行中回傳剩餘時間、指針、上一擊與目前有效票。到時回傳一次終局。|
|`start`|`ticket`，388 另需 `difficulty` 0 至 2|消耗開始票，按伺服器時間開始計時。|
|`hit`|`ticket`|以按鍵抵達的時刻計算命中。未結束時更換有效票，結束後舊票失效。超時按鍵會被拒絕並附上已截止的結果。|
|`leave`|`ticket`|放棄當局，所有舊票失效。|

## 交通和回程

[八條交通](routes.json)沿用原本的 [city-flight](../../../../src/Reimagined.Runs/RunService.Travel.cs)。主機在 [WithFlight 前](../../../../src/Reimagined.OriginalFront/Program.cs) 掛入[驗證過的櫃台](../../../../src/Reimagined.Runs/TravelCatalog.Saucer.cs)，根據目前角色的位置、任務和餘額決定是否可以移動。[地形檢查](../../../../src/Reimagined.OriginalFront/SaucerFlightRoutes.cs)要求兩區與三城全都存在，落點附近兩公尺內可站立且不在換區觸發範圍。四組去回程一次生效。回程任一筆缺少，整組不開放。

|出發地|目的地|Warp 列|費用|落點|
|---|---|---|---|---|
|128、130、132|金碟 144|131179、131180、131181|免費|5649379|
|金碟 144|128、130、132|131182、131183、131184|120、0、120 Gil|4103399、4103339、4103382|
|金碟 144|陸行鳥廣場 388|131177|免費|5448900|
|陸行鳥廣場 388|金碟 144|131178|免費|5448873|

- [既有交通資料](../../../../data/original-client/travel/warps.json)的 131178 沒有對應 NPC。[原 388 表](../../../../data/original-client/npcs/388.json)也缺少守梯人。只在開關生效時於記憶體補入 1010489、擺位 5584191。以本機 ENpcBase、ENpcResident、Level、Warp、WarpCondition 和 w1ed 場景標記交叉比對，保留原檔。
- 利姆薩與格里達尼亞的回程位置未列在目前兩份場景標記。兩筆都由本機 Level 類型 40 與兩條既有城際航線的座標、朝向交叉核對，另外檢查實際碰撞地面。未放寬其他地區。
- 兩端皆須啟用 `OF_SAUCER=1`、`OF_EXPANSION_TERRAIN=1`、`OF_SAUCER_TRAVEL=1`、`OF_CITY_FLIGHT=1`。關閉事件或交通仍會阻擋。交易另需 `OF_CITY_FLIGHT_CONFIRM=1`，預設只詢價。原有 `OF_LOCAL_SERVICES=systems` 只包含金碟與遊戲相關的部分開關，單獨使用不會開放新航線或練習。毋須啟用其他 ARR 區域。
- 本機 WarpCondition 29 要求 65970。主機要求三城進金碟及前往 388 需同時具有完成和領獎紀錄。前往 388 的額外限制屬本機保守設定。回程保持原費用與無任務限制，餘額不足仍可免費返回烏爾達哈。

## 重驗

使用專案既有 SDK 與本機套件來源，在獨立的 `work/e27/suite/results/arcade-practice-<識別碼>` 新建測試資料。純規則測試使用記憶體，主機測試使用新建的合成角色。未讀玩家存檔、未開監聽或啟動遊戲。

```powershell
& ./work/codex/integration/gold-activity/check.ps1
& ./work/codex/integration/gold-activity/check.ps1 -MainHost
& ./work/codex/integration/gold-activity/check.ps1 -Terrain
& ./work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 ./work/codex/integration/gold-activity/verify_routes.py --sheets
& ./work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 ./work/codex/integration/gold-activity/check_routes.py
```

2026-12-17 離線結果如下。以下斷言與場景有重疊，不能相加作為進度。

- 純機台 5,908 項，涵蓋十二處擺位、三種難度、兩軸順序、截止時間、離場、重送和偽造分數。八組各八次並行按鍵，每組只有一次得分。
- `-MainHost` 通過 6,359 項，使用原有地形設定，144 和 388 未掛載時僅在測試內指定場地，檢查練習切換、角色切換及清除舊票。
- `-Terrain` 載入正式地形與 systems 組合。驗收時另帶的舊參數 `-ServerV2` 僅供相容，不影響建置。共通過 6,493 項，包含上述機台、109 項獨立桌遊與 476 項主機檢查。八段依序走 130 → 144 → 388 → 144 → 128 → 144 → 132 → 144 → 130，使用實際櫃台與機台站位。合成角色 300 Gil 扣兩次 120 後剩 60，付費再搭被拒，免費回程正常。兌換與彩券櫃台各一次唯讀查詢，確認 MGP 與版本不變。拒絕最後一筆回程時，先前七筆不會被部分掛載。
- [前端離線測試](check_routes.py) 686 項，涵蓋八條金碟交通及六條原有城際航線。核對開關、地區、目標、取消、拒絕、過期與重送。[資料核對](verify_routes.py)通過八條航線與四組往返。`--sheets` 只在已有本機台服匯出表時使用，省略可核對專案資料。

## 實機待核對

[65970 前往遊樂園](../../../../data/original-client/quests/e27-side-thanalan/65970.json#L12)仍為 `HELD-ORDER`。原有任務表和 systems 設定都沒有載入此任務。130 區 1011565@5653978 和 1004433@4077455 都有任務連結，首尾互動與場景 3、6 的配對只有順序推斷。上面的合成角色已有任務完成和領獎紀錄，未證實新角色能自然進場。

待任務開通，優先核對一次烏爾達哈進場、廣場往返和免費離場。記錄原版是否會顯示詢問視窗、接受時的場景及回傳，以及回程守梯人是否可點。場景 0 與單一肯定值沿用既有推斷，實機尚待確認。機台目前接受主機練習輸入，原版操作視窗、實際判定時間、費用和派彩仍未驗證。
