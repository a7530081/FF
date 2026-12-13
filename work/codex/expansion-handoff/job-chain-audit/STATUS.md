# 十二職業離線驗證覆蓋

MEASURED　含各批次重播。執行 `py -3 -B -X utf8 work/codex/expansion-handoff/job-chain-audit/verify.py`。依 [coverage.json](coverage.json) 核對 153 件任務、948 段。每列只計一次，依左到右優先。所有來源為 job-* 的 verified.json 與 job-coverage/stages.json，含 LF 雜湊。各次前置與等級可能來自測試資料，未證明連續遊玩。

|職業|接取至回報|戰鬥段至回報|物品段至回報|OPEN|
|---|---:|---:|---:|---:|
|MCH|23|0|0|0|
|DRK|19|0|0|0|
|AST|21|0|0|0|
|SAM|13|0|0|0|
|RDM|13|0|0|0|
|BLU|26|0|0|0|
|GNB|7|0|0|0|
|DNC|7|0|0|0|
|SGE|6|0|0|0|
|RPR|5|0|1|0|
|VPR|6|0|0|0|
|PCT|5|0|0|1|
|合計|151|0|1|1|

證據依序採用 [青魔連續路線](../job-blue-chain/STATUS.md)、[青魔副本](../job-blue-duty/STATUS.md)、[青魔習得](../job-blue-learning/STATUS.md)、[青魔首段](../job-blue-first/STATUS.md)、[戰前多人](../job-battle-contacts/STATUS.md)、[戰鬥前段](../job-battle-chains/STATUS.md)、[物品前置](../job-item-chains/STATUS.md)、[分支與交付](../job-branch-reports/STATUS.md)、[多人交談與救援](../job-interview-reports/STATUS.md)、[連續物品](../job-count-reports/STATUS.md)、[位置與用物](../job-site-reports/STATUS.md)、[互動回報](../job-contact-reports/STATUS.md)、[對話與動作](../job-dialogue-actions/STATUS.md)、[直接回報](../job-direct-four/STATUS.md)、unlock-eleven、native-accept、blue-reward。戰鬥段取 battle-sweep，物品段取 item-progress 的 end=255。每件保留所有命中來源，依較完整者計一次。OPEN 表示上述來源缺回報證據。統計器不執行副本。
