# 測試稽核（work/e27/test-audit.md）

唯讀稽核。資料來源：`work/e26/w-live2/logs`（上一次完整跑，檔案時間）、`work/e14/run-suites.sh`、原始碼 grep。
在 scratch（`C:/Users/a7530081/AppData/Local/Temp/e27scratch`，私有 artifacts）另外量了 Server.Checks 的分組時間（見第 2 節）。沒有改任何既有檔案、沒有啟動遊戲或伺服器（Server.Checks 只跑了不開 HTTP 的 in-process 旗標）。
標記：MEASURED=量到；DERIVED=由量到的數字推算；INFERRED=推測。

## 0. 結論（先看這裡）

1. 全套 41 分鐘裡，**Server.Checks 23.7 分**＋JobSim 四項 7.0 分＝30.7 分（75%）。Server 的 23.7 分裡，**劇情走查（story_）18.6 分**、城鎮（town_）1.5 分、HTTP 部分 1.9 分，合計 22.0 分是舊 Godot 路線專用；territory／field／pacing／limit 只占 1.6 分。（分段時間來自上次那次跑自己的資料夾 `state/server-checks/d15d4254…/` 內各階段子資料夾的檔案時間，MEASURED，見第 2 節。）
2. 原版用戶端路線的 `Reimagined.OriginalFront` 完全沒有引用 `StoryQuestHost`、`TownPresence`、`AuthorityHost`、`TerritoryTravel`（grep 見第 3 節），所以這三個群組現在保護不到目前路線。前端真正用的是 `FieldWorlds`、`TerritoryCatalog`、`PlayerStatPipeline`、`FieldMonsterHpV3`、`SetQuestSpawns` 等。
3. 沒有再保護目前路線的測試時間：Server story 18.6＋town 1.5＋HTTP 1.9＋golden 3.2＝**約 25.2 分鐘**（上次全跑的 61%）。另有 rotation／roles／starters 3.8 分不確定（偏舊，見下）。
4. `golden`（3.2 分）程式本身沒有斷言（只寫 6 MB 檔，`Golden.cs:104`；run-suites 無比對步驟）。但歷史上被當成**人工逐位元組比對的基準**（`docs/progress.md:1024`、`:1077` 寫「與前一輪逐位元組相同」；現在的輸出與 12-09 的 `work/e25d/suites/logs/golden.txt` 相同，與 12-07 的 e14 不同）。所以它是「人工比對的快照」，不是「從不比對」。它以 Roguelike build 展開（`Golden.cs:54`）、走全技能路徑，不是前端路徑。建議從例行跑移走，改成存雜湊自動比對後放 FULL 選用。
5. `rotation／roles／starters`（3.8 分）會與凍結檔比對，但用 `FullKit`＋預設 `CombatRules`（`SpecRotations=false`，`Contracts.cs:113`），沒有設 `OriginalKit`；前端是 OriginalKit（`Program.cs:171`）＋SpecRotations 預設開（`Program.cs:295`）。所以它們凍結的是舊 planner，不是目前路線的自動輪替。這是缺口，不是節省點。
6. 建議的層：**FAST 約 4 分（無競爭）至 6 分（有其他程序競爭）**；**FULL（FAST＋rotation／roles／starters 並行）約 4–6 分牆鐘、CPU 多約 4 分**；**LEGACY（故意不例行）約 24 分**；原本 `all` 41 分。（根據是上面實際用的旗標，見 4.5 的 diff；沒有實跑過這份新腳本。）
7. 順帶發現：`test_bridge.py` 讀的 `work/original-front-build/…/Reimagined.OriginalFront.dll`（`test_bridge.py:13`）是 12-12 14:49 建的，**比至少 10 個原始檔舊**（`QuestHost.cs`、`QuestTrial.cs`、`ClientQuests.cs`、`RunService.Quests.cs` 等較新），所以它在驗證過期的程式，不是 run-suites 剛建好的那份。MEASURED。

## A. 每個測試的白話目錄（全套會執行的每一項）

說明：「次數」＝上次全跑的檢查數；「時間」＝上次全跑的牆鐘時間（檔案時間差）。「抓得到的真實錯誤」是指它壞掉時代表什麼。

### A1. .NET 檢查專案

| 項目 | 白話：它驗證什麼 | 次數 / 時間 | 能抓到的真實錯誤 |
|---|---|---|---|
| Combat.Checks | 戰鬥模擬的規則是否正確：詠唱與硬直、技能效果（補血、護盾、DoT、位移）、坦克仇恨與減傷、治療者選擇、怪物範圍攻擊與機制、極限技、走路碰撞。 | 120 / 71 秒 | 技能傷害或詠唱時間算錯、坦克不嘲諷、治療者亂補、範圍判定偏掉。其中少數（草稿技能、三種 build、獨立草稿）屬已取消設計。 |
| Runs.Checks | 角色存檔與進度：升級晉升、外觀、結算只發一次獎勵、存檔損毀偵測、背景寫入在程序被殺後仍能重放。另有一大塊是 Roguelike 的選項／重抽／進化／中場試煉。 | 36（1 失敗）/ 13 秒 | 存檔壞掉、獎勵重複發放。上次失敗的是 `deferred_writer_survives_process_kills…`（殺程序時序，見 B6）。 |
| JobEngine.Checks | 各職業技能資料：每個職業 1–100 級技能是否在表上的等級開放、任務鎖的技能是否在任務完成後才開、各等級威力是否與 TC 表一致、各職業 Lv1/30/50 的腳本戰鬥能打完。 | 55 / 73 秒 | 技能等級／任務鎖資料錯、某職業打不動。後面少數（草稿選項合法性）屬已取消設計。 |
| JobQuests.Checks | 各職業的職業任務編號與其解鎖的技能（PLD、MNK…PCT 共 22 職）資料對不對。 | 23 / 15 秒 | 職業任務對錯編號、技能沒被正確任務鎖住。目前路線用「擁有技能＝等級＋特性＋職業任務」，所以相關。 |
| Domain.Checks | 舊「領域層」：法力預扣、守勢、反擊、持續狀態、離線／多人控制權。 | 19 / 0.3 秒 | 只護 `src/Reimagined.Domain`；沒有任何 src 專案引用它（見第 3 節），目前路線不會碰。 |
| Server.Checks | 看第 2 節的分段。原版路線用到的是 territory 資料服務、野外世界（怪物生成、仇恨、追擊、回巢、同伴、飛行／坐騎）、戰鬥節奏（Lv5/10 單挑 10–20 秒擊殺）；其餘是舊路線的劇情鏈、城鎮走路、HTTP/WebSocket 遊戲 API。 | 113（1 略過）/ 23 分 43 秒 | 野外怪物不追、不回巢、擊殺時間離譜；舊路線的部分抓不到目前路線的錯。 |
| Items.Checks | 背包與物品：加物品會堆疊、雙手武器旗標、裝備欄規則。 | 56 / 約 10 秒 | 物品堆疊、裝備位置錯誤。 |
| Quests.Checks | 接任務到回報的規則：32 個可玩任務的接取條件、計數器、完成與獎勵。 | 56 / 約 11 秒 | 任務接不到、計數器位元錯、獎勵不發。 |
| Travel.Checks | 傳送與坐騎：以太之光、換區線、坐騎可用地圖、費用。 | 31 / 約 12 秒 | 傳到錯地圖、坐騎在不該騎的地方能騎。 |
| Duty.Checks | 副本流程：Sastasha 等六個副本的報名、入場、頭目、通關、寶箱、離開。 | 11 / 約 4 秒 | 副本流程斷掉、人數編成錯。 |
| Store.Checks | 商城目錄：品項數量、名稱與 TC 一致、每個商品有解鎖、套裝配對。 | 23 / 約 8 秒 | 商城品項缺漏或名稱錯。 |
| IntroTour.Checks | 七個「冒險者入門」任務（以太之光導覽）的表與開關。 | 14 / 約 5 秒 | 導覽任務計數器錯。 |
| QuestTrial.Checks | 「試玩任務」開關：預設不影響正式目錄、開啟時才合併。 | 13 / 約 2 秒 | 試玩資料漏進正式任務。 |
| QuestRange.Checks | 任務範圍事件表（91 列）與開關。 | 10 / 約 3 秒 | 走進範圍沒觸發或誤觸發。 |
| RoomWarp.Checks | 室內房門傳送表（16 扇門）：目的地存在且站在碰撞面上。 | 11 / 約 3 秒 | 進房門被傳到牆裡。 |
| StationTrial.Checks | 站點試玩任務開關與敵人事件。 | 11 / 約 3 秒 | 試玩關閉時仍出怪。 |
| TradeMulti.Checks | 多件交付任務（`trade-multi`）。上次全跑時還沒有，是新增。 | 未列入上次紀錄 | 交付多物品的任務卡住。 |
| Geometry.Checks | 幾何函式（在 tests 內，run-suites 沒跑它）。 | 不在全套 | — |

