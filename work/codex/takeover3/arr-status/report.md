# 2.0 任務狀態重算

正式 playable.json 有 **189** 筆。依 Play-Trial.cmd 明列開關，180 筆通過本身的能力門檻，其中 **46** 筆也通過靜態前置檢查。關閉專用開關時可達 37 筆。完整同場實機紀錄共 **4** 筆，含 65575、66104、66105、66130。這些數量不可相加。

|城市|正式前置圖連續可到|第一個阻擋|歷史重播或實機對照|
|---|---|---|---|
|烏爾達哈|第 3 站 66131|第 4 站 66207 未登記|舊 walker 用試驗名單完成 66207 才到 66086。第三場 66207 三名守衛與回報完成，仍有標記問題。|
|格里達尼亞|第 4 站 65737|第 5 站 65981 未登記，物件及任務戰鬥未通|第三場 65575 接取與回報均有紀錄，過場仍缺。|
|利姆薩|第 0 站|第 1 站 65643 僅試驗清單|第三場以 OF_QUEST_TRIAL=65643 完成交付，隨後 65644 已接受。不能據此開放正式路線。|

以主線 cities 的站號計，職業任務不佔站。涵蓋 298 主線、100 基礎職業、83 特職及 40 其他。自然可達只反映任務登記、能力與前置，未模擬等級、裝備、職業限制、位置、敵人、掉落或操作。本輪沒有跑遊戲、服務或讀存檔。

## 分類

|v2 狀態|重算筆數|
|---|---:|
|playable-live-verified|4|
|playable-untested|176|
|definition-ready-pending-integration|15|
|missing-data|34|
|waiting-capability|278|
|needs-live-measurement|9|
|out-of-scope|5|

六筆分類變化如下。

- 65575 新增完整實機證據，見 work/e28/live3.md 第 155–158 行。
- 65643 由待實測轉待整合，見同檔第 142–148 行。試驗開關的實機不算正式完整四筆。
- 65665、66005 已有逐任務敵人綁定，仍缺入口和場景實測，未登記。65856 的 waive=false 繼續阻擋。
- 66086、66284 已進正式清單。66086 的七名敵人為資料層綁定，若另設 OF_QB_BIND=strict 會被拒。66284 有 quest-vars 資料。兩筆仍受前置阻擋，故 46 筆與舊版相同。

## 重跑與限制

在儲存庫根目錄用本機 Python -I -B -X utf8 work/codex/takeover3/arr-status/recompute.py。輸出 arr-quest-status-v3.json 保留 v2 的 schema 與逐筆欄位。evidence.json 補充分城斷點、逐職業歷史 walker、只靠輔助完成的任務、實機片段及六筆異動。兩檔均不取代原始 v2。

核對 ClientQuests.cs 第 140–167 行、QuestBattlePrompt.cs 第 18–22、66–72 行，及 event_flow.py、qb_prompt.py。從正式清單取能力與前置，針對 intro-tour 例外、逐任務綁定、all／any 和直接別名求閉包。測試涵蓋循環前置、未登記別名、空敵人、部分缺綁、waive=false、純候選等。未登記任務保留 v2 場景、缺資料與候選來源的歷史判定，未逐份重新審核舊推定。

tests/fixtures/e28-replay 的 298 份、1,240 步均核對索引、正式名單與 replayStatus=OPEN。舊 walker 位於 work/e27/lanes/tool-walker/evidence/walk-results-compact.json，以 c40df4f4 的規則主機及當時工作樹為準，有試驗任務與輔助，未當作目前客戶端實測。第三場 66069 由既有進度開始，66131 只有回報階段，均另列部分證據。
