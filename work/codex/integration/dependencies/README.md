# 候選版本的外部檔案核對

`integration-external-v6` 比對 Codex 專案中 994 份靜態輸入，另查 56 個應不存在的高優先來源或替代檔。核對時只輸出相對路徑、分組、位元組數與 SHA-256，沒有複製遊戲資料。這份清單獨立於 [v2 封裝器](../../server-v2/build.py) 的 `arr-duty-v1` 和候選目錄，不會在目錄內新增檔案。兩個檢查都要通過。

v6 只加入 69546、69550 過場試驗的四份檔案。核對舊候選請按原清單傳入 `--profile integration-external-v5`（990 檔，56 筆不得存在）、`--profile integration-external-v4`（974 檔，55 筆不得存在）、`--profile integration-external-v3`（713 檔）、`--profile integration-external-v2`（646 檔）或 `--profile integration-external-v1`（584 檔）。v1 到 v3 各保留 45 筆不得存在的路徑。各版摘要不能混用。

## 操作方式

從 Codex 專案根目錄使用專案原有的 Python。以下先用已產出的候選代號建立比對基準。代號須為 `v2-` 加 16 位小寫十六進位數。留存原始輸出中的摘要與索引，日後才能辨識變更。

```powershell
$py = 'work/original-client-study/venv/Scripts/python.exe'
$check = 'work/codex/integration/dependencies/verify.py'
$profile = 'integration-external-v6'
$release = 'v2-0123456789abcdef'  # 範例，請替換為受測版本
& $py -I -S -B work/codex/integration/dependencies/test_verify.py
if ($LASTEXITCODE) { throw '靜態測試未通過' }
$summary = & $py -I -S -B $check --profile $profile --release $release
if ($LASTEXITCODE) { throw '依賴盤點失敗' }
$summary
$digest = ($summary -split ' ')[-1]
$index = & $py -I -S -B $check --profile $profile --release $release --expect $digest --index
if ($LASTEXITCODE) { throw '建立索引時檔案已改變' }
```

核對包內程式與副本資料仍使用原有的 `build.py --verify`。下一段保留上面的變數，在測試後核對同一份專案。跨回合可直接使用已留存的摘要與代號，省略 `--compare` 以及索引輸入。若每次重新建立摘要，就無法發現兩次執行之間的改動。

```powershell
& $py -B work/codex/server-v2/build.py --verify $release
if ($LASTEXITCODE) { throw '候選檔案核對失敗' }
$index | & $py -I -S -B $check --profile $profile --release $release --expect $digest --compare
if ($LASTEXITCODE) { throw '外部檔案與受測版本不同' }
```

- `SNAPSHOT` 只表示建立當下的索引。未提供 `--release` 時顯示 `unbound`，可用於本機開發前後比對。傳入代號只會把它放入摘要，工具不會自行讀取候選目錄。
- `MATCH` 表示實際檔案與先前留存的摘要一致。索引採固定欄位、排序、無額外空白的 ASCII JSON，摘要涵蓋版本代號、完整清單、逐檔原始位元組的 SHA-256 及不得存在的路徑。換行改動也會造成不一致。
- `--compare` 只從標準輸入讀取舊索引，先驗證清單和留存摘要，才比對現況並列出變更路徑。索引上限 1 MiB。不得以未知來源的摘要取代受測紀錄。
- 缺檔、空檔、非一般檔、連結、重複鍵、超出範圍、讀取期間偵測到的變更、意外高優先檔或摘要不同，都會傳回非零結束碼。單檔上限 32 MiB，全組上限 160 MiB。核對時請避免並行改動，讀取不會鎖住整個專案。
- 工具不會執行索引內的 Python，也不從輸入的 JSON 產生讀檔路徑。唯一的目錄列舉限於 `data/jobs/generated` 的直接子層名稱與屬性，對照 `JobData.QuestLockedActions` 所搜尋的職業資料夾，禁止跟隨重新導向。

### 核對已封存的 v5

新版的 `test_verify.py` 會驗全部版本，單獨複驗 v5 請用下列命令。沿用封存時的 `$release`、`$digest` 和 `$index`，不重新產生摘要。

```powershell
$index | & $py -I -S -B $check --profile integration-external-v5 --release $release --expect $digest --compare
if ($LASTEXITCODE) { throw 'v5 與原封存資料不同' }
```

v5 只查舊有 990 檔及 56 個替代路徑。它會讀取當前版本的共用檔，無法還原歷史內容。若 `expansion_quests.py` 等共用檔已修改，應出現差異。務必保留原封存時的摘要。

### 候選版本與啟動路徑