### A2. JobSim（4 個子命令，同一個程式）

| 子命令 | 白話：它驗證什麼 | 次數 / 時間 | 差異代表什麼 |
|---|---|---|---|
| golden | 把每個「build」×職業×等級×情境（共 736 個）跑一次戰鬥並把事件寫成 `golden.txt`（6 MB）。程式與 run-suites **都不比對**，只要不丟例外就過；但以往由人逐位元組比對前一輪（`docs/progress.md:1024`），12-12 的輸出與 12-09 的 `work/e25d/suites/logs/golden.txt` 完全相同、與 12-07 的 e14 不同。**這是凍結輸出的人工比對基準。** | 736 / 3 分 9 秒 | 差異＝戰鬥模擬輸出變了（任何職業、任何等級的施放順序、傷害、狀態）。有用的回歸偵測，但走 Roguelike build 的舊路徑（全技能、預設規則），不是前端的 OriginalKit／SpecRotations 路徑；差異要靠人判斷是否為刻意改動。 |
| rotation | THM／BLM 12 個情境的輪替，與 `tests/Reimagined.JobSim/rotation-golden.txt` 逐字比對，並斷言不閒置 GCD、火冰切換足夠。**凍結輸出比對。** | 12 / 44 秒 | 差異＝輪替改變了。若是刻意改，要 `--update`；若不是，就是 planner 回歸。但它不走前端用的路徑（見結論 4）。 |
| roles | 坦克／治療／輪廓職業 26 情境，與 `roles-golden.txt` 比對。**凍結輸出比對。** | 26 / 1 分 45 秒 | 同上。 |
| starters | 格鬥家／槍術／盜賊／秘術等 27 情境，與 `starters-golden.txt` 比對，並檢查可招募。**凍結輸出比對。** | 27 / 1 分 17 秒 | 同上。 |

### A3. OriginalFront 自我測試

| 項目 | 白話 | 次數 / 時間 | 能抓到的錯誤 |
|---|---|---|---|
| `OriginalFront --self-test` | 目前路線的規則主機本體：怪物技能與血量、玩家數值、野外戰鬥、任務封鎖、副本、開場與離場、道具欄、傳送、商城。是整個目前路線最貼近真實的 .NET 側檢查。 | 144 / 2 分 18 秒 | 前端與規則端對不上、任務／副本流程斷掉。 |

### A4. Python 前端測試（`work/original-client-run/test_*.py`，上次共 53 個檔，約 3 分 24 秒）

以下依領域分組。全部都是目前路線（前端 `bridge_front`／`zone_c`／各封包模組），皆只驗證封包位元組與流程邏輯，沒有真用戶端。

| 領域 | 檔案 | 次數 | 時間 | 白話與能抓到的錯誤 |
|---|---|---|---|---|
| 連線與角色 | test_bridge、test_charamake、test_lobby_b、test_zone_c、test_e3 | 約 300 | 約 105 秒（bridge 43、e3 31、charamake 21） | 連線、大廳、選角、區伺服器的封包組得對不對；規則主機接上前端能不能一路走通。會抓到：登入／選角卡住、封包長度錯。 |
| 戰鬥與命中 | test_hit_timing、test_e24_timing、test_e20_front、test_e19_front | 約 170 | 約 10 秒 | 技能出手時機、傷害數字出現時機、物品使用、HP 初始值。 |
| 任務／事件 | test_event_flow、test_event_hooks、test_event_packets、test_quest_trial、test_quest_battle_result、test_scene_*、test_range_flow、test_room_warp、test_station_flow、test_intro_tour、test_live_replay、test_e26_fix、test_e26_live2、test_trade_multi（新） | 約 650 | 約 35 秒 | 接任務到回報的事件序列、過場、範圍觸發、房門、站點；`test_live_replay` 把擁有者實測封包重放，是最接近真實回歸的一支。 |
| 開場 | test_opening、test_opening_enter、test_opening_exit | 約 140 | 約 12 秒 | 開場區域進入與離開的時序。 |
| 副本 | test_duty_director、test_duty_finder、test_duty_flow、test_duty_front、test_duty_sastasha、test_duty_wire | 約 140 | 約 12 秒 | 副本導演、找人配對、通關流程。 |
| 道具欄與商城 | test_inventory_*（3）、test_store_flow／hooks／page／web | 約 390 | 約 20 秒 | 背包封包、商城頁。 |
| 商城視窗 | test_store_host、test_store_overlay | 53（3 失敗，exit 1） | 約 24 秒 | 開 Edge／WebView2 視窗跟隨假遊戲視窗。**會真的開桌面視窗**。上次基準失敗，原因是假視窗不在前景（handover 3.2）。 |
| 旅行／世界 | test_travel_*、test_mount_actions、test_world_e19、test_e17_flight、test_e15、test_e13_aids | 約 200 | 約 15 秒 | 傳送、坐騎、飛行、天氣。 |
| 其他 | test_gauge_packets、test_level_packets、test_codex_cutscene、test_inventory_* | 小 | 1 秒內 | 量表／等級封包位元組。 |
| 資料檢查 | `check_travel_data.py`、`check_duty_data.py` | — | 約 6 秒 | 旅行與副本資料表自洽。 |

## 1. 上次完整跑的時間表

來源：`work/e26/w-live2/logs` 檔案時間（MEASURED）。起點約 18:15:25（第一份 build 記錄 18:15:33），終點 18:56:29 → 約 41 分鐘。

| 順序 | 步驟 | 結束時間 | 耗時 |
|---|---|---|---|
| 1 | 建置 Combat/Runs/Domain/JobEngine/JobQuests/Server 檢查＋JobSim＋OriginalFront（9 次，每次獨立 `dotnet build`，`-m:1`，已是暖建置） | 18:15:46 | 約 20 秒 |
| 2 | Combat | 18:16:56 | 71 秒 |
| 3 | Runs | 18:17:09 | 13 秒（1 失敗） |
| 4 | JobEngine | 18:18:23 | 73 秒 |
| 5 | JobQuests | 18:18:38 | 15 秒 |
| 6 | Domain | 18:18:38 | 0.3 秒 |
| 7 | **Server** | 18:42:21 | **23 分 43 秒**（程式自報 1422.5 秒） |
| 8 | JobSim golden | 18:45:30 | 3 分 9 秒 |
| 9 | rotation | 18:46:14 | 44 秒 |
| 10 | roles | 18:47:59 | 1 分 45 秒 |
| 11 | starters | 18:49:16 | 1 分 17 秒 |
| 12 | 建置 12 個 lane 檢查專案 | 18:49:46 | 30 秒 |
| 13 | Items…StationTrial（10 個 lane 檢查，序列） | 18:50:47 | 約 61 秒 |
| 14 | OriginalFront `--self-test` | 18:53:05 | 2 分 18 秒 |
| 15 | Python 53 支（序列） | 18:56:29 | 3 分 24 秒 |

