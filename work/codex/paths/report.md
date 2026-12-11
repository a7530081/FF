結論：路徑盤點與修補提案完成，沒有套用主目錄。`relocatable-paths.patch` 改 17 檔，基準固定為 `a55dd3f`；另有 1 檔 `local-quest-data.patch` 使用本機未追蹤來源的實際 SHA，必須先比對後才能套用。語法與副本 apply-check 通過，尚未驗證搬家後能啟動。

17 檔提案處理主入口、兩支 shell、level/weather 生成分支、sheets 生成器、三個 nj4h96 消費端與集中設定。`work/quest-data/common.py` 不在固定提交中，沒有把整份本機工具帶入提案；小補丁只有原位置附近的修改。來源雜湊見 patch-base.json。Claude 若已更新同名檔，必須合併差異，不能覆蓋。

|盤點範圍|結果／標記|
|---|---|
|沿用既有全域工具|181,038 筆，混有衍生資料與嵌套紀錄；不當成原始碼依賴總數。raw scan留本機，不上傳|
|聚焦原始碼|1,080筆／699檔，完整 source-paths.csv；排除建置、logs、下載參考副本、data/state/evidence。MEASURED-static|
|主入口及原版前端（含測試）|38筆／20檔；是否執行需按分支區分，見下表與current-use.json。MEASURED-static|
|本輪覆蓋|舊CSV中33筆位於提案檔，另1,047筆保留；不代表全部1,047筆都會造成主線故障。不能宣稱全專案已可搬家|
|C# src|聚焦掃描0筆寫死磁碟路徑；不包含測試、生成資料與設定值|
|未測|遊戲、監聽服務、實際搬家、生成器資料正確性、虛擬環境可搬移性；全部OPEN|

完整 source-paths.csv 每筆附檔案、行號、原目標、用途、提案與搬移影響。原掃描遇空白會截短 `D:/Download/FINAL...`；主要使用端已回到來源確認完整值，未逐一把歷史工具的截短字串當作完整路徑。

|檔案／原行號|指向／現行是否用到|處置|
|---|---|---|
|Play-Original.ps1:20|專案根；目前玩家入口|現行已由腳本目錄導出；未修改|
|work/original-front-build.sh:4|專案根；建置入口|提案由腳本位置找專案根|
|work/e14/run-suites.sh:4|專案根；全套測試入口|提案導出根、OUT轉絕對、引用含空白路徑；本輪禁止執行整套|
|work/original-client-run/run_e1.ps1:3|專案根／Python；玩家入口呼叫|提案PSScriptRoot與相對venv；userdata參數加引號|
|work/original-client-run/run_e3.ps1:15|專案根／Python；實驗入口|提案PSScriptRoot與相對venv|
|work/original-client-run/run_e3.ps1:25|專案根／SDK；實驗-Bridge分支|提案共用projectRoot|
|work/original-client-run/level_packets.py:233|素材提取；僅 --build / _regen|平時runtime讀已生成JSON；提案只在生成分支讀集中設定|
|work/original-client-run/weather_front.py:142|素材提取；僅 build()|平時runtime讀weather-rates.json；提案只在生成分支讀集中設定|
|work/original-client-run/sheets/_s.py:3,5,6|素材提取／專案內schema；離線生成器共用loader|提案named_tables設定＋ROOT相對schema|
|work/original-client-run/sheets/build.py:5,6,11,66,120|素材提取／state參考／data輸出；離線生成器|提案ROOT相對；本輪沒有讀取其中state路徑或執行生成器|
|work/original-client-run/sheets/gen_bnpc_models.py:7,8,11,28|state參考／data輸出；離線生成器|提案ROOT相對；沒有執行|
|work/original-client-run/sheets/gen_charamake.py:14,170|素材提取；離線生成器|提案named_tables設定|
|work/original-client-run/sheets/gen_level_health.py:16|素材提取；歷史HP生成器|只修路徑；原式implementation_choice未改|
|work/lane-jobquests/build_jobquests.py:22|素材提取；離線任務工具|提案named_tables設定|
|work/quest-data/common.py:15|素材提取；本機未追蹤任務工具|獨立SHA基準補丁，不可從固定Git提交重建本檔|
|tools/story/build_quest_scenes.py:31|nj4h96；離線場景工具|提案asset_pack設定；opening_flow間接共用B.PACK|
|tools/story/cutb_parse.py:31|nj4h96；離線CUTB工具|提案asset_pack設定；其他copy/cache行為沒有執行|
|tools/story/crosscheck_pack_quests.py:25|nj4h96；離線核對工具|提案asset_pack與named_tables設定|
|work/original-client-run/net_guard.py:165,221|Windows系統DLL；防護模組|OS依賴不跟專案移動；未修改|
|work/original-client-run/store_overlay.py:98|瀏覽器安裝；條件式商城覆蓋|OS／瀏覽器依賴；未啟動或修改|

