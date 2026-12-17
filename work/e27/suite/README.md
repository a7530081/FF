# 目前路線的測試執行器（tools/suite/run.py）

快速級與 `@arr-systems` 包含 `arr-round2`。單獨執行可用 `fast --only arr-round2,arr-worker-errors`。前者在當次結果目錄的 tmp 下建立獨立副本，核對 18 組副本與任務編號、94 個任務定義、互動及綁定案例。四個入口另驗缺檔時的錯誤回傳，兩組編號清單另驗等量重複。後者檢查平行工作程序的失敗是否逐一回報給主程序。

這是給「原版用戶端＋本機伺服器」路線用的新測試執行器。舊的 `work/e14/run-suites.sh` 沒有改，照舊可用；新執行器只新增檔案（`tools/suite/` 放程式，`work/e27/suite/` 放說明、量測、建置輸出與結果）。

所有結果都是工程檢查：只說明程式與資料彼此一致，**不代表用戶端實機行為或真人遊玩**。

## 只建置伺服器

```powershell
work/original-client-study/venv/Scripts/python.exe -B tools/suite/run.py server-build
```

從專案內的 NuGet 快取做一次 Release 建置，包含 OriginalFront、Server、Runs、Combat、Geometry、Domain。Domain 單獨建置。比對 OriginalFront 目錄下其餘四個相依 DLL 的 SHA-256 與各專案輸出，並檢查啟動設定與相依描述檔的基本結構。結果與六個檔案的雜湊在 `work/e27/suite/results/latest-server-build.json`。此步不啟動伺服器，也不測連線。

所有級別會檢查現有專案明列的 Compile 來源（含 Crafting*.cs），並比對郵件測試的 replay.jsonl 副本。缺檔、沒有相符檔案或副本內容不同都會攔下。時間檢查仍有一秒容差，無法從時間戳查出所有刪檔或還原舊檔情況，交付前請保留建置步驟。

### 從空目錄核對快取

```powershell
work/original-client-study/venv/Scripts/python.exe -B tools/suite/run.py server-build --isolated
work/original-client-study/venv/Scripts/python.exe -B tools/suite/run.py server-build --verify-cache
```

第一行在當次結果的 tmp/artifacts 從零編譯，不需要共用 DLL。第二行已包含第一行，另逐檔核對六個共用 DLL。若要查舊輸出，先跑第二行保留差異，再用一般 server-build 更新快取。共用 DLL 不存在時第二行會失敗。每次結果請看當次 result.json 的 build.isolated、build.warm、suites[0].verify_cache 和 sha256。預設只保留報告與日誌，加 --keep-tmp 可保留隔離輸出。

隔離建置用 PathMap 將編譯器記錄的暫存輸出路徑映射至同一工作樹的共用路徑。這只驗同一工作樹、SDK 與套件下的 DLL，沒有驗跨機器重現。兩種建置都會核對主機 .deps.json 的專案參考、版本連結、DLL 名稱，並從 .runtimeconfig.json 核對本機 .NET 和 ASP.NET Core 的主次版本與最低修補版本。檢查不會啟動主機。

## 先重播出問題的路線

在儲存庫根目錄執行，預設平行跑 0 和 7。若只想重查一條，將第二行的 7 換成日誌 ROUTE 的 sample 值。

```powershell
work/original-client-study/venv/Scripts/python.exe -B tools/suite/run.py limsa-smoke
work/original-client-study/venv/Scripts/python.exe -B tools/suite/run.py limsa-smoke --samples 7
work/original-client-study/venv/Scripts/python.exe -B tools/suite/run.py fast --parallel-offline --only ArrLimsaContinuous,ArrCities,suite-selection,ArrLimsa,arr-worker-errors,arr-limsa-errors
```

