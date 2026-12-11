
## E24 副本戰鬥世界（沙斯塔夏）、傷害資料修正、任務研究與規則（2026-12-08）

標籤：MEASURED（實機記錄）、MEASURED-static（程式或資料靜態量測）、INFERRED（推論）、OPEN（未知）。零輸入：螢幕關閉，實機畫面全黑，依規則不喚醒；實機證據只有記錄。

### 1. 狀態總表

| 項目 | 狀態 | 證據標籤 | 檔案 |
|---|---|---|---|
| 1 任務系統：任務戰鬥、物件互動、到點等待、場景分派 | 部分：研究完成；規則端 interact 操作與通用職業類別門檻完成；前端路由、任務戰鬥導演、0x35 修正未做 | MEASURED-static | work/e24/gate-closure.json、work/e24/research/、src/Reimagined.Runs/ClientQuests.cs |
| 1／使用者指示 通用任務機制（全部 2.0 主線＋職業任務，資料驅動） | 產生器＋合併完成：playable.json 32 → 123 條（主線 71、職業 29 被前端提供）；覆蓋表完成；新角色可達 0（開場 cutscene／attune），職業鏈都停在 Lv1 之後 | MEASURED-static | 第 5b 節、work/e24/quest-coverage.tsv |
| 1 Lv52+ 13 個任務研究 | 完成（研究，不改編） | MEASURED-static | work/e24/research/lv52/records.json |
| 2 沙斯塔夏副本戰鬥世界 | 完成（規則端）；實機零輸入見第 5 節 | SELFTEST＋MEASURED 記錄 | src/Reimagined.Server/FieldWorld.Duty.cs、Territories.cs、Program.cs |
| 3 INDEX_COOL_S、用戶端拒絕目標的根本原因 | 原因查明（靜態），修正未做；繞過保留 | MEASURED-static | 第 4 節 |
| 4 ROG 實機節奏 | 見第 5 節 | MEASURED | work/e24/pacing/live-matrix.tsv |
| 5 event-entry、attune、坐騎熱鍵列、開場 181–183 | 未做 | — | — |
| 協調者插入項：傷害資料修正 1–5 | 完成；實測見第 3 節 | MEASURED／MEASURED-static | 第 3 節 |
| 協調者插入項：裝備稽核 (a)1–6、(b)7–8、(c) | 完成，套裝效果與大國防聯軍 OPEN；Lv70 學者向量依使用者指示忽略 | T1／T3／INFERRED | 第 3b 節 |

### 2. 沙斯塔夏副本戰鬥世界（duty-instance-map-v1，改編／implementation_choice）

- 以前（E16）：進副本後規則端凍結，副本裡沒有怪物、沒有戰鬥。現在 `OF_DUTY=1` 時規則端自己模擬副本（`OF_DUTY_COMBAT=0` 回到舊的凍結）。
- 地圖：TerritoryCatalog.RegisterInstance 把 1036（bg s1d1）的碰撞與場景標記登記為 Kind "instance" 的私人地圖；沒有出口（離開只能用副本的返回）。
- 怪物：data/original-client/spawns/encounters/1036.json（36 組、100 個位置，BNpcName 綁定；名稱來源 tc_sheet:BNpcName；位置等級 legacy_layout_candidate＝Sapphire 3.3 舊配置，與 cfc-4.json 的 AkuTrack 觀測交叉一致）。15 個名稱：古殼蟹、壞血野狗、巨蚌、影火、沙斯塔夏歐羅彭、洞穴海月水母、海虎牙 鄧恩、蛇尾海盜、蛇爪海盜、蛇眼海盜、蛇鱗海盜、鄧恩的護衛、銳牙夸爾、麥迪森船長、黑蝙蝠。副本內不重生；位置不存檔（存檔留在出發地）；極限技量表開啟（副本是唯一有極限技的地方），打到最終首領（鄧恩 1206）時 LimitFinalBoss（輕型小隊第 2 條）。
- 隊伍：DutyHost.FillParty 的 3 個職業（例如 GLA、CNJ、ARC）以野外招募隊友的規則加入（同一技能池、自動施放）；離開副本時解散。
- 首領：怪物死亡事件中 BNpcName 屬於 cfc-4 首領（1204 mid、1382 mid、1206 final）→ duty-op event boss-down；鄧恩倒下 → clear award（經驗 23500、金幣 400）。
- 全滅：整隊倒下且有交戰中的怪 → duty-op wipe；6 秒後（OF_DUTY_WIPE_RESTART_S，與前端導演的 restart 同步）全隊在入口站起，怪物已依野外規則回原位滿血（改編：原版的全滅回到起點）。只有玩家倒下時用戶端的「返回」→ 在副本入口站起（不是回城）。
- 時限：90 分（InstanceContent，client_sheet）到了 → abandon 返回出發地。
- 測試輔助（標示）：`duty next bosses|all`、`OF_DUTY_AUTOWALK=bosses|all`（脫戰 5 秒後把隊伍瞬移到下一個首領／最近的怪；不是原版的走路）、`duty world`（狀態）。
- 自檢（SELFTEST 60/60）：Lv24 角色 `duty start 4` → 在 1036、隊伍 4 人、100 個活的位置、名稱全在上述 TC 清單；用 `duty next bosses` 打倒 1204（tick 1378）、1382（5874）、1206（8398）→ award exp 23500；leave → 回到 140 出發點、招募隊員解散。
- 入口位置：cfc-4 entrance（373.248, 46.7292, −225.0198）是 INFERRED（停用的 EventRange 標記），規則端貼地為 y 46.66。
- 沒有證據、沒有做的（記錄缺口）：首領技能時間軸（cfc-4 只有 BossMod 技能名，沒有時間與傷害：首領只用一般攻擊）；首領 HP 用野外 v3 規則，不是首領數值（OPEN）；門、珊瑚機關、鑰匙、捷徑 EObj 狀態（OPEN：可能直接穿過）；等級同步 Lv18 沒有做（角色以原等級進場，OPEN）；麥迪森船長有 3 個位置（逃走再出現的劇本未知，目前第一隻倒下就算 boss-down）；副本內寶箱只由 `duty coffer` 與 clear 後的導演寶箱出現，沒有放在 9 個寶箱標記上。
- tools/job_audit/check_enemy_names.py：1902 個名稱 0 問題（work/e24/check-enemy-names.log）。注意：這個工具不讀 data/original-client/spawns（OPEN：工具擴充），1036 的名稱由自檢對 TC 清單檢查。

