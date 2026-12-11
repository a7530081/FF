# R10 參考包：其餘資料集與本專案缺口對照（coverage-gaps）

2026-12-12。唯讀查核，沒有執行參考包內任何程式，沒有開遊戲或伺服器。
參考包：`D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10`（以下寫 `R10/`）。
工具（都在本專案內）：`work/e26/ref/tools/coverage_gaps_probe.py`（串流讀 gz／唯讀 sqlite）、`coverage_gaps_local.py`（讀本機 TC 表）、`coverage_gaps_routes.py`（路線對照）、`coverage_gaps_hp.py`。

## 0. 結論

1. **版本一致。** R10 標的 build `2026.11.05.0000.0000`、EXE SHA-256 `d0a0673b…ead10`（`R10/README.zh-TW.md:3`）與本專案 `docs/original-client-event-packets.md:5` 相同。R10 的「原表列」與「原碼 consumer」類資料對得上本機用戶端；第三方來源（Sapphire 3.3、Garland、ACT 2021、BossMod）仍有版本差。
2. **純表格資料沒有多出東西。** R10 的全表目錄 `legacy/r6/catalog/data/rows` 是 1138 張表，本機 `素材提取/named_tables/exd` 也是 1138 個 .exh。商店、理符、軍票、生產採集、住宅、裝備數值、青魔法表、坐騎表本專案都能自己匯出，R10 只省掉 join 的工。
3. **最有用的是一個本機就能修的缺口**，由 R10 路線檔指出來：室內房間入口 warp 的持有物件。本機 EObj → ArrayEventHandler → Warp 三張表就能接上（第 1 列）。
4. **路線檔本專案已經有來源，但只抽了戰鬥步驟。** 世界證據包裡有 `questionable_source_snapshot.zip`（PunishXIV/Questionable@270da3ab，4,396 個路線檔），只轉出戰鬥步驟 1,577 筆，E25-D 已當 `questionableSpawnType` 提示使用。R10 是 TC 移植版（ffxiv-tc-port@d846d276）全部步驟的攤平表；非戰鬥欄位（換區互動、任務戰鬥入口、用道具／技能／情感動作、對話選項）本專案還沒抽。
5. 幾個原碼 consumer 的語意（任務經驗、移動速度、衝刺狀態）可把本專案幾個 INFERRED／REF 標籤對上本機表值。
6. `coverage/FUNCTIONAL_COVERAGE.csv` 是 97 項功能的驗收清單。候選表是用表名正則比對出來的，檔內自己標 `table_name_matches_prove_behavior=false`，每列 `user_project_implementation_status=not_observed`。只能當檢查表，不是資料集。

## 1. 依價值排序（先 2.0 主線＋職業任務，再後面的系統）

狀態：CONFIRMED-local＝本機表或本專案實機紀錄相符；INFERRED＝線索；CONTRADICTED＝與本機不符。