合計：Server 23.7＋JobSim 7.0＋自我測試 2.3＋Python 3.4＋其他 .NET 約 4.6（Combat 1.2、JobEngine 1.2、lane 1.0＋建置 0.8、Runs/JobQuests 0.5）≈ 41 分。

run-suites.sh 的結構（`work/e14/run-suites.sh`）：
- **全部序列**，沒有任何 `&`／`wait`。
- 建置：6＋1＋1 個專案各自 `dotnet build ... --artifacts-path $OUT -m:1 -p:BuildInParallel=false`（第 33–36 行區段），之後 lane 檢查另外再各自建置 12 個（第 47 行迴圈）。每次都會重新解析 Server／Runs／Combat 的參考；暖建置每個約 1–4 秒、Server 10 秒、OriginalFront 8 秒（`build-*.log` 的「經過時間」），所以**建置不是瓶頸**（約 50 秒／41 分），冷建置才會明顯。
- 逾時：Server 3600 秒、其餘 1200–2400 秒。
- 檢查結果只靠 `$S`（summary.txt）一個檔 `>>` 追加。
- 會被設定的環境變數：`FFXIV_SERVER_CHECKS_SKIP_WALK=1`（略過 30 分鐘劇情走查）、`FFXIV_SERVER_TEST_DLL`（HTTP 部分用的 Server DLL）。

## 2. Server.Checks 的分組時間

`run-Server.log` **沒有逐項耗時**（只有 PASS 行與最後的 JSON；JSON 裡的 `seconds` 是模擬秒數，例如 town_walk 的 44.2，不是牆鐘）。我用兩個證據補上：

1. **上次那次跑自己的資料夾** `state/server-checks/d15d425413c742cb8dea80ce587a57cf/`：每個階段一個子資料夾，每個子資料夾內的存檔有建立與最後寫入時間（run 起點 18:18:38、終點 18:42:21）。這是**上次全跑**的真實分段（MEASURED）：

| 階段 | 開始→結束 | 牆鐘 | 檢查數（log 前綴） | 前端是否用到 |
|---|---|---|---|---|
| territory | 18:18:40→18:18:57 | 17 秒 | 11 | 部分：`TerritoryCatalog` 被前端大量用；傳送／飛艇依賴 `TerritoryTravel`（只 AuthorityHost 用） |
| town | 18:18:57→18:20:25 | 88 秒 | 16 | 否：`TownPresence` 沒被前端引用 |
| field | 18:20:26→18:21:42 | 77 秒 | 約 26 | 是：`FieldWorlds` 是前端核心 |
| pacing | 18:21:43→18:21:46 | 3 秒 | 約 12 | 是：`FieldMonsterHpV3` |
| story | 18:21:46→18:40:22 | **1116 秒（18.6 分）** | 18（走查略過，故 17 通過＋1 略過） | 否：`StoryQuestHost` 沒被前端引用（少數碰 `SetQuestSpawns`，見 3.2） |
| limit | 18:40:22→18:40:24 | 2 秒 | 約 3 | 不確定 |
| HTTP 部分 | 18:40:25→18:42:21 | 116 秒 | 約 30 | 否：舊 `AuthorityHost` API |

加總 1419 秒，與程式自報 1422.5 秒一致。（town 與 field 開始時間重疊的 1 秒是資料夾建立順序。story 資料夾內最早的檔案 18:20:36 是複製真存檔時保留的舊時間，不是階段起點。）

2. **scratch 重跑**（私有 artifacts，沒有改程式；機器上同時有其他 agent 的 .NET 程序，牆鐘比上次慢約 1.4–1.7 倍，只能看相對大小）：
   - 不含 story 的 in-process 群組（`SKIP_STORY=1 IN_PROCESS_ONLY=1`）整組 261–284 秒（上次 187 秒）。
   - story（`ONLY_STORY=1 IN_PROCESS_ONLY=1`）整組 1859 秒（上次 1116 秒）；PASS 行是逐項即時印出的，但我當時只量到整組，**story 逐項耗時沒有量到**（要重跑約 30 分鐘；建議靠 4.4 的 Stopwatch 改動）。
   - HTTP 部分依限制**沒有實跑**（需開 17449 埠的伺服器），以上述資料夾時間為準。

**Top 20 最慢單項（不含 story、不含 HTTP；scratch 逐行時間戳，有競爭；數字是「該 PASS 行與前一行之間的時間」，包含該群組開頭的靜默準備）：**

| 秒 | 檢查 |
|---|---|
| 91.8 | field_snapshot_size_and_tick_cost |
| 55.6 | town_130_to_131_transfer_and_return_through_paired_pop_ranges |
| 32.0 | town_spawn_is_the_safetown_spawn_mapped_through_the_district_frame（含 town 群組載入） |
| 7.5 | field_regional_graph_reseeds_for_a_requester_outside_a_pocket_flood |
| 7.4 | territory_airship_warp_to_limsa_with_the_66064_pass |
| 3.7 | field_long_walk_on_real_collision_with_per_tick_territory_move |
| 3.5 | town_walk_from_spawn_to_130_exit_2377056_via_town_move |
| 2.5 | （pacing 的 `kill-time estimate THM Lv1` 輸出行，含 pacing 準備） |
| 2.5 | territory_airship_warp_to_limsa_charges_120_gil |
| 2.2 | territory_settle_after_stopping_mid_descent_saves_the_landing |
| 2.2 | field_activation_radius_limits_simulated_monsters |
| 2.1 | field_entry_by_walking_into_uldah_exit_2377075_arrives_at_the_paired_140_poprange |
| 2.0 | town_walk_from_spawn_to_130_exit_2377075_via_town_move |
| 1.9 | town_walk_…_2377071 |
| 1.8 | town_walk_…_2377068 |
| 1.7 | field_mount_ground_speed_and_bounded_flight |
| 1.7 | town_walk_…_2377078 |
| 1.6 | town_walk_…_2377064 |
| 1.6 | town_position_persists_across_a_run_service_restart |
| 1.4 | territory_exit_walk_141_to_145_on_original_collision |

上述 scratch 前綴合計（秒，有競爭）：field 124、town 103、territory 16、pacing 約 16。**story 與 HTTP 沒有逐項資料**；story 的每一項都是完整 tick 模擬，我在 scratch 輪詢時看到單項可超過 10 分鐘（這是有競爭下的觀察，不是定論），所以 18.6 分裡的分配未知。

依前綴計數（上次 log 的 PASS 名稱）：field 38、story 18、town 16、territory 11、其餘（HTTP 與 e2x）約 30。

## 3. 相關性：目前路線實際用到什麼

### 3.1 OriginalFront 對三個規則庫的引用（grep 結果）

`src/Reimagined.OriginalFront/*.csproj` 引用 Server、Runs、Combat。用名稱掃描 `OriginalFront/*.cs` 對各庫公開型別的出現次數：

- **Server**：`FieldWorlds`（19 次，`Program.cs`）、`TerritoryCatalog`（10）、`FieldTerritory`（9）、`PlayerStatPipeline`（8）、`FieldWorldView`（6）、`Reach`（5）、`EncounterSet`（4）、`PlayerStatsResult`（4）、`RecommendedGear`、`EncounterSettings`、`FieldMonsterHpV3`、`MonsterSkillTable`、`FieldFlight`、`FieldOutputParity`、`RideBook`、`HuntingGround`、`FieldTravel`、`FieldMonsterRules`、`FieldSpawn`、`FoodBonus`、`TerritoryExit`（皆 1–2 次）。
  **沒有任何引用**：`AuthorityHost`、`SessionStore`、`StoryQuestHost`、`AdventureContent`、`NpcInteraction`、`TownPresence`、`TerritoryTravel`、`RouteReach`（類別）。這些只在 `AuthorityHost.cs:55-78` 與 Server 測試內被建立（`grep` 全 src 與 OriginalFront：無其他呼叫者）。
