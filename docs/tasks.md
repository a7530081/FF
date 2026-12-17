# V3.1 task graph and acceptance

## 2026-12-17 · Current pause point

- [x] Build and independently verify [v2-69e8abc656a270a1](../work/codex/integration/verification.json) against the shared writer, 60 service configurations and the current external inputs.
- [x] Use the same field rules for the 66347 contest in the host and in the offline walk. Check loss, retry, return, reporting and persistence.
- [x] Recheck the seven failures in the broader offline regression, including the original eight-person settlement contract.
- [x] Mark unresolved scene exits and keep all 19 new routes behind explicit scene review.
- [ ] When work resumes, verify the entrance and battle evidence for 66393. Keep the unconfirmed landmark out of automatic progression.
- [ ] Observe only naturally available interactions in the [consolidated live list](../work/codex/takeover3/live-batch-next.md), including 69546 and 69550 if reachable.

## 2026-12-17 · Previous local integration

- [x] Match the 7 release files, five loaded modules, 47 service scenarios, 40 duty inputs and the [extended dependency index](../work/codex/integration/verification.json).
- [x] Exercise conditional 67121 and 67128 objectives including duplicate, cross-character and failed settlement paths. Verify the 135 to 339 walk and ferry independently.
- [ ] Close the 66347 contest result and the missing 67120, 67126 and 66750 transitions before claiming continuous progress. Check the two missing 5.x scene transitions.
- [ ] Keep [client observations](../work/codex/takeover3/live-batch-next.md) separate from offline coverage. See the [remaining systems](../work/codex/integration/system-matrix/README.md).

**原版用戶端 E24（2026-12-08）**：通用任務機制（資料驅動產生器 IC-QGEN-1、playable.json 32 → 123 條、覆蓋表 work/e24/quest-coverage.tsv、技能鎖過渡規則改用可達性）、沙斯塔夏副本戰鬥世界（規則端）、傷害資料修正（IC-GEAR-2、JobMod、DET 140、坦克斜率 56）、裝備稽核（種族／性別／大國防聯軍限制、HQ 與特殊加成分開、每格上限、耐久 0 不計、隊友穿推薦裝外觀、治療職攻擊魔法威力＝MND）、任務 interact 規則操作。待擁有者點擊：work/e24/click-session.md（N 節為新項）。詳見 docs/original-client-play.md「## E24」。

**E24 協調者總佇列 A–I（2026-12-08，擁有者：下次測試前做完更多，含怪物技能）狀態**：
- A（批次 8 後）：過場期間世界暫停、開場等用戶端回傳、戰鬥狀態不閃爍、等級同步不被 EXP 解除、寶箱多送 1254 戰利品行——已實機；退出圈靠 2 m 伺服器觸發（未實機，用戶端點擊不送 Talk 的根因 OPEN：ObjectSpawn handler／radius／bind layout／可選取旗標）
- A 副本基礎：已做 退出點／捷徑 EObj 生成、退出點是／否→離開（Kawari 規則）、導演開場與 8 s 保底、BoundByDuty 9／28 保持（Duty Finder 離開與 CT 819 的線索）、等級同步（規則端 min(等級,同步)＋用戶端 UpdateClassInfo synced）、通關 EXP 只給一次與放棄（Duty checks 5/5）。實機見 original-client-play.md E24 第 8 節與批次 6。未做：門／鑰匙／開關／珊瑚／漣漪的導演狀態、捷徑傳送、副本名稱（OPEN 線索：Duty Finder 排隊封包）、取得物品 toast（opcode OPEN）、隊友不疊在玩家身上（只在測試輔助瞬移）、自動離場倒數（沒有原版證據）
- B 怪物技能：研究完成 work/e24/mob-action-join.json（311/446 有證據）；引擎接線（詠唱條、地面預兆、狀態、冷卻與條件 AI、傷害百分比 implementation_choice、隊友躲預兆）未做
- C 沙斯塔夏首領與機關：未做（依 A＋B）；目前首領只有一般攻擊
- D 時序：大部分 E24 已做；目標死亡＝原版中斷（ClientTimed 原版路線不重選目標）；剩逐技能命中延遲（.tmb）
- E 量表：元素球預設開；逐層元素球畫面（批次 6 orbs35）；PLD 晉升測試輔助與忠義畫面、GLA 雙態 HUD 元素、剩下引擎量表、依職業任務開關 HUD 未做
- F 裝備／數值：E24 前段已做大部分；E25-B：隊友推薦套裝 API（RecommendedGear，外觀／數值接線請求 work/e25b/for-A.md R8）、不含副本掉落的推薦裝層 recommendedShopQuest、離線矩陣兩層重跑（work/e25b/pacing/）、DET 140／坦克 56 對照本機 planner 一致。未做：隊友接線（A）、DEX 職物理攻擊力顯示（OPEN）、套裝效果（OPEN）、實機重量節奏
- G 任務：E25-B：覆蓋表 data/original-client/quests/coverage-arr.json（work/e25b/tools/quest_coverage_arr.py，三欄：規則端／前端提供／實機）、規則端通用步驟（多目標計數、情感動作、任務戰鬥結果、副本通關推進、attune 前置、use-action-at-location）、任務戰鬥規則（QuestBattles.cs）與 22 個門檻任務對照（quest-battles/gating-class-quests.json）。可玩數不變（主線 71／298、職業 29／183）：剩下的阻擋是前端機制（R1–R7）與資料（order-dp 場景 224 個任務、BNpcName、NPC 配置）
- G 任務：E25-C（2026-12-09，離線）：
  - 可玩數：主線 71 → 102／298；職業 Lv1–50 29 → 39／183。playable.json 從 123 增為 164。
  - 資料完整但等前端的 70 個：data-ready-e25c.json。
  - 卡點：order-dp 主線 124 → 92、職業 101 → 92；NPC 配置主線 87 → 3；步驟類型 28 → 0；BNpcName 職業 84 → 65。
  - 工具：work/e25c/tools/。
  - 實機最小清單：work/e25c/live-scene-list.md（103 個任務、344 個互動），K2 共 28 個，前端請求見 work/e25c/for-A.md。