0 至 5 為 MRD，6 至 11 為 ACN。兩組依序為 agm、amg、gam、gma、mag、mga。可用逗號指定多條，不可重複，最多兩個程序同時跑。每條都從頭跑，重現相同選項與分支，戰鬥隨機結果可能不同。快測和 ArrLimsaContinuous 都逐條核對 66425 三次擊倒、取物順序、66426 的獎勵、66433 的訪談、66446 的擊倒和三次救援、66447 的三次搜尋與成對交付，另驗重開領獎、66448 場地戰與後續兩筆交付，另查泉眼擊倒、送餐、三個不同生成點的冰元精擊倒與逐次重開計數、四人訪談、雪地三隻敵人順序與信件交付後的選獎，並要求QB61 四波十敵、失敗與逾時不推進、重開領獎及石衛塔尾王位置、離場到達、單次結算、兩種工具、兩組訪談和 66499 交件。雪地路段只花合成角色現有金幣買一把適用武器，驗證重播不重扣、重開仍持有及戰鬥裝備同步。後段核對 66503 營火戰六波 22 敵與交付、69406 事件物及守護者擊倒、66511 選獎、66055 四人風神戰指定生成點擊倒、離場到達 130，再領 66056 和 66514。戰敗只許重新挑戰，三次仍未勝直接報錯。延長終點時須同步更新 route_issue、check_selection.py 和 check_arr_continuous.py。

跑完整批後可用下列指令核對 12 條路線、逐條 48 筆領獎、伏擊戰重試、石衛塔與風神的隊伍，以及竄改關鍵紀錄必須失敗。將 RESULT 替換為本次結果目錄。不同批次的日誌不得混在一起。

```powershell
work/original-client-study/venv/Scripts/python.exe -B tools/suite/check_arr_continuous.py RESULT
```

快測結果在 `work/e27/suite/results/latest-limsa-smoke.json`。last_stage 為最後進入的階段，stage_ms 計算相鄰標記之間的毫秒差。失敗時查看當次 logs 的 ROUTE 和 ASSIST level。補級只在這段合成連跑的接任務判定明確回覆 level 後進行。快測不計入全量，交付前跑第三行的六組回歸。

## 怎麼跑

用專案的 Python（只用標準函式庫）：

```
work/original-client-study/venv/Scripts/python.exe -B tools/suite/run.py fast      # 每個實作階段後
work/original-client-study/venv/Scripts/python.exe -B tools/suite/run.py full      # commit 前
work/original-client-study/venv/Scripts/python.exe -B tools/suite/run.py changed   # 只跑改到的部分（對 HEAD；--base <commit> 可改）
work/original-client-study/venv/Scripts/python.exe -B tools/suite/run.py legacy --desktop   # 舊 Godot 路線的檢查（交給舊腳本）
```

常用選項：

- `--list`：只列出會跑哪些項目。
- `--only Combat,py:test_e3.py,py:test_duty_*`：只跑指定項目。
- `--desktop`：連會開桌面視窗的兩支（store_host／store_overlay）也跑。沒加就標成 skip 並寫理由。
- `--wait-idle 40`：先等最多 40 分鐘，直到機器上沒有別人的測試程序再開始（量時間時用）。
- `--no-build`：不建置，直接用現有的建置輸出（過期檢查仍然會做）。
- `--workers N`、`--build-m N`、`--keep-tmp`、`--force`（忽略另一個 run.py 的鎖）。

結束代碼：0＝沒有真正的失敗（flaky-pass 和 skip 不算失敗）；1＝有 fail／stale／timeout／build-fail；2＝用法錯誤或鎖住。

結果放在 `work/e27/suite/results/<時間>-<層>/`：

- `result.json`：每一項的狀態、秒數、前幾行失敗訊息、重試紀錄、建置資訊。
- `summary.txt`：簡短表格。
- `logs/<項目>.log`：完整輸出。

另外 `results/latest-<層>.json` 是最近一次的複本。

狀態有這幾種：

