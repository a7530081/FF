# 搬家、素材資料夾與專案瘦身評估（唯讀盤點，2026-12-12）

本文件只是盤點與建議。盤點時沒有刪除、搬移、改名或修改任何東西，沒有 git 寫入，沒有建置、跑測試或啟動遊戲／伺服器。大小是檔案內容位元組。Codex 的 `work/codex/cleanup/sizes.md`（242.3 GB）與 `work/codex/paths/` 已拿來當線索，並抽樣驗證。

## 一、先講決定（建議）

1. `D:/Download/FINAL FANTASY XIV TC/素材提取/remake`：是舊版專案，整個沒有現行路線在讀，可以由主人決定封存或刪除（84.7 GB，其中 80.5 GB 是 state）。刪之前建議先把它比現行多出來的 10.2 GB 舊轉換快取（見 A1）決定要不要留。
2. `素材提取` 其餘部分（約 93.6 GB：ffxiv、ex1～ex5、movies、named_tables）與 `D:/Download/nj4h96`（209 GB）：現行路線「執行時」都不讀，但「重建資料」的工具要讀。兩者是上下游（nj4h96 由 素材提取 轉出來），都留著、唯讀，不要搬、不要重跑提取。
3. 搬家：建議選方案 A（整棵 repo 原封不動、同一磁碟改名搬到 `FINAL FANTASY XIV TC\claude`），搬之前先做兩件事：(a) 路徑可移植化（四節，一個設定機制＋約 100 個檔案改成讀它）；(b) 先清掉 53 GB 的 logs。`server` 資料夾第一階段只放「發佈腳本長出來的執行包」或先保持空，不要現在硬拆（原因見 F 節）。
4. 不要用複製方式搬：`work/original-client-run/game` 內有兩個目錄連結（junction）指向安裝目錄的 `sqpack` 與 `movie`，用會跟著連結複製的工具會多複製上百 GB 並可能碰到唯讀的安裝檔。
5. 在安裝資料夾底下新增子資料夾 `server`、`claude` 違反 AGENTS.md「安裝資料夾視為唯讀」的字面規則。這兩個空資料夾與 `codex` 已經存在（`claude`、`server` 建立於 12/10 18:17）。只有主人能放寬這條規則，請主人明確說「這兩個資料夾例外」，再動工，並請把例外寫進 AGENTS.md。
6. 搬家前 Windows 的 LongPathsEnabled 目前是 0。換位置後路徑多出 21 個字元，repo 內最長路徑（220 字元，在 `work/world-evidence-pack`）會剛好卡在 259 字元上限。建議主人開啟長路徑支援，並設定 `git config core.longpaths true`。

## 二、A：兩個素材資料夾

### A1 `素材提取`（`D:/Download/FINAL FANTASY XIV TC/素材提取`，共 178.3 GB、102,854 檔）

| 子項 | 大小 | 分類 | 說明 |
|---|---|---|---|
| remake/ | 84.7 GB、86,850 檔 | **沒有引用**（只有 docs/progress.md、data/jobs/totorak-enemy-presentation-audit.json 的字串提到） | 舊版專案，見下 |
| ffxiv/ | 50.6 GB | 只有舊工具會讀 | 基礎遊戲的解出封包（zip＋csv）。nj4h96 的來源。`tools/asset_catalog.py`、`audit_assets.py`、`build_asset_inventory.py` 經 `config/project.json:source_export` 讀它與 `resource-paths.csv` |
| ex1～ex5/ | 5.2＋7.2＋8.4＋9.6＋10.4 GB | 只有舊工具會讀 | 資料片解出封包，同上 |
| movies/ | 2.0 GB | 沒有引用 | Bink2 原檔，程式沒有讀它（原版用戶端自己讀安裝目錄的 movie） |
| named_tables/（exd） | 178 MB、15,622 檔 | **只有「資料產生器」會讀（非執行時）** | 現行路線的資料來源 |
| PNG圖示、export_*.py、各 json／md | <1 MB | 沒有引用 | 說明與提取腳本 |

