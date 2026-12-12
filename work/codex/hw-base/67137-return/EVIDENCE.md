# 67137 永恆的光輝

**MEASURED｜靜態資料確認七個階段，實機分派與返程仍 OPEN。** 本層只核對原生表、任務提案和已封存的回呼位元組。未註冊、未建置、未執行遊戲或原始腳本。PC 從 0 起算。

## MEASURED｜前置與事件

Quest[67137] 的 PreviousQuest[0] 為 67136，PreviousQuestJoin 為 1，提案要求 all。等級 51，ClassJobCategory0 為 142。下列 NPC 與 Level 列已對照，事件槽依 QuestListenerParams 與 quest_progress_execution.jsonl.gz 第 1602 行雙查。接取者取自 IssuerStart 與 IssuerLocation。

| 階段 | 對象或事件 | 槽 | Level 列／型別 | 區域 | IsAcceptEvent PC |
| --- | --- | --- | --- | --- | --- |
| 0 | 1013028 | 接取者 | 5852835／8 | 145 | 8 |
| 1 | 1013028 | 6 | 5852835／8 | 145 | 68 |
| 2 | 5020000 | 12 | 8278995／51 | 145 | 122 |
| 3 | 1013071 | 13 | 5855012／8 | 145 | 131 |
| 4 | 1013031 | 16 | 5855113／8 | 145 | 167 |
| 5 | 5020000 | 23 | 5961678／51 | 212 | 227 |
| 255 | 1013038 | 31 | 5853022／8 | 212 | 278 |

0、1、3、4 的表列主 NPC 分支均讀取 GetQuestUI8AL 與 GetQuestBitFlag8(1)。依比較、跳躍與布林回傳，接受條件為 AL 小於 1 且該旗標為 false。第 1 段另有 PC 89 的 EOBJECT0（2005430，槽 7），沒有證據證明該物件可替代戰鬥勝利。

EventSystemDefine[428] 將 BASE_ID_TERRITORY_TYPE 對應至 5020000。第 2、5 段的 PC 122–126、227–231 只檢查該類型。TodoParams[1]、[4] 的 Type 51 列 Object 均為 0，分別落在 145、212。QuestParams 的 TERRITORYTYPE1、2 與其對應，POPRANGE0 為 5856212（Type 40、區域 212）。這些資料未證明實際落點。第 5 段參考路線另列 UseItem、WalkTo、Interact，無法據此認定必須消耗物品。

## MEASURED｜回呼與獎勵

| 場景 | PC 與直接證據 |
| --- | --- |
| 0、1 | PC 6 QuestOffer、PC 24 QuestAccepted。 |
| 8 | PC 0 YesNoQuestBattle 取 QUESTBATTLE0＝106。回傳 false 走 PC 5 CancelEventScene。 |
| 9、15 | PC 4 影片 800，另在場景 15 的 PC 5、8 播放 801、802。 |
| 16 | PC 0 移動列 5889540。PC 4、12 綁定 5855011／5852818，對應 1013070／1013024，均位於 145。PC 45、73、101、118 另建四個演員，見 evidence.json。 |
| 26 | PC 2 影片 803。 |
| 34 | PC 21 QuestReward，PC 25–26 測試回傳值，失敗跳過 PC 27 QuestCompleted。 |

QuestBattle[106] 指向 67137，LevelSync 53、TimeLimit 30、QuestBattleScene 1。QuestParams 的 TERRITORYTYPE0 為 460。IsAcceptDirectorResult PC 6–16 要求 SEQ_1 與 DIRECTOR_RESULT_ID_QUEST_BATTLE_1。該分支只證明結果類型符合，未證明勝利、當次實例或返程已完成。

Quest 的 OptionalItemReward、OptionalItemCountReward、OptionalItemIsHQReward 三組欄位依序對出 10982、11006、11030、11054、11078，五個選項均為 1 件 HQ。GilReward 1753、ExpFactor 400。沒有以係數代替實發經驗。

## OPEN｜宿主證明

- 37 個場景回呼的非空場景與對話 PC 已列入 evidence.json。場景編號順序不等於服務端實際分派。戰前與返程的影片、支線對話和旗標寫入時機仍要觀測。
- 戰鬥需核對當次角色、任務階段、實例、勝利結果及有效返程，取消、失敗與舊回執均不能推進。參考路線省略第 2 段，不能跳過本機任務資料所列的到區證明。
- 第 2、5 段各需當次到達 145、212 的宿主事件。單獨的 5020000、範圍列或目標位置不足以計分。領獎需當次選擇與結算成功證據。

## 重現

`work/codex/expansion-handoff/short-main/verify.py` 的 sources 讀取原生表、依 `objective-args/sources.json` 的 67137 條目解析回呼，並與參考路線的 SHA-256 比對。原始相對路徑及雜湊見 evidence.json。僅重建時使用第一行，第二行唯讀比對。

```powershell
py -3 -B -X utf8 work/codex/hw-base/67137-return/evidence.py --write
py -3 -B -X utf8 work/codex/hw-base/67137-return/evidence.py
```