| 狀態 | 意思 |
|---|---|
| pass | 通過 |
| fail | 失敗 |
| flaky-pass | 第一次失敗，重跑一次後通過。只有稽核點名的時序測試會重跑，見下文 |
| skip | 沒跑，附理由 |
| stale | 測試要載入的 DLL 比它自己的原始碼舊，所以不跑，直接算失敗 |
| timeout | 超時 |
| build-fail | 建置失敗，附第一行錯誤 |

## 怎麼做到快又可靠

1. **只建置一次。** 把需要的專案寫進一個 .sln（`work/e27/suite/artifacts/suite-<雜湊>.sln`），用一次 `dotnet build` 建到常駐的 `work/e27/suite/artifacts`，之後的執行都重用。建置時加 `--disable-build-servers -p:UseSharedCompilation=false`，不會留下編譯伺服器程序。之後直接執行建好的 DLL。
2. **用 `-m`（全部核心）。** 量到的冷建置和緊接著的重建都約 18 秒（跑完測試後第一次用 `-m` 的情況沒量，估計相同）；`-m:1` 只有「緊接著再建一次」時快（3–5 秒），冷建置或跑完測試後第一次建置要 33–41 秒。正確性不需要 `-m:1`。`--build-m 1` 可強制單節點。
3. **並行。** 工作程序數＝邏輯核心數的一半，最多 16（這台 32 核，所以是 16）。先跑預計最久的項目。
4. **各自的暫存資料夾。** lane 檢查的暫存資料夾改由環境變數指到這次執行自己的 `results/<run>/tmp/...`。路徑裡保留每支檢查要求的字樣（`lane-items/`、`lane-events/`、`lane-travel/`、`lane-store`、`/tmp/`）。所以它們可以同時跑，也不會和舊腳本固定的 `work/e14/tmp`、`work/e26/tmp` 打架。
5. **乾淨的環境。** 子程序拿到的環境會先刪掉所有 `OF_*`、`REPLAY_*`、`FFXIV_*`、`REIMAGINED_*`、`SUITE_*`，只加回每項自己需要的開關。
6. **過期檢查。** 每項 .NET 測試、以及兩支會啟動規則主機的 Python 測試，開跑前會逐一比對它資料夾裡每個 `Reimagined.*.dll`，看是否比該專案自己的 `*.cs`／`*.csproj`（含 `<Compile Include>` 引進的外部檔）舊。比對是逐組件的，不拿整個 src 比，所以增量建置不會被誤判。
7. **test_bridge.py／test_charamake.py 用新建置。** 這兩支寫死載入 `work/original-front-build/...OriginalFront.dll`（稽核發現它比 10 個原始檔舊）。改由 `tools/suite/pyshim.py` 執行：測試檔本身不改，只把 `subprocess.Popen` 參數裡那一個 DLL 路徑換成 `artifacts` 裡剛建好的，再以 `__main__` 執行原檔。執行後 stderr 會印出換了幾次。
8. **保留埠保護。** Python 測試的 PYTHONPATH 加上 `tools/suite/pyguard`，裡面的 `sitecustomize.py` 會：
   - 拒絕綁定 54992–54996、17431、17480；
   - 綁定 0 號埠時，改挑一個不在保留清單內的臨時埠。

   子程序會繼承這個設定。Windows 的臨時埠範圍 49152–65535 包含 54992–54996，所以以前 `free_port()` 偶爾會挑到保留埠，這正是 test_e3 偶發失敗的原因。
9. **同一時間只跑一份。** 用 `work/e27/suite/run.lock` 確保同時只有一份 run.py。開跑時會唯讀列出別人正在跑的測試程序（完整命令列），提醒時間會被拖慢。

## 自動重試（只限稽核第 5.2 節點名的）

- `py:test_e3.py`：隨機埠撞到保留埠。失敗就重跑一次，通過則記為 flaky-pass。有了埠保護後應該很少再發生。
- `Runs`：只有在唯一失敗的檢查是 `deferred_writer_survives_process_kills_mid_write_and_replays_operations_once`（殺程序的時序）時才重跑。只要有其他檢查失敗，就算真失敗，不重跑。
- Server 的 `story_quest_layer…` 是 story 群組的一項，不在 fast／full 裡（屬於 legacy）。