named_tables/exd 的讀取者（file:line 為代表，全部是產生資料用，不在執行伺服器的路徑上）：
- 原版路線前端的「再生成」分支：`work/original-client-run/weather_front.py:142`（`build()`）、`level_packets.py:233`（`_regen()`）、`sheets/_s.py:5`、`sheets/build.py:11`、`sheets/gen_charamake.py:14`、`sheets/gen_level_health.py:16`。
- `tools/server/build_served_index.py:33`、`build_travel_index.py:30`，`tools/original-client/{build_spawns,check_spawns}.py`、`travel/*`、`quests/build_range_triggers.py`。
- `tools/story/*`（12 檔）、`tools/territory/*`、`tools/store/*`、`tools/job_audit/*`（8 檔）、`tools/engine_route/prepare_*.py`（9 檔，Godot 時代）、`tools/ui/uld_*.py`。
- 共 53 個 `tools/**/*.py` 提到 素材提取。tests/、src/（C#）、`Play-Original.ps1`、`work/e14/run-suites.sh` 都不讀。
- 但測試套件會跑其中一部分產生器的「檢查」？抽樣沒有發現；仍請以「搬家後跑全套」確認（八節步驟 9）。

若移除各項會失去什麼：
- 移除 named_tables：所有資料產生器（任務、怪物、旅行、天氣、商城…）無法再生成，現有 `data/` 成品仍可用。要重建只能從 `ffxiv/*.zip` 重新解 exd，屬於「不得重做」的完整提取。
- 移除 ffxiv／ex1～ex5：nj4h96 的來源與可重建性消失；`assets.sqlite` 內 `pack/member` 欄位指向這些 zip。
- 移除 movies：沒有現行影響（遊戲讀自己的）。

`remake/` 與現行 repo 比對：
- 它是 git repo，但分支 `main` 沒有任何 commit（unborn），未追蹤 11 項；最後修改約 12/4；首層項目比現行少 `Play-Original.*`、`Play-Trial.cmd` 等。
- 用相對路徑比對：`src`（144 對 254）、`tools`（519 對 867）、`tests`、`docs`、`config`、`data`、`evidence`，舊版獨有檔案數為 0；`state` 去掉 conversion-cache 後獨有 0；`work` 獨有只有 4 個 Godot 記錄檔。內容層面：`config/project.json` 完全相同；`AGENTS.md` 不同（舊）；`state/assets.sqlite` 大小相同、內容不同（舊版 12/4，現行 12/5）。只取樣驗證，沒有全量雜湊。
- 唯一有價值的「舊版獨有」是 `state/conversion-cache` 內 27,530 檔（共 10.2 GB）：towns/npc-assets 6.7 GB（22,724 檔）、copperbell/models 1.9 GB、towns/meetings 0.6 GB、quest-gear 約 0.55 GB、story/cutscenes 0.18 GB。全部是 Godot 時代的呈現轉換快取（由 sqpack 轉出，可由 nj4h96／安裝重建，但費時）。現行路線的程式（src OriginalFront／Server／Runs、original-client-run、tools/server）沒有任何一處讀這些子目錄。
- 結論：舊 remake 可整個封存；若想保險，只挑那 10.2 GB 留下，其餘 74 GB 可刪。

### A2 `D:/Download/nj4h96`（209.3 GB、2,171,175 檔）

| 子資料夾 | 大小 |
|---|---|
| textures 106.2 GB、audio 23.7、animations 17.7、models 15.1、models_textured 15.0、raw 14.9（81 萬檔）、textures_bin 5.8、models_skinned 5.5、materials_baked 2.3、textures_slices 1.4 | 轉換成果（png／glb／ogg 等） |
| index/ 823 MB（`assets.sqlite` 全部 1,647,381 個封包成員的路徑對照）、tables 197 MB、scripts_readable 148 MB、scenes 488 MB、quests 45 MB | 查詢用 |

- 執行時讀取者：**沒有**。`src/`、`tests/`、`Play-Original.*`、`run-suites.sh`、`work/original-client-run` 都不引用。
- 只有舊工具／產生器會讀（共 53 個 tools 檔提到）：`tools/story/{build_quest_scenes,cutb_parse,crosscheck_pack_quests,build_opening_flow}.py`（`PACK = Path("D:/Download/nj4h96")`）、`tools/territory/npcs/{build_npcs,check_npcs,export_planner_layer}.py`（開 `index/assets.sqlite`）、`tools/ui/uld_export.py`、`uld_unnamed.py`；Godot 殘留 `src/Reimagined.Client/NativeBgMaterial.gd:18` 只有註解。`data/original-client/mounts/mount-actions.json` 等 JSON 內的 nj4h96 只是出處字串。
- 它是否比 素材提取 更完整：不是同一種東西。nj4h96 是「轉換後格式＋索引」，素材提取 是「原始解出封包」；兩者互補，沒有誰取代誰。現行原版用戶端路線連圖像、模型、聲音都由遊戲自己讀安裝目錄，用不到 nj4h96 的 160+ GB 轉換成品。
- 移除會失去：全部已完成的轉換與 `assets.sqlite` 索引（照規矩不得重做）、任務場景／NPC 位置／UI ULD 等產生器的輸入。其中只有 raw（14.9 GB）、tables、index、scripts_readable、scenes 與產生器相關；textures、models*、audio、animations 約 190 GB 現行路線完全不需要，但屬於「已花力氣做完的轉換」，建議保留或另外整包封存到外接碟，而不是刪除。
- 另外 `.claude/projects/D--Download-nj4h96` 有 11 MB 對話紀錄（以該資料夾當工作目錄的舊會話，應用程式擁有）。

