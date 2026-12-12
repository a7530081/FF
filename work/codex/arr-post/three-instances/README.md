# 70058 的三個場次與任務階段

在同一份獨立副本載入 definitions-e25d.json 內的任務 70058，並以正式 DutyCatalog、DutySession 及提案 DutyQuestResults 核對九個原生階段。三場各用一次合成尾王事件檢查每一階段。每個測例都另驗入場即結算、錯誤區域與重送。

|場次|測試結果|
|---|---|
|CFC 16 最終決戰天幕魔導城|僅第 2 段推進至第 3 段|
|CFC 830 究極武器破壞作戰|僅第 4 段推進至第 5 段|
|CFC 867 拉哈布雷亞討伐戰|全部九段都未因通用副本結算改變。原生任務在第 6 段另行檢查 InstanceContent 5061 的 director 回傳。|

從專案根目錄執行 py -3 -B -X utf8 work/codex/expansion-handoff/replay.py e73551d。27 筆記錄位於 [verification.json](../../expansion-handoff/verification.json) 的 ultima.observations。實際尾王、入場座標、返回位置、第 6 段如何推進，仍需同場觀察。客戶端入口、正式索引、主線任務進度均未修改。
