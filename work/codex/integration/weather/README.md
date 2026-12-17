# 天氣與時間的伺服器查詢

主機使用目前區域和 UTC 時間計算天氣。收藏和釣魚可以共用同一份讀值。查詢沒有發獎、獲得條件或修改時鐘的權限，不需另建計時器。

## 接入

- `OF_E27_WEATHER_TIME=1` 才會註冊查詢，預設關閉。服務名稱為 `weather-op`，僅接受 `{"type":"weather-op","op":"status","ctx":37}` 這類查詢。回覆為 `weather-result`，含配對編號、成功與否、原因及資料。自行指定時間、角色、區域或天氣會遭拒絕。
- `WeatherActivity.EtMinuteOfDay(unixSeconds)` 取得艾歐澤亞時間的當日分鐘數。負值傳回 -1。時間換算不需要開啟查詢。
- `WeatherActivity.At(context, location, utcNow)` 供伺服器在同一個動作中使用當次區域和 UTC 時間。成功時回傳區域、天氣表與天氣編號、名稱、時分、當期起始及下期起始的 Unix 秒數，並標示是否為副本固定值。無依據時回傳空值。欄位 `NextPeriod` 指換算時段的邊界，固定天氣不隨時段改變。
- 城鎮與野外遵照原有 `OF_WEATHER`，設成 0 時不將顯示用的替代值當作有效條件。副本另需 `OF_E27_WEATHER_DUTY=1`，且僅接受單一氣象的區域。換區途中、無對應表、表格毀損和負時間均拒絕提供判定依據。

## 來源與交叉驗證

沿用 [weather_front.py](../../../original-client-run/weather_front.py) 的 `weather_value`、`weather_for` 和 [e27_weather_time_duty.py](../../../original-client-run/e27_weather_time_duty.py) 的 `resolve`。資料來自 [weather-rates.json](../../../../data/original-client/weather/weather-rates.json)。每遊戲小時為實際 175 秒，每期 1,400 秒，每日 4,200 秒。分布依累積比率計算，979 區的累積終值為 90。132 區有相同天氣編號分布在不同區間，按原表順序保留。

可在專案根目錄離線重跑以下驗證。

```powershell
& ./work/codex/integration/weather/check.ps1
& ./work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 ./work/original-client-run/e27_weather_time_check.py
```

- 建置 0 警告及 0 錯誤，服務測試 53/53 通過。含重送、換區、跨時段、錯誤欄位、資料缺失、停用、32 位元運算，以及一整天 4,200 秒逐秒時間比對。
- [reference.py](reference.py) 呼叫原有 Python 純函式，獨立比較 C# 結果。1,234 區 × 519 期，共 640,446 筆結果，涵蓋累積終點 90 和 100 的全部餘數。另外逐區核對副本分流，單一氣象 948 區，其他 286 區拒絕讀值。兩端資料流 SHA-256 同為 `CCFA9FD3B3656EF7C55AF934A145EEE948FB8A25F6E81CA19CACDA9E006526B1`。
- 既有前端檢查 6,622 項通過。另以副本條目為單位的 1,000 筆對應中，有 793 筆為單一氣象，與前述全區域筆數的分母不同。

## 實機與缺口

下一次在任一主城或野外操作時，順手記一次區域、當地時間與客戶端顯示的遊戲時分和天氣即可。若恰逢遊戲時間 00、08 或 16 時，再觀察天氣轉換即可，不必專程等待。前端本來就有過渡時間，顯示未實測。多天氣副本的腳本變化、個別探索點與魚種要求仍需各自證據，不因取得當下天氣而自動解鎖。
