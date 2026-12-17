# 蒼天兩項三點調查的離線索引

**已核對 6 個互動點、11 個敵人擺放位置。兩項任務的原始定義仍未標記完成，沒有實機驗證。** [sites.json](sites.json) 僅存數字。選取 67128 並開啟完整條件時，[伺服器](../../../../src/Reimagined.Runs/ExpansionQuestTrials.cs) 會比對摘要及四筆敵人位置。67120 未開放。本目錄檢查僅核對靜態資料，不讀角色。

## 重驗

在專案根目錄使用專案原有的 Python，執行下列命令。預設唯讀，無需網路、遊戲、監聽或角色檔。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/codex/integration/expansion-sites/verify.py --check --self-test
```

[verify.py](verify.py) 重新交叉比對任務、場景、地點、生成點、模型及舊有的事件組推導。[fingerprints.json](fingerprints.json) 記錄 16 份本機來源及索引的 SHA-256，移除 UTF-8 BOM 並統一為 LF 後計算。完整檔案有其他更動也會通知。核對變動後才用 `--write` 取代 `--check` 重新產生兩份 JSON。線上參照由人工查對，不在本機指紋內。

## 位置與計數

兩項任務的查點階段均為 `seq=2`。總目標是 `UI8AH=3` 個完成地點。下表按監聽列順序排列，不限制玩家進入順序。每列依序記錄互動物件 ID、擺放 ID、第一個監聽列、分組計數與敵人擺放 ID。

|任務／區域|物件 @ 擺放|列|分組上限|敵人擺放 → BNpcBase|場景|
|---|---|---:|---|---|---|
|67120／397|2005403 @ 5856575|2|BL 2|5856610、5856611 → 4376|候選 5|
|67120／397|2005404 @ 5856576|5|AL 3|5856612、5856613、5856614 → 4376|候選 11|
|67120／397|2005405 @ 5856577|9|BH 2|5856615、5856616 → 4376|候選 19|
|67128／401|2005409 @ 5857517|2|BL 2|5857532 → 4381，5857533 → 4382|5|
|67128／401|2005410 @ 5857520|5|BH 2|5857535 → 4380，5857536 → 4382|11|
|67128／401|2005411 @ 5857522|8|AL 1|無，僅核對互動|17|

- 67120 的 [任務目標](../../../../data/story/msq/quests/67120.json) 列出 5856578–5856580，型別 51 表示搜尋範圍。實際點位由 [397 的互動物件](../../../../data/original-client/npcs/397.json) 中 `QST_HeaVna105` 層的三個唯一物件確認。67128 的 [任務目標](../../../../data/story/msq/quests/67128.json) 型別 45 可直接與 [401 的互動物件](../../../../data/original-client/npcs/401.json) 交叉比對。
- 敵人歸屬先對照目標順序、事件條件、監聽列及擺放 ID，再查 [397](../../../../data/original-client/e27-xter-hw/spawns/397.json) 與 [401](../../../../data/original-client/e27-xter-hw/spawns/401.json) 的 `separate.levelSheet`。兩任務同組三維距離分別小於 6、23，其他組均大於 90。這些界線只用於偵測抄錯點，不能拿來設定仇恨距離。
- [67120](../../../../data/original-client/quests/e28-xdef-hw-1/67120.json) 與 [67128](../../../../data/original-client/quests/e28-xdef-hw-1/67128.json) 的階段總數可直接核對。[67128 事件](../../../../data/story/scenes/67128.json) 的第三點有 `SystemTalk`，並於 `AL >= 1` 時阻止重複互動。前兩組的 BL、BH 上限 2 來自[先前事件分析](../../hw-base/encounter-routes/verify.py#L13)保留的條件、常數和監聽順序。67120 同類來源見[查點分析](../../hw-base/patrol-search/verify.py#L63)。[舊整合檢查](../../takeover3/arr-crystal/check_patrol.py#L653)沿用同一組結果，[舊反例](../../takeover3/arr-crystal/PatrolObjects.cs.inc#L26)以合成觀測測試，兩者都無法獨立證明實機的寫入時機。

## 索引的可信度

- `progressCounter` 和 `counter` 使用本索引的數字代碼，AL 為 1、AH 為 2、BL 為 3、BH 為 4。`bit` 沿用舊證據中 1 起算的旗標序號。這些代碼不表示傳輸位移。
- 各 `*Evidence` 欄位使用 1 表示本機定義可直接核對，2 表示社群資料，3 表示推定，4 表示舊分析可重驗的分組和門檻。這些等級均未涵蓋實機。
- 67120 的 `order-dp` 僅填入 `candidateScene`，`scene=0` 表示尚未確認。67128 的 `order-exact` 已有靜態配對。六個場景的 `completesStep` 均為假。`talkToSecondStage` 只記錄第 1 階段場景 2 是否已定義轉入第 2 階段，67120 為 0，67128 為 1。兩者 `sourceComplete=0`。
- 67120 的任務文字巨集可對出唯一敵種 4376 對 3893。可另核[官方任務頁](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/a8a0d831dd9/)、[三點各 2、3、2 隻及任意順序](https://www.thonky.com/final-fantasy-xiv/quests/work-in-progress)和[敵人等級 50](https://ffxiv.consolegameswiki.com/wiki/Icicle_Sprite)。
- 67128 的 [官方任務頁](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/6e8692318d9/)可確認任務。[流程](https://www.thonky.com/final-fantasy-xiv/quests/meeting-the-neighbors)先列第一點，再到無敵人的第三點，最後列第二點。[地點和等級](https://ffxiv.gamerescape.com/wiki/Category%3AGenus%3AVanu_Vanu)顯示兩組各有一隻相同的敵人，與本機重複出現的 4382 吻合。配合[社群名稱表](https://finalfantasy.fandom.com/wiki/Final_Fantasy_XIV_enemies/Spoken)推定 4381 → 3895、4380 → 3896、4382 → 3897。該表未直接列出對應的 Base，[本機綁定](../../../../data/story/msq/enemy-bindings.json)也缺少 Name ID，故 `nameEvidence=3`。兩任務敵人等級 50 均採社群值。
- `model` 來自本機綁定的 `identityEvidence`。`registeredModel` 另查[顯示表](../../../../data/original-client/bnpc-models.json)。若為 0，[前端](../../../original-client-run/bridge_front.py#L3875)可能退回模型 0，需驗證外觀。

## 反例與待驗條件

`--self-test` 在記憶體注入 38 個反例，逐一核對拒絕原因並還原。涵蓋錯誤前置、誤用搜尋圈、跨點擺放、同 Base 異擺放、計數欄位對調、把無敵人的點補怪、場景誤當結算及推定名稱誤當本機證實。

[66537 的結算](../../../../src/Reimagined.Runs/ClientQuests.cs#L2139)僅適合參考「先驗證物件與實例、依擺放 ID 去重、整組打完才加一點」。該任務有專屬物品 2000766、UI8DH、五點和其他旗標，不能直接套入。此索引本身不執行結算。

後續先用合成資料測六種訪問順序、未互動擊殺、重送、異場次、空點取消與斷線重試。待主機接線後，實機各一輪確認進入第 2 階段的對話、三處實際事件及名稱外觀、整組完成後的進度、回報與領獎。67128 優先試無敵人點先行，檢查沒有提前通關。留下同一場次的畫面、操作與主機狀態才計入通過。