- **Runs**：以 `RunService`（33 次）、`Career`（79）、`QuestCatalog`／`QuestOutcome`／`QuestDef`、`IntroTourTable`、`QuestRangeTable`、`TravelOutcome`、`DutyCatalog`／`DutySession`、`StoreCatalog`／`StoreRules`、`ItemCatalog`、`InventoryRequest`、`SaveMode`、`ShopCatalog`、`StarterData`、`TradeMulti` 等為主。前端呼叫的 `RunService` 方法：`GetCharacter`(20)、`SaveTownLocation`、`GetQuestSnapshot`、`GrantItem`、`QuestTalk/Interact/Emote/Complete/BattleResult/Accept/Kill/Range/HandOver`、`InventoryOperate`、`GrantEquipment`、`GrantCareerExperience`、`Travel*`、`Teleport*`、`Store*`、`Shop*`、`Equip`、`SeatCompanions`、`RefreshOriginalKit`、`SelectJob`、`SelectAbility` 等。Roguelike 相關的 `OfferOption`、`RunPhase` 只各出現 1 次（型別參考，不是流程）。
- **Combat**：`CombatWorld`（79 次）、`Gameplay`（16）、`PcbCombatGeometry`（10）、`CombatEvent/Snapshot/EnemySnapshot/ActorSnapshot/ResourceSnapshot`、`CombatCapabilities`。即整個戰鬥模擬都在用。
- **草稿已關閉的證據**：`Program.cs:169-173`：`OriginalKitRuns = (OF_FIELD_DRAFT != "1")`，輸出「original kit (no draft)」；`Program.cs:295` `SpecRotations` 預設開。`RunService.cs:379/411` 在 OriginalKitRuns 下直接 `GrantOriginalKit`，不產生草稿。
- **Domain**：沒有任何 `src` 專案引用 `Reimagined.Domain`（只有 `tests/Reimagined.Domain.Checks/*.csproj:10`）。

### 3.2 各測試群組分類

| 群組 | 分類 | 證據 |
|---|---|---|
| Combat.Checks（120） | **大部分目前路線會用到**；少數已取消 | 前端用 `CombatWorld`（`Program.cs` 79 次）。草稿相關的幾項（`runtime_filter_retains_all_functional_drafts…`、`independent_party_drafting_does_not_pause_other_actor`、`three_builds_produce_different_resource_and_cast_profiles`、`drafted_polyglot_spender…`）屬已取消設計，但只占幾秒。Combat.Checks 只在 `Program.cs:394/412` 設 `OriginalKit`，意即大多數檢查跑舊工具組路徑，但共用的詠唱、狀態、目標、治療、坦克邏輯與前端相同。 |
| Runs.Checks（36） | 混合 | 已取消：offers／selection／full_slots／evolution／reroll／or_prerequisites／high_level_pool／two_characters_choose／complete_loop／fixed_challenge／intermission（約 16 項，皆 Roguelike 草稿流程）。目前路線：hairstyle、three_origin_campaigns、permanent_promotion、appearance、run_level_does_not_promote、save_checksum、concurrent_settlements、deferred_*（前端用 `SaveMode`）、real_save_migration（約 18 項）。只要 13 秒，**不值得拆**。 |
| JobEngine.Checks（55） | 大部分目前路線 | 技能等級／任務鎖／威力表對 TC 表（等於「擁有技能＝等級＋特性＋職業任務」規則的資料基礎）；`scripted_fight_*`（約 40 項）用 CombatWorld 跑每職業 Lv1/30/50（需要 73 秒，其中大部分時間）。只有最後 `draft_offers_only_legal_abilities…` 是已取消設計。 |
| JobQuests.Checks（23） | 目前路線 | 職業任務編號與技能解鎖資料，直接支撐「完成職業任務才擁有技能」。15 秒。 |
| Domain.Checks（19） | **舊客戶端專用／無人引用** | 沒有 src 引用 Domain（上面）。0.3 秒，成本可忽略，但沒有保護力。 |
| Server：territory（11） | 部分 | `TerritoryCatalog` 被前端大量用（10 次）；傳送／飛艇檢查依賴 `TerritoryTravel`（只被 AuthorityHost 用）。 |
| Server：field（38）＋pacing | **目前路線** | `FieldWorlds`（`Program.cs` 19 次）、`FieldMonsterHpV3`、`FieldFlight`。 |
| Server：limit（約 3） | 不確定 | 前端沒有直接引用 LimitBreak；經由 CombatWorld 的 `OriginalLimitBreak` 規則。 |
| Server：town（16） | **舊客戶端專用** | `TownPresence` 沒被前端引用；原版路線的城鎮移動由用戶端自己負責。 |
| Server：story（18） | **舊客戶端專用（絕大部分）** | `StoryQuestHost` 沒被前端引用（只有 `AuthorityHost.cs:78` 與 `StoryChecks.cs:42`）。`FieldWorld.QuestBattle.cs` 的 `StartQuestBattle`／`TakeFinishedQuestBattles`／`InQuestBattle`／`AbandonQuestBattle` 只被 `StoryQuestHost.Battles.cs` 呼叫（前端 grep 無結果；前端的任務戰鬥走 `runs.QuestBattleResult`，`QuestHost.cs:112`、`StationTrial.cs:89`）→ 6 個 `story_quest_battle_*`／`adapted_quest_battles_*` 是舊路線。**例外**：`fields.SetQuestSpawns`（`FieldWorld.QuestSpawns.cs:22`，前端 `Program.cs:182` 呼叫，參數就叫 `originalClientEventEnemies`）是前端用的，`story_quest_layer_enemies_spawn_on_their_step_and_their_kills_count` 與 `story_seeded_kill_step_counts_normal_field_kills…` 經由 StoryQuestHost 間接測它 → 這兩項「不確定（部分相關）」，且 `story_quest_layer…` 就是已知間歇失敗的那一項。 |
| Server：HTTP（約 30） | **舊客戶端專用** | `AuthorityHost`／`SessionStore` 只提供 HTTP 與 WebSocket 給 Godot；前端用 stdin/stdout 與 TCP 的 `Program.cs:3385` 另一條。 |
| JobSim golden（736） | 舊設計路徑；人工比對的凍結快照 | `Golden.cs:54` 以 `catalog.Builds` 展開，`FullKit`；輸出只寫檔（`Golden.cs:104`），run-suites 沒有比對步驟；以往由人與前一輪 `cmp`（`docs/progress.md:1024`）。 |
| JobSim rotation／roles／starters | 不確定（偏舊） | 它們用 `Golden.FullKit`（`Rotation.cs:51`、`Roles.cs:54`），預設 `CombatRules`（`Contracts.cs:113` `SpecRotations=false`），`tests/Reimagined.JobSim` 內 grep `OriginalKit|SpecRotations` 無結果。保護的是 E21 planner 的輪替，不是前端的 spec 輪替。這是**缺口**：目前路線的「依擁有技能打最佳輸出」其實沒有被凍結檔保護，只被自我測試的 TIMELINE 與 JobEngine 的 scripted_fight 間接涵蓋。 |
| OriginalFront 自我測試（144） | 目前路線 | 它就是前端主機。 |
| 各 lane 檢查（Items…StationTrial、TradeMulti） | 目前路線 | 皆引用 Runs 的 `ClientQuests`／`ClientTravel`／`ClientStore`／`ClientDuties` 等前端用型別。 |
| Python 53 支 | 目前路線 | 皆是前端模組自身的測試。 |

## 4. 建議

### 4.1 FAST 層（每個實作階段後）

只使用**目前已存在**的旗標（`SKIP_STORY`、`IN_PROCESS_ONLY`、`ONLY_STORY`、`FFXIV_SERVER_TEST_PORT`），不改任何測試程式。群組與上次全跑的耗時（MEASURED）：

