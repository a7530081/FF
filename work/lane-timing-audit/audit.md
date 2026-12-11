# 施法／冷卻／傷害時序稽核（lane-timing-audit，2026-12-08）

範圍：只讀稽核。我沒有啟動遊戲或伺服器，也沒有改動 src。資料來自既有的零輸入批次紀錄，加上兩場擁有者自己的遊玩紀錄。
本資料夾的檔案：
- `tools/timing_audit.py`：逐次施法抽取時間點。用 `-I -B` 執行，參數為 `<logs_dir> <out.json> <run...>`。
- `tools/recast_vs_sheet.py`：比對規則資料的詠唱／冷卻／次數與 TC Action 表。
- `timing.json`、`timing-stdout.txt`：24 場批次的完整結果。
- `timing-owner.json`、`timing-owner-stdout.txt`：擁有者兩場遊玩的結果。
- `runs-analyzed.txt`：這次分析固定使用的紀錄檔戳記。稽核進行中，另一個 agent 新開了一場 e24-pkthm20-1796764826，已排除。
- `recast-vs-sheet.txt`

來源等級：**MEASURED**＝本專案紀錄或本機表格的實測值；**REFERENCE**＝本機收錄的開源伺服器或解析器原始碼（Kawari、Machina）；**T3**＝社群文件；**INFERRED**＝推論，需要驗證。行號以稽核當下為準，src 正由其他 agent 修改，行號可能已漂移。

---

## 結論先講

1. **「技能還沒到怪物先扣血」的主因（MEASURED，1082/1082 次）。** 怪物 HP 條的更新和技能 Effect 在同一毫秒送出：`UpdateHpMpTp(src=怪物)` 比 `Effect` 早 0～3 ms。中位數 0.000 s，範圍 −0.003～+0.002 s。HP 條因此在詠唱完成、法術剛放出的那一刻就降下，不等火球或劍擊命中。擊殺時更明顯：HP 0、ActorControl 6/14 與 SetMode 2（死亡）和致命 Effect 或 DoT 同時送出。213/213 次擊殺量到「死亡 − 最近的 Effect／DoT」介於 0.000～0.003 s，中位 0.001 s。HP 還有第二條通道：StatusEffectList 也帶 HP（`bridge_front.py:2593-2596`、`:2654`）。316 次怪物狀態列送出中，有 66 次落在扣血 Effect 前後 50 ms 內，雷電、昏亂等附加狀態的技能會透過它再送一次新的 HP。怪物打玩家（425 次）、DoT 跳字也一樣，全都沒有命中延遲。
   - 原版的順序（T3＋REFERENCE）：ActionEffect 在「鎖定」時送出。傷害要到對應的 EffectResult（同一 global sequence）才真正生效，中間隔一段**因技能而異**的命中延遲。UpdateHp（ACT line 39）只用於自然回復的跳數，NPC 一般收不到。我們的前端從不送 EffectResult，卻用 UpdateHpMpTp 立刻設定 HP。
2. **次要原因 A：GLA 自動攻擊有 80 次「只扣血、不顯示命中」（MEASURED，8 場 GLA）。** 前端為了避免 seq-0 鎖死用戶端，壓下了玩家的自動攻擊 Effect（`NOT shown`）；80 次中，每一次都在 50 ms 內送了該怪的 UpdateHpMpTp。另有 207 次以 seq 0 補送，時間也和 HP 同一刻。
3. **次要原因 B：規則的詠唱比用戶端短，有歷史證據（MEASURED）。** Roguelike 的 0.85 詠唱被動讓規則的 Fire 只詠唱 1.70 s，用戶端自己的詠唱條應為表定 2.0 s。這點是 INFERRED：前端另送了 1.70 s 的 ActorCast 回聲（`bridge_front.py:2724-2725`），它是否會改寫用戶端的詠唱條沒有量測。擁有者遊玩 play-1796683808 中有 6 次 Effect 早於用戶端詠唱結束 0.28～0.31 s。最後一份出現 `cast=1.70s` 的紀錄是 e21-xthm（12-08 11:13），e23/e24 與擁有者 play-1796713761 都已不再出現。程式路徑仍在（`Casting.cs:76-80` 的 `castTimeMultiplier`，以及資料 `blackmage-v31.json:1869`、`conjurer-starter.json:38`），被動一旦再被授予就會重現。
4. **自動循環是否等詠唱與冷卻：玩家這條路徑「是」。** 1233 次玩家動作（THM 298、CNJ 498、GLA 437）中，GCD 提前 0 次、能力技提前 0 次、動作鎖內請求 0 次。詠唱未完成就請求只有 1 次，是 −0.057 s 的容差，算不上違規。原因是玩家的每個動作都由未修改的用戶端自行執行，用戶端本身就擋住了冷卻與詠唱。規則端還有幾個隱患：沒有套用詠速／技速、AI 隊友可在詠唱中插能力技、隊友舊紀錄的 GCD 為 2.0 s 等。現行批次裡沒有隊友，所以隊友一項**未量測**（見 D）。