## 三、B：repo 量測

### B1 位置與大小

`D:/Download/remake`：合計約 **242 GB／約 82 萬檔**（我的掃描 819,163 檔；Codex 242.3 GB）。git 追蹤 14,446 檔、約 **800 MB**（0.3%）；`.git` 121 MB；遠端 `origin = github.com/a7530081/FF`，目前有 529 個 commit。

| 頂層 | 大小 | 追蹤？ |
|---|---|---|
| state/ | 144.8 GB（39 萬檔） | 全部忽略 |
| work/ | 64.6 GB（15.9 萬檔） | 絕大多數忽略（`/work/*` 預設忽略，只有例外項追蹤：4,896 檔、97 MB，其中 work/codex 3,018 檔 82 MB） |
| evidence/ | 27.9 GB（2.2 萬檔） | 忽略 |
| data/ | 1.1 GB | 追蹤 8,458 檔、688 MB；其餘（story/quests、reference、ui…）忽略 |
| 根目錄 13 個 FFXIV_TW_7_3_*.zip | 約 3.9 GB | 忽略（`*.zip`） |
| tools 180 MB／tests 14 MB／src 12.5 MB（含 bin/obj）／docs 3.7 MB／config 1.6 MB | | 追蹤（約 3.5＋2.0＋3.2＋3.7＋1.7 MB） |

「大」的來源：
- `work/original-client-run/logs` **53.4 GB**（24,572 檔，絕大多數是 20 MB 的畫面截圖 PNG，如 e16-f4-*、e14-t2-*；`**/logs/` 被忽略）。這一個資料夾占整個 repo 22%。
- `state/conversion-cache` 108 GB（我的掃描，23.3 萬檔）／140 GB（Codex，38.4 萬檔；差異可能是我的掃描略過連結與無法列舉的項目，請以 Codex 數字為準，要精確再請主人在檔案總管看內容）。
- `work/world-evidence-pack` 7.3 GB、`work/engine_route` 3.7 GB、`evidence` 27.9 GB。

### B2 work/* 前 40（Codex 量測，位元組內容；全為忽略項，除非標示）

original-client-run 49.9 GB（logs 53.4 GB 為我的量法，兩者量法不同，取 logs 為主因）；world-evidence-pack 7.3；engine_route 3.7；cutb 579 MB；fullmap_probe 310；lane-rules 229；asset_formats 187；e14 136；e24 113；codex 109（追蹤 82）；e25c 108；e22 101；e25b 100；e19 98；e25d 95；e11 89；client-user 87；e16 82；e21 79；e20 79；lane-store-impl 74；e13 73；original-client-study 72（內含 venv）；engine_jobs 71；e25a 57；lane-rotations 45；e23 42；e17 42；e18 39；rollback 38；lane-store 36；e15 36；lane-duty-data-2 35；e12 29；lane-events 28；lane-store-prices 25；e10 25；job_rotations 21；lane-world-data 20；lane-mobdata 17.5 MB。另有約 25 個 `e4～e10-*-suites／jobsim／build` 類的舊套件輸出，各 10～17 MB（共約 0.4 GB）。

## 四、C：寫死路徑類別與可移植化機制

### C1 寫死的絕對路徑類別（已追蹤檔，不含 work/codex；數字為「檔案數／出現次數」）