主機 DLL 與外部檔案分開核對。`Play-Original.ps1` 此輪預設載入 `work/original-front-build`，`verify_host.py` 預設載入 `integration-main` 的建置結果。後者的 `--host` 限制在 `work/e27/suite` 內。要驗收 `server/releases` 的候選，可指定 `build.py` 輸出的同批 `package/Reimagined.OriginalFront.dll`，再比對 `checks.json` 中的 `modules` 與已通過 `build.py --verify` 的 `manifest.json` 中 `sha256` 下同名 DLL 的集合和摘要。

主機的 `--project-root` 必須指向這份 Codex 專案。前端兩個資料載入模組從自身路徑回推專案根目錄，須使用同一份 `work/original-client-run`。

397 區任務需要原始生成表，`--conversion-spawns` 會關閉此路徑。只改換行也會影響主機的逐位元組摘要。地形落點、碰撞與角色前置進度仍需另外驗收，這份工具未讀取這些資料。

## 範圍

| 分組 | 檔案數 | 取用依據與限制 |
|---|---:|---|
| bridge | 48 | 任務、背包、商店、活動、交通及副本的指定 Python 模組，含野外任務、模型查詢及過場試驗 |
| common | 29 | 物品、商店、商城、市場、任務、等級及移動表 |
| activities | 27 | 成就、友好部族、陸行鳥、收藏、軍團、狩獵、理符、雇員、尋寶、房屋、外觀、修理、採集、製作、釣魚與天氣 |
| artisan-intros | 23 | 11 職入門的 22 份場景及共用計畫 |
| artisan-handins | 33 | 32 筆單階段交件場景及 `artisan-front/handin-plans.json` |
| npcs | 44 | 三城至海岸、職業任務、卡牌、雇員傳喚鈴、告示板等查驗涉及的指定地圖 |
| chapters | 1 | `chapters/index.json`，共 1,035 筆章節資料 |
| coast-quests | 172 | 後續設定程式、主線順序、入會答案、75 份原任務場景、32 份追加試驗定義及其原場景、29 份優先場景與 65808 交換場景 |
| coast-fields | 11 | 路線涉及的野外生成表，另有 145 區與吟遊詩人事件共用 |
| coast-duties | 17 | 六處副本場地、血量表、施法表、攻擊時機及四份戰鬥資料 |
| fates | 6 | 兩組區域資料、一組觀察資料及各自的登記表 |
| blue-book | 2 | 青魔法目錄與可學習敵人配對表，動作及職業任務已列入 jobs |
| bard-events | 6 | 任務定義、職業表、137 與 145 的生成點，以及 66622、66623 的場景 |
| salon-prerequisites | 2 | 理髮前置 66746、67109，商城目錄和 128 到 133 的 NPC 表分別列在 common 和 npcs |
| arr | 118 | 三城 37 個試驗選項的定義、基底場景、覆蓋場景及 24 份任務戰鬥綁定，含 `QuestTrial.Resolve` 與 `quest_trial.load` 的特殊來源 |
| arr-late | 39 | 66514 至 70058 路線的 19 份指定場景和 20 份候選資料，未認定均能進場 |
| expansion-quests | 56 | 16 個主線試驗的定義、場景、主線表，另含計畫、經驗表及 67121、67122、67128、67129、67149、67778 原始場景 |
| expansion-fields | 4 | 野外互動點清單、敵人對照表、397 區觀察位置與 401 區位置核對用表 |
| scene-proof | 3 | 69546、69550 的原始場景與 `scene-review-5x/clips.json`。兩份任務定義、派送表與主線表列在 expansion-quests |
| mist-ferry | 2 | 339 區 NPC 與前置任務 66750。129、135 區 NPC 及渡輪、區域、出口表已列在 npcs 和 common |
| field-398 | 2 | 398 區 NPC 及 `e27-xter-hw/served-expected.json`，既有區域索引列在 host |
| duty-stats | 2 | 玩家傷害特性與隊友裝備參考，物品及屬性上限表列在 common |
| flight-progress | 2 | `work/codex/integration/flight-progress/main.json` 與 `data/original-client/travel/flight.json` |
| unlocks | 10 | 3 個外觀解鎖任務的定義、場景、原任務資料和計畫 |
| duties | 58 | 23 份主線副本、2.x 候選、高難編制及共用目錄 |
| expansion-duties | 60 | 五組登記表及 55 筆候選，另 17 筆只在登記表 |
| jobs | 121 | 職業主目錄與 13 份輸入、31 份動作表、19 職各四份設定 |
| skill-options | 20 | 特性、職業選用設定、四個高等技能包的指定檔案 |
| optional-jobs | 57 | 十職的 12 種選項共用 56 份資料，另含一份職能技能延伸表 |
| saucer | 3 | 金碟遊戲與卡牌目錄、挑戰機台配置、含 65973 的任務獎勵表 |
| host | 16 | 主機載入的副本、職業試煉、主線戰鬥、移動、區域索引、開場與工坊指定資料 |

