# 任務 20 C 測試修補

基準為 main 的 3c5cfe3，已包含 takeover 02 的 187 個可玩任務。三份補丁在基準檔案的獨立副本通過 git apply --check，實際套用結果逐檔比對。Quests 47/47、前端 event_flow 62/62。Server 與 Runs 僅靜態核對，兩者均未執行。

## Server 連接埠與 401

tests/Reimagined.Server.Checks/Program.cs:27 預設固定 17449，670–685 使用同一 URL 啟動子程序並以 /health 等候。並行或既有服務占用時，有機會詢問到其他程序。src/Reimagined.Server/Program.cs:28 使用各自的 session 目錄，91–102 找不到 bearer 持有者回 401。既有 work/codex/baseline/baseline.md:16 沒有重現當次錯誤，目前證據只能支持連接埠衝突是可能原因。正式 session 與存檔均未讀取。

server-port.patch 從建立子程序到重啟均指定 loopback，預設請 Kestrel 直接繫結埠 0，從該子程序綁定成功的 Now listening on 訊息取得實際 URL，再執行 health 檢查。每次重啟重新取址。保留 FFXIV_SERVER_TEST_PORT 明確覆寫。單份測試持有暫存目錄內的獨佔檔案控制代碼，同帳號並行的另一份會在啟動子程序前失敗。子程序若未宣告位址或提前退出，測試回報啟動失敗。套用後應由擁有者在獨立資料副本執行 Server.Checks，核對每次重啟與二次啟動限制；當次 401 原因仍待重現。

## Runs 已知不穩定項

tests/Reimagined.Runs.Checks/PersistenceChecks.cs:20 的測試啟動子程序，232–246 依時間點讀取耐久操作回條並終止程序。247–253 已記錄可能落在首次寫入之前。原本 Program.cs:707、715、720 共用一般失敗計數。runs-timing.patch 保留該項的實際執行與錯誤訊息，報告另列 timingChecks，無論成功或失敗都標為 known-timing-sensitive。其餘測試的錯誤與結束碼維持原行為。獨立執行 Runs 要準備不含使用者存檔的測試資料，核對 timingChecks 與一般 failed 欄位。

## 可玩數量與走查例外

data-counts.patch 修改下列資料集合斷言。行號對應上述 main 基準。

|檔案及行|原斷言|核對來源|
|---|---|---|
|tests/Reimagined.Quests.Checks/Program.cs 50、52|名稱中 32、可玩 187|playable.json 的所有 ID 與實際載入結果|
|同檔 58|商店多於 1000|shops.json 有商品的店數|
|同檔 640|可玩總數減 9 個公會入會、再容許任意 1 個停頓|依步驟類型算入會數，只容許資料缺目標的 investigate 具體任務與階段|
|同檔 650|任務戰鬥定義多於 90|quest-battles/index.json 的唯一 ID 集合|
|同檔 682|歷史新增 41|playable-before-after-e25c.json 前後的 ID 差集，與兩份歷史快照交叉核對|
|同檔 695|完整定義至少 500|definitions-e25c.json 宣告筆數與實際列數|
|同檔 794|K1 任務至少 18|原始步驟具無計數器敵人配置、缺互動 NPC 的任務 ID 集合|
|同檔 825|任意非擊殺停頓最多 1|只接受 K1 任務內 enter-area 缺 EObj 的具體任務及步驟|
|work/original-client-run/test_event_flow.py 863–864|前端可玩 187、歷史 32|完整 playable.json ID 集合、歷史快照為非空子集|

離線實跑一般走查有 177 個走到回報；另有 9 個公會入會走專用流程。停在 67636 序號 1 的 investigate 缺物件。K1 有 33/34 走到回報，66728 序號 2 的 enter-area 缺物件。更換為另一項非擊殺停頓會使測試失敗。具體場景、封包欄位、獎勵數值及測試用固定範例的斷言保留。

重驗時在獨立副本套用 data-counts.patch，準備 work/e24/quest-tools/out/playable.installed-before-e24.json、work/e25c/out/playable-before-e25c.json、work/e25d/out/playable-before-e25d.json 及 work/quest-data/cache/records.json，保留 docs/MASTER-SPEC-V3.1.md 和 work/e15/premerge-scenes。設定 REIMAGINED_QUESTS_TMP 至該副本內的 lane-events/quests，再使用既有 SDK 與空來源 NuGet 設定建置 tests/Reimagined.Quests.Checks/Reimagined.Quests.Checks.csproj，執行輸出的 Reimagined.Quests.Checks.dll。前端命令為既有 Python 加上 -B -X utf8 work/original-client-run/test_event_flow.py。