---

## A. 原版如何在封包與時間上排序一個動作

| 階段 | 原版 | 來源 |
|---|---|---|
| 開始詠唱 | 伺服器送 ActorCast（技能、詠唱秒數、目標、位置）給範圍內所有人；施法者用戶端自己的詠唱條由本地 UseAction 驅動 | REFERENCE：Kawari `servers/world/src/server/action.rs:51-75`（cast_time 取 Action 表 Cast100ms，註明「TODO 依 haste 修正，與用戶端相同」）；MEASURED：我們的 ActorCast 166 已在 TC 用戶端驗證 |
| 詠唱完成／鎖定 | 伺服器在詠唱結束時送 ActionEffect（opcode 872；標頭 animationTargetId、actionId、globalEffectCounter、**animationLockTime**、rotation、actionAnimationId、variation、effectDisplayType、效果列表）。傷害在此「快照」 | REFERENCE：Machina TC `Headers/TraditionalChinese/Server_ActionEffect.cs`；Kawari `action.rs:501-515`（animation_lock = 0.6，`core/src/common/game.rs:85`）；T3：consolegameswiki「Snapshot」頁 |
| 命中／實際生效 | 經過**因技能而異**的命中延遲後，伺服器送 EffectResult（TC opcode 0x3E2，含 RelatedActionSequence＝ActionEffect 的 global sequence、ActorID、CurrentHP、MaxHP、CurrentMP、狀態列）。ACT line 37「NetworkActionSync」就是這個封包：ability 行（21/22）在動作「鎖定」時出現，37 行在動作「真正發生」時出現，並以 sequence 對回 21/22 | T3：OverlayPlugin cactbot `docs/LogGuide.md`（Line 37 一節，引述 Ravahn）；REFERENCE：Machina TC `Server_EffectResult.cs`、`Opcodes/TraditionalChinese.txt`（EffectResult 3e2、EffectResultBasic 118）；Kawari `core/src/ipc/zone/server/effect_result.rs` |
| HP 條／飄字 | 用戶端在動畫時間軸的命中點顯示飄字。HP 的權威值隨 EffectResult 到達。**這個 TC 用戶端是否單靠 Effect 就降 HP 條：未量測（UNKNOWN）** | INFERRED |
| UpdateHpMpTp | ACT line 39 = 自然回復跳數；文件說 NPC（寵物除外）一般收不到 | T3：LogGuide Line 39 |
| 延遲大小 | 社群例子：Scorch 近 2 s、Decimate 約 1.8 s，隨技能固定、不能縮短；一份社群模型寫「詠唱技傷害在 cast − 0.54 + 命中延遲，瞬發在命中延遲」 | T3：搜尋結果（icy-veins、consolegameswiki 等；未逐頁核對）。**本機表格沒有逐技能的命中延遲欄位**：Action 表只有 AnimationEnd、AnimationHit（ActionTimelineHit）的動畫參照，命中幀在 .tmb 時間軸內，尚未解析 |
| 死亡 | 傷害生效（EffectResult HP 0）後才送死亡 ActorControl | INFERRED（由上兩列推得） |
| 詠唱／GCD | GCD 從開始詠唱起算；詠唱時間大於 GCD 時，回轉＝詠唱時間；詠速與技速依公式縮短兩者；狀態（即刻詠唱、星極火 3 的冰、靈極冰 3 的火、火苗）使詠唱變為一半或瞬發；用戶端在可用前約 0.5 s 接受排入，但一定到可用時才執行；中斷的詠唱會退回 GCD | 一般遊戲知識（T3）；我們 `bridge_front.py:99` GCD_EARLY_S 0.45 的佇列窗口即依此 |

