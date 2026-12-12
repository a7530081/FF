# THM 咒術士 職業任務 Lv1-15 與自動輪替對照

日期：2026-12-12。靜態唯讀整理；沒有啟動遊戲／伺服器、沒有 .NET 建置、沒有改任何既有檔。
標記：MEASURED（檔案:行）／INFERRED／OPEN。本文沒有任何「用戶端行為」新證據；用戶端行為只引用 docs/original-client-play.md 既有紀錄。
名稱一律取自本機 TC 資料（class-THM-BLM.json 的 client-sheet 欄位）。

資料來源：
- Q = data/original-client/quests/class-THM-BLM.json（任務全文：步驟、獎勵、監聽列）
- P = data/original-client/quests/playable.json（187 筆）；B = playable-blocked-e25d.json（264 筆阻擋原因）
- K = data/original-client/quests/kill-bindings-e25d.json（擊殺 → BNpcName）
- S = data/original-client/spawns/{140,141,145}.json（出生資料）
- A = data/original-client/progression/THM.json（TC Action／Trait 表，本機）
- R = data/jobs/spec-rotations/thm.json（e22 規格輪替）＋ src/Reimagined.Combat/{SpecRotation,ElementalRotation}.cs

## 1. 鏈總覽（Lv1-15；Lv20 的 65887 只當邊界）

起手分兩種（Q 65719/65880/65881 的 requirements）：
- 起始職業即咒術士：雅雅凱接 **65881**（requirements.startClassVariant = 咒術士 ClassJobUnlock 7）。
- 其他職業入會：**65719** 入會對話 → **65880**（前置 65719）→ 65882。
- 65883（Lv5）前置 = 65881 或 65882（any）。65884 = 65881＋65883（all）；65885 = 65882＋65883（all）；65886 = 65884 或 65885（any）。
- 因此起始咒術士走 65881 → 65883 → 65884 → 65886，**不會經過 65882**（65882 前置只有 65880）。INFERRED（由前置欄推得；沒有實機走過分支）。

| 任務 | 名稱 | Lv | 發任務者 → 接收者（皆 130 烏爾達哈現世回廊） | 在 P？ | 阻擋（B／P） | 實機證據 |
|---|---|---|---|---|---|---|
| 65719 | 如何加入咒術士行會 | 1 | 雅雅凱 → 雅雅凱（guild-join-dialogue 單步） | 是，tier A，cap [guild-join] | 無 | 見 §4 |
| 65880 | 瀕臨深淵的咒術士（非起始咒術士變體） | 1 | 雅雅凱 → 可可比格 | 是，tier B，cap [scene-zone-move]，clientEvidenceComplete=true（structure） | 無 | 見 §4 |
| 65881 | 瀕臨深淵的咒術士（起始咒術士變體） | 1 | 雅雅凱 → 可可布奇 | 是，tier B，cap [scene-zone-move]，dispatch=speaker-join，clientEvidenceComplete=false | 無 | 見 §4 |
| 65882 | 釋放破壞的衝動 | 1 | 可可布奇 → 可可布奇 | 是，tier A，cap []，clientEvidenceComplete=true | 無 | 見 §4 |
| 65883 | 迫近之危 | 5 | 可可布奇 → 可可比格 | **否** | B：seq 2 只靠 order-dp 對照場景（先實機量）。能力 eobj-interact、event-enemies、event-npc、hand-over（前端只提供 guild-join／scene-zone-move／hand-over／cutscene，ClientQuests.cs:101、event_flow.py:370） | 無 |
| 65884 | 凋零之危（起始咒術士變體） | 10 | 可可布奇 → 可可布奇（對話對象可可巴尼） | **否** | B：seq 1、3、5 order-dp；擊殺目標 BNpcBase 166、1238 沒有 BNpcName；eobj-interact、event-enemies、hand-over | 無 |
| 65885 | 凋零之危（非起始變體） | 10 | 可可布奇 → 可可巴尼 | **否** | B：seq 5 order-dp；同上 BNpcBase 166、1238 無名；eobj-interact、event-enemies | 無 |
| 65886 | 狂猛之危 | 15 | 可可布奇 → 可可貝吉 | **否** | B：任務戰鬥 40 入口沒有對到互動（場景 13 在 unusedScenes；入口是 EObj 2001470「指定地點」）；seq 2、3 order-dp；eobj-interact、quest-battle。另有 wait-at-location 步驟（舊版 playable-blocked.json 的原因） | 無 |
| 65887（邊界） | 圍困之危 | 20 | — | 否 | 任務戰鬥 41 入口 order-dp 等 | 無 |

