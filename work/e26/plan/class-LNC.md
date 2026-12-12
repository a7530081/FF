# 槍術士 LNC 職業任務 Lv1-15 與自動循環對照（靜態盤點）

範圍：LNC 職業任務鏈 Lv1-15、其可玩狀態、實機證據、LNC Lv1-15 自動循環與原版技能的差異。
標記：MEASURED (檔:行或鍵)＝本機資料／程式讀到；INFERRED＝推論；OPEN＝未解。本文件全部是靜態讀取，沒有跑用戶端、伺服器或任何檢查；不可據此宣稱用戶端行為。
資料來源：`data/original-client/quests/class-LNC-DRG.json`（鏈與步驟）、`playable.json`、`playable-blocked*.json`、`data-ready-e25d.json`、`spawn-groups-e25d.json`、`kill-bindings*.json`、`quest-battles/7.json`、`data/original-client/progression/LNC.json`（Action 表摘要）、`data/jobs/spec-rotations/lnc.json`、`evidence/jobs/spec-rotation-coverage.json`、`data/jobs/lancer-starter.json`、`data/jobs/curated/lnc*.json`、`src/Reimagined.Combat/{SpecRotation,RoleRotation}.cs`、`src/Reimagined.Runs/ClientQuests.cs`。

## 1. 鏈總表（Lv1-15；名稱、NPC 皆取自 TC 資料原文）

行會：格里達尼亞舊街（territory 133）。吉莉安（行會接待員，ENpc 1000251，(147.08, 15.50, -267.99)）、伊維因（行會會長，1000254，(157.71, 15.88, -270.33)）。全部任務 ExpFactor 400（`class-LNC-DRG.json` rewards.expFactor；實際 EXP 量未還原：expAmount null）。

| 順序 | id | TC 名稱 | Lv | 發／交 | 前置 | 在 playable.json | 阻擋／狀態 |
|---|---|---|---|---|---|---|---|
| 0 | 65716 | 如何加入槍術士行會 | 1 | 吉莉安／吉莉安 | 無 | 是，tier A，cap guild-join | 前端 guild-join 已服務（`FrontServedCapabilities` ClientQuests.cs:101）。YesNo 回 1＝加入（guild-join-results.json）。無實機證據 |
| 1a | 65559 | 開拓進取的槍術士（創角即槍術士的起始變體） | 1 | 吉莉安／伊維因 | 無（startClass 4） | 是，tier B，cap scene-zone-move | 資料 B 級；步驟 accept→talk 伊維因→kill→report。無實機證據 |
| 1b | 65668 | 開拓進取的槍術士（入會變體，alias 65559；`aliases` 65668↔65559） | 1 | 吉莉安／伊維因 | 65716 | 是，tier B，cap scene-zone-move；`clientEvidenceComplete` true | 純 accept＋report，獎勵 風化長槍 1 |
| 2 | 65754 | 第一槍 | 1 | 伊維因／伊維因 | 65668 | 是，tier A | 步驟 accept→kill→report；獎勵 115 gil。無實機證據 |
| 3 | 65583 | 無懼的尖槍 | 5 | 伊維因／伊維因 | 65559 或 65754（join any） | **否** | 見 2.2 |
| 4a | 65571 | 勇氣之卵石 | 10 | 伊維因／伊維因 | 65583 且 65559（all） | **否** | 見 2.3 |
| 4b | 65679 | 勇氣之卵石（入會變體，alias） | 10 | 伊維因／伊維因 | 65583 且 65668（all） | **否** | 同 65571；EventItem 2000122（65571 為 2000102） |
| 5 | 65591 | 實力的證明 | 15 | 伊維因／伊維因 | 65571 或 65679（any） | **否** | 見 2.4 |

（鏈的下一個：65592 命運的長槍 Lv20，超出範圍；blocked，原因 quest battle 8／55 進場只有 order-dp、步驟 2/4 order-dp。）
本文件的 playable 判定來自 `playable.json` 的 `groups` 含 `class:LNC-DRG`：只有 65559、65716、65668、65754（以及 DRG 的 66608）（MEASURED，playable.json 187 筆）。

## 2. 逐任務內容