### 2b. 沙斯塔夏實機（批次 3 e24-dsas；這次螢幕開著，擁有者在看，畫面 work/original-client-run/logs/e24-dsas-1796766411-NN.png 是真的渲染證據）

- MEASURED（記錄）：進 1036、輕型小隊 4 人（GLA、CNJ、ARC）、100 個位置；三個首領依序倒下（1204、1382、1206）→ clear award（經驗 23500、金幣 400、寶箱 7）；測試輔助 `duty coffer 1` 給出物品 2683；離開。conn-watch 非本機連線 0、結束時 listener 0。
- MEASURED（畫面 71）：副本名「天然要害沙斯塔夏溶洞」、計時 83:29、隊伍列表 4 人、寶箱可選取。
- 擁有者點寶箱沒反應：記錄有 23 次用戶端 op 383（8 B，payload `0100f040 00000000`＝u32 0x40f00001，就是 clear 時 240 CreateTreasure 給的寶箱 entity；MEASURED），前端沒處理（只記第一次 UNHANDLED）。E24 已接上：op 383 → 每個寶箱只處理一次：送 940 OpenTreasure（開箱）＋規則 `duty-op coffer`（不帶 index＝下一個沒開的寶箱列）→ award 回來後照舊 6 s 後送 926 淡出；重複點擊與不認得的 entity 只記錄。副本中（OF_DUTY=1）之後每次未處理的 op 都記錄 payload。開箱動畫與物品進背包的畫面：待擁有者再點一次（click-session I 節）。物品是否出現在背包：規則端 GrantItem 已入帳；用戶端背包顯示未確認（OPEN）。
- 等級 44→49：通關 EXP 只給了一次（記錄只有一行 award），但給的是 TC 單位（InstanceContent 23500），直接加到專案曲線（CareerExperienceToNext＝100×等級，Lv44 只需 4400）上，所以跳 5 級。用戶端的經驗條用 ParamGrow（Lv49 需 259,000）。E24 修正：通關 EXP 和任務 EXP 一樣換算（round(23500 × 4400 ／ ParamGrow ExpToNext(44)＝187000)≈553）。打怪 EXP 與整條曲線要不要改用 ParamGrow：待決定（缺口）。
- 隊友疊在玩家身上：來自測試輔助 OF_DUTY_AUTOWALK 的瞬移（FieldWorld.Relocate，全隊同一點；INFERRED，正常遊玩不會用到）。
- 聊天「」任務開始的名稱是空的：導演封包缺內容名稱欄位或 ID（OPEN，還沒查）。
- 職能技能等新手指南彈窗：用戶端自己的新手指南，在 Lv 跳升時出現（INFERRED）。
- 等級同步 Lv18 沒做：用戶端顯示 Lv49（OPEN，原本就列為缺口）。

### 2c. 擁有者回報（寶箱開了沒有物品、副本人形怪沒穿衣服）與修正

