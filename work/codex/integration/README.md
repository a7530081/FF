# 本機伺服器整合驗收

**架構轉換已合入主樹。** 以 8c2e9748 建置的候選 `v2-69e8abc656a270a1` 已放在遊戲目錄下的 `server/releases` 並完成離線複驗。沒有開啟伺服器、遊戲或讀取既有角色。正式來源已更新，日常入口會重建同一份程式，未將啟動路徑改指封存套件。

## 2026-12-20 三城後續驗證

[泰坦後 24 站](arr-continuation/README.md#泰坦後至石衛塔)通過分段離線重播。[石衛塔](duty-availability/README.md#石衛塔尾王與武器)另驗證非商店武器。隔離套件 `v2-ae72d205088dc093` 通過 1,531 項主機自測及 12 組設定。下方早期版本的驗收數據保留供歷史比對。

## 2026-12-17 架構轉換與效益

|範圍|改動|同機離線結果|
|---|---|---|
|[主機輸出](../../../src/Reimagined.OriginalFront/BatchWriter.cs)|正式與候選建置共用單一路徑，鎖外編碼並重用緩衝區。|[同一批 64 筆訊息](../server-v2/bench/Program.cs)暖身後，每批額外配置從 8,272 降至 0 B。中位數 616.6 到 321.2 ns。位元組逐一核對，包含換行和超大批次，另測斷線與寫入失敗後的恢復。|
|[任務目錄](compiled-routes/README.md)|兩端核對共用清單、批次登記並按區域共用 NPC 表。|同一批 19 筆登記從 412,064 降至 27,888 B，減少 93.23%。中位數 297.1 降至 17.8 μs。65 個互動點只讀 14 份 NPC 表。|
|[啟動與收尾](../../../work/original-client-run/content_profile.ps1)|先核對兩端設定。前端結束後，規則端最多有十秒寫完進度。|已用模擬程序核對正常退出、逾時、啟動失敗與環境還原。逾時會警告，尚未驗證玩家實際退出。|
|[測試選擇](../../../tools/suite/impact.py)|依變動範圍選取事先審核的純離線案例。共用程式變更時跑完整清單，從空目錄建置。|本輪 29 個專案、77 組回歸。可精確定位的局部改動才縮小範圍。|
|[區域與碰撞](terrain-runtime/README.md)|原有 34 張，選用後 54 張公開地圖，另有 7 張獨立戰場。|27 張地形只放本機。檢查 234 個落點、101 筆互動紀錄，涵蓋 98 個相異位置。戰場需另通過進場條件。|

[量測摘要及原始報告指紋](measurements.json)列出測試名稱、位元組數和時間。耗時只涵蓋各自的局部測試。網路延遲、實機幀率、完整登入時間沒有量測。主線尚未能從開場一路正常遊玩到 7.3。

## 已驗證與缺口

|範圍|已驗證|仍缺|
|---|---|---|
|[主線](story-coverage/report.md)|1,035 個主線 ID 的可選來源從 290 增至 309。預設目錄仍為 143。|726 筆缺入口。部分已登記任務仍需前置、戰果與自然到達路徑。這個數字無法換算實際可玩率。|
|[三城](arr-continuation/README.md)與[競賽](route-qb59/host/README.md)|60 組設定。新增 66347 的敗北、重試、回區、交件與重載。可選至 66488，含 CFC 8、57、11。|後段驗接取條件，沒有整段自然通關。66347 的時序與炸彈條件為近似值。66393 另見[泰坦試驗](arr-continuation/README.md#泰坦試驗)。|
|[資料片](compiled-routes/README.md)|一般章節 14 筆，加場景試驗後 35 筆。19 筆新路線完成 7,834 項檢查。|18 個合成起點，只有 67984 接 67985 在同一角色上連續驗過。24 處淡出需確認畫面恢復。另 5 筆保留。[舊索引](expansion-gaps/README.md)供編譯前核對。|
|[野外目標](field-objectives/README.md)|67121、67128 以伺服器核發的單次擊殺紀錄推進。2,560 項驗證包括 36 次擊殺、10 次取獎、77 次重載。|前置 67120、67126 尚缺。397 區每次一份是近似值，401 區名稱仍待核實。|
|[職業](job-coverage/RESULTS.md)與[技能](skills/README.md)|載入 19 職，整合[蒼天三職判定](job-entry/README.md)，有合成條件與[隔離戰鬥](optional-engine/README.md)結果。|未驗自然轉職流程、獲得水晶與技能列刷新。|
|[副本](duty-availability/README.md)與[難度](difficulty/README.md)|新生 23 場中 13 場可建場並驗回呼。補足[八人建隊](duty-party/README.md)，[77 號場地](duty-77/README.md)核對裝等、八人進場和離場。|另 10 場仍缺場地或戰果。77 的驗收場地不自動判勝，已有八人結算合約不受影響。[資料片 72 場](expansion-duty/README.md)只有資格檢查。|
|[住宅](mist-landing/README.md)|135 與 339 雙向步行、[渡輪資格](mist-gate/README.md)分別驗過。單一正式程式通過 644 項步行、139 項渡輪檢查。|[66750](mist-unlock/README.md) 未自然完成。未測購地、室內擺設與正式介面。|
|[金碟](gold-activity/README.md)、[商城及郵件](mail/README.md)、[其他系統](system-matrix/README.md)|八條往返交通和六種機台練習。系統清單 47 項中 22 項有部分操作、22 項預檢、1 項規則、2 項歷史活動。|未驗正常取得 65970 資格，練習不扣款、不派彩。多個系統仍缺完整互動或獎勵依據。|

玩家只需參考[集中實測清單](../takeover3/live-batch-next.md)，未到進度就略過。這次未要求追加操作。

## 同一版本的證據

- [核對摘要](verification.json)記錄 7 份候選檔、5 個執行模組、40 個副本輸入、1,123 份外部依賴及 81 個應不存在的替代路徑。外部依賴留在專案內，與副本清單可能重疊。
- 主機自測 1531／1531。隔離建置與候選的檔案雜湊相同。[服務驗證](verify_host.py)共 60 組，再由[候選核對](verify_release.py)逐組比對原始紀錄、模組雜湊及條件。三城同時選用宴會、場景試驗和系統時分別登記 299、302、303 筆任務，含主線之外的定義。
- 來源回歸使用 `20261217-180943-impacted-d2a46e29`，77／77 通過，含建置共 587.8 秒。第一輪 75 組中的七項失敗已逐一修正。另有 9 項獨立模組重跑。這些測試各自使用隔離環境，不能合併算成一次實機。
- 移除五個重複來源位置、一份過時修補和一份舊建置檔，以及 17 處失效的編譯傳參。清除 345 個已淘汰的隔離建置子目錄，20,754 個檔案，合計 3,825,668,081 B。只統計檔案大小。舊的原始工作目錄、復原版本、原始證據及存檔均保留。

## 本機再次核對

在 Codex 專案根目錄使用原有環境。最後一行只比對當時的隔離輸出，須保留該次工作目錄。檔案有變動或輸出清除後須另建新批次。

```powershell
$python = 'work/original-client-study/venv/Scripts/python.exe'
& $python -B -X utf8 tools/suite/run.py impacted --base c688cd35 --workers 5 --build-m 3 --parallel-offline
& $python -I -S -B -X utf8 work/codex/integration/verify_release.py --release v2-69e8abc656a270a1 --stage v2-bl0ggpam --results services-zdmdh3tu --profile integration-external-v7 --expect d7593f88d72be1c11b0fd317e22936c33b7dab091ed33bb73b789594fc03f56a --source-label 8c2e9748 --compare
```

來源提交用於查閱。是否為同一建置以實際 SHA-256 比對為準。另見[建置程序](../server-v2/README.md)與[外部依賴核對](dependencies/README.md)。