| 群組（並行） | 內容 | 耗時 |
|---|---|---|
| 建置 | 9 個主建置＋11 個 lane 建置（暖建置，序列） | 約 45 秒 |
| G1 | Combat 71＋Runs 13＋JobQuests 15＋JobEngine 73 | 172 秒 |
| G2 | 11 個 lane 檢查（各自 tmp 資料夾） | 61 秒 |
| G3 | OriginalFront `--self-test` | 138 秒 |
| G4 | Server.Checks `SKIP_STORY=1 IN_PROCESS_ONLY=1`（territory／town／field／pacing／limit） | 187 秒（上次分段加總） |
| G5 | Python 51 支（不含 store_host／store_overlay），6 個工作程序；序列總和 180 秒，下限是 test_bridge 的 43 秒 | 預計 60–90 秒（INFERRED，沒有實跑） |

牆鐘＝建置 45 秒＋最長群組 G4 187 秒 ≈ **3.9 分鐘（無競爭）**；在同時有別的 .NET 程序時，我量到同樣工作慢 1.4–1.7 倍，所以實務 **約 6 分鐘**。目標 10 分鐘內達成。序列跑同一批則是 45＋172＋61＋138＋187＋180 ≈ 13 分。CPU 並行度約 5 個 dotnet＋6 個 python；此機 32 邏輯核心。town 因為沒有旗標可單獨關掉，仍留在 G4（88 秒）。

並行安全性證據：
- **建置輸出**：測試只讀 `$OUT/bin/<專案>/release/`；規則是跑測試期間不得再建置同一個 `$OUT`、不得有第二份 run-suites 用同一個 `$OUT`（handover 3.1：「不要與別的寫入者同時跑（會互相蓋 dll）」）。
- **埠**：FAST 不跑 HTTP，沒有 17449。Python 的 `test_bridge`／`test_lobby_b`／`test_store_web` 用隨機埠；`test_e3` 隨機埠偶爾撞到保留埠（handover 3.2），並行會放大機率 → 新腳本失敗時自動重試一次並在摘要註記。OriginalFront 的 `--self-test` 不監聽（`TcpListener` 只在 `Program.cs:3385` 的 run 模式，INFERRED：自我測試入口在 `:3560`）。
- **存檔／暫存**：Server.Checks `state/server-checks/<guid>`、Runs `state/run-checks/persist-<guid>`、Python `tempfile.mkdtemp`（`test_bridge.py:267`、`test_charamake.py:326`）都是唯一名。**會互撞**：lane 檢查固定名的 `work/e14/tmp/lane-*`、`work/e26/tmp/*-checks`（同一時間只能有一份 run-suites）；JobSim 寫 `evidence/jobs/rotation-golden-*.txt`（`Rotation.cs:112`，固定名，`evidence/` 已被 .gitignore）；`test_bridge` 的 `work/original-front-build`（見結論 7）。

### 4.2 FULL 層（commit 前）

FAST＋`rotation`／`roles`／`starters` 三個並行（44＋105＋77 秒，各寫不同 evidence 檔）。三者都短於 G4，所以**牆鐘幾乎不增加（約 4–6 分）**，CPU 多約 4 分。`golden` 不放進去（見 4.3）。

### 4.3 退出例行跑（留在樹內當歷史，進 `legacy` 層）

| 測試 | 例行成本（上次） | 理由 |
|---|---|---|
| Server story（17 通過＋1 略過） | **18.6 分** | `StoryQuestHost` 沒被前端引用 |
| Server HTTP 部分（約 30 項） | 1.9 分 | 只驗證舊 `AuthorityHost` API |
| Server town（16 項） | 1.5 分（目前仍在 G4，需要新旗標才能分離） | `TownPresence` 沒被前端引用 |
| JobSim golden | 3.2 分 | 舊 build 路徑；改成「雜湊比對」再放回選用 |
| Domain.Checks | 0.3 秒 | 沒人引用 `Reimagined.Domain` |
| Python store_host／store_overlay | 24 秒 | 會真的開桌面視窗；上次 exit 1（`follows the game window move/resize`） |

**不再保護目前路線的測試時間：Server story 18.6＋town 1.5＋HTTP 1.9＋golden 3.2 ＝ 25.2 分鐘**（不含 Domain 0 秒與 Python 視窗測試 0.4 分）。再加不確定的 rotation／roles／starters 3.8 分則是 29.0 分。用本文 diff 實際移出例行層的是 story＋HTTP＋golden＋Domain＝23.7 分（town 需要新旗標）。

### 4.4 慢但相關、可縮短或拆分（需要改測試程式，這次未做）

1. `tests/Reimagined.Server.Checks/Program.cs` 加：名稱前綴過濾旗標、`SKIP_TOWN`、每項 Stopwatch 輸出。這樣可拿到逐項耗時並從 G4 去掉 town（−88 秒），也能把 `story_quest_layer…` 與 `story_seeded_kill…` 這兩項（碰前端用的 `SetQuestSpawns`）單獨留在 FULL。
2. `field_snapshot_size_and_tick_cost`（scratch 91.8 秒）：這項本身就是量測 tick 成本，可把量測 tick 數減半；預計省 30–45 秒（INFERRED）。
3. `scripted_fight_*`（JobEngine，約 40 項，73 秒）：每職業 × Lv1/30/50 × solo／with companions。若只保留 Lv1 與 Lv50，約省 25 秒（INFERRED）。
4. OriginalFront `--self-test`（138 秒，144 項）：沒有逐項時間，無法判斷慢在哪；建議輸出每個區段耗時。
5. 在 FAST 的 G5 裡，`test_bridge`（43 秒）、`test_e3`（31 秒）、`test_charamake`（21 秒）占 Python 一半，已並行。

### 4.5 run-suites.sh 修改（不套用；對照目前工作樹內的 `work/e14/run-suites.sh`）

這份 diff 是我在 scratch 把腳本改完後用 `diff -u` 產生的，`sh -n` 語法檢查通過，**沒有實際執行過**。只用現有旗標。`all` 仍代表所有檢查（＝full＋legacy），舊用法不變；新增 `fast`、`full`、`legacy`。