其他項目一律不重試。

## 各層保護什麼（每項一行）

### fast（目前路線保護）

| 項目 | 保護什麼 |
|---|---|
| Combat | CombatWorld 規則（詠唱、狀態、坦克、治療、範圍、極限技）；前端整個戰鬥模擬都用它 |
| Runs | 存檔、晉升、外觀、結算只發一次、延遲寫入在程序被殺後重放 |
| JobEngine | 各職業技能等級與任務鎖、威力表對 TC 表、Lv1/30/50 腳本戰鬥 |
| JobQuests | 職業任務編號與其解鎖的技能 |
| Server | 行程內的 territory／field／pacing／limit（town 沒有旗標可關，一起跑）。不跑 story 長走、不跑 HTTP、不開埠 |
| Items | 背包與物品：堆疊、雙手武器、裝備欄 |
| Quests | 可玩任務的接取、計數器、完成與獎勵 |
| Travel | 以太之光、換區線、坐騎、費用 |
| Duty | 副本報名、入場、頭目、通關、寶箱、離開 |
| Store | 商城目錄的品項、名稱、解鎖、套裝 |
| IntroTour | 冒險者入門七個任務的表與開關 |
| QuestTrial | 試玩任務開關（預設不進正式目錄） |
| QuestRange | 任務範圍事件表與開關 |
| RoomWarp | 室內房門的傳送目的地在碰撞面上 |
| StationTrial | 站點試玩任務與敵人事件開關 |
| TradeMulti | 多件交付任務 |
| selftest | 規則主機本體的自我測試（怪物、數值、野外戰鬥、任務、副本、開場離場、道具欄、傳送、商城） |
| **route-rotation（新）** | 起始職業在前端實際走的路徑上自動施放是否合法（見下） |
| **replay-host（新）** | 用真的規則主機重放擁有者實測封包：開場 → 66130 接取與回報 → 66105 入門任務目標計數（見下） |
| **replay-kit（新）** | 重放工具本身（不開主機），包含封包複本與 test_live_replay.py 一致 |
| py:test_*.py（57 支，store_host／store_overlay 預設 skip） | 前端各模組的封包位元組與流程；test_bridge／test_charamake 連上新建置的真規則主機 |
| check_travel_data、check_duty_data | 旅行與副本資料表自洽 |

### full（fast 再加這些）

| 項目 | 保護什麼 |
|---|---|
| rotation／roles／starters | JobSim 的凍結輸出比對。注意：它們凍結的是舊 planner（FullKit、SpecRotations 關），通過不代表目前路線的輪替正確，那部分由 route-rotation 負責 |
| check_enemy_names | 可玩怪物的名稱逐字對 TC BNpcName（AGENTS.md 規定）。讀安裝資料夾（唯讀），找不到就 skip |

### legacy（交給舊腳本）

`run.py legacy --desktop` 會執行 `sh work/e14/run-suites.sh <本次結果>/legacy legacy`，舊腳本本身不改：

- Server HTTP 部分原本用 17449 埠，這裡用環境變數 `FFXIV_SERVER_TEST_PORT` 改成一個臨時埠。
- 舊腳本的 legacy 不管成敗都以 0 結束，所以這裡會解析它的 `summary.txt`，找出非 0 的 `exit` 和 `BUILD FAIL`，自己回報。
- 一定要加 `--desktop`，因為舊腳本的 legacy 一定會跑那兩支開視窗的測試。不想開視窗就直接跑 `sh work/e14/run-suites.sh <outdir> legacy`。

legacy 包含：

- Server 完整版（story 約 18.6 分、HTTP、town）
- Domain.Checks
- JobSim golden
- store_host／store_overlay

