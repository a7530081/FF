# 資料片主線條件式試驗

14 筆試驗均預設關閉。737 筆資料片主線中，下表原有 12 條對話路線涵蓋 36 個階段、49 場景。加上 [67122 和 67129 的互動](interaction_notes.md)後，合計 42 個階段、44 個目標列、57 場景。只有 69549 完成後可直接銜接 69550。其他入口仍缺前置，尚不能從 3.0 一路通關至 7.3。

| 任務 | 等級 | 前置 | 主機檢查的區域順序 | 同一站的場景用 + 標記 |
| --- | ---: | ---: | --- | --- |
| 67125 | 50 | 67124 | 397 → 397 → 433 | 0+1 → 5 → 9 |
| 67127 | 50 | 67126 | 401 → 401 → 401 → 401 | 0+1 → 4 → 7 → 9 |
| 67132 | 50 | 67131 | 401 → 401 → 419 → 433 | 0+1 → 7 → 14 → 16 |
| 67136 | 51 | 67135 | 156 → 145 → 145 | 0+1 → 3 → 8 |
| 67149 | 52 | 67148 | 398 → 398 → 398 | 0+1 → 4 → 8 |
| 67178 | 57 | 67177 | 418 → 418 | 0+1 → 4 |
| 67778 | 60 | 67777 | 419 → 433 → 418 → 418 | 0+1 → 2 → 4 → 6 |
| 67891 | 60 | 67890 | 152 → 351 | 0+1 → 7 |
| 69546 | 80 | 69545 | 351 → 128 → 128 | 0+1 → 3 → 9 |
| 69549 | 80 | 69548 | 129 → 135 → 135 | 0+1 → 4 → 7 |
| 69550 | 80 | 69549 | 135 → 198 → 198 | 0+1 → 4 → 11 |
| 70062 | 90 | 70000 | 351 → 156 | 0+1+2 → 4 |

| 額外試驗 | 等級 | 前置 | 對象與順序 | 場景 |
| --- | ---: | ---: | --- | --- |
| 67122 | 50 | 67121 | 397 接取、單件交付、回報 | 0+1 → 2+3 → 5 |
| 67129 | 50 | 67128 | 401 接取、三個不同目標各一次動作 30、回報 | 0+1 → 指定動作 → 13 |

## 啟用與拒絕條件

兩筆新增任務均須選取該編號，啟用場景、資料片 NPC 與 `OF_QUEST_VARS=1`。67122 還須 `OF_QUEST_ITEM_RECEIPTS=1`、`OF_QUEST_ALLOW_HANDOVER=1` 且未停用 `OF_QUEST_VARS_SEED`。場景 2 只暫存交件，場景 3 結束才確認 2001573 一件及當前持有計數，保留結算憑證。67129 另須 `OF_QUEST_EMOTE=1` 且 `OF_QUEST_VARS_COMPLETE` 不為 `first`。限定三個生成實例，不接受只填 NPC 編號或以對話、任務指令取代動作。

主機和前端同時設定 `OF_SCENES_NEW=1` 和 `OF_EXPANSION_QUEST_TRIAL=69549,69550` 即選擇兩筆試驗。可從表中另選，逗號前後可有空白。空項、重複、未知編號、`all`、萬用字元及 67116–67119 均不接受。原有 67116–67119 路由保留。

* 67125、67127、67132、67778 額外需要 `OF_E27_EXPANSION_NPCS=1`。這些路線使用 `event_flow.py` 的 `EXPANSION_PLACEMENTS` 管理的 397、401、419、433 區資料。與下列 67149 及新增兩筆合計有 7 筆需要此開關。關閉它時，保留原有 7 筆的選取規則。
* 要載入 67149，必須明列 `OF_EXPANSION_QUEST_TRIAL=67149` 或在合法清單內包含這個編號，並且開啟 `OF_E27_HW_398=1`、`OF_E27_EXPANSION_NPCS=1`、`OF_SCENES_NEW=1`。主機只透過已核對的地圖條件加入 398，保留原始地圖索引。缺少任一開關、入口或落地點即停用該路線。只關閉 398 時仍可按原有條件選其餘 13 筆。另查 `data/story/scenes/67149.json` 的角色定義，保留 67148 的真實前置要求。
* 連續交談依定義和場景表核對各段的唯一完成對象、順序、下一段及任務處理器。67125、67132、67136 的一段對應含排序推定，各自另有 `isAcceptPin` 佐證。67778 第 2 段另查 `data/story/scenes/67778.json`。場景 4 要依序播放 1171、1172，整場以空參數返回。前端驗證場景結束後才送 `cutsceneDone=[4]`，主機拒絕遺漏、重複或以片段編號代替場景編號。實際播放仍待觀察。
* 固定讀取本目錄的 `plans.json`，以及專案的 `data/original-client/quests/e28-xdef-*`、該批 `scenes`、`data/story/msq/quests`、`data/original-client/npcs`。路徑由核對過的清單指定。主機不讀修補檔。
* 清單、任務定義、場景、主線表和百級經驗表均核對 LF 正規化後的 SHA-256。NPC 表核對該個體的區域、實例、原型、三維座標、出現條件及任務處理器身分和職責，參照層限常駐或明列本任務的閘控層。任一資料不符就關閉對應任務。共用清單或經驗表不符會關閉整批。
* 每筆依主機當前已載入的地圖和物品表驗證。原 12 條對話的固定報酬與可選報酬共 33 筆，涵蓋 32 種物品，其中 12 筆一同核對高品質資格。兩個互動另驗十個選項。100 級經驗表來自 `data/original-client/e27-level-cap/quest-exp-1-100.json`，延伸前逐項比對既有 60 級三欄。全關閉或全部遭拒時沿用原目錄和原經驗表。
* 主機依角色實際座標、區域、職業類別 142、等級、前置及進度判定。NPC 距離上限沿用其他試驗的三維 6 單位，非實機量測。拒絕跳場、錯誤實例、取消、無效獎勵、不相關物件、重送和混合測試授予。提交時不自動跨區、不產生前置任務。

