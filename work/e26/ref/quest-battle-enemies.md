# quest-battle-enemies：任務戰鬥與任務事件敵人（R10 參考包交叉核對）

日期：2026-12-12。離線、唯讀；沒有啟動遊戲／伺服器、沒有執行參考包內任何程式、沒有改專案其他檔。
參考包 = `D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10`（下稱 R10，UNVERIFIED）。
本文所有「R10 Lnnn」是該 .jsonl.gz 解壓後的列號。工具都在 `work/e26/ref/tools/quest-battle-enemies_*.py`（只用標準庫 + 專案既有的 `work/quest-data/common.py` 讀本機 TC 表）。

標記：**CONFIRMED-local** = 本機 TC 表／本機 Lua 靜態資料／專案檔自己就能證明；**INFERRED** = 只有外部來源（Sapphire Global 3.3、Questionable 路線、BossMod）或推論；**CONTRADICTED** = 與本機資料衝突。

## 0. 結論（先看這裡）

| # | 發現 | 狀態 | 價值 |
|---|---|---|---|
| A | `build_scenes.py:221` 把所有 YesNoQuestBattle 場景一律標成 `QUESTBATTLE0`；本機 Lua 靜態資料顯示第二場用 `QUESTBATTLE1`（65592 s10→QB55、65975 s7→QB10、66103 s8→QB34）。這就是 QB55／10／34「沒有入口」的原因 | CONFIRMED-local | 高 |
| B1 | 7 個沒入口的任務，R10 的 Questionable 路線給的（序列、物件）每一個都是本機 TC Quest 表在該序列的 listener；提示場景編號由本機 Lua 決定 | CONFIRMED-local | 高 |
| B2 | 「互動該物件就播任務戰鬥提示」這個因果 | INFERRED | 高 |
| C | 以「任務＋QB」為鍵對照 103 筆：提示場景在專案 scene map 的配置與路線一致 42、不同 52、專案未配置 3、路線沒給物件 6（附錄 A）。多數是專案早一個序列或選了別的角色 | INFERRED（系統性線索，需實機抽驗） | 高 |
| D1 | QB53 敵人 0 隻的原因：18 個 INIT_(P_)POP 參數值不是 TC Level 列，產生器只收有 Level 列的 | CONFIRMED-local | 高 |
| D2 | 這 18 筆的座標／Base／名稱 id 在本機 world-evidence-pack 的 Sapphire layout 已有（18／18），名稱 id 對得到 TC BNpcName；作為 TC 配置仍是 reference tier | INFERRED | 高 |
| E1 | QB72 的 8 個未綁名稱：R10 也沒有（Sapphire name=0、無觀測） | 無新資料 | 低 |
| E2 | QB76 唯一未綁的 `INIT_POP_KEEP_TARGETING`（Base 2043）是輔助物件，不該進波次 | INFERRED | 中 |
| F1 | K2 的 37 個步驟中 33 個：路線同序列的 Combat 目標 Base = 專案事件敵人 Level 列的 Object（同一批怪） | CONFIRMED-local（兩邊資料相符） | 中 |
| F2 | K2 不是單一規則。Sapphire 3.3 的 7 個對應 handler 分三型：對話生怪→擊殺前進（3）、進區生怪→擊殺後對話才算（3）、進區生怪→擊殺不需要（1）；路線樣式把 28 個任務分成同樣兩大類 | INFERRED（要實機） | 高 |
| G | 導演流程：R10 只有 Sapphire 3.3 的順序（進場場景 1 → 回傳 → commence → success → setSeq），沒有任何 TC 7.3 的封包／opcode。專案自己的靜態反組譯（docs/original-client-play.md:3022）比它具體 | 無可直接採用的協定資料 | 低 |
| H | 5 場有 Sapphire 邏輯的任務戰鬥（QB11/15/19/35/37）都是「首領先出、依首領 HP 門檻出增援」，與專案改編的「小怪波次→首領最後」相反 | INFERRED（改編依據可換） | 中 |

## 1. 專案現況（核對用）

- 規則端：`src/Reimagined.Runs/QuestBattles.cs`（QuestBattleDef／QuestBattleRun，波次 = adaptedProposal 改編）；`ClientQuests.cs:423` `IsK1Step`（有事件敵人且無 ENpc 目標）、`:442` `EventEnemyKilled`；K2 只記錄不前進。
- 前端：`scene_flow.py:226-235` 提示場景回 1 → `battle-enter`；`:283-330` `QuestBattleRun` 只發請求（M4 未量測）。`QuestHost.cs:208` 已接 `quest-event-enemy-kill`，但開關是 `QuestHost.cs:26` `EventEnemiesEnabled => QuestCatalog.FrontServedCapabilities.Contains("event-enemies")`，而 `ClientQuests.cs:98` 的集合目前是 `guild-join, scene-zone-move, hand-over, cutscene`（`event_flow.py:358` 相同）—— 所以事件敵人生成目前是關的，`quest-battle` 也不在內。
- 資料：`data/original-client/quest-battles/` 103 場；index 的 entry 信心 order-dp 53／none 7／join 24／structure 13／order-exact 6。
- 任務戰鬥導演（專案自己的用戶端靜態結果）：docs/original-client-play.md:3022（director 0x8006、CT 801、Notice、scene 60000／60001）。**沒有任何任務戰鬥在用戶端跑過。**

## 2. 任務戰鬥入口

### 2.1 產生器錯誤（CONFIRMED-local）

`work/lane-scenes/build_scenes.py:220-222`：

```
if x["battle"]:
    d["startsQuestBattle"] = {"define": "QUESTBATTLE0", "questBattleId": defines.get("QUESTBATTLE0"), ...
```

本機 `data/story/scenes/<q>.json`（client-lua-static）每個 `yes_no_battle` 步驟都帶實際的 define：

| 任務 | 場景 | 本機 Lua define | 已安裝 scene map 標的 | R10 VM 呼叫（all_scene_vm） |
|---|---|---|---|---|
| 65592 | 3 / 10 | QUESTBATTLE0 / **QUESTBATTLE1** (=55) | QB8 / QB8 | `YesNoQuestBattle(8)` L163；`(55)` L177（_0 檔） |
| 65975 | 3 / 7 | QUESTBATTLE0 / **QUESTBATTLE1** (=10) | QB9 / QB9 | `(9)` L3355；`(10)` L3363（_0 檔） |
| 66103 | 5 / 8 | QUESTBATTLE0 / **QUESTBATTLE1** (=34) | QB33 / QB33 | `(33)` L3909；`(34)` L3915（_0 檔） |
| 65612 | 2 / 11 | QUESTBATTLE0 / QUESTBATTLE0 | QB2 / QB2 | 兩個都 `(2)`，L501／L519（_2 檔） |

