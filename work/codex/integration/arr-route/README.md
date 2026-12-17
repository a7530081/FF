# 利姆薩兩職連續重播

**兩套既有離線重播均到 66058。** 表中數值來自分段整合驗證。角色從合成起點接續，部分早期戰鬥由測試資料帶入，當時 66347 使用對話推進。目前[長程測試](../../takeover3/arr-city-rules/Program.cs.inc)已改走[碎岩競賽](../route-qb59/README.md)，另以利姆薩樣本 0、7 驗證該段。舊結果不代表整條路線自然通關。

|本機結果編號|檢查|成功路線|回報存回|另驗副本首領|實際重試次數|
|---|---|---:|---:|---:|---:|
|20261217-155444-fast|ArrDutyContinuous|12|732|84|6|
|20261217-161032-fast|ArrLimsaContinuous|12|732|未計|7|

兩輪各用斧術師與秘術師，每職六種順序。每條路線核對 61 次回報存回、救援分支、兩條要塞前置、會議與 66058。當次發生的重試集中在救援 62、營火及龍戰。已保存的進度必須與各自階段相符。每輪 12 組要塞戰鬥 65 均首次擊敗 21 個目標。

原本兩條路線會在橋邊停住。重播控制器會保留短於舊到點半徑的轉角，並在看見低處目標但無可行路線時重新找路。沒有改動一般角色移動或強制傳送。另把工作程序的失敗和各路線輸出隔離，避免四個程序交錯寫入時把缺少結尾的路線判成通過。

副本版本另按[七個目標清單](../../../../tools/suite/check_duty_route.py)逐條核對死亡、血量和指定技能。1039、1040 使用舊版比較設定，1046、1047 部分名稱仍為候選。第二輪未啟用此組戰鬥，不能把兩次相同路線里程相加當成 168 場實戰。

## 重跑

在專案根目錄依序執行。使用本機已有環境，隔離建立測試角色，不讀玩家存檔。詳細紀錄留在 `work/e27/suite/results/<編號>/logs`。

```powershell
$python = 'work/original-client-study/venv/Scripts/python.exe'
& $python -B tools/suite/run.py fast --parallel-offline --only 'suite-selection,ArrDutyContinuous,arr-worker-errors,arr-limsa-errors,duty-hp-evidence'
& $python -B tools/suite/run.py fast --parallel-offline --only 'suite-selection,ArrLimsaContinuous,arr-worker-errors,arr-limsa-errors,duty-hp-evidence'
```

[路線逐項檢查](../../../../tools/suite/check_arr_continuous.py)與[測試選取](../../../../tools/suite/check_selection.py)會拒絕漏段、重複或跨角色代答。通過只證明上述離線範圍。
