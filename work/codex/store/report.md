# 商城測試（任務 20 B）

E23 與 E26 已保存日誌均顯示 host 的失敗項是移動／縮放；overlay 另有一項要求 Edge 上邊框必定大於 0。當時兩個 UI 已開啟，host 的頁面與來源驗證通過。沒有日誌支持把這三項判成購買交易失敗。[E23 host](../../../work/e23/suites/logs/py-test_store_host.py.log)；[E26 host](../../../work/e26/s3/logs/py-test_store_host.py.log)；[E26 overlay](../../../work/e26/s3/logs/py-test_store_overlay.py.log)。

| 觀察 | 證據與判定 |
|---|---|
| Overlay 上緣為零 | E26 overlay 日誌第 7–9 行顯示 inset 為全零、頁面幾何吻合，只有「top margin > 0」失敗。原測試 `work/original-client-run/test_store_overlay.py:129` 預設各 Edge 版本都有上緣。正式程式 `store_overlay.py:136,297,312` 量測可見 renderer child，無裁切時清除 region。已改測「實際量得的四個 margin 與套用值一致」，若 renderer 未提供可見 child，則驗證原有零裁切分支及視窗沒有 region，另保留原有頁面幾何檢查。 |
| Host、overlay 移動／縮放 | E26 host 日誌第 18 行、overlay 第 13 行失敗。原測試 `test_store_host.py:203`、`test_store_overlay.py:149` 搬動 dummy 後只等 0.4 秒。真正的 `tools/store/store-host/Program.cs:207`、`work/original-client-run/store_overlay.py:320` 都在 game/overlay 不在前景、最小化或全螢幕時避開定位。已改在測試所建視窗要求前景，檢查適用條件與實際可見性，最多輪詢 8 秒核對精確座標；未取得前景或仍對不上均回報失敗。舊紀錄沒有當時前景 HWND，無法斷言歷次失敗全部由焦點造成。正式功能仍須互動驗證。 |
| 乾淨副本缺素材及 UI 測試 | 基準 Git 樹保留 `work/original-client-run/store-web-src/{index.html,app.js,style.css}`，未保留 `store-web/data.json`、圖示及兩支 UI 測試。 `store_web.py:170` 建立 Catalogue 時讀 data.json。原電腦有兩組 data.json 與 store-host.exe/WebView2 DLL。這是乾淨副本的依賴缺口，無法解釋同一場已能開頁的三項失敗。已提供 `--data`，缺少輸入先結束，避免先開 dummy 視窗。 |

基準為 `3c11d71a1cc8f62d46ca9bbac66e2b1e8b536867`。修補限測試程式。新的 [購買流程測試](StorePurchaseFlow.cs) 以實際 catalog 選兩個不同且未擁有的付費寵物，讓角色恰能買第一個。檢查扣款、入包一份、餘額歸零，再買第二個時須因餘額不足遭拒，原商品、第二件商品與貨幣數均不變。呼叫正式 RunService.StoreBuy。既有 C# 測試集會呼叫這個新檔。

## 套用

乾淨基準使用 `git apply --check work/codex/store/store.patch`。兩支 UI 測試在這個基準尚未追蹤，因此完整補丁會新增兩支。已有本機測試的工作副本，先核對 [原始兩檔 SHA256](verification.json)，再從儲存庫根目錄執行以下檢查。只有兩份檢查都通過後才將同樣指令移除 `--check` 套用，保留其他工作中的檔案。

```powershell
git apply --check --ignore-whitespace work/codex/store/local-window-tests.patch
git apply --check --exclude=work/original-client-run/test_store_host.py --exclude=work/original-client-run/test_store_overlay.py work/codex/store/store.patch
```

## Claude Code 實測指令

本輪只解析三個 Python 原始檔、離線編譯購買流程（0 警告，0 錯誤），並在兩種檔案起始狀態檢查補丁及其結果。商城主機、overlay 與購買流程測試尚未跑過，交給 Claude Code 在具互動前景的 Windows 桌面依序驗證。UI 兩組自行建立隨機 loopback 測試埠，正式服務預設 17480。以下在已套補丁的獨立副本根目錄執行；現成商城資產取自本機專案並保持唯讀。

```powershell
$sourceRoot = 'D:/Download/remake'
$py = "$sourceRoot/work/original-client-study/venv/Scripts/python.exe"
$env:REIMAGINED_STORE_TMP = "$pwd/work/lane-store-tests/purchase"
& "$sourceRoot/work/engine_route/dotnet/dotnet.exe" run --project tests/Reimagined.Store.Checks --no-restore
& $py -I -B -X utf8 work/original-client-run/test_store_host.py --host "$sourceRoot/work/original-client-run/store-host" --data "$sourceRoot/work/original-client-run/store-web"
& $py -I -B -X utf8 work/original-client-run/test_store_overlay.py --data "$sourceRoot/work/original-client-run/store-web"
```

購買流程應列出 `PASS purchase_exact_balance_then_reject_second_unowned_product`；兩個 UI 檢查預期都應通過。若 timeout 顯示沒有前景，先檢查 dummy 的互動桌面狀態；若列出實際與預期矩形仍不同，應再查真正跟隨功能及 DPI。