```diff
--- a/work/e14/run-suites.sh
+++ b/work/e14/run-suites.sh
@@ -4,6 +4,10 @@
 ROOT=/d/Download/remake
 cd $ROOT
 OUT=${1:-work/e14/suites}; WHAT=${2:-all}; mkdir -p $OUT/logs
+# E27 tiers: fast (after each implementation stage) | full (before commit) | legacy (old Godot-route checks, kept as history)
+#   all (default, meaning unchanged: everything = full + legacy) | dotnet | python (old meanings kept)
+case "$WHAT" in fast|full|legacy|all|dotnet|python) ;; *) echo "usage: run-suites.sh <outdir> [fast|full|legacy|all|dotnet|python]"; exit 2;; esac
+is() { for t in "$@"; do [ "$t" = "$WHAT" ] && return 0; done; return 1; }   # is full all dotnet -> WHAT is one of them
 R=$ROOT/work/engine_route
 export DOTNET_CLI_HOME=$R/dotnet-home NUGET_PACKAGES=$R/nuget MSBuildEnableWorkloadResolver=false DOTNET_NOLOGO=1
 # E10 ran Server.Checks with the long story walk skipped (it is a 30+ min walk); same here
@@ -39,46 +43,68 @@
 done
 $D build tests/Reimagined.JobSim/Reimagined.JobSim.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-JobSim.log 2>&1 || echo "BUILD FAIL JobSim" >> $S
 $D build src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-OriginalFront.log 2>&1 || echo "BUILD FAIL OriginalFront" >> $S
-for p in Combat Runs JobEngine JobQuests; do
-  timeout 2400 $D $OUT/bin/Reimagined.$p.Checks/release/Reimagined.$p.Checks.dll "$ROOT" > $OUT/logs/run-$p.log 2>&1; echo "$p exit $?" >> $S
-done
-timeout 1200 $D $OUT/bin/Reimagined.Domain.Checks/release/Reimagined.Domain.Checks.dll $OUT/logs/domain-checks.json > $OUT/logs/run-Domain.log 2>&1; echo "Domain exit $?" >> $S
-timeout 3600 $D $OUT/bin/Reimagined.Server.Checks/release/Reimagined.Server.Checks.dll > $OUT/logs/run-Server.log 2>&1; echo "Server exit $?" >> $S
-J=$OUT/bin/Reimagined.JobSim/release/Reimagined.JobSim.dll
-timeout 3600 $D $J golden "$ROOT" $OUT/logs/golden.txt > $OUT/logs/run-golden.log 2>&1; echo "golden exit $?" >> $S
-for m in rotation roles starters; do timeout 1800 $D $J $m "$ROOT" > $OUT/logs/run-$m.log 2>&1; echo "$m exit $?" >> $S; done
-# E13: lane check projects (items, quests). Their saves go to a scratch dir under work/e13 (path keeps the lane name the guard asks for)
+# E27: the lane projects are built here (was: after the JobSim runs) so every parallel group below only reads $OUT/bin
 for p in Items Quests Travel Duty Store IntroTour QuestTrial QuestRange RoomWarp StationTrial TradeMulti; do   # E16: + Duty (lane-duty merge); E21: + Store (lane-store-impl merge); E26-intro: + IntroTour; E26-testplay: + QuestTrial; E26-ranges: + QuestRange, RoomWarp; E26-stations: + StationTrial; E27-handover: + TradeMulti
   [ -f tests/Reimagined.$p.Checks/Reimagined.$p.Checks.csproj ] || continue
   $D build tests/Reimagined.$p.Checks/Reimagined.$p.Checks.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-$p.log 2>&1 || echo "BUILD FAIL $p" >> $S
 done
-mkdir -p $ROOT/work/e14/tmp/lane-items $ROOT/work/e14/tmp/lane-events $ROOT/work/e14/tmp/lane-travel
+mkdir -p $ROOT/work/e14/tmp/lane-items $ROOT/work/e14/tmp/lane-events $ROOT/work/e14/tmp/lane-travel $ROOT/work/e16/tmp/duty $ROOT/work/e21/tmp/lane-store-impl $ROOT/work/e26/tmp/intro-checks $ROOT/work/e26/tmp/trial-checks $ROOT/work/e26/tmp/station-checks $ROOT/work/e26/tmp/trade-checks
+# E27: every group runs in its own subshell with its own summary file (no shared >> $S); `wait` at the end merges them
+J=$OUT/bin/Reimagined.JobSim/release/Reimagined.JobSim.dll
+SRV=$OUT/bin/Reimagined.Server.Checks/release/Reimagined.Server.Checks.dll
+if is fast full all dotnet; then   # G1 core rules (Combat 71 s, Runs 13 s, JobQuests 15 s, JobEngine 73 s)
+( S=$OUT/logs/sum-g1.txt
+for p in Combat Runs JobQuests JobEngine; do
+  timeout 2400 $D $OUT/bin/Reimagined.$p.Checks/release/Reimagined.$p.Checks.dll "$ROOT" > $OUT/logs/run-$p.log 2>&1; echo "$p exit $?" >> $S
+done ) &
+( S=$OUT/logs/sum-g2.txt   # lane checks (about 61 s); each has its own tmp dir
 [ -f $OUT/bin/Reimagined.Items.Checks/release/Reimagined.Items.Checks.dll ] && { REIMAGINED_ITEMS_TMP=$ROOT/work/e14/tmp/lane-items/ timeout 1200 $D $OUT/bin/Reimagined.Items.Checks/release/Reimagined.Items.Checks.dll > $OUT/logs/run-Items.log 2>&1; echo "Items exit $?" >> $S; }
 [ -f $OUT/bin/Reimagined.Quests.Checks/release/Reimagined.Quests.Checks.dll ] && { REIMAGINED_QUESTS_TMP=$ROOT/work/e14/tmp/lane-events/ timeout 1200 $D $OUT/bin/Reimagined.Quests.Checks/release/Reimagined.Quests.Checks.dll > $OUT/logs/run-Quests.log 2>&1; echo "Quests exit $?" >> $S; }
 [ -f $OUT/bin/Reimagined.Travel.Checks/release/Reimagined.Travel.Checks.dll ] && { REIMAGINED_TRAVEL_TMP=$ROOT/work/e14/tmp/lane-travel/ timeout 1200 $D $OUT/bin/Reimagined.Travel.Checks/release/Reimagined.Travel.Checks.dll > $OUT/logs/run-Travel.log 2>&1; echo "Travel exit $?" >> $S; }
-mkdir -p $ROOT/work/e16/tmp/duty
 [ -f $OUT/bin/Reimagined.Duty.Checks/release/Reimagined.Duty.Checks.dll ] && { REIMAGINED_DUTY_TMP=$ROOT/work/e16/tmp/duty timeout 1200 $D $OUT/bin/Reimagined.Duty.Checks/release/Reimagined.Duty.Checks.dll > $OUT/logs/run-Duty.log 2>&1; echo "Duty exit $?" >> $S; }
-mkdir -p $ROOT/work/e21/tmp/lane-store-impl
 [ -f $OUT/bin/Reimagined.Store.Checks/release/Reimagined.Store.Checks.dll ] && { REIMAGINED_STORE_TMP=$ROOT/work/e21/tmp/lane-store-impl/ REIMAGINED_STORE_DATA=$ROOT/data/original-client/store/catalogue.json timeout 1200 $D $OUT/bin/Reimagined.Store.Checks/release/Reimagined.Store.Checks.dll "$ROOT" > $OUT/logs/run-Store.log 2>&1; echo "Store exit $?" >> $S; }   # E21
-mkdir -p $ROOT/work/e26/tmp/intro-checks
 [ -f $OUT/bin/Reimagined.IntroTour.Checks/release/Reimagined.IntroTour.Checks.dll ] && { REIMAGINED_INTRO_TMP=$ROOT/work/e26/tmp/intro-checks timeout 1200 $D $OUT/bin/Reimagined.IntroTour.Checks/release/Reimagined.IntroTour.Checks.dll "$ROOT" > $OUT/logs/run-IntroTour.log 2>&1; echo "IntroTour exit $?" >> $S; }   # E26-intro
-mkdir -p $ROOT/work/e26/tmp/trial-checks
 [ -f $OUT/bin/Reimagined.QuestTrial.Checks/release/Reimagined.QuestTrial.Checks.dll ] && { REIMAGINED_TRIAL_TMP=$ROOT/work/e26/tmp/trial-checks timeout 1200 $D $OUT/bin/Reimagined.QuestTrial.Checks/release/Reimagined.QuestTrial.Checks.dll "$ROOT" > $OUT/logs/run-QuestTrial.log 2>&1; echo "QuestTrial exit $?" >> $S; }   # E26-testplay
 [ -f $OUT/bin/Reimagined.QuestRange.Checks/release/Reimagined.QuestRange.Checks.dll ] && { REIMAGINED_RANGE_TMP=$ROOT/work/e26/tmp/range-checks timeout 1200 $D $OUT/bin/Reimagined.QuestRange.Checks/release/Reimagined.QuestRange.Checks.dll "$ROOT" > $OUT/logs/run-QuestRange.log 2>&1; echo "QuestRange exit $?" >> $S; }   # E26-ranges
 [ -f $OUT/bin/Reimagined.RoomWarp.Checks/release/Reimagined.RoomWarp.Checks.dll ] && { timeout 1200 $D $OUT/bin/Reimagined.RoomWarp.Checks/release/Reimagined.RoomWarp.Checks.dll "$ROOT" > $OUT/logs/run-RoomWarp.log 2>&1; echo "RoomWarp exit $?" >> $S; }   # E26-ranges
-mkdir -p $ROOT/work/e26/tmp/station-checks
 [ -f $OUT/bin/Reimagined.StationTrial.Checks/release/Reimagined.StationTrial.Checks.dll ] && { REIMAGINED_STATION_TMP=$ROOT/work/e26/tmp/station-checks timeout 1200 $D $OUT/bin/Reimagined.StationTrial.Checks/release/Reimagined.StationTrial.Checks.dll "$ROOT" > $OUT/logs/run-StationTrial.log 2>&1; echo "StationTrial exit $?" >> $S; }   # E26-stations
-mkdir -p $ROOT/work/e26/tmp/trade-checks
 [ -f $OUT/bin/Reimagined.TradeMulti.Checks/release/Reimagined.TradeMulti.Checks.dll ] && { REIMAGINED_TRADE_TMP=$ROOT/work/e26/tmp/trade-checks timeout 1200 $D $OUT/bin/Reimagined.TradeMulti.Checks/release/Reimagined.TradeMulti.Checks.dll "$ROOT" > $OUT/logs/run-TradeMulti.log 2>&1; echo "TradeMulti exit $?" >> $S; }   # E27-handover
+) &
+( S=$OUT/logs/sum-g3.txt
 timeout 1800 $D $OUT/bin/Reimagined.OriginalFront/release/Reimagined.OriginalFront.dll --self-test --project-root "$ROOT" > $OUT/logs/run-selftest.log 2>&1; echo "selftest exit $?" >> $S
+) &
+# G4 Server.Checks in-process without the 18 min story walk (territory/town/field/pacing/limit; about 3 min); no HTTP, no port
+( S=$OUT/logs/sum-g4.txt; FFXIV_SERVER_CHECKS_SKIP_STORY=1 FFXIV_SERVER_CHECKS_IN_PROCESS_ONLY=1 timeout 1800 $D $SRV > $OUT/logs/run-Server.log 2>&1; echo "Server(in-process) exit $?" >> $S ) &
+fi
+if is full all dotnet; then   # extra before commit: the three frozen-output rotation checks (44 s + 105 s + 77 s); distinct evidence files, safe in parallel
+for m in rotation roles starters; do ( S=$OUT/logs/sum-$m.txt; timeout 1800 $D $J $m "$ROOT" > $OUT/logs/run-$m.log 2>&1; echo "$m exit $?" >> $S ) & done
+fi
+if is legacy all dotnet; then   # old Godot-route checks, kept as history (about 25 min): Server story+HTTP (23.7 min incl. the in-process part), Domain, golden
+( S=$OUT/logs/sum-legacy1.txt   # FFXIV_SERVER_TEST_PORT overrides the HTTP port 17449 when two runs may overlap
+timeout 1200 $D $OUT/bin/Reimagined.Domain.Checks/release/Reimagined.Domain.Checks.dll $OUT/logs/domain-checks.json > $OUT/logs/run-Domain.log 2>&1; echo "Domain exit $?" >> $S
+timeout 3600 $D $OUT/bin/Reimagined.Server.Checks/release/Reimagined.Server.Checks.dll > $OUT/logs/run-Server-full.log 2>&1; echo "Server exit $?" >> $S
+) &
+( S=$OUT/logs/sum-legacy2.txt
+timeout 3600 $D $J golden "$ROOT" $OUT/logs/golden.txt > $OUT/logs/run-golden.log 2>&1; echo "golden exit $?" >> $S
+) &
+fi
 fi
 if [ "$WHAT" != dotnet ]; then
+# E27: python tests in 6 parallel workers (each uses mkdtemp dirs / free ports); store_host and store_overlay open real desktop windows and move to legacy
 cd $ROOT/work/original-client-run
-for t in test_*.py; do
-  timeout 1800 $PY -B $t > $ROOT/$OUT/logs/py-$t.log 2>&1; echo "$t exit $?" >> $ROOT/$S
-done
+pyone() { t=$1; timeout 1800 $PY -B $t > $ROOT/$OUT/logs/py-$t.log 2>&1; rc=$?
+  [ $rc -ne 0 ] && { timeout 1800 $PY -B $t > $ROOT/$OUT/logs/py-$t.retry.log 2>&1; rc=$?; [ $rc -eq 0 ] && rc="0 (passed on retry; first run failed: test_e3 port collision is known)"; }
+  echo "$t exit $rc" > $ROOT/$OUT/logs/sum-py-$t.txt; }
+if is fast full all python; then
+  ls test_*.py | grep -v "test_store_host.py\|test_store_overlay.py" | { while read t; do pyone $t & while [ $(jobs -r | wc -l) -ge 6 ]; do sleep 1; done; done; wait; }
+fi
+if is legacy all python; then for t in test_store_host.py test_store_overlay.py; do pyone $t; done; fi
 cd $ROOT
+if is fast full all python; then
 timeout 600 $PY -B tools/original-client/travel/check_travel_data.py > $OUT/logs/py-check_travel_data.log 2>&1; echo "check_travel_data exit $?" >> $S
 timeout 600 $PY -B tools/check_duty_data.py > $OUT/logs/py-check_duty_data.log 2>&1; echo "check_duty_data exit $?" >> $S   # E16 lane-duty merge
 fi
+fi
+wait   # E27: every parallel group, then merge their summaries
+cat $OUT/logs/sum-*.txt >> $S; rm -f $OUT/logs/sum-*.txt
 echo done >> $S
```