仍未知、要查的項目：
- 每個技能的命中延遲。候選來源有三：本機 ActionTimeline 的 .tmb 命中事件幀（不必全量解出，只解目標技能的時間軸）、FFXIVClientStructs 的 ActionEffectHandler 欄位（本機 `research_completion/combat_stats/repositories/aers__FFXIVClientStructs`），以及實機截幀量測。
- TC 用戶端收到只有 Effect、沒有 UpdateHpMpTp 時，HP 條會不會動。已搜尋：`work/original-client-study/e8_findings.txt` 的 Q2（Effect handler 0x8b9220）明寫飄字建立（0x8b7ef0 及其呼叫）「NOT traced」；`e7_effect.asm` 只有函式範圍；`docs/original-client-e3.md:163` 只記 UpdateHpMpTp handler 0xa718a0。另一個 MEASURED 事實：來源角色若處於 Dead 模式，Effect 會整筆丟棄（0x8b9a51）。
- EffectResult 0x3E2 在 TC 7.3 用戶端是否被接受。這個 opcode 只是社群清單，尚未實測。

我們目前送出的 Effect（`work/original-client-run/e3_exp.py:111-128`）：lock 固定 0.6，src_seq 對應用戶端請求；沒有 EffectResult。

## B. 我們的伺服器實際怎麼做（一次玩家施法的完整路徑）

1. 規則決定 → `cast-intent`。前端用 0x750 把動作排入用戶端佇列（`bridge_front.py:2690-2703`、`2824-2843`），用戶端自行開始施法，並送 473 請求。
2. `ConfirmIntent` 在 473 到達時開始規則詠唱（`ClientTimed.cs:241-297`；BeginAbility 在 `Casting.cs:7-63`）。若規則裡上一個詠唱剩不到 12 tick（0.2 s），會提前結算（`ClientTimed.cs:276`）；GCD 與動作鎖剩不到 0.2 s 也直接歸零（`:277-280`）。
3. 規則在詠唱完成時才扣 HP（`CombatWorld.cs:235` → `Casting.cs:166-375`，`DamageEnemy` 在 `:314`）。也就是規則端**不是**開始詠唱就扣血。量測 damage − cast-started − 規則詠唱：中位 0.000 s，範圍 −0.068～+0.011 s。負值來自 hostT 在 Diff 時才打戳，不是真的提早。
4. **主機 Diff 的順序**（`Program.cs:2245-2362`）：先對每隻怪呼叫 `Show(...)`，HP 有變就 Emit `hp`（`:2273-2284`、`:2382-2386`），然後才 `Translate` 事件並 Emit `effect`、`death`（`:2286-2288`、`:2866-2872`、`:2918-2920`）。玩家自己的 HP 則在事件之後（`:2328-2330`）。
5. **前端**收到 `hp` 立刻送 `UpdateHpMpTp`（`bridge_front.py:2545-2590`，怪物在 `:2590`、玩家在 `:2572`）。收到 `effect` 也立刻送 `Effect`（玩家走 `:2933-2947` → `_player_effect` `:3042-3048`，怪物與隊友走 `:2948-2954`）。`--bridge-effect-hold` 預設關（`:2996-3015`），而且就算打開，也只延到用戶端詠唱結束，不是命中點。死亡在 `r_death`（`:3050-3060`），同一刻送 HP 0、AC 6、AC 14、AC 2/2。
6. 實例：e24-pkthm30 第一發 Fire（seq 1）。用戶端 473 在 887.281 到達，規則 887.319 開始詠唱 2.00 s。889.301 送 UpdateHpMpTp(怪)，889.302 送 Effect，用戶端詠唱約在 889.24～889.28 結束。擊殺那發（seq 6）在 900.247 同一毫秒送出 Effect、UpdateHpMpTp(0) 與三個 ActorControl（DEATH）。