修法：改讀該場景 `yes_no_battle` 的 `args[0].define`，再查 defines。65612 是例外：Lua 兩個場景都傳 QUESTBATTLE0，見 2.3。

### 2.2 7 個沒有入口的任務

R10 來源：`modules/quest_execution/data/quest_progress_execution.jsonl.gz` 的 `steps[]`（Questionable 台服移植版路線 `ffxiv-tc-port/Questionable@d846d27`，`interaction = SinglePlayerDuty`）。「本機 listener」= `work/quest-data/cache/records.json` 的 `listenerParamsRaw`（TC Quest 表）。提示場景 = 本機 Lua 靜態。

| QB | 任務 | 路線：序列／物件／區域 | R10 列 | 本機 listener（物件, 序列） | 提示場景（本機 Lua） | 專案 scene map 現況 |
|---|---|---|---|---|---|---|
| 55 | 65592 命運的長槍 | seq 5／EObj 2000978 沾滿血的豬牙／152（Index 1） | L57 | (2000978, 5) 有 | 10 | seq 5 的 2000978 被配到場景 8（空）；場景 10 被配給 seq 4 的 2000089 |
| 3 | 65612 毫無迷惘的眼瞳 | seq 2／EObj 2000709 指定地點／153（Index 1） | L77 | (2000709, 2) 有 | 11（見 2.3） | 2000709 配到場景 12（空）；場景 11 配給 seq 1 的 2001841 |
| 90 | 65662 中飽私腹 | seq 6／ENpc 1010213 維・凱碧／129 | L127 | (1010213, 6) 有 | 13 | 場景 13 在 unusedScenes；seq 6 配場景 8 |
| 40 | 65886 狂猛之危 | seq 4／EObj 2001470 指定地點／145 | L351 | (2001470, 4) 有 | 13 | 場景 13 在 unusedScenes；2001470 配場景 10 |
| 10 | 65975 勇氣的證明 | seq 2／ENpc 1000448 富爾克／154（Index 1） | L440 | (1000448, 2) 有 | 7 | 場景 7 配給 seq 2 的 1000450（且標成 QB9） |
| 34 | 66103 拳聖 | seq 4／ENpc 1003890 維格法爾／130（Index 1） | L568 | (1003890, 4) 有 | 8 | 場景 8 配給 seq 3 的 1003830（且標成 QB33）；1003890 沒有互動 |
| 5063 | 70127 皇都伊修加爾德保衛戰 | seq 1／ENpc 1006454 馬瑟蘭／155 | L4592 | (1006454, 1) 有；(5020000, 2) 是結果列 | 2（`YesNoQuestBattle(5063, true)`，_2 檔 L42369） | 場景 2 在 unusedScenes；seq 1 的 1006454 配場景 3（過場） |

- 狀態：物件是該序列的 listener、提示場景編號 = CONFIRMED-local；「互動這個物件就播提示場景」= INFERRED（Questionable 是實際跑過的自動化路線，但不是本機證據）。
- 7 個入口都不是「前一序列交代任務的 NPC」；3 個是 EObj（65592、65612、65886，指定地點類），所以需要 `eobj-interact` 能力才進得去。
- 65886 另有 `modules/quest_execution` 的「本機完整交易政策」，README 自己標成 `local_route_reconstruction_65886_v2`，只當線索。
- QB5063（還有 5060、5061）不在 TC QuestBattle 表：本機 `C.rd('QuestBattle')` 查 5063 無此列，R10 的 201 列 dossier 也只到 0–200。第二個參數 `true` 表示它走別的表／副本類型（INFERRED）；專案檔 `5063.json` 的 sheet 全是 null、territory 空，應改列為「非 QuestBattle 表的單人副本」另案處理。

### 2.3 65612 的第二場（QB3）

- 本機 Lua：場景 2 與 11 都呼叫 `YesNoQuestBattle(QUESTBATTLE0)`（=2）。本機沒有任何場景用 QUESTBATTLE1（=3）。
- Sapphire 3.3 `ClsArc006.cpp`（R10 `modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoW/ARC/ClsArc006.cpp`）：Actor1 1000795 在 Seq1 → Scene00002 → `Questbattle0`（:86-89、:181-197）；Eobject1 2000709 → Scene00011 → `Questbattle1`（:134-139、:291-307）。注意兩處 `createAndJoinQuestBattle(...)` 都在 `/* … */` 註解區塊內（:194-197、:304-307），實際執行的是「QuestBattle content is currently broken」訊息＋直接 `setSeq`；這裡只取「哪個場景對哪一場」的作者意圖。
- Questionable：seq 1 物件 1000795（Index 0）、seq 2 物件 2000709（Index 1）。
- 兩個外部來源一致：場景 11 的提示雖然帶 QB2 的 id，伺服器開的是 QB3。INFERRED；這個要實機看提示視窗顯示哪一場。

### 2.4 全部 103 場對照（系統性問題）

工具 `quest-battle-enemies_appendix.py`（只印到 stdout）。**鍵必須是「任務＋QB」**：QB19 由 65797／65824 共用、QB54 由 65627／65683 共用，而 `quest-battles/<qb>.json` 每場只有一份 entry（例：19.json 的 promptScene 7 是 65824 的；65797 自己的 Lua 是場景 5）。所以這裡的「專案」取自各任務的 `quests/scenes/<q>.json`：本機 Lua 判定的提示場景，被 scene map 配給哪個（序列, 角色）。

| 結果 | 數量 | 說明 |
|---|---:|---|
| 一致 | 42 | 專案（序列, 物件）= 路線 |
| 不同 | 52 | 全表在附錄 A |
| 專案未配置（提示場景在 unusedScenes） | 3 | 65662、65886、70127 |
| 路線沒給 DataId | 6 | 65849、66596、66602、66608（QB72）、66614（QB74）、66632（路線只給序列與區域） |

- 有 DataId 的 97 筆路線，物件 **全部** 是本機 TC Quest 表該序列的 listener（CONFIRMED-local 的部分只有這一點）。
- 可由本機 listener 列檢查的規律（對這 97 筆計算，INFERRED）：
  - 有 5020000 結果列在序列 D → 入口在 D−1：**15／15**。
  - 有 5000000 列在序列 S → 入口就在 S：**14／18**（不符：65662 列在 seq 4、路線 6；65682 列在 2、路線 7；65684 列在 1、路線 5；另 1 筆）。5000000 在這些任務是別的步驟的敵人群組，不能當入口規則。
  - 其餘沒有這兩種列的，只能看路線。