集中設定是提案中的專案根 `local-paths.json`，`tools/project_paths.py` 只讀它。`FF_LOCAL_PATHS_CONFIG` 可指定另一份設定；相對設定檔路徑與相對值都以專案根解讀。預設保留現在的位置：

|key|預設值|本輪消費端|
|---|---|---|
|game_install|D:/Download/FINAL FANTASY XIV TC|記錄原始遊戲來源；遊戲仍由work/original-client-run/game副本啟動，沒有改成直接啟動原安裝|
|named_tables|D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd|level/weather生成分支、sheets loader、jobquests與所選核對工具|
|asset_pack|D:/Download/nj4h96|build_quest_scenes、cutb_parse、crosscheck_pack_quests；build_opening_flow間接共用build_quest_scenes.PACK|

設定檔不含密碼、憑證或使用者資料夾。`game_install` 和 `named_tables` 是兩個獨立設定，搬動素材提取時要各自確認，不會自行從遊戲路徑猜測。只有生成分支才載入新增設定的 level/weather 模組，避免平時 runtime 額外依賴外部資料夾。

搬家時確定要處理的項目：

- **未套用提案的舊入口**：run_e1.ps1／run_e3.ps1、original-front-build.sh／e14/run-suites.sh 仍會找舊專案位置。若舊位置被移走，這些命令就會失敗；若仍存在，反而可能執行舊副本。提案處理此部分。
- **未改的舊工具**：tools/story/build_msq.py:39、tools/territory/npcs/build_npcs.py:5/10/43/44、tools/engine_route/prepare_territory_npcs.py:146、tools/job_audit/build_job_trials.py:7 等仍寫死原EXD／nj4h96。搬動外部來源後，執行這些路徑會仍指向舊位置；不能因現有JSON可讀就說生成工具也完成搬家。其餘見CSV。
- **Python與SDK**：專案內venv／dotnet相對位置已沿用；venv底層Python與既有SDK可執行性沒有檢查。移動資料夾不保證Windows虛擬環境可直接搬移，不安裝任何東西來補。
- **遊戲副本連結**：work/original-client-run/game 的 sqpack／movie 等連結需由負責實機的人核對；本輪沒有改連結或讀原始存檔。只改projectRoot不會自動修連結目標。
- **條件式依賴**：依code-check第6節，lane-flight、lane-items、lane-gauges、original-client-study、e10/automove、e17不能因名稱像研究資料就刪除。這輪不刪任何檔。
- **OS與測試合成值**：net_guard 的 C:\Windows\System32、store_overlay 的瀏覽器位置是OS依賴；test_store_web 的 C:/x 是合成測試值。它們沒有被改成專案路徑。

驗證：13個Python AST、2個PowerShell Parser、2個sh -n皆通過；兩份補丁在 `work/codex/paths/before` 的固定來源集合各自 `git apply --check` 通過，沒有套用主線。`sh -n`只解析，沒有執行套件或監聽服務。e14全套原本含HTTP／self-test／存檔分支，此輪沒有跑，也不建議拿它當本輪離線驗收入口。沒有把編譯／語法通過當作遊戲驗收。

重跑提案：`refresh-paths.py` 從固定Git提交重建本資料夾的 before/proposed，再產生兩份補丁；本機 common.py 另讀兩次確認沒有當下競態，並記錄raw SHA與正規化SHA。`validate-paths.py`只做語法及apply-check。PowerShell語法結果見powershell-syntax.json。review時先核對patch-base.json與當前檔案，不執行所提案的啟動器或生成器。raw scan/source-scan 與驗證副本不列入上傳清單。


任務20 A1（BOM修正）
結論：已更正先前產生器剝除PowerShell BOM的問題。relocatable-paths.patch只有run_e1首行context補回EF BB BF；run_e3套後BOM也實際確認保留。此補丁仍以a55dd3f為基準，17檔範圍不變。

舊canonical LF補丁在乾淨Git簽出重現失敗；修後以私有候選commit的git show讀出canonical bytes，在另一套Git追蹤來源上嚴格apply-check及實際apply成功，兩PS Parser與12個Python AST通過。主目錄沒有套用、沒有執行目標腳本。完整證據與重現程序見work/codex/apply-notes/bom-report.md、bom-results.json、bom-verify.py。

patch-base的PS source_hashes_lf_utf8現在包含原BOM，其餘來源政策未變；不再把去掉BOM的before副本當作真簽出證據。正式提交後請核對canonical patch SHA256為5d4aa8e25f16421d0e785815bb2357a65f5c8fd24f7a18a04f65f9c2bfa145b3。本輪不改根.gitattributes；CRLF資料檔另由A2處理。
