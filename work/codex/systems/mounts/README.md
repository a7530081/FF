# 坐騎與寵物開發包

MEASURED-static。基準 c4bdf6d255f40a7e09b9214804d88dacfbcdc2f3。獨立副本套 mounts.patch，Travel.Checks 通過 31/31，新增地面進水清乘客與隊員坐騎的案例。既有寵物流程另驗證 4/4，包括兩個有效召出、未擁有者拒絕、收回。

執行既有 Python -B -X utf8 extract.py 可重建 out/ 原生資料，小樣本見 sample.json。將基準的獨立副本放 local/，套用修補後執行 Travel.Checks，再用同一 Python 執行 check-minions.py。OPEN：原版搭乘、入水動畫及寵物可見狀態待依 live-checklist.md 實測。
