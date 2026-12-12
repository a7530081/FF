# 70430「最強威爪」第 4 階段與風脈

**MEASURED-static** 台服任務的這一段能對上「艷翼蛇鳥殲滅戰」的結果條件。本機找到的第 4 階段回呼沒有檢查 2818407。**INFERRED** 將 R10 的風脈當作順路提示，提案不增加主線前置，也不因完成副本而登記風脈。**OPEN** 真正的入場限制、回呼派送、旗標寫入和飛行解鎖仍待實機。

## 哪些資料能用

|來源|實際核對|提案處理|
|---|---|---|
|R10 的 modules/quest_execution/data/quest_progress_execution.jsonl.gz 第 4895 行|第 4 階段先列 AttuneAetherCurrent 再列 Duty。後者的 CFC 832 同時帶 Enabled=false，官方伺服器進度驗證欄為假。|只用來找候選物件和副本編號。步驟順序及 Enabled 不能決定遊戲准入。|
|本機 Quest 70430 與其腳本|待辦第 3 槽對應階段 4、Level 10513036、區域 1195、類型 51。IsAcceptDirectorResult 在第 6 個指令位置開始，檢查階段 4、InstanceContent 20093 及旗標 1。副本表反查 CFC 832。|沿用[五版副本與返區](../../expansion-handoff/duty-return/STATUS.md)的勝利憑據。階段 5 另查 1187 的地圖事件、槽位 17 與旗標 1。|
|IsAcceptEvent 與 IsAnnounce|兩者 125–187 的第 4 段列出玩家來源 5010000 和 1046900–1046908，對應監聽槽 7–16。這些來源都可接受事件，只有玩家來源回傳提示。|風脈物件不在清單內。SEQ_0 未證或和 4 衝突時查詢維持未知。|
|R10 的 world_views/flight_current_conditions.jsonl.gz 第 159 行與原生群組 26 第 8 槽|奧闊帕恰山 1187 的野外風脈 2818407，其 AetherCurrent.Quest 為 0。EObj 2013930 的 Data 指向它，Level 10509381 類型為 45。R10 指引與原生座標三維距離約 0.0234。|沿用原生座標及同角色、同區、實際接觸的證據。不能把指引座標當成已互動。|
|同一風脈清單第 146 行與群組 26 第 0 槽|任務風脈 2818399 的 Quest 指向下一站 70431「封之試煉」，前置是 70430，OtherReward 2 對應風脈泉。70430 自身 OtherReward 為 0。|兩個來源分開查詢。單獨完成 70430 不會滿足其中任一個。整區尚須合併 5 個任務及 10 個野外條件。|

## 重播與交接

基準 9524bd0。執行 `py -3 -B -X utf8 work/codex/dt-base/70430-current/verify.py`。在獨立暫存副本依序檢查及套用 [pairs.patch](../../expansion-handoff/duty-return/pairs.patch) 與 [hint.patch](hint.patch)，後者只新增 tools/quest-duty-return/current_70430.py。主代理已重播 73 項合成檢查，含風脈取得與未取得各自交叉比對勝利、旗標與返區。雜湊、函式位置、標點和結果見 [verified.json](verified.json)。

查詢預設關閉，不寫任務、風脈或獎勵。完整區域進度仍交給[風脈規則](../../expansion-handoff/flight-currents/README.md)。實機優先比較尚未取得該風脈和已取得兩種情況的入場、凱旋事件與 70431 交件後的兩個獨立欄位。