### 2.1 65559／65668／65754（Lv1，格里達尼亞舊街→黑衣森林中央林區）
- 65559 步驟：accept（吉莉安）→ talk 和伊維因對話 → kill（使用槍術討伐 松鼠 3、花甲蟲 3、叢林魔菇 3；counter UI8AL/BH/BL）→ report（伊維因，255）。獎勵 栗鼠肉排 ×5。unlockParams：HOW_TO_CLASS_CHANGE、UNLOCK_IMAGE_MONSTER_NOTE、HOW_TO_MONSTER_NOTE。
- 65668：accept→report；獎勵 風化長槍；unlockParams 含 UNLOCK_IMAGE_CLASS_LNC、HOW_TO_JOB。
- 65754：accept→kill（同上三種各 3）→report；獎勵 115 gil。
- 怪物（BNpcName 與出生）：松鼠 id 37（出生 territory 148、154）；花甲蟲 id 49（134、135、140、148、154）；叢林魔菇 id 47（148）。名稱證據：松鼠、花甲蟲＝legacy layout spawn group `data/original-client/spawns/148.json`（tier legacy_layout_candidate）＋pack 候選；**叢林魔菇 nameEvidence＝INFERRED**（playable.json 該筆）。出生等級：148 松鼠 Lv1×9／Lv2×17、花甲蟲 Lv1-4、叢林魔菇 Lv3×15／Lv4×20（`work/e26/specs/wp-level-bridge.md:54`，MEASURED-static）。
- 規則：kill 只計入目前步驟，talk 之前殺的不計（ClientQuests.cs:516-538，見 wp-level-bridge.md 1.3）。
- 沒有技能解鎖。

### 2.2 65583 無懼的尖槍（Lv5）— 未列入 playable
- 步驟（class-LNC-DRG.json）：accept 伊維因 → 1 `kill`＋interact-eobj「將惡臭的誘餌放在中央林區的盲頭蟹的巢穴旁」（qty 2，EventItem 2000230 惡臭的誘餌；怪＝河堤盲頭蟹，BNpcBase 42，BNpcName 603，territory 148，Level row 3776272 (271.01, -11.79, -192.94)）→ 2 talk 向伊維因報告 → 3 `kill`＋interact-eobj「調查中央林區的倒塌的石塔」（qty 3；怪＝飛蠅群 BNpcBase 41／BNpcName 41，Level row 3777647 (302.70, 2.31, 88.19)；另有 BNpcBase 26＝鈍蟾蜍 BNpcName 592，row 3777654，**INFERRED**） → 4 talk 向吉莉安報告（cutscene 13，`cut/ffxiv/clslnc/clslnc00110`）→ report 伊維因。
- 獎勵：獸骨漁槍 ×1；可選 訂製鱗鎧／鞣革眼罩／鞣革半指護手／改良型筒靴／亞拉戈錫幣 ×5。無技能。
- 阻擋（`playable-blocked-e25d.json`）：steps [2, 4] 沒有場景對照；BNpcBase 26 名稱推論、出生歸屬與觸發未驗證；capability 需要 event-enemies（另有 interact-eobj 步驟，blocked 檔只列 event-enemies：OPEN，需核對）。BNpcName 603／41 來自 kill-bindings-e25d（603＝步驟文字比對＋Garland 配對，MEASURED-static；41 來自 Level row／layout）。
- 實機：無。`docs/tasks.md:32` 與 play.md「還需要實機量測」把 65583 列為「看名牌」待驗（LNC 65583 BNpcBase 26）。

### 2.3 65571／65679 勇氣之卵石（Lv10）— 未列入 playable，但 `data-ready-e25d.json` 已列「只等前端 event-enemies」
- 步驟：accept → 1 `kill`＋interact-eobj「去裸岩丘獲取勇氣之卵石」（安樂蜥，BNpcBase 142／BNpcName 120，territory 148，row 3785539 (514.75, 44.01, -45.02)）→ 2 `kill`＋interact-eobj「去沃連牢獄獲取勇氣之卵石」（小頑童，BNpcBase 21／BNpcName 21，row 3785703 (213.67, 23.46, 157.08)）→ report 伊維因。eobj 目標 2000966、2001847（65679：2000967、2001849）。
- 獎勵：犬牙漁槍 ×1；可選 鞣革皮甲／青銅角盔／草布弓術手套／硬革長靴（65679 為硬革戰靴）／亞拉戈銅幣 ×2。無技能。unlockParams：UNLOCK_IMAGE_CLASS_CANGE、HOW_TO_GEAR_SET、UNLOCK_IMAGE_GEAR_SET（65571）。
- 阻擋：data-ready-e25d `waitsForFront: ["event-enemies"]`；舊 blocked-e25c 原因為「event enemies without UI8 ToDo counter」（kill counter var None）。`range-triggers.json` 也含這兩任務（內容未讀）。名稱證據 spawn-groups `nameEvidence: unknown`，BNpcName 來自 Level row／Quest listener（MEASURED-static）。
- 出生可用度：兩種怪各 1 個 Level row（單一定點），不是一般野外群組。
- 實機：無。

