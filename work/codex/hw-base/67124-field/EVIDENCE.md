# 67124 尋蹤再會 靜態核對

執行 `py -3 -B evidence.py`。讀取 `quest_progress_execution.jsonl.gz` 第 1589 列、原生表及 `raw/luac/ffxiv/0b0000/f39dd3be_0_0000006ccf00.luac`。PC 從 0 起算。完整摘要、槽、Level 和 PC 見 `evidence.json`。未驗實機。

|階段|可核對的條件|
|---|---|
|接取|67123 完成、等級 50、類別 142。1012344／5856592／397。場景 0 PC3 提供、1 PC43 接受。IsAcceptEvent PC5、8、12、19 檢查 SEQ_0、ACTOR0、AL 小於 1、bit1 為假。|
|1|IsAcceptEvent PC35、38、42、49 對應槽 1 的 2005408／5856593／397，同樣檢查 AL 和 bit1。PC59 的槽 2 物件 2005407 也可互動，無證據可代替入口。IsTodoChecked PC12、23 均讀 AL。|
|戰鬥|場景 3 PC0–4 確認 QB111，可取消。同步 52、限時 30、QuestBattleScene 1。8 個敵人配置均為 Type 9、區域 479。IsAcceptDirectorResult PC6、10 要求 SEQ_1 和 DIRECTOR_RESULT_ID_QUEST_BATTLE_1。須另驗同角色、同嘗試、同實例勝利。|
|2|IsAcceptEvent PC83、86 檢查地區事件。EventSystemDefine[428] 的 5020000 對上槽 6。場景 8 PC2–3 播放 792，場景 9 的五個定位點在 397。|
|255|PC92、95 指向槽 7 的 1012348／5856624／397，與接取者同名。場景 10 PC15 領獎，PC19–20 取消跳過 PC21 完成。1399 gil、經驗係數 400，無物品及選獎。後續 67125。|

**OPEN**　兩個地區參數未被回呼直接引用。實際進場、回程落點、影片及場景順序、AL 和 bit 寫入仍需宿主確認。SEQ_0 和戰鬥結果符號在核對的三張定義表未解出數值。敵人配置不證明擊殺順序或勝利規則。