- 專案 `scene_mapper.py:104-112` 的「提示接在前一序列 NPC 的說明場景後面」是 52 筆不同的主要來源（典型：專案 seq N−1／交代任務的 NPC，路線 seq N／現場的 EObj 或另一個 NPC）。
- BLM／THM 門檻任務：QB42 65888 路線 seq 5／1002310（專案 seq 4／1001709）；QB74 66614 路線 seq 2、沒給物件（專案 seq 1／1001709）；QB40 65886 專案未配置；QB41／43／73 一致。

### 2.5 專案可以改什麼

1. `work/lane-scenes/build_scenes.py:220-222`：define 取自場景本身（CONFIRMED-local，可直接修）。
2. `work/lane-scenes/scene_mapper.py:104-112`：入口配置改成「該 QB 的入口互動 = (序列, 物件)」表驅動；表先用路線填，tier 標 T3／INFERRED，並用本機 listener 列驗證（97／97 通過）。表的鍵是「任務＋QB」（QB19、QB54 各有兩個任務）；`quest-battles/<qb>.json` 的 `entry` 也要改成每個任務一筆。附錄 A 的 55 筆（52 不同＋3 未配置）都由這張表處理，不要逐個手改。
3. `build_quest_battles.py:55-66` `entry_of`：`startsQuestBattle.questBattleId in (qbid, None)` 在修好 1 之後才會對到第二場。
4. `data/original-client/quest-battles/5060|5061|5063.json`：標成非 QuestBattle 表。
5. 實機最便宜的一筆：65886（THM Lv15，EObj 2001470 在東薩納蘭 [-24.865, -25.333, 321.962]）—— seq 4 互動後是否出現 QB40 的提示。它同時驗證「EObj 入口」這一型。

## 3. QB 53／72／76 資料

來源：R10 `modules/enemies/data/quest_battle_dossiers.jsonl.gz`（53=L54、72=L73、76=L77）、`quest_battle_spawn_links.jsonl.gz`。本機：`quest-battle-enemies_tc.py` 直接讀 TC QuestBattle／Level／BNpcName。

### 3.1 QB53（65997 巴術最高級命題的證明，區域 288 e0056）

- 本機 TC QuestBattle 列 53 有 43 個參數，含 18 個 `INIT_P_POP_*`／`INIT_POP_*`（值 4256368–4256719）。**這 18 個值在 TC Level 表都沒有列**（CONFIRMED-local）；只有 4 個 `INIT_ENPC_POP_0n`（Level type 8）與 2 個 `LOC_POS_ACTORn`（type 5）有列。所以 `build_quest_steps.py:461-467`（只收 pack 的 Level 連結）產生 0 隻敵人。
- 這 18 筆在本機 `work/world-evidence-pack/.../tables/sapphire_legacy_layouts.jsonl.gz` **已經有**（18／18 個 id 都查到，territory_id 288，group `QB_CLSARC_300_001`，Base／Name id 與下表相同）—— 與 R10 spawn_links L687–L704 是同一份 Sapphire 3.3 layout。R10 沒有多給東西，只是指出該看哪裡。
- 內容（座標／等級 = Sapphire 3.3，reference tier；名稱 = 用 id 讀本機 TC BNpcName，逐字一致）：

| 參數 | layout id | BNpcBase | BNpcName | TC 名稱 | Lv |
|---|---|---|---|---|---|
| INIT_P_POP_01（友軍） | 4256368 | 2075 | 1493 | 先知 克・莉霞 | 30 |
| INIT_P_POP_PET（友軍寵物） | 4256369 | 2076 | 0 | （無） | 30 |
| INIT_POP_A_01–05 | 4256381, 4256382, 4256711, 4256712, 4256718 | 2071 | 1951 | 啟明星號的掌帆員 | 27 |
| INIT_POP_B_01 | 4256383 | 2072 | 1952 | 啟明星號的操舵員 | 27 |
| INIT_POP_C_01–04 | 4256530, 4256531, 4256707, 4256708 | 2073 | 1954 | 啟明星號的砲擊手 | 28 |
| INIT_POP_D_01, D_02, E_03 | 4256706, 4256717, 4256719 | 2078 | 1968 | 啟明星號的瞭望員 | 27 |
| INIT_POP_BOSS_B | 4256387 | 2074 | 1967 | 船醫長 赫斯克斯克拉特 | 30 |
| INIT_POP_BOSS_C | 4256540 | 2079 | 1969 | 啟明星號的補帆員 | 30 |
| INIT_POP_BOSS_A | 4256716 | 2080 | 1500 | 黑心的杜斯瑪伽 | 31 |

- 觀察（INFERRED）：BOSS_A／D_02／A_05／E_03 的座標與 `INIT_ENPC_POP_01–04`（杜斯瑪伽＋3 個海盜的手下，本機 Level 列）幾乎重合（例 BOSS_A [0.12, 16.35, 22.5] 對 ENPC_POP_01 [0.085, 16.347, 22.394]），即開場的 ENpc 換成敵對 BNpc。另有 `INIT_MAMONJIN=4263912`、`POS_MAMONJIN_POP`、`STATUS_CUSTOM_BUFF_MAMONJIN=688`、`DEF_ACTION_SUMMON_PET_BNPC=1307`，機制未知。
- Sapphire `SinkingDoesmaga.cpp` 是空樣板（onInit／onUpdate／onEnterTerritory 全空，R10 audit L95），**沒有波次／勝敗邏輯**。
- 可改：`work/lane-scenes/build_quest_battles.py:86-110` 加一條後備 —— 參數名符合 `INIT_(P_)?POP` 且值不是 Level 列但在 `sapphire_legacy_layouts` 有同 id 且 territory 相符時，用 Sapphire 座標建列，`label` 標 `reference-layout (no TC Level row)`。同樣情況可能不只 QB53（index 的 enemyPlacements 1342 對 R10 的 1237 條 link，建議順便掃一次）。名稱 tier 維持 reference。
- 入口：專案 seq 7／1005236（order-dp），路線 seq 7／**1005235**（R10 L462，本機該序列 listener 有）。

### 3.2 QB72（66608 蒼天之龍騎士，區域 316）