預估（沿用上次各項耗時，用上面 diff 實際會跑的內容）：

| 層 | 內容 | 牆鐘（無競爭） | 牆鐘（有競爭，約 ×1.5） |
|---|---|---|---|
| fast | 建置 45 秒＋G1–G5 | 約 3.9 分 | 約 6 分 |
| full | fast＋rotation／roles／starters 並行 | 約 3.9–4.5 分 | 約 6–7 分 |
| legacy | Server 全部（含 HTTP，23.7 分）＋golden＋Domain，並行 | 約 23.7 分 | — |
| all | full＋legacy | 約 24 分（原本 41 分序列） | — |

另需兩個小改（各自單獨 patch，未包含在 diff）：
- `work/original-client-run/test_bridge.py:13` 的 DLL 路徑改讀 `OF_FRONT_DLL` 環境變數（預設仍是 `work/original-front-build`），run-suites 設成 `$OUT/bin/Reimagined.OriginalFront/release/Reimagined.OriginalFront.dll`。
- Server.Checks 結束時刪除自己的 `state/server-checks/<guid>`（目前資料夾累積 298 個，每次跑留一個）。

## 5. 流程加速建議（實作→驗證→commit 整個迴圈）

依「效益／工作量」排序。

| 序 | 變更 | 預計省時 | 工作量 | 證據與說明 |
|---|---|---|---|---|
| 1 | 把 Server 的 HTTP 部分、story 與 golden 移出例行跑（town 需要新旗標） | 每次約 23.7 分（full/fast 不再跑；all 仍可手動） | 很小（只改 run-suites 的呼叫，利用既有旗標 `SKIP_STORY`、`IN_PROCESS_ONLY`、`ONLY_STORY`） | 第 3 節的引用證據。 |
| 2 | 並行執行群組（G1–G5 加 JobSim） | 序列加總約 13 分 → 牆鐘約 4 分（有競爭約 6 分） | 小～中 | 測試皆用 GUID／mkdtemp／隨機埠暫存；見 4.1。 |
| 3 | 路徑→測試對照（只跑被改到的群組） | 單一前端模組改動可從約 14 分降到 <1 分 | 小 | 見下方對照表。 |
| 4 | FAST 每階段、FULL 每 commit 一次 | 約 14 分/階段 → 5–7 分/階段；FULL 只在 commit 前 | 零（紀律） | — |
| 5 | 讓間歇測試確定化 | 避免重跑一次約 1–24 分；也避免誤判 | 中 | 見 5.2。 |
| 6 | 共享預建 artifacts | 暖建置約 40–50 秒；冷建置才有大差（未量） | 小 | 見 5.3。 |
| 7 | 快取重複載入資料 | 預估 <30 秒/次 | 中，風險高 | 見 5.4：量到的證據顯示不是瓶頸。 |

### 5.1 路徑前綴 → 要跑的測試

