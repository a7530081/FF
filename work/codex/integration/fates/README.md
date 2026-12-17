# 危命任務

**正式可開場 0 場。** 主機可查詢現有記錄與所在地區的限制。17 區 389 筆定義對應 360 處範圍，排除 3 筆空白名稱和 2 筆季節限定資料後，可查 384 筆。尚未提供可信的開場排程、目標數、時長、敵我歸屬或獎勵。

## 核對依據

|來源|交叉核對與限制|
|---|---|
|[區域表一](../../../../data/original-client/e27-fate-1/fates.json)與[登錄表](../../../../data/original-client/e27-fate-1/register.json)|207 筆、10 區、193 處。達標數與秒數是空值。|
|[區域表二](../../../../data/original-client/e27-fate-2/fates.json)與[登錄表](../../../../data/original-client/e27-fate-2/register.json)|182 筆、7 區、167 處。達標數與秒數標記 OPEN。沒有把推定半徑當成參與範圍。|
|[觀察記錄](../../../../data/original-client/e27-sys-fates/fates-2x.json)與[登錄表](../../../../data/original-client/e27-sys-fates/register.json)|151 筆均已對上識別碼、名稱、區域、場地、規則與等級欄位。276 個怪物名稱與基底組合有 1 個空名排除。這 151 筆已包含在 389 筆中。|

[載入器](../../../../src/Reimagined.OriginalFront/FateActivityCatalog.cs) 只讀以上六份檔案，正規化換行並核對 SHA-256。三份登錄表均未開放，資料缺漏、識別衝突或未核准的變更會停用查詢。45 筆共用場地，不能用站立位置推斷是哪一場。

## 服務範圍

[FateActivity](../../../../src/Reimagined.OriginalFront/FateActivity.cs) 沿用 `OF_E27_FATES=1`，預設關閉。內部請求為 `fates-op`，回覆為 `fates-result`。不接受自報場次、時間、位置、獎勵、擊倒與進度。

- `status` 依主機目前角色與所在地區查核，未收錄地區回傳 `covered=false`，參與及領獎均關閉。
- `list` 僅列當區候選，以到靜態中心的水平距離排序，每頁最多 24 筆。`inspect` 僅接受當區未排除的識別碼。等級欄位只用於比較，不觸發同步。
- `join` 會拒絕未開放場次。換區未完成、身處副本、角色不符或死亡回程中也會拒絕。
- 一般野外擊倒缺場次與參與者證據，無法用同名怪物代替。保留[原有場次規則](../../../../src/Reimagined.OriginalFront/E27/FateSession.cs)的合成計分、逾時與單次結算檢查，不扣物、不修改任務或錢包，也不讓觀察資料啟動發獎。

## 離線驗證與待測

在專案根目錄以 PowerShell 執行 `& ./work/codex/integration/fates/check.ps1`。使用本機工具與獨立暫存目錄，不開監聽、不啟動遊戲或讀取玩家資料。[64 項檢查](../../../../src/Reimagined.OriginalFront/FateActivityChecks.cs)全數通過，包含逐區分頁、重疊場地、切角、錯區、偽造、重播及缺件。建置 0 錯誤、0 警告。

目前不排玩家測試。工程端先取得實際場次時序、歸屬、目標及結算來源。具備入口後，僅須順路觀察一場的開始、等級同步提示、可歸屬的進度以及結束畫面。沒有對應場次時不用停留等候。
