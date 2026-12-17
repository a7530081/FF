# 5.x 兩筆過場漏列核對

**結論**　可用獨立索引試演，正式通關證據仍為 OPEN。原始場景直接證明哪一場播放哪一段影片，任務目標和公開流程支持下表的順序。現有資料沒有原服派送紀錄，無法證明相鄰兩場一定由同一次點擊觸發。未收到第二場完整返回時，應停在原階段，不把第一場返回當作已看過後續過場。

[clips.json](clips.json) 只提供第 1 與 255 段的候選操作。保留[原索引](../expansion-quest/plans.json)及接取階段。接入端必須明確以 `OF_EXPANSION_QUEST_TRIAL` 選取對應任務，另設 `OF_EXPANSION_SCENE_PROOF=1` 才能啟用此試驗。這個目錄不會設定開關或啟動服務。

| 任務／段 | 區域、目標／實例、監聽槽 | 原場次 | 試驗要求依序返回的場次 | 其中必須有過場返回的場次 | 影片編號 |
|---|---|---|---|---|---|
| 69546／1 | 128，1035364／8538283，槽 1 | 3 | 3 → 4 | 4 | 2430 |
| 69546／255 | 128，1035366／8538286，槽 5 | 9 | 8 → 9 | 9 | 2431 |
| 69550／1 | 198，1002694／4087076，槽 2 | 4 | 4 → 5 | 5 | 2436 |
| 69550／255 | 198，1002694／4087076，槽 8 | 11 | 11 | 無 | 無 |

## 69546

* [主線表第 181–264 行](../../../../data/story/msq/quests/69546.json) 的兩個目標對上 [128 區 NPC](../../../../data/original-client/npcs/128.json)。[場景對照第 205、465、593 行](../../../../data/original-client/quests/e28-xdef-shb-4/scenes/69546.json) 已把 3 指向第一次對話、9 指向回報，4 和 8 仍在未分派清單。[任務定義第 795–830 行](../../../../data/original-client/quests/e28-xdef-shb-4/69546.json) 有兩段影片，沒有獨立的場次派送佐證。
* [原始場景](../../../../data/story/scenes/69546.json) 的第 3 場由 ACTOR2 對應的發言者開口。第 4 場無條件呼叫 2430，內部有結束與畫面還原處理，沒有選單。第 8 場的發言者對應 ACTOR6，同時綁定生成點 8538287 的另一名角色。第 9 場先播 2431，再領獎。唯一選單在接取場 1，兩種回答都在該場內處理。
* [公開流程的第一段](https://ffxiv.consolegameswiki.com/wiki/Forget_Us_Not#Speak_with_Alisaie_at_Maelstrom_Command) 和[第二段](https://ffxiv.consolegameswiki.com/wiki/Forget_Us_Not#Speak_with_Alphinaud) 都在各自的目標發言後標出有聲過場。[另一份任務索引](https://ffxiv.gamerescape.com/wiki/Forget_Us_Not) 也列出兩位依序不同的目標。這支持 3 → 4 和 8 → 9。第 4 場沒有獨立重看或可選對話的直接證據。回報取消後是否會重播第 8 或第 9 場仍待實測。

## 69550

* [主線表第 182–274 行](../../../../data/story/msq/quests/69550.json) 及 [198 區 NPC](../../../../data/original-client/npcs/198.json) 對上同一位目標的兩次互動。[場景對照第 269、664、1051 行](../../../../data/original-client/quests/e28-xdef-shb-4/scenes/69550.json) 把 4 指向第 1 段、11 指向回報，5 未分派。[任務定義第 1158–1184 行](../../../../data/original-client/quests/e28-xdef-shb-4/69550.json) 只有影片 2436。
* [原始場景](../../../../data/story/scenes/69550.json) 的第 4 與第 11 場有同一位目標發言，第 5 場無條件呼叫 2436。切換音樂前後有暫時停用及恢復跳過操作。這不代表要求重看或需要選項。第 3 場的角色在 [135 區](../../../../data/original-client/npcs/135.json)。第 10、16 場的是非選項與轉場屬 [129 區](../../../../data/original-client/npcs/129.json) 的 1001029／4054953，對照槽 7、13，兩者均不推進。不能將這三場插到 198 區目標的回報流程。
* [公開流程](https://ffxiv.consolegameswiki.com/wiki/On_Rough_Seas#Speak_with_Merlwyb_in_the_command_room) 將有聲過場列在第一次對話後，另列第二次對話。[另一份任務索引](https://ffxiv.gamerescape.com/wiki/On_Rough_Seas) 也列為同一人兩次互動。這支持 4 → 5 和另一次 11。沒有第 5 場為重看選項的直接證據。

## 證據邊界與驗收

兩份自動對照都可能漏掉無發言者的片段。[派送工具第 7–23 行](../../../../tools/story/build_scene_map.py) 說明無法從客戶端腳本確定伺服器派送順序。[主線場景索引](../../../../data/story/msq/scene-map.json) 的兩筆都標記尚有未分派內容。較早的[十五件重播第 10–14 行](../../expansion-handoff/fifteen-talks/verify.py) 曾採用不同的假設，[該輪紀錄](../../expansion-handoff/fifteen-talks/STATUS.md) 明列離線合成，不能當成實機順序。

* `scenes` 是同一輪互動按順序收到的所有場號。`cutscenes` 是其中含影片的場號，`clipIds` 是腳本呼叫的影片編號。前兩者需分別比對，不能拿影片編號充當場號。當兩場連播時，`playPlan` 的第二場引用第一場，沒有額外的選項條件。
* 一般對話與獨立過場的原始返回參數均為空。仍須有同一輪、正確任務、階段、目標及實例的實際成功返回。69546 場 9 同時含影片與獎勵，須先確認該次領獎返回有效，才可登記場 9 完成。69550 場 11 只驗領獎。取消、缺場、逆序、錯人、過期、重送或僅播放未返回均不能新增進度或發獎。
* **最少實測**　每筆各一次連續互動，記錄第 1 段開始、每場播放及返回、轉到 255 的時間、回報取消後再點、完成旗標與獎勵次數。實測若允許跳過，另記跳過後是否仍回傳成功。只看收到成功返回仍不能區分完整觀看和跳過。若取不到本機原有日誌或可信派送證據，保留 OPEN。

## 重建與核對

在專案根目錄執行。第一行只讀核對。第二行只重建本目錄的補充檔。第三行僅在記憶體改動來源欄位做反例，結束後再核對未變的索引。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/codex/integration/scene-review-5x/verify.py
& work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/codex/integration/scene-review-5x/verify.py --rebuild
& work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/codex/integration/scene-review-5x/test_review.py
```

實跑兩次比對和一次重建均相符，5 組測試通過。涵蓋 2 筆試驗、4 個階段、7 個場景的靜態返回規則、3 次影片呼叫。未啟動遊戲或伺服器，未讀存檔。

補充索引 SHA-256 為 `c644cc1c8cb3503f550fe174daab74201701d0d27b6abb55d5834f3a2814a404`。各列的 `sourceSha256` 依任務定義、場景對照及主線任務表的順序，以單個零位元組連接後計算。`storySceneSha256` 單獨核對原始場景。均使用 UTF-8、LF。任一來源改動，先重新審查，不自動更新雜湊。