統計：Lv1-15 共 8 個任務，4 個在 playable.json（65719、65880、65881、65882），4 個被擋（65883、65884、65885、65886）。

## 2. 逐任務細節

### 65719 如何加入咒術士行會（Q，nativeId ClsThm001_00183）
- 只有 YesNo 入會對話；無獎勵、無 ToDo。入會回傳 [1]（guild-join-results.json，docs/original-client-play.md:2548）。

### 65880 / 65881 瀕臨深淵的咒術士（ClsThm011_00344 / ClsThm020_00345）
- 獎勵（Q，client-sheet）：65881 = 葡萄乾×5、楓木方盾×1、ExpFactor 400、系統獎勵 questRewardOtherId 21；65880 = 風化咒杖×1、楓木方盾×1、ExpFactor 400、同系統獎勵。無技能解鎖（jobQuest.unlockActions 空）。
- 65880 步驟：seq0 接任務（雅雅凱）→ seq255 和可可比格對話（單目標，無擊殺）。
- 65881 步驟：seq0 接任務 → seq1 和可可比格對話 → seq2 擊殺 → seq255 向可可布奇報告。
- 擊殺目標（Q steps[2].kill，K，S）：

| 目標 | BNpcName | BNpcBase | 數量 | 出生資料（S，皆 legacy_layout_candidate，來源 Sapphire 3.3 舊版配置，非用戶端 level 檔） |
|---|---|---|---|---|
| 星點栗鼠 | 262 | 351 | 3 | 140（26 隻，Lv1-2）、141（50 隻，Lv1-2） |
| 大黃蜂 | 632 | 385 | 3 | 141（92 隻，Lv1-4） |
| 猛烈鼩鼱 | 318 | 205 | 3 | 141（71 隻，Lv3-4） |

- 名稱標記：Q 的 bnpcNameLabel = INFERRED（ConditionType 1 讀為 BNpcName 列號）；P 同樣標 INFERRED。**OPEN**：沒有用戶端證實這三個名稱就是掛的監聽（本機 TC 列存在、文字與任務 ToDo 逐字一致 = 靜態比對）。
- 注意：ToDo 文字相同的 65881 與 65882 共用同一組怪；大黃蜂與猛烈鼩鼱只在 141（中薩納蘭），起點 140 沒有——玩家必須換區（MEASURED：e13-q2 用 OF_TEST_TERRITORY=141 起點測試輔助完成計數，docs/original-client-play.md:1282）。
- 區域資料警告：S 的 clientLayoutFinding 說用戶端 level 檔對這張圖沒有 BattleNPC 物件（battleNpcObjectsInLevelLgb = 0），出生點全是舊版候選。

### 65882 釋放破壞的衝動（ClsThm021_00346）
- 獎勵：金幣 115、ExpFactor 400；無物品。步驟：seq0 接任務（可可布奇）→ seq1 擊殺（同上三種各 3）→ seq255 向可可布奇報告。前置 65880。

