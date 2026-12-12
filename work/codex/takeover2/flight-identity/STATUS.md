# 飛行門檻的現行任務對照

MEASURED　依 b7304c6e 交接附記第 1 項，從根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/flight-identity/verify.py`。讀本機繁中 Quest、Level、MountFlyingCondition 和 data/story/msq/chain.json。R10 只取欄名，先比對原生型別與位移。

- MountFlyingCondition 第 2 列仍為 66060。Quest 66060、70058 均名「超越幻想，究極武器」，50 級，前置 69409。
- 66060 的 IssuerLocation、JournalGenre 皆為 0。唯一引用該前置的列為 70315。70058 的發行人 1006657 可由位置 4270118 回查，31 列引用 70058。
- 三城路線皆取 69409 → 70058 → 66711，不含 66060。從 0 起算，70058 在烏爾達哈 167、格里達尼亞 166、利姆薩 165。逐列結果見 [核對檔](verified.json)。

INFERRED　70058 是現行主線對應任務。飛行整合者可依交接決定只在判斷此門檻時採用 70058，保留本機原欄值。不可全域取代 66060 或改寫 70315 的前置。沒有套用、註冊或修改飛行程式。

OPEN　實機驗收需分別記錄完成前後、區域風脈條件與重連後狀態。此比對無法證明只完成任務就能飛。
