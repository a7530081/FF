# 66726 護衛任務服務驗收

正式主樹已採用烏爾達哈預檢設定跑到第 7 站。CFC 66 報名遭拒，關閉主機並重讀後仍在第 7 站，沒有發放獎勵。這一輪尚未驗證三城正式設定與發行套件。

使用新建的 50 級咒術師，測試裝備的平均裝等為 115。先確認沒有前置時遭拒絕，再只設定 66725 已完成，沒有發放前置獎勵。正式主機以 `Bridge.Load`、`Handle` 和 `Tick` 處理任務、移動與副本報名。每次使用新的 GUID 目錄，不能傳入既有角色路徑。沒有監聽、外部連線或遊戲畫面。

## 重跑

從專案根目錄啟動 PowerShell 7。第一行使用三城正式設定與主樹程式。第二行只用於正式選項尚未上線時的預檢，沿用 `uldah-dawn`，在驗收程序內加上 `OF_MOOGLE_ESCORT=1` 和 `OF_QUEST_TRIAL` 的 66726。套件複驗可另外指定 `-Stage` 與建置目錄名稱，會比對清單及實際載入的五個 DLL。

```powershell
& work/codex/integration/moogle-host/check.ps1 -Profile all
& work/codex/integration/moogle-host/check.ps1 -Profile uldah-escort -DawnOverlay
```

## 覆蓋與邊界

- 在區域 133 使用測試定位接取及交談，透過主機的 `ArriveTravel` 進入區域 152，接著用測試定位觸發 4500856 並與 1008276 對話。這段未驗城市導航或玩家手動過圖。
- 護衛生成後沿同一張地形繞行。沿用 `moogle26-field` 先前驗過的三個轉向區域，實際呼叫 `FindWalkPathToward` 求路，每三個 tick 送一次不超過 0.30 公尺的角色移動。護衛由場地系統自行追隨。檢查演算期間身份不變、沒有瞬移、未提前推進，並核對主機輸出的生成、移動和消失訊息。
- 每個可推進步驟都在主機回傳後檢查任務序列及重複送出。拒絕客戶端聲稱護衛已抵達、錯誤接觸物件與重疊擺位。只在主機觀測到活著的同一名護衛到達後才允許接觸 2003347，隨後與 1008277 對話、接觸 2003046，停在第 7 站。
- CFC 66 必須已存在於目錄、無法進場、未解鎖且未通關。透過 `duty-op register` 確認拒絕原因為 `duty-field-unavailable`。拒絕直接回報通關和領獎，關閉主機後只重讀本次新角色，確認任務仍在 7，金幣、經驗、物品、信件及領獎記錄均未改變。
- 所有訊息由測試程式在程序內發出。驗收不涵蓋客戶端模型、字幕、點擊、畫面顯示、副本 66 內容或任務結算。

## 證據

每輪的記錄在 `work/e27/suite/results/moogle-host-<GUID>/`。成功才輸出 `result-<設定>.json`。開關實際來源以 `applied.selector` 和 `applied.preview` 判定。

- `moogle-host-2112ef1aff05415cb8f56ee59b42d4c7` 預檢發現 `Bridge.Load` 在建立 `FieldWorlds` 前就綁定護衛方法，導致執行階段無法建立委派。主程式的初始化順序修正後，下一輪正式主機可運行。
- `moogle-host-d42190e5d84b42bd8d71be336bd6baa2` 的 `uldah-escort.log` 顯示副本註冊遭拒。核對 `DutyHost.CanEnterField` 後將驗收收緊，僅接受 `DutyHost.FieldRefusal`，其他拒絕原因皆視為失敗。
- `moogle-host-36360edec01e440d94185a2ef74f0a53/result-uldah-escort.json` 記錄 226 項檢查，使用正式主樹配合明確的 `-DawnOverlay` 預檢，包含 19 筆任務拒絕。9 段路線共 455.95 公尺，最大間距 2.024 公尺。主機發出同一護衛的生成 1 次、移動 408 次、消失 1 次。
- 第 4,821 個 tick 角色距目標 5.79 公尺、護衛距目標 6.59 公尺。實際接觸請求遭拒 `escort-waiting`。第 4,828 個 tick 主機才觀測到護衛抵達。這兩個時間和移動訊息數都是本次觀測值，路徑重新求解後可能變動。若未採樣到玩家先抵達的時間窗，`waiting=false` 該案例須另驗。
