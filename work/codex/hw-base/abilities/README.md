# 3.x 主線能力盤點

138 個任務都有本機 Quest 與 Lua 資料，皆未收錄於現行 ARR 的 E25d 定義、playable 清單或前端逐角色場景映射。核對基準為 `326574c7b759d392e26bb09421f1bfe29329b163`。本輪沒有套補丁或執行遊戲。

| 原生章節 | 任務 | 僅角色目標候選 | 其他混合條件 | 含任務戰鬥／副本宣告 |
|---|---:|---:|---:|---:|
| 蒼天伊修加爾德 | 94 | 31 | 47 | 16 |
| 龍詩戰爭終章 | 25 | 11 | 9 | 5 |
| 龍詩戰爭尾聲 | 19 | 6 | 8 | 5 |

[逐任務資料](quests.json) 包含全數 3,006 個原生 ScriptInstruction／ScriptArg、2,481 個非空 listener、496 列 ToDo、2,982 個解碼場景，及各任務的前置、分支、角色要求、接取和回報位置、地圖目標、戰鬥與副本 ID。重用 [原生路線](../routes/main.json) 的順序、章節與前置；另以本機 EXH 表頭雜湊與欄位實際型別／偏移核對，再逐任務比對 ScriptInstruction、Arg、ToDo 的 Level、完成 seq 與數量。所有 Lua 解碼列均未標示未知 opcode；仍有其他或腳本函式類的指令，且無服務端選場序列可驗。

## 已有規則能做到哪裡

- `src/Reimagined.Runs/ClientQuests.cs:98,109` 與 `work/original-client-run/event_flow.py:358` 目前共同接納 guild-join、scene-zone-move、hand-over、cutscene 四個能力標籤。AcceptBlock、Interact 等方法存在，但要由實際任務定義、前置、目標與前端派發才能使用。138 筆皆無此接線。沒有因 NPC 名稱、宣告符號、一般角色動畫或場景中的 move 推定已支援。
- 48 筆僅角色目標候選以已投影的 ToDo 分類，不涵蓋隱藏旗標或額外分派條件。其中只有 11 筆的接取、回報與所有已列出 ToDo 位置均能在本機前端 NPC 目錄精確對上 base 和實例；名單見 [summary.json](summary.json) 的 fullyPlacedActorCandidates。即使全部位置吻合，仍缺場景順序及實機進度。例：67136 可優先試驗。67117 的表面流程也是角色目標，但有 32 個解碼場景，不能任選其中一段當有效交易。
- 48 任務宣告 EOBJECT，30 任務的 ToDo 才列出物件目標。21 任務有敵人目標、76 任務有 Type 51 地區標記、48 任務有特殊 listener。這些集合可重疊。26 任務有 EVENT_ACTION 符號；67887 的 `EVENT_ACTION_TIMELINE_EMOTE_SALUTE` 是動畫名稱，沒有因此立為玩家必須輸入敬禮的規則。18 任務 Lua 出現 trade、94 任務出現 cutscene，場景指令不能單獨指定該行由哪個 actor 在哪個階段觸發。
- 13 筆 QuestBattle 與 14 筆 InstanceContent 宣告（後者分屬 13 任務）均未命中目前 `data/original-client/quest-battles/<id>.json` 或 `duties/cfc-<id>.json`。可重用規則形狀，但進場、勝敗、離場及綁定下一步均待補。沒有套用 ARR 的首領或結果碼。
- 536 筆 ToDo 位置中，159 筆精確對上既有前端 actor/物件實例，235 筆所在區域沒有該前端目錄，139 筆為區域標記，不宜做 actor 身分配對，另 3 筆在既有區域仍未找到，皆屬 67166 的區域 140。67146、67151、67695、67782 缺回報位置。232 筆過場宣告有 226 筆對到本機過場 JSON 與 timeline；缺件為 67172/848、67175/854、855、67203/895、896、67886/1271。看到現成過場資料不代表能完成任務。

## 重跑與核驗

由本機既有 Python 從本資料夾執行 `python -B -X utf8 audit.py`。只讀授權的本機靜態資料，重建 quests.json 與 summary.json。每筆的 declaredFamilies 列原生符號，sceneAnchors 列出含指定指令的候選場景編號，todos 列目標和位置，missing 列無法接線的項目。候選分流是離線盤點判斷，不替代服務端派發或原版客戶端驗收。