| # | 價值 | R10 資料（檔:位置） | 對到的本專案缺口 | 本機查核 | 狀態 |
|---|---|---|---|---|---|
| 1 | 高 | 路線檔 `modules/quests/data/route_steps.jsonl.gz` 的 `TargetTerritoryId`（140 的 EObj 2001711→212 共 17 步、156 的 EObj 2002881→351 共 26 步、129 的 ENpc 1001029→198、133 的 ENpc 1000460→205） | E26「21 個任務含室內房間步驟，沒有進入路徑」（`docs/original-client-play.md:3654`）。審查結果 `work/e26/review/result.json:81`：入口 warp 131088（212）、131144（351）、131122（198）在 `data/original-client/travel/warps.json` 是 `holders: []` | 本機 EObj 2001711 第 0 欄＝852117；ArrayEventHandler 852117＝[1703937, 131088]；Warp 131088＝「要進入砂之家嗎？」→212。EObj 2002881→852392＝[1703951, 1703938, 131144]；Warp 131144＝「要進入石之家嗎？」→351。兩個 EObj 的 Level 列 4148333（140）、4498853（156）位置與路線一致。1001029 的 ENpcBase 資料欄沒有 131122，持有關係本機未接上 | 212、351 的持有物件 **CONFIRMED-local**；198 INFERRED；395 路線沒有 |
| 2 | 高（小） | `world_views/world_object_locations.jsonl.gz`（Level 列 5580513） | 「65900 的接任者 1010849 沒有 Level 列，OPEN」（`docs/original-client-play.md:3578`） | 本機 Level 5580513：Object 1010849、Territory 145、(192.43, −27.48, 199.35)、Type 8 | R10 **CONFIRMED-local**；本專案那句記錄不成立。路線檔另指 65900 接任是 1010845（Level 5572612，145），交付才是 1010849 |
| 3 | 高 | 路線檔全體（29,508 步，snapshot `tw_tc730`） | 2.0 的 518 個任務定義 | 有路線：主線 295/295、職業 174/183、其他 34/40。同任務同 DataId 同區域的位置與本專案表列位置相差 ≤5 m：**1710/1710** | 位置 CONFIRMED-local；步驟語意 INFERRED（外掛作者的走法，每列自標 `runtime_verified:false`） |
| 3a | 高 | 同上，`InteractionType:"SinglePlayerDuty"` | 7 個任務戰鬥入口 OPEN（`docs/original-client-play.md:3588-3591`） | 入口的 seq 與互動對象：65592 seq1 EObj 2000977、seq5 EObj 2000978；65975 seq1 EObj 2000924、seq2 ENpc 1000448；66103 seq3 ENpc 1003830、seq4 ENpc 1003890；65612 seq1 ENpc 1000795、seq2 EObj 2000709；65662 seq6 ENpc 1010213；65886 seq4 EObj 2001470；70127 seq1 ENpc 1006454 | INFERRED（只給「哪一步、點誰」，沒有場景號） |
| 3b | 高 | 同上，66053／66280／66282 | 3 個沒有類型的主線步驟（`work/e25d/tools/small_gaps_e25d.py:128-130`）。`modules/duties/data/arr_route_scope.json` 的 70058 前置閉包 218 個任務裡，本專案定義缺的正好是這 3 個 | 66280 seq1：在 152 的 (190.66, 8.67, 187.67) 做情感動作 `lookout`，無 DataId。66053 seq2、66282 seq1–2：到 140 點 EObj 2001711 進 212，再點房內門 | INFERRED（與任務文字相符；規則型別要自己定） |
| 3c | 中 | 同上，`UseItem`／`Action`／`Emote` | 步驟型別可能分錯 | 路線是 UseItem 而本專案型別是 interact-eobj 24 步（例 65883 seq2 用任務道具 2000414 對 EObj 2001468）、talk 18 步、report 24 步。路線是 Action 而本專案是 interact-eobj 44 步（例 65582 seq1 對 6 個 EObj 用技能）。Emote 23 步兩邊一致 | INFERRED（要逐個對任務 Lua） |
| 3d | 中 | 同上，`CompletionQuestVariablesFlags`（402 步、120 個任務）、`DialogueChoices`（127 步、89 個任務） | 計數器不是 UI8、位元旗標；選項場景 | 65582 seq3 兩個目標各寫 `{"Low":8}`、`{"High":8}`（半位元組計數）；seq1 六個 EObj 各一個位元。65643 接任有開場選單 `TEXT_OPENINGLIMSALOMINSA_FST_SYSTEM_Q_01` | INFERRED（可當 65824／65843 的對照） |
| 3e | 低 | 同上，`EnemySpawnType`、`KillEnemyDataIds` | K2 的 28 個任務、事件敵人生成方式 | 本專案已經在用（`work/e25d/tools/build_playable_e25d.py:329-353`）。R10 這版：K2 28 個裡 AfterInteraction 17、AutoOnEnterArea 9、沒有資料 2。KillEnemyDataIds 是 BNpcBase，**沒有 BNpcName**，名稱缺口解不了 | INFERRED；無新增 |
| 4 | 中 | `modules/quest_execution/data/native_exp_cases.jsonl.gz`（consumer 0x140c64c90，13,149 案） | 任務經驗公式標 INFERRED（`src/Reimagined.Runs/ClientQuests.cs:209-211`） | 65883：ExpFactor 400 × ParamGrow[5] 第 6 欄 70 × 第 14 欄 5 ÷ 100 ＝ 1400。本機 ParamGrow 第 5 列這兩欄就是 70、5 | 表值 CONFIRMED-local；公式形狀與本專案相同 |
| 4b | 中 | `modules/quest_execution/data/ITEM_REWARD_TYPE_COVERAGE.json`、該模組 README「選擇獎勵值」 | quest-rewards.json 註記「type 3、5 語意未驗證」；可選獎勵的回傳值 | 型別分布 0:154、1:5113、3:20、5:6、6:94、7:30（附各型別任務清單）。R10 稱可選獎勵回傳的是物品 ID，HQ 加 1,000,000 | INFERRED（原碼片段在模擬器執行） |
| 5 | 中 | `modules/enemies/data/hp_cohorts.jsonl.gz`（4,555 群；ACT 1,139、Mappy 3,416） | 沙斯塔夏首領 HP 用野外規則（`docs/original-client-play.md:2876`） | 舊區域 157、2021-12-17 的 ACT 紀錄，Lv15：銳牙夸爾 3,828、麥迪森船長 4,785、海虎牙 鄧恩 5,869、小怪 905／994。BNpcName 1204／1382／1206 的本機名稱逐字相同。ARR 副本只有 157 和 217 有資料，1036–1048 新區域 0 筆 | 名稱 CONFIRMED-local；數值 INFERRED（6.0 時期國際服、舊區域號） |
| 6 | 中 | `modules/world_native/README.zh-TW.md`「狀態百分比」表 | 「衝刺 Status 50／param 30 的對應只有 REF」（`docs/original-client-play.md:1933`） | 本機 Status 第 50 列（用 `work/e20/schemas/Status.yml` 讀）ParamEffect＝18。R10：ParamEffect 18＝未騎乘時取最大加速值。本專案實機量到衝刺約 ×1.3 | 表值與量測 CONFIRMED-local；「18 的處理方式」INFERRED |
| 7 | 中 | `modules/world_native/data/VELOCITY_CONTRACT.json`、`mount_profiles.jsonl.gz` | 坐騎速度來源未知（`docs/original-client-play.md:1893、1932`）；ACS 928 的值只有 Sapphire REF（`work/original-client-run/bridge_front.py:1173`） | 本機 MoveControl 第 1 列第 2 欄 6.0、第 2 列 9.0。本專案實機量到步行 6.13–6.26、陸行鳥 8.66–9.53 m/s：在量測誤差內相符，不算驗證。本機 MountSpeed 7／11／12 列＝(66260, 344, 12)／(66260, 348, 22)／(66260, 349, 23)，與 R10 說的「第 1 欄 ≥65536 是任務、第 2 欄是第二個條件、第 3 欄是 UI 排序」不衝突 | INFERRED（基礎速度欄與量測相容；「ACS 928 參數 1 直接轉 float32、不除 100、只在 MoveControl≠1 且 >0 時蓋掉基礎值」是 R10 的原碼判讀；伺服器該送多少 R10 自己說沒有證據） |
| 8 | 低–中 | `legacy/r5/loot/data/pool_audit.jsonl.gz`（Garland，322 組） | 寶箱內容 | 本專案 `data/original-client/items/loot.json` 的 `dungeonSources.chestCandidates` 已有 LuminaSupplemental 寶箱表（含社群回報機率），比 R10 完整。R10 多的是「5.3 起副本箱不出非飾品乙太裝」隔離清單（338 件） | INFERRED（R10 自標 `original_item_weights_recovered:0`） |
| 9 | 低 | `modules/duties/data/selected_mechanics.jsonl.gz`（BossModReborn@9d305ca，135 個機制 class）、`arr_route_scope.json` | 首領時間軸、25 個副本沒有戰鬥世界 | 本專案已用 BossMod（`docs/auto-rotation-design.md:23`，commit 較新）。可用的是清單：70058 前置閉包需要 13 個 CFC（4、2、3、1、6、8、11、15、16、56、57、58、830）與 27 個 QuestBattle；本專案 `data/original-client/duties` 目前有 cfc-2、3、4、56、66 | 清單 INFERRED；機制無新增 |
| 10 | 低 | `modules/enemies/data/spawn_candidates.jsonl.gz`、`modules/quest_dispatch/data/community_quest_ir.jsonl.gz`（Sapphire@620aed1，Global 3.3） | 討伐名稱、計數器 | 與本專案世界證據包同一來源。首卡任務有 IR 的：65643、65582、65883、65991、65584、65792；沒有的：65849、66090、65583、65646 | INFERRED（3.3） |