### 65883 迫近之危 Lv5（ClsThm050_00347）
- 獎勵：獸骨長杖×1；可選一件：訂製詠魔長袍、草布寬邊帽、獸骨戒指、紅銅手鏈、亞拉戈錫幣×5；ExpFactor 400。無技能解鎖。
- 步驟：seq0 接任務（可可布奇）→ seq1 和可可比格對話（發魚乾 2000414）→ seq2 interact-eobj「將魚乾放在指定地點」（EObj 2001468，白銀市集附近）→ seq3 kill「在指定地點等待並討伐盤旋兀鷲」×1（等待 EObj 2001469、事件動作；事件敵人 BNpcBase 12，Level 列 4002289，領域 140，座標 [-87.372, 50.579, 315.605]，半徑 6）→ seq4 deliver-item 兀鷲胸肉（2000415）給法法弗諾（1002027）→ seq255 向可可比格報告。
- 怪物名：盤旋兀鷲 BNpcName 1216（K，T1 本機任務文字比對＋T3 Garland 配對，標記 MEASURED-static＋INFERRED）。**出生資料：S 的 140 沒有 1216 群組；怪物只存在於 Level 列 4002289（事件敵人）**。事件敵人出生條件、感知、重生都不在任何來源（Q.packEvidence.unresolved）。
- 結論：不能經任務清單玩；缺 eobj-interact（放魚乾）、event-enemies（事件怪生成與擊殺計數）、seq2 order-dp 場景。R10 參考包（UNVERIFIED，只當線索）對 seq3 場景有與專案不同的答案（work/e26/ref/scene-order.md:15、:87-89）。

### 65884 / 65885 凋零之危 Lv10（ClsThm100_00348 / ClsThm101_00349）
- 獎勵：紅銅咒杖×1；可選：業餘厚袍、業餘兜帽、草布禮服手套、業餘鴨嘴靴、亞拉戈銅幣；ExpFactor 400。65884 另有系統獎勵「妖怪大辭典」（questRewardOtherId 6）與 unlockParams UNLOCK_IMAGE_CLASS_CANGE／GEAR_SET。無技能解鎖。
- 步驟：seq0 接任務 → seq1 和可可巴尼對話 → seq2 kill 水蜥（BNpcName 289、BNpcBase 160；ToDoQty 1，但日誌文字「討伐8隻水蜥」——數量不一致，OPEN）→ seq3（僅 65884）報告可可巴尼 → seq4 kill「調查裝甲運兵車並討伐蜥蜴人族」×5（事件敵人 BNpcBase 166 與 1238，Level 列 65884：4074126／4184413，65885：4074136／4184412，領域 145，座標約 [-354.4, -35.9, 289.6]、[-351.2, -35.7, 293.1]）→ seq5 interact-eobj 調查裝甲運兵車取得乙太藥運輸箱 → 交給可可巴尼（65884 為 seq6 deliver-item；65885 直接在 seq255）。
- 水蜥出生：S 141 有 12 隻（Lv10，legacy_layout_candidate）。日誌說「前往黑塵」= 中薩納蘭，一致。
- 蜥蜴人 BNpcBase 166／1238：**沒有 BNpcName**（B 的阻擋原因）。R10 參考包 monsters.md:48,64-65 推為「蜥蜴人破壞者（1177）」，標記為與種族泛稱不衝突，**未經本機證實，OPEN**；依專案規則顯示名須逐字取自 TC BNpcName，所以現在不可綁定。
- 兩個變體只差前置與是否有 seq3 報告步驟。