各類動作的情況：
- **瞬發 GCD（劍術技、雷電、火苗大火焰）：** 規則在確認時立即結算（`Casting.cs:61`）。Effect 與 HP 在請求後 0.004～0.047 s 送出（中位 0.021，n=525），揮劍動畫還沒打到 HP 就降了。
- **能力技（Addle 等）：** 走 `utility-used`，Effect 無傷害，不影響 HP。
- **DoT 跳數：** AC 23 飄字與 HP 同刻送出（`bridge_front.py:2924-2932`），這點與原版相符（原版 DoT 跳時 HP 也同步）。
- **自動攻擊：** 玩家的自動攻擊在前端沒有自己的分支，被當成「沒有用戶端請求的規則動作」處理（`:2933-2945` → `_seq0_effect` `:3023-3040`）。用戶端可能正在詠唱或有排入的請求時，Effect 會被壓下，但 HP 已由 Diff 送出（GLA 共 80 次）。
- **怪物打玩家：** 規則 `enemy-hit` → `Effect`（actionId 固定 7）→ 玩家 HP 在 0～3 ms 後送出（n=425）。怪物的技能 Effect 也固定為 action 7，屬於另一個問題，不在本題。
- **AI 隊友：** ActorCast 在規則開始詠唱時送出，Effect 在規則結算時送出，HP 同刻送出，問題相同。
- **週期 HP 同步：** `Show` 只在 HP 有變化時送出，不是定時送。但它在規則結算的那個 tick 就送出，這正是 HP 提早出現的管道。沒有對應 Effect 的怪物 HP 送出，經抽查都是脫戰回滿（例如 play-1796713761 的 6 次都是 1111/1111）。

**原因整理：**
- (1) 主因：前端把規則 HP 以 UpdateHpMpTp 立刻送出，順序在 Effect 前、同一 tick，而且沒有命中延遲。
- (2) 死亡封包同樣沒有延遲。
- (3) 自動攻擊的 Effect 被壓下時，HP 照送。
- (4) 歷史上規則詠唱曾短於用戶端詠唱（0.85 被動）。

規則端並不是在開始詠唱時扣血。

## C. 既有紀錄量測（zero-input，未開遊戲）

樣本：24 場（e24 THM/CNJ/GLA 10–50，e23 THM/CNJ/GLA 20–40），共 1233 次玩家動作：GCD 1089 次（其中硬詠唱 708 次），能力技 144 次。用戶端詠唱長度用「表定 Cast100ms × 規則記錄的 gcd 係數」估算；狀態造成的半詠唱或瞬發，則用規則的值當作用戶端也同樣套用（INFERRED，理由見後）。

| 量測 | n | 最小 | p10 | 中位 | p90 | 最大 |
|---|---|---|---|---|---|---|
| 目標 HP 送出 − Effect 送出（s） | 1082 | −0.003 | −0.001 | 0.000 | 0.000 | 0.002 |
| Effect − 估計用戶端詠唱結束（硬詠唱） | 702 | −0.041 | −0.010 | 0.016 | 0.079 | 0.189 |
| Effect − 用戶端請求（瞬發） | 525 | 0.004 | 0.013 | 0.021 | 0.030 | 0.047 |
| 規則詠唱 − 估計用戶端詠唱 | 708 | 0.000 | 0.000 | 0.006 | 0.081 | 0.182 |
| 規則開始 − 用戶端請求（延遲） | 1233 | 0.000 | 0.001 | 0.003 | 0.005 | 0.022 |
| GCD 間隔 − max(回轉×係數, 詠唱) | 1065 | −0.002 | 0.015 | 0.116 | 1.426 | 121（脫戰） |
| 能力技間隔 − 表定回轉 | 104 | 0.006 | 0.085 | 10.7 | 47.0 | 79.7 |
| 怪物命中玩家：玩家 HP − 怪物 Effect | 425 | 0.000 | — | 0.000 | 0.001 | 0.003 |
| DoT：HP − AC23 飄字 | 182 | −0.002 | — | −0.001 | 0.000 | 0.001 |