### 查不到或沒有幫助的

- **套裝效果、耐久 0**：`modules/equipment/README.zh-TW.md:81` 把特殊裝備效果、非全耐久都留成 gate，沒有規則。裝備稽核的 OPEN 不變。
- **青魔教學怪**：`world_views/blue_mage_spells`、`modules/jobs/data/blue_totem_links` 只有 AozAction／AozActionTransient 表值。`work/lane-blu/teach-table.md` 比它完整。
- **掉落機率**：R10 沒有任何原版權重。
- **ARR 副本 HP**：除 157、217 外沒有。
- **討伐名稱（BNpcName）**：路線檔與 ArrayEventHandler 關聯都只到 BNpcBase。
- **order-dp 場景號**：路線檔沒有場景號。
- **66728 的區域 4502966**：`world_object_locations` 0 筆；路線只給走到 (−461.72, 23.19, −369.13) 後 AutoOnEnterArea。
- **任務才給的技能**：`modules/jobs/data/quest_progression_links.jsonl.gz` 是 Quest 表 5,417 列的 ActionReward／ClassJobUnlock 等欄位，本專案可自行匯出。
- **以太之光落點**：`modules/world_server/data/aetheryte_landing_candidates.jsonl.gz` 552 筆，第一筆就是 `unresolved`、`live_teleport_verified:false`；沒有再查。
- **理符戰鬥流程**：只有 Leve／BattleLeve 等表列，沒有執行規則。
- R10 的 `server.py`、32 步 demo、`QuestTransactionBridge`：合成流程，沒有採用。