這些都刻意不放進 fast／full，理由見稽核 3.2 與 4.3：`StoryQuestHost`、`AuthorityHost`、`TownPresence`、`Reimagined.Domain` 都沒有被前端引用；golden 走的是舊 build 路徑；那兩支測試會開桌面視窗。

### changed

`git diff --name-only <base>` 加上未追蹤的檔案，依 `tools/suite/map.json` 用最長前綴比對：

- 空清單＝不用跑（docs、evidence、其他 agent 的 work/e27、work/codex 等）。
- 對照表不認得的路徑，整個 fast 都跑。
- 前端 Python 模組用 `@py-module`：自動掃描 import，找出直接或間接用到它的 test_*.py。

## 新補的兩個保護缺口

### route-rotation（`tools/suite/tests/route_rotation/`）

稽核發現 JobSim 用 `Golden.FullKit`、預設規則，沒有測到前端真正的輪替。route-rotation 照規則主機的方式組出角色與戰鬥：

- **角色**：`RunService { OriginalKitRuns = true }`，掛上主機的任務資料，任務鎖暫行規則照主機預設。依序 `CreateCharacter` → `GrantCareerExperience` 到指定等級 → `EnterFieldRun`。
- **戰鬥規則**：和 `FieldWorld.Start` 相同的 `CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true, OriginalLimitBreak: true)`，AutoAttacks 開，野外不開極限技。
- **玩家**：AutoCast 取 `Career.AutoBattle`；用 client-timed 模式，每個 cast-intent 立刻用 `ConfirmIntent` 確認，等於一個零延遲的用戶端。站位取 `Bridge.RangeForJob`。

職業與等級：

- 職業：依 `CreateCharacter` 規則可當起始職業的 9 個（ACN、ARC、CNJ、GLA、LNC、MRD、PGL、ROG、THM）。
- 等級：Lv1/10/20/30/50，各跑 40 秒，跑兩次。

斷言只用本機表與既有規則，不自己發明「最佳輪替」：

| 編號 | 內容 |
|---|---|
| R1 | 用到的技能都是這個 run 擁有的；野外沒有極限技 |
| R2 | 技能對應的 TC Action 列（`data/jobs/generated/<job>/actions.json`），解鎖等級不超過目前等級；需要任務的，只在該任務於本路線尚不可玩時才可用（主機的暫行規則；這裡沒有完成任何任務） |
| R3 | 確認施放時 MP 不低於消耗；每個 tick 的 MP、HP、元素／心／魂／通曉計數和各種量表都在 0 到上限之間 |
| R4 | 相鄰 GCD 的間隔不小於表上的復唱時間；單次數的能力技不在表上冷卻結束前重用 |
| R5 | 確認施放從不被拒，也沒有被取消的詠唱 |
| R6 | 40 秒內至少有動作 |
| R7 | 該等級在 spec-rotations 有段落時，用到的能力技傷害技都在段落裡（SpecRotation.cs：spec 負責能力技傷害）。GCD 落到段落外屬於文件寫明的「舊 planner 後備」，只以 INFO 計數回報 |
| R8 | 同一情境跑兩次，動作序列相同 |

R7 有實測過能分辨兩種 planner：設 `SUITE_ROTATION_SPEC=0`（只供佐證，不放進任何層）時，ACN Lv10/20/30/50 會因 Fester 失敗；正常設定則 45/45 通過。

正常設定下有一項 INFO 值得注意：THM Lv50 會在 spec 段落外用到 thm.blizzard 和 thm.thunder，也就是落到後備。這表示 Lv50 段落沒有可用的冰系 GCD。這是發現，不是失敗。

### replay-host（`tools/suite/tests/replay_host/`）

這部分直接重用 lane `work/e27/lanes/replay-real-host` 的成品，沒有重寫：