- 8 個敵人列本機都有 TC Level 列（type 9；Base 1591×1、1593×1、1592×6）—— 位置 CONFIRMED-local。
- 名稱：Sapphire layout `bnpc_name_id = 0`（R10 L990–L997），R10 `enemy_dossiers`（L1592–L1594）`names_from_historical_evidence` 只有 id 0、沒有任何觀測。**R10 沒有可用的名稱**，維持未綁定。
- 線索（R10 讀的 TC BNpcBase 欄位，INFERRED，本機未用具名欄位重讀）：1591 有 BNpcCustomize 312＋NpcEquip 714（人形 = 埃斯蒂尼安）；1593 ModelChara 480、Battalion 0（非敵對的機關物件 `DRGON_HEART`）；1592 ModelChara 80、Scale 3（`DRAGON_POWER`）。所以波次「1 → 2 → 3 逐波全滅」的改編對 1593 可能不成立。
- 參數還有 `EOBJ_DAMAGE_RANGE_FIRE=4313761`（本機 Level type 45，EObj 2002273）、`STATUS_CUSTOM_DRAGON_EYE_POWER=698`、`DEF_ACTION_DRAGON_BLESS=1063`／`DRAGON_DIVE=1064`。Sapphire `IntotheDragonsMaw.cpp` 空樣板。
- 要量測：實機進場看三種單位的名牌；在那之前這場不能列為資料完整。

### 3.3 QB76（66620 鎮撫的儀式，區域 320）

- 37 個 type 9 列都有本機 Level 列；33 個敵人名稱 R10 與專案一致（1927 古代橡樹妖、1929 硬殼蟹、213 扼蔓食腐獸、1451 光靈），友軍 1452／1422／1423／1450。
- 唯一未綁：`INIT_POP_KEEP_TARGETING`（4306921，Base 2043，name 0）。R10 dossier L2044：ModelChara 480；同一個 Base 也出現在另外兩個場景的 layout（`QB_JobWar001_002`、`LVD_EPIC_BATTLE`）。判讀：鎖定用的輔助物件，不是要打倒的敵人（INFERRED）。
- 專案問題：`build_quest_battles.py:49` 的正則把它分成 `group-K`，於是進了 adaptedProposal 的波次，`QuestBattleDef.Complete` 因此為 false。可改：`wave_of` 對沒有 BNpcName 且名稱含 `KEEP_TARGETING`／`NOTAR` 的參數回 None 並放到 `otherLayout`。
- 另：`BNPC_BASE_TYPE_TRENT/OTYU/CRAB/ANGER` 四個參數與 Level 列的 Object 一致（1701／1703／1705／1704）；勝敗條件與長老樹（Base 1702 友軍）有關的可能性高，Sapphire `HeartoftheForest.cpp` 空樣板，無來源。

## 4. K2：步驟同時有事件敵人與對話目標

### 4.1 Sapphire 3.3 的 7 個對應 handler

R10 `modules/quest_dispatch/data/community_event_graph.jsonl.gz`（列號見表）已比對 handler 常數與 TC Quest 表：7 個的 `ENEMYn`／`EVENTRANGE0` 全部相等、`constant_mismatches` 空；本機 `spawn-groups-e25d.json`／`kill-bindings.json` 也有這些 Level 列（例 4100865）。原始碼在 `modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/…`。

| 任務 | handler（R10 列） | 生怪時機 | 擊殺的作用 | 對話的作用 | 型 |
|---|---|---|---|---|---|
| 66311 異邦的羈絆 | GaiUsa702（L290） | seq 3 與 Actor2 **1006679** 對話 → Scene00003，`createBNpcFromLayoutId` 在該函式內（:165） | `onBNpcKill` → setSeq(4) | seq 4 再對話 | A |
| 66314 威爾雷德的邀請 | GaiUsa705（L293） | seq 1 與 Actor1 **1006228** 對話 → Scene00002 生 2 隻（:158-159） | 計數到 2 → setSeq(2) | seq 2 再對話 | A |
| 66446 洗清嫌疑 | GaiUsb801（L345） | seq 1 與 Actor1 **1006407** 對話 → Scene00002 生 Enemy0（:194） | → setSeq(2) | — | A |
| 66335 推理的熱情 | GaiUsa904（L300） | 進入 EVENTRANGE0 → Scene00002 生怪（:168） | setUI8AL(1) | Actor1 **1007541**：`UI8AL != 0` 才播 Scene 4（成功），否則 Scene 3 | B |
| 66422 冰雪大地 | GaiUsb604（L339） | 進入 EVENTRANGE0 → Scene00002 生 2 隻（:176-177；已生或已滿不再生） | UI8AL +1 | Actor1 **1006731**：`UI8AL < 2` 播 Scene 3（拒絕），否則 Scene 4 | B |
| 66157 同謀之影 | SubWil113（L231） | 進入範圍 → Scene00007 生 2 隻（:252-253） | （空） | Actor6 **1003975**（seq 2）：敵人還在場播 Scene 8，否則 Scene 9 | B |
| 66154 背後的同謀 | SubWil110（L228） | 進入範圍 → Scene00010 生 2 隻（:292-293） | （空） | Actor1–3 **1003942／1003943／1003944** 各自 +1，滿 3 → SeqFinish；不看擊殺 | C |

粗體的角色 id 都等於專案該 K2 步驟的對話目標（definitions-e25d.json 的 `targetEnpc`，見 4.3 的表）。

- A 型：對話目標就是生怪的開關；擊殺讓序列前進（不是「先殺才能談」）。
- B 型：擊殺是對話生效的前提；沒殺時播的是另一個「拒絕」場景。
- C 型：擊殺不是條件。

### 4.2 本機 Lua 的佐證（client-lua-static，`data/story/scenes/<q>.json`）

| 任務 | 場景形狀 | 與 handler 是否相符 |
|---|---|---|
| 66335 | s2 = ScenarioMessage；s3 = ScenarioMessage；s4 = 只有 return | 相符（s2 進區提示、s3 拒絕、s4 成功） |
| 66422 | s2 = ScenarioMessage；s3 = ScenarioMessage；s4 = TurnTo＋Talk… | 相符 |
| 66157 | s7 = ScenarioMessage；s8 = LogMessage；s9 = Talk | 相符 |
| 66154 | s10 = ScenarioMessage；s2／3／4 = 只有 return | 相符 |
| 66311 | s3 = LogMessage＋Talk＋ScenarioMessage；s4 = 一般對話 | 相符 |

這同時表示專案 scene map 在這些步驟的 order-dp 配置很可能不對（INFERRED：外部 handler＋場景形狀，不是本機證明）：例 66422 專案把 s2 配給 ENpc 1006731、s3 配給 area 725、s4 配給 EObj 2002503；handler 是 範圍→s2、ENpc(AL<2)→s3、ENpc(AL≥2)→s4。66335 同型。