| 變更路徑 | 要跑 |
|---|---|
| `src/Reimagined.Combat/` | Combat、JobEngine、selftest、（FULL 層加 JobSim rotation/roles/starters） |
| `src/Reimagined.Runs/ClientQuests.cs`、`RunService.Quests.cs`、`QuestBattles.cs`、`QuestRewards.cs` | Runs、Quests、QuestTrial、QuestRange、StationTrial、TradeMulti、selftest、Python 任務群（`test_event_*`、`test_quest_*`、`test_station_flow`、`test_range_flow`、`test_scene_*`、`test_intro_tour`） |
| `src/Reimagined.Runs/ClientTravel.cs`、`TravelFares.cs`、`RunService.Travel.cs` | Travel、selftest、`test_travel_*`、`test_mount_actions`、`test_world_e19`、`check_travel_data` |
| `src/Reimagined.Runs/ClientDuties.cs`、`Duty*.cs` | Duty、selftest、`test_duty_*`、`check_duty_data` |
| `src/Reimagined.Runs/ClientStore.cs`、`ShopCatalog.cs`、`ItemCatalog.cs`、`ClientInventory.cs` | Store、Items、selftest、`test_store_*`、`test_inventory_*` |
| `src/Reimagined.Runs/IntroTour.cs`、`RunService.IntroTour.cs` | IntroTour、`test_intro_tour` |
| `src/Reimagined.Runs/`（其他，如 `State.cs`、`SaveStore.cs`、`JobData.cs`） | Runs、JobEngine、JobQuests、selftest |
| `src/Reimagined.Server/FieldWorld*.cs`、`Territories.cs`、`FieldMonsterHp.cs`、`PlayerStatPipeline.cs`、`MonsterSkills.cs` | Server in-process（territory／field／pacing）、selftest |
| `src/Reimagined.Server/AuthorityHost.cs`、`StoryQuestHost*.cs`、`TownPresence.cs`、`SessionStore.cs` | 只需 legacy 層（目前路線不受影響） |
| `src/Reimagined.OriginalFront/` | selftest、對應 lane 檢查（`Reimagined.*.Checks` 以名稱對應）、`test_bridge` |
| `work/original-client-run/<模組>.py` | `test_<模組>.py` ＋用該模組的 `test_bridge`／`test_charamake`（若動到 `bridge_front`、`zone_c`） |
| `data/jobs/`、`data/story/` | JobEngine、JobQuests、Combat（data/jobs）；selftest |
| `data/original-client/quests/`、`duties/`、`store/`、`travel/` | 對應 lane 檢查＋ `check_*_data.py`＋ selftest |

### 5.2 間歇或不確定的測試

| 測試 | 可能原因 | 確定化做法 |
|---|---|---|
| `Runs.Checks: deferred_writer_survives_process_kills_mid_write_and_replays_operations_once`（上次失敗，exit 1） | `PersistenceChecks.cs` 約 235–260 行：在隨機 150–900 ms 殺子程序，若殺在子程序第一次存檔之前，程式碼已有保護，但在機器忙時 `lastDurable`／檔案存在判斷之間仍有競爭（handover 3.2 標為 INFERRED 不穩定） | 殺之前先等子程序印出第一個 `durable N`（N≥1）再開始計時，並用固定亂數種子；或把輪數固定。 |
| `Server.Checks: story_quest_layer_enemies_spawn_on_their_step_and_their_kills_count`（`Killed 2 ..., counted 3`，原因 OPEN） | 與 `story_route` 偶發（docs/progress.md:1069，診斷為 tick%6 對齊）同類：模擬 tick 與擊殺計數的相位 | 檢查中固定 tick 起點對齊 6 的倍數，或對計數加上起始相位。 |
| `test_e3.py`（`zone port collides with a lobby/log-only port`） | 隨機埠剛好撞到固定的大廳／記錄埠 | 取埠時避開 17431／54994–54996 的保留清單（`test_store_web` 已避開 17431/54994-54996）。 |
| `test_store_host.py`／`test_store_overlay.py` | 假視窗未在前景、多顯示器座標；上次 exit 1（`follows the game window move/resize`、`Edge title strip measured`） | 退出自動跑；或讓兩支在無視窗環境自動 SKIP，不要把視窗跟隨列入判定。 |
| `test_event_flow.py` 在非 Windows 的 2 項 | 缺本機檔、LF/CRLF | 在 Windows 無此問題，不處理。 |

### 5.3 共享預建 artifacts

- 現況：每個 lane 在自己的 scratch 複製裡各自 `--artifacts-path` 建置（run-suites 一個 OUT 一份）。
- 做法：建立一份唯讀的「基準 artifacts」（例如 `work/e27/base-artifacts`，對應目前 main 的 Server/Runs/Combat/OriginalFront），lane 只重建被改到的專案，其餘用 `-p:` 參考同一份輸出，或者讓各 lane 以 `--artifacts-path` 指到各自目錄但先用 `robocopy /MIR` 複製基準（暖建置 1–4 秒／專案，Server 10 秒）。
- 預計省時：暖建置情境下約 40–50 秒/次（`build-*.log` 之合計），冷建置（新 scratch 目錄第一次，未量）才有分鐘級差距。
- 並行時嚴禁兩個 lane 對同一個 OUT 同時 build（handover 3.1）。

### 5.4 快取每個測試都重複載入的資料

- 證據：`TerritoryCatalog.Load` 在 Server 檢查檔案中被呼叫 6 處（TerritoryChecks 3、TownChecks 2、FieldChecks 2、StoryChecks 2、LimitBreakChecks 2、PacingChecks 16 個 `.Load(`）。但 pacing 全部（含 16 個載入）只用 6 秒、territory 全部只用 20 秒（MEASURED），可見載入本身不是瓶頸；真正花時間的是 tick 模擬（story、town 走路、field 戰鬥）。
- 結論：**不建議**投資資料快取；改為砍掉不保護目前路線的測試（變更 1）與並行（變更 2）。

### 5.5 建議的實施順序（效益／工作量）

1. 變更 1：run-suites 加 `fast / full / legacy` 分層，舊路線移出（效益最大、幾乎零風險）。
2. 變更 2：並行群組＋各自 summary（需要同時處理 `test_bridge` 的 DLL 路徑）。
3. 給 Server.Checks 加 `SKIP_TOWN`、名稱過濾、逐項 Stopwatch，再把 story 拆程序。
4. 修三個間歇測試（Runs 殺程序、story 擊殺計數、test_e3 埠）。
5. 路徑→測試對照腳本（`work/e27/select-suites.py`，輸入 `git diff --name-only`，輸出要跑的群組）。
6. 共享預建 artifacts。
7. 補一個目前路線的輪替檢查：以 `OriginalKit=true`＋`SpecRotations=true` 跑 JobSim rotation／roles，並更新凍結檔，之後才有保護力（現在只有 FullKit 路徑被凍結，見第 3 節缺口）。

## 6. 不確定與限制

- Server **story 與 HTTP 的逐項耗時沒有**；只有階段總時間（來自上次跑的資料夾檔案時間）。town 與 field 的合計也只能以同一資料夾分開（town 88、field 77 秒），不是逐項。
- Top 20 是在機器同時有其他程序時量的，只代表相對大小；行間時間包含該群組開頭的靜默準備（例如 town 的 32 秒）。
- scratch 單跑 story 用了 1859 秒，比上次的 1116 秒慢，原因推測是競爭（INFERRED）；本文一律以上次跑的 1116 秒為準。
- HTTP 部分未實跑（不得啟動伺服器），時間取自上次資料夾。
- 4.5 的 diff 沒有實跑，只通過 `sh -n`；Python 並行與 `pyone` 的重試邏輯未驗證。
- OriginalFront 自我測試與 JobEngine 的逐項耗時未量。
- 相關性判斷是靜態 grep（型別／方法名稱與呼叫點），涵蓋不到反射或字串派發。
- 我在 scratch 跑 Server.Checks 時，程式固定把資料夾建在 repo 的 `state/server-checks/<guid>`（已 .gitignore）。我建立的 6 個已在收集完時間後刪除；其餘（約 298 個，皆其他人或舊跑留下）未動。
- 我沒有修改任何既有檔案；只建立本檔。scratch 在 `C:/Users/a7530081/AppData/Local/Temp/e27scratch`。