### 65886 狂猛之危 Lv15（ClsThm150_00350）— 解鎖「崩潰」
- 獎勵：黃銅咒錘×1、梣木方盾×1；可選：棉布僧袍、硬革手箍、棉布緊身褲、硬革筒靴、亞拉戈銅幣；ExpFactor 400；**技能獎勵 Action 156 崩潰**（Q rewards.action、jobQuest[THM].unlockActions；A 也標 unlockLink 65886）。
- 步驟：seq0 接任務 → seq1 和可可貝吉對話 → seq2 talk「對憤怒的商人們哭泣」×5（生氣的商人／憤怒的商人／情緒激動的商人，ENpc 1002300–1002302 等，對每位做 /cry；R10 eobj-area.md:116 為線索，CONFIRMED-local 的是目標與類型，表情是哪一個要實機）→ seq3 向可可貝吉報告 → seq4 wait-at-location「在枯骨的指定地點等待」（EObj 2001470，領域 145，約 [-24.9, -25.3, 322.0]）→ 任務戰鬥 40（領域 266）→ seq255 向可可貝吉報告。
- 任務戰鬥 40（Q questBattles；work/e26/ref/quest-battle-enemies.md:64、:252）：敵人配置 INIT_POP_01/02/03/04（BNpcBase 672）、07（674）、08（675）、INIT_P_POP_01（673，發怒的可可布希 Lv40，layout 候選）、INIT_POP_ENEMY_F01-03（959）、EObj 2001471／2001762（茉門之壺候選，座標 [100.938,-24.094,257.008]）。名稱候選（來源 Sapphire 對照，pack-reference，**須逐一對 BNpcName 再核**）：鉗蠍幫勤奮術士（1306，Lv15）、鉗蠍幫節欲術士（756）、鉗蠍幫慈悲術士（757）、發怒的可可布希（758）。
- 動作清單：只有 2015 年 CN 影片觀察（慈悲術士：治療、飛石；節欲術士：烈炎；label video-observation，非 TC 7.3，只能當線索），沒有伺服器可用的時間表（Q.packEvidence：battleBehaviourComplete 永遠 false）。
- 為什麼擋：任務戰鬥入口（場景 13）不屬於任何已對照互動（docs/original-client-play.md:3590）；seq 2、3 order-dp；需 eobj-interact、quest-battle 能力，且 wait-at-location 類型沒有規則。這是 gate-closure 所說「THM 在 Lv15 遇到第一個任務戰鬥」（docs/original-client-play.md:3018）。

## 3. 技能解鎖（任務）
- Lv1-15 只有一個任務解鎖技能：**崩潰（Action 156，Lv15，Q／A unlockLink 65886）**。其他本鏈任務 jobQuest.unlockActions／unlockTraits 皆空（MEASURED：Q）。
- 後續：魔法護盾 157（Lv30，65889）、黑魔道士職業任務解鎖（66609 魔泉 158 等）——超出本範圍。
- 過渡規則 OF_QUEST_LOCK_INTERIM（預設開，RunService.cs:921-927）：65886 不在 reachable 清單，所以原版技能組 run 的玩家 Lv15 起就視為已擁有崩潰（INFERRED：由程式碼推得，未實機驗）。65886 一旦變成可玩，規則自動停用，崩潰改由完成 65886 才解鎖（docs/original-client-play.md:2785、:3050）。