（後兩列是逐場結果的彙總，見 `timing-stdout.txt` 每場一行。）

違規計數：

| 類型 | 次數 | 最差例 |
|---|---|---|
| 目標 HP 在 Effect 當刻或之前送出（沒有命中延遲） | **1082/1082** | e24-pkthm30 seq 1：HP 889.301、Effect 889.302；擊殺 seq 6 的 HP0＋死亡與 Effect 同在 900.247 |
| 擊殺時死亡封包與致命 Effect／DoT 同刻 | **213/213**（0.000～0.003 s） | 同上 |
| 自動攻擊 HP 降而 Effect 被壓下（不顯示） | **80**（GLA 8 場，80/80 旁有怪物 HP 送出；另 207 次以 seq 0 補送） | e24-pkgla40 有 24 次 NOT shown／55 次 seq 0 |
| Effect 早於估計的用戶端詠唱結束 | 1（−0.041 s，e23-pkthm30 seq 15）＝容差 | e23 THM/CNJ 的 stats 行記的是 gcd x1.000；誤差在確認容差內 |
| 上一個詠唱未結束就請求下一個 | 1（−0.057 s，e23-pkthm30 seq 16 Addle）＝容差 | 同上 |
| GCD 早於回轉 | 0 | — |
| 能力技早於冷卻／次數不足 | 0 | — |
| 0.6 s 動作鎖內請求 | 0（真正的違規） | 前端 LOCK 行（能力技請求 → 下一 GCD 請求）n=133，最小 0.546 s、中位 1.467 s。唯一低於 0.6 s 的一筆是 e24-pkgla40 插言 7538 被規則拒絕（nothing-to-interrupt），前端以 ACS 700 結束該動作後用戶端立即接 GCD，屬於拒絕流程 |
| 規則拒絕的用戶端請求 | 2 | 都是插言 7538 nothing-to-interrupt（e24-pkgla40），就是該場 117 個請求只有 115 個被接受的原因 |
| 規則詠唱短於用戶端詠唱 | 0（e23/e24） | — |

擁有者遊玩：
- **play-1796713761**（THM，37 次）：HP 與 Effect 同刻 31/31；沒有時序違規。
- **play-1796683808**（THM，31 次）：HP 與 Effect 同刻 24/24。規則詠唱 1.70 s 對用戶端 2.0 s，有 6 次 Effect 提早 0.28～0.31 s（seq 15、18～22）。seq 17→18 的 GCD 間隔 2.142 s 不是違規：seq 17 因移動被取消，原版取消會退回 GCD。

狀態修正的佐證：e24-pkthm50 的「火苗大火焰」規則詠唱 0 s，下一個 GCD 請求在 2.58～2.72 s 後到達；靈極冰 3 的大火焰（規則 1.75 s）之後，下一個請求在 2.52～2.70 s（e23-pkthm40、e24-pkthm50）。若用戶端詠唱的是完整的 3.3～3.5 s，不可能這麼快，可知用戶端也套用了瞬發或半詠唱（MEASURED 推得）。AF3 下暴雪的半詠唱（1.0 s）無法從紀錄確認，因為紀錄裡沒有用戶端詠唱結束的行。

AI 隊友：e23/e24 沒有隊友（accept「ally actions」FAIL {}）。舊紀錄 e10d、e11-c2（12-07，Roguelike 期間）中，CNJ 隊友石頭的 ActorCast→Effect 與詠唱秒數一致（中位 0.000，n=191）。但詠唱為 1.22 s 或 1.5 s（表定 1.5 s，套了被動），**GCD 間隔 2.0 s，短於表定 2.5 s**（例：e11-c2 的「蘇恩」連續 2.000 s）。這是歷史資料，現行版本未量測。