### 4.3 28 個 K2 任務的分類（Questionable 路線，R10 `quest_progress_execution`）

工具 `quest-battle-enemies_k2join.py`：把專案的 K2 步驟（`definitions-e25d.json`／`-e25c.json` 中同時有 `eventEnemy` 擊殺與 `targetEnpc` 的步驟，28 個任務共 37 步）與路線同序列的步驟對起來。

| 路線樣式 | 任務（步驟的序列） | 步數 | 對應型 |
|---|---|---:|---|
| 只有 `Combat`、`EnemySpawnType = AfterInteraction`，同序列沒有後續 Interact | 65682(4)、65768(1,3,5,7,9)、65800(1)、65900(2)、65994(2)、66311(3)、66314(1)、66446(1)、66601(4)、66604(1)、66605(1)、66606(3,5,7)、66630(2,4,6)、67249(4)、67562(3,5)、69398(2)、69419(1) —— 17 個任務 | 25 | A（66311／66314／66446 有 handler 佐證；其餘 14 個任務**只有路線樣式**） |
| `Combat (AutoOnEnterArea)` 之後同序列有 `Interact`，而且 Interact 的角色 = 專案的對話目標 | 65589(3)、66002(2)、66154(1)、66157(2)、66335(1)、66422(1)、67225(1)、67255(3) —— 8 個任務 | 8 | B 或 C（handler：66157／66335／66422 = B，66154 = C；其餘 4 個只有路線樣式） |
| 路線該序列沒有 Combat，或樣式不同 | 66629(1)：只有 Interact；66637(2)：Action／WalkTo；66726(3)：WalkTo＋Interact；66726(4)：Combat 沒列目標，之後 Interact 2003347（≠ 專案目標 1008276） | 4 | 無法分類 |

- **33／37 步**：路線 Combat 的目標 id 集合包含專案事件敵人的 BNpcBase（= TC Level 列 type 9 的 Object），序列也相同。例 66314 seq 1：專案 Base 2257／2258（Level 4279871／4279874），路線 kill = [2257, 2258]。兩邊說的是同一批怪（CONFIRMED-local 的只有這個對應）。
- 限制：R10 的正規化把 Combat 步驟的 `DataId`（AfterInteraction 要先互動的對象）丟掉了，所以「互動對象 = 專案的對話目標」在沒有 handler 的 14 個 A 類任務上無法由 R10 直接確認；依據只有「該序列有對話目標、路線卻沒有另外的 Interact 步驟」。要看 Questionable 原始 JSON（R10 沒附路線原檔）或實機。
- 路線的 `CompletionQuestVariablesFlags`（例 66154 三個 Interact 各帶 64／32／128；67225 的 Combat 帶 `[1,…]`）是作者觀察到的任務變數讀法，可當 B／C 的線索，不是伺服器寫入規則。

### 4.4 專案可以改什麼

- `ClientQuests.cs:419-427`：K2 拆成三型，資料驅動（每步一個欄位，例如 `eventEnemyMode: spawn-on-talk | kills-gate-talk | ambush-only`）。
  - A：第一次對話（或調查 EObj）不前進，只觸發生成；`EventEnemyKilled` 全滅後 `Advance`（等同 K1，只是生成時機是互動後）。
  - B：`Talk` 在群組未全滅時拒絕（前端播拒絕場景），全滅後才前進。
  - C：擊殺不計。
- 前端 `scene_flow.py:255-266`：B 型需要「同一個 ENpc 依狀態播不同場景」，目前一個互動只有一條場景鏈。
- 資料：先填 7 個有 handler 的（tier T3／INFERRED），其餘 A 型 14 個用路線樣式填並標更低一級。
- 實機最便宜的一筆：**66314**（A 型，seq 1 對話後是否生 2 隻、打完是否直接到 seq 2）與 **66422**（B 型，不殺直接談是否播 s3 而且不前進）。兩筆就能分辨三種讀法。

## 5. 事件敵人的生成／消失

| R10 的說法 | 來源 | 對專案 | 狀態 |
|---|---|---|---|
| 生成是「每個玩家一份」：`createBNpcFromLayoutId(layoutId, hp, Enemy, player.getId())`，再用 `getActiveBNpcByLayoutIdAndTriggerOwner` 防止重複生成 | SubWil110:287-293、GaiUsb604（onWithinRange） | 單人作品無差別；重點是「已存在就不再生」 | INFERRED |
| 進區型：離開再進來，如果沒有活著的而且計數未滿，會再生一次 | GaiUsb604 `!enemy0Spawned && !enemy1Spawned && UI8AL < 2` | spawn-groups 的 AutoOnEnterArea 可照這條做重生條件 | INFERRED |
| 擊殺依 **layout id**（Level 列）認帳，不依名稱 | 6 個 handler 用 `bnpc.getLayoutId()`（SubWil110 用 `getBNpcNameId()` 比 layout 常數，是它自己的 bug） | 與 `ClientQuests.cs:495` 一致 | INFERRED（與專案規則相符） |
| HP 引數（413、1220）原始碼自己標 TODO | 同上 | 不要採用 | — |
| 任務戰鬥 layout 的 `nonpop = 1`（不自動出現，由腳本生成）、`popInterval 120` | spawn_links 63 列（QB53／72／76 全部） | 與「導演生成」一致，無新規則 | INFERRED |
| 消失規則 | 沒有（Sapphire 腳本不處理） | 專案的 `despawnAtSeq`（TC listener，client-sheet）仍是唯一來源 | 無資料 |
| `EnemySpawnType` | Questionable 路線 | 專案 `questionableSpawnType` 已採用同一來源 | 無新增 |

## 6. 任務戰鬥導演流程

R10 只有 Sapphire 3.3 腳本層的順序（`modules/enemies/provenance/sapphire/.../ChasingShadows.cpp:213-330`、`legacy_quest_programs.jsonl.gz` 5 列）：

1. `onPlayerSetup`：設定玩家座標／朝向（QB11 [323, -1.28, -320]；專案改編起點 [318.423, -1.28, -327.112]，相差約 8 m）。
2. `onEnterTerritory`：對導演播 **場景 1**，旗標 `NO_DEFAULT_CAMERA | CONDITION_CUTSCENE | SILENT_ENTER_TERRI_* | HIDE_HOTBAR | DISABLE_STEALTH | 0x00100000 | LOCK_HUD | LOCK_HOTBAR | DISABLE_CANCEL_EMOTE`，等場景回傳後才算進場完成。
3. `onDutyCommence`：生成敵人與友軍、設定初始仇恨。
4. `onUpdate`：玩家倒下 → `fail()`；敵人數為 0 → `success()`。
5. `onDutyComplete`：任務 `setSeq`（QB11／35／37 設 2；QB15／19 是目前序列 +1）。

