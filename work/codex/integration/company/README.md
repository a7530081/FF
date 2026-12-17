# 大國防聯軍與軍票

`OF_E27_GC=1` 才掛接 `company-op`。預設關閉。現有角色能核對入隊紀錄與查價。**正式軍階和初次發票仍待證**，沒有權威帳冊就保持未知，不能扣款、晉階或據此授予購地／狩獵資格。

## 已接入

- [資格檢查](../../../../src/Reimagined.Runs/CompanyActivityRules.cs) 沿用 [既有任務配對](../../../../src/Reimagined.Runs/ClientQuests.cs) 規則。完成紀錄與領獎紀錄都必須僅含同一組入隊任務。軍團 1 對 66217、66220，軍團 2 對 66216、66219，軍團 3 對 66218、66221。缺少、衝突、僅有完成旗標均不給資格。額外的 `VerifiedRank(Career)` 要求同軍團的完整角色帳冊。未知時回傳空值。
- [目錄](../../../../src/Reimagined.Runs/CompanyActivityCatalog.cs) 依 [登記表](../../../../data/original-client/e27-sys-grand-company/register.json) 載入軍階和補給資料。核對三份檔案摘要、三種軍票 20 至 22、三位補給負責人、三軍團各 19 個具名軍階。[商店表](../../../../data/original-client/e27-sys-grand-company/gc-shop.json) 36 類、911 列，其中 54 個空列剔除且不重排，其餘 857 列全數對上主物品表。三種陸行鳥券 6017、6018、6019 各需 200 張對應軍票和軍階 1。24 條任務紀錄有 21 條軍團限制，另 3 條僅有獎勵標記。
- [主機入口](../../../../src/Reimagined.OriginalFront/CompanyActivityHost.cs) 的 `status` 查目前軍團與軍階，`quest-check` 只判斷軍團／軍階門檻，`list` 依軍團和分類查詢，`quote` 核對商品與餘額，`exchange` 每次只兌換一件。回應為 `company-result`，查詢成功時需另看帳冊的 `unavailable` 或報價／任務的 `block`。
- [交易](../../../../src/Reimagined.Runs/RunService.CompanyActivity.cs) 以伺服器核實的角色、軍階、軍票、版本及店員位置決定。報價限定同角色、同商品、同帳冊版本，換角、重連、改價、錯區或過期均不成交。一次性報價期限 30 秒和沿用既有 NPC 互動距離 6 為本機工程選擇。扣款及入背包共同提交，待持久化才回覆。沒有新增直接發票、改階、轉團或完成任務指令。

## 離線驗收

[測試](../../../../src/Reimagined.OriginalFront/CompanyActivityChecks.cs) 使用獨立目錄的合成角色。34/34 項通過，建置 0 警告、0 錯誤。覆蓋預設關閉、缺目錄、無帳冊舊角色、跨軍團、三種軍團資格、八項位置與狀態拒絕、背包全滿、唯一物重複、換角、重連、篡改與過期報價、兩次同版本並行消費、即時與延遲寫入後重開。合成軍階與初始軍票只用於測試，不會在正式入口建立。

從專案根目錄以 PowerShell 執行以下離線檢查。獨立入口只編譯規則、軍團模組與合成資料測試，不啟動遊戲或監聽服務。

```powershell
$folder = 'work/codex/integration/company'
New-Item -ItemType Directory -Force -Path "$folder/bin/offline" | Out-Null
& work/engine_route/dotnet/dotnet.exe build "$folder/CompanyCheck.csproj" --artifacts-path "$folder/bin/build" -c Release --disable-build-servers -m:1 /p:UseSharedCompilation=false
if ($LASTEXITCODE) { throw 'build failed' }
& work/engine_route/dotnet/dotnet.exe "$folder/bin/build/bin/CompanyCheck/release/CompanyCheck.dll" (Get-Location).Path "$folder/bin"
```

## 唯一需要玩家操作的觀察

下一次自然完成任一軍團入隊時，記錄交件前後角色軍團、軍階、軍票的顯示與數量。若同次可和補給負責人互動，再看任一陸行鳥券的標價和軍階限制。有足額且願意兌換時才核對一次入袋、餘額與重登結果。若人事負責人可顯示晉升需求，順便記下目前軍階及所需軍票。無需刷票、練等或另開角色。

實機介面能否開啟與更新、首次軍階與軍票來源、後續軍票獎勵、升階使用哪一列費用及轉團仍為 OPEN。伺服器自有測試畫面不能成為未核實的初值或晉升規則依據。