### 2.4 65591 實力的證明（Lv15）— 未列入 playable
- 步驟：accept 伊維因 → 1 talk 富爾克（黑衣森林東部林區，EventItem 2000235 深色鍊金藥）→ 2 `kill`＋interact-eobj「將深色鍊金藥撒在大樹的樹根上」（大樹的樹根 eobj 2000919；怪＝狂怒樹妖，BNpcBase 24／BNpcName 607，territory 152，row 3790598 (-422.52, 0.97, 132.00)）→ 3 talk 向富爾克報告 → 4 `wait-at-location`「在再生的殘樁的指定地點等待」（中央林區）→ quest-battle QB 7（進場場景 98；entryScenes 位置為 INFERRED，order-dp）→ report 伊維因。
- **技能解鎖：貫穿尖（Action 90，Lv15，`rewards.action`）**，這是 Lv1-15 鏈上唯一的任務技能。獎勵 黃銅長槍；可選 棉布短袖罩衣／狩獵帽／硬革半指護手／硬革尖頭靴／亞拉戈銅幣 ×3。
- QB 7（`data/original-client/quest-battles/7.json`）：領地 237（e0012）、時限 30（單位分，INFERRED）、等級同步 19、12 個敵人位置（11 個「獨行狼」Lv12＋首領「首領狼」Lv15，名稱皆為 Sapphire 舊配置候選，**未綁定為出生證據**）、波次與勝負＝改編、無敵人技能時間表。我方盟友候選：雲水槍 富爾克（Lv20，base 1638）。
- 阻擋（playable-blocked*.json）：capability eobj-interact、event-enemies、quest-battle；`wait-at-location` 不在任何 capability 清單（`SUPPORTED_CAPABILITIES`/`FrontServedCapabilities` 僅 guild-join、scene-zone-move、hand-over、cutscene）→ 系統缺口；QB 進場只有 order-dp；BNpcBase 24 名稱在 e25d 以步驟文字綁定（狂怒樹妖，MEASURED-static）。
- 實機：無。`docs/original-client-play.md` E24 研究列 LNC 65591 為「職業鏈第一個任務戰鬥卡點（Lv15）」。
- 過渡規則：`OF_QUEST_LOCK_INTERIM`（預設開）把 65591 當已完成（`evidence/jobs/quest-lock-interim.json`：65591 playable false, interimSatisfied true），所以 Lv15 起貫穿尖不論任務是否做過都會被視為已擁有。這是改編／implementation_choice；65591 一旦列入 playable 且 `Reachable`，鎖即自動恢復。

## 3. 實機（live）證據狀態
- LNC 職業任務 Lv1-15 的**任務流程**：沒有任何實機記錄。`docs/original-client-play.md` 對 65559／65754／65668／65716／65583／65571／65591 只有研究與阻擋點條目（行 3369、3506、3018、3256），未見實機通過。
- `work/e26/specs/wp-level-bridge.md` 的 LNC 行（:54、:66）是靜態模擬（Lv3→Lv4 模擬），不是實機。
- `work/e26/live/00-merged-checklist.md:96-102`、`work/e26/live/intro.md:102`：新建槍術士開場（183 貝爾特南、65575、冒險者入門 65621）是**待做實機清單**，不是已通過的證據；docs/original-client-play.md:3781 僅記「LNC 實測等級 3」（開場等級）。
- 戰鬥側實機（MEASURED 記錄，零輸入、畫面全黑）：LNC Lv1-4 每隻 1-1.8 次技能、0.9-2.5 s（docs:2714，批次 1，derive v1）；Lv20 4.0 次／7.6 s（直刺→開膛槍→直刺→貫通刺，docs:2822，E23 批次）。**Lv5-15 沒有實機量測。**
- station-trial.json（可選的任務機制試驗名單）不含任何 LNC 任務。

## 4. 自動循環 Lv1-15（伺服器）vs 原版技能

原版（Action 表，`progression/LNC.json` actions／byLevel；MEASURED-static）：
Lv1 精準刺 75；Lv4 貫通刺 78（連擊自 75）；Lv6 龍劍 83（oGCD，冷卻 40 s，保留連擊）；Lv8 內丹 7541（職能）；Lv10 掃腿 7863（職能）；Lv12 浴血 7542（職能）；Lv15 貫穿尖 90（20 m，任務 65591 解鎖）。Lv18 開膛槍 87、Lv22 牽制、Lv26 直刺 84 超出範圍。`traits` 欄為空（LNC.json traits: 0；TC Trait 表是否有 Lv1-15 的槍術士特性：OPEN，未在本盤點讀）。

