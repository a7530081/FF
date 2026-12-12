# 四十個自訂目標如何顯示

五版補冊有 40 個目標索引 0 的 GetTodoArgs 直接回傳 `GetCustomTodoWork(self)` 的全部結果。每個任務都對回 R10 的腳本綁定，以及台服原始腳本的完整 17 條指令。PC 5–10 在當前階段等於 SEQ_0 時回傳兩個整數零；PC 13–15 不指定工作值槽號，將宿主方法的返回值原樣傳出。這個回呼不寫入任務進度。

台服 `QuestCustomTodo` 全表 73 列與 R10 `modules/quest_dispatch/data/quest_custom_todo_rows.jsonl.gz` 逐欄核實。這 40 個任務按任務 ID 都有表列，只有首個槽給出有效索引（0–9）與需求 6。既有 `native_custom_todo_cases.jsonl.gz` 包含每列 32 個均勻工作值情境。1,280 組中有 240 組返回數量與 6，其餘 1,040 組返回一對空值。例：70505「五金店的顧客」使用原生列 70505、索引 5；R10 第 1217–1224 行覆蓋首槽、上限和無效狀態。

**已驗範圍。** 對這些測具，首槽有效時用工作值與 6 的較小值即可重現兩欄。其他三槽均無有效需求。現有輸入同時給各工作值相同的 byte 或 word，無法區分非均勻角色狀態應讀哪個陣列位置。提案只接受同角色、同任務、同階段的實際宿主方法回值。若宿主未實作此讀取，保留未知；已知的方法確實回傳一對空值，則保留兩欄空值。當前宿主如何選取槽、工作值儲存、角色記錄與原版 UI 仍 OPEN。

從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/optional-custom-objectives/verify.py`。會重核原生表與函式，於暫存副本套用預設關閉的 custom-display.patch，重播 1,280 個參考情境及 10,240 個錯誤來源或值的反例。每個任務的函式雜湊、R10 回呼行及案例起迄行見 [verified.json](verified.json)。
