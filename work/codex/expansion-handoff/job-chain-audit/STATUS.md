# 十二職業離線驗證覆蓋

MEASURED　截至 6cf4bdb9。執行 `py -3 -B -X utf8 work/codex/expansion-handoff/job-chain-audit/verify.py`。依 [coverage.json](coverage.json) 核對 153 件任務、948 段。每列只計一次，依左到右優先。所有來源為 job-* 的 verified.json 與 job-coverage/stages.json，含 LF 雜湊。各次前置與等級可能來自測試資料，未證明連續遊玩。

|職業|接取至回報|戰鬥段至回報|物品段至回報|OPEN|
|---|---:|---:|---:|---:|
|MCH|4|7|2|10|
|DRK|4|7|0|8|
|AST|3|7|0|11|
|SAM|2|4|0|7|
|RDM|3|4|1|5|
|BLU|1|0|1|24|
|GNB|2|1|0|4|
|DNC|2|1|0|4|
|SGE|2|1|0|3|
|RPR|2|1|1|2|
|VPR|2|1|0|3|
|PCT|2|1|0|3|
|合計|29|35|5|84|

unlock-eleven 的 25 件、native-accept 的 3 件與 blue-reward 的 1 件合計 29。battle-sweep 47 件有 12 件與前者重疊。item-progress 只計 end=255 的 5 件。OPEN 表示上述來源缺回報證據。其餘單站與接取檢查不替代回報。未重跑舊副本，未實機。下一步優先查 67235、67237、67551、67554 的兩段定義，BLU 另缺選職。