紀錄缺口與建議新增的行：
- 用戶端實際詠唱長度：建議前端在每個 473 後記 `CLIENTCAST seq=<s> action=<a> t=<req> expected=<sheet×speed×state> state=<AF/UI/firestarter/swift>`；若能從記憶體讀用戶端施法資訊，再加 `CLIENTCASTEND seq=<s> t=<…>`。
- HP 送出的原因：`HPSEND id=<actor> hp=<v> reason=effect|death|regen|reset|dot inst=<instance> t=<…>`。
- 隊友動作（規則 TIMELINE 目前只記玩家）：`TIMELINE ally-cast <actor> <ability> action=<id> cast=<s> gcd=<s> tick=<t>`，以及 `ally-damage`、`ally-utility`。
- 自動攻擊：`TIMELINE auto <actor> target=<id> amount=<n> tick=<t>`，前端另記 `AUTO shown|suppressed seq=…`。

## D. 自動循環的「可用」判定

閘門都在 `BeginAbility`（`Casting.cs:7-63`）：
- 個別冷卻：`Cooldowns > Tick`（`:13`）
- 動作鎖：`AnimationLockUntil`（`:16`；只有瞬發會設鎖 `:59`，預設 0.6 s，`Decision.cs:18`）
- 詠唱中或 GCD 未到：`Cast` 或 `NextCastAt`（`:23`，`NextCastAt = start + max(cast, GCD×haste)` 在 `:53-57`）
- 次數：`SpendCharge`（`Kit.cs:67-82`）
- 移動：`:44-45`；用戶端步行中不開硬詠唱（`:35-36`）

規劃器（CombatWorld 的 tick 迴圈 `:238-245`、StrategyRunner `:20-71`、`CanWeave` `Decision.cs:41-50`，含安全邊際 6 tick）只負責挑選，執行一律經過 BeginAbility。

| 類別 | 自動循環是否等到可用 | 依據 |
|---|---|---|
| 玩家 GCD 回轉 | 是 | 0 違規（1065 個間隔，最小 −0.002 s）。用戶端自己執行；前端最多提早 0.45 s 排入（`bridge_front.py:2805`），用戶端到可用時才執行 |
| 玩家詠唱時間 | 是（e23/e24） | 0 次規則詠唱短於用戶端；Effect 中位落在詠唱結束後 0.016 s。歷史上 0.85 被動曾讓規則短 0.3 s |
| 玩家能力技冷卻／次數 | 是 | 0 違規（104 個間隔，最小 +0.006 s） |
| 動作鎖 | 是 | 0 次 0.6 s 內的請求 |
| 規則端提早容差 | 有，但受限 | `ConfirmSlackTicks`=12（0.2 s）會把規則的 GCD、鎖與詠唱提前結束（`ClientTimed.cs:26`、`:276-280`），用來追上用戶端，不會讓用戶端提早執行 |
| 詠速／技速 | **否（規則端）** | `GcdFactor` 只出現在紀錄（`Program.cs:2538`、`PlayerStatPipeline.cs:211`）；`GcdTicks`（`Kit.cs:25-30`）與 `CastDuration`（`Casting.cs:71-84`）都沒有套用。現在係數最低 0.946，差距 0.135 s，仍在 0.2 s 容差內。係數低於 0.92（GCD 差距 > 0.2 s）時，用戶端的請求會被規則以 actor-busy 拒絕，前端再送 ACS 700 中斷用戶端施法。AI 隊友則一律慢（GCD 2.5、詠唱不縮短） |
| 狀態造成的瞬發或半詠唱 | 規則有（即刻詠唱、AF3 冰、UI3 火、火苗） | `Casting.cs:38-48`、`:75`；用戶端靠 StatusEffectList 與量譜得知（`bridge_front.py` REQUIRED_STATUS、`Program.cs:2397` RoleStatuses）。AF3 冰的用戶端詠唱長度未確認 |
| 專案被動（0.85／0.8） | **風險** | `Casting.cs:76-80` 仍會乘 `castTimeMultiplier`，Ley Lines 也會乘 0.85（`:81`）。原版 Ley Lines 是給狀態，用戶端知道；Roguelike 被動用戶端不知道。現行紀錄未出現 |
| AI 隊友詠唱中插能力技 | **風險（程式路徑，未量測）** | `Casting.cs:20-22` 把 utility 轉到 UseUtility，位置在 `:23` 的 `Cast` 檢查之前；`ProtectAgainstWarnings`（`AdditionalEffects.cs:139-157`，詠唱中也會跑，`CombatWorld.cs:242`）會在詠唱中對 Surecast、Addle 呼叫 BeginAbility。玩家這邊只會變成 intent，由用戶端擋下，但 AI 隊友會真的在詠唱中施放 |
| 次數型 | 大致是 | `Casting.cs:14` 的充能箭在鎖與 GCD 檢查之前就返回（只影響 BRD） |
| 資料與表格比對 | 3 項不符 | `recast-vs-sheet.txt`：blm.manafont 冷卻 100 對表定 120；arc.bloodletter、brd.rain_of_death 次數 1 對表定 2。另外 `LoadSheetActions`（`Program.cs:306-314`）只比對 castSeconds 與 gcdSeconds，不比對 cooldownSeconds 與 maxCharges；utility 缺 cooldownSeconds 時預設 10 s（`Kit.cs:397`） |
| 中斷退回 GCD | 規則有退 | play-1796683808 seq 17 被取消後 2.14 s 即開下一個 GCD，與原版一致 |

