# 70057 賢者行軍行動

僅供離線驗證。正式目錄未接入，沒有生成敵人或向用戶端送出通關。route.py 不帶參數時只在記憶體核對投影。既有演練邏輯已移至 src/Reimagined.Runs/CastrumPhaseRules.cs。PhaseRules.cs.inc 保留測試輸入與規則檢查。ArrChase 執行獨立驗證，ArrCities 使用隔離任務表，將合成事件送進 ReplayCastrum5060，沒有開放前端指令。

## 離線交易

只有符合前置、任務階段、物件和回區定義的試驗資料可進入重播。每次演練以交易編號區分場次，事件序號從 1 連續遞增。整批驗完且最後一筆確認存活才從第 3 段推進至第 4 段。一般的布林勝利回報會被拒絕。核對同筆交易重送取得原收據、變更內容引發 operation-conflict、新交易不能重複推進。交易編號和合成事件僅供離線檢查，無法證明實際戰果的來源。

執行 tools/suite/run.py fast --parallel-offline --only ArrCities,ArrChase,Quests,registration-audit,arr-status,arr-worker-errors。三組工作程序中，各自的烏爾達哈路線有六種順序，主程序檢查 18 筆收據齊全且未重複。

## 本機證據

- data/original-client/duties/e27-2x-b/865.json 第 55 至 147 行。33402 盾、33405 增援、33414 至 33417 束縛與火焰，33420 至 33422 依序指向首領、部下、首領。865 是內容條件，戰果鍵用 InstanceContent 5060。
- data/story/scenes/70057.json 場 7 提示，場 8 含過場 262，場 11 含 294 和 264。沒有證明 262 對應哪個戰鬥時點。不得直接把播放場 8 當成勝利。
- 依提供的流程，單挑後先清增援，強化首領受傷後等待轉場訊號，再於束縛中擊倒。最後檢查仍存活才承認成功。失敗停在第 3 段，重試成功才進第 4 段，回 140 再接後續。結尾存活檢查是本次測試條件，尚未實測。

## 假設及待驗

[社群攻略](https://ffxiv.consolegameswiki.com/wiki/Operation_Archon) 的四名增援僅作測試槽位，驗證所有 24 種順序。該攻略與 [Thonky](https://www.thonky.com/final-fantasy-xiv/quests/operation-archon) 均描述束縛時持續輸出，未確認要連打按鈕。保留此差異，不加入強制連打條件。

六個未結束狀態分別測試死亡、逾時、放棄。另測跨場、重複事件、提前結算和結尾陣亡。測試血量、保留最後一點血、增援槽號都不代表台服數值。仍需確認實際敵人位置和身分、盾與範圍技、轉場觸發及血量、束縛提示、演出結束與任務更新的先後順序。