| 類別 | 規模 | 現行會被執行的位置（代表） |
|---|---|---|
| 1. repo 位置 `D:\Download\remake`、`/d/Download/remake` | 545／893（大多在歷史的 work/e*、work/lane-*；活躍的約 25 檔） | **`work/original-client-run/run_e1.ps1:3,8,13`（Play-Original 會呼叫它，不改搬家後無法啟動）**、`run_e3.ps1:15,25`、`work/e14/run-suites.sh:4`、`work/original-front-build.sh:4`、`work/e14/netguard_selftest.py`、`netguard_table.py`、`work/original-client-run/sheets/{_s,build,gen_bnpc_models}.py`、`test_store_page.py`、`test_store_web.py`、`tools/perf/*.ps1`；5 個 `ROOT = "D:/Download/remake"`：`tools/original-client/travel/build_travel_data.py:23`、`tools/store/build_catalogue.py:23`、`work/e21/pricing/build_catalogue.py`、`work/lane-store-impl/tools/build_catalogue.py`、`work/lane-travel/tools/build_travel_data.py` |
| 2. 遊戲安裝 `D:/Download/FINAL FANTASY XIV TC`（路徑有空白） | 264／487 | `config/project.json:2-3`；上面 53 個產生器；`tools/story/build_battles.py:123`（`sqpack/ffxiv/040000.win32.index2`）；run-suites.sh 未加引號 |
| 3. 素材提取（named_tables/exd 等） | 228／449 | 見 A1 清單，含 `work/original-client-run` 6 檔 |
| 4. nj4h96 | 53／106 | 見 A2 清單 |
| 5. dotnet／NuGet／Python 家目錄 | 83／95 | `Play-Original.ps1` 已用 `$PSScriptRoot` 組 `work/engine_route/{dotnet,dotnet-home,nuget}`（可移植）；`work/original-client-study/venv/pyvenv.cfg` 內 `home=C:\Users\a7530081\AppData\Local\Programs\Python\Python312` 與 `command=…D:\Download\remake\...`（搬 venv 後 python.exe 仍可跑；`pip.exe`、`activate` 內的絕對路徑會壞，要用時重建 venv）；`run_e1.ps1:8,13` 與 `run_e3.ps1:15` 寫死 venv 的 python |
| 6. C 槽 | 23／23 | 多為說明文字（如 `tools/store/build_catalogue.py:10`）、`tools/claude/tests/test_tools.py` 的假資料；真正寫 C 槽的程式沒找到（C# 的 src 也是 0 筆寫死磁碟路徑） |
| 7. 建置產物 | 數百個 | `tests/*/obj/**`、`src/*/obj/**`（`project.assets.json`、`FileListAbsolute.txt`、`nuget.dgspec.json`）含絕對路徑，是忽略項，搬家後重建即可，不用手改 |
| 8. 目錄連結 | 2 | `work/original-client-run/game/{movie,sqpack}` junction → 安裝目錄（目標在 D 槽、不隨 repo 搬動而失效；只要不搬安裝目錄） |
| 9. 資料內出處字串 | 數百 | `data/original-client/**`、`data/jobs/**` 的 `source`／`sheetsRoot` 欄位（例：`mounts/mount-actions.json` 126 處），只是標示來源，不讀取。**不要**批次替換這些字串，會改變資料雜湊 |

相對寫法本身大多已可移植：Python 多以 `Path(__file__).resolve().parents[N]` 或 `os.path.join(HERE,'..','..')` 找根（約 60 檔），`Play-Original.ps1` 用 `$PSScriptRoot`，C# 用 `--project-root`。問題只在上表的活躍檔。

### C2 建議機制（一個設定來源、各語言一個找根小工具）

1. 找根：往上找同時有 `AGENTS.md` 與 `config/project.json` 的資料夾；環境變數 `REIMAGINED_ROOT` 可覆蓋。
2. 外部路徑解析順序：環境變數（`REIMAGINED_GAME_DIR`＝安裝目錄、`REIMAGINED_EXPORT_DIR`＝素材提取、`REIMAGINED_ASSET_PACK`＝nj4h96）→ 可選的 `config/paths.local.json`（加入 .gitignore，主人本機專用）→ 相對預設：repo 位於 `…\FINAL FANTASY XIV TC\claude` 時，安裝目錄＝上一層、素材提取＝上一層\素材提取；nj4h96 預設 `<安裝目錄>\..\nj4h96`。找不到時印出清楚錯誤，不要靜默退回舊路徑。
3. 各語言：
   - Python：新增 `tools/project_paths.py`（Codex 已有草稿 `work/codex/paths/proposed/tools/project_paths.py` 與 17 檔修補 `relocatable-paths.patch`，基準 `a55dd3f`，需合併後再套，不能覆蓋；其 `local-paths.json` 提案鍵：game_install、named_tables、asset_pack）。
   - PowerShell：`work/paths.ps1`（dot-source，吐出 `$Root`、`$GameDir`、`$Py`、`$Dotnet`），`run_e1.ps1`、`run_e3.ps1`、`tools/perf/*.ps1` 改用它。
   - sh：`ROOT=$(cd "$(dirname "$0")/../.." && pwd)`（路徑加引號，安裝目錄有空白）。
   - C#：`--project-root` 已存在；加上沒給時的往上找根＋環境變數。tests 的 csproj 以 `$(MSBuildThisFileDirectory)` 相對，已相容。