---

## 修正清單（依優先序）

1. **HP 條跟著命中走，而不是跟著規則結算走**（bridge_front.py 與 Program.cs）。
   - a. 主機為每次扣血的 `effect` 附上 instance 與 `hpAfter`，並把該目標在同一 tick 的 `hp` 標記為 `reason=effect`（Program.cs：在 `Translate` 的 damage／healed 分支帶出目標事件後 HP，Diff 的 `Show` 對這些目標不再單獨 Emit，或標上原因）。
   - b. 前端收到 `reason=effect` 的 HP 時不立即送出，改在「Effect 送出時間 + 命中延遲」才送：可以是 UpdateHpMpTp，或者（較貼近原版）送 EffectResult 0x3E2／EffectResultBasic 0x118，RelatedActionSequence 填該 Effect 的 global_seq。哪一種被 TC 用戶端接受，要先實測（見第 6 項）。
   - c. 同一目標的後續 HP 若比延遲中的值更新，就排在它後面，不能插隊。
   - d. 只延後 HP，不延後 MP：玩家的 UpdateHpMpTp 同時帶 HP 與 MP，而 intent 依賴 MP 先送到（`Program.cs:2835-2839`）。玩家這邊要拆開，或把延遲中的 HP 與即時的 MP 合併送出。
   - e. StatusEffectList 也帶 HP：同一 tick 的狀態列要沿用「尚未命中」的舊 HP，或者狀態列本身也延到命中後送出（原版的狀態本來就隨 EffectResult 到達）。
2. **死亡延後到命中之後**：`r_death`（`bridge_front.py:3050-3060`）的 HP 0 與 AC 6/14/2 排在致命 Effect 的命中延遲之後。主機的 Despawn 留場 3 s（`Program.cs:2324`）要從死亡實際送出時起算。
3. **命中延遲的來源**：先查本機，查不到才改編。依序：
   - (i) 目標技能（Fire 141、Blizzard 142、Fire III 152、Thunder 144、Stone 119、Fast Blade 9 等）的 ActionTimeline .tmb 命中事件幀，只解這幾個檔；
   - (ii) FFXIVClientStructs 的 ActionEffectHandler 欄位；
   - (iii) 實機截幀量測 Effect 到飄字出現的時間。
   查不到之前，前端先「用戶端詠唱結束 + 可設定的保守值」，並標為 implementation_choice，不得當作原版值。
