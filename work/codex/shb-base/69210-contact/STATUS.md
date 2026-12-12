# 69210〈住在宮殿的隱者〉返區與同人交接

**255 維持 OPEN。** 主代理靜態重跑通過，槽 15、過場 2187、提示 SYSTEM_000_180 與 69211 接受 PC 41 均相符。 本層補上返區過場參數、四個同名角色、LGB 實體、領獎後才有的系統提示與 69211 的同人接取。沒有新增交件授權，不改 [既有拒絕條件](../../expansion-handoff/duty-turn-in/STATUS.md)。

## 為何仍缺 255

- 台服 Quest 的 255 唯一槽 15 對應 TargetEnd 1032451。ActorDespawnSeq 欄為 3，ConditionBool、VisibleBool、AcceptBool、AnnounceBool 均假。IsAcceptEvent、IsAnnounce 只有 SEQ_0、1、2、3，預設假位於 PC 160、142。SEQ_0 數值未定，即使等於 255，該分支也只比較其他五人。兩者均未引用 ACTOR10。與 [原有派送盤點第 30 行](../../expansion-handoff/final-dispatch/STATUS.md#L30) 一致。
- 唯一引用 SEQ_FINISH 的 GetGimmickState 在 PC 21–24 兩路都轉至 IsBattleNpcTriggerOwner。待辦索引 3 的 IsTodoChecked PC 43–46 回假，GetTodoArgs PC 37 讀 UI8AL。沒有交件派送證據。R10 的 quest_progress_execution 第 3675 列僅有 CompleteQuest 對應同人，缺第 3 段。
- **還缺**同一角色、同一次接取、同次副本成功與返區後的 255 互動觀察。需要逐項記下是否改用預設處理、是否顯示提示、實際對象與場景、領獎結果及提交後的完成記錄。單一系統提示不能代替結算，沒有提示也不足以判定任務失敗。

## 位置與演員

區域 813 的 `bg/ex3/01_nvt_n4/fld/n4f1/level/planevent.lgb` 層 250494 引用集合 154372，LVB 回指 813。兩個實體均核對 Level 和 XYZ，各軸差小於 0.01。尚無該層在這次互動已啟用的證據。

|列|類型與位置|用途與限制|
|---|---|---|
|8136666|Type 51，813|第 3 段待辦，與收件人位置分開。|
|8136667|Type 40，LGB 位移 80856|POPRANGE0，註冊回呼中未讀取，不能推作必經觸發。|
|8227883|Type 8，LGB 位移 81176|ACTOR10，1032451，255 收件角色與下一件發放者。ENpcBase 欄 2、3 分別是 69210、69211。|

同名阿爾菲諾還有場景 1 PC 0 的 1029566／8153168，844 槽 0，以及場景 6 PC 6 的 1031727／8132063，813 槽 5。另有本地參數 LOC_ACTOR_ALPHINAUD 1026568。都不能代替 1032451。專案 `data/story/scenes/69210.json` 的 speakers.ALPHINAUD 由 QuestReward 對應的交件目標反推，不能重複計為獨立證據。

## 實機可區別的步驟

1. **返區**　前置 69209，80 級類別 142。第 1 段找 1031726／8132062 槽 4。場景 6 PC 916 提示開放內容 73。第 2 段 CFC 692，884 內的 8132178 為 Type 51，5010000 槽 9。[末項表](../../expansion-handoff/duty-objective-roles/matrix.md) 無 ContentTodo，未證勝利。第 3 段另有 5020000 槽 14，IsAcceptEvent 玩家分支 PC 137–156 核區域 813 及旗標 1 未設。場景 15 PC 6–19 讀取 68784 的完成值轉成 0 或 1，兩路皆傳給過場 2187，沒有 68784 必須完成的證據。
2. **交件**　場景 16 三次交談文字鍵尾碼依序為 000_150、100_150、000_151，無 BindCharacter 或 CreateCharacter。PC 33 QuestReward，PC 37 測第一個回傳值，失敗由 38 跳 51，成功才有 39 QuestCompleted 及 44–47 SystemTalk，鍵尾碼 SYSTEM_000_180。專案場景步驟 9 和 11 同樣受 ret#8 控制。預期 4800 Gil，無物品與其他獎勵。
3. **下一件**　69211〈拜克・拉各的見解〉前置 69210，R10 第 3676 列也指向 1032451。台服 IssuerLocation 沿用 8227883，無本人監聽槽。兩回呼從 SEQ_1 開始。場景 0 PC 3 QuestOffer，場景 1 PC 27、35、41 依序 WalkOut、Transparency、QuestAccepted。必須取得獨立的資格、實際受理和成功觀察，不能由上一件交件自動接取。

從根目錄執行 `py -3 -B -X utf8 work/codex/shb-base/69210-contact/verify.py`。[程式](verify.py) 只讀本地表、原生圖層、回呼指令與現有提案，輸出 [核對結果](verified.json)。無主線註冊、建置、實機或存檔操作。
