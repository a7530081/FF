# 2.x 起始區與系統解鎖盤點

此輪核對 8 筆。3 筆外觀解鎖加入預設關閉的獨立試驗，1 筆沿用既有主線，另外 4 筆保留 OPEN。未啟動遊戲、連線、讀取玩家存檔或套用參考修補。

## 有實作的路線

| 編號 | 來源與步驟 | 規則 |
| --- | --- | --- |
| 66957 | `data/original-client/quests/e27-side-north/66957.json`，區域 156，實例 4615596 → 4374262 → 4615596 | 0+1 接取，2+3 交出任務物品 2001238，5 領獎。與 68553 互斥。 |
| 68553 | `data/original-client/quests/e27-side-thanalan/68553.json` 的 definition，區域 140，實例 4201198 → 4077462 → 4201198 | 0+1 接取，2 取得任務物品 2002416，4+5 交件領獎。與 66957 互斥。 |
| 66235 | `data/original-client/quests/e27-side-thanalan/66235.json` 的 definition，區域 140，實例 4201198 | 0 接取，1+2 交出背包的一瓶普通柳橙汁 4745，發放 5735、5762、5788 各 3。 |
| 66049 | `data/original-client/quests/playable.json` 既有列、`work/original-client-run/test_company_handoff.py` 第 30–43 行 | 20 級，66219、66220、66221 任一完成，212 區 4170057 → 132 區 1141151。保留原路由，本輪只做回歸。 |

每筆新試驗均要求 15 級、現有 ClassJobCategory 1 和實際區域。另驗證主機座標距離不超過 6、同一 NPC 原型與擺位、回應場次順序和物件種類。距離沿用鄰近任務的實作值。140 區 4201198 的原始生成層只列 68554，但 `npcs/140.json` 的 handlers 另有 66235、68553 兩筆 issuer+target。試驗限原有任務達標時出現，不改 NPC 表或永久放置。

* 投影互斥依 `data/original-client/e27-open-glamour/glamour-dossier.json` 第 29、516 行的雙向 questLock。防止同時接取及完成一條後重領另一條。兩路各發 21800 ×12、13258 ×1。現有場景的 eventItemVars 指明 UI8BH，試驗在實際持有階段設 1，交付後清除。
* 染色依 `data/original-client/e27-open-dye/dye-table.json` 第 28、66 行和 `data/story/scenes/66235.json` 的 RITEM0、一般交易。領獎與扣道具共用庫存副本，任一獎品放不下就整筆失敗。試驗按普通品質 1 瓶處理，高品質等價性未驗證。
* `src/Reimagined.Runs/UnlockRouteTrials.cs` 檢查來源、互斥、報酬、任務變數和同筆扣除。`src/Reimagined.OriginalFront/UnlockRouteBridge.cs` 驗證主機狀態。共用 `QuestHost` 仍走正式接取、交談、交件及領獎。測試授予指令不能代替解鎖。

## 仍待證據的 4 筆

| 任務 | 已有本機證據 | 尚缺 |
| --- | --- | --- |
| 65970 前往遊樂園 | `e27-side-thanalan/65970.json` 第 12–13 行是 HELD-ORDER。`data/story/scenes/65970.json` 的 IsAcceptEvent 在 SEQ_0 含 ACTOR1 1011566，場景 3 有任務交件，場景 5 有過場 769、770 和領獎。前置 66043、66064、66082 是三選一，另走 `QuestTrial.cs` 的使節流程。 | ACTOR1 沒有對上 130 區實例，不能確認其與物件 2001555 是否必經。需對上任務進度、場景 3/4 觸發和場景 5 結束的抵達通知，不能直接由接取跳到領獎。 |
| 66024 驚喜！仙人微彩 | `npcs/144.json` 的 1010445、實例 5126537，`items/quest-rewards.json` 的 10131 ×1。`data/story/scenes/66024.json` 只有場景 0，含 YesNo、CancelEventScene、QuestReward。 | 缺完整前置、該單場結束時應寫入哪一種完成記錄及原始任務定義。不由服務端的微彩功能條件反推任務條件。 |
| 66750 海霧村的碧海屋 | `e27-side-lanoscea/66750.json` 第 23 行是 STEPS-NOT-TYPED。135 區 3882427、4505904 和 339 區 4575561 可對到原始 NPC。原場景有 SEQ_2 區域條件、場景 3 過場 414 和場景 6 領獎。 | 缺首次進入 339 的可信入口、區域事件與 ACTOR1 的先後，以及後續 ACTOR2 回傳。不能使用完成後才開的海霧村船代替首入。 |
| 65997 巴術最高級命題的證明 | `e27-job-SCH/65997.json` 第 243、259–260 行和既有 `class-ACN-SMN-SCH.json` 列 65996 前置、6 次交件與 288 區任務戰鬥 53。 | 第 4、7 段只有排序推定，戰鬥頭場 52、提示 55 的進場次序及通關寫回尚未對上。其他報酬 217 也未對出名稱，不用直接授予取代。 |

