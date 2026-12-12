# 事件物件實例核對

**51 件任務、62 個未解段、110 筆物件引用。** 29 個區域核對本機 planevent.lgb。49 筆與 Level 既有實例相符，59 筆新增唯一候選，兩筆須區分來源和目的地。全部實機 OPEN。參見[逐段表](objects.md)。

- confirmed 表示類型 45 實例與原 Level ID 相同。
- candidate 表示原定義未給位置，從事件圖層查到唯一同號物件。仍要核當場啟用與階段條件。
- transfer 表示前段在來源區互動，本段另有 5020000。69932 的 2012116 由 1024 到 959，PC146。70835 的 2014751 由 1207 到 1268，PC44。不可把來源物件放到目的區。

依 TerritoryType 的路徑計算索引，僅在記憶體讀對應封存成員，按圖層與實例表偏移核類型、ID 與位置。讀取方式對照 tools/scene_bridge/lgb_probe.py 第 44–62 行。原始成員不提交。這一輪沒有自動推進或生成敵人。

從根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/event-layouts/verify.py`，比對 [verified.json](verified.json) 的來源雜湊、層號、偏移和實例。
