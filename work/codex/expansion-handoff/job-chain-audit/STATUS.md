# 十二職業離線驗證覆蓋

MEASURED　含各批次重播。執行 `py -3 -B -X utf8 work/codex/expansion-handoff/job-chain-audit/verify.py`。依 [coverage.json](coverage.json) 核對 153 件任務、948 段。每列只計一次，依左到右優先。所有來源為 job-* 的 verified.json 與 job-coverage/stages.json，含 LF 雜湊。各次前置與等級可能來自測試資料，未證明連續遊玩。

|職業|接取至回報|戰鬥段至回報|物品段至回報|OPEN|
|---|---:|---:|---:|---:|
|MCH|9|7|2|5|
|DRK|4|7|0|8|
|AST|8|7|0|6|
|SAM|3|4|0|6|
|RDM|3|4|1|5|
|BLU|1|0|1|24|
|GNB|3|1|0|3|
|DNC|2|1|0|4|
|SGE|3|1|0|2|
|RPR|2|1|1|2|
|VPR|2|1|0|3|
|PCT|2|1|0|3|
|合計|42|35|5|71|

證據依序採用 [對話與動作](../job-dialogue-actions/STATUS.md)、[直接回報](../job-direct-four/STATUS.md)、unlock-eleven、native-accept、blue-reward。戰鬥段取 battle-sweep，物品段取 item-progress 的 end=255。每件保留所有命中來源，依較完整者計一次。OPEN 表示上述來源缺回報證據。統計器不執行副本。
