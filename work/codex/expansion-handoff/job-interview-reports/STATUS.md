# 多人交談與跨段救援

MEASURED　ac500e75 的獨立副本，沿用 job-unlock-eleven 測試堆疊之後套 [contacts.patch](contacts.patch)。修補 LF SHA-256 為 8d1bd6a81476c713e5e1cb31377bce1ca042776ee98b2b194fe61bc7cd830252。從根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/job-interview-reports/verify.py`，先試套再比對內容。預設 RequireThreeJobContacts 為 false，沒有主機入口。

- 台服 Quest 的 68097 第 1 段與 70387 第 2 段皆為 ToDoQty 3、CountableNum 255。ClientQuests.cs 解析時缺 counter 不採用 qty，原測試實際在第一人後提前進段。關閉修正重現兩例。開啟後僅在未有 Rule8 時核對指定三個目標，沿用 Credited 與 Advance，不指定未知計數欄。各六種順序逐人重載，驗錯人、重談、兩人尚未推進與第三人完成。
- 68099 訪談與範圍救援、68119 戰後交談再救援、70387 三處採集及 70388 多地點與救援。70388 沿用 70387 的回報紀錄。共五件新增，含十一職回歸與 12 種排列共 934 項。詳見 [direct、sourceHashes 與 result](verified.json)。
- INFERRED　以三個不同目標完成為規則提案。OPEN　測試前置、等級、位置、戰鬥結果為合成資料。未驗主機派送、Rule8 啟用時的交互、逐人標記或實機。
