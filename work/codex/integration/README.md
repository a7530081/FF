# 本機伺服器整合驗收

**候選 v2-e1ba7d19d1875018 已通過離線核對，尚未啟用，也沒有原版客戶端實測。** 2026-12-17 以 77a7e6d6 建置，舊版保留。這個版本適合接續做隔離驗證。遊戲仍未能從開場一路正常遊玩到 7.3。

## 2026-12-17 暫停位置

- [5.x 過場](scene-front-5x/README.md)已接入選用試驗，預設關閉。其他條件均滿足時，關閉過場試驗可選 14 筆共 61 次場景回覆，開啟後可選 16 筆共 72 次。原始試驗清單保留 16 筆共 69 次。待實機看續播、取消、跳過和選獎。
- 66347 的[地形](route-qb59/geometry/README.md)與[靜止目標](route-qb59/immobile/README.md)分別驗過。隔離版 77 項通過。大石原本移動 10.137 公尺、命中 3 次，改為靜止後兩者歸零，可選取版本只記一次擊破。修補仍在隔離副本，主機尚未套用。恢復時先查目標選取、競賽時序、角色存活與可核對的戰果，再接通結算。
- [蒼天三職](job-entry/README.md)合成流程 587 項通過。[金碟機台](gold-activity/README.md)六種練習在兩種建置各通過 5,876 項，沒有發放獎勵。[園藝](gathering-action/README.md)僅 10／12 個位置通過，仍有兩處找不到站位。三者均未啟用。
- 既有主機的測試路徑與候選保持分開。尚未套用[零耐久顯示修補](repair/zero-condition.patch)。本輪沒有啟動遊戲或要求玩家追加操作。

## 目前可以驗證的部分

|範圍|已驗證|仍缺|
|---|---|---|
|[主線](story-coverage/report.md)|1,035 個主線編號中，預設登錄 143、另有 131 筆新生試驗來源、16 筆資料片試驗。分開選取，合計 290。|745 筆未接，另有已登錄但缺前置、戰果與自然入口。沒有用登錄率換算通關率。|
|[三城](arr-continuation/README.md) 與 [利姆薩連續重播](arr-route/README.md)|已核對三城到 66346 的選取設定。兩套分段重播各 12 條到 66058，其中一套附 84 次首領戰。|[66347](route-qb59/README.md) 的競賽仍缺可授獎的實際戰果。後段重播不代表自然走過此處。|
|[資料片](expansion-gaps/README.md)|16 筆中含 12 筆對話試驗與 4 筆條件互動。另可查詢[章節前置](chapters/README.md)。|3.x 至 7.3 共 737 筆，717 筆未掛載、4 筆受主機排除。5.x 的 69546、69550 仍缺上游任務 69545、69548 及原版客戶端核對。|
|[野外目標](field-objectives/README.md)|67121、67128 以伺服器核發的單次擊殺紀錄推進。2,560 項驗證包括 36 次擊殺、10 次取獎、77 次重載。|前置 67120、67126 尚缺。397 區每次一份是近似值，401 區名稱仍待核實。|
|[職業](job-coverage/RESULTS.md) 與 [技能](skills/README.md)|正式清單可載入 19 職，蒼天三職已另跑[隔離引擎戰鬥](optional-engine/README.md)。|隔離戰鬥尚未證明正式轉職、取得水晶、技能列和後續任務鏈。|
|[副本](duty-availability/README.md) 與 [難度](difficulty/README.md)|新生 23 場中 13 場能建場並驗通關回呼。252 筆難度資料含極、零式和絕。|10 場仍缺場地或判勝資料。[資料片 72 場](expansion-duty/README.md) 目前只核對資格。查到難度未代表能排隊進場。|
|[住宅](mist-landing/README.md)|135 與 339 雙向步行、[渡輪資格](mist-gate/README.md)分別驗過。兩種建置各 644 項步行、139 項渡輪檢查。|[66750](mist-unlock/README.md) 未自然完成。未測購地、室內擺設與正式介面。|
|[金碟](saucer-games/README.md)、[商城及郵件](mail/README.md)、[其他系統](system-matrix/README.md)|47 列功能中 16 列有部分操作，24 列提供預檢，5 列只有規則，2 列是歷史活動。|多個系統沒有完整互動或獎勵依據。總類和子項可能重疊。|

玩家只需參考[集中實測清單](../takeover3/live-batch-next.md)。未到該進度就略過。缺少的掛接與可離線查明的項目由工程端處理。

## 同一版本的證據

- [核對摘要](verification.json)記錄 7 份候選檔、5 個執行模組、40 個副本輸入、994 份外部依賴及 56 條原應不存在的替代路徑。外部依賴留在專案內，與副本清單可能重疊。
- 主機自測 1,531／1,531。隔離建置與已安裝候選的清單和檔案雜湊相符。[服務驗證](verify_host.py)共 49 組設定，再由[候選核對](verify_release.py)逐組重查原始輸出、模組雜湊及條件。合併測試可見 159 筆主線，未加選新生其他試驗。
- 本次章節檢查 1,534 項通過。[交件與動作](expansion-interactions/README.md)另驗 5,886 項，含 70 次結算與 14 次滿包重試。20261217-163346-fast 的 46 組回歸在前一候選 e7fcca85 通過，未在此次封存版全數重跑。此批分項與利姆薩長程重播各有自己的執行紀錄，沒有併算成一次實機。
- 已有的預設啟動流程不會自行切換到這個候選。清單驗證不授予任務資格，亦不啟動遊戲、監聽、連線或讀玩家存檔。

## 本機再次核對

在 Codex 專案根目錄使用原有環境。此指令讀當次的隔離輸出，須保留其工作目錄。若外部資料已更新或輸出清理後缺失，應重新建置驗收，舊摘要只保留為歷史紀錄。

```powershell
$python = 'work/original-client-study/venv/Scripts/python.exe'
& $python -I -S -B work/codex/integration/verify_release.py --release v2-e1ba7d19d1875018 --stage v2-4y4rzc7r --results services-ah8ic814 --profile integration-external-v6 --expect 47be5c1d1bb97d3af4ad3324bd96730ddc2a3a7f85783ec5a913ec96efaa8e4c --source-label 77a7e6d6 --compare
```

來源提交用於查閱。是否為同一建置以實際 SHA-256 比對為準。新的驗證批次沿用[建置程序](../server-v2/README.md)與[外部依賴核對](dependencies/README.md)，不要沿用舊測試編號。
