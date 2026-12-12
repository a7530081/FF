# 70058 第 7 階段返回砂之家

**已靜態核對。** 玩家種類 1 的區域事件 5020000，在階段 7 只有目前區域為 212（砂之家）且任務旗標第 1 位為 false 才由 IsAcceptEvent 接受。IsAnnounce 對同一個區域事件一律回傳 true。因此可以先從區域切換、旗標與階段定位證據，再確認是否真的推進。提案預設關閉，僅投影兩個回呼的輸出，未寫入角色。

|來源|本機直接證據|
|---|---|
|原生常數|EventSystemDefine 第 428、476 列給出 5020000 與 PC 種類 1。QuestSystemDefine 第 7、24 列確認 SEQ_7＝7、SEQ_FINISH＝255。Quest 的 TERRITORYTYPE2＝212。|
|六個來源|Quest 監聽列 29–34 的階段都是 7。除了區域事件，IsAcceptEvent 接受 ACTOR2、ACTOR3、EOBJECT0、EOBJECT1、ACTOR5 五個 ID；五者中 IsAnnounce 只對 EOBJECT1（2012580）回傳 true。非玩家種類在此區域事件有獨立的接受分支，不能拿來證明玩家返場。|
|位置與回報者|目標索引 6 綁 Level 10107838，區域 212、類型 51、物件 0、半徑欄 3。玩家區域分支只檢查當前區域與旗標。索引 7 的完成階段是 255，綁同區 Level 4259227、類型 8、角色 1006692「敏菲利亞」，與 Quest.TargetEnd 及監聽列 35 相符。|
|回報場景|已註冊的 OnScene00036 在 PC 255 呼叫 QuestReward；第一個回傳值為假時跳到 PC 309，略過 PC 261 的 QuestCompleted 與 PC 284 的飛行提示。這是原生畫面腳本的條件。|
|R10|modules/quest_execution/data/quest_progress_execution.jsonl.gz 第 4523 行的腳本雜湊、七個監聽列與兩個位置對上台服資料。該列的伺服器推進驗收為 false。|

**離線重播。** `py -3 -B -X utf8 work/codex/expansion-handoff/ultima-return/verify.py` 會重新讀原生資料，逐條驗證兩個函式的分支與跳躍，在暫存副本套用 [觀察提案](return-observation.patch)。288 組來源、種類、區域與旗標組合通過；另測關閉、相鄰階段、同名舊任務與非法輸入。[雜湊、指令位置、原生列與世界座標](verified.json)

**待同場實測。** 由 Claude Code 記錄 CFC 867 勝敗後首次出現的角色階段、首次進入區域 212 時的旗標 1 與階段，以及向 1006692 交件前的階段。尚缺實際勝敗／取消如何導致 6→7、哪個事件導致 7→255。位置資料無法證明有效觸發半徑，接受回呼也未決定伺服器推進。
