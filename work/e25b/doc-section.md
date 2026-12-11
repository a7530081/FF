

## E25-B 離線寫手：裝備／數值（F）與 2.0 任務機制（G）（2026-12-09）

標籤：MEASURED-static（程式或資料的靜態量測）、INFERRED（推論）、OPEN（未知）、改編／implementation_choice（沒有來源，自己定的規則）。這一批沒有啟動遊戲、前端或任何監聽；以下全部是工程檢查，不代表可以玩。實機驗證項目在 work/e25b/click-items.md，前端要接的東西在 work/e25b/for-A.md。

### 1. 狀態總表

| 項目 | 狀態 | 標籤 | 證據 |
|---|---|---|---|
| F1 推薦裝規則（主屬性 → 物品等級 → 防禦，填滿每格，來源已驗證） | E24 已完成（IC-GEAR-2）；本批加「不含副本掉落」一層 `recommendedShopQuest`（其他輸出位元組相同，已比對） | T1 物品表＋本機商店／任務；副本來源 T3 | work/item-data/build_all.py、starter-and-progression.json |
| F2 f(WD) 用 ClassJob 係數 | E24 已完成；本批確認 work/e21/gen_original_scale.py（任務說明寫的 tools/job_audit/ 路徑不存在）重算的 k 與 level-health.json 一致，Lv90 白魔向量 3538 仍成立 | T1 | 乾跑輸出 |
| F3 f(DET) 140、坦克 Lv50 斜率 56 | E24 已改；本批對照本機 xivmath.ts:184（`140 * (det − baseMainStat) / levelDiv`）與 xivconstants.ts Lv50 `mainStatPowerMod {Tank 56, other 75}`：一致。Lv1–49 坦克斜率沒有來源，維持 75，INFERRED | T3（planner，本機副本） | work/lane-dmg-research/xivmath.ts、xivconstants.ts |
| F4 攻擊魔法威力＝主屬性；傷害路徑用主屬性 | E24 已完成（`ap = v[mainName]`）。DEX 職的「物理攻擊力」顯示值：consolegameswiki Attack Power 頁與 Attributes 頁都沒有寫角色視窗顯示 DEX 或 STR → 不改，OPEN | T3 查過、無答案 | PlayerStatPipeline.cs |
| F5 種族／性別、大國防聯軍、耐久 0、HQ／特殊加成、CanHq、每格上限 | E24 已完成；耐久 0 不計屬性的規則仍只有 T3（INFERRED），KO 磨損與修理後由 15 tick 重算（stats key 改變）；套裝效果（ItemSeries／ItemSpecialBonusParam）沒查，OPEN | T1／T3 | E24 §3b |
| F6 隊友裝備 | 規則端 API 完成：`RecommendedGear`（每職業×等級的套裝、物品列、數值）；外觀與數值接線請求 R8 給 A | implementation_choice IC-GEAR-COMP-1 | PlayerStatPipeline.cs、Server.Checks `e25b_companion_recommended_set_per_job_and_level_with_stats` |
| F7 Roguelike 倍率不進傷害路徑 | E24 已有檢查 `e24_original_kit_has_no_roguelike_damage_multipliers`，本批重跑通過 | MEASURED-static | PacingChecks.cs |
| F8 離線節奏矩陣 | 重跑兩層裝備（見第 2 節） | MEASURED-static（引擎模擬） | work/e25b/pacing/ |
| G1 覆蓋表 | 完成，可重跑 | MEASURED-static | data/original-client/quests/coverage-arr.json、evidence/quests/coverage-arr.md、work/e25b/tools/quest_coverage_arr.py |
| G2 通用步驟機制 | 規則端完成每種步驟類型（多目標計數、情感動作、任務戰鬥結果、副本通關、attune 前置、use-action-at-location）＋ 8 個新檢查；前端接線請求 R1–R7 | 引擎檢查 | ClientQuests.cs、RunService.Quests.cs、QuestHost.cs |
| G3 任務戰鬥 | 規則端資料與狀態完成（QuestBattleDef／QuestBattleRun）；22 個門檻任務對照表（19 個資料完整、3 個缺）；導演 0x8006 請求 R5 | 改編（波次、勝負）；名稱 reference | data/original-client/quest-battles/gating-class-quests.json、QuestBattles.cs |
| G4 playable.json | 只做加法（步驟 emoteIds 等、任務 instances）；沒有新任務能放進「前端提供」：被擋的原因是資料（場景對照、配置、討伐綁定）與前端機制，不是規則端 | MEASURED-static | 第 3 節 |
| G4 Lv52+ 13 個任務 | E24 已研究（work/e24/research/lv52/records.json），本批沒有新增 | — | — |