- `tools/suite/extract_replay.py` 從 lane patch 原樣取出 6 個新檔，只改了 csproj 的 ProjectReference 相對路徑，並把 patch 的 sha256 記在 `SOURCE.txt`。lane patch 之後若有變動，run.py 會提醒重新取出。
- 主機是 stdio 版，不開任何埠，tick 由測試驅動，所以結果是確定的。存檔放在暫存的 `of-replay-*`，用完即刪。
- 主機由這次建置的工作樹原始碼編成；lane 當時只測過 HEAD 版。
- lane 自己的過期檢查會拿 DLL 比整個 src，增量建置時會誤判，所以設 `REPLAY_ALLOW_STALE=1` 關掉它，改用本執行器的逐組件檢查。
- 測試若印出 SKIP，一律算 fail，不會被當成通過。

首跑結果：`REAL HOST REPLAY 26/26 PENDING 2: R8.2, R9`，內容涵蓋：

- R1：新角色在 182 開場；
- R3：66130 接取，以及完成時的 UpdateQuest/QuestCompleteFlag/UpdateInventorySlot/QuestTracker；
- R4–R7：66105 接取、以太之光、公會、商人交貨計數到 seq 255。

## 序列群組與原因

| 群組 | 成員 | 原因 |
|---|---|---|
| loopback-ports | test_bridge、test_charamake、test_lobby_b、test_zone_c、test_e3、test_store_web | 都是用 `free_port()` 先綁 0 號埠、關掉，再讓子程序綁同一個埠。並行時另一支測試可能在這個空窗拿到同一個埠。群組內合計約 2 分鐘，比 Server 的關鍵路徑短 |

其餘都可並行，依據如下：

- lane 檢查各有自己的暫存資料夾（見上）。
- Server.Checks 寫入 `state/server-checks/<guid>`，Runs 寫入 `state/run-checks/<guid>`。
- 自我測試用 `%TEMP%/of-selftest-<guid>`。
- JobEngine 用 `%TEMP%/jobengine-checks-<pid>`。
- Python 測試用 mkdtemp。
- JobSim 的 rotation／roles／starters 各寫不同的 evidence 檔。

**不能隔離、只能靠「同一時間只跑一份」**：Combat、Runs、JobEngine、JobQuests、JobSim 都會寫固定名稱的 `evidence/...` 檔，例如：

- `evidence/combat-checks-v31.json`
- `evidence/run-checks-v31.json`
- `evidence/job-quest-journeys.json`
- `evidence/jobs/rotation-golden-thm-blm.txt`

彼此不撞，但會和**同時在跑的 run-suites.sh** 撞。run.py 的鎖只能擋住第二份 run.py，所以開跑時會列出別人的測試程序作為提醒。

## 量測（這台機器，32 邏輯核心）

### 建置（`work/e27/suite/artifacts`，19 個專案）

| 情況 | -m:1 | -m（全部核心） | -m:4 |
|---|---|---|---|
| 冷建置（空的輸出資料夾，scratch 量） | 41.5 秒 | 17.2–18.0 秒 | 23.0 秒 |
| 沒有改動、緊接著再建一次 | 3.2–5.0 秒 | 17.9–18.4 秒 | 23.5 秒 |
| 沒有改動、但隔了一輪測試後的第一次 | 32.8、33.8、40.7 秒 | — | — |

建置伺服器是關掉的，所以 `-m` 每次都要重新啟動 worker 節點，大約固定 18 秒。`-m:1` 只有在「緊接著再建一次」時才快；隔一段時間後第一次建置要 33–41 秒，原因沒有查明（看不到原始檔變動，可能是檔案快取或 restore 評估）。因此預設用 `-m`。

不需要為了正確性而用 `-m:1`：MSBuild 會協調 sln 裡共用的 ProjectReference。改到一個專案之後的增量建置時間沒有單獨量。

### 各層牆鐘時間

量測時機器上沒有其他測試程序（`--wait-idle` 確認過；`result.json` 的 `foreign_processes` 為空），16 個工作程序。