4. 要改的檔案（活躍的；歷史 work/e*、work/lane-* 不改，放進允許清單）：`Play-Original.ps1`（已相容，只加載共用腳本）、`work/original-client-run/{run_e1.ps1,run_e3.ps1}`、`work/original-front-build.sh`、`work/e14/run-suites.sh`、`work/e14/netguard_{selftest,table}.py`、`work/original-client-run/{level_packets.py,weather_front.py}`、`work/original-client-run/sheets/*.py`（6）、`work/original-client-run/test_store_{page,web}.py`、`tools/server/build_{served,travel}_index.py`、`tools/original-client/**`（約 7）、`tools/store/*.py`（約 6）、`tools/territory/**`（約 8）、`tools/story/*.py`（約 12）、`tools/ui/uld_*.py`（2）、`tools/job_audit/*.py`（約 8）、`tools/engine_route/prepare_*.py`（約 9，Godot 時代，可只加允許清單）、`tools/asset_catalog.py` 與 `audit_assets.py`（經 config）、`tools/perf/*.ps1`、`config/project.json`（把 `source_install`、`source_export` 改成相對或交給解析器）。合計約 100 檔。
5. 檢查腳本：擴充現有 `tools/claude/find_hardcoded_paths.py`，加 `--fail` 模式：掃描追蹤檔，凡出現 `[A-Za-z]:[\\/]`、`/d/`、`/c/`、`D:\Download`、`C:\Users` 且不在允許清單（`config/path-allowlist.txt`：歷史 work/e*、work/lane-*、work/codex、docs 內的歷史敘述、資料內出處字串欄位）就非零結束。把它接到 `run-suites.sh` 與 `tools/claude/precommit_report.py`，使新增的絕對路徑會在提交前被擋下。

## 五、D：「server」與「claude」各自是什麼

### D1 執行時伺服器（Play-Original 實際用到的東西）

| 項目 | 位置 | 大小 |
|---|---|---|
| 規則主機建置輸出 | `work/original-front-build/bin/Reimagined.OriginalFront/release` | 13 MB |
| .NET SDK／NuGet（本專案自帶） | `work/engine_route/{dotnet,dotnet-home,nuget}` | 約 0.73 GB＋0.61 GB |
| 協定前端 Python（zone_c、bridge_front、lobby_b、duty_*、store_* 等） | `work/original-client-run/*.py` | 數 MB |
| 用戶端副本與設定 | `work/original-client-run/{game,userdata}`（game 內 sqpack、movie 是 junction → 安裝目錄） | 約 105 MB＋3 MB |
| 資料 | `data/{original-client,jobs,territories,story}` | 約 1.1 GB（全 data/） |
| 存檔 | `state/original-client`（careers.json、lobby-characters.json） | 170 KB |
| 快取（C# 與前端執行時讀） | `state/conversion-cache/{territories,field-hunts}`＋`towns/uldah/district.json`（`Territories.cs:116,174`、`FieldWorld.cs:124`、`Program.cs:49,143`） | 約 2.7 GB＋7.7 GB |
| Python 環境 | `work/original-client-study/venv` | 約 70 MB（內嵌絕對路徑，見 C1） |
| 啟動腳本 | `Play-Original.{ps1,cmd}`（`config/project.json` 為設定） | 幾 KB |

合計約 13 GB（不含 logs）。Play-Original 的 `--project-root` 讓 C# 以專案根相對找資料，所以「server」包必須保持相同的相對目錄結構。

### D2 「Claude 的實作與測試」

`src`（含已停用的 Godot Reimagined.Client）、`tests`、`tools`、`docs`、`work/e*`、`work/lane-*`、`work/codex`（Codex 的區域）、`evidence`、`.git`；工具鏈 `work/engine_route`（dotnet）與 venv 其實兩邊都要。

### D3 重要糾纏（為什麼不建議現在硬拆）

- 同一份 `data/`、`state/conversion-cache`、`work/engine_route/dotnet` 被伺服器執行與開發建置共用；`Play-Original.ps1` 在 dll 不存在時會就地建置 `src`。
- `work/original-client-run` 同時放執行時前端（server）與它的 70 多個測試（claude）。
- 前端有少量 `ROOT/tools/job_audit` 相依（`weather_front.py`、`level_packets.py` 的再生成分支）。
- 因此「server」要做成可獨立執行包，必須先做發佈腳本並在乾淨目錄實測（`--project-root` 指到包內，跑前端測試子集），這是工作量，不是搬資料夾。