### 2. 離線節奏矩陣（Server.Checks `matrix`，9 職業 × Lv1/10/20/30/40/50；修正後的公式；沒有調整倍率、威力或怪物 HP）

每格「動作命中數／首擊到死亡秒數」。A＝推薦裝（含副本掉落，IC-GEAR-2）；S＝不含副本掉落（商店＋任務＋起始武器）。Lv30 以上仍用職業（THM／CNJ…）的 ClassJob 係數（矩陣角色沒有做特職任務），套裝本身是依特職選的（equipAs）。

| 職業 | Lv1 | Lv10 | Lv20 A／S | Lv30 A／S | Lv40 A／S | Lv50 A／S |
|---|---|---|---|---|---|---|
| THM | 2/2.5 | 4/7.5 | 3/5.0 ／ 4/7.5 | 5/10.0 ／ 5/10.0 | 5/9.5 ／ 6/12.0 | 3/4.5 ／ 4/7.0 |
| CNJ | 3/5.0 | 7/16.5 | 4/7.5 ／ 5/10.0 | 6/12.5 ／ 7/15.0 | 6/12.5 ／ 7/15.0 | 4/9.0 ／ 5/11.5 |
| GLA | 2/2.5 | 4/7.5 | 3/6.5 ／ 4/7.5 | 4/7.5 ／ 4/7.5 | 6/12.5 ／ 6/12.5 | 4/6.5 ／ 5/7.5 |
| MRD | 2/2.5 | 3/5.0 | 3/5.0 ／ 3/6.5 | 3/5.0 ／ 3/6.5 | 5/10.0 ／ 6/12.5 | 3/5.0 ／ 4/7.5 |
| PGL | 2/2.5 | 3/5.0 | 3/5.0 ／ 3/6.5 | 4/7.5 ／ 5/10.0 | 6/12.5 ／ 7/15.0 | 3/5.0 ／ 4/7.5 |
| ARC | 2/2.5 | 4/9.5 | 5/6.2 ／ 6/8.7 | 6/9.5 ／ 7/11.2 | 7/11.2 ／ 8/13.7 | 4/3.7 ／ 5/6.2 |
| ACN | 2/2.5 | 4/5.0 | 3/2.5 ／ 4/5.0 | 4/5.0 ／ 5/7.5 | 5/7.5 ／ 5/7.5 | 3/2.5 ／ 4/5.0 |
| LNC | 2/2.5 | 4/7.5 | 3/6.5 ／ 4/7.5 | 4/7.5 ／ 4/9.5 | 6/12.5 ／ 7/15.0 | 4/7.5 ／ 5/10.0 |
| ROG | 2/2.5 | 4/7.5 | 3/6.5 ／ 4/7.5 | 5/7.5 ／ 5/7.5 | 7/12.5 ／ 8/15.0 | 4/6.5 ／ 5/7.5 |

- 對擁有者目標（THM 約 4 發、約 10 秒）：A 層 Lv10 4/7.5、Lv30 5/10.0、Lv40 5/9.5 接近；Lv20 與 Lv50 比目標快（3 發）。S 層 Lv20 4/7.5 剛好，Lv40 6/12.0 偏慢。照實報告，沒有補正。
- A 層與 E24 的 work/e24/pacing/matrix-spec.tsv 相同，只有 ARC Lv20／40／50 不同（5/6.2 對 5/5.0、7/11.2 對 7/10.0、4/3.7 對 5/5.5）：E25-B 沒有改戰鬥程式，差異來自 E24 之後的戰鬥規則改動（A 的範圍），原因未查（INFERRED）。
- CNJ Lv10 7 發 16.5 s 仍明顯偏慢（E20 起已知），沒有調整。
- 治療職自動攻擊、詠速、HQ 與魔晶石不在模型裡；種族 0。
- THM 的 k（每威力傷害）A／S：Lv20 0.599／0.478、Lv30 0.734／0.639、Lv40 1.138／0.949、Lv50 3.155／2.546。