上述 `e27-*` 任務檔相對於 `data/original-client/quests/`。NPC 和物品表相對於 `data/original-client/`。其中缺的靜態資料優先繼續查核，避免要求重走沒有額外證據價值的任務。

## 啟用及離線驗收

前後端共同開啟 `OF_SCENES_NEW=1`、`OF_E27_GLAMOUR=1`、`OF_QUEST_ALLOW_HANDOVER=1`、`OF_QUEST_VARS=1`，保持 `OF_QUEST_VARS_SEED` 未設或非 `off`。再以 `OF_UNLOCK_ROUTE_TRIAL=66957,68553,66235` 選取其中一或多條。關閉時不動原目錄，未知編號、重複或空項整批不啟用。

2026-12-17 的隔離驗收通過 284 項。加上實際本機地圖目錄後通過 285 項，兩次均 0 警告及 0 錯誤。包含 7 筆資料片路線及 3 筆解鎖同時載入、既有 66049 三分支、兩條互斥投影、商店 262807 以單價 7 Gil 購買 4745、兩種堆疊餘量、同格取代、背包已滿回滾、偽造與重送拒絕。前端另以 `work/original-client-run/test_unlock_routes.py` 驗證 8 個互動和 13 個場次。這些是離線測試。

在專案根目錄，以既有本機套件獨立執行，不會開啟遊戲或監聽。

```powershell
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
$env:DOTNET_CLI_HOME = (Resolve-Path 'work/engine_route/dotnet-home').Path
$env:NUGET_PACKAGES = (Resolve-Path 'work/engine_route/nuget').Path
$env:DOTNET_PROCESSOR_COUNT = '2'
& work/original-client-study/venv/Scripts/python.exe -B -X utf8 work/codex/integration/unlock-routes/verify_plans.py
if ($LASTEXITCODE -ne 0) { throw '解鎖資料與來源不符' }
& work/engine_route/dotnet/dotnet.exe build work/codex/integration/unlock-routes/UnlockRoute.Checks.csproj -c Release --artifacts-path work/e27/suite/results/unlock-intake-mapcheck --source work/engine_route/nuget -p:NuGetAudit=false -p:UseSharedCompilation=false --disable-build-servers -v:q -m:1 -p:LocalMaps=true
if ($LASTEXITCODE -ne 0) { throw '建置失敗' }
& work/engine_route/dotnet/dotnet.exe work/e27/suite/results/unlock-intake-mapcheck/bin/UnlockRoute.Checks/release/UnlockRoute.Checks.dll
if ($LASTEXITCODE -ne 0) { throw '主機解鎖路線驗收失敗' }
```

## 待集中實機核對

先在 140 區確認 1004990 同時提供符合條件的染色和投影任務。驗證 66235 能否以普通背包完成 NPC 交易，取消時道具仍在，領獎後動作 15 可用。接續測試 68553 任務道具顯示、交件和動作 22、25 的解鎖。重新登入確認資格持續、另一條互斥投影不再可領。只有已有另一個合格角色時才另走 66957，觀察交件視窗與 UI8BH 清除。實機前不宣稱用戶端外觀面板已被成功喚起。