伺服器規劃（`SpecRotation.cs`，`data/jobs/spec-rotations/lnc.json`，OF_SPEC_ROTATION 預設開；st 清單，MEASURED）：
| Lv 區間 | st 規則 |
|---|---|
| 1-3 | 精準刺 |
| 4-5 | 精準刺後接貫通刺（條件 `combo.last:lnc.true_thrust`），否則精準刺 |
| 6-7、8-9、10-11、12-14、15-17 | 同 4-5 的清單（貫通刺／精準刺） |
- 內丹：`RoleRotation.cs:304-305` 戰鬥中 HP < 50%（`selfHealBelowFraction`，implementation_choice）時用，LNC 的 `requiredRoleAbilityIds` 含 melee.second_wind、melee.leg_sweep。掃腿：`PlanInterrupt`（可打斷的敵方詠唱，近距）。

差異（mismatch）：
1. **龍劍（83，Lv6）完全沒有在引擎裡**：spec 轉換丟棄所有 LNC ogcd 項（`spec-rotation-coverage.json` jobs.LNC.dropped：LNC.L6/8/10/12/15/18/22/26.ogcd 83「action not in catalog for LNC」）；`lnc.kit.json`、`lancer-starter.json` allowedSkillIds、`curated/lnc.json` 都沒有（「Kept… not implemented in the engine yet」）。結果：`spec-rotations/lnc.json` Lv6-17 的 ogcd 為 []，但同檔 `oracle.opener` 仍列「精準刺, 龍劍, 貫通刺…」→ derive 模擬與伺服器實際行為不一致。原版應在貫通刺前使用（Balance 1-17 來源，`data/jobs/rotations/lnc.json` LNC.b2.burst.1，條件 level>=6、combo.last:75）。Lv6-17 的傷害 DPS 因此偏低（INFERRED，量值未算）。
2. **浴血（7542，Lv12）未實作**：`curated/lnc.json` 標 tactical「kept for a later engine slice」，不在 allowedSkillIds／requiredRoleAbilityIds。參考循環只把它當低 HP 防禦（recall），影響小。
3. **貫穿尖（90，Lv15，65591 鎖）有技能目錄但沒有任何 spec 項使用**：`spec-rotations/lnc.json` Lv15-17 st 無 90；`data/jobs/rotations/lnc.json` LNC.b2.mv.1 把它定為「目標在近戰範圍外時」的遠程填充。`SpecRotation` 只執行清單內項目，E21 後備規劃器是否用 piercing_talon：OPEN（未讀 PlanDamageLoop）。實際上 65591 沒做也被過渡規則視為已擁有（第 2.4 節），所以「任務才有」的原版行為目前沒有效果。
4. 邊界一致：技能解鎖等級（4、6、8、10、12、15）與 spec 區間切分（4、6、8、10、12、15）對得上；Lv1-3 只有精準刺，與原版一致。
5. oracle 擊殺數（derive 模擬 firstMobCasts／perMobSeconds）：Lv1-3 3／5.0 s，Lv4-5 3／5.0 s，Lv6-7 4／7.5，Lv8-9 5／10.0，Lv10-11 與 12-17 6／12.5。對照實機 Lv1-4（1-1.8 次／0.9-2.5 s）與離線矩陣 Lv1 2／2.5、Lv10 4／7.5（docs:2642）彼此不同，且 Lv5-15 無實機：OPEN。
6. 任務鎖與技能：鏈上 Lv1-15 只有貫穿尖是任務鎖（65591）；猛槍（85，Lv30）鎖 65975，不在本範圍。

## 5. 建議的下一步（依阻擋面，不含實作）
1. 先實機：65716→65668→65754（或 65559→65754）整段：確認吉莉安 guild-join、伊維因 talk、三種怪 3 隻計數（叢林魔菇名稱 INFERRED，看名牌）、report 交付與 gil 115。
2. 解 65583：補 steps 2、4 場景對照（含 cutscene 13）、BNpcBase 26 名稱、event-enemies／interact-eobj 能力。
3. 65571／65679：只等 event-enemies（data-ready）；需實機驗兩個定點怪（安樂蜥、小頑童）。
4. 65591：需要 eobj-interact、event-enemies、wait-at-location（無系統）、QB 7（無敵人技能時間表、進場 order-dp）；是 Lv1-15 鏈唯一的硬阻擋。
5. 自動循環：把龍劍加入引擎目錄與 spec ogcd（Lv6 起於貫通刺前），讓貫穿尖有明確使用規則（近戰外），並實機量 Lv5-15 擊殺節奏。