## 六、E：C 槽上與本專案有關的東西

只列資料夾名稱與大小；沒有讀取任何內容、設定或憑證。

| 位置 | 大小 | 是什麼 | 可否搬 | 搬了會怎樣 |
|---|---|---|---|---|
| `C:\Users\a7530081\.claude\projects\D--Download-remake` | 1.32 GB（對話紀錄 .jsonl 160 MB＋工作階段資料夾 1.16 GB＋memory 15 檔近 0 MB） | Claude 應用程式擁有的記錄與記憶；資料夾名由工作目錄路徑換算（`D--Download-remake`） | 不建議搬；由應用程式管理 | repo 換位置後，應用程式會以新名字（例如 `D--Download-FINAL-FANTASY-XIV-TC-claude`）建立新的空資料夾，記憶不會自動帶過去，舊對話無法從新位置接續 |
| 其中 `memory/`（MEMORY.md 與 14 個主題檔） | 數十 KB | 使用者記憶（AGENTS.md 指向） | **要複製**：搬家後把這 15 個 .md 複製到新鍵資料夾的 `memory/`（應用程式的資料夾，請由主人或在新工作目錄下第一次開啟後做） | 沒複製就等於失憶；舊的留著當備份 |
| `.claude\projects` 其他：D--Download-DNF 2.8 GB、D--Download-nj4h96 11 MB、`…-FINAL-FANTASY-XIV-TC-----` 與 `D--Download-FF--` 近 0 | | 其他專案／目錄的舊會話 | 與本專案無關／應用程式擁有 | |
| `.claude\{uploads 106 MB, file-history 9 MB, plugins 4 MB, backups 1 MB, …}` | 約 120 MB | 應用程式擁有 | 留給主人／應用程式 | |
| `AppData\Local\Temp\claude\…`（`s` 571 MB、bash-edit-diff 8 MB 等） | 約 0.58 GB | 本次與其他工作階段的暫存、背景工作輸出 | 不用搬，應用程式自動清理 | 工作階段執行中不可刪 |
| `C:\Users\a7530081\.nuget\packages` | 633 MB | 一般 dotnet 預設的全域 NuGet 快取 | 本專案腳本改用 repo 內 `work/engine_route/nuget`（`NUGET_PACKAGES`），這份屬舊的／其他用途；可視為可清除的快取 | 只影響沒設環境變數的手動 dotnet 指令 |
| `AppData\Local\NuGet\v3-cache` | 96 MB | 同上 | 同上 | |
| `C:\Users\a7530081\.dotnet` | 約 0.2 MB | dotnet 遙測／廣告快取 | 不用管 | |
| `AppData\Roaming\Godot\app_userdata` | 173 MB | Godot 用戶端時代的執行紀錄與著色器快取 | 現路線不用，可視為歷史垃圾（由主人決定） | 無 |
| `AppData\Roaming\NuGet\NuGet.Config` | 極小 | NuGet 設定 | 不動 | |
| `C:\Users\a7530081\AppData\Local\Programs\Python\Python312` | 本盤點未量 | venv 的 base Python（`pyvenv.cfg` home） | 不要搬 | venv 失效，需重建 |

repo 內沒有程式寫進 `%APPDATA%`／`%LOCALAPPDATA%`；遊戲用戶端副本的使用者資料在 repo 內 `work/original-client-run/userdata`。所以「C 槽項目搬進 claude 資料夾」實際可做的只有：記憶檔複製、（可選）清理 NuGet／Godot 殘留。應用程式擁有的紀錄與暫存請留給主人處理。

## 七、F：風險