對照：

- 本機 TC QuestBattle 表有任務的 196 列中，`QuestBattleScene` = 1 的 191 列、= 2 的 5 列（CONFIRMED-local，專案檔 `sheet.questBattleScene`）；不是全部都是 1，進場場景要照表取值。它就是第 2 步的場景編號這一點是 INFERRED；專案靜態流程（play.md:3022）寫的是 GameProgress type 13 scene 60000／60001，兩者不衝突但要實機確認進場時是否還要先播導演場景 1。
- 勝利後的序列：專案 `resultSequence`（QB11=2、QB15=4、QB35=2、QB37=2）與 Sapphire 一致（QB15 入口 seq 3 +1 = 4）。QB19 專案是 null，Sapphire 是 +1。
- **沒有任何 opcode、封包欄位或 struct 可用**：Sapphire 是 Global 3.3；R10 的 `tw_protocol`／`host_integration` README 自己寫明未涵蓋 instance director。M4（進出單人副本的區域封包）仍然只能實機量。
- 可重用的是專案自己的 `duty_director.py`（沙斯塔夏已跑通）＋ play.md:3022 的 0x8006 差異，不是 R10。

### 6.1 波次改編的替代依據（5 場）

| QB | 任務 | Sapphire 邏輯 | 專案改編（adaptedProposal） |
|---|---|---|---|
| 11 | 65981 | 開場：BOSS＋ENEMY_B_01/02＋友軍 2；首領 HP ≤75%／50%／25% 各出一批（B_03/04＋A_01/02；B_05/06＋A_03/04；A_05/06）；敵人清空 = 勝 | B 全 6 隻 → A 全 6 隻 → BOSS |
| 15 | 65665 | 開場 INIT_POP_01；HP 65／60／30／15% 旗標（技能呼叫是 TODO） | 相同（1 隻） |
| 19 | 65797／65824 | 開場友軍＋A_01–03；清場 → 再 3 隻 → BOSS → 勝（原碼符號已改名，layout id 相同） | 01 組 → 02 組 → 03_01 |
| 35 | 66079 | 開場 BOSS＋友軍；HP 75%／25% 兩波 | 01 組 → 02 組 → BOSS |
| 37 | 66086 | 開場 BOSS＋友軍；HP 70%／40% 兩波；檢查桑克瑞德在場 | 01 組 → 02 組 → BOSS |

兩邊都不是官方排程。Sapphire 是模擬器作者照實機印象寫的，仍比無來源的改編多一層依據；要換的話在 `build_quest_battles.py:118-128` 讓 wave trigger 支援 `boss-hp-below`，並在 `QuestBattles.cs:106-115` 加 HP 門檻事件。標示仍是「改編（參考 Sapphire 3.3）」。QB37 是主線 66086，優先度最高。

## 7. 其他可用線索

- BossMod QuestBattle（`legacy/r5/monsters/provenance/source/BossMod.Modules/QuestBattle/ARealmReborn/ClassJobQuests/`，3 個檔共 1,078 bytes）：
  - `TheThreatOfSuperiority`（ZoneModuleInfo 324）：`WithConnection(100.94, -24.09, 257.01)`＋`WithInteract(0x1E8A3F)` = EObj **2001471**。本機 TC QuestBattle 40 的 `INIT_EO_POP_01`／`LOC_POS_EOBJ1` = Level 4033684（type 45，Object 2001471，區域 266）—— 物件存在 CONFIRMED-local；「QB40 的目標包含調查這個物件」INFERRED（Questionable 備註也寫 "doesn't interact with the urn"）。專案 `40.json` 沒有提到 2001471，純擊殺的改編勝利條件可能不完整。QB40 還有 `EVENT_ACTION_01 = 16`（EventAction，不是戰鬥 Action）。
  - `TheThreatOfPerplexity`（325）：優先目標 OID 0x2A4／0x2A5 = Base 676／677（QB41）。`TheVoidgateBreathesGloomy`（366）：OID 0x6B1 = Base 1713。只是打怪優先序。
- Questionable 的 `SinglePlayerDutyOptions.Notes`（R10 L127、L351、L4592）描述了幾場的階段（65662：兩階段、要撿「被偷的火器」、要保持隱身；70127：第一道屏障的咆哮＋俯衝）。可當這幾場機制存在的線索。
- R10 `quest_battle_typed_parameter_hints`／`CORRECTIONS.json` 提醒：參數名含 ACTION 不代表是戰鬥 Action（QB40 EVENT_ACTION_01）。專案 `enemyActionCandidates` 只收 `DEF_ACTION_*`，目前沒踩到。

## 8. 沒有用的部分

- `legacy/r4/world_native`：特殊商店與貨幣的原生讀法，與本題無關。
- `legacy/r5/monsters/data`：歷史 HP／技能時序（Mappy、log），不含任務戰鬥或任務事件敵人的流程；HP 屬於別的主題。
- `modules/enemies` 的 `quest_runtime.py`／`timeline_runtime.py`／`examples/*`：合成輸入的回放，沒執行、不採用。
- `modules/quest_execution/quest_runtime.py`、65886「完整交易政策」：自述為本機重建。
- Sapphire 的 139 份 questbattle 腳本中，R10 自己只認 5 份有邏輯；QB53／72／76 三份是空樣板（只有 EObj 清單）。
- 任何協定層資料：本題範圍內沒有。

## 9. 還要實機量的（依成本排序）

1. 65886 seq 4 調查 EObj 2001470 → 是否出現 QB40 提示（驗證 2.2 與「EObj 入口」）。
2. 66314（K2-A）與 66422（K2-B）各一次（驗證第 4 節三型）。
3. 65612 seq 2 調查 EObj 2000709 → 提示視窗顯示哪一場（2.3）。
4. M4：單人副本進出封包、導演 0x8006 起始序列、進場是否要先播導演場景 1（第 6 節）。
5. QB72 三種單位的名牌；QB53 是否真的由 ENpc 換成敵對 BNpc；QB40 是否要調查 2001471。
6. 抽 2–3 個附錄 A 的「不同」（例 QB37 66086：專案 EObj 2001853，路線 ENpc 1003996；QB42 65888）確認 2.4 的系統性修正方向。
7. K2 的 14 個只有路線樣式的 A 類任務：互動對象是否就是專案的對話目標（R10 沒留 Combat 步驟的 DataId）。

