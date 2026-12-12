# 共用群組的戰鬥實例核對

**MEASURED-static** 先看[前層](../duty-layout-filters/STATUS.md)的 8 筆 SharedGroup。它們指向三份子資源，都沒有直接的 BattleNPC 實例，也沒有下一層群組。再核對同一批 73 份 planmap 的全部 984 處共用群組引用，沿四層共找到 257 份不同的 SGB、1,083 個解碼實例。沒有直接標為第 9 類的戰鬥 NPC。未據此新增敵群或判定不存在敵人。

|CFC|來源|實體引用與子資源|解碼結果|
|---|---|---|---|
|88|LVD_bnpc_01、02、02_real|六處均指向 sgpl_a2fa_core.sgb|五個 TargetMarker、一個未命名類型 70|
|1008|LVD_bnpc_perform_03|10917554 指向 sgbg_x6d6_a3_gmc06.sgb|一個背景、一個聲音|
|1008|LVD_bnpc_perform_03|10917739 指向 sgvf_x6d6_b3412.sgb|一個特效、兩個聲音|

## 來源及重現

執行 `py -3 -B -X utf8 work/codex/expansion-handoff/duty-shared-groups/verify.py`。基準 1807ee7。只沿[已核對圖層](../../reference/r10-duty-settings/verified.json)的實際引用讀取素材，素材索引以唯讀模式開啟。每層新增 189、36、18、14 份。逐檔核對原始 SGB1 檔頭、路徑、SHA-256 和解碼出的類型與實例編號組合。組合可在原始位元組中重複出現，不能當成唯一位移。類型編號對照本機素材的 batch_scene.py，沒有執行該程式。

[逐檔與逐場證據](verified.json)包含各層連結與類型計數。相同子資源只計一次。原始類型 70 共 10 筆，出現在 88、243、652、746、790 可達的子資源中。**OPEN** 類型 70 的用途、動態召喚、圖層啟用與真正的出生點。這次只作靜態排查，不產生執行規則。下一步先核對類型 70 的本機定義與候選用途，不可將未知物件改作敵人。