### 3. 2.0 任務覆蓋（G1；工具會重跑，數字是 2026-12-09 的值）

三欄分開：規則端支援（每個步驟類型都有規則）、前端提供（在 playable.json 且 capability 都在 event_flow SUPPORTED_CAPABILITIES＝guild-join、hand-over、scene-zone-move）、實機驗證（只有記錄過的：65881 E13 測試輔助、65719 行會加入）。

| | 總數 | 前端提供（＝可玩） | 在清單但被前端擋 | 被資料擋 | 規則端支援 | 實機驗證 | 新角色可達 | 開場視為完成後另外可達 |
|---|---|---|---|---|---|---|---|---|
| 2.0 主線 | 298 | 71 | 16（attune 7、cutscene 6、emote 1、quest-battle 1、eobj＋QB 1） | 211 | 295（3 個是 unknown 步驟） | 0 | 0 | 5（開場 11 個 Lv1 任務視為完成） |
| 職業／特職 Lv1–50 | 183 | 29 | 7（eobj＋QB 5、eobj 1、QB 1） | 147 | 183 | 2 | 26 | 26 |

被資料擋的原因（一個任務可有多個）：主線 場景只有 order-dp 124、NPC 配置 87、討伐計數器不是 UI8 54、未對照步驟 46、討伐目標沒有怪物配置 31、副本進場 20、BNpcBase 沒有 BNpcName 19；職業 order-dp 100、BNpcBase 沒有 BNpcName 84、計數器 65、未對照步驟 55、副本進場 13。最多的單一原因組合：只因 order-dp 59、只因 NPC 配置 39、只因 BNpcBase 沒有名稱（含計數器）38。

主線與職業任務需要 126 個副本／討伐戰／任務戰鬥（coverage-arr.json `duties`）：沙斯塔夏（cfc 4）有規則端戰鬥世界，任務推進走新的 duty-cleared（前端呼叫待 R6）；任務戰鬥有資料檔的列為「規則資料就緒、導演未接」；其他沒有做。order-dp 場景量測清單 2359 筆（`sceneMeasurements`）給 A／擁有者量測。

### 4. 通用步驟機制（G2，規則端；Quests.Checks 33/33，新增 8 個 e25b_*）

| 步驟類型 | 規則 | 前端需要（for-A.md） |
|---|---|---|
| talk（ToDo 數量 > 1） | 不同 NPC 各算一次，計數在 ToDo 的 UI8 計數器，到數量才前進（之前第一個就前進；受影響的只有 66094，目前前端不提供）。IC-QSTEP-1 | 不用改 |
| interact-eobj／investigate／wait-at-location／enter-area | 目標 EObj；數量 > 1 時用前端給的 instance 區分；同一個 instance 只算一次 | R1、R2 |
| use-action-at-location | 再檢查 action 在步驟的 actionIds；沒資料＝拒絕 | R1 |
| use-emote | NPC＋emote id（記錄的 emoteIds；69393 已補進 playable.json）；數量 > 1 要不同 NPC | R4 |
| quest-battle | `battle-result`：勝利前進；失敗留在原步（改編） | R5 |
| instance-entry | `duty-cleared {cfcId}` 推進所有等這個副本的任務 | R6 |
| attune-aetheryte | 步驟最後的對話要先有任何一個 attune（哪一個以太之光不在步驟資料，INFERRED） | 前端的 attune capability |
| accept／report／kill／deliver-item／guild-join | 不變 | — |

存檔：新的 `Credited`（多目標步驟已算過的目標）是 null 時不寫，舊存檔位元組不變（檢查 e25b_credit_set_is_not_written_for_older_save_shapes）。

**技能鎖的約束**：QuestCatalog.FrontServedCapabilities 必須和 event_flow 的 SUPPORTED_CAPABILITIES 一樣；B 沒有加任何 capability（先加會把技能鎖在前端不提供的任務後面）。