## 4. 實機證據（docs/original-client-play.md；沒有 E26 THM 實機）
E26-live1（劍術士）、E26-live2（格鬥士）都不是咒術士；work/e26/live/*.md 的 THM 項目只是待量測清單（intro.md:82-93 等）。

| 項目 | 證據 | 層級 |
|---|---|---|
| 雅雅凱入會對話開啟並停在等待點擊（用戶端給的是 65719） | e19d-xq1（:2015，evidence/original-client/e19d-xq1-075.png） | MEASURED 畫面；選項點擊與後續 OPEN |
| 修正首職欄 PlayerSetup +0x87 後出現咒術士行會台詞、雅雅凱藍色「!」 | e20-eq1-050.png（:2082-2083） | MEASURED |
| 站在雅雅凱旁送 65881 場景 0 → 顯示接任務台詞並停等點擊；遠距離會得到「劇情被中斷。」 | e20-eq2-040／078、e20-q1（:2085-2086） | MEASURED；接受按鈕點擊 OPEN |
| 65881 接任、seq1、三種擊殺計數、報告（測試輔助驅動） | e13-n2、e13-q2、e13-q3（:1279-1283）；e21-eq3（:2188） | MEASURED 畫面，但推進為 TESTAID，不是玩家對話驅動（:1290） |
| 65881 報告場景 4 台詞正常播放；之後注入 710 只送 EventFinish，任務未完成，報酬選擇要點擊 | e21-eq4（:2189） | MEASURED；完成 OPEN |
| 65881 交付與獎勵（葡萄乾×5、楓木方盾、追蹤欄消失、存檔 completed） | e13-q3（TESTAID questop complete）（:1283） | MEASURED，測試輔助 |
| 65882／65880 交付 | 只有 playable 計畫；65880 → 可可比格交付視窗「仍待點擊」（:2150） | OPEN，無實機 |
| 65883–65886 | 無任何實機或伺服器處理；65883 只有靜態資料與 R10 線索 | 無 |
| 入會→換職（THM→CNJ，換武器） | e21-ecc（:2191）；CNJ→THM 待點擊 | MEASURED 單向 |
| THM Lv1 對 140 星點栗鼠／花甲蟲擊殺時間 13.1–18.4 s，皆在 10-20 s（舊 HP v3） | e20-xthm（:2094-2095） | MEASURED（E20 當時的 HP v3 平衡；之後是否變動未查） |

## 5. 自動輪替（伺服器）與原版 Lv1-15 技能對照

### 5.1 路徑
- OriginalFront 預設啟用 e22 規格輪替（Program.cs:295，OF_SPEC_ROTATION != "0"）。THM 的 autoRotation model = elemental-v1（thm.kit.json）：Planning.cs:188 先跑 `PlanSpecGcd`（SpecRotation.cs），沒有規格項可用時才退回 `PlanElemental`（ElementalRotation.cs）；oGCD 在 StrategyRunner.cs:64 先走 `PlanSpecWeave`。
- 規格項需「擁有」（等級＋任務鎖＋原版技能組）、冷卻就緒、射程內且條件成立。
- 原版技能組 run 只授予有 SourceActionIds 的 Active／Evolution 能力（RunService.cs:478-486），所以專案原創的 thm.quick_incantation／frugal_formula／frost_prism（無 TC 行）**不會**授予。

### 5.2 TC Action 表（A，本機）Lv1-15 與引擎目錄比對
| Lv | 技能（Action id） | 表值 | 引擎（blackmage-v31.json 的 minPermanentLevel） | 輪替使用 |
|---|---|---|---|---|
| 1 | 暴雪 142 | 詠唱 2.0 s、MP 400 | 1 | Lv1 規格只放暴雪 |
| 2 | 火焰 141 | 2.0 s、MP 800 | 2 | Lv2-3 起進入火焰 |
| 4 | 星靈移位 149 | oGCD，recast 5 s | 4 | Lv4-5 起用於轉換（見 5.3） |
| 6 | 雷電 144 | 瞬發，需雷雲（primaryCostType 10） | 6 | Lv6 起，帶 thunderhead 條件 |
| 8 | 昏亂 7560（角色技能） | role | 8 | 不自動使用 |
| 10 | 催眠 25880（角色技能） | 2.5 s、MP 800 | 10 | 不自動使用 |
| 12 | 中暴雪 25793 | 3.0 s、MP 800 | 12 | 只在 AoE 清單（周圍 5 m 內 ≥3 敵） |
| 14 | 醒夢 7562（角色技能） | oGCD，recast 60 s | 14 | Lv14 起 oGCD：mp<7000 |
| 15 | 崩潰 156（需 65886） | 瞬發、MP 800 | 15，requiredQuestId 65886 | **不在任何規格清單**；只在移動時 `move.scathe` 備援（ElementalRotation.cs:215-217） |
| 18（邊界） | 中火焰 147、即刻詠唱 7561 | — | 18 | Lv18 起 |

特質（A.traits）Lv1-15 只有：極性精通（Lv1，id 296）；引擎以 thm.elemental_aspects（Lv1）建模。技能效果提高（Lv20）等在範圍外。

### 5.3 規格輪替（R）Lv1-15 摘要（單體 st）
- Lv1：暴雪。
- Lv2-3：火焰（火焰態且夠 MP）→ 火焰（冰態且 MP ≥ 9600）→ 火焰（無屬性且 MP ≥ 1600）→ 暴雪。
- Lv4-5：同上，加 oGCD 星靈移位（火焰態且 MP 不足以再放火焰；冰態且 MP ≥ 9600，需冷卻就緒）。
- Lv6-13：火焰（火焰態且夠 MP）→ 雷電（有雷雲、目標雷電 DoT 剩餘 ≤3 s、目標預計存活 ≥6 s）→ 暴雪；星靈移位條件改為冰態 MP ≥ 6000。Lv8-13 另有單人（solo）清單，雷電排在火焰前。Lv12-13 AoE 清單加入中暴雪。
- Lv14-17：加入「無屬性且 MP ≥1600 → 火焰」「冰態且 MP<10000 → 暴雪」，oGCD 加醒夢（mp<7000）。

### 5.4 不一致與待查（Lv1-15）
1. **崩潰（Lv15）不在規格輪替**，只在「移動中」備援；而且 Lv15 時 65886 不可玩，過渡規則視為已擁有（見 §3）。原版自動「最佳輸出」是否應在移動時使用崩潰：INFERRED 是；是否有 20% 雙倍傷害觸發（rotations/thm.json openQuestions）未驗證。OPEN。
2. **昏亂（Lv8）、催眠（Lv10）擁有但永不自動使用**：rotations/thm.json openQuestions 寫明「觸發條件是設計選擇，無來源」。這兩個是角色技能（isRoleAction=true、classJob=-1），原版需先在「角色技能」視窗配備；前端／存檔是否顯示、是否可手動使用：OPEN（本檔未查）。
3. **醒夢（Lv14）**：R 的 Lv14+ oGCD 含 caster.lucid_dreaming（mp<7000）；但 rotations/thm.json openQuestions 仍寫「No rule casts Lucid in the loop」並指來源 S4/S5 說火焰態下不值得用。兩份資料矛盾，需裁決（OPEN）。
4. **Lv1-3 沒有來源**（rotations/thm.json openQuestions：「Lv1-3 (b1) is inferred」）；Lv2 在原版 TC 7.3 是火焰解鎖（A：火焰 Lv2、暴雪 Lv1），Lv1 只有暴雪，與引擎一致（MEASURED：A vs blackmage-v31.json）。
5. **雷電的雷雲條件**：規格要求 proc:thunderhead；原版 Lv6 雷電在 TC 7.3 表上是 primaryCostType 10（雷雲）。雷雲來源與時限（TC 提示寫永久、Balance 指南寫 30 s）不一致，專案採永久（rotations/thm.json patchNotes）。OPEN，需實機。
6. **Lv4-5 與 Lv6+ 星靈移位 MP 門檻不同**（9600 vs 6000，Lv4-5 另有 cooldown.ready）：由模擬導出，不是原版規則；原版沒有這個門檻。INFERRED。
7. **AoE 判斷（≥3 敵、5 m）**對 Lv12 中暴雪有效；Lv15 AoE 清單沒有中火焰（Lv18 才有），合理。
8. **有 MP 回復節奏取捨**：薩納蘭野外「單人」清單（SpecSolo：同場沒有其他活人且不是首領）與隊伍清單不同，Lv8+ 才有；Lv1-7 單人與隊伍一致。THM 在任務擊殺中通常單人，所以任務路徑上看到的是 solo 清單。INFERRED。
9. 技能數值（威力、MP、詠唱）本檔只比對了 id／等級／解鎖任務；沒有逐值比對威力與傷害公式（Q.packEvidence.unresolved 亦列「actor HP/ATK/DEF 與公式」）。

## 6. 下一步（最小代價順序）
1. 65886 風險最大：Lv15 解鎖崩潰且唯一一個任務戰鬥；先實機量 EObj 2001470（領域 145）互動後是否出現 QB40 提示（work/e26/ref/quest-battle-enemies.md:106）。
2. 65883 補 eobj-interact（魚乾→指定地點）＋ event-enemies（BNpc 12 在 Level 4002289 生成盤旋兀鷲）＋ seq2 order-dp 一次實機。
3. 65884／65885 先解 BNpcBase 166、1238 的 BNpcName（本機 BNpcBase→BNpcName 對照表查證；R10 的 1177 只是線索），再補 eobj-interact＋event-enemies；水蜥已有出生資料。
4. 65719／65880／65881／65882 補一次完整玩家驅動實機（雅雅凱接任、對可可比格、野外計數、交付選獎勵）；目前交付與獎勵只有 TESTAID 證據。
5. 在規格輪替決定崩潰、醒夢的使用規則（§5.4 第 1、3 項），並重跑 thm 的 PacingChecks。