## 10. 本次用到的檔案

- 專案：`work/e25d/for-A.md`、`work/e25c/for-A.md`、`src/Reimagined.Runs/QuestBattles.cs`、`ClientQuests.cs`、`work/original-client-run/scene_flow.py`、`work/lane-scenes/build_quest_battles.py`／`build_scenes.py`／`scene_mapper.py`、`work/quest-data/build_quest_steps.py`、`work/quest-data/cache/records.json`、`data/story/scenes/*.json`、`data/original-client/quests/scenes/*.json`、`data/original-client/quest-battles/*.json`、`work/world-evidence-pack/.../sapphire_legacy_layouts.jsonl.gz`、docs/original-client-play.md:3022。
- R10：`modules/enemies/{README.zh-TW.md,data/quest_battle_dossiers|quest_battle_spawn_links|legacy_quest_programs|legacy_quest_script_audit|enemy_dossiers}.jsonl.gz`、`modules/enemies/provenance/sapphire/src/scripts/instances/questbattles/{SinkingDoesmaga,IntotheDragonsMaw,HeartoftheForest,ChasingShadows}.cpp`、`modules/quest_dispatch/{README.zh-TW.md,data/all_scene_vm_[0-3]|shared_scene_vm_[0-3]|community_event_graph}.jsonl.gz`、`modules/quest_dispatch/source/sapphire/src/scripts/quest/{classquest/DoW/ARC/ClsArc006,subquest/*/SubWil110,SubWil113,GaiUsa702,GaiUsa705,GaiUsa904,GaiUsb604,GaiUsb801}.cpp`、`modules/quest_execution/{README.zh-TW.md,data/quest_progress_execution.jsonl.gz}`、`legacy/r5/monsters/provenance/source/BossMod.Modules/QuestBattle/**`、`legacy/r4/world_native/README.zh-TW.md`（只看目錄與標題）。
- 工具（都只印到 stdout，不寫檔）：`work/e26/ref/tools/quest-battle-enemies_{ref,proj,proj2,qb,local,tc,entry,route,scn,entrycmp,entrycmp2,k2,k2b,k2c,k2join,prog,appendix}.py`。附錄 A 由 `quest-battle-enemies_appendix.py diff` 產生，4.3 由 `quest-battle-enemies_k2join.py` 產生。

## 附錄 A：任務戰鬥入口與路線不同／未配置的 61 筆（鍵 = 任務＋QB）

欄位：n = `QUESTBATTLEn`；提示場景 = 本機 Lua 中以該 define 呼叫 `YesNoQuestBattle` 的場景；專案 = `data/original-client/quests/scenes/<任務>.json` 把該場景配給的（序列／角色／信心）；路線 = R10 `quest_progress_execution.jsonl.gz` 的 SinglePlayerDuty 步驟（序列／DataId／區域，括號內是該檔列號）。路線有 DataId 的每一筆，該物件都是本機 TC Quest 表在該序列的 listener。其餘 42 筆一致，未列出。