- G 待辦（E25-C 之後）：
  - 實機量測 R7 首卡：65643、65582、65849、66090。
  - BNpcName 有 220 筆沒有候選：需要找新的來源（Gamer Escape 或 Garland 的怪物資料，見 monster-data-sources）。
  - 前端能力（依可解開的任務數）：cutscene、event-enemies（spawn-groups-e25c）、eobj-interact、instance-duty、quest-battle。
- G 任務：E25-D（2026-12-09，離線）：
  - K1 事件敵人規則（規則端；依 Level 列計入，群組全倒才前進；IC-E25D-K1-1）。
  - 討伐名稱綁定 79 個：T1 任務文字 19 個、T3 Garland 唯一配對 60 個（留一驗證 74/74 一致）。BNpcName 卡點：主線 14 → 9、職業 65 → 26。
  - 計數器 3 個（Sapphire，INFERRED）；NPC 配置 2 個（只有 Level 列 → 新能力 event-npc）；65646 出生群組（Mappy，T3）。
  - data-ready 70 → 91，其中 34 個只差前端 event-enemies。可玩數不變（主線 102、職業 39；playable.json 164 沒改）。
  - 前端請求：work/e25d/for-A.md R9／R10；點擊：work/e25d/click-items.md；詳見 original-client-play.md「## E25-D」。
- G 待辦（E25-D 之後）：
  - A 接 R9（event-enemies）後重跑 `sh work/e25d/tools/run_e25d.sh`，34 個任務會依 R0 列入。
  - 名稱候選 59 個：在實機看名牌（click-items D-8；GLA 65792、LNC 65583、ACN 65991、ROG 65768）。
  - order-dp 量測仍是最大卡點：主線 92、職業 92；THM 65883 只剩 seq 2。
  - OPEN：沒有類型的步驟 3 個、計數器 2 個、任務戰鬥入口 7 個、K2 28 個。
- H 根因：「目前狀態無法使用」主因之一已修（792 Casting 位元在擊殺 tick 被留住，前端在詠唱結束後重送）；重生落到已釋放 index、ROG 節奏未做
- I 擁有者路線：work/e24/click-session.md
- E25-A（2026-12-09，實機寫手，零輸入批次）：A 副本：沙斯塔夏導演流程全程跑通（e25-dsasdir2）、EObj 凍結已修（獨立 object index）、返回凍結查明（不是 TerminateDirector／BoundByDuty；代答後用戶端視窗未關）、返回後 HUD 殘留改為載入後送 TerminateDirector（batch 4）、退出延後 1.5 s、R6 通關推進任務；B 怪物技能：引擎、ActorCast、範圍、詠唱結束判定、TC 狀態已接，野外實機 MEASURED（e25-mob153），副本首領 0 次（首領太快倒）；C 首領：351／556／722／834／1000、麥迪森撤退與放狗、Kawari HP ×0.35；隊友數值跟隨副本等級同步（新）。未做：副本名稱空白（OPEN）、過場 175／176、寶箱訊息與 toast、量表剩餘項、時序重跑、ROG 節奏與寵物、隊友外觀（R8）、B 的 R1–R5／R7。詳見 original-client-play.md「## E25-A」、擁有者點擊 work/e25/click-session.md P 節

