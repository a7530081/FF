# 24 條返區與 20 段指定動作

MEASURED　基準 21b2af09。從根目錄執行 `py -3 -B work/codex/expansion-handoff/job-return-complete/verify.py`。依 job-return-report 全部前置順序，在 action.patch 後套 [extra.patch](extra.patch)。在獨立副本重跑前批 21 條及 68118、69614、68098。合計 24 條到回報，其中 13 條返區後直接回報，另有 11 條共 14 次互動。68098 先驗缺交付不能通過，交付後重開，錯誤嘗試識別不能接續。詳見 [verified.json](verified.json)。

更正前批三個未定位階段。Level Type 8 及區 418 實際配置均唯一命中下列七個目標，詳見 resolved 欄。

|階段|區域圖層|Level|
|---|---|---|
|67236／2|QST_JobMch401_1|5918195、5918236、5918355|
|67239／3|QST_JobMch500_1|5918520、5918541、5918549|
|67243／3|QST_JobMch540_2|5918701|

合計 20 段動作、40 種順序、1,854 項斷言含 1,144 個動作反例。前批已包含在內。

INFERRED　可信宿主須確認動作效果與目標所在實例。僅接受已核對的動作編號和旗標變化，預設關閉。

OPEN　未證明等價動作、圖層啟用時機、真實戰鬥及返區。68098 的交付與返區仍沿用 job-trade-battle 的條件假設。未測實機。