## 主機離線驗收

從專案根目錄執行。使用既有 SDK、本機套件及獨立輸出位置。請把此驗收視為命令列工具，無須啟動遊戲或連線。

```powershell
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
$env:DOTNET_CLI_HOME = (Resolve-Path 'work/engine_route/dotnet-home').Path
$env:NUGET_PACKAGES = (Resolve-Path 'work/engine_route/nuget').Path
$env:DOTNET_PROCESSOR_COUNT = '2'
& work/original-client-study/venv/Scripts/python.exe -B -X utf8 work/codex/integration/expansion-quest/verify_plans.py
if ($LASTEXITCODE -ne 0) { throw '來源核對失敗' }
& work/engine_route/dotnet/dotnet.exe build work/codex/integration/expansion-quest/ExpansionQuest.Checks.csproj -c Release --artifacts-path work/e27/suite/results/xq-intake-mapcheck --source work/engine_route/nuget -p:NuGetAudit=false -p:UseSharedCompilation=false --disable-build-servers -v:q -m:1 -p:LocalMaps=true
if ($LASTEXITCODE -ne 0) { throw '獨立建置失敗' }
& work/engine_route/dotnet/dotnet.exe work/e27/suite/results/xq-intake-mapcheck/bin/ExpansionQuest.Checks/release/ExpansionQuest.Checks.dll
if ($LASTEXITCODE -ne 0) { throw '主機驗收失敗' }
```

2026-12-17 離線結果如下。

* `verify_plans.py` 由原始表重建記憶體中的數值索引，與共用清單逐項相同。
* 標準模式 1,028 項通過。加入 `LocalMaps=true` 後，`TerritoryCatalog.Load(eager:false)` 實際辨認出所需 14 張地圖，通過 1,029 項，兩次均 0 警告和 0 錯誤。這一項驗證地圖已載入，尚未驗證步行動線或場景結束的角色控制。
* `Checks.cs` 直接使用主機的 `QuestHost`、`ExpansionQuestBridge`、`RunService`，以獨立測試角色及測試專用前置進行接任務、交談、領獎、重放防護。69549 到 69550 採原始前置銜接。受損資料測試只修改獨立輸出目錄內的拷貝，未讀取玩家存檔。
* 主機入口在 `src/Reimagined.OriginalFront/Program.cs` 的 `ExpansionQuestBridge.Attach` 與 `ExpansionGate`。規則與資料驗證在 `src/Reimagined.Runs/ExpansionQuestTrials.cs`。前端使用 `work/original-client-run/expansion_quests.py`，該端獨立 19 項測試通過，未計入主機驗收。
* [互動驗收](../expansion-interactions/README.md) 5,884 項通過，含 70 次合成結算、221 次重讀、14 組背包滿重試。重建 14 條計畫並拒絕 52 份有誤的資料。

## 待實機核對

待自然前置具備後集中測試，無須為此強行發放任何任務。

1. 先走 69549 → 69550，包括同一位 NPC 在完成前一任務後改成發起下一任務，以及 198 內同一 NPC 的交談與回報分別只推進一次。驗證場景回傳、標記更新、選擇獎勵及取消後能否再點。
2. 核對 70062 接受時 0、1、2 三場連續播放。場景 2 帶淡出標記，記錄是否恢復視野與控制、是否需要額外抵達通知。現階段不猜測跨區落點，不以淡出視為抵達。
3. 先驗 67778 的場景 4 僅在完成兩段過場後推進一次，確認能到下一位 NPC。67127 在同一區連續交談，67132 需換區，核對不得越級領獎。67125 中途場景 5、67132 場景 7 和 67136 場景 3 仍屬靜態推定。
4. 核對 67178、69546 的回報過場能否正常結束，以及 69546 選取高品質獎勵後的品項。67891 核對跨區後的回報與物品入包。所有場次先看現有本機日誌，僅在缺少返回值、客戶端畫面或操作證據時追加實機。
5. 67149 需待 67148 自然完成後才排實機。確認從 397 進入 398、三位 NPC 顯示、場景 1 與 8 的鏡頭還原、獎勵五選一，以及回到 397 時能移動。離線雙向驗收見 [八區與 67149](../extra-quest-check/README.md)。
