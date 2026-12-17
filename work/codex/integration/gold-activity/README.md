# 金碟機台的離線計時練習

**六種機台、十二個位置可在隔離的活動路由測試。** [練習模組](SaucerArcadePracticeActivity.cs)只接收開始、按鍵、查詢與離開。全程使用伺服器的單調時鐘、角色、任務與位置。練習不讀取或建立角色檔，不扣入場費，不寫入任何貨幣、成就或獎勵。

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

供主程序整合的單一檔案為 `SaucerArcadePracticeActivity.cs`。把它放在 `Reimagined.OriginalFront`，在[活動註冊](../../../../src/Reimagined.OriginalFront/BridgeServices.cs)加入 `activities.Register(SaucerArcadePracticeActivity.Attach(ctx))`。可將 `saucer-practice-op` 列入停用時的回覆清單。若宿主重用同一連線物件，在區域切換或登出時呼叫該實例的 `Reset()`，避免角色離開、折返而中途沒有任何操作。註冊以後仍必須有下列條件。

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

## 重驗

在專案根目錄依序執行。使用現有 SDK 與本機套件來源，每次建立獨立的 `work/e27/suite/results/arcade-practice-<識別碼>`。測試角色只在記憶體中，沒有角色儲存服務。

```powershell
& ./work/codex/integration/gold-activity/check.ps1
& ./work/codex/integration/gold-activity/check.ps1 -ServerV2
```

若主程序已經接入同名檔案，在上述命令加上 `-MainHost` 可直接引用主樹版本。這仍只驗活動路由及規則，未開啟監聽或登入遊戲。

2026-12-17，預設版與 ServerV2 各通過 5,876 項斷言，建置皆零警告、零錯誤。八組各八次並行按鍵共計八次得分。八個相同開局要求只開始一次。驗過十二個位置、等級邊界、三種難度、兩軸先後、截止前一毫秒、到時拒絕、換機台、換角色、重新掛載、偽造分數、改動驗證表與角色全量內容保持不變。

## 實機待核對

[144 區的地形缺口](../saucer-counter-flow/README.md)仍待處理，測試使用合成場地狀態。這輪不需要玩家測試。等能自然進場且已有互動入口，再確認每種機台是否能操作一次、按鍵與畫面判定是否一致、顯示的時限和金額，及中途離場後是否正確清除狀態。
