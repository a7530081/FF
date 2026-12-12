# 68099 乙太之光廣場情報

MEASURED　基準 a2be7f22。接在 job-trade-battle/trade.patch 後試套 [interview.patch](interview.patch)，沿用預設關閉的 ObserveJobInterview。根目錄依序執行 `py -3 -B work/codex/expansion-handoff/job-planner-interview/verify.py` 和同目錄的 rollup.py。

從區域 132 的 LVB 清單定位 planner.lgb。三名對象均有唯一 Type 8 配置。[位置與雜湊](verified.json) 記錄與共用搜尋標記 6877322 的水平距離，未用距離推定互動範圍。

|監聽列|角色|配置|IsAnnounce 欄位|位元|
|---|---|---|---|---|
|0|伯娜迪特 1000146|1141124|UI8BL|1|
|1|奧斯沃爾德 1000184|1141175|UI8AL|2|
|2|麥森塔 1001276|2257767|UI8BH|3|

第二列未見 Level 表對應，依 QST_ENPC_006 的物件編號與 ACTOR2、監聽列匹配。IsTodoChecked 與 GetTodoArgs 讀取 UI8AH，門檻 3。1021871 是下一段回報目標，不計入情報。

INFERRED　每次由宿主證實有效交談，個別計數與總數分開記錄。獨立副本從第 1 段開始，六種順序共 324 項檢查，192 次拒絕，含重開、重送、錯位置、換次與取消。全部再向無雙齋回報至第 3 段。原 240 段缺口剩 6。

OPEN　配置啟用、場景、角色位置與任務介面實機未驗。
