# 候選版本的外部檔案核對

`integration-external-v15` 比對 Codex 專案中 1,250 份靜態輸入，另查 147 個應不存在的高優先來源或替代檔。核對時只輸出相對路徑、分組、位元組數與 SHA-256，沒有複製遊戲資料。這份清單獨立於 [v2 封裝器](../../server-v2/build.py) 的 `arr-duty-v1` 和候選目錄，不會在目錄內新增檔案。兩個檢查都要通過。

## v15 接續五站與驗證前版

`*-dawn` 接在 66711 之後。69410 只採用試驗任務和專用場景，同時保留原場景作比對。69411、69412、69413、66725 採用 `playable.json` 和原場景，拒絕四組同名試驗任務與場景。共新增七個輸入和八項禁止覆寫。核對範圍包含七區 NPC、69410 的觸發範圍與指定敵人，以及 69412 交還物品的階段。程式保留 `e27-gap-cap-3/69410.json` 在原處，此路線不載入該檔。

從已驗證的 v14 升版時呼叫 `verify.upgrade_from_v14(old_release, expected_old_sha256, new_release, prior_helpers, prior_data)`。代號必須不同，舊摘要應取自可信的 v14 紀錄。兩個字典都使用完整專案相對路徑為鍵、舊版原始位元組為值，保留換行。呼叫端需確認這些檔案來自已驗證的舊版。驗證工具不接受任意來源路徑。

- `prior_helpers` 可提供 `V14_MIGRATION_FRONT` 內的前端檔。範圍限下一節的八份與 `work/original-client-run/duty_finder.py`。未提供的檔案必須與 v14 相同。
- `prior_data` 必須同時提供 `data/jobs/arcanist-starter.json` 及 `data/original-client/bnpc-models-trials.json`，單檔上限 1 MiB。學者僅可在 `requiredRoleAbilityIds` 的第 3 項插入既有 `sch.adloquium`，對應技能 185 與任務 66633。CFC 77 只可新增 2989，模型為 418、比例為 1.0、類型為 3，禁止附加裝備與外觀欄位。
- 工具檢查 v15 完整目錄，重建並核對 v14 的 1,243 份輸入和 139 個禁止路徑，然後比對兩份資料的完整 JSON 差異，複讀時再次核對檔案摘要。通過才回傳 v15 候選索引。舊版摘要及封裝均不改動。新前端與其他新增來源仍須另驗後才能固定新摘要。
- 單獨核對 v14 請用原版隔離資料及 `--profile integration-external-v14`，沿用當時的摘要。v14 的額外前端與資料檔變更無法透過 v13 的升版入口獲准。

## v14 與舊版資料如何分開核對

v14 新增 28 個輸入。70057 及 69421 各自使用試驗任務及專用場景，並交叉核對主線資料。70057 按 QB5060 單人任務戰處理，70058 沿用 QB5061。兩份歷史記錄 CFC 865、867 只供核對。測試會解析 `content_profiles.py` 中固定的讀檔路徑及任務戰和副本設定，核對兩筆任務戰綁定的摘要，過程不會執行該模組。69421 需先完成 66984，CFC 77 的通關與返場由兩個不同的結果判定。最終章另核對 1043、1044、1048 三張場地。所有模型與等級表都只比對靜態資料，角色進度及地形快取不在這個檢查內。

v1 到 v13 都禁止 `data/original-client/quests/trial/scenes/70057.json`。v14 必須有它，另新增 11 個必須不存在的路徑。將舊版啟動器指向現行共用目錄，應在開檔前報 `Unexpected override`。既有版本只能用原有隔離資料和原始摘要重驗，不可移除檔案或改寫舊版清單來通過。

升版工具可呼叫 `verify.upgrade_from_v13(old_release, expected_old_sha256, new_release, prior_helpers)`。兩個版本代號必須不同。呼叫方需先驗證舊封裝與隔離來源，從可信紀錄取得舊版摘要，並將變動過的舊前端檔案按 `verify.MIGRATION_FRONT` 的專案相對路徑及原始位元組組成字典。只接受 `work/original-client-run/` 的 `content_profile.ps1`（startup）以及 `content_profiles.py`、`quest_trial.py`、`event_flow.py`、`station_flow.py`、`bridge_front.py`、`range_flow.py`、`qb_prompt.py`（bridge）。請保留原換行。使用檔名取代原始位元組、傳入 `Play-Original.ps1`、`duty_finder.py` 或任何資料表都會被拒絕。

