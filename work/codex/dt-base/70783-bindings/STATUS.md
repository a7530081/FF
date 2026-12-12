# 70783 戶外物件進度與演員綁定

**離線重播通過，預設關閉。** 406 項檢查，358 次拒絕，兩種後段 BH 值均通過合成結算。

基準 a5c5cda，僅取代 dt-base/six-returns 內的 70783。MEASURED-static，QuestDefineClient 十一個 BIND 對應第 3 段槽 32、第 4 段 43–45、末段 47–53。第 2 段入口 2014472 讀 BL 與旗標 1。場景 20 有 ProgressTodo 與同步，22、24 只設旗標。

INFERRED，入口要求未採計且實例、進度與同步皆成立。物品 2003709 從 CH 到 BH，後段 BH 0、1 均重播，不推論物品消耗。其他物件效果、宿主同步時機與實機派發 OPEN。

依 [verified.json](verified.json) 內的順序套入全新副本。從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/dt-base/70783-bindings/verify.py`。測試僅用合成角色與宿主資料。未註冊、未啟動原版客戶端，實機 OPEN。
