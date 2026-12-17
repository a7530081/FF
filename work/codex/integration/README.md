# 本機伺服器整合驗收

**候選 v2-ca2d73d18c7a21e4 已通過離線核對，尚未啟用，也沒有原版客戶端實測。** 2026-12-17 以 e7fcca85 建置，舊版保留。這個版本適合接續做隔離驗證。遊戲仍未能從開場一路正常遊玩到 7.3。

## 目前可以驗證的部分

|範圍|已驗證|仍缺|
|---|---|---|
|[主線](story-coverage/report.md)|1,035 個主線編號中，預設登錄 143、另有 131 筆新生試驗來源、16 筆資料片試驗。分開選取，合計 290。|745 筆未接，另有已登錄但缺前置、戰果與自然入口。沒有用登錄率換算通關率。|
|[三城](arr-continuation/README.md) 與 [利姆薩連續重播](arr-route/README.md)|已核對三城到 66346 的選取設定。兩套分段重播各 12 條到 66058，其中一套附 84 次首領戰。|[66347](route-qb59/README.md) 的競賽仍缺可授獎的實際戰果。後段重播不代表自然走過此處。|
|[資料片](expansion-gaps/README.md)|16 筆中含 12 筆對話試驗與 4 筆條件互動。另可查詢[章節前置](chapters/README.md)。|3.x 至 7.3 共 737 筆，717 筆未掛載、4 筆受主機排除。5.x 的 69546、69550 有未對應過場，先不認定可通關。|
|[野外目標](field-objectives/README.md)|67121、67128 以伺服器核發的單次擊殺紀錄推進。2,560 項驗證包括 36 次擊殺、10 次取獎、77 次重載。|前置 67120、67126 尚缺。397 區每次一份是近似值，401 區名稱仍待核實。|
|[職業](job-coverage/RESULTS.md) 與 [技能](skills/README.md)|正式清單可載入 19 職，蒼天三職已另跑[隔離引擎戰鬥](optional-engine/README.md)。|隔離戰鬥尚未證明正式轉職、取得水晶、技能列和後續任務鏈。|
|[副本](duty-availability/README.md) 與 [難度](difficulty/README.md)|新生 23 場中 13 場能建場並驗通關回呼。252 筆難度資料含極、零式和絕。|10 場仍缺場地或判勝資料。[資料片 72 場](expansion-duty/README.md) 目前只核對資格。查到難度未代表能排隊進場。|
|[住宅](mist-landing/README.md)|135 與 339 雙向步行、[渡輪資格](mist-gate/README.md)分別驗過。兩種建置各 644 項步行、139 項渡輪檢查。|[66750](mist-unlock/README.md) 未自然完成。未測購地、室內擺設與正式介面。|
|[金碟](saucer-games/README.md)、[商城及郵件](mail/README.md)、[其他系統](system-matrix/README.md)|47 列功能中 16 列有部分操作，24 列提供預檢，5 列只有規則，2 列是歷史活動。|多個系統沒有完整互動或獎勵依據。總類和子項可能重疊。|

玩家只需參考[集中實測清單](../takeover3/live-batch-next.md)。未到該進度就略過。缺少的掛接與可離線查明的項目由工程端處理。

## 同一版本的證據

- [核對摘要](verification.json)記錄 7 份候選檔、5 個執行模組、40 個副本輸入、990 份外部依賴及 56 條原應不存在的替代路徑。外部依賴留在專案內，與副本清單可能重疊。
- 主機自測 1,531／1,531。隔離建置與已安裝候選的清單和檔案雜湊相符。[服務驗證](verify_host.py)共 47 組設定，再由[候選核對](verify_release.py)逐組重查原始輸出、模組雜湊及條件。合併測試可見 159 筆主線，未加選新生其他試驗。
- 20261217-163346-fast 共 46 組通過。上一輪 44 組通過、2 組因程式更新而被略過，已重建並全部重跑。章節檢查 1,533 項通過。此批分項與利姆薩長程重播各有自己的執行紀錄，沒有併算成一次實機。
- 已有的預設啟動流程不會自行切換到這個候選。清單驗證不授予任務資格，亦不啟動遊戲、監聽、連線或讀玩家存檔。

## 本機再次核對

在 Codex 專案根目錄使用原有環境。此指令讀當次的隔離輸出，須保留其工作目錄。若外部資料已更新或輸出清理後缺失，應重新建置驗收，舊摘要只保留為歷史紀錄。

```powershell
$python = 'work/original-client-study/venv/Scripts/python.exe'
& $python -I -S -B work/codex/integration/verify_release.py --release v2-ca2d73d18c7a21e4 --stage v2-8h62dpsb --results services-a1n700dp --profile integration-external-v5 --expect 27bf282c4f766e4d75e5062acfd16dd1b151c26190561d9df4a612a9d56e0166 --source-label e7fcca85 --compare
```

來源提交用於查閱。是否為同一建置以實際 SHA-256 比對為準。新的驗證批次沿用[建置程序](../server-v2/README.md)與[外部依賴核對](dependencies/README.md)，不要沿用舊測試編號。