### 5. 任務戰鬥（G3）

- 資料：data/original-client/quest-battles/<id>.json（QuestBattle 表＝client-sheet：時限、等級同步、區域；敵人配置＝pack-reference Level 列；名稱＝Sapphire 舊配置的 BNpcName id，顯示名稱從 TC 表讀；波次與勝負＝改編）。E24 的協調者問題（Sapphire 舊配置算不算任務戰鬥的綁定）仍未決，每個敵人保留 tier。
- 規則：QuestBattleRun——開始給第 1 波，一波全倒才出下一波，首領波倒下＝勝；玩家倒下或超過時限（表值 30，單位分，INFERRED）＝敗。QB 7（65591）檢查：12 波、首領最後、時限 1800 s、等級同步 19。
- 22 個門檻任務（gating-class-quests.json）：19 個任務的戰鬥資料完整（rules-data-complete）；缺的 3 場：QB 53（65997 巴術士 Lv30，沒有用戶端配置）、QB 72（66608 龍騎士 Lv50）、QB 76（66620 白魔 Lv50）有敵人沒有 BNpcName。Lv45／50 的戰鬥多數沒有 E24 綁定研究（E24 只做 Lv≤30；只有 reference 候選）。全部的進場場景只有 order-dp 或未對齊（量測項）。
- 沒有任何任務戰鬥在用戶端跑過；導演 0x8006 沒接（R5）。

### 6. 安裝的資料（全部是加法，已驗證去掉新鍵後與舊檔相同）

- playable.json：步驟 `emoteIds`（1 個）、任務 `instances`（work/e25b/tools/enrich_playable.py；備份 work/e25b/out/playable.installed-before-e25b.json）；產生器 build_playable_general.py 也會輸出這些鍵。
- starter-and-progression.json：每職業 `recommendedShopQuest`。
- 新檔：quest-battles/gating-class-quests.json、quests/coverage-arr.json、evidence/quests/coverage-arr.md。

### 7. 要實機確認的（擁有者／A；都要等 A 接上請求）

work/e25b/click-items.md：B-G1 EObj、B-G2 到點、B-G3 情感動作 69393、B-G4 任務戰鬥 65886、B-G5 副本推進任務、B-F6 隊友套裝、B-F8 不含副本裝的節奏。

### 8. 剩下的缺口（依重要性）

1. 前端機制（A）：EObj 互動與到點（140 個任務）、任務戰鬥導演（99 個任務、22 個技能門檻）、過場（62）、情感動作、attune、0x35 重送。沒有這些，覆蓋表的「前端提供」不會變。
2. 場景對照：224 個任務只有 order-dp（2359 筆量測清單已產生）。
3. 討伐綁定：BNpcBase 沒有 BNpcName（112 個目標）、討伐 ToDo 索引沒解出（79 個是 ToDo 255）、沒有怪物配置。同一個 BNpcBase 在野外資料會對到多個名稱（例如 769 → 367／3099），所以不能直接用 base 推名稱；要從任務 Lua 或 Level 列找證據。
4. NPC 配置：19 個對話目標與約 30 個任務的接任／交付 NPC 不在配置檔。
5. 隊友裝備接線（R8）；DEX 職物理攻擊力顯示（OPEN）；套裝效果規則（OPEN）；耐久 0 規則只有 T3。
6. 節奏：A／S 兩層對擁有者目標都有偏差（THM Lv20／50 偏快、S 層 Lv40 偏慢、CNJ Lv10 偏慢），照實報告；要實機重量。

### 9. 改動的檔案

src/Reimagined.Runs/ClientQuests.cs、src/Reimagined.Runs/QuestBattles.cs（新）、src/Reimagined.Runs/RunService.Quests.cs、src/Reimagined.OriginalFront/QuestHost.cs、src/Reimagined.Server/PlayerStatPipeline.cs、tests/Reimagined.Quests.Checks/Program.cs、tests/Reimagined.Server.Checks/PacingChecks.cs、work/item-data/build_all.py、work/e24/quest-tools/build_playable_general.py、work/e25b/tools/（enrich_playable.py、build_gating_qb.py、quest_coverage_arr.py）、上面第 6 節的資料檔。
