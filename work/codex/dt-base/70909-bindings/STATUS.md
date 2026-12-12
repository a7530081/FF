# 70909 場景 15 角色順序

**離線重播通過，預設關閉。** 726 項檢查，453 次拒絕，三個選項各通過一次。

基準 a5c5cda，僅取代 dt-base/multi-talk 內的 70909。MEASURED-static，場景 15 原有兩個角色之間補回 LOC_ACTOR_06、07、04、05、08。完整順序 1045158、1032779、1036118、1036119、1026571、1050248、1054043。

場景 15 可見 QuestReward 和 QuestCompleted。場景 16 的影片與訊息未證明是領獎前置，保留 OPEN。宿主須確認角色順序、場景及選擇，未接實機。

依 [verified.json](verified.json) 內的順序套入全新副本。從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/dt-base/70909-bindings/verify.py`。測試僅用合成角色與宿主資料。未註冊、未啟動原版客戶端，實機 OPEN。