1. git：搬動 working tree 後 `.git` 跟著走，遠端不受影響；不要在搬的過程中讓 Codex 在 work/codex 寫入（同一資料夾）。推送前先確認 `git status --porcelain` 在搬前後一致。
2. 正在跑的東西：目前有 1 個 dotnet 程序、其他代理正在跑測試；搬家前必須全部停止（`Get-Process` 看 `D:\Download\*` 下的程序、埠 54994～54996）。
3. 其他代理與文件引用舊路徑：docs 與 AGENTS.md 內有大量 `D:/Download/remake`（歷史描述，不影響執行，但代理會照字面去讀）。搬完要更新 AGENTS.md 的路徑與記憶。
4. 規則：安裝資料夾視為唯讀（見一、5）。
5. 存檔：`state/original-client/*.json`（含 `.lock`、`.previous`）。搬前備份，並確認沒有 `.lock` 屬於仍在跑的程序。
6. 路徑長度：見一、6；另外 `D:\Download\FINAL FANTASY XIV TC\claude` 含空白，所有腳本需加引號（`run-suites.sh` 的 `cd $ROOT` 未加引號）。
7. junction：用 `Move-Item` 或檔案總管的同磁碟「移動」＝改名，連結保持為連結；`robocopy /MIR`、`xcopy`、`Copy-Item -Recurse` 會跟進連結或失敗，不可用。
8. 磁碟：D 槽剩 281 GB，同磁碟改名不佔空間；若選方案 B（複製執行包）需要約 13 GB 額外空間。
9. 工具鏈：venv 內 `pip.exe`／activate 的絕對路徑搬後失效；`obj/` 要重建（每個 csproj 第一次 build 會重新產生，且 `Play-Original.ps1` 在 dll 不存在時才建置，搬後最好手動重建一次）。

## 八、方案比較與建議

| | 做法 | 工作量 | 風險 |
|---|---|---|---|
| **A（建議）** | 先可移植化＋清理；之後整棵 repo 在同磁碟改名搬到 `…\FINAL FANTASY XIV TC\claude`；`server` 維持空，等發佈腳本做好再放執行包 | 可移植化約 1～2 天（約 100 檔，機制單純）＋搬動數分鐘 | 低～中：主要風險是漏改的寫死路徑與長路徑；可完整回復 |
| B | A 加上「發佈腳本」，把 D1 的內容（約 13 GB）複製進 `server`，執行時用包內相對結構；claude 資料夾放開發樹 | 再加 2～4 天（相依盤點、包內測試、更新流程） | 中：兩份 data／快取會分叉，容易搞混哪份是最新；Play 要選包還是開發樹 |
| C | 不搬；只清理與封存（刪 logs、舊 remake、Godot 殘留、舊套件輸出） | 半天 | 低；省下約 60～130 GB，但路徑仍寫死 |

建議：先做 C 的清理（因為它也讓 A 更快更安全），接著 A；B 當作之後再議。

### A 的執行步驟（依序）