4. **自動攻擊**：在 `r_effect` 為 `m.get('auto')` 加專門分支，不再走 `_seq0_effect`。查原版自動攻擊的呈現方式：Kawari、Sapphire 的自動攻擊是否用 ActionEffect action 7 加 seq 0，以及用戶端詠唱中如何處理。無法顯示時，HP 也一併延後，或併入下一個能顯示的 Effect，不能只降 HP。
5. **規則詠唱必須等於用戶端詠唱**：
   - 刪除或停用 Roguelike 的 `castTimeMultiplier` 被動對 client-timed 角色的作用（2026-12-08 取消 Roguelike）。
   - 在 `ConfirmIntent` 加自檢：規則詠唱 < 表定 × 速度 × 狀態 − 0.05 時記 `TIMELINE cast-shorter-than-client` 並以用戶端為準。
   - 把 `GcdFactor` 實際套進 `GcdTicks` 與 `CastDuration`，同時影響玩家與 AI 隊友，公式與 TC 一致：`(1000 − floor(130×(speed−sub)/div))/1000`；原版還有截斷到 10 ms 的步驟，需查證。
6. **實機自檢（擁有者或零輸入批次）**：
   - (a) 只送 Effect、不送 UpdateHpMpTp，看怪物 HP 條是否在飄字時下降；
   - (b) 送 EffectResultBasic 0x118 是否被接受並同步 HP；
   - (c) 每次修改後跑 `tools/timing_audit.py`。驗收門檻：「HP 送出 − Effect」的中位數 ≥ 命中延遲、0 次早於 Effect；死亡 − 致命 Effect ≥ 命中延遲；GCD、能力技、動作鎖違規維持 0。
7. **AI 隊友詠唱中不插能力技**：`BeginAbility` 對非 client-timed 角色，在 utility 分支之前加 `actor.Cast is not null → actor-busy`，`ProtectAgainstWarnings` 也同樣遵守。原版的 Surecast、Addle 不能在詠唱中使用。並加一個 Combat.Checks：隊友詠唱中送出的 utility 數 = 0。
8. **資料比對擴充**：`LoadSheetActions` 增加 cooldownSeconds 對 Recast100ms 與 maxCharges 的比對，修正上述 3 項（manafont 冷卻以本機 TC 表為準）。Manafont 若照規則的 100 s 提出，用戶端到 120 s 前會拒絕，造成拒絕與鎖定迴圈。BLM 等級的紀錄尚未量測，修正後需要以 BLM 批次驗證。
9. **紀錄**：加入 C 節列出的 `CLIENTCAST`、`HPSEND`、`ally-cast`、`auto` 行。

## 擁有者點擊檢查清單（實機觀看）

1. 黑魔：火炎詠唱條走完 → 角色出手 → 火球**飛到怪身上那一刻**，HP 條才下降、飄字才出現。不能在詠唱條剛滿時就扣。
2. 擊殺：最後一發命中、飄字出現**之後**怪物才倒地，不能在法術還在空中時就倒。
3. 劍術：先鋒劍按下後，揮劍**打中**才扣血。自動攻擊每次扣血都要看得到揮擊動作與飄字，不能 HP 莫名下降。
4. 詠唱條每次都完整跑完才出現效果；移動中斷後，詠唱條消失且不扣血。
5. 熱鍵列：圖示還在轉冷卻（灰色扇形）時，該技能不會被施放。即刻詠唱、昏亂、醒夢各自的冷卻轉完前不會再用。
6. 兩個 GCD 之間的間隔看起來與手動連按相同（約 2.5 s）。能力技插在兩個 GCD 之間時，不會把下一個 GCD 推遲超過半秒。
7. 怪打你：怪物攻擊動作打到你時，你的 HP 才下降。
8. 有隊友時：隊友詠唱中不會同時跳出能力技名稱；隊友的 GCD 間隔不短於 2.5 s。

## 本稽核的限制

- 用戶端詠唱長度是估計值（表定 × 規則係數），因為紀錄沒有用戶端詠唱結束時間。
- 「HP 條在畫面上何時移動」沒有截圖或影像佐證，只有封包時間。
- 隊友在現行版本沒有樣本。
- 社群的命中延遲數值沒有逐頁核對，也不適用 TC 每個技能。
- 沒有分析 E22 批次（e22-p*／e22-pl*）與 e23-pklnc20；工具可直接套用（`runs-analyzed.txt` 格式）。
