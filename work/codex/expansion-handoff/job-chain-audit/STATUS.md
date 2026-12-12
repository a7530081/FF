# 十二職業離線驗證覆蓋

MEASURED　含 job-direct-four。執行 `py -3 -B -X utf8 work/codex/expansion-handoff/job-chain-audit/verify.py`。依 [coverage.json](coverage.json) 核對 153 件任務、948 段。每列只計一次，依左到右優先。所有來源為 job-* 的 verified.json 與 job-coverage/stages.json，含 LF 雜湊。各次前置與等級可能來自測試資料，未證明連續遊玩。

|職業|接取至回報|戰鬥段至回報|物品段至回報|OPEN|
|---|---:|---:|---:|---:|
|MCH|6|7|2|8|
|DRK|4|7|0|8|
|AST|5|7|0|9|
|SAM|2|4|0|7|
|RDM|3|4|1|5|
|BLU|1|0|1|24|
|GNB|2|1|0|4|
|DNC|2|1|0|4|
|SGE|2|1|0|3|
|RPR|2|1|1|2|
|VPR|2|1|0|3|
|PCT|2|1|0|3|
|合計|33|35|5|80|

unlock-eleven 的 25 件、native-accept 的 3 件與 blue-reward 的 1 件另加 direct-four 的 4 件，合計 33。battle-sweep 47 件有 12 件與前者重疊。item-progress 只計 end=255 的 5 件。OPEN 表示上述來源缺回報證據。其餘單站與接取檢查不替代回報。統計器未執行副本，重播見 [direct-four](../job-direct-four/STATUS.md)。BLU 另缺選職。