| 層 | 牆鐘 | 其中建置 | 結果 | 結果檔 |
|---|---|---|---|---|
| fast | **9.6 分** | 32.8 秒（-m:1，舊預設） | 75 pass、1 fail（Runs）、2 skip | `results/20261212-213441-fast/` |
| full | **10.8 分** | 33.8 秒（-m:1，舊預設） | 80 pass、2 skip | `results/20261212-214627-full/` |

另外有一次是在機器很忙時跑的（另一個 agent 同時在跑 `run-suites.sh all`）：fast 14.4 分（`results/20261212-205329-fast/`）。

關鍵路徑是 Server（行程內，542–613 秒）；其他項目大約在 205 秒內就全部結束。

我另外用 `--only Server` 單獨跑了一次：796 秒（`results/20261212-220417-fast/`）。那時另一個 agent 在 scratch 裡跑 JobEngine 和 Runs 檢查；開跑時沒有，所以 `foreign_processes` 是空的。由此可知，fast 的下限就是 Server 本身（約 9 分以上），不是被工作池拖慢的。稽核記的約 187 秒，和目前這份 Server.Checks 對不上，原因沒有查。

要讓 fast 再快，得把 Server.Checks 裡最慢的部分拆出來或縮小；這需要改既有的測試檔，不在這次的範圍內。

建置改用 `-m` 後，預計每次約可省 15 秒。

改到小地方時用 `changed`：只動到文件的話是 0 項；只動到一支前端模組，則是用到它的幾支 test_*.py 加上建置。這種情況的時間沒有量，只量了一個類似的例子：只跑 route-rotation 加 replay-kit，總共 0.6 分（`results/20261212-220125-fast/`）。`changed` 和 `legacy` 這兩層只用 `--list` 和拒絕路徑驗證過，沒有完整跑過。

### 和舊的 41 分鐘相比

舊的 `run-suites.sh all` 全部序列執行，約 41 分鐘，其中約 25 分鐘的測試已經不保護目前路線（稽核 4.3）。新的執行器：

- full 10.8 分，是舊的 26%；
- fast 9.6 分；
- 還多了三項新保護（route-rotation、replay-host、replay-kit），
- test_bridge／test_charamake 改連新建置的主機，不再用過期的 DLL；
- 舊的部分（Server story／HTTP、Domain、golden、桌面測試）留給 legacy 層。

fast 和 full 只差 1.2 分鐘，因為多出來的 JobSim 三項（約 5 分 CPU）是和 Server 並行跑的。

## 刻意不放進任何層的：Geometry.Checks

Geometry.Checks 只能用 `--only Geometry` 單獨跑。原因有三：

- 舊腳本的例行執行也沒有跑它；
- 單獨就要 20 分鐘以上（`results/20261212-211402-full/`，跑到 1225 秒還沒結束，是我自己中止的）；
- 它的實際地圖案例包含非 2.0 的地圖，目前 a2f1 這一項失敗，298/300：「tall wide walls … block walking and sight」。

前端用到的幾何，已經由 Combat、Server、selftest、RoomWarp 間接涵蓋。

## 已知問題與發現

- **Runs 的 `deferred_writer_survives_process_kills_mid_write_and_replays_operations_once`**：在沒有其他負載的 fast 量測中，兩次都失敗，所以記為 fail。兩次都停在 `PersistenceChecks.cs` 第 252 行：子程序被殺之後，存檔檔案不存在，但先前已經回報「durable」。同一行的同樣失敗，舊紀錄 `work/e26/w-live2/logs/run-Runs.log` 也出現過；`work/e27/w-final` 那次則通過。這是稽核點名的時序測試，但重跑一次仍然失敗，可能不只是時序問題，而是延遲寫入在「被殺的時間點剛好落在取代檔案的空窗」時真的會讓檔案短暫消失。**需要另外調查。** 執行器照實回報，沒有放寬。

之後又用 `--only Runs` 單獨跑了三次：一次 fail（兩次嘗試都失敗）、一次 flaky-pass、一次 pass。也就是說，就算沒有和工作池裡的其他項目並行，6 次嘗試中仍有 3 次失敗。當時另一個 agent 正在 scratch 裡跑它自己的 Runs 檢查，所以機器不算完全空閒。