1. 主人書面放寬「安裝資料夾唯讀」對 `server`、`claude` 的限制，寫進 AGENTS.md；通知 Codex 與其他代理暫停寫入。
2. 停掉一切：遊戲、`Reimagined.OriginalFront`、Python 前端、跑中的測試；確認 54994～54996 埠空、`Get-Process` 無 `D:\Download\*` 下程序；備份 `state/original-client`（用 `tools/claude/backup_save.py`）。
3. 先在原位置完成可移植化（C2），提交一個 commit；跑 `run-suites.sh` 全套與新的 `find_hardcoded_paths.py --fail`，通過才繼續。這樣舊位置仍可用，回復簡單。
4. 清理（H 節）中確定的項目；記下 `git status --porcelain | sha1sum` 與檔案數作為基準。
5. 開啟長路徑：`LongPathsEnabled=1`（需系統管理員與重新開機）、`git config core.longpaths true`。
6. 搬動：`claude` 目前是空資料夾；主人把它移除或用 `Move-Item D:\Download\remake\* …\claude\`（含隱藏的 `.git`、`.gitignore`）。同磁碟＝改名，不複製。`remake` 空殼留給主人處理。
7. 複製記憶：把舊鍵 `…\.claude\projects\D--Download-remake\memory\*.md` 複製到以新工作目錄開啟後出現的新鍵資料夾。
8. 在新位置設定 `REIMAGINED_ROOT`（若解析器找不到時才需要）、必要時建立 `config/paths.local.json`；重建 `obj`；venv 若 `pip` 壞了再建。
9. 驗證：(a) `git status --porcelain` 與步驟 4 一致、`git fsck`；(b) `run-suites.sh` 全套（含 .NET 與 Python 測試）；(c) `Play-Original.cmd` 實機走一次登入到進場，並看 `logs\conn-watch.log` 沒有非本機連線；(d) `find_hardcoded_paths.py --fail`；(e) 存檔檔案雜湊與備份一致。
10. 更新 AGENTS.md、docs 內的位置說明與記憶；通知代理新的根。

回復：同磁碟改名可逆；把檔案改回 `D:\Download\remake` 即可（因為步驟 3 的修改在新舊位置都能用，不需要還原程式碼）。若搬後才發現問題，保留的 `memory` 舊鍵與備份存檔仍在。

## 九、H：repo 內可清理清單（與搬不搬家無關；全部由主人決定，我沒有動任何東西）

| 項目 | 大小 | 追蹤？ | 備註 |
|---|---|---|---|
| `work/original-client-run/logs` | 53.4 GB（24,572 檔，多為 20 MB PNG 截圖） | 否（`**/logs/`） | 最大的單一項。先確認 docs 引用的驗收截圖，其餘封存到外接碟或刪除 |
| 根目錄 13 個 `FFXIV_TW_7_3_*.zip` | 約 3.9 GB | 否 | 內容已解到 `work/world-evidence-pack`（記憶註記），zip 可封存 |
| 舊套件輸出：`work/e4-checks-build、e5-*、e6-*、e7-*、e8-*、e9-*、e10-suites／jobsim／combat2、e8-front-test、e8-form-old…`（約 25 個，各 5～17 MB） | 約 0.4 GB | 否 | 舊階段的建置與測試輸出，沒有現行引用；owner 說的 w-* 目錄在 repo 內找不到，推測指這些 |
| `state/conversion-cache`（除 territories、field-hunts、towns/uldah） | 約 90～125 GB | 否 | Godot 時代的呈現快取（job-trials 15.7、story-battles 15.4、town-npcs 14.5、towns 14.4、shared 19.5、creation 5.9、sastasha 5.8、territory-monsters 3.9…）。現路線執行時不讀；但重建很貴。建議封存而非刪除，而且先確認 tools/story 等產生器沒有讀（Codex 的候選清單也把它列為「待確認」） |
| `state/{server-checks 1.0 GB, asset-audit 1.1 GB, reference-pack 0.7 GB, test-work 0.47 GB, encounter-ai-pack 0.5 GB, side-bridge-build 65 MB, original-client-runs 74 MB}` | 約 4 GB | 否 | 測試與審查產物；每項刪前請先確認有沒有被測試讀 |
| `work/engine_route/godot`＋`godot.zip`＋兩個 dotnet-sdk zip＋`dotnet10*`／`dotnet8-home` | 約 1 GB | 否 | Godot 已停工；**不要動** `dotnet`、`dotnet-home`、`nuget`（Play-Original 與測試要用） |
| `work/cutb 579 MB、fullmap_probe 310 MB、client-user 87 MB、rollback 38 MB、asset_formats 187 MB` | 約 1.2 GB | 否 | 歷史工具輸出；cutb 仍被 `tools/story/cutb_parse.py` 與 docs 引用，先別動 |
| Godot 殘留：`src/Reimagined.Client`、`Play.cmd`、`Play-Trial.cmd`、`tools/Start-LocalGame.ps1`、`tools/Check-Client.ps1`、`tests/client/**` | 約 2～3 MB | 是 | 不佔空間，不建議為了瘦身而刪；可移到 `legacy/` 並不影響路線 |
| `work/codex` | 109 MB（追蹤 82 MB、3,018 檔） | 是（已進 git） | Codex 的輸出被提交進 repo；是否要留在 git 請主人決定，與搬家無關 |
| `bin/`、`obj/`、`__pycache__`（含 Codex 列的 6 個 .pyc、`domain-checks.json`） | 小 | 否 | 可重新生成 |
| `evidence/` | 27.9 GB | 否 | 驗證證據，不是垃圾；若空間不足可整包封存到外接碟，保留索引 |
| `素材提取/remake`（repo 外） | 84.7 GB | 它自己的空 git | 見 A1 |

預估：只清 logs＋zip＋舊套件輸出，可立即省約 57.7 GB 且風險最低；搬到外接碟封存 conversion-cache 與舊 remake，再省約 170 GB 以上，但需主人決定。

## 十、尚未驗證的部分

- 我沒有做全量雜湊比對（只有首層與相對路徑比對，加幾個檔案的 cmp）。
- 沒有確認 `state/conversion-cache` 除 territories／field-hunts／uldah 之外是否被某個 Python 測試讀；刪除前請以「搬到旁邊再跑全套」代替直接刪。
- 沒有實際搬家、沒有套用 Codex 的修補、沒有啟動遊戲；所有「搬後可啟動」都是推論，尚待八節步驟 9 驗證。
- 兩個大型掃描（du 類）被我中途停掉，改用自己的唯讀掃描腳本（放在 `C:\Users\a7530081\AppData\Local\Temp\claude\scr`，repo 外），所以 state/conversion-cache 的兩種大小請以 Codex 數字為準。