## 2. 各模組有什麼、本專案有沒有

| R10 位置 | 內容 | 本專案 | 見 |
|---|---|---|---|
| `modules/quests` | 路線檔 29,508 步、任務 dossier、ARR 閉包、predicate 案例 | 有來源快照，只抽戰鬥步驟 | 第 1、3 列 |
| `modules/quest_execution` | 全 5,417 任務獎勵欄、經驗／固定獎勵／選擇獎勵原碼案例、objective gates（來自路線檔） | 獎勵表已有；原碼語意沒有 | 第 4 列 |
| `modules/enemies` | BNpcBase dossier、歷史 HP 4,555 群、Sapphire 出生點與 5 條時間軸、QuestBattle dossier | Mappy／Sapphire 已有；ACT 首領 HP 沒有 | 第 5、10 列 |
| `modules/duties` | BossMod 機制契約、13 CFC＋27 QB 清單、隊友決策程式 | BossMod 已有 | 第 9 列 |
| `modules/equipment` | 穿戴檢查原碼案例、128 組起始配裝 | 表值已有；套裝效果兩邊都沒有 | 上節 |
| `modules/jobs`、`modules/rotation` | Action／Trait 表、量表欄位、素材路徑（pap／avfx／scd）、外掛循環原始碼索引 | 技能與量表本專案自有；素材索引用不到（原版用戶端自己播） | h 題 |
| `modules/world_native` | 速度、MountSpeed、飛行狀態碼、潛水、金蝶原碼判讀 | 沒有 | 第 6、7 列；飛行、潛水、金蝶未逐項查 |
| `modules/world_rules` | 傳送費、商店、回售、MGP 原碼案例（傳送費 296,726 組） | 未比對本專案傳送費規則 | 未查 |
| `modules/world_server` | 以太之光落點候選、layout 參照 | travel/aetherytes.json 已有 | 上節 |
| `modules/tw_protocol`、`protocol_predispatch`、`quest_dispatch`、`combat_native`、`native_index`、`host_integration` | 協定、場景 VM、戰鬥原碼、索引 | — | 其他題（a–i） |
| `legacy/r4` | 早期協定／Lua／世界原碼 | — | 其他題 |
| `legacy/r5`（loot、monsters、combat、event_reply） | Garland 掉落組、深層迷宮寶箱統計、HP 內插 | 寶箱表已有且較完整 | 第 8 列 |
| `legacy/r6`（catalog、encounters、production、world、navigation、faux） | 1138 張表全列、Trust／Dawn 表、生產採集、住宅／僱員／魔晶石 | 本機表可自行匯出 | 結論 2 |
| `legacy/r7`（progression、duties、cutscene、world_native） | 軍票／軍階／入隊 Lua 案例、行會令資料、過場原碼 | 未查（本專案有 9 個任務卡「grand company requirement」） | 未查 |
| `world_views` | 商店、傳送、Level 物件位置、裝備數值、青魔法、幻卡 | 表值可自行匯出 | 第 2 列 |
| `coverage/`、`MODULE_ASSEMBLY.json`、兩份 HANDOFF | 97 項功能清單、模組檔案清冊、接手說明 | — | 結論 6；說明未採用 |

