# 67193 不戰自勝的熟人

**1012416 布雷福洛克斯的位置已核實，入口觸發對象仍 OPEN。** 僅交靜態證據，未改定義、註冊或啟用功能。

## 本機實證

- 舊提案第 1 段缺失的 Level 為 **5860084**。TC Level 全表唯一 Type 8、Object 1012416，區域 399、地圖 213，XYZ 約 365.858、80.1114、6.33607。`bg/ex1/02_dra_d2/fld/d2f2/level/planevent.lgb` 的 QST_HeaVna608 圖層 114554、偏移 21868 同時吻合型別、實例、位置、基底。物件偏移依序為 +0、+4、+12、+48。
- 同層偏移 22132 另有 Type 45、Level 5860158、EObj 2005422，與 NPC 的距離小於 0.001。EObj 第 9 欄為 67193，EObjName 為空。ToDo 5864081 是 Type 51、Object 0 的區域標記，不能拿來當互動實例。
- `quest_progress_execution.jsonl.gz` 第 1658 行有額外 AcceptQuest 對象 1012287。該 NPC 在 399 的另一個位置 5873405，並非本任務監聽列。不能當作入口或新增接取條件。原生監聽列與該行 raw_listeners 已逐槽核對。

## 場景與進出場

|段落|直接證據，PC 自 0 起算|
|---|---|
|0|前置 67192，58 級、類別 142。1012097／5864082／478，場景 0 PC3 提供，1 PC149 接受。|
|1|IsAcceptEvent PC41、44 指向槽 2 ACTOR3，AL 小於 1 且 bit1 為假。PC65–69 另接受槽 3 EOBJECT0，沒有同一旗標判斷。場景 4 PC0–4 確認 QB112，可取消。|
|戰鬥|QuestBattle 112 的 Quest 為 67193，同步 60、限時 30。TERRITORYTYPE0 及 19 筆 BNPC_ENEMY 的 Type 9 Level 均指向 485。IsAcceptDirectorResult PC6、10 僅驗 SEQ_1 與 DIRECTOR_RESULT_ID_QUEST_BATTLE_1。|
|2|槽 5 ACTOR4 雅・修朵拉 1012418／5860088／399，PC77、80 及 AL、bit1 條件。場景 7 PC0–1 綁定另一位 5860087，PC20 有雅・修朵拉台詞。這是對話目標，未證實實際返回點。|
|255|槽 7、PC107、110 對應 1012097／5864082／478。場景 9 PC36 領獎，PC40–41 取消跳過 PC42 完成。後續 67194。|

## OPEN 與重現

需在主機核對觸發的是 NPC 或同位置物件、場景分派、同角色同場次勝利、離場及返回落點。敵人表僅證明配置，不能作為通關條件。未量測實機。

本目錄執行 `py -3 -B -X utf8 evidence.py` 唯讀比對 evidence.json。加 `--emit` 僅重製該檔。使用既有靜態讀表、LGB 解析與回呼解碼工具，不執行參考腳本或遊戲。
