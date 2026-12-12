# 正式任務進度到原生勾選的唯讀快照

任務 70058 的目標索引 5 讀取 A 位元組高四位（UI8AH），索引 6 讀取低四位（UI8AL），索引 7 固定未勾選。用正式 QuestProgress.VarBytes() 遍歷 A 的全部 256 個位元組值，三個索引均符合原生分支。下表以角色階段為 6 示範；表中 SEQ_0 等於 6 或 7 都只是測試輸入。

|A 位元組／索引|SEQ_0 已知為 7|SEQ_0 已知為 6|SEQ_0 未知|
|---|---|---|---|
|0x01／5，AH=0|未勾選|未勾選|未勾選|
|0x01／6，AL=1|勾選|未勾選|未知|
|0x10／5，AH=1|勾選|未勾選|未知|
|0x10／6，AL=0|未勾選|未勾選|未勾選|
|任何值／7|未勾選|未勾選|未勾選|

原生 IsTodoChecked 的共用前置判斷在 70058 原生函式 0.0.37、PC 5 起。分支先比較任務階段與 self.SEQ_0；相等時直接回傳 false。當宿主沒有該常數，提案分別評估相等／不相等兩種情況，結果相同才輸出。原生 SEQ_0 的具體數值仍 OPEN。未收錄的索引、無效階段、進度損壞及預設停用均輸出未知。[原生檔雜湊、PC 與重播結果](verified.json)

快照由宿主在讀取同一角色的交易或鎖內，以 `QuestWorkSnapshot.FromActive(log, questId)` 取得。它複製六個位元組、任務 ID 與階段；角色後續變動不會改動先前快照。本機 `src/Reimagined.Runs/ClientQuests.cs:89` 定義 AL、AH 到 FL、FH 的順序，`:249` 的 VarBytes 依序將低、高四位打包。快照提供 `TryRead("AH", out value)` 與完整 `UI8AH` 欄名，供勾選或其他唯讀顯示提案重用。空 counter 集依正式模型產生六個零；缺任務、未知 counter 或值超過 15 時回傳無快照。使用同一個快照計算所有目標，可避免混讀兩次更新的狀態。

先在獨立副本套用相鄰 `objective-display/objectives.patch`，再套本目錄的 [snapshot.patch](snapshot.patch)，以 `QuestObjectiveDisplay` 載入前者的 checks.json。呼叫 `Checked(snapshot, index, seqZero, enabled: true)` 取得 true、false 或 null。資料讀取器支援 12 個半位元組；目前實際使用的原表只有 AL／AH 與固定 false。GetTodoArgs 擴充需另核對其原生分支。這份提案只讀取狀態，不定義角色 counter 由誰寫或哪個事件代表成功。

獨立副本基準 `ecadb695b646c3fc7a13fa2ca5d56cf5dd671a13`。以正式 QuestProgress 對 12 欄各測 16 個值，另外針對 70058 的 256 種 A 值與 3 個索引逐一核對兩種已知前置、未知前置及預設停用。全表 1,214 個任務、4,909 個分支，採 7 組非對稱／邊界組合與既有 Python 規則對照，共 103,089 次。重跑命令為 `py -3 -B -X utf8 work/codex/expansion-handoff/objective-work/verify.py`。原生 Lua 僅靜態核對，未讀存檔或實測原版畫面。