- **寶箱物品進背包**：批次 4 擁有者點了寶箱，940 開箱已送出，規則端 award 給了物品 31423，但前端沒有收到任何背包訊息（規則的 GrantItem 只寫入 career，沒有走 InventoryHost）。修正：DutyHost.CofferGrant 接到 InventoryHost.OnCofferItem（GrantItem＋`Gain("coffer", …)`，key `coffer/<寶箱>`），發出 inv-loot 訊息，記錄 `DUTY coffer item … -> inventory lane`；背包的實際格子變化走與任務報酬相同的 InventoryHost 路徑（MEASURED-static；實機畫面見第 2d 節）。
- **原版的寶箱流程**：多人時物品進入戰利品分配視窗（需求／貪婪擲骰）。本作是單人＋AI 隊友：物品直接給玩家，隊友不擲骰，沒有分配視窗（**改編**，implementation_choice IC-LOOT-1）。
- **寶箱內容的來源**：沙斯塔夏的寶箱池取自 observation_cluster 表（work/world-evidence-pack 的觀測聚合，第 93 列：候選池，不是掉落率），來源等級 T3（社群觀測），INFERRED；機率均等是 implementation_choice。
- **通關 EXP**：改為和任務 EXP 同樣換算（RunService.GrantDutyClearExperience originalUnits）：round(23500 × CareerToNext(L) ／ ParamGrow ExpToNext(L))。
- **人形怪沒穿衣服**：原因是 data/original-client/bnpc-models.json 只涵蓋野外的 BNpcBase；encounters/（副本、任務戰鬥）的 base 沒有列，前端就用 ModelChara 0 生成，那是一個沒有裝備的人形（連蝙蝠都會變成人形）。修正：gen_bnpc_models.py 掃過 spawns/*.json 與 encounters/*.json 的每個 bnpcBase，依 TC BNpcBase→ModelChara、NpcEquip、BNpcCustomize 填入（舊條目不變）：1647 個 base，其中 803 個有 NpcEquip。修正前 1324 個 base 缺（work/e24/check-bnpc-models-before.txt）。
- 檢查 work/e24/tools/check_bnpc_models.py：每個放置的 base 都在表內；每個有 NpcEquip 的人形 base 都有裝備；PASS（work/e24/check-bnpc-models.txt）。缺口（TC 表 NpcEquip 為 0 的人形）：BNpcBase 0、439、470、3112（3112 在 134／135／141／145／148／154 區），照表生成不穿裝備，OPEN。
- 前端遇到表內沒有的 base 會記 `MODEL missing`（之前沒有記錄）。
- ENpcBase（事件 NPC）裝備：隊友外觀走 bf.look()；一般事件 NPC 由用戶端依 ENpcBase 自己畫，前端不送裝備（INFERRED，未逐一核對），列缺口。
- tools/job_audit/check_enemy_names.py：1902 個名稱 0 問題（work/e24/check-enemy-names-5.log）。

### 3. 協調者插入項：傷害資料修正（只改資料忠實度，沒有修正倍率、沒有改威力或怪物 HP）

| # | 修正 | 來源等級 | 檔案 | 驗證 |
|---|---|---|---|---|
| 1 | 推薦裝規則 IC-GEAR-2：依職業主屬性（STR／DEX／INT／MND）→ 物品等級 → 防禦；武器先比 WD；填滿每格（含副手、飾品）。來源：商店、任務報酬、副本掉落（協調者決定：副本裝算一般裝備，標示 `dungeon:LvN`）。沒有來源的更好裝備列在 `unverifiedBetter`（例如 Lv40 的 乙太綠金咒杖） | T1 物品表＋本機商店／任務；副本來源是社群資料（LuminaSupplemental，本機副本，REFERENCE） | work/item-data/build_all.py → data/original-client/items/starter-and-progression.json | THM 主屬性合計：Lv20 13→31、Lv30 11→47、Lv40 26→72、Lv50 192→358（work/e24/tools/gear_totals.py） |
| 1b | 實際能不能拿到（協調者要求核對）：多數推薦裝的唯一來源是副本首領掉落（社群資料），本作目前只有沙斯塔夏有戰鬥世界，寶箱池只含少數 Lv15 裝備。THM 125 格中 74 格只有副本來源，65 格目前**拿不到**；其他職業相同量級 | MEASURED-static | work/e24/gear-acquisition.tsv（work/e24/tools/gear_acquisition.py） | **OPEN**：OF_TEST_GEAR=level 的節奏量測穿的是目前拿不到的裝備 |
| 2 | f(WD) = floor(LevelMAIN × JobMod / 1000) + WD，JobMod 用 TC ClassJob 該職業主屬性係數（THM 105、BLM 115、CNJ 105、WHM 115、GLA 95、PLD 100…），不再是常數 115 | T1 ClassJob | src/Reimagined.Server/PlayerStatPipeline.cs、work/e21/gen_original_scale.py（k 表重算：level-health.json 只改 originalDamagePerPotency；monster-hp-v3.json 只改 g/e20F，maxHp 不變） | Lv90 WHM 截圖向量 3538 仍通過；Pacing checks 與管線同一路徑（0 失敗，work/e24/pacing-checks.log） |
| 3 | f(DET) 斜率 140（7.x）；坦克 Lv50 起 f(ATK) 斜率 56；Lv1–49 坦克斜率沒有來源，保留 75，INFERRED | T3（planner） | PlayerStatPipeline.cs、gen_original_scale.py | 同上 |
| 4 | Roguelike 倍率（potencyPerRank、frost_prism、astral_focus、被動槽）不能進入傷害路徑：新檢查 `e24_original_kit_has_no_roguelike_damage_multipliers`（MatrixJobs × MatrixLevels） | MEASURED-static | tests/Reimagined.Server.Checks/PacingChecks.cs | 通過 |
| 5 | 規則記錄每發技能：`TIMELINE damage <actor> <ability> action=<id> amount=<n> … target=<id>` | — | src/Reimagined.OriginalFront/Program.cs | 實機記錄有 target（第 5 節） |

離線矩陣（work/e24/pacing/matrix-spec.tsv，每隻命中次數／秒）：THM Lv1 2/2.5、Lv10 4/7.5、Lv20 3/5.0、Lv30 5/10.0、Lv40 5/9.5、Lv50 3/4.5；CNJ 3/5、7/16.5、4/7.5、6/12.5、6/12.5、4/9；GLA 2/2.5、4/7.5、3/6.5、4/7.5、6/12.5、4/6.5（其他職業在 tsv）。

OPEN（不調整）：Lv50 隱含 k 差 10–15%；種族 INT 差；Lv40 4 發在忠實資料下到不了（照實報告，不調）。

**實機零輸入重量（MEASURED，規則記錄；batch work/e24/live-batch-result-1.md，15 格，0 個非本機連線、結束時 0 個監聽）**：work/e24/pacing/live-matrix.tsv、live-cast-sequences.txt（work/e24/tools/pacing_from_logs.py）。「一隻」是同一目標的連續命中（間隔 < 20 s）的近似分組，不是死亡事件；範圍技打到旁邊的怪會多出 1 下的分組。每格：隻數／常見每隻命中數（含自動攻擊）／平均首末命中秒。

| 職業 | Lv10 | Lv20 | Lv30 | Lv40 | Lv50 |
|---|---|---|---|---|---|
| THM | 21／3／7.5 | 6／4／6.0 | 4／5／11.2 | 2／4（4、6）／10.8 | 16／3／7.2 |
| CNJ | 18／10／13.8 | 8／5／8.2 | 4／7／15.8 | 16／6／12.6 | 16／7／9.3 |
| GLA | 23／5／4.7 | 3／7／7.7 | 4／9／10.2 | 15／11／13.9 | 8（4 個是範圍技分組）／7–8／7.7 |

- 每格 ≥5 隻：Lv20／30（THM、CNJ、GLA）與 THM Lv40 沒達到（153 起點附近怪少、重生約 60 s）。
- THM Lv20–40 只用火炎；Lv50 才有雷電、冰結、轉換（例如 thunder 315＋49×n、fire 1023）。
- GLA Lv50 第 8 隻：圓形斬之後 33.8 s 只有自動攻擊（12 下），連擊停住，原因未查（OPEN）。
- CNJ Lv10 每隻 10 下、13.8 s：比 THM／GLA 慢很多（E20 已記錄 CNJ 偏慢），沒有調整。
- Lv20–40 的格子沿用 E23 的格子定義（OF_TEST_GEAR=level），規則與前端是同一個 E24 建置。
- ROG（項目 4）：batch 2 的 pkrog20／pkrog30 沒有量到。測試用角色注入被用戶端協定拒絕：「ClassJob 29 is not a starting class (CharaMakeClassEquip)」（work/e16/live/e24-pkrog20-inject.txt，MEASURED），角色清單是空的，pkrog20 以預設咒術士 Lv1 跑完、沒有交戰。要改走「先建起始職業 → 行會加入 → 換成雙劍士」的路線（OPEN）。

### 3b. 協調者插入項：裝備稽核（work/lane-gear-audit/audit.md）與使用者 12-08 指示

| # | 項目 | 結果 | 來源等級 | 檔案 |
|---|---|---|---|---|
| (a)1 | 種族／性別限制（EquipRestriction → EquipRaceCategory）、大國防聯軍裝備 | EquipInto 回 `race-gender-restricted`（與商城 ClientStore.CanEquip 同一判斷）；大國防聯軍裝備回 `grand-company-restricted` 並記錄（大國防聯軍系統沒做，OPEN） | T1 表 | ItemCatalog.cs、ClientInventory.cs、RunService.Items.cs |
| (a)2 | 耐久 0 的裝備不給屬性 | CurrentStats 只算 Condition > 0 的裝備 | T3（consolegameswiki），INFERRED | Program.cs CurrentStats |
| (a)3 | HQ 與特殊加成分開 | build_all.py：只有 ItemSpecialBonus == 1 寫成 hq，其他寫成 `special {kind, param, values}`；CanHq=false 的裝備取得時一律 NQ | T1 表 | work/item-data/build_all.py、ClientInventory.Add |
| (a)4 | 套裝效果 | ItemSpecialBonus／ItemSeries 只有標籤，沒有規則：OPEN，沒做 | — | — |
| (a)5 | 每格屬性上限 | cap = round(ItemLevel[ilvl][param] × BaseParam 百分比[slot] / 1000)；HQ 加成夾在上限內，NQ 不減 | T1 數值；欄位對應與取整 INFERRED | data/original-client/items/stat-caps.json（work/e24/tools/build_stat_caps.py）、PlayerStatPipeline.cs |
| (a)6 | Lv70 學者向量 | 使用者 12-08：**完全忽略**（舊版本截圖），不加檢查、不調整，標「版本未確認」 | — | — |
| C | 治療職攻擊魔法威力 = MND | `AttackMagicPotency = 主屬性`（治療職 MND、法系 INT）；傷害路徑本來就用主屬性。依使用者指示核對：Lv90 WHM 截圖向量沒有攻擊魔法威力值，無法用它驗證；現行來源 consolegameswiki Attributes 頁「Mind … also affects attack magic potency when role is Healer」→ 保留修正，標 T3 | T3（現行社群資料） | PlayerStatPipeline.cs；自檢 E24 gear audit |
| C | DEX 職的物理攻擊力 | 沒有來源前不改，維持 STR（OPEN） | — | — |
| C | 平均物品等級 | 12 格、雙手武器算兩次、空格 0、下取整：保留為 implementation_choice，加擁有者點擊 N8 | INFERRED | ClientInventory.cs |
| (b)7 | 隊友穿推薦裝 | companionLook 依推薦裝重寫（外觀）；數值仍跟隨隊長規則（部分） | — | data/original-client/progression/*.json（work/e24/tools/companion_look_from_recommended.py） |
| (b)8 | 染色／投影 | 一律 0（記錄）；頭盔／武器顯示切換封包沒找（OPEN） | — | — |
| (c) | 之後的系統 | 只記在 docs/tasks.md | — | — |

自檢（E24 gear audit 區塊）：物品 2970 種族限制 3 被拒、新手武器 CanHq=false、1618 special kind 2、2055 以 HQ 加入變 NQ、攻擊魔法威力＝主屬性、上限表載入。

### 3c. 協調者插入項：職業量表稽核（work/lane-gauge-audit/audit.md，依其修正順序）

| # | 項目 | 結果 | 證據 | 檔案 |
|---|---|---|---|---|
| 1 | 格鬥士身形 | 盜龍身形 108、猛虎身形 109、魔猿身形 107 綁到 9 個招式的 applyStatus（Status 表描述「擺出○○身形」對技能說明的「○○身形」） | T1 | data/jobs/pugilist-starter.json |
| 2 | 狀態送出 | EmitStatuses 也送 CombatWorld.ActorStatuses 裡有 TC id 的狀態：歌 2216–2218、鷹眼 3861、猛者強擊 125 | MEASURED-static | Program.cs EmitStatuses |
| 2 | 歌的量表計時與旗標 p2／p9 | 沒做（前端 gauge_wire） | — | — |
| 3 | 火焰在靈極冰／暴雪在星極火 | 只解除相反元素（不給星極火／靈極冰、不給雲砧）。核對各等級說明：火焰 [2-41] 與 [42-100]、暴雪 [1-100] 都寫「只會解除」；中火焰／中暴雪、大火焰寫「同時解除」（照舊轉換）。資料旗標 `oppositeElementOnlyClears` | T1 | Casting.cs、blackmage-v31.json、GameplayKeys.cs；Combat.Checks `e24_fire_in_umbral_ice_only_clears_and_astral_fire_stops_mana_regen` |
| 3 | 靈極魂 | 戰鬥中可用：靈極冰 +1、Lv58 起靈極心 +1、依層數回 2500/5000/10000 MP（以 +1 之後的層數，前後未說明 OPEN）；脫戰：最大層、靈極心最大、MP 不滿回 10000 | T1 16506 [35-57]/[58-100] | Casting.cs |
| 3 | 星極火期間 MP | 不自然回復 | T1 特性 296 | CombatWorld.UpdateResources |
| 3 | 冰火減傷 | 星極火時冰系 −10/20/30%、靈極冰時火系 −10/20/30% | T1 特性 296/458/459 | Casting.cs |
| 3 | THM 節奏重量 | 見下（batch 3） | MEASURED | — |
| 4 | 沒有狀態 id 的 buff／DoT | 綁定：戰逃反應 76、預警 74、壁壘 77、復仇 89、死鬥 409（說明「HP 無法減少到 1 以下」）、戰慄 87、風蝕箭 129、毒化 179、中度毒化 189、鼓舞 297（只給鼓舞激勵之策）、猛槍 1864、原初的直覺 735、無中生有 1217、節制 1872、奪取 638（受傷加重有多列，638 為 INFERRED）。士氣高揚之策（說明只寫「防護罩」，沒有名稱）與庇護所（739／1911 兩列）不綁，OPEN | T1 名稱＋說明；同名多列者 INFERRED | data/jobs/*-starter.json、job-promotions.json（備份 work/e24/backup-jobs/） |
| 5 | 騎士忠義 | 每次自動攻擊命中 +5（本作現在有自動攻擊），拿掉每 3 秒 +5 的替代 | T1 特性 209 | AutoAttack.cs、JobData.cs、pld.kit.json |
| 5 | 白魔百合計時、療傷效果提高 155；學者以太超流限戰鬥中與 167/188/3583；召喚寶石／卡邦庫爾；格鬥士鬥氣；忍者結印 496；吟遊詩人詩心 | 沒做（OPEN，依稽核順序是下一步） | — | — |
| 6 | 量表 HUD 依職業任務開關（68128、67217、67256、66586、66592） | 沒做（OPEN）：資源目前只看等級 | — | — |
| 7 | 元素球 | 使用者確認是原版記憶。新開關 `OF_BLM_ELEMENT_STATUS=1`（預設關）：每個顯示中的咒術士／黑魔（玩家與隊友）依層數送 173–175／176–178，歸 0 移除；測試指令 `/say blmstatus on|off`（前端已轉送）。兩種都列入點擊清單 O0a／O0b | T1（Status→StatusLoopVFX 11–16→VFX 140–145） | Program.cs、bridge_front.py |
| — | 連擊高亮機制、靈極冰回 MP 的層數時點 | OPEN | — | — |

**本批的一個錯誤（已修，已記錄）**：batch 2 執行中我改了 data/jobs（加 `oppositeElementOnlyClears`），而實機用的規則建置還沒有這個鍵的處理，dsas 與 pkrog30 兩格在啟動時就因 SkillCatalog.Validate 例外結束（6 秒）。資料檔是實機共用的，之後只在批次之間改。重建 work/original-front-build 後在 batch 3 重跑 dsas。

### 3c-2. 量表對規格的逐職業差異檢查（協調者 d.3：以 gauge-rules.json 為規格）

工具 work/e24/tools/gauge_engine_diff.py（輸出 work/e24/gauge-engine-diff.txt）：對 work/lane-gauge-audit/data/gauge-rules.json 每個職業組的每個量表元素，比對引擎的表示（data/jobs/curated/<job>.kit.json 的 resources，或引擎寫死的黑魔欄位）、上限與解鎖等級，以及每個「獲得／消耗」技能在規則資料裡有沒有對應的量表鍵。上限／解鎖不符算失敗；沒有引擎表示的元素列為 OPEN。

| 結果 | 內容 |
|---|---|
| 上限／解鎖不符 | 0（之前 2）。學者以太超流是工具的分組錯（把 SCH 組對到 ACN 套件），已修。詩心（repertoire）：規格 Lv30 是賢者的敘事謠／軍神的讚美歌的詩心效果（沒有計數，cap None）；引擎 Lv52 起算的是放浪神的小步舞曲（完美音調）層數，標為已檢視（INFERRED，待畫面） |
| 這次修的技能鍵 | 秘銀暴風連擊 Lv74 起 +20 獸魂（T1 說明 16462 [74-100]「獲得20點獸魂」；新鍵 comboGaugeGainFromLevel）；連珠箭 Lv25 起 20% 鷹眼 30 s（T1 106 [25-100]；新鍵 hawksEyeFromLevel）；開膛槍的龍槍綁定 Status 2720（T1 drg 說明連結）；療傷 Lv32 起 15% 給「中療傷效果提高」155，15 s，下一次中療傷不耗 MP 並消耗（T1 120 [32-100]、Status 155 說明；procStatus.freeNextSpellFor） |
| 誤報（引擎有，工具沒認出來） | 黑魔的星靈移位、大暴雪／中暴雪／中火焰／大火焰的元素轉換、靈極魂、魔泉的雲砧與悖論、雷雲（Thunderhead）、火苗（Firestarter）、守護姿態、鷹眼、歌、猛者強擊、格鬥士身形：引擎用 element／swapElement／useOutsideCombat／restoreManaFraction 等分支處理。工具已加對照表 |
| 仍是 OPEN（引擎沒有） | 騎士 安魂祈禱／悔罪（Lv68）；武僧 鬥氣（15）、氣息（18）、必殺技能量（60）；龍騎士 紅蓮龍血（60）、龍眼（90）；吟遊詩人 靈魂之聲（80）；忍者 結印（30，技能本身不在規則資料）、風刃（54）、忍氣（62）；召喚 召喚寶石（6）、卡邦庫爾（2）；學者 異想量表（70）、小仙女（4） |

Combat 檢查新增 `e24_gauge_diff_mythril_tempest_beast_gain_from_74_and_freecure_frees_cure2`：119／119（work/e24/run-combat-gauge2.log）。

騎士忠義（d.2）：規則端是原版規則，每次自動攻擊命中 +5、上限 100、Lv35 特性 209 解鎖，**只有 PLD**（209 是 PLD 的特性；GLA 沒有忠義量表）。Combat `e24_pld_oath_gains_5_per_auto_attack_and_gla_class_has_none` 通過。批次 4 的 GLA 實機只送了一次 ActorGauge 0，符合 GLA 沒有量表。擁有者看到「只有空和滿」推測是以前每 3 秒 +5 的替代規則時的 PLD 畫面（INFERRED）。資源只從角色自己的職業套件讀（JobResources.KitResources），GLA 不會借用 PLD 的定義。

### 3d. 協調者插入項：出手時序（work/lane-timing-audit/audit.md；擁有者回報「技能還沒打到 HP 就先降」）

依稽核修正清單的順序處理：

| # | 修正 | 狀態 | 標籤 | 位置 |
|---|---|---|---|---|
| 1 | HP 跟著命中走 | 主機在 Diff 一開始先讀本次事件。命中（damage 非 DoT、healed 非 HoT、enemy-hit）造成的 HP 變化，送出時帶 `reason=effect` 與 `inst`。前端把它延到「Effect 實際送出時間＋HIT_DELAY_S」才送；同一角色後到的 HP 排在後面，不會插隊。MP 不延後：玩家與隊友的 MP 立刻送出，HP 仍是畫面上的舊值。StatusEffectList 沿用畫面上的 HP（a['hp']／player_hp 在命中時才更新）。Effect 晚送或送不出時，HP 跟著往後延 | 封包順序：前端單元檢查＋實機（見下）；HP 條實際何時動：OPEN（擁有者 P1） | Program.cs Diff/Show；bridge_front.py r_hp/_hp_release/_note_hit/_push_hp |
| 1 | EffectResult 0x3E2／EffectResultBasic 0x118 | 沒試。「用戶端只靠 Effect 會不會降 HP 條」也沒測 | OPEN | — |
| 2 | 擊倒在命中之後 | r_death 依時間判斷：等到 max(延遲中的最後一筆 HP, 最後一次對它送出 Effect＋HIT_DELAY_S) 才送。原因：本次 tick 被打死的怪已不在 view 裡，死亡前不會有 hp 訊息。主機屍體留場改為 3 s＋HIT_DELAY_S | 同上 | bridge_front.py r_death/_death_release；Program.cs Diff |
| 3 | 命中延遲的來源 | 本機查過：FFXIVClientStructs ActionEffectHandler（work/world-evidence-pack/v2/research_completion/combat_stats/repositories/aers__FFXIVClientStructs/.../ActionEffectHandler.cs；只讀，沒執行）。用戶端把每個 Effect 放進 32 格佇列，收到該技能／目標的 EffectResult 時才標記 TargetConfirmed（REFERENCE）。逐技能命中幀在 ActionTimeline .tmb 裡，沒解析。在找到之前，延遲統一用 `OF_HIT_DELAY_S`（預設 0.6 s，implementation_choice，不是原版值；設 0 就是舊行為） | implementation_choice | bridge_front.py HIT_DELAY_S；Program.HitDelaySeconds |
| 4 | 自動攻擊的專門分支 | 玩家的自動攻擊（Action 7/8）不再走 _seq0_effect。用戶端沒有詠唱、也沒有排入中的請求時，送 seq 0 Effect；否則每 0.1 s 重試，最多 1.5 s；仍送不出時，在 HP 落下那刻從目標送 ActorControl 23 飄字。其他送不出的玩家 Effect（seq-0 競態）也改成送飄字。HP 不會在沒有任何顯示的情況下下降 | 前端單元檢查；實機見下 | bridge_front.py _player_auto_effect/_hit_text_only |
| 5 | 規則詠唱＝用戶端詠唱 | 原版職業路線（ActorState.OriginalKit，由 run.OriginalKit 複製；隊友由同一個 RunService.EnterFieldRun 建立，也是原版職業路線，MEASURED-static）不套 Roguelike 的 castTimeMultiplier 被動。詠速／技速係數（PlayerStatPipeline）實際套用到 GcdTicks 與 CastDuration，截到 10 ms（截斷步驟是 implementation_choice）。前端每次玩家詠唱記 `CLIENTCAST`；規則詠唱比所有狀態調整後的預期都短時，記 `TIMELINE cast-shorter-than-client`。隊友沒有收到屬性，係數固定 1（缺口） | Combat 檢查；實機 CLIENTCAST 見下 | Casting.cs、Kit.cs、CombatWorld.cs、State.cs、Program.cs |
| 6 | 隊友詠唱中不插能力技 | BeginAbility：原版職業路線、非 client-timed 的角色，詠唱中一律回 actor-busy（極限技除外）。ProtectAgainstWarnings 也走 BeginAbility，同樣被擋。舊的 Roguelike 檢查（詠唱中用 Surecast／魔泉）保留在非原版路線。另加 `TIMELINE ally-cast/ally-damage/ally-utility/ally-heal` | Combat 117/117（新增 e24_timing_original_kit_…） | Casting.cs |
| 7 | 冷卻與次數比對 | LoadSheetActions 加上 cooldownSeconds（以表定解鎖等級的 cooldownByPermanentLevel）與次數（arrowChargeGroup 的 baseCharges，或 maxCharges／chargesByPermanentLevel）對 Action 表比對：0 不符。稽核列的 3 項是誤報：魔泉在 Lv30 依等級表為 120 s（Lv84 才 100），失血箭／死亡箭雨用 baseCharges 2 | MEASURED-static（SHEET 行） | Program.cs LoadSheetActions |
| 8 | 記錄 | `CLIENTCAST`、`HPSEND … reason inst held/released`、`HIT`、`AUTO shown/suppressed`、`TIMELINE auto`、`TIMELINE ally-*` | — | — |

閘門：work/e24/tools/hit_timing_gate.py（每筆延後送出的命中 HP 前面都要有同目標的 HIT，間隔 ≥ 延遲；每次擊倒都在最後一次 HIT 之後 ≥ 延遲）。GCD、能力技與動作鎖的違規數用 work/lane-timing-audit/tools/timing_audit.py。實機結果見 TIMING 區塊。

TIMING 區塊（批次 4，零輸入；MEASURED 封包順序，不代表畫面已正確）：

| 格 | 延後送出的命中 HP | 擊倒 | 自動攻擊 | 規則詠唱－用戶端詠唱 | GCD 間隔－需要 | 能力技間隔－冷卻 |
|---|---|---|---|---|---|---|
| e24-pkthm30-1796767249 | 27／27 在 HIT 後 ≥0.6 s | 4／4 在最後一次 HIT 後 ≥0.6 s | —（THM） | 20 次全部 +0.006 s（CLIENTCAST：係數 0.982，規則 1.967 對預期 1.964；0 次 cast-shorter-than-client） | 最小 −0.003 s | 最小 +0.019 s |
| e24-pkgla40-1796767566 | 189／189 | 15／15 | 82 次 seq-0 顯示、0 次只剩飄字（之前 E24 批次 1 的 pkgla40 有 24 次 NOT shown） | — | 同上（兩格合計） | 同上 |

- hit_timing_gate.py：GATE PASS（0 違規）。
- timing_audit.py 的「HP 在 Effect 當刻或之前」：4 筆。這是配對方式造成的誤判：它把每筆 UpdateHpMpTp 配到最近的 Effect；HP 現在延後 0.6 s，上一下的 HP 剛好落在下一個 Effect 前 0.26 s，而立刻送出的 MP（帶舊 HP）也算成一筆 HP。這個工具的 HP 欄已不適用，HP 改用 hit_timing_gate（依 instance 與目標配對）。
- 沒量到：用戶端畫面的 HP 條與飄字何時動（螢幕關閉；擁有者 P1–P3）；EffectResult 0x3E2／0x118；隊友時序（本批的沙斯塔夏格有隊友，`TIMELINE ally-*` 見第 2b 節後的補記）。

### 4. 研究結果（MEASURED-static，用戶端執行檔與本機資料；沒有實機）

**任務鏈的阻擋點（work/e24/gate-closure.json，work/e24/tools/gate_closure.py）**：57 個鎖技能任務的前置閉包。每條職業鏈在 Lv5–15 就遇到第一個任務戰鬥：MRD 65849 Lv5；CNJ 65627、ROG 65662、GLA 65797、ACN 65992 Lv10；THM 65886、LNC 65591、ARC 65604、PGL 66094 Lv15。鏈中還需要 interact-eobj、deliver-item（M2）、wait-at-location、investigate、use-emote、use-action-at-location。多數 Lv30+ 的門檻還需要主線 66049（不在職業檔裡）。所以本批沒有任何職業任務能完整可玩，過渡規則 OF_QUEST_LOCK_INTERIM 繼續有效。

**任務戰鬥綁定（work/e24/research/qb/binding.json）**：Lv≤30 共 48 場。沒有任何 TC 用戶端的敵人配置；39 場 bound-reference（Sapphire 舊配置同 instance/base/位置，AkuTrack 一致，0 衝突）、7 場只有 AkuTrack（ROG QB90–96）、QB22 部分（base 639 無名）、QB53 沒有用戶端配置。有劇本的戰鬥：THM 15（睡眠＋藥）、ROG 10（潛行）、PGL 30、ROG 30。沒有敵人技能時間表；時限 30（單位分，INFERRED）。**慣例衝突（請協調者決定）**：野外怪已接受同一 Sapphire legacy_layout_candidate 等級，但 work/lane-scenes 把 Sapphire 接合只當 nameCandidate。

**任務戰鬥的導演流程（用戶端靜態）**：director 0x8006 在 0xb48cf0 註冊（factory 0xc7ed20）；QB 列來自目前區域 TerritoryType +0x28；開始 vf 0x910 送 CT 801 p1=0；DirectorUpdate 0x4000000x 對 QB 無作用；計時來自 Notice id 0 count 2（開始、長度）；DirectorVars seq 0xFE = 失敗。順序：InitZone → PlayerSpawn（+0x40 = 0x8006xxxx）→ ACS 100 → 等 CT 801 → Notice＋DirectorVars；GameProgress type 13 scene 60000 開始；通關 = scene 60001 再 6。（未實作）

**0x35（e21-eq3）**：EventFinish 0xb6ba40 不碰 fw+0x3c50；槽位在 marshal 0xb4f560 對每個狀態都會釋放。收到回覆就證明槽位已空，所以 e21-eq3 的 0x35 是零輸入造成的（沒人點對話）。修正方向：同時只有一個未回覆的 EventPlay；收到 0x35 重送該場景，不前進。（未實作）

**索引重用（INDEX_COOL_S）**：DeleteActor 0xa71670 以索引同步清除，0.48 s 重用不是原因。風險是「重用後才到的舊 DeleteActor 會刪掉新的角色」；目前前端是先送 DeleteActor 再釋放索引（bridge_front.py r_despawn），所以這個風險在現行順序下不會發生（MEASURED-static）。INDEX_COOL_S 保留。E22 的「用戶端沒送請求」要另找原因（見下）。

**用戶端拒絕目標 m153.2299756**：拒絕檢查有距離／判定圈（566）、高度（566）、面向（565）、視線從 y+2（562）、地面射線 12 m（563）；IsTargetable 需要模型已載入。花蠅群 BNpcBase 41 → ModelChara 59 是飛行群，y 範圍 −0.17..11.03。修正方向：y 貼地、新角色出現後延遲施放、記錄用戶端訊息 id。（未實作；繞過保留）

**Lv52+ 13 個任務（work/e24/research/lv52/records.json，以 work/quest-data/build_quest_steps.py 建）**：只有 67215 是純對話鏈；任務戰鬥 114／115／126／133／134／168 未改編；討伐步驟只有 BNpcBase（未綁 BNpcName）；use-emote 不支援。66134 的前置任務列為黑魔 67213，需再查（疑點）。

### 5a. 任務規則（本批完成的部分）

- AcceptBlock 一般化：TC ClassJobCategory 名稱（class-*.json 原文）→ 允許的職業（劍術士 GLA/PLD、格鬥士 PGL/MNK、斧術士 MRD/WAR、槍術士 LNC/DRG、弓術士 ARC/BRD、幻術士 CNJ/WHM、咒術士 THM/BLM、巴術士 ACN/SMN/SCH、雙劍士 ROG/NIN，各特職名稱只允許該特職）。成員關係 INFERRED（同 E14 咒術士規則；沒有重讀 ClassJobCategory 的每職業欄）。
- 新規則操作 `quest-op interact {questId, eobj}`：interact-eobj／wait-at-location／investigate／enter-area 步驟，EObj 必須是該步驟目標（playable.json 步驟的選用欄 `targetEobj`）。前端的路由（EObj 的 EventStart、到點判定 IC-QAREA-1）OPEN。
- 自檢：劍術士類別只允許 GLA/PLD；65797 的 wait-at-location 只接受 EObj 2001426（指定地點）。

### 5b. 通用任務機制與 2.0 覆蓋表（使用者 2026-12-08 指示：整個 2.0 主線＋Lv1–50 職業／特職任務，資料驅動，不手接）

**產生器（IC-QGEN-1，implementation_choice）**：work/e24/quest-tools/build_playable_general.py（E19 產生器的一般化副本；E19 原檔不變）。輸入同 E19：work/quest-data/cache/records.json（Quest 表＋Lua 靜態）、data/original-client/quests/scenes/<id>.json（場景對照）、NPC／怪物配置。改動：
- 路線門檻：任何 msq:* 或 class:* 成員（原本只限咒術士＋烏爾達哈）；三條主線路線都給 routeOrder。
- 職業類別：全部；接任務時規則端依職業檢查（ClientQuests.CategoryJobs）；每個職業的起始職業變體都保留。
- 等級上限 50（原本 20）。
- 物件／地點步驟（interact-eobj、wait-at-location、investigate、enter-area）不再排除：標 capability `eobj-interact`，步驟輸出 `targetEobj`（EObj id、名稱、區域、Level 列、座標、半徑）與 `areaRows`；use-emote → `emote`；attune-aetheryte → `attune`。
- 討伐數量規則同 batch-2（Quest 表 ToDoQty，沒有就用 Lua 計數器上限，`qtySource` 標示）。
- 不變的門檻：場景對照（不可有未對照步驟、不可只有 order-dp 對照）、NPC 配置、討伐目標要有 BNpcName 與怪物配置、計數器是 UI8、副本進場、大國防聯軍。
- 合併（work/e24/quest-tools/merge_install.py）：已安裝的 32 個條目原樣保留（含 batch-2 討伐數、E21 行會加入、66069 場景修正），新增 91 個，依前置任務重新排序並重算 needsTestGrant（只有前端會提供的任務能滿足後續任務的前置）。結果 123 個條目；安裝前的檔案存在 work/e24/quest-tools/out/playable.installed-before-e24.json。
- 前端不改：E20 D 的 capability 門檻（event_flow.SUPPORTED_CAPABILITIES = guild-join、scene-zone-move、hand-over）讓有 cutscene／attune／eobj-interact／emote／quest-battle 的任務留在清單但不會被提供，所以不會接了卡住。

**技能鎖過渡規則同步修正**：E23 的 OF_QUEST_LOCK_INTERIM 以「在 playable.json 裡」判斷鎖技能任務是否可玩；一般化清單會放進前端還不提供的任務（66608、66620、66633 是鎖技能任務，都被 capability 擋住），會把技能永久鎖住。改為 `QuestCatalog.Reachable`：在清單內、capability 都由前端提供、前置任務（all/any、別名）也同樣可達，才算可玩（src/Reimagined.Runs/ClientQuests.cs、RunService.QuestPlayable）。`targetEobj` 讀取同時接受 `eobjId`（產生器輸出）與 `eobjBaseId`。報酬選擇（optionalItems，合併後 41 條）沿用 IC-Q-CHOICE-1（規則端）與 scene_flow 的 choice，舊清單已有 8 條，不另設 capability。

**前端提供與否用前端自己的門檻判斷**：work/e24/tools/front_offer_check.py 只 import event_flow／scene_flow（不改檔、不連線），以 Lv50、前置全完成的鏡像呼叫 `_available`。實機批次模式（OF_SCENES_NEW=1、交物開啟）123 條中提供 100 條；預設模式 70 條（多出的是 scenesBlocked 與交物關閉）。結果 work/e24/front-offer.tsv。

**覆蓋表**：work/e24/quest-coverage.tsv（每個任務：步驟類型、狀態、阻擋原因、新角色可達、開場後可達、需要的 capability），彙總 work/e24/quest-coverage-summary.json，工具 work/e24/tools/quest_coverage.py。狀態只是 playable.json 成員＋前端門檻（MEASURED-static），本批沒有在用戶端跑完任何新任務。

| | 總數 | 前端會提供 | 在清單但被擋 | 擋住（產生器門檻） | 新角色可達 | Lv1 主線視為完成後可達 |
|---|---|---|---|---|---|---|
| 2.0 主線（msq-arr.json） | 298 | 71 | 16（cutscene 6、attune 7、emote 1、quest-battle 1、eobj＋QB 1） | 211 | 0 | 5（最高 Lv4） |
| 職業／特職 Lv1–50（class-*.json） | 183 | 29 | 7（eobj-interact 1、quest-battle 1、eobj＋QB 5） | 147 | 26（行會加入等 Lv1） | 26 |

全部 481 個任務需要的 capability（不論是否被擋）：eobj-interact 140、quest-battle 99、hand-over 65、scene-zone-move 64、cutscene 62、emote 10、guild-join 9、attune 7。被擋住的 358 個裡，91 個也需要任務戰鬥；只因場景對照被擋的 102 個。

擋住的原因（一個任務可有多個）：主線 場景只有 order-dp 對照 124、NPC 配置 87、討伐計數器不是 UI8 54、未對照步驟 46、討伐目標沒有怪物配置 31、副本進場 20、BNpcBase 沒有 BNpcName 19；職業 order-dp 100、BNpcBase 沒有 BNpcName 84、計數器 65、未對照步驟 55、副本進場 13。計數器一項多數是討伐目標的 ToDo 索引沒解出（255）。

**安裝時抓到的兩個規則端載入錯誤（已修）**：自檢第一次跑時 QuestCatalog.Load 例外，實機前端也會在啟動時同樣當掉：(1) 任務戰鬥的放置紀錄在 records 裡是沒有 seq 的「步驟」，產生器現在跳過並寫到任務的 `questBattles`；(2) 66335、66537 的討伐目標 ToDo 沒有 UI8 計數器，產生器新增門檻「討伐目標自己的 ToDo 必須有 UI8 計數器」。修正後 SELFTEST 67/67、test_event_flow 62/62。

每條主線第一個停下的任務：烏爾達哈 66207 美味的慰勞品（Lv4，order-dp）；格里達尼亞 65981 追蹤可疑者（Lv5，order-dp）；利姆薩 66079 海詞石窟的潛伏者（Lv5，eobj＋任務戰鬥）。新角色連開場都過不了：三城的歡迎任務需要 cutscene（開場區 181–183），冒險者入門需要 attune。

結論：整個 2.0 主線有兩類阻擋，規模相當：(1) 資料：場景對照（order-dp 只靠順序推定、未對照；需在用戶端量測每個 NPC 互動的場景號）、NPC 配置、討伐綁定；(2) 前端機制：EObj 互動（140 個任務）、任務戰鬥（99）、cutscene（62）、開場與 attune。

**主線需要的副本與任務戰鬥**：work/e24/quest-coverage-duties.tsv。主線與職業任務引用 26 個副本／討伐戰（沙斯塔夏 cfc 4 只有規則端戰鬥世界；其他 25 個沒做）與 100 場任務戰鬥（全部沒做：需要 director 0x8006；入口對照 order-dp 51、join 23、structure 13、order-exact 6、沒有 7）。

### 6. 偏離任務說明的地方

- 任務項目 1：規則端與資料產生器完成，playable.json 一般化擴充（第 5b 節）；前端（EObj 路由、到點、0x35 重送、任務戰鬥導演、emote）沒改，因為實機批次執行期間不能改前端 Python。依說明先做項目 2，再依使用者指示做通用機制。
- 副本：首領機制只用一般攻擊（沒有時間軸證據）；門與機關沒做；等級同步沒做。
- 推薦裝的副本來源是社群資料（LuminaSupplemental），不是 TC 驗證；而且實際遊玩大多拿不到（1b）。
- 節奏量測沒有每格都到 5 隻（見第 5 節）：起點附近只有少數怪，等重生約 60 s。

### 7. 剩下的缺口（依重要性）

1. 場景對照：224 個任務（主線 124、職業 100）只有 order-dp、101 個有未對照步驟；整個 2.0 主線的主要阻擋。需要每個 NPC 互動的場景號量測（或可靠的靜態規則）。
2. 開場：三城歡迎任務的 cutscene（開場區 181–183）與冒險者入門的 attune；沒有這兩個，新角色一個主線任務都接不到。
3. 任務戰鬥導演（0x8006）＋任務戰鬥規則接到原版路線（100 場）；之後才能接 Lv1–30 職業任務。
4. 討伐綁定：BNpcBase 沒有 BNpcName（職業 84、主線 19）、沒有怪物配置（主線 31）、計數器不是 UI8（46）。
5. 任務 EObj／到點的前端路由；0x35 重送修正；P9 自動前進測試輔助。
6. 副本（25 個沒有戰鬥世界）與沙斯塔夏：門／機關、首領時間軸、首領 HP、等級同步、寶箱標記位置、其他副本的戰鬥世界。
7. 推薦裝與實際取得一致（副本掉落）；節奏量測改用拿得到的裝備再量一次。
8. 用戶端拒絕目標修正（貼地、延遲）；check_enemy_names.py 擴充到 data/original-client/spawns。
9. event-entry、坐騎熱鍵列。