工具先掃描完整 v14，再用共用檔摘要及舊前端原始內容在記憶體重建 v13 索引，逐項包含原先的 1,215 個檔案與 129 個禁用路徑。只有符合已知 v13 摘要才回傳 v14 候選索引。這一步能證明沿用的共用檔一致。新增依賴與修改過的前端仍須獨立驗收，通過後才留存新摘要。函式不會核准啟動、寫檔或更換任一版本的既有摘要。

## 歷史清單

以下舊版命令都以相符的隔離資料為前提。

v13 核對 66503 至 66058 的十九站，前五站加入十一份來源，後十四站沿用既有清單。加入 156 區生成表、CFC 58 的 1047 場地、QB86 與 QB62–65 的五份波次表與五份歷史證據。排除七份同名試驗替代檔與 1047.hp.json。核對舊版可用 `--profile integration-external-v12`（1,192 檔，121 筆不得存在）。

v12 加入八份原場景與 66492 的試驗任務及試驗場景。其餘七站僅用原任務表與原場景，拒絕十四份同名試驗來源。核對舊版可用 `--profile integration-external-v11`（1,182 檔，107 筆不得存在）。

v11 加入 `*-vigil` 十站的 21 份任務與場景檔、155 區 NPC 與怪物表、1042 場地、QB60 與 QB61 波次表。另將兩份 e27-3 歷史記錄歸為 `vigil-evidence`，狀態為 closed，僅供核對。沿用 CFC 11 及兩份 instance-qb 綁定，拒絕 1042 同名一般生成檔、1042.hp.json 及九份未指定的同名任務與場景。核對舊版可用 `--profile integration-external-v10`（1,154 檔，97 筆不得存在）。

v10 加入 `*-highlands` 的十份原場景、六份試驗任務及五份試驗場景。66446 只用原場景，66419、66420、66423、66433 只用原任務表及原場景。這五站共九個同名替代檔必須不存在。核對舊版可用 `--profile integration-external-v9`（1,133 檔，88 筆不得存在）。

v9 加入泰坦後四份原場景、66053 與 66412 的試驗任務，以及 66412 的試驗場景。69403 和 66414 由原任務表提供，禁止額外的同名試驗任務。除 66412 外，其餘三個任務都禁止同名試驗場景。核對舊版可用 `--profile integration-external-v8`（1,126 檔，83 筆不得存在）。

v8 在 v7 基礎上加入 66393 任務、場景和 1046 擺位，並拒絕額外的試驗場景及 1046 血量覆蓋檔。核對舊版可用 `--profile integration-external-v7`（1,123 檔，81 筆不得存在）。

v7 納入共用啟動設定、66347 競賽、後續宴會任務、金碟機台位置表與往返航線、資料片通用路線與地形索引。兩份 PowerShell 檔案只做靜態比對，核對過程不會執行啟動器。

核對舊候選請按原清單傳入 `--profile integration-external-v6`（994 檔，56 筆不得存在）、`--profile integration-external-v5`（990 檔，56 筆不得存在）、`--profile integration-external-v4`（974 檔，55 筆不得存在）、`--profile integration-external-v3`（713 檔）、`--profile integration-external-v2`（646 檔）或 `--profile integration-external-v1`（584 檔）。v1 到 v3 各保留 45 筆不得存在的路徑。各版摘要不能混用。專案共用檔已變更時，重驗歷史清單仍會如實指出差異。

## 操作方式

從 Codex 專案根目錄使用專案原有的 Python。以下先用已產出的候選代號建立比對基準。代號須為 `v2-` 加 16 位小寫十六進位數。留存原始輸出中的摘要與索引，日後才能辨識變更。