未完成（E24 之後，依重要性）：
- 場景對照：224 個任務只有 order-dp 對照、101 個有未對照步驟（整個 2.0 主線的主要資料阻擋），需要用戶端量測場景號
- 開場（三城歡迎任務 cutscene、開場區 181–183）與冒險者入門 attune：新角色目前一個主線任務都接不到
- 任務戰鬥導演 0x8006 與任務戰鬥規則接到原版路線（100 場；99 個任務需要），之後才能接 Lv1–30／30–50 職業任務（過渡規則 OF_QUEST_LOCK_INTERIM 仍有效，現在以可達性判斷）
- 任務 EObj／到點的前端路由（140 個任務需要）、情感動作步驟、0x35 重送、P9 自動前進測試輔助
- 討伐綁定：BNpcBase 沒有 BNpcName、沒有怪物配置、計數器不是 UI8
- 副本：25 個沒有戰鬥世界；沙斯塔夏的門與機關、首領時間軸與 HP、等級同步、寶箱標記
- 推薦裝與實際取得一致；用拿得到的裝備重量節奏；隊友數值（目前跟隨隊長規則）
- 用戶端拒絕目標修正；check_enemy_names.py 擴充到 data/original-client/spawns
- event-entry、坐騎熱鍵列
- 量表對規格差異檢查（work/e24/tools/gauge_engine_diff.py）：上限／解鎖 0 不符；E24 後段補上秘銀暴風 Lv74 +20 獸魂、連珠箭 Lv25 鷹眼、開膛槍龍槍 2720、療傷 Lv32 療傷效果提高 155。引擎沒有的量表（OPEN）：騎士安魂祈禱、武僧鬥氣／氣息／必殺技能量、龍騎士紅蓮龍血／龍眼、吟遊詩人靈魂之聲、忍者結印／風刃／忍氣、召喚寶石／卡邦庫爾、學者異想量表／小仙女。騎士忠義實機畫面需要玩家是 PLD（見 E24 2d）
- 量表稽核剩下的（work/lane-gauge-audit/audit.md）：歌的量表 p2/p9、白魔百合計時、學者以太超流（限戰鬥中、167/188/3583）、召喚寶石與卡邦庫爾、格鬥士鬥氣與鐵山靠、忍者結印 496 與忍術、吟遊詩人詩心（完美音調 1–3 層、換歌重置先查官方指南）、量表 HUD 依職業任務開關（68128、67217、67256、66586、66592）、士氣高揚之策與庇護所的狀態 id、元素球開關待擁有者確認後決定預設
- ROG 實機節奏：測試用角色建立拒絕 ClassJob 29（不是起始職業，MEASURED），要改走行會加入＋換職業的路線
- 出手時序（work/lane-timing-audit/）：已做命中 HP 延後送出（OF_HIT_DELAY_S，預設 0.6 s implementation_choice）、擊倒在命中後、自動攻擊分支、詠速套用、原版路線不套詠唱被動、隊友詠唱中不插能力技、冷卻／次數比對。剩下：逐技能命中延遲（ActionTimeline .tmb 命中幀）、EffectResult 0x3E2／0x118 實測、隊友沒有詠速（係數 1）、擁有者看 HP 條實際何時動（click-session P 節）
- 副本寶箱：用戶端點寶箱 op 383 → 940 開箱＋規則 coffer＋物品走背包路徑 InventoryHost（E24；單人直接給玩家，不擲骰，改編 IC-LOOT-1；寶箱池來源 T3 觀測候選池）；人形怪裸體已修（bnpc-models.json 涵蓋 encounters，NpcEquip 0 的人形 base 0／439／470／3112 是缺口；事件 NPC ENpcBase 裝備未逐一核對）；副本開始的聊天訊息「」任務開始名稱是空的（OPEN）；測試輔助瞬移把隊友疊在玩家身上（只在 OF_DUTY_AUTOWALK）；職能技能教學彈窗（用戶端自己的新手指南）
- EXP 曲線：規則端用專案曲線 CareerExperienceToNext＝100×等級，用戶端顯示 TC ParamGrow（Lv49 需 259,000）。副本通關 EXP 已改成和任務 EXP 一樣換算（E24）；打怪 EXP 與整條曲線是否要換成 ParamGrow 待決定
- 之後的系統（只記錄）：魔晶石鑲嵌、投影衣櫃／投影板、染色（目前一律 0）、大國防聯軍裝備（目前拒絕並記錄）、套裝效果（規則 OPEN：ItemSpecialBonus／ItemSeries 只有標籤）、儲存套裝、精神結合、等級同步 ilvl 縮放、時尚配飾、外觀顯示切換封包（頭盔／武器顯示，OPEN）

**原版用戶端 E23（2026-12-08）**：任務鎖過渡規則、極限技條數修正、復活提示規則端、LNC 連擊；未完成見下。待擁有者點擊：work/e23/click-session.md。

**原版用戶端 E22（2026-12-08）**　

已完成（工程，實機只有零輸入記錄）：
- 循環規格接入規劃器（19 職業，玩家與 AI 同一路徑）；CNJ 營救；特性只算一次；共用 Action 的技能別名。
- 原版極限技規則，野外關閉。
- S152 導航 P1、P1b、P2、P3、P6、P7、P16。
- quest P6。
- 任務才給的技能：每職業從 TC Action.UnlockLink 自動上鎖，規劃器跳過（清單 evidence/jobs/quest-locked-actions.json）。
- 副本通關經驗修正（野外 run 開著也能給）。

待擁有者點擊：work/e22/click-session.md（E19–E22 合併）。

