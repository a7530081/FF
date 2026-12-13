# 67201 信賴導航跨過短期收據保留範圍

**MEASURED** 基準 ecb867fb。兩個獨立副本使用同一份 Probe.cs，三答乘三種選獎。各在交件前插入十次帶錯操作編號的歷程。九次傳送均成功，含六次替代合成落點。

|版本|檢查|預期拒絕操作|正確領獎|
|---|---:|---:|---:|
|[先前提案](../67201-receipts/STATUS.md)|2,713|1,674|0／9|
|保存歷程摘要|2,758|1,674|9／9|

舊版另有九次正確交件回傳 missing-travel-record，測試確認金額不變。SaveStore.cs 的 FullResultsPerCharacter 為 8。ApplyRetention 會移除不需保留的舊收據。新版將已接受的觀察、操作編號及完整歷程摘要保存在任務進度，重開後不依賴前一筆操作的回覆。原始觀察仍由宿主保留並重送。更改前段事件、同步竄改兩個落點、混用不同嘗試均拒絕。未調整全域保留規則。

**OPEN** 這是替換提案。預設關閉，未註冊。沒有摘要的舊進度不能直接轉用。未測既有存檔相容性、實際角色啟用或傳送。未證實 5890159 是真實落點，非副本待補證仍為 23 件。

依序用 py -3 -B -X utf8 執行本目錄 verify.py --control、verify.py、compare.py。套用依 verified.json，末三份 travel-guard.patch、history.patch、travel67201.patch 取代上一版的末兩份。對照結果和雜湊見 comparison.json。