- **selftest 的 E12**「far route crosses regional graphs」在機器很忙時會失敗（hops 出現 `Pending`，也就是區域路網還在背景建置）。第一次執行時，同時有別人在跑 `run-suites.sh all`，這項就失敗了。它不在稽核點名的重試名單裡，所以照實記為 fail，沒有重試。
- 第一次（忙碌時）的執行中，同一項 Runs 檢查重跑後通過，記為 flaky-pass。
- **THM Lv50 輪替**：會落到 spec 段落外的 GCD（見 route-rotation）。
- **stale 檢查的限制**：比對的是檔案時間。如果建置之後有人又改了原始碼，就會顯示 stale，這是正確的：測試跑的不是目前的程式。

## 仍未補的缺口

- **輪替的「最佳」沒有斷言。** route-rotation 只驗證合法性與 spec 能力技段落，因為本機資料沒有確立「最佳循環」的預期序列。THM Lv50 的後備 GCD 值得另外查。
- **真用戶端沒有驗證。** replay-host 重放的是擁有者實測錄下的封包，主機回應只和錄到的位元組及欄位比對，不等於用戶端畫面、聲音或流程正確。PENDING 的 R8.2 和 R9 是 lane 自己標記的未完成項。
- **非起始職業和 Lv50 以上沒有覆蓋**：轉職後的職業（如 BLM），以及隊伍中 AI 隊友的輪替。
- **Runs 延遲寫入的失敗原因**沒有查（見上）。
- **檔案時間的限制**：過期檢查只看時間不看內容；只改時間的檔案也會被判為過期，要重建。

## 檔案

| 路徑 | 內容 |
|---|---|
| `tools/suite/run.py` | 執行器 |
| `tools/suite/map.json` | changed 層的路徑對照 |
| `tools/suite/pyshim.py` | 讓 test_bridge／test_charamake 改用新建置的 DLL |
| `tools/suite/pyguard/sitecustomize.py` | 保留埠保護 |
| `tools/suite/extract_replay.py` | 從 lane patch 取出重放工具 |
| `tools/suite/tests/route_rotation/` | 新的輪替合法性檢查（C#） |
| `tools/suite/tests/replay_host/` | 從 lane 取出的 stdio 主機與重放測試 |
| `work/e27/suite/artifacts/` | 常駐建置輸出（不進 git） |
| `work/e27/suite/results/` | 每次執行的結果 |

## 2.0 開發中快速定位

只查三城任務與戰鬥時選 `@arr-route`。改到商店、旅行、製作、採集與副本時選 `@arr-systems`。兩者可以合併，重疊項只跑一次。這兩組不選取桌面測試、連接埠群組或需要全量區域建圖的長測試。主機完整測試仍在 fast 與 full。

```powershell
work/original-client-study/venv/Scripts/python.exe -B tools/suite/run.py fast --parallel-offline --only '@arr-route,@arr-systems'
```

加上 `--list` 可先列清單。2026-12-13 的 192717-fast 首輪涵蓋 43 組，建置 12.7 秒、整輪 36.9 秒。套件會隨案例擴充，時間受機器負載影響。里程碑仍跑 full，另查 background_errors。

## 連續路線結果複核

從 codex 根目錄以本地 Python 執行 `-B tools/suite/check_arr_continuous.py work/e27/suite/results/20261217-093508-fast`，替換為當次結果目錄。需包含 ArrLimsaContinuous、ArrCities、ArrLimsa、suite-selection、arr-worker-errors、arr-limsa-errors。檢查每條的領獎次序、冰元精位置、石衛塔隊伍與路線證據，並以六項竄改反例檢查驗收條件。QB61 實際戰敗必須與未推進的重開證據成對，最多三次戰鬥。重播使用模擬移動與隊友，並列出補級和重試，不能當成原版實機。
