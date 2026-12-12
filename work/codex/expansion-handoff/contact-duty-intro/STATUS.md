# 三項主線接取到第一場副本入場

基準 4ddda22。**MEASURED-static** 三個發放位置、首個副本的任務階段與本機回呼可以交叉核對。68025 的開放提示指向另一個討伐戰，不能據此開放或判定入場。三個任務的實際轉段與入場均為 **OPEN**。本目錄只產生資料，未註冊服務或啟動遊戲，未讀存檔。勝利後接續沿用 [duty-return](../duty-return/STATUS.md) 與後續層。

|任務|前置任務與等級|發放角色／Level／地區|接受場景與指令位置|入場段／InstanceContent／CFC／地區|
|---|---|---|---|---|
|67152 武神降臨|67151、53|1012638／5856632／398|1 @ 15|3／20031／86／432|
|68025 豪神須佐之男|68024、63|1019985／6836816／613|1 @ 180|2／20046／243／674|
|68719 開戰之時|68718、70|1026823／7739100／829|1 @ 35|1／64／611／1174|

## 原始回呼與位置

三筆 Quest 的 ClassJobCategory0 均為 142，其他接取資格沿用專案檢查。對照 IssuerStart、IssuerLocation、ACTOR0、ENpcBase.ENpcData 與 Level，並從各區 LVB 的圖層集合核對 planevent.lgb 的 Include、物件種類、實例與位置。三份 OnScene00000 的 QuestOffer 在指令 3，成功與取消回傳 1 與 0。OnScene00001 呼叫 QuestAccepted。場景存在與呼叫位置無法證明伺服器發送順序或進度已落盤。

- **67152** 的 IsAcceptEvent 從 SEQ_1 開始，沒有第 0 段的發放者條件。第 1 段玩家地區事件走 5020000，要求物件種類 1 的玩家在 462 且第 1 旗標為假。5857232 是 Type 40，不能代替抵達回報。第 2 段回呼指令 41 以實例比 EVENTRANGE0。對應監聽列 2 的條件 3、值 5857247，Level 為 Type 49、物件 5000000、EventId 67152。要求 UI8AL 小於 1 且第 1 旗標為假。GetTodoArgs 第二項顯示值讀 UI8AH，不能拿顯示值代替這項條件。場景 6 @ 33 的提示用 INSTANCEDUNGEON0，與第 3 段副本相符。
- **68025** 第 1 段監聽列 1 的 2007853 是寶物殿的門，EObj 原始欄 9 等於 68025。地區 613、Type 45、Level 6913792。任務文字 `quest/024/StmBda313_02489` 第 1、2、24 列皆有原始 EObj 引用，值 0x1EA32D。第 2 列提到須佐之男和任務搜尋器。IsAcceptEvent 與 IsAnnounce 都從 SEQ_0 跳到 SEQ_2，無第 1 段分支。原始回呼沒有使用 EOBJECT0 或 EVENTACTION0，場景 3 直接返回。不能以門的存在、點擊、任務中心 6913924 或事件動作 53 自動推進。須有宿主確認同次調查成功。
- **68025 的衝突** 在場景 4 @ 9。LogMessageContentOpen 用 INSTANCEDUNGEON0，查出 20004、CFC 59、292，對應真伊弗利特。IsAcceptDirectorResult 在第 2 段使用 INSTANCEDUNGEON1，與本機任務文字、ToDo 6843141 的地區及 CFC 243 雙向引用相符。兩者不可互換。
- **68719** 第 1 段已是第一場副本。場景 2 @ 18 的提示使用 INSTANCEDUNGEON0，和回呼相符。ACTOR1 的 1026958／7739195 在 621，不能取代發放者。68025 同樣有 ACTOR1 的 1019986／6836817，與發放者同在 613。
- **共同缺口** 68025 與 68719 的 ACTOR0 回呼在 SEQ_0 分支要求 UI8AL 小於 1、旗標 1 為假。QuestSystemDefine 第 0 列為 SEQ_OFFER，該表、EventSystemDefine、QuestDefineClient 都未提供 SEQ_0。第 0 段路線和 SEQ_0 符號的關係仍須宿主核實。不可因 ACTOR1 可互動而當成接取成功。

## 線索、驗證及實機邊界

R10 的 `modules/quest_execution/data/quest_progress_execution.jsonl.gz` 行 1617、2490、3184 對應原始腳本 SHA-256 與監聽列，官方進度驗證欄均為假。另核對 `modules/quests/data/route_steps.jsonl.gz` 行 8202–8205、12614–12616、15977–15978。三名發放者與門的參考位置距 Level 均小於 0.1。67152 第 1 個步行點距 5857247 中心小於表列半徑 10，第 2 個反而較遠，不推定觸發體積、次數或自動移動。DutyOptions.Enabled 依序為假、假、真，只描述參考路線。

執行 `py -3 -B -X utf8 work/codex/expansion-handoff/contact-duty-intro/verify.py`，檢查結果在 [verified.json](verified.json)。主工作線重跑核對三任務、五區八個原始物件與九步參考路線。實機須核實同一角色、任務和接取次序的接受、抵達、事件成功與實例分配。禁止用提示、地圖中心、回呼可接受或下一段監聽存在作為已進場的依據。