## 與主機驗收的對照

下列範圍依 [主機離線驗收](../verify_host.py) 的組合及各模組取用方式核對。這裡只核對資料，工具不會設定開關或執行主機。

- [三城後續設定](../arr-continuation/continuation.py) 包含每城十站，止於 66346。三城、職業與軍團分支合計 144 個不同任務，含既有 37 個試驗、75 個一般任務與共同新增的 32 個試驗。這是所有分支聯集，單一角色不會同時接取所有分支。靜態測試讀取設定常數，按固定清單逐筆核對定義及場景。交換任務 65808 保留一般和試驗兩份場景，66336、66345、66346 使用一般場景，另有高優先場景時拒絕通過。`OF_JOB_EVENT_TRIAL` 是獨立試驗，不能併入後續設定。
- CFC 4、2、3、56、1、6 各自以指定場地表核對。1036 區有逐位置血量表，其他五區若出現同名血量覆蓋檔，須重新審查。CFC 6 以 66337 的進場條件連到 1040 區，資料包含 89 個位置、58 個參考或估算血量及兩組施法排程。尾王位置 3632938 的 13,204 是歷史參考值。是否採用由主機選項控制，未認定為原版現行血量。
- `OF_CHAPTERS=1` 需要任務目錄與章節索引。依主機的換行正規化方式核對章節表摘要及 129 份來源的計數，再檢查 1,035 筆任務順序與前置條件。99 個副本引用中，81 個任務有共 95 筆相符的副本編號，含 ARR 的 23 筆。另有 85 筆任務戰鬥條目。索引涵蓋的任務數不能用來判定通關數。
- 資料片主線選用 `OF_SCENES_NEW=1` 與 `OF_EXPANSION_QUEST_TRIAL=67121,67122,67125,67127,67128,67129,67132,67136,67149,67178,67778,67891,69546,69549,69550,70062`。其中 67121、67122、67125、67127、67128、67129、67132、67149、67778 還需 `OF_E27_EXPANSION_NPCS=1`。靜態測試核對 16 筆共 50 個階段、54 個目標、69 次場景引用。67778 場景 4 的兩段過場 1171、1172 只對應一次任務操作。
- 67121 與 67128 都要 `OF_QUEST_VARS=1`。67121 另需 `OF_HW_SUPPLY_397=1`、`OF_QUEST_ITEM_RECEIPTS=1`、`OF_QUEST_ALLOW_HANDOVER=1` 且不可停用初始物品。397 區的 14 個位置來自觀察資料，使用合成編號。主機須啟用 `SpawnDataset`，且全部 14 個位置通過地形檢查才會啟用 67121。靜態測試分別核對伺服器要求的原始檔摘要和前端要求的 LF 摘要，核對擊殺 3 隻、事件物品 2001572、交還場景 5 和 6。前置 67120 雖列在互動點清單，尚未列入這 16 筆試驗。
- 67128 另需 `OF_HW_PATROL_401=1`、`OF_QUEST_EOBJ=1`、`OF_QUEST_EOBJ_SPAWN=1`、`OF_QUEST_EVENT_ENEMIES=1`，不能設成只計第一個目標。401 區第 2 階段有三處互動，場景 5、11 各兩名敵人，場景 17 只顯示訊息。位置分別核對互動點、區域物件與 `separate.levelSheet`。另核對模型 1101 及三組裝備 934、935、936，三個敵人名稱仍為推定。401 區的 `e27-xter-hw` 生成表只用來核對位置。
- `OF_HOUSING=1` 下，129 區的渡輪 131160 要求完成 66750，前往 339 區的 4664433。135 區的步行入口 4387469 對應 4323020，339 區的兩個出口 4323017、6066195 都回到 135 區的 4374794。66750 的支線資料缺少步驟，只核對任務編號及兩區 NPC。靜態清單不驗證實際落地、接取與完成前置，這些仍需主機或實機確認。
- 67122 與 67129 都需要 `OF_QUEST_VARS=1`。67122 另需 `OF_QUEST_ITEM_RECEIPTS=1`、`OF_QUEST_ALLOW_HANDOVER=1` 且不可停用初始物品，核對 397 區事件物品 2001573 與交件場景 2。67129 另需 `OF_QUEST_EMOTE=1`，不能設成只計第一位目標。401 區三位 NPC 同屬第 1 階段，均使用情感動作 30，該階段沒有對話場景。
- 69546、69550 需要另開 `OF_EXPANSION_SCENE_PROOF=1`。在上述 69 次基礎引用之外，[過場試驗](../scene-review-5x/README.md) 另有三次引用。69546 第 1 段改試 3 → 4，回報試 8 → 9。69550 第 1 段改試 4 → 5，回報維持場景 11。三段影片編號為 2430、2431、2436。試驗不含 69549，原始場景能核對影片，連續播放與回報順序仍待實測。
- 67149 額外要求 `OF_E27_HW_398=1`，保留 67148 前置。核對 398 區主索引與候選資料差異、三個 NPC、場景順序和五項選擇獎勵。397、398 如果新增野外生成表，需要重新核對。工具不讀 `state`，不判定地形快取是否存在。雙向出口、碰撞與實際站立點仍由主機的 `TryReviewedField398` 驗證，見 [398 區驗收](../extra-quest-check/README.md)。
- `OF_DUTY_ITEM_SYNC=1` 使用物品表、屬性上限、`e27-level-cap/duty-sync.json` 和指定副本定義。核對 CFC 15、16、830 入場要求 42、同步上限 60，以及 CFC 6 沒有裝備品級限制。屬性計算和隊友建議裝備另由 `trait-damage.json` 與 `items/starter-and-progression.json` 支援。
- 生產與採集入門使用 `OF_SCENES_NEW=1`、`OF_DOH=1`、`OF_DOH_INTRO=1`。核對 `artisan-front/plans.json` 的 22 筆任務、33 次互動，逐筆對照入門表與場景的摘要。
- `OF_DOH_HANDIN` 另選單階段交件任務，仍需上述入門開關。靜態測試逐筆核對 32 筆交件計畫的 64 個步驟、場景與入門表摘要及相關物品屬性。多階段的 66149 未納入。
- `OF_OPTIONAL_JOBS=DRK,MCH,AST,SGE-B,VPR-B,SAM,GNB,RPR,DNC,PCT` 僅供審核。核對十職的目錄、技能、配置和共用檔，包含 SAM 使用的 `pugilist-starter.json`。也保留 `SGE` 與 `VPR` 的 A 版選項，同職一次只能選一版。兩版 VPR 共用四個檔案。這些選項沒有算入正式 19 職。職能技能延伸表需要另開 `OF_ROLE_ACTIONS=1`。
- `OF_LOCAL_SERVICES=systems` 提供本機服務設定。靜態測試檢查三個新增模組的語法和匯入來源，核對工具不會執行匯入。
- `systems` 內的 `OF_QUEST_REPORT_TRADE=1` 與 `OF_QUEST_ITEM_RECEIPTS=1` 沿用既有任務、變數及場景表。靜態核對 65839、65864、65916、65982、66225 共八個交件節點，逐一檢查 NPC、序號及該段唯一啟用的任務物品。
- `OF_FLIGHT_PROGRESS=1` 包含在 `systems`，只提供進度查詢。核對兩份來源的 LF 摘要，對照 30 個資料片區域的 34 筆主線、116 筆其他任務和 152 個野外風脈。2.0 共用群組 19 另計。清單不會授予飛行權限或讀取角色紀錄。
- 金碟使用 `OF_SAUCER=1` 與對應的 `OF_SAUCER_GAMES=1`、`OF_SAUCER_CARDS=1`。核對 144、401 的牌桌，65973 入門獎勵，449 筆卡牌及 388 的兩類機台、四個位置。
- `OF_E27_FATES=1` 可查 389 筆區域候選與其中 151 筆觀察資料。三份登記表均未開放排程。`OF_E27_BLUE_MAGE=1` 涵蓋 124 筆青魔法與 16 筆任務條件，可學習敵人配對表仍為空。
- `OF_JOB_EVENT_TRIAL=66622,66623` 涉及 153 區承接者、137 和 145 區事件、五個敵人位置及兩個解鎖技能。測試核對資料與場景，開關組合仍由主機驗收。
- `OF_APPEARANCE=1` 的理髮前置核對 66746、67109 的前置條件、職業類別、獎勵和 NPC，未判定理髮介面可用。

靜態檔案一致只證明輸入沒有變動。核對不涵蓋所有地圖、地形轉換快取、角色存檔、帳密、環境開關、遊戲安裝、未列入的前端與美術資產，亦不判定任務通關、正式解鎖或原版畫面是否可用。商城採本輪本機文字目錄回退方式，另有預製 `store-web/data.json` 時會要求重新審查。補入新系統、改表或修改優先順序時，應審查來源、更新版本及路徑清單、重跑功能驗收後再建立新摘要。

## 離線驗收

2026-12-17 已執行 47 組測試，涵蓋實際專案靜態讀取、上述資料對照、同一代號與索引反覆比對、新舊清單隔離、失效摘要、錯誤清單、路徑跳脫、連結與掃描中途改動。另比對 v5 封存時的路徑、分組及替代路徑集合摘要，並逐次攔截查檔確認 v5 不檢查 v6 新增檔。代號採測試值，實際候選仍須以該次版本代號核對。未啟動遊戲、伺服器或監聽服務。
