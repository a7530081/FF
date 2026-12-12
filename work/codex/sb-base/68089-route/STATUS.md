# 68089「紅蓮解放者」前五階段

**MEASURED-static** 任務宣告三筆 InstanceContent，原生結果只接受第 1 階段的 56 和第 3 階段的 20045，且要求旗標 1 未設。第 2、4 階段的玩家事件分別檢查區域 727、621 與旗標 1。第 5 階段的目標是莉瑟 1020356。**OPEN** 兩場既有副本資料的 bosses 都是空陣列。實機勝利、離場位置、實際的場景分派和 1→6 階段寫入均未確認。預設關閉的 [route.patch](route.patch) 只提供資料和觀察條件，不移動玩家、修改進度或註冊服務。

## 主代理重播

自專案根執行 `py -3 -B -X utf8 work/codex/sb-base/68089-route/verify.py`。主代理已執行，靜態來源核對和 294 項合成檢查通過，其中關閉 10、五階段觀察 5、拒絕 158、director 70、地圖回呼 16、對話 35。這支程式重查本機資料，在本層暫存副本套用補丁。首次產生 [stages.json](stages.json)、route.patch、[verified.json](verified.json)，再次執行逐位元組比對。未啟動遊戲、未建置正式服務。

## 原生條件與交接

接取前置為 68088「阿拉米格正門攻防」、等級 70、ClassJobCategory 142「戰鬥精英和魔法導師（除設限特職）」。上一任務回報者與本任務發放者都是皮平 1021724，在 621 的 6870716。請沿用正式接取資格及任務啟用檢查，不能把下列觀察條件當成接取授權。

|階段|已核對的目標與回呼|同場還要看什麼|
|---|---|---|
|1|紅蓮決戰阿拉米格，CFC 247、內容 56、區域 1146、4 人。監聽槽 4 為 5010000，ToDo 0 指向 6954796。IsAcceptDirectorResult PC 6–27 讀取結果家族和首個可變參數，再排除旗標 1 為真。|對照進場、同實例權威勝利及第 2 階段出現的時間。|
|2|監聽槽 10 為 5020000，ToDo 1 指向 6998998。IsAcceptEvent PC 92–118，玩家種類 1 要在區域 727 且旗標 1 為假。|首次抵達 727 是否觸發第 3 階段。若已離開，另記兵卒對話與返回。|
|3|神龍殲滅戰，CFC 239、內容 20045、區域 679、8 人。槽 12 為 5010000，ToDo 2 指向 6954797。結果 PC 28–48 同樣檢查內容及旗標。|保留八人條件，核對同場勝利、離場和第 4 階段。|
|4|槽 14 為 5020000，ToDo 3 指向 10070308。IsAcceptEvent PC 146–172，玩家種類 1 要在區域 621 且旗標 1 為假。|區分返回 621 與收到有效玩家事件，記錄第 5 階段何時出現。|
|5|槽 15 為 ACTOR7 莉瑟 1020356，Level 6870785。IsAcceptEvent PC 173–196、IsAnnounce PC 131–154 要求 UI8AL 小於 1 且旗標 1 為假。|**INFERRED** 依四筆 LYSE 文字 080–083，優先查場景 16 與對話成功後的狀態。第 7 階段沿用同一擺位，須分開驗。|

- 地圖事件沿用 [區域回呼核對](../../expansion-handoff/territory-callbacks/STATUS.md) 的玩家輸入契約。先前 68089 PC 95、149 兩筆未辨識，本層以 [完整子分支](callbacks.py) 補核對。這兩個地圖來源的 IsAnnounce 均為真；IsAcceptEvent 另驗地圖與旗標，不檢查 ToDo 距離。非玩家分支不列入本提案。
- 第 1、3 階段的 BASE_ID_PLAYER 回呼與 director 結果不同。IsAcceptDirectorResult 沒有讀勝敗值，僅憑這個回傳不可發進度。第 5 階段另有 11 位可談角色，回呼接受而不提示，未拿來代替莉瑟。第 6 階段請銜接 [四位目標的計數、位元與擺位規則](../../expansion-handoff/multi-talk-rules/STATUS.md)。
- [原生與 R10 核對](collect.py) 讀取三組 QuestLinkMarkerSet。691 的 Marker 182 從地圖 369 的進入點 2008286（621／6998816）指往 1146。707 的 Marker 193 由不滅隊兵卒 1023616（621／6998817）指往 727。708 的 Marker 194 先經該兵卒再到進入點 2008798（727／6954770），指往 679。實例、物件與圖層逐筆對回 LGB。這些是入口外的線索；兩場戰場內候選 6879599、6842661 均只驗到 EObj 2000182，沒有當成出生點。
- 兵卒在第 2 階段直接接受角色來源，第 3 階段改要求 UI8AL 小於 1，兩次皆不提示。場景 13、14 都有原生第 67 列「要前往阿拉米格王宮屋頂庭園嗎？」且預設否，回答否會呼叫 CancelEventScene。場景 1、12 分別對 56、20045 呼叫 LogMessageContentOpen；沒有因此推論已入場、已解鎖或已勝利。
- R10 modules/quest_execution/data/quest_progress_execution.jsonl.gz 第 2554 行核對任務名、腳本 SHA-256、前 27 列監聽及五項 ToDo，伺服器推進驗收為假。modules/quests/data/route_steps.jsonl.gz 第 13065–13068 行只列 0、1、3、5，兩筆 Duty 的 Enabled 都為假，來源區域皆填 621。不能將該欄拿來覆蓋目標場地。modules/duties/data/required_cfc_evidence.jsonl.gz 未列這三個 CFC。

## 如何使用提案

1. 補丁只新增 tools/sb-quest-observations/68089/stages.json 和 rule.py。對照既有 [05-instance-duty](../abilities/05-instance-duty.patch) 及 [副本條件](../duties/README.md)，第 1、3 階段沿用 [03 結算](../../hw-base/03-duty-results/README.md) 與 [DutyQuestResults](../../arr-base/round2-duties/result-rule/result-rule.patch) 的同場勝利要求。原生 INSTANCEDUNGEON1＝55／CFC 242 的 clearSequence 為空，不納入。68089 不在 [33 場單人結果](../../expansion-handoff/director-families/README.md) 的 QUESTBATTLE 清單，不套單人登記。
2. `gate(68089, seq, actor, attempt, record, enabled=True)` 僅比對單一階段。actor 是目前角色代號，attempt 是該次接取代號，不能用目標 NPC 代替。五筆合成輸入見 verified.json 的 fixture。兩場均需由宿主各自提供報名、進場、結果的身分與實例，再另外提供可信的 cleared。地圖階段只接受已觀察到的玩家區域事件。場景 16 是待驗的保守候選。
3. 宿主負責確認當前任務與階段、結果來源、操作順序、時效和一次消耗。提案不保存歷史，無法單獨防止整份紀錄重送。第 1–4 階段原始提案均為 unresolved，不能直接用一般交談跳過。第 5 階段先核對同一次談話，再獨立驗證自然抵達第 6 階段。