未完成：
- 職業／特職任務在原版路線可玩（57 個；目前以過渡規則 OF_QUEST_LOCK_INTERIM 給技能，任務可玩後移除）：需要任務戰鬥、物件互動、場景分派
- Lv20–40 傷害端（低等級攻擊力斜率、推薦裝）
- 索引重用、用戶端拒絕目標的根本原因
- 副本戰鬥世界（沙斯塔夏）
- 青魔道士 BLU：規格已完成（work/lane-blu/blu-spec.md），排在 2.0 主線（68728 在 70058 之後）與副本之後，照其第 12 節順序；通用怪物免疫模型（10.3）在改控制技時一併套用
- ROG 實機節奏（要先加入雙劍師行會再換武器）
- 副本內極限技（副本沒有戰鬥世界、量表封包未知）、寵物
- quest 場景鏈、開場 181–183、各城主線
- event-entry cave、商城 W/V/H、旅館
- 副本 ACS 100／寶箱／復活提示（通關經驗 E22 已做，實機未量）
- attune、坐騎熱鍵列與音樂
- S152 組隊實機重量（目標連續 ≥120 s）

[E22 紀錄](original-client-play.md#e22-循環規格接入規劃器原版極限技規則s152-導航修補quest-p62026-12-08)

**原版用戶端 E21（2026-12-08）**　

已完成：
- 原版 HP 公式（以 Lv90 白魔官方截圖驗證）。
- 能力值管線：種族、裝備、HQ、食物、特性進入 HP、傷害、防禦，並送到角色視窗。
- 怪物 HP 直接用觀測值。
- 任務經驗改為原版公式（兩個公開數值相符），並加怪物經驗 ×3（改編）。
- 武器換職、陣亡耐久 −2%、Return 冷卻。
- 水晶商城合併（零輸入實機：購買、解鎖訊息、寵物換區重送）。
- E21.3：怪物 HP 去掉 E20 kit 係數，咒術士依原版公式校準（約 4 次詠唱）；登入／換職的 PlayerStats 實機送達；網頁商城（127.0.0.1:17480）零輸入實機購買、收據與拒絕；坐騎技能 60 個坐騎的資料與前端處理（零輸入實機 Effect 與冷卻）。

待擁有者點擊（work/e21/click-session.md）：
- 角色視窗數字
- 任務對話與報酬
- 商城貨幣視窗與試穿
- 副本

未完成：
- 開場 181–183 地圖資料
- InclusionShop 商城頁面 handler 未註冊（710 錯誤 0x40）
- 抽選已取消（E21.4）；THM 原版技能組實測 Lv5 3 次、Lv10 5 次；Lv20 以上未實測；CNJ Lv40 公式 11 次（OPEN）
- 循環規格（work/lane-rotations）尚未接入規劃器；CNJ 缺 7571 營救
- event-entry cave、副本 ACS 100／寶箱欄位、store-host proxy sink、復活提示、quest P6
- 坐騎技能的實際請求形狀、坐騎音樂、可飛旗標
- 三城旅館房間與床／衣櫥／鈴事件
- 副本通關經驗未發放
- 任務場景零輸入 0x35
- S152

[E21 紀錄](original-client-play.md#e212026-12-08e20-未完項擁有者-2026-12-08-指示原版-hp-公式查證優先換職任務零點擊點擊路線)、[E21.3](original-client-play.md#e213-批次-49-結果擁有者說明商城網頁坐騎技能)

**原版用戶端 E20（2026-12-08）**　擁有者點擊回報的八項已處理：雅雅凱交談改為巢狀 DefaultTalk 並修正 PlayerSetup 首職欄位、狀態移除依 Status 表、換區保留狀態、商店回購、全 ARR 野外飛行測試開放、怪物 HP v3（依怪物等級）與等級差經驗、自然回復與脫戰、陣亡後返回原點與治療隊友復活。仍待擁有者點擊驗收：接任務按鈕、Revive 對話框按「返回」、商店回購分頁。武器換職、副本名稱、181–183 開場城、S152 卡頓尚未完成。CNJ 同等級擊殺偶爾超過 20 s，要調的是 CNJ 輸出規則，不是放寬檢查。65881 場景 0 台詞已在實機顯示，「接受」選項之後待點擊。[E20 紀錄與清單](original-client-play.md#e202026-12-08擁有者第二次點擊回報與-batch-2)

**八人協作演練**　雙塔、跟隨目標分攤及缺員後果已走通正式伺服器。極討伐的完整台服版本演出、跨障礙導航與複雜場地的多隊路徑協調仍需逐場驗證。[目前玩法與驗證](party-mechanic-drill.md)

**吟遊詩人任務**　Lv30 轉職與 Lv35《弓兵的戰歌》已通過正常接任、交付與重登。後續需分別核對 Lv40 任務 66623 與 Lv45 任務 66624，以及各自對應的技能、敵人與原場景。[職業進度與資料來源](job-quests-and-equipment.md#從行會入門到轉職)

**普通副本通關**　原生通關圖與勝利樂要在場內核對，離開後再驗收局內構築與職業成長收據。各副本尚需檢查適用的過場、寶箱與隊伍擲骰、場景出口及配對隊員推薦。[查證與驗收範圍](presentation-requirements.md#普通迷宮從尾王到離場)

**素材驗收**　新增任務、副本或職業內容時，先核對原作對象與使用事件，再接到玩家能看到或聽到的遊戲流程。新增或調整敵人配置要重跑 `tools/job_audit/check_enemy_names.py`，並驗證目標框、名牌與增援。文字已確認但原生配置仍有歧義時，在該內容的資料中保留待查項目。[素材使用與系統查證](system-reference.md)

**黑魔與三職責組隊**　採石場三種黑魔流派已完成 16 個配對種子、48 場雙首領與結算比較。冰系在 16 組中均最慢，須比較其控場及群體收益，再調整單體循環。坦克帶怪已在中央薩納蘭的三波怪潮實測，後續需測隊友中途失去仇恨、補師失去視線及副本多批群怪的停車位置。[三流派](../evidence/combat/build-comparison.md) · [野外拉怪](../evidence/combat/tank-pull-field.json) · [戰鬥策略](auto-combat-v31.md)

**介面原生素材**　兵裝庫、日誌與坐騎一覽已定位各自 ULD。創角臉型、髮型與職業選取已使用各自 ULD，實測臉髮切換、捲動後重開與進城保存。後續創角步驟列仍需核對 charamake_progress.uld 與現行選擇流程。導向地圖、傳送清單與訊息欄各自依手冊與對應版面查證，驗收入口見[介面對照](system-reference.md#台服介面與視窗對照)。

**移動與坐騎**　城鎮、野外及副本的徒步跳躍、手動二次按鍵起飛、自動偏好、鎖飛區普通跳躍及地面範圍命中已通過工程驗證。後續擴建野外時，依原生泉點及任務逐區接入可見互動，保留各區獨立進度。新坐騎需補驗專屬跳躍與乘客座位動畫。[系統參照](system-reference.md) · [實機驗收](../evidence/client/movement/jump-check.json) · [區域規則驗證](../evidence/client/field/flight-progression.json)

Each system task starts at its [system reference](system-reference.md). Record the source version, prerequisites, exceptions, intentional V3.1 changes and an actual gameplay check in the owning system document. Each playable content task includes its applicable presentation events using the [shared integration workflow](presentation-requirements.md). Reuse source bindings from the owning manifest. Track unresolved native playback or uncertain event use on the same task.

The Palace of the Dead reference for V13 covers randomized floors, kill-activated passage, shared pomanders and ten-floor boss checkpoints. An initial run from floor 1 starts at dungeon level 1. The three starter field waves use their own encounters and HUD. TC DeepDungeon row 1 references DeepDungeonItem row 2 全景 (icon 27902), which reveals the current map and traps. Row 1 咒印解除 (27901) removes the floor's traps. Row 14 感知寶藏 (27916) reveals buried treasure until one is found. The Palace remains a separate content milestone. [Official TC Palace guide](https://www.ffxiv.com.tw/web/intro/guide/contentsguide/deepdungeon/index.html) · [Installed item records and texture hashes](../evidence/client/palace-of-the-dead-pomanders.json)

The starter field milestone includes walk-out gates, crystal travel, automatic contact, three waves, cooldowns and the selected enemy's HP. Use the TC game manual and installed UI data to identify each indicator before assigning artwork. Test pack links before combat, incoming personal-target alerts when enmity changes, and cast targets independently. Continue the separate high-fidelity dungeon work using each duty's own enemy placements and mechanics.

Six main-scenario battles and the second resident species in each starter field now have rendered or authority evidence in `evidence/client/story/battles`, `evidence/story/battle-http.json` and `evidence/client/field/wildlife-drops.json`. Further encounter adaptation should address additional boss phases, individual cast VFX and audio, and replay or human combat timing against these bounded routes.

The current campaign milestone includes the three city branches, the compressed 2.0–7.3 main scenario, six expansion combat checks, sourced job qualifications and bounded wild hunting grounds. For the current source, playback and field-transport coverage, use the dated section in progress.md and its evidence. Continue adding native playable duties, job kits, region coverage and cutscene playback as part of the full objective.

Automatic solo and party healing has authority coverage for forecasting, cast targeting, resource use and coordination. Further human balance review should assess healing frequency, survival and attack uptime across actual builds and equipment tiers.

Status vocabulary: pending, active, implemented-unverified, verified-engineering, human-review-required, accepted. Accepted requires the full listed acceptance evidence. A passing engineering check does not accept visual quality, playability, balance or performance.

**Latest integration:** the user resumed. Actual in-game charge, flight and hit visuals use existing textures in a new composition. Verify the visual quality of later skill families and enemy effects in play. The previous enemy-audio failure remains available as historical evidence.

## Retained engineering tasks

| ID | Outcome | Evidence and limits | Status |
|---|---|---|---|
| R01 | Preserve source archive and local incremental catalog | 58 archives/1,647,381 records; catalog-validation.json; immutable source | verified-engineering |
| R02 | BIN container identification | Full header evidence for 971,323 entries; unknown/candidate retained | verified-engineering |
| R03 | Actual original static mesh/material rendering | m0001 screenshot, raw source hash match; basic diffuse approximation | verified-engineering |
| R04 | Original skeleton and animation playback | XAT evaluated c0101 FBX exists; skinning/client playback still being verified | active |
| R05 | Actual original skill VFX/audio | SCD/Vorbis decode verified; original skill attachments/timing pending | active |
| R06 | Original scene and collision/environment | Previous LVB/LGB identity samples; full rendered scene/collision pending | active |
| R07 | Durable requirements and exact source spec | MASTER-SPEC-V3.1.md and precedence in AGENTS | verified-engineering |

## User-directed priority (2026-12-04): full maps and frame pacing

The user reported that the game stutters and is full of invisible walls, then directed that every map be restored at its original full size, one after another, with the right monsters, map music, monster hit sounds and the other presentation aspects on each. This priority was set after the VFX priority in PAUSE-HANDOFF-2026-12-04.md and takes precedence over it until the user says otherwise.

| ID | Task | State |
|---|---|---|
| U01 | Measure frame pacing in the rendered client (average/P95/P99, snapshot cadence) and fix the causes | measurement in progress; no fix applied |
| U02 | Replace hand-set movement boxes with collision from original data (derived surface only where the original cannot be decoded, labelled derived); one shared server-side movement rule with slide-along-wall | bounds audit done from code only; feasibility study in progress |
| U03 | Full-territory pipeline: complete terrain and instance set, streaming, collision, original exit ranges, monster placement bound to BNpcName, territory BGM, enemy attack/hit sounds, per-territory check | design in progress |
| U04 | Restore territories in route order: Ul'dah, adjoining field, Toto-Rak, remaining towns and fields, battle arenas, then every remaining TerritoryType scene | inventory in progress; none complete |

Design decisions delegated by the user on 2026-12-04 (the user asked for automatic combat rotation and left conflicts to be resolved here):

- Fields are explored seamlessly. Combat with field monsters happens where the monster stands, on the same map and under the same movement rule, with no hand-off to a separate arena and no position snap. Neighbouring territories connect at the original exit ranges; a load between territories is acceptable, a load inside one is not.
- Dungeons, trials and story battles remain separate instances entered deliberately.
- Automatic casting stays the default everywhere, including the field: the player moves and chooses targets or lets auto-engage pick them, and the job strategy runs the rotation. Manual rotation input is never required.
- Field monsters stand at their original placements with aggro behaviour, instead of the three fixed contact points.

Design principle set by the user on 2026-12-04: playing must not feel like doing chores. Apply it to every system that is restored or added:

- Restored quests keep their original names, characters, places and text, but steps that are only walking back and forth, repeated confirmation or single-item fetching are condensed, chained or completed automatically, and each such change is labelled as an adaptation.
- The player is never left searching: the next objective is always shown and can be travelled to automatically (auto-path on foot or mount, and unlocked aetherytes), with travel interruptible at any time.
- Kill and gather objectives count from normal automatic combat in the area; no separate manual action per target. Turn-ins that need no choice complete on arrival.
- No progress gate may require repeating the same content many times. Repetition is the player's choice, rewarded by the run-level build variety.
- Loot, rewards, level-up choices and inventory never block movement or combat and never pile up into sorting work; sensible defaults apply and the player can change them.
- Loading, confirmation dialogs and menu depth are counted as cost and removed where they add nothing.

| U05 | Smooth motion, WebSocket snapshots, local prediction, right-drag orbit camera | rendered measurement done (evidence/client/perf/after6); no human play yet |
| U06 | In-game spell chain (cast, travel, impact, sound, hit reaction) from original timelines | in progress |
| U07 | Jobs: generated skill definitions for all 31 combat classes/jobs, per-bracket reference rotations (docs/job-rotations.md), generic engine, then per-job packages | data generation and rotation records in progress; engine not started |
| U08 | Main scenario as data: docs/main-scenario.md, data/story/msq (1,035 quests), generic step runtime with the chore rules; territory build order follows chain.json `uldahTerritoryOrder` | data and design done; runtime not started |
| U09 | Field monsters: docs/territory-spawns.md (reference-derived placements), monster scenes and sound banks, server field world | w1f1 data and 16 models done; server world in progress |
| U10 | Territory music: docs/territory-music.md, NativeMusic territory mode | headless checks pass; not heard in the client |

Rollback copy made before this work: work/rollback/2026-12-04-pre-fullmap/. Nothing in U01–U04 has rendered-client evidence yet.

## V3.1 priority implementation

| ID | Task | Dependencies | Acceptance evidence | Status |
|---|---|---|---|---|
| V01 | Audit complete original THM/BLM action/trait/role/LB categories | R01,R02 | Source IDs, job, level, purpose, resources, prerequisites/upgrades/replacements, PvE/PvP/NPC/legacy disposition and asset bindings with unknowns explicit | active |
| V02 | Permanent character, careers, job unlocking and equipment/progress | V01 | Persistent career levels, original base-job relationships and conditions, no run-level promotion, save/migration tests | active |
| V03 | Generic skill/family/evolution/passive/innate/tactical/limit schema | V01 | Source-to-new IDs, slots, prereqs, resource dependencies, current-level eligibility, tank/healer-capable metadata | active |
| V04 | Constrained weighted offers and usable evolution/replacement | V02,V03 | Legal offers, reroll/exclusion/pity, diversity, no high-career pool dilution, role basics guaranteed, seeded repeatable tests | active |
| V05 | Three distinct THM/BLM recommended builds and automatic strategies | V01,V03 | Different start/prefs/evolutions/resource and priority behavior, acquired-skill adaptation, single/AoE and burst policies, tactical override | active |
| V06 | Run experience, rewards, reset and atomic settlement | V02,V04 | Enter→fight/XP→choices→boss reward→settle→next run; career/equipment persist; run state resets; duplicate/crash recovery | active |
| V07 | 原生素材客戶端與共用伺服器 | R03–R06,V02–V06 | Godot 已走過建角、野外、局內選卡、三王與結算。後續追蹤原作特效、聲音掛點、材質及呈現品質。[完整副本驗收](../evidence/client/full-run.json) | active |
| V08 | 一個完整原作副本流程 | V07 | 托托・拉克已實測三王、結算回城和下一輪重置。首領演出、未驗的原作時序及真人遊玩評估仍待完成。[通關](../evidence/client/full-run.json) · [機制對照](totorak-reference.md) | active |
| V09 | AI 與玩家共用技能池、資源與職能判定 | V05,V08 | 二名真人與二名 AI 已通過共用隊伍流程。仍需分流派核對 AI 選卡、資源循環與處理首領機制的結果。[混合隊伍實測](../evidence/server-totorak-checks-v31.json) | active |
| V10 | 多人升級、重連、混合隊伍狀態一致性 | V06,V09 | 已驗連線恢復、伺服器重開、升級不暫停隊友、結算重送及新局重置。併發中斷及多人長時間穩定性持續追蹤。[連線與重開驗收](../evidence/server-totorak-checks-v31.json) | active |
| V11 | Initial THM/BLM run quality/balance acceptance | V08-V10 | Three builds genuinely playable, useful choices, clear mechanics, human playtest and recorded shortcomings resolved | pending |
| V12 | Tank and healer validate generic architecture | V11 | A four-player field fight verified effective Cure healing, per-enemy threat and target changes. Tank stance, mitigation and combo behavior have combat checks. Full role audits, later kits and human balance trials remain open. | active |
| V13 | Expand original jobs and content | V11,V12 | Per-job skill dispositions/builds, original dungeons/trials/extreme/savage/ultimate/alliance/deep dungeon roadmap, real per-content acceptance | pending |
| V14 | Final game verification | V13 | All V3.1 requirements plus retained V2 visual, performance, stability and actual play gates proven | pending |
| V15 | Starting cities and quests | V02,V07 | The three starter UIs, original districts, weapons, music and nine native resident assemblies pass the in-game encounter checks. Broader story, facial animation and cooperative town state remain open. | active |
| V16 | Level-appropriate routes, enemies and gear | V02,V06,V08 | The gated Copperbell-based quarry and its drops supplement the starting route. Check both encounters, save recovery, floor coverage and equip legality in the actual client. Expand level bands and gear appearance after verification. | active |

### V12、V13、V15 的追加起始職業與捏角

八個種族、十六個部族的男女角色已全部開放。各組可選的原版臉型與髮型依台服選單決定，目前按組合計有 132 個臉型選項、1,509 個髮型選項。四個起始職業均已建立並重登。美容師取得款另依解鎖條件製作。下一步為驗證眼形、眉毛、鼻型、嘴型等獨立調整，並核對裝備和坐騎在各骨架的掛點。[32 組實際創角畫面](../evidence/client/creation/identity-selection/roster.jpg) · [128 名角色建角及重登](../evidence/client/creation/identity-authority.json)

創角圖鑑收錄台服原作的八個起始職業。咒術士、幻術士、斧術士已有實機流程。弓術士已通過正常建角、出生城、行會及野外射擊的權威驗收，角色演出另依客戶端證據追蹤。劍術士、格鬥士、槍術士和巴術士仍待開放。以下物品、主副手模型及職業任務均能追到台服原始資料。[創角圖鑑](../config/jobs/creation-guide.json) · [任務與資格](../data/jobs/job-quests.json) · [弓術士通關存檔驗收](../evidence/jobs/archer-opening.json)

| 起始職業與出生城 | 起始實物與角色動作待驗 | 技能與轉職待接入權威 | 實際放行前的驗收 |
|---|---|---|---|
| 劍術士・烏爾達哈 | 風化短劍 1601，w0201b0043 材質 1。先鋒劍的短劍、測試用楓木方盾及掛點已通過共用播放驗證。拔刀與格擋姿勢待查。[實拍](../evidence/client/class-playback/fast-blade-contact.png) | 先鋒劍 9、戰逃反應 20、暴亂劍 15；建防護職能、連擊與仇恨。職業任務至 65801，騎士資格 66591。 | 由創角進沙都，拔劍實戰，驗隊友仇恨、減傷、轉騎士後等級與存檔。 |
| 格鬥士・烏爾達哈 | 風化骨拳 1680，w0301b0009、w0351b0009 均材質 1。左右手分件，須實拍出拳、移動與收武器。 | 連擊 53、正拳 54、崩拳 56；建身形與連段。職業任務至 66103，武僧資格 66597。 | 驗兩手正確、身形接續、單機與隊伍自動出招、武僧資格及量譜。 |
| 槍術士・格里達尼亞 | 風化長槍 1819，w0501b0003 材質 12。驗雙手握槍、收槍及長柄穿模。 | 精準刺 75、貫通刺 78、龍劍 83；接長槍連擊。職業任務至 65975，龍騎士資格 66603。 | 驗森林開場、連擊條件、近戰距離、轉職後跳躍技能和地形落點。 |
| 弓術士・格里達尼亞 | 風化短弓 1889，w0601b0001 材質 8，副件 w0698b0001 材質 2。角色持弓、拉弦與飛矢演出依實機驗收追蹤。 | 已接強力射擊 97、直線射擊 98、猛者強擊 101、毒咬箭 100、鷹眼觸發、移動射擊與中毒。職業任務至 65612，66621 依序找回並交還護身符，可永久轉職吟遊詩人。 | 已驗弓術出生、裝備、野外擊殺、同城由幻術士兼修、存檔，以及四招的自動與手動判定。吟遊詩人已由正式入口轉職、重登並帶原弓進場，Lv30 取得賢者的敘事謠。[轉職驗收](../evidence/jobs/bard-promotion-http.json)[權威戰鬥測試](../evidence/combat-checks-v31.json) |
| 巴術士・利姆薩・羅敏薩 | 風化魔導書 2142，w1708b0001 材質 1。已驗原書、詠唱起始／循環、召喚收尾及卡邦庫爾骨架。遊戲內歸屬、跟隨與遣返待接。[實拍](../evidence/client/class-playback/carbuncle-with-arcanist.png) | 毀滅 163、卡邦庫爾召喚 25798、守護之光 25799、醫術 16230。職業任務至 65997，召喚士資格 66627，學者資格 66633。 | 由海都入場，驗召喚、戰鬥、治療、兩個獨立靈魂水晶，共用巴術士等級與保存／重登入。 |

五職各需供伺服器載入的起始 Job、武器與技能目錄，並接上 Roguelike 候選池、推薦流派、自動與手動戰鬥。每職須跑完一次正常建立、出生城、戰鬥、掉落穿裝、職業任務交付及重登。30 級轉職並行驗證《青葉的思考》前置。[台服職業指南](https://www.ffxiv.com.tw/web/intro/guide/battle/)

## Deferred or superseded V2 work

The next content priority is a branching decision that changes what the player does during a run. Expand scenery or population when it serves a playable encounter, quest, reward or useful town service. The first personal risk/reward choice has two outcomes in play; repeated human runs should measure pick rates, avoidable hits, payout and resulting builds.

The earlier priority for PLD/DRG/BLM/WHM contextual combat, low-four-button unified interface, dynamic overworld event chains, extensive NPC economy/guild/social/ecology simulation and procedurally varied exploration is superseded or lowered by V3.1. Do not spend current implementation effort expanding those systems before the complete THM/BLM dungeon progression/build/auto-cast loop.

Original-world towns/story remain long-term content. Existing ownership, geometry, immutable source, cache, transaction and network engineering may be reused when compatible. Keep original V2 documents and evidence available for retained acceptance requirements.

## Release gates

- New presentation steering is tracked in presentation-requirements.md: native ability icons/effect cards; original job-resource UI; verified player/enemy animations, VFX, sound and timing. Online verification is required where local source evidence is insufficient. These remain part of R04/R05/R06/V01/V07/V08 rather than a reduced deliverable.
- Latest V07 engineering evidence: full-run.json passed all three reconstructed stages, five choices, settlement and new run; native-job-gauges.png exercises fixed UI states. V08/V11 remain unaccepted because visual fidelity, original map traversal/music, pacing and human gameplay have not passed.
- Latest original audio update: three source-linked tracks load and mix; native Vorbis loop positions and actual client battle/victory/stop/next-run switching pass. Exact per-boss music commands, native mixing/sound effects and human listening remain pending. Twelve enemy motion render samples verify original animated scenes; this does not accept complete attack VFX/timing or materials.

- Engineering-only states require reproducible commands and real input data where relevant.
- Original models/materials/bones/animation/VFX/scenes require actual rendered and continuous-motion evidence.
- A complete run requires actual client operation from permanent character state to settlement and a fresh subsequent run.
- Multiplayer requires real independent clients; a loopback unit test does not prove full cooperative gameplay.
- Target performance requires identified hardware; RTX4090 results do not establish RTX3060 requirements.
- Human gameplay/balance/quality acceptance remains required. Never invent subjective scores or mark the full game complete from a single engineering run.

- Native playback follow-up: compare Fire's original footage against the server damage tick, target health readout and TMB contact frame. The rendered contact sheet records the target at 1620/1800 during flight. Keep simulation authority separate while investigating HUD presentation timing.
- Missing typed presentation bindings: actions previously drawn solely by elemental palette and the two poison footprints tail-poison-circle/pod-poison-burst must retain authoritative gameplay without a borrowed effect until their own source chain is verified.

- Treat timing in evidence/client/fire/play.json as the measured baseline. Choose a projectile presentation and authoritative impact policy for an original encounter. Verify cancel, dead target, shield and retransmission cases before changing damage timing.
- GPU rerun captured both live tower (tick 413) and stack (tick 654) overlays. Add a rendered mixed-party missing-participant scenario if validating the failure feedback.
