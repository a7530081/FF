# 十二組多人對話的目標依據

**MEASURED-static** [六版掃描](../multi-talk-audit/STATUS.md) 新找出的 12 個階段共 36 位目標。逐人核對後，本機 GetTodoArgs 與 IsAnnounce 對每一人都指向相同計數，且同一階段沒有共用欄。R10 的 12 個任務腳本雜湊都與本機相符。**INFERRED** 這 12 組可進一步測試逐人計數。只能把 65855 第 2 階段列入有選場依據的候選。

|檢查|實際數量|限制|
|---|---:|---|
|本機 Quest、監聽列、目標序號、R10 Interact|36 / 36|逐項 ToDoQty 均為 1。R10 的官方進度驗證全部是 false。|
|原生 GetTodoArgs、IsAnnounce|36 / 36|在本機原始腳本核對函式和計數讀取指令，再以專案解碼結果核對目標序號、角色和條件。|
|IsAcceptEvent 在該人計數達 1 時拒絕|20 / 36|另外 16 人沒有同型的直接拒絕分支。允許再談不代表可以重複計數。|
|Type 8 的 Level 物件及區域|32 / 36|67248 的四筆 Level 都是區域 418 的 Type 51，物件為 0。實例 OPEN。|
|目錄已有可對到本機 Talk 的場景|2 / 36|65855 第一人 1002686 對 UI8AL 和場景 3，另一人 1002713 對 UI8BH 和場景 4。場景 5 不能計入。其餘 34 人在本次目錄缺互動方案。|

69987 第 4 階段的兩個目標另有 IsQuestEffect，分別要求 EFFECT0 和 EFFECT1。不能只按計數授權對話。另如 67159 的五個目標依序讀取 UI8CL、UI8AL、UI8BH、UI8BL、UI8CH，不能按 ToDo 序號排列欄位。[詳細結果](verified.json) 有逐人欄位、函式呼叫位置、目標和 R10 行號。

## 重建

基準 9e64c56。從儲存庫根目錄依序執行。

```powershell
py -3 -B -X utf8 work/codex/expansion-handoff/multi-talk-evidence/sample.py
py -3 -B -X utf8 work/codex/expansion-handoff/multi-talk-evidence/audit.py
```

第一支確認完整目錄雜湊後，只擷取這 12 個階段相關的目標、欄位與場景編號至 [sample.json](sample.json)。第二支唯讀核對本機 Quest、Level、原始腳本及場景解碼檔與 R10 的 `modules/quest_execution/data/quest_progress_execution.jsonl.gz`、`modules/quests/data/quest_script_bindings.jsonl.gz`。沒有執行遊戲或參考檔內程式。原版實際順序、完成時寫入和授權條件均 OPEN。
