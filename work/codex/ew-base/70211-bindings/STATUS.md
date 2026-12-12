# 70211 演員與跨區到達

**離線重播通過，預設關閉。** 1,184 項檢查，908 次拒絕，含 32 次跨區及 16 次角色拒絕。四個選獎均通過。

基準 a5c5cda，只取代 ew-base/two-objects 中的 70211。MEASURED-static，QuestDefineClient 三個子列對應四次呼叫。場景 6、48 讀 LOC_ACTOR_01，場景 27、48 的 BIND_ACTOR13、12 對 9563975、9553520。

INFERRED，場景 45 的音樂延續不保證已抵達。末段另要求同一輪次由 1119 到 958 的宿主證明，核對第 5 段到第 255 段的操作收據。容器成功條件、道具消耗時機、收據保留與場景派發 OPEN。

依 [verified.json](verified.json) 內的順序套入全新副本。從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/ew-base/70211-bindings/verify.py`。測試僅用合成角色與宿主資料。未註冊、未啟動原版客戶端，實機 OPEN。
