# 67120 第一段與三個調查點

**第 1 段應與 1011236 @ 5787491 對話，之後調查三個地點。** 羅思的場景 2 有說話者與目標雙重證據。第 1 段自動轉階所需的成功回覆、三個調查點各自的實際場景仍為 OPEN。這次只讀靜態資料，未執行前端或改變任務判定。

## 離線重驗

在 Codex 專案根目錄執行。若旁邊沒有原有 R10 資料夾，省略 `--r10` 可單獨重驗本機部分。完整位置、名稱可信度與反例另見[上一層索引](../README.md)。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/codex/integration/expansion-sites/first-stage/check.py --r10
```

[check.py](check.py) 將本機任務及場景與 R10 的 1 個對話條件、6 筆路線、14 筆監聽及 3 筆目標比對。只在記憶體讀取 `modules/quest_execution/data/{objective_gates,quest_progress_execution}.jsonl.gz` 和 `modules/quests/data/route_steps.jsonl.gz`。這三份資料引用相同路線，不能視為三份獨立觀測。

## 第一段為何卡住

- [任務目標](../../../../../data/story/msq/quests/67120.json)要求尋找一人。5856609 僅為類型 51 的搜尋圈，與角色相距約 31.52。唯一的類型 8 角色位置為 5787491。[區域 397](../../../../../data/original-client/npcs/397.json)把 1011236 列作 67120 的目標，並列作 67121 的發放者。第 1 段應比對任務、階段、位置和角色，避免誤接下一個任務。
- [事件條件](../../../../../data/story/scenes/67120.json)在第 1 段對 ACTOR1 同時允許交談和提示，UI8AL 達 1 時先拒絕。ACTOR0 可交談但無提示。R10 唯一對話條件指向 397 的 1011236，路線位置與本機擺放差距小於 0.01。這支持選擇 ACTOR1。讀取 UI8AL 的條件無法證明應在何時寫入它。
- [前端定義](../../../../../data/original-client/quests/e28-xdef-hw-1/67120.json)和[場景表](../../../../../data/original-client/quests/e28-xdef-hw-1/scenes/67120.json)都將羅思綁到場景 2、發放者綁到場景 3。兩者 `completesStep=false`，羅思的場景只有空回傳。[通用驗證](../../../../original-client-run/expansion_quests.py#L176)要求恰有一個已標記可完成的動作，[角色檢查](../../../../original-client-run/expansion_quests.py#L72)對一般交談與野外任務使用不同角色資格。僅放行任務 ID 仍缺第 1 段的進度確認。
- R10 標示 `server_transition_proven=false`，並明列前後階段相鄰不代表自動跳轉。較穩妥的試驗是只允許此任務與此角色，在主機確認同一次對話成功結束後進入第 2 段。重複、取消、其他角色或僅進入搜尋圈都不能推進。

## 三個調查點

[官方任務頁](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/a8a0d831dd9/)可核任務身分。[公開流程](https://www.thonky.com/final-fantasy-xiv/quests/work-in-progress)與本機的三組數量一致，並支持任意順序。R10 依序列出 2005403、2005404、2005405，三組皆先互動才生成 4376，路線與本機位置差均小於 0.05。路線末欄完成旗標分別為 128、64、32，僅能視為攻略條件。場景 5、11、19 仍是順序推測，三個互動後均須查本組擊殺。

[現有前端測試](../../../../original-client-run/test_expansion_fields.py#L197)的 140 種交錯順序對應 67128，其[第三點可直接完成](../../../../original-client-run/expansion_fields.py#L75)。67120 有 2、3、2 隻，三點都必須交戰，不能共用該結算。先前的[離線測試](../../../hw-base/patrol-search/STATUS.md)涵蓋六種造訪順序，[反例](../../../hw-base/patrol-search/Probe.cs#L80)拒絕把搜尋圈當 NPC。這些結果都不代表台服實機。

**下一場只需觀察一條路線。** 先與發放者再談一次，確認進度不變，再找羅思。確認對話後才出現三處目標，先走第二點以排除沿用第 1 段 AL 的誤計，確認三隻都擊敗才累加一處。另兩點各打完兩隻再回報，核對提醒場景 24 與結算場景 25 能正確區別。