| QB | 任務 | n | 提示場景（本機 Lua） | 專案 scene map 把該場景配給 | 路線入口（R10 列） | 結果 |
|---|---|---|---|---|---|---|
| 7 | 65591 實力的證明 | 0 | [98] | seq 4／1000493／order-exact | seq 4／2000920／T148（L56） | 不同 |
| 55 | 65592 命運的長槍 | 1 | [10] | seq 4／2000089／order-dp | seq 5／2000978／T152（L57） | 不同 |
| 6 | 65604 西爾瓦爾的弓術訓練 | 0 | [28] | seq 3／1000204／join | seq 4／2000962／T154（L69） | 不同 |
| 5 | 65606 射向黑暗之箭 | 0 | [16] | seq 3／2001105／order-dp | seq 4／2000136／T153（L71） | 不同 |
| 3 | 65612 毫無迷惘的眼瞳 | 1 | [11]（Lua 傳 QUESTBATTLE0） | seq 1／2001841／order-dp | seq 2／2000709／T153（L77） | 不同 |
| 54 | 65627 風之試煉 | 0 | [8] | seq 3／1000767／order-dp | seq 4／2000887／T152（L92） | 不同 |
| 16 | 65628 水之試煉 | 0 | [17, 34] | seq 6／1006158／order-dp；seq 6／1006161／order-dp | seq 6／1001213／T152（L93） | 不同 |
| 90 | 65662 中飽私腹 | 0 | [13] | 未使用場景 | seq 6／1010213／T129（L127） | 專案未配置 |
| 93 | 65682 消逝之星 | 0 | [48] | seq 6／1010242／order-dp | seq 7／1010237／T135（L147） | 不同 |
| 54 | 65683 風之試煉 | 0 | [8] | seq 3／1000767／order-dp | seq 4／2001230／T152（L148） | 不同 |
| 94 | 65684 不動搖的決意 | 0 | [40] | seq 4／1009943／join | seq 5／1010251／T137（L149） | 不同 |
| 14 | 65697 蕾亞的遺物 | 0 | [5] | seq 2／1000471／order-dp | seq 3／1003002／T148（L162） | 不同 |
| 96 | 65749 刃與心 | 0 | [13] | seq 2／1010617／order-dp | seq 3／1010616／T137（L214） | 不同 |
| 97 | 65751 朧與鴉 | 0 | [23] | seq 4／1010140／order-dp | seq 5／1010618／T139（L216） | 不同 |
| 98 | 65753 靜與動 | 0 | [21] | seq 4／1010769／order-exact | seq 5／2004931／T138（L218） | 不同 |
| 100 | 65770 師與徒 | 0 | [9] | seq 4／1002515／order-exact | seq 5／2004935／T135（L235） | 不同 |
| 19 | 65797 折斷長槍的劍光 | 0 | [5] | seq 3／1001739／join | seq 4／2001426／T141（L262） | 不同 |
| 20 | 65798 箭雨中的勝機 | 0 | [40] | seq 3／1004224／order-dp | seq 4／1004091／T130（L263） | 不同 |
| 22 | 65800 利劍與鐵拳的交鋒 | 0 | [6] | seq 4／1002277／join | seq 5／1004141／T145（L265） | 不同 |
| 19 | 65824 折斷長槍的劍光 | 0 | [7] | seq 3／1001739／join | seq 4／2001756／T141（L289） | 不同 |
| 25 | 65849 豪傑的試練與責任 | 0 | [33] | seq 10／1002675／order-dp | seq 10／None／T135（L314） | 路線無 DataId |
| 27 | 65854 突破阻隔 | 0 | [2] | seq 1／1002682／order-exact | seq 2／1002685／T135（L319） | 不同 |
| 28 | 65855 斬斷宿怨之日 | 0 | [19] | seq 6／2001661／order-dp | seq 6／2000299／T135（L320） | 不同 |
| 18 | 65856 成功的兩面 | 0 | [17] | seq 4／1002952／structure | seq 4／1002955／T141（L321） | 不同 |
| 45 | 65879 凶猛火神伊弗利特 | 0 | [8] | seq 1／1004584／order-exact；seq 1／1005161／order-dp | seq 2／2001592／T145（L344） | 不同 |
| 40 | 65886 狂猛之危 | 0 | [13] | 未使用場景 | seq 4／2001470／T145（L351） | 專案未配置 |
| 42 | 65888 射向深淵的光 | 0 | [15] | seq 4／1001709／structure | seq 5／1002310／T145（L353） | 不同 |
| 24 | 65950 烈火中的勝利號 | 0 | [4] | seq 2／1002651／order-exact | seq 3／1002237／T135（L415） | 不同 |
| 10 | 65975 勇氣的證明 | 1 | [7] | seq 2／1000450／order-dp | seq 2／1000448／T154（L440） | 不同 |
| 51 | 65994 淒慘的臨檢戰術 | 0 | [19] | seq 3／1005210／order-dp | seq 4／2002009／T138（L459） | 不同 |
| 52 | 65995 固執的夾擊戰術 | 0 | [11] | seq 5／1005215／order-exact | seq 6／2002010／T135（L460） | 不同 |
| 53 | 65997 巴術最高級命題的證明 | 0 | [55] | seq 7／1005236／order-dp | seq 7／1005235／T137（L462） | 不同 |
| 29 | 66005 背叛的代價 | 0 | [19] | seq 3／1002648／order-dp | seq 4／1002647／T134（L470） | 不同 |
| 65 | 66057 逃離中央堡 | 0 | [35] | seq 5／1006531／structure | seq 5／2002376／T335（L522） | 不同 |
| 36 | 66080 雨燕塔殖民地的黑暗 | 0 | [4] | seq 1／1003282／structure | seq 2／1003283／T138（L545） | 不同 |
| 37 | 66086 大霸王樹下 | 0 | [2] | seq 1／2001853／structure | seq 1／1003996／T141（L551） | 不同 |
| 38 | 66087 至寶的暗影 | 0 | [8] | seq 1／1004002／structure | seq 2／2001427／T141（L552） | 不同 |
| 30 | 66094 鬥魂不再 | 0 | [14] | seq 4／1004148／join | seq 5／2001349／T141（L559） | 不同 |
| 31 | 66098 點燃鬥魂 | 0 | [14] | seq 3／1003817／structure | seq 4／1003817／T130（L563） | 不同 |
| 32 | 66102 烈火光明星，馳騁奔流星 | 0 | [12] | seq 3／1003829／join | seq 4／1003829／T146（L567） | 不同 |
| 33 | 66103 拳聖 | 0 | [5] | seq 2／1003830／join | seq 3／1003830／T146（L568） | 不同 |
| 34 | 66103 拳聖 | 1 | [8] | seq 3／1003830／order-dp | seq 4／1003890／T130（L568） | 不同 |
| 44 | 66196 消失在銅鈴中的夢 | 0 | [10] | seq 3／1002285／order-exact | seq 4／1004621／T130（L661） | 不同 |
| 47 | 66218 前行之路（不滅隊） | 0 | [5, 13] | seq 1／1004883／join；seq 2／1004885／order-dp | seq 2／1004887／T140（L683） | 不同 |
| 57 | 66260 克拉克希奧的決心 | 0 | [4] | seq 2／1000580／join | seq 3／1002998／T152（L725） | 不同 |
| 60 | 66448 異端審問 | 0 | [4, 18] | seq 2／1006384／join；seq 3／1006425／order-dp | seq 3／1006416／T155（L913） | 不同 |
| 86 | 66503 瘋狂的歌聲 | 0 | [9] | seq 2／1007716／order-dp | seq 3／2002189／T138（L968） | 不同 |
| 63 | 66540 奪取魔導裝甲 | 0 | [12] | seq 2／1006553／order-dp | seq 2／2002329／T156（L1005） | 不同 |
| 66 | 66585 責任與使命 | 0 | [3] | seq 1／1006761／order-dp | seq 2／1006763／T137（L1050） | 不同 |
| 69 | 66596 高舉騎士的聖劍 | 0 | [3] | seq 1／1007829／order-dp | seq 2／None／T155（L1061） | 路線無 DataId |
| 71 | 66602 廢王的回歸 | 0 | [2] | seq 1／2002449／order-dp | seq 1／None／T156（L1067） | 路線無 DataId |
| 72 | 66608 蒼天之龍騎士 | 0 | [2] | seq 1／2002426／order-exact | seq 1／None／T155（L1073） | 路線無 DataId |
| 74 | 66614 黑魔的引導，法師的真實 | 0 | [6] | seq 1／1001709／join | seq 2／None／T146（L1079） | 路線無 DataId |
| 79 | 66627 業火的召喚 | 0 | [3] | seq 1／1006756／join | seq 2／1006786／T146（L1092） | 不同 |
| 82 | 66632 邪道與正道 | 0 | [6] | seq 2／1006793／order-dp | seq 3／None／T156（L1097） | 路線無 DataId |
| 83 | 66633 被遺忘的學問 | 0 | [3] | seq 1／1006757／join | seq 2／1007835／T137（L1098） | 不同 |
| 89 | 66992 絕不倒下 | 0 | [4] | seq 1／1008969／join | seq 2／1009282／T156（L1457） | 不同 |
| 13 | 69398 浮出水面的犯人 | 0 | [8] | seq 3／1006201／order-dp | seq 4／1006203／T153（L3863） | 不同 |
| 5060 | 70057 賢者行軍行動 | 0 | [7] | seq 2／1006713／order-dp | seq 3／2002252／T140（L4522） | 不同 |
| 5061 | 70058 超越幻想，究極武器 | 0 | [24] | seq 5／1006669／order-dp | seq 6／1039201／T1053（L4523） | 不同 |
| 5063 | 70127 皇都伊修加爾德保衛戰 | 0 | [2] | 未使用場景 | seq 1／1006454／T155（L4592） | 專案未配置 |