```powershell
$py = 'work/original-client-study/venv/Scripts/python.exe'
$check = 'work/codex/integration/dependencies/verify.py'
$profile = 'integration-external-v15'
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

新版的 `test_verify.py` 以記憶體中的測試檔案核對各版路徑、摘要及升版結果，再於現行目錄中實際掃描 v15 兩次，並驗證此目錄因 70057 專用場景而拒絕 v1 至 v13。歷史測試資料只驗證檢查程式的行為，實際核版仍需原始摘要與來源。要在原始隔離資料中單獨複驗 v5，請用下列命令。沿用封存時的 `$release`、`$digest` 和 `$index`，不重新產生摘要。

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
| startup | 2 | `Play-Original.ps1` 和 `content_profile.ps1`，僅這兩個固定路徑 |
| bridge | 52 | 任務、背包、商店、活動、交通及副本的指定 Python 模組，含 `content_profiles`、`qb_prompt`、`compiled_routes`、`duty_finder` |
| expansion-routes | 77 | 共用路線索引和 19 筆任務各自的定義、場景對應、主線資料與原始場景 |
| banquet | 27 | 16 份任務場景、9 份試驗定義、66391 的優先場景與 1041 的戰鬥場地 |
| terrain | 1 | 地形索引，保留 SHA-256 及位元組數，地形檔由主機另驗 |
| contest | 7 | QB59 實例、戰鬥定義、場地配置、敵人位置對照、任務場景對應、原始場景和主線任務 |
| common | 31 | 物品、商店、商城、市場、任務、等級、移動表，以及共用與試驗兩份怪物模型 |
| activities | 27 | 成就、友好部族、陸行鳥、收藏、軍團、狩獵、理符、雇員、尋寶、房屋、外觀、修理、採集、製作、釣魚與天氣 |
| artisan-intros | 23 | 11 職入門的 22 份場景及共用計畫 |
| artisan-handins | 33 | 32 筆單階段交件場景及 `artisan-front/handin-plans.json` |
| npcs | 54 | 三城至海岸、職業任務、卡牌、金碟航線及指定資料片任務等查驗涉及的地圖，重複區域只列一次 |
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
| titan | 3 | 66393 試驗任務、原場景與 1046 的戰鬥資料 |
| aftermath | 7 | 66053 至 66414 的任務與場景 |
| highlands | 21 | 66054 至 66447 階段的任務與場景 |
| vigil | 26 | 66448 至 66488 的任務與場景、155 區 NPC 及生成表、1042 戰鬥資料、QB60 與 QB61 |
| vigil-evidence | 2 | QB60 與 QB61 的歷史記錄 |
| return | 10 | 66489 至 66499 的原場景及 66492 專用定義與場景 |
| garuda | 18 | 任務、場景、156 區生成表、1047 戰鬥資料及五份波次表 |
| garuda-evidence | 5 | QB86 及 QB62 到 QB65 的歷史記錄 |
| archon | 4 | 70057 試驗任務、專用場景、QB5060 綁定及原始提案 |
| archon-evidence | 4 | CFC 865 記錄、陸行鳥解鎖表、70057 主線資料與原始場景 |
| finale | 7 | 1043、1044、1048 三份戰鬥資料、147 區 NPC 及生成表、QB5061 提案、66711 場景 |
| finale-evidence | 1 | CFC 867 對照 70058、QB5061 及 1052 場地 |
| thunder | 6 | 69421 試驗任務及兩份場景、CFC 77 的首領、結果和遭遇表 |
| thunder-evidence | 2 | 69421 主線資料與原始場景 |
| dawn | 7 | 69410 試驗任務與專用場景、69410 至 66725 的五份原場景 |
| expansion-quests | 56 | 16 個主線試驗的定義、場景、主線表，另含計畫、經驗表及 67121、67122、67128、67129、67149、67778 原始場景 |
| expansion-fields | 4 | 野外互動點清單、敵人對照表、397 區觀察位置與 401 區位置核對用表 |
| scene-proof | 3 | 69546、69550 的原始場景與 `scene-review-5x/clips.json`。兩份任務定義、派送表與主線表列在 expansion-quests |
| mist-ferry | 2 | 339 區 NPC 與前置任務 66750。129、135 區 NPC 及渡輪、區域、出口表已列在 npcs 和 common |
| field-398 | 2 | 398 區 NPC 及 `e27-xter-hw/served-expected.json`，既有區域索引列在 host |
| duty-stats | 3 | 玩家傷害特性、隊友裝備參考與等級參數，物品及屬性上限表列在 common |
| flight-progress | 2 | `work/codex/integration/flight-progress/main.json` 與 `data/original-client/travel/flight.json` |
| unlocks | 10 | 3 個外觀解鎖任務的定義、場景、原任務資料和計畫 |
| duties | 58 | 23 份主線副本、2.x 候選、高難編制及共用目錄 |
| expansion-duties | 60 | 五組登記表及 55 筆候選，另 17 筆只在登記表 |
| jobs | 121 | 職業主目錄與 13 份輸入、31 份動作表、19 職各四份設定 |
| skill-options | 20 | 特性、職業選用設定、四個高等技能包的指定檔案 |
| optional-jobs | 57 | 十職的 12 種選項共用 56 份資料，另含一份職能技能延伸表 |
| saucer | 5 | 金碟遊戲與卡牌目錄、兩種機台位置表、含 65973 的任務獎勵表、八條航線與回程 NPC 合併表 |
| host | 16 | 主機載入的副本、職業試煉、主線戰鬥、移動、區域索引、開場與工坊指定資料 |

## 與主機驗收的對照

下列範圍依 [主機離線驗收](../verify_host.py) 的組合及各模組取用方式核對。這裡只核對資料，工具不會設定開關或執行主機。

- [啟動設定](../../../original-client-run/content_profiles.py)沿用 12 組原始設定和 30 組後續設定，另有三城各一組 `*-contest`。既有場景、站點與設定模組只列一次。66347 已在基本任務清單，若出現 `quests/trial/66347.json` 或 `quests/trial/scenes/66347.json` 將拒絕核對。檢查比對第 1 段的戰鬥詢問、四筆場內配置及第 255 段回報。原表未指定勝利序號，必須另驗實際戰果及回區。
- [三城後續設定](../arr-continuation/continuation.py) 包含每城十站，止於 66346。三城、職業與軍團分支合計 144 個不同任務，含既有 37 個試驗、75 個一般任務與共同新增的 32 個試驗。這是所有分支聯集，單一角色不會同時接取所有分支。靜態測試讀取設定常數，按固定清單逐筆核對定義及場景。交換任務 65808 保留一般和試驗兩份場景，66336、66345、66346 使用一般場景，另有高優先場景時拒絕通過。`OF_JOB_EVENT_TRIAL` 是獨立試驗，不能併入後續設定。
- CFC 4、2、3、56、1、6 各自以指定場地表核對。1036 區有逐位置血量表，其他五區若出現同名血量覆蓋檔，須重新審查。CFC 6 以 66337 的進場條件連到 1040 區，資料包含 89 個位置、58 個參考或估算血量及兩組施法排程。尾王位置 3632938 的 13,204 是歷史參考值。是否採用由主機選項控制，未認定為原版現行血量。
- `OF_CHAPTERS=1` 需要任務目錄與章節索引。依主機的換行正規化方式核對章節表摘要及 129 份來源的計數，再檢查 1,035 筆任務順序與前置條件。99 個副本引用中，81 個任務有共 95 筆相符的副本編號，含 ARR 的 23 筆。另有 85 筆任務戰鬥條目。索引涵蓋的任務數不能用來判定通關數。
- 資料片主線選用 `OF_SCENES_NEW=1` 與 `OF_EXPANSION_QUEST_TRIAL=67121,67122,67125,67127,67128,67129,67132,67136,67149,67178,67778,67891,69546,69549,69550,70062`。其中 67121、67122、67125、67127、67128、67129、67132、67149、67778 還需 `OF_E27_EXPANSION_NPCS=1`。靜態測試核對 16 筆共 50 個階段、54 個目標、69 次場景引用。67778 場景 4 的兩段過場 1171、1172 只對應一次任務操作。
- 67129 與 67128 都要 `OF_QUEST_VARS=1`。67129 另需 `OF_HW_SUPPLY_397=1`、`OF_QUEST_ITEM_RECEIPTS=1`、`OF_QUEST_ALLOW_HANDOVER=1` 且不可停用初始物品。397 區的 14 個位置來自觀察資料，使用合成編號。主機須啟用 `SpawnDataset`，且全部 14 個位置通過地形檢查才會啟用 67121。靜態測試分別核對伺服器要求的原始檔摘要和前端要求的 LF 摘要，核對擊殺 3 隻、事件物品 2001572、交還場景 5 和 6。前置 67120 雖列在互動點清單，尚未列入這 16 筆試驗。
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
- 金碟使用 `OF_SAUCER=1` 與對應的 `OF_SAUCER_GAMES=1`、`OF_SAUCER_CARDS=1`。核對 144、401 的牌桌，65973 入門獎勵及 449 筆卡牌。機台練習另需 `OF_SAUCER_PRACTICE=1`，採用 144 區四類機台八個位置與 388 區兩類機台四個位置。144 區位置表裡另有一個 NPC，已排除。
- [金碟航線](../gold-activity/routes.json)核對 131177 到 131184 八筆移動、四組往返、五區 NPC 與費用及前置條件。388 區的 1010489 為補充來源，原始表若已有相同位置，驗收會拒絕通過。地形索引涵蓋 144、388，載入與落點另驗。
- `OF_E27_FATES=1` 可查 389 筆區域候選與其中 151 筆觀察資料。三份登記表均未開放排程。`OF_E27_BLUE_MAGE=1` 涵蓋 124 筆青魔法與 16 筆任務條件，可學習敵人配對表仍為空。
- `OF_JOB_EVENT_TRIAL=66622,66623` 涉及 153 區承接者、137 和 145 區事件、五個敵人位置及兩個解鎖技能。測試核對資料與場景，開關組合仍由主機驗收。
- `OF_APPEARANCE=1` 的理髮前置核對 66746、67109 的前置條件、職業類別、獎勵和 NPC，未判定理髮介面可用。

靜態檔案一致只證明輸入沒有變動。核對不涵蓋所有地圖、地形轉換快取、角色存檔、帳密、環境開關、遊戲安裝、未列入的前端與美術資產，亦不判定任務通關、正式解鎖或原版畫面是否可用。商城採本輪本機文字目錄回退方式，另有預製 `store-web/data.json` 時會要求重新審查。補入新系統、改表或修改優先順序時，應審查來源、更新版本及路徑清單、重跑功能驗收後再建立新摘要。

- `*-banquet` 沿用競賽設定，逐筆核對 66347 之後至 66392 的 16 個前置關係。7 個沿用主表、9 個需要試驗定義，只有 66391 讀取優先場景。66368 第 3 段要求通關 CFC 8。核對 1041 戰鬥場地時檢查不得另有一般生成表或場地專屬血量覆蓋檔。
- [資料片路線](../../../../data/original-client/quests/expansion-routes.json)與既有 16 筆試驗沒有重複。`OF_CONTENT_PROFILE=chapters` 可選 14 筆舊路線與 0 筆新路線。`chapters-scenes` 另啟用舊路線 69546、69550 和全部 19 筆新路線，合計 35 筆，其中新路線共 65 個互動點。驗證只讀選擇器定義與資料，不啟動這些設定。
- 19 筆新路線中有 15 筆沿用場景對應（55 個互動點），另 4 筆需補場景對應（67984、67988、69298、70287）。逐次按播放順序檢查原始資料，17 筆路線共有 24 處以淡出結束，畫面能否恢復仍待實測。兩者重疊 67988、70287，聯集為全部 19 筆，所以都受 `OF_EXPANSION_SCENE_PROOF` 限制。驗證會比對各任務的 `terminalFadeSites` 清單，包括空清單、任務階段、場景編號及呼叫位置。
- 新路線核對來源版本、前置、階段與 14 區 NPC 位置及任務連結。69298 從 621 前往 844，回報為場景 2、3，影片 2233。70287 從 963 前往 962，對話為場景 2、3，回報為 4、5、6，影片 3180。核對原始場景呼叫及領獎位置，不代表已實機播放或完成換區。
- 各來源檔名由固定表產生，不讀索引中的外部路徑。只在[地形清單](../terrain-runtime/packs.json)核對 27 份聲明的大小與摘要格式。對應的碰撞與地標檔合計 863,122,457 位元組，本工具未讀取這些大檔。是否能進入和站立由主機另外驗證。
- 三職 MCH、DRK、AST 沿用既有任務與獎勵清單，比對前導、轉職門檻、起始等級、主手及水晶。未將資格查詢當作轉職完成。

## 離線驗收

本版驗收包含 57 組測試，涵蓋專案靜態資料、重複比對、歷史清單隔離、失效摘要、錯誤欄位、路徑跳脫、連結與掃描中途變更。另比對 v5、v6 封存時的路徑、分組及替代路徑集合摘要，並攔截查檔確認舊版不檢查後續版本新增檔。代號採測試值，實際候選仍須以該次版本代號核對。未啟動遊戲、伺服器或監聽服務。