## 3. 本專案可以改的地方

| # | 改哪裡 | 做什麼 | 還要實機量什麼 |
|---|---|---|---|
| 1 | `tools/server/build_travel_index.py`（產生 `data/original-client/travel/warps.json`；131088、131144 目前 `holders: []`） | 持有者解析加一條：EObj 第 0 欄指到 ArrayEventHandler 時，展開其中的 Warp 列。先補 2001711→131088、2002881→131144 | 點入口後用戶端送的請求與落點；前端沒有 warp 操作（`src/Reimagined.OriginalFront/TravelHost.cs:91-112`）仍要另外接；198、395 的入口 |
| 2 | `docs/original-client-play.md:3578`、`work/e25d/tools/small_gaps_e25d.py:89`、`data/original-client/quests/npc-placements-e25d.json` | 更正：1010849 有 Level 5580513（145），補上配置；查 65900 接任者是否應為 1010845 | 無（表列）；該 NPC 是否受任務顯示區間控制可之後看 |
| 3 | 新的抽取工具，讀本專案自己的 `work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/sources/stats_rewards/questionable_source_snapshot.zip` | 抽出非戰鬥欄位（TargetTerritoryId、SinglePlayerDuty、UseItem、Action、Emote、DialogueChoices、CompletionQuestVariablesFlags），與 R10 的 TC 移植版逐步比對差異 | — |
| 3a | `work/e25d/out/small-gaps.json` 的 `questBattleEntries`、`data/original-client/quest-battles/*.json` | 把 7 個入口的 seq 與互動對象寫成待量清單的預期值 | 入口場景號 |
| 3b | `work/e25d/tools/small_gaps_e25d.py:128-130` | 66280 定成「在座標做指定情感動作」；66053、66282 定成「經 2001711 進 212」；需要新的規則步驟型別 | 66280 情感動作的判定範圍與回報封包 |
| 3c | 任務定義產生器（`work/e25d/tools/build_playable_e25d.py`） | UseItem 66 步、Action 44 步逐個比對任務 Lua，確認是否該是「對物件用任務道具／技能」 | 用任務道具時用戶端送的請求 |
| 4 | `src/Reimagined.Runs/ClientQuests.cs:209-211` | 只改註記：輸入已與 ParamGrow 表值對上。R10 另指有「任務等級加位移」分支，確認 `questLevel` 有沒有含 QuestLevelOffset | 交任務時顯示的經驗值（65883 應為 1400） |
| 4b | `src/Reimagined.Runs/RunService.Quests.cs:184` | 目前只收索引或物品 ID；回傳 ≥1,000,000 時先減掉再比對 | 選 HQ 可選獎勵時的實際回傳值 |
| 5 | `data/original-client/duties/cfc-4.json:4199、4242、67`（bnpcNameId 1204／1382／1206） | 首領 HP 可填 3,828／4,785／5,869 當參考值，標 INFERRED（6.0 ACT） | 本機量不到原版 HP，標籤維持 |
| 6 | `docs/original-client-play.md:1933` | 衝刺的 OPEN 改寫成「Status 50 的 ParamEffect 18＋param 30」 | 無（已量到 ×1.3） |
| 7 | `work/original-client-run/bridge_front.py:1173`、`travel_flow.py:192` | 註記：928 的值是 m/s 整數、蓋掉 MoveControl 基礎值（R10 判讀）；預設仍不送 | 送 12／15 後量地面速度；飛行、潛水速度 |
| 8 | `data/original-client/items/loot.json` 的 `dungeonSources` | 檢查 Lv1–50 副本箱候選有沒有非飾品乙太裝 | 無 |

## 4. 邊界

- 本題沒有重做 a–i 各題，只對未解 ID 做有／無查核。
- 路線檔的 1710/1710 只證明它的 NPC／物件位置與本機表一致，不證明步驟順序或生成方式是伺服器行為。
- R10 的「原碼執行」是在模擬器裡跑固定 EXE 的片段，外部函式有替身。本檔一律當 INFERRED，除非本機表值或本專案實機紀錄另外對上。
- 沒有查的：`modules/world_rules`（傳送費、回售）、`legacy/r7/progression`（軍票、入隊）、飛行／潛水／金蝶、Garland 寶箱地圖座標。
