# 副本首通回歸測試

在專案根目錄用 PowerShell 7 執行。第一行測新包與舊存檔遷移，第二行可對尚未打包的原始碼執行相同測試。

```powershell
./work/codex/integration/duty-first-clear/check.ps1 -Stage v2-d0sw5_99 -LegacyStage v2-hn1a59ea
./work/codex/integration/duty-first-clear/check.ps1 -Source -LegacyStage v2-hn1a59ea
```

省略 `-LegacyStage` 可只跑現版的六個程序。單獨用 `-Stage v2-hn1a59ea` 會重現舊包缺陷並傳回非零結束碼。每次只建立新的 `work/e27/suite/results/duty-first-clear-<GUID>/`，摘要在 `summary.json`，各程序的 `*.log` 可搜尋 `DUTY_TEST` 與 `FAIL`。不接受外部存檔路徑。

## 覆蓋範圍

- `-Stage` 核對發行清單內五個 DLL 與三份副本資料的 SHA-256，執行前後重查載入目錄。所有建置和測試輸出留在該次 GUID 內。只使用本機 SDK、離線套件和專案資料。
- 每個情境透過 `RunService` 建立兩名全新的 40 級角色。從 `Bridge.Handle` 進入內建的 `duty start`，該指令略過解鎖任務。設定 `OF_DUTY_COMBAT=0`，以 `DutyHost.OnInstanceDefeat` 模擬伺服器已確認的尾王死亡，再交回 `Bridge.DutyAnswer`。測試讀取 `duty-state.cleared`、通關回條與實際角色餘額。未執行正式網路入口、遊戲畫面或副本戰鬥，也未驗證客戶端顯示。
- `off` 和 `on` 分別從關閉與開啟商城貨幣開始，依次建立角色、完全結束重開、切換開關再重開。比對同一角色重打、不同副本、同一存檔切換角色、進行中拒絕切角、錯誤區域、撤退、全滅離開和重複判勝。檢查超過金幣上限時整筆拒付，之後重打不補發，剛好抵達上限則全付。
- `legacy-on` 和 `legacy-off` 使用舊 DLL 寫出新測試角色，接著由目標版開啟兩次。保留舊商城紀錄作為首通證據。舊存檔如果沒有任何持久化的通關證據，升級後第一次完成仍按首通給付，之後不再重付。全程不手寫角色存檔。

## 這次核對

舊包 `v2-hn1a59ea` 的六程序共 360 項斷言中有 34 項不符。切到 B 時繼承 A 的已通關清單，B 漏領 400 Gil。重啟後清單遺失，A 再領 400 Gil。這些斷言會在不同開關組合重複檢查同一問題。

新包 `v2-d0sw5_99` 的相同六程序全部通過。再含六個舊包升級程序，共 492 項斷言全數通過。A 重啟時持有 CFC 2、4，B 持有 CFC 4。重打 CFC 4 的 Gil 為 0，原始經驗仍為 23,500，此測試等級折算後為 606。商城貨幣開啟時首次為 108、重打 54。詳細版本、SHA-256、兩次結果資料夾與對應日誌行號見 `verified.json`。
