# 職業循環參考紀錄（依等級區間）

狀態：研究紀錄，2026-12-05 完成第一版。這份文件與 `data/jobs/rotations/<job>.json` 只記錄參考循環與出處，**沒有在本作規劃器或客戶端實際執行過**，也沒有人工遊玩驗證。引擎的對照見第 6 節，結果是依程式碼閱讀得出的差異，不是測試結果。

## 1. 範圍與做法

- 本機台服資料 `2026.11.05.0000.0000`（7.3 時代）的 Action／Trait／TraitTransient 表（經 `tools/job_audit/local_excel.py` 讀取）決定每個職業有哪些技能、解鎖等級、詠唱、冷卻與可讀的威力。技能名稱採台服表原文並附 Action 列號。來源之間的優先序：本機表決定技能與等級，指南只決定順序與優先度。
- 31 個戰鬥職業全部有紀錄：8 個既有職業（THM、BLM、ARC、BRD、CNJ、WHM、MRD、WAR），5 個基職（GLA、PGL、LNC、ACN、ROG），然後 PLD、MNK、DRG、NIN、SMN、SCH、DRK、AST、MCH、SAM、RDM、GNB、DNC、RPR、SGE、VPR、PCT，BLU 只有大綱。基職涵蓋 1–30 級，由基職轉出的職業涵蓋 30–100 級並以 `inheritsClass` 指向基職；沒有基職的職業（AST、MCH、DRK 從 30 級；SAM、RDM 50 級；DNC、GNB 60 級；RPR、SGE 70 級；VPR、PCT 80 級；起始等級來自台服 ClassJob 表或佐證來源，見各 JSON 的 `startLevel`／`bracketNote`）的低等級區間只供等級同步使用，標為 `startable:false` 或在 `bracketNote` 說明。
- 每個區間依套組實質改變處劃分（新 GCD、連擊步驟、DoT、量譜、範圍技、冷卻、改變優先度的特性）。每條規則是 `when`／`cond`（條件，詞彙見各檔 `conditionVocabulary`）→ `do`（行動，列號與台服名稱）→ `basis`（`sourced` 出處、`inferred` 由台服表威力算式推得、`recall` 無法在本次查證的一般遊戲知識）。

## 2. 涵蓋表

規則數是「區間內的規則實例」，同一條規則（例如職責技能）會在多個區間重複出現，所以大於獨特規則數。右側欄位以「條件文字＋行動」去重後的獨特規則數估計。

| 職業 | 類別 | 區間數 | 等級區間 | S／I／R 實例 | 獨特 S／I／R | JSON |
|---|---|---|---|---|---|---|
| THM 咒術士 | class | 7 | 1–3, 4–5, 6–11, 12–17, 18–19, 20–25, 26–30 | 43／46／0 | 12／15／0 | `data/jobs/rotations/thm.json` |
| BLM 黑魔道士 | job | 11 | 30–34, 35–39, 40–44, 45–49, 50–57, 58–59, 60–71, 72–79, 80–89, 90–99, 100–100 | 187／205／0 | 48／31／0 | `data/jobs/rotations/blm.json` |
| ARC 弓術士 | class | 5 | 1–5, 6–11, 12–17, 18–24, 25–30 | 44／10／0 | 14／3／0 | `data/jobs/rotations/arc.json` |
| BRD 吟遊詩人 | job | 13 | 30–39, 40–51, 52–63, 64–69, 70–71, 72–75, 76–79, 80–81, 82–89, 90–91, 92–95, 96–99, 100–100 | 478／15／0 | 68／3／0 | `data/jobs/rotations/brd.json` |
| CNJ 幻術士 | class | 4 | 1–3, 4–9, 10–17, 18–29 | 20／3／7 | 9／1／3 | `data/jobs/rotations/cnj.json` |
| WHM 白魔道士 | job | 10 | 30–34, 35–44, 45–51, 52–57, 58–65, 66–71, 72–79, 80–91, 92–95, 96–100 | 254／26／55 | 51／7／6 | `data/jobs/rotations/whm.json` |
| MRD 斧術士 | class | 6 | 1–3, 4–5, 6–9, 10–14, 15–25, 26–30 | 44／26／0 | 17／7／0 | `data/jobs/rotations/mrd.json` |
| WAR 戰士 | job | 15 | 30–34, 35–39, 40–49, 50–53, 54–59, 60–63, 64–69, 70–71, 72–79, 80–81, 82–89, 90–91, 92–95, 96–99, 100–100 | 581／59／12 | 60／6／2 | `data/jobs/rotations/war.json` |
| GLA 劍術士 | class | 6 | 1–3, 4–5, 6–9, 10–17, 18–25, 26–30 | 43／26／0 | 12／12／0 | `data/jobs/rotations/gla.json` |
| PGL 格鬥士 | class | 7 | 1–3, 4–5, 6–14, 15–17, 18–25, 26–29, 30–30 | 32／21／18 | 12／7／4 | `data/jobs/rotations/pgl.json` |
| LNC 槍術士 | class | 4 | 1–3, 4–17, 18–25, 26–30 | 15／3／5 | 11／3／5 | `data/jobs/rotations/lnc.json` |
| ACN 巴術士 | class | 6 | 1–5, 6–9, 10–14, 15–21, 22–25, 26–30 | 34／3／8 | 30／3／8 | `data/jobs/rotations/acn.json` |
| ROG 雙劍士 | class | 6 | 1–3, 4–7, 8–14, 15–17, 18–25, 26–30 | 20／1／24 | 11／1／12 | `data/jobs/rotations/rog.json` |
| PLD 騎士 | job | 14 | 30–34, 35–44, 45–53, 54–59, 60–63, 64–67, 68–71, 72–75, 76–79, 80–85, 86–89, 90–95, 96–99, 100–100 | 384／101／34 | 69／13／4 | `data/jobs/rotations/pld.json` |
| MNK 武僧 | job | 14 | 30–34, 35–39, 40–44, 45–49, 50–53, 54–59, 60–63, 64–67, 68–71, 72–79, 80–91, 92–95, 96–99, 100–100 | 217／59／109 | 43／11／9 | `data/jobs/rotations/mnk.json` |
| DRG 龍騎士 | job | 13 | 30–39, 40–49, 50–55, 56–59, 60–63, 64–69, 70–75, 76–79, 80–85, 86–89, 90–95, 96–99, 100–100 | 191／8／2 | 110／7／2 | `data/jobs/rotations/drg.json` |
| NIN 忍者 | job | 16 | 30–34, 35–39, 40–44, 45–49, 50–53, 54–61, 62–65, 66–71, 72–75, 76–79, 80–81, 82–89, 90–91, 92–95, 96–99, 100–100 | 158／140／193 | 53／36／21 | `data/jobs/rotations/nin.json` |
| SMN 召喚士 | job | 12 | 30–39, 40–49, 50–57, 58–65, 66–69, 70–73, 74–79, 80–85, 86–89, 90–95, 96–99, 100–100 | 129／2／9 | 103／2／8 | `data/jobs/rotations/smn.json` |
| SCH 學者 | job | 13 | 1–17, 18–29, 30–37, 38–44, 45–53, 54–61, 62–69, 70–73, 74–79, 80–84, 85–91, 92–99, 100–100 | 143／15／22 | 98／5／22 | `data/jobs/rotations/sch.json` |
| DRK 暗黑騎士 | job | 13 | 1–29, 30–34, 35–39, 40–49, 50–55, 56–61, 62–67, 68–73, 74–79, 80–89, 90–95, 96–99, 100–100 | 259／36／100 | 97／9／10 | `data/jobs/rotations/drk.json` |
| AST 占星術師 | job | 9 | 30–39, 40–49, 50–57, 58–63, 64–71, 72–79, 80–89, 90–99, 100–100 | 124／88／19 | 80／55／5 | `data/jobs/rotations/ast.json` |
| MCH 機工士 | job | 10 | 30–34, 35–39, 40–49, 50–57, 58–65, 66–75, 76–79, 80–89, 90–99, 100–100 | 167／12／30 | 109／6／3 | `data/jobs/rotations/mch.json` |
| SAM 武士 | job | 9 | 1–17, 18–29, 30–49, 50–59, 60–73, 74–79, 80–89, 90–99, 100–100 | 148／79／9 | 55／46／9 | `data/jobs/rotations/sam.json` |
| RDM 赤魔道士 | job | 8 | 1–17, 18–34, 35–49, 50–59, 60–67, 68–79, 80–89, 90–100 | 158／60／16 | 77／32／6 | `data/jobs/rotations/rdm.json` |
| GNB 絕槍戰士 | job | 18 | 1–9, 10–25, 26–29, 30–39, 40–49, 50–53, 54–59, 60–61, 62–69, 70–71, 72–75, 76–79, 80–87, 88–89, 90–93, 94–95, 96–99, 100–100 | 324／83／133 | 87／13／11 | `data/jobs/rotations/gnb.json` |
| DNC 舞者 | job | 8 | 1–29, 30–59, 60–69, 70–75, 76–85, 86–91, 92–99, 100–100 | 150／38／24 | 87／10／3 | `data/jobs/rotations/dnc.json` |
| RPR 奪魂者 | job | 8 | 1–14, 15–29, 30–49, 50–69, 70–79, 80–87, 88–99, 100–100 | 152／27／9 | 53／13／6 | `data/jobs/rotations/rpr.json` |
| SGE 賢者 | job | 7 | 1–9, 10–29, 30–44, 45–65, 66–79, 80–89, 90–100 | 151／56／29 | 52／21／8 | `data/jobs/rotations/sge.json` |
| VPR 毒蛇劍士 | job | 10 | 1–29, 30–54, 55–64, 65–74, 75–81, 82–85, 86–89, 90–95, 96–99, 100–100 | 267／98／0 | 54／11／0 | `data/jobs/rotations/vpr.json` |
| PCT 繪靈法師 | job | 11 | 1–14, 15–29, 30–49, 50–59, 60–69, 70–79, 80–89, 90–91, 92–95, 96–99, 100–100 | 284／78／0 | 46／10／0 | `data/jobs/rotations/pct.json` |
| BLU 青魔道士 | job | 6 | 1–9, 10–19, 20–29, 30–39, 40–49, 50–80 | 0／60／0 | 0／11／0 | `data/jobs/rotations/blu.json` |
| 合計 | | 299 | | 5201／1484／867（69%／20%／11%） | 1628／410／167（74%／19%／8%） | |

**較嚴格的數字：** 只看 Lv90 以下區間（規則實例 5224），標為 sourced 的有 3415 筆（65%），其中引用逐等級升級指南（名稱或網址含 leveling／level、ffxivguild 或 Lv≤90 頁面，不含官方頁面；啟發式判定）的有 2549 筆（49%）。其餘 sourced 規則只引用 Lv100／基礎指南或官方頁面。升級指南多半只有「1–29」「30–50」這類寬區間的一段文字，不是逐等級循環。所以不要把 69% 當成逐等級的出處覆蓋率。

**怎麼讀「sourced」比例：** 這個比例偏樂觀。多位撰寫者把 Lv100 或 7.4 基礎指南的陳述（例如「某技能放進冷卻就用」「誤差內不要溢出」）套用到低等級區間，視為「等價陳述」而標為 sourced（WHM、DRG、SMN、BRD 特別明顯；各檔 `patchNotes` 有說明）。嚴格的「該等級頁面逐段記載」比例明顯較低，尤其 Lv1–50。HP 百分比門檻與治療時機幾乎都是可調預設值，已標為 `recall` 或 `inferred`，沒有出處。

## 3. 出處與限制

- 本次查證共記錄 221 個不同網址（含本機表）。讀取成功 141 個，失敗或不可用 80 個。成功的主機：thebalanceffxiv.com 50, ffxiv.consolegameswiki.com 20, na.finalfantasyxiv.com 18, ffxiv.com.tw 17, local 15, game8.jp 8, ffxivguild.com 7, aeloria-codex.github.io 6。失敗的主機：icy-veins.com 23, ff14.huijiwiki.com 17, thebalanceffxiv.com 13, game8.jp 10, ffxiv.com.tw 4, na.finalfantasyxiv.com 4, local 3, bilibili.com 2, ffxiv.gamerescape.com 1, ffxiv.consolegameswiki.com 1, ffxivguild.com 1, gameranbu.jp 1。
- **台服官方職業指南（ffxiv.com.tw）全部沒有循環或起手資料**，只有技能與量譜說明，等級為 Lv100 套組。本作先前引用它作循環依據並不成立，它只能用於機制確認。
- **國際服官方職業指南（na.finalfantasyxiv.com/jobguide）** 同樣只列技能與量譜（7.5 時代），可用於機制與 Lv100 數值，沒有循環。
- **The Balance（thebalanceffxiv.com）** 是唯一覆蓋多數職業、並有等級區間章節的來源（升級指南 7.3–7.55、基礎指南 7.05–7.55，各檔記錄版本與更新日）。起手圖多為圖片，文字不可讀，所以起手順序大多缺漏或標為推論。
- **灰機 Wiki（ff14.huijiwiki.com）** 對所有嘗試的頁面都回應 HTTP 403，沒有任何規則以它為出處。Icy Veins 同樣全部 403。Bilibili 文章出現驗證頁。因此沒有中文來源或第二個獨立的等級區間來源可交叉比對，這是整份紀錄最大的缺口。
- Game8（日文）、Console Games Wiki、ffxivguild（暗影之逆焰時代，只用於仍相容的低等級段）、aeloria-codex 為輔助來源；已過時機制（舊斗氣、舊雷電冷卻等）只用於比較，沒有用來訂規則。
- **版本落差：** 本機表為 7.3 時代，Balance 指南為 7.3–7.55，國際服官方為 7.5。已知差異記在各檔 `patchNotes`，原則是以本機表為準（例如 BLM 雷雲在台服 tooltip 為永久，Balance 7.4 頁寫 30 秒）。
- 傳聞或搜尋摘要沒有被當作來源。tooltip 的等級條件段落（SeString 條件）被攤平，只有基底數值可靠；多數撰寫者改用 `ActionTransient` 逐等級解碼，無法解出的威力標為未解。
- 衍生／替換技能（ClassJob 為 0 的 Action 列，例如悖論 25797、PLD 信念之劍鏈、NIN 各忍術結果）不在準備好的 `jobdata`，由各撰寫者讀 Action 表補列，記於各 JSON 的 `idAllowlist`。

## 4. 條件詞彙與 JSON 形狀

每個檔含 `schemaVersion, job, jobId, names, kind, inheritsClass, clientVersion, dataBasis, patchNotes, sources[], conditionVocabulary[], brackets[], openQuestions[]`。每個區間含 `id, levelMin, levelMax, kitChange, newActions, singleTarget[], aoe[]（及 aoeMeta.threshold／thresholdArithmetic）, opener, burst[], resource[], upkeep[], movement[], defensiveUtility[]`，坦克與補師另有 `roleDuties`。規則形狀見 `work/job_rotations/SCHEMA.md`。各撰寫者擴充的條件形式（`not`／`!` 否定、`level<N`、`target.ttk>=Ns`、`gauge:<名稱>`、`cooldown.remaining`、`party.lowest.hp.pct` 等）與引擎目前的策略條件（`StrategyRunner.cs:72-139`）**尚未對齊**：引擎有 `status.self|target[.remaining]`、`gauge`、`charges`、`can_use`、`enemies.near.target|self`、`target.ttk` 等，沒有 `positional.*`、`mudra.*`、`stealth.*`、`ley_circle.*`、`opener.reference_only`，名稱與引數形式也不完全一致，轉成資料策略前需要一次對映。

## 5. 重要發現摘要

1. 台服官方職業指南沒有循環或起手，本作文件引用它的地方（例如 `docs/auto-combat-v31.md` 各節）只能支持技能機制與 Lv100 套組。8 份現有策略檔都是舊規劃器順序的轉換（`status: legacy`），沒有任何一份由參考循環建立。
2. 低等級的循環與 Lv100 差異很大：例如 BLM 在 Lv35–59 沒有超火焰（Fire IV）、絕望與耀星，循環是 大火焰（Fire III）→ 火焰（Fire I）→ 大暴雪（Blizzard III）／暴雪，Lv60 起才有超火焰連打；其他職業的低等級優先表同樣和 Lv100 不同。這些差異都按區間記在 JSON。
3. 規則多數依 The Balance 的 7.3–7.55 版本。與台服 7.3 表不同之處（例如 MNK 範圍技威力（台服 120／140／150，Balance 110／120／130）、DRK 暗血 II 等級（台服 Lv66，Balance Lv62）、GNB 烈牙無充能且彈藥上限、BRD 絕峰箭與爆破箭威力、SGE 靈橡清汁回魔、BLM 雷雲持續時間）已逐項記錄，以台服表為準。
4. 範圍技臨界敵數：多數職業指南給 3，威力算式有時給 2（ARC 連珠箭 2、MRD 超壓斧 Lv10–25 為 2、Lv26 起 3）；兩者不一致時兩個數字都留在 `aoeMeta` 與備註。

## 6. 與目前規劃器的差異（8 個既有職業）

**讀法。** 這裡是「與參考循環不同之處」，不是對錯判定。每一條標一個類別：**[已記錄調整]** 專案文件已把這個做法記為設計（附文件位置，仍與參考不同）；**[未記錄差異]** 查不到文件說明；**[未實作]** 參考用到的技能在引擎尚不存在（依 `data/jobs/curated/<job>.json` 的 disposition 與 `<job>.kit.json`，逐區間清單見 `work/job_rotations/gap.json`，該檔以基底技能名稱標示替換技能，例如 25784 顯示為絕峰箭）。比較對象是 2026-12-05 所見的 `src/Reimagined.Combat/Planning.cs`、`StrategyRunner.cs`、`Healing.cs`、`AdditionalEffects.cs`、`data/jobs/strategies/*.json`。**這些檔案在本研究進行期間被另一位工作者改動**（規劃器由內嵌流程改成資料驅動策略步驟；新增 `Kit.cs`、`StrategyRunner.cs`、`data/jobs/curated`、`data/jobs/generated`），行號可能再位移；`docs/jobs.md` 目前沒有策略差異報告（策略檔的 `note` 提到它，但尚不存在）。未執行規劃器，以下是閱讀程式後的差異，沒有用模擬驗證。

**2026-12-06 更新（取代 6.1–6.3 中與 THM／BLM 相關的舊敘述）。** 依 `docs/auto-rotation-design.md` 計畫步驟 2、4、5、6，THM／BLM 已改走 `src/Reimagined.Combat/ElementalRotation.cs`（由 `thm.kit.json`／`blm.kit.json` 的 `"autoRotation"` 開啟；其他職業仍是舊規劃器，舊 golden 逐位元相同）。變動：
- 火苗在星極火內直接施放（不再只限移動）；耀星在星極魂滿時施放，不受 `burstAllowed` 閘門；魔泉／詳述／通曉改依資源條件，只有 `manual` 政策保留給玩家；黑魔紋仍受爆發閘門，另需靜止 2.5 秒、存活時間 ≥ 20 秒、腳下無預警。
- 雷電續期：剩餘 ≤ 3 秒（目錄 `refreshOnlyWhenRemainingBelow`），移動中 6 秒，存活時間 > 9 秒才施放，最多 3 個 DoT 目標。存活時間估算移到 `TimeToKill.cs`（8 秒滾動視窗；首領預設 999，一擊可殺的雜兵 0），取代 `StrategyRunner.cs` 的舊 `TimeToKill`。
- 醒夢：擁有大暴雪（Lv35）後不再使用；Lv35 以下在非星極火、MP < 75% 時使用。
- oGCD 由 `CanWeave` 放進 GCD 之間（自動決策預設 0.6 秒動畫鎖、0.1 秒安全邊際）；`StrategyRunner.PlanWeave` 也套用到其他有 `Weave` 步驟的策略檔（6.1「oGCD 時機」中「8 份策略都沒有」已過時，現有多份策略檔含 weave 步驟）。
- 星靈移位（雷脈游移建構）：施放後等動畫鎖結束才接雷電，不再同一 tick。
- 證據：`tests/Reimagined.JobSim/rotation-golden.txt`、`evidence/jobs/rotation-golden-thm-blm.txt`（工程檢查，未經用戶端或真人試玩）。

**2026-12-06 第二次更新（取代 6.1–6.3 中與 CNJ／WHM／MRD／WAR／ARC 相關的舊敘述，GLA／PLD 同樣適用）。** 依計畫步驟 8、9 與步驟 11 的大綱，CNJ／WHM（`healer-v1`）、MRD／WAR／GLA／PLD（`tank-v1`）、ARC（`outline-v1`，大綱品質）改走 `src/Reimagined.Combat/RoleRotation.cs`，由各自 `curated/<job>.kit.json` 的 `"autoRotation"` 開啟，門檻值與來源都寫在該區塊。這些職業的資料策略步驟不再執行，BRD 仍是舊規劃器。逐項內容見 `docs/auto-rotation-design.md` 4.2。6.1 列的「[未實作] 挑釁、插言、下踢」現已由角色循環使用；「DoT 沒有存活時間判斷」對已遷移職業不再成立（10 秒門檻、最多 2 個目標、剩 3 秒內續期）。PGL、LNC、ROG、ACN 與 7.x 起始職業在可玩目錄中沒有條目，無法給循環。證據：`tests/Reimagined.JobSim/roles-golden.txt`、`evidence/jobs/rotation-golden-roles.txt`（工程檢查，未經用戶端或真人試玩）。

### 6.1 共通

- **[未記錄差異] 沒有逐職業或逐等級的策略。** 8 份 `data/jobs/strategies/{thm,blm,arc,brd,cnj,whm,mrd,war}.json` 都是同一份單一區間、`status: legacy`、步驟為通用選擇器（`strategies/arc.json:6-46`；`note` 欄明說規則不套用 `data/jobs/rotations`）。`StrategyRunner.cs:12-18` 依 `PermanentLevel` 選區間，沒有符合時用 `DefaultStrategy`。所以下列差異都落在通用選擇器 `Planning.cs:119-185` 與 `PlanPriority`（`Planning.cs:188-348`）。
- **[已記錄調整] 爆發閘門。** `Planning.cs:194-195`：只有首領、目標 5 公尺內至少 3 隻、或通曉已滿時才 `burstAllowed`（`contextual` 被正規化成 `situational`，`CombatWorld.cs:323`）。`docs/auto-combat-v31.md`「Casting and resource rules」記載 `manual`／`cooldown`／`situational` 三種爆發政策，`situational` 看首領、群體與資源溢出。參考循環對猛者強擊、魔泉、黑魔紋、戰歌、狂暴等是「放冷卻就用，只要目標存活時間夠長」；引擎已有 `TimeToKill`（`StrategyRunner.cs:143-153`），舊流程不使用。
- **[未記錄差異] DoT 續期對象。** `Planning.cs:275-276` 對每個沒有自己 DoT 或剩餘不足 3 秒（`Tick+180`）的可攻擊敵人補 DoT，沒有存活時間判斷；參考（ARC／CNJ／WHM／THM／BLM）是 2.5–3 秒續期並且只對會存活足夠久的目標施放。雷系「剩餘 3 秒內更新」本身有記載（`auto-combat-v31.md`「雷系的目標選擇」）。
- **[已記錄調整] 職責技能。** `docs/auto-combat-v31.md`「法系職能與首領預警」記載昏亂／沈穩詠唱依預警兩秒窗口使用，實作在 `AdditionalEffects.cs:113-133`。醒夢、即刻詠唱與三連詠唱的用法見下列各職業。**[未實作]** 內丹、速行、傷頭／下踢／插言、挑釁、雪仇等（`curated/{arc,mrd}.json`）。
- **[未記錄差異] oGCD 時機。** 舊流程在 GCD 決策點用 `Utility(...)`（`Planning.cs:197-218`）觸發能力；`PlanWeave`（`StrategyRunner.cs:62-70`）只對有 `Weave` 步驟的策略生效，8 份策略都沒有。參考把 oGCD 放在 GCD 之間的窗口。是否造成動畫鎖衝突沒有驗證。

### 6.2 THM（參考 THM.b1–b7）

- **[已記錄調整] 不使用星靈移位（149，Lv4）。** 參考以它在魔力用盡時轉冰、魔力滿時轉火。專案規則「相反元素轉換免費」（`auto-combat-v31.md`「Casting and resource rules」），且「30 級雷脈游移」一節明說：能用火系魔法進入星極火時由該魔法轉換，缺少火系魔法時才用星靈移位取雲砧。規劃器 `Planning.cs:259-263` 即此規則（僅 `thunder` 建構），其餘走 `Planning.cs:326-342`。
- **[已記錄調整] 醒夢（Lv14）。** 參考不把它放進循環（THM／BLM 檔備註）；`auto-combat-v31.md` 職責段記載規劃器在星極火外低魔力時使用，實作 `Planning.cs:202`（MP 低於 80% 時）。記載與參考不同。
- Lv6+ 雷電、Lv12/18 中暴雪／中火焰的 3 隻門檻、Lv26 中雷電：與規劃器一致（`Planning.cs:192, 271-293`）。建構帶 `control` 標籤的門檻為 2 是**[已記錄調整]**（`auto-combat-v31.md`「The planner uses…」，冰系／控制建構為 2）。
- 移動：參考順序為 雷電 → 即刻詠唱 → 崩潰；規劃器先準備即刻詠唱（`Planning.cs:204-208`），沒有即刻且沒有收尾技時才用 `useWhileMoving` 的崩潰（`Planning.cs:296-299`）。移動選招有記載（`auto-combat-v31.md`「AUTO 移動時的瞬發選招」），順序與參考不同。

### 6.3 BLM（參考 BLM.b1–b11）

`data/jobs/curated/blm.kit.json` 與 `blm.json` 顯示參考循環使用的 33 個技能全部已實作，所以差異只在條件與順序。

- **[未記錄差異] 火苗（Firestarter）在星極火內。** 參考（BLM.b5／b7 起，sourced）在星極火內有火苗時直接施放免費的大火焰（152）。規劃器只在移動中（`Planning.cs:294-295`，已記載於「AUTO 移動時的瞬發選招」）或沒有星極火要進入時（`Planning.cs:335-337`）使用；停在星極火內不移動時火苗不會被消耗，直到失效。
- **[未記錄差異] 耀星（Lv100）。** 參考（BLM.b11，sourced）星極魂滿六階就施放。規劃器 `Planning.cs:301-304` 把耀星放在 `burstAllowed` 內，對單隻普通敵人不會施放，離開星極火後星極魂流失（`blm.astral_soul` `lostWhenLeavingAstralFire`）。文件只記載耀星的資源消耗，沒有記載這個閘門。
- **[未記錄差異] 三連詠唱與黑魔紋。** 參考以充能與黑魔紋時段主動使用；規劃器只在需要移動施法時用三連詠唱（`Planning.cs:204-208`，已記載），黑魔紋僅在 `burstAllowed` 且腳下無預警時放（`Planning.cs:305-308`）。魔泉／詳述使用條件已記載（「施法職責…Manafont/Amplifier under burst/resource conditions」）。
- **[已記錄調整] 醒夢。** 參考明確不用，規劃器 `Planning.cs:202` 於冰相 MP 低於 80% 時施放（職責段記載）。
- **[已記錄調整] 通曉。** 規劃器 `Planning.cs:253-255` 在移動、滿層或建構帶 `polyglot` 標籤時才施放，沒有黑魔紋時段關聯（參考在滿層或黑魔紋時段內施放）。穢濁與異言選擇（單體異言 890、兩隻以上穢濁）與參考一致（`Planning.cs:251-252`，「通曉消耗技與範圍傷害」）。
- **收尾技。** 絕望（Lv72）在下一發火系魔法會讓 MP 低於 800 時施放（`Planning.cs:248-250`），與參考「MP 不足下一發超火焰時絕望」同義；已記載於「星極火收尾」。
- **AoE 臨界值。** 規劃器固定 3（`Planning.cs:192`，控制建構 2，**[已記錄調整]**）；參考 3，且 Lv60–99 的 2 隻特例（超暴雪、冰寒）未建模。
- 悖論、雷電、靈極魂（脫戰）：`Planning.cs:256`、`271-293`、`93-96` 與參考相符；雷電沒有參考的存活時間門檻（15／21／27 秒是 BLM 檔的推論值）。
- 未檢查：Lv30–59 的火焰迴圈與 Lv60–71 超火焰連打數是否與參考一致，因為取決於本作調整過的魔力與星極火成本（`auto-combat-v31.md`）。

### 6.4 ARC（參考 ARC.b1–b5）

- **[未記錄差異] 順序。** 參考（Lv6+）毒咬箭到期優先，其次直線射擊（鷹眼），最後強力射擊。規劃器 `Planning.cs:257`（鷹眼）早於 `Planning.cs:271-293`（DoT），有鷹眼時 DoT 最多晚一個 GCD。影響小。
- **[未記錄差異] DoT 續期。** 參考 2.5 秒內且目標會存活足夠久；規劃器 3 秒、不判斷存活時間（共通差異）。
- **[未實作] 範圍技。** 參考 Lv18 連珠箭（106）與 Lv25 廣域群射（36974）在 2 隻以上時使用（算式 220 > 160／200）。兩者尚未實作，規劃器的 `area-sweep`（`Planning.cs:167-178`）只處理以施放者為中心的範圍技，所以 ARC 沒有 AoE。
- **[已記錄調整] 猛者強擊。** 參考冷卻好且目標存活 20 秒以上就用；規劃器受爆發閘門限制（`Planning.cs:218`）。
- 失血箭（Lv12）：`Planning.cs:133-138` 每次有充能就用，與參考「不要溢出」同義；強力射擊、直線射擊相符。**[未實作]** 內丹、速行、傷頭。

### 6.5 BRD（參考 BRD.b1–b13，Lv30–100）

專案 BRD 套組是 ARC 套組加賢者的敘事謠（114）與光陰神的禮讚凱歌（3561）。參考區間使用的 15–30 個技能中，每個區間有 8–27 個**[未實作]**（`work/job_rotations/gap.json`）。
- **[未實作] 風蝕箭（113，Lv30）、烈毒咬箭／狂風蝕箭（Lv64）、伶牙俐齒（3560，Lv56）。** 參考維持兩個 DoT 並以伶牙俐齒同時續期；專案只有毒咬箭。
- **[未實作] 戰歌循環。** 參考 Lv40 軍神的讚美歌、Lv52 放浪神的小步舞曲、三首輪替並以詩心產出完美音調；規劃器 `Planning.cs:127-131` 只選第一個有 `songDamageMultiplier` 的技能，且只有賢者的敘事謠。
- **[未實作]** 死亡箭雨、九天連箭、紛亂箭、戰鬥之聲、輝煌箭、影噬箭、爆裂射擊、絕峰箭／爆破箭、光明神的最終樂章、碎心箭、共鳴箭、返場餘音：對應規則沒有引擎對映。
- **[已記錄調整] 凱歌：** 參考視為情境技，規劃器 `cleanse` 選擇器（`Planning.cs:104-116`）在隊友有可解除狀態時施放（`auto-combat-v31.md`「吟遊詩人的弱化解除」）。

### 6.6 CNJ（參考 CNJ.c1–c4）

- **[未實作]** 醫治（124，Lv10）、復活（125，Lv12）、醒夢（7562，Lv14）、復原（7568）、沉靜（16560）、即刻詠唱（7561）、中巨岩（127，Lv18）。參考的復活規則（隊友倒地時即刻詠唱＋復活）沒有引擎對映；`RuleTarget` 有 `ally-dead`（`StrategyRunner.cs:52`），舊策略沒有使用。
- **[已記錄調整] 治療判斷。** 規劃器以前瞻預測決定是否與何時治療（`Healing.cs:102-148`；門檻 `build.HealBelowHealthFraction` 0.65，`Healing.cs:117`；排序 `Healing.cs:138-143`），`docs/progress.md:137` 記載自動治療者預測預警、中毒與傷害場。參考是 HP 門檻與優先序（HP 數字無出處，標為可調預設），做法不同。
- DoT 先於填充（`Planning.cs:271` 之後才到填充）與參考相符；差異在 DoT 對每個目標施放（共通差異，**[未記錄差異]**）。

### 6.7 WHM（參考 WHM.w1–w10，Lv30–100）

專案 WHM 為 CNJ 套組加神速詠唱（136）與 中療傷（whm.cure2）。參考區間用到的 12–42 個技能中有 7–37 個**[未實作]**：神聖（139）、中勁風（132）、大／超巨岩（3568／7431）、再生（137）、大療傷（131）、天賜祝福（140）、法令（3571）、安慰之心（16531）、苦難之心（16535）、無中生有（7430）、營救（7571）、庇護所（3569）、神祝禱（7432）、天輝（16532）、閃耀（16533）、閃灼（25859）、閃颯（37009）等（完整清單 `gap.json`）。
- 因此參考的 oGCD 治療、百合量譜、群體治療與傷害填充升級在引擎都沒有對映。
- **[未記錄差異] 神速詠唱。** 規劃器透過 `haste-on-boss`（`Planning.cs:139-145`）只在首領戰且不是手動爆發時施放；參考是兩分鐘冷卻就用於需要大量 GCD 的階段。
- 治療判斷同 CNJ（**[已記錄調整]**，前瞻預測 vs HP 門檻）。

### 6.8 MRD（參考 MRD.b1–b6）

- **[已記錄調整] AoE 門檻。** 參考超壓斧臨界值：Lv10–25 為 2，Lv26–30 為 3（威力算式）。`auto-combat-v31.md`「坦克帶怪與收隊」記載已習得超壓斧時身周至少兩隻可命中才揮斧；規劃器 `Planning.cs:167-178` 在所有等級以 2 隻為門檻，且排在連擊之前，所以 Lv26–30 恰好 2 隻時與參考相反。
- **[未實作]** 狂暴（38，Lv6）、戰慄（40，Lv26）、下踢、插言、挑釁（7533）、雪仇（7535）。參考的仇恨規則（非坦克被鎖定時挑釁）沒有對映；規劃器以目標選擇找回外溢敵人（`Planning.cs:13-23`）與飛斧拉怪（`Planning.cs:398` 起的 `TankPullMovement`），做法不同，**[已記錄調整]**（`auto-combat-v31.md`「坦克帶怪與收隊」）。
- 連擊 重劈 → 凶殘裂 → 暴風斬（Lv26）由 `Planning.cs:344-347` 處理，與參考一致；Lv15 起離開近戰範圍用飛斧與參考一致。生命低於一半時先暴風斬回血也有記載（`Planning.cs:160-166`）。
- **[未記錄差異] 鐵壁。** 規劃器只有在預警範圍內才施放（`Planning.cs:146-152`）；參考視坦克重擊與大量拉怪（推論，沒有來源數字）。

### 6.9 WAR（參考 WAR.b1–b15，Lv30–100）

專案 WAR 套組：重劈、凶殘裂、暴風斬（war.storm_path）、超壓斧、飛斧、守護、鐵壁。參考區間用到的 14–34 個技能中有 7–27 個**[未實作]**。
- **[未實作] 最大缺口：** 暴風碎（45，Lv50）與戰場風暴維持；原初之魂／裂石飛環／地毀人亡的量譜規則（Lv35 起，量譜 ≥50 且狂暴期間消耗、避免溢出）；戰嚎 2 層充能；狂暴、原初的解放、動亂、猛攻、群山隆起、蠻荒崩裂；秘銀暴風與鋼鐵旋風。
- **[已記錄調整] AoE 臨界值。** 參考 3 隻（Lv30–39、50–53 等）至 2 隻（Lv40–49），規劃器固定 2（見 MRD）。
- **仇恨與減傷。** 守護姿態預設開啟（`marauder-starter.json` scope 敘述，已記載）；**[未實作]** 挑釁、退避、復仇、死鬥、原初的直覺；**[未記錄差異]** 規劃器只有鐵壁（`Planning.cs:146-152`）與血量低時的屏障（`Planning.cs:153-159`）。
- 連擊 重劈 → 凶殘裂 → 暴風斬 與參考 WAR.b1 一致。

### 6.10 未能判斷的項目

- 規劃器沒有被執行，上列「與參考一致」是從條件閱讀得到的判斷，不是行為驗證。
- 專案資料對各參考技能的威力、魔力與冷卻調整（例如 `blackmage-v31.json` 的 `gameplay`）與台服表不同，尚未逐項核對。

### 6.11 起始職業（2026-12-06 新增，outline 品質）

PGL/MNK、LNC/DRG、ROG/NIN、ACN/SMN（模型 `outline-v1`）與 SCH（`healer-v1`）已有自動施放區塊，涵蓋 Lv1–50。數值全部取自 `data/jobs/generated`（台服 2026.11.05 表），目錄由 `work/engine_jobs/make_starters.py` 產生。這是 outline 層級，沒有在用戶端或真人試玩驗證。

- PGL/MNK：三形態循環（連擊→盜龍身形→雙掌打／正拳→猛虎身形→破碎拳／崩拳→魔猿身形），形態以單一自身狀態 `monk_form` 表示；三目標以上改走範圍形態鏈。
- LNC/DRG：精準刺→（龍槍不在或剩 10 秒內用開膛槍，否則貫通刺）→（櫻花怒放含 DoT｜直刺）；貫穿尖處理射程外，猛槍與 oGCD 攻擊進爆發織入，三目標以上用死天槍。
- ROG/NIN：雙刃旋→絕風→旋風刃，三目標以上血雨飛花，奪取與斷絕為 oGCD。
- ACN/SMN：毀滅（Lv30 起中毀滅）、三目標以上迸裂，吸取能量→潰爛爆發走 `aetherflow` 量譜。
- SCH：沿用 CNJ/WHM 治療區塊，加毒化 DoT、毀滅填充與破陣法。
- 未做：寵物（卡邦庫爾、小仙女、埃吉）、忍術、查克拉、完美平衡、站位加成（引擎在連擊中以 `comboPotency` 為準，忽略站位）、功力疊層交替。缺口清單見 `docs/auto-rotation-design.md`。

## 7. 未解問題（摘要）

- 來源缺口：灰機 Wiki 與 Icy Veins 全數 403，沒有中文或第二來源；多數起手圖為圖片，起手順序大多未取得。
- 逐等級威力：許多 tooltip 的威力被截斷或為等級條件，這些規則的算術改用可解出的數值，其餘標為未解（尤其 BRD Lv80–93 絕峰箭、MCH 85 以前熱彈、WHM 85 以前治療量、NIN 低等級連擊）。
- 狀態列號：各撰寫者沒有核對 `status_names.json` 的列號偏移，多數規則以台服狀態名稱引用，`status` 列號未解（BLM 檔用了 雲砧 3870、火苗 165、悖論水晶 3223、黑魔紋 737、三連詠唱 1211）。
- 設計問題：等級同步時 SCH 使用 SCH 自己的 Lv1–29 列（毀滅 17869、毒化 17864）還是 ACN 列（毀滅 163、醫術 16230）；台服表在 ACN 與 SCH 同名技能用不同列號。
- 治療與減傷的 HP 門檻、坦克減傷順序、挑釁／退避時機：沒有出處，均為可調預設。
- BLU：台服表沒有任何藍魔法的等級或階段（全為 ClassLevel 1、UnlockLink 102–224/461），區間依特性倍率與職責技能等級劃分，法術組選擇沒有出處；只是大綱。
- 狀態列號可從 `data/jobs/generated/<job>/statuses.json`（另一位工作者的產物，本研究未使用）取得，之後轉成資料策略時要核對。
- 其他每個職業的 `openQuestions` 保存在各 JSON。

## 8. 各職業區間大綱（由 JSON 產生）

每個區間列出：套組改變處、單體優先序（依序，標籤 S 出處／I 推論／R 回憶）、範圍技臨界值與規則、DoT／增益維持、爆發。完整規則（含移動、職責、條件、算式、出處編號）在 JSON。長篇說明片段在 `work/job_rotations/fragments/<JOB>.md`（暫存，不屬於正式文件）。

### THM 咒術士（class，7 個區間）

**THM.b1：Lv1–3** Start of class. Lv1: only 暴雪 (142, 180, 靈極冰). Lv2: 火焰 (141, 180, 星極火). One stack only (極性精通 Lv1): AF = fire +40%, fire costs x2, no MP regen; UI = ice hit +2500 MP, fire -10%. No Transpose until Lv4: switching element costs a GCD because the opposite spell on…
- 單體：
   1. [I] Lv2+, AF and MP for another Fire → 火焰(141)
   2. [I] in AF and MP < 1600 (Blizzard clears AF; a second Blizzard enters UI) → 暴雪(142)
   3. [I] Lv2+, MP full, not in AF (a Fire from UI only clears UI, the next enters AF) → 火焰(141)
   4. [I] MP not full → 暴雪(142)
   5. [I] fallback (Lv1) → 暴雪(142)

**THM.b2：Lv4–5** 星靈移位 (149, Lv4, instant, 5s recast) swaps AF<->UI at stack 1 with no GCD, removing the wasted clearing cast.
- 單體：
   1. [S] in AF and MP for another Fire → 火焰(141)
   2. [S] in AF and MP spent → 星靈移位(149)
   3. [S] in UI and MP full → 星靈移位(149)
   4. [I] no aspect and MP full (pull) → 火焰(141)
   5. [S] UI or none, MP not full → 暴雪(142)
   6. [I] fallback → 暴雪(142)

**THM.b3：Lv6–11** 雷電 (144, Lv6): instant, 0 MP, potency 100 + DoT 45 per 3s tick for 24s. Needs 雲砧 (Thunderhead): granted on entering AF/UI from none and on every AF<->UI swap (Transpose). 昏亂 Lv8, 催眠 Lv10 (role actions).
- 單體：
   1. [S] in AF and MP for another Fire → 火焰(141)
   2. [S] in AF and MP spent → 星靈移位(149)
   3. [S] in UI and MP full → 星靈移位(149)
   4. [I] no aspect and MP full (pull) → 火焰(141)
   5. [S] UI or none, MP not full → 暴雪(142)
   6. [I] fallback → 暴雪(142)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)

**THM.b4：Lv12–17** 中暴雪 (25793, Lv12): AoE ice 80 per target, 3.0s, 800 MP. 醒夢 (7562, Lv14, role, 60s). 崩潰 (156, Lv15, quest-gated): instant 100 unaspected, 800 MP, 20% double.
- 單體：
   1. [S] in AF and MP for another Fire → 火焰(141)
   2. [S] in AF and MP spent → 星靈移位(149)
   3. [S] in UI and MP full → 星靈移位(149)
   4. [I] no aspect and MP full (pull) → 火焰(141)
   5. [S] UI or none, MP not full → 暴雪(142)
   6. [I] fallback → 暴雪(142)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies, UI or none, MP not full → 中暴雪(25793)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)

**THM.b5：Lv18–19** 中火焰 (147, Lv18): AoE fire 80 per target, 3.0s, 1500 MP (3000 in AF). 即刻詠唱 (7561, Lv18, role).
- 單體：
   1. [S] in AF and MP for another Fire → 火焰(141)
   2. [S] in AF and MP spent → 星靈移位(149)
   3. [S] in UI and MP full → 星靈移位(149)
   4. [I] no aspect and MP full (pull) → 火焰(141)
   5. [S] UI or none, MP not full → 暴雪(142)
   6. [I] fallback → 暴雪(142)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies, in AF with MP for Fire II → 中火焰(147)
   2. [S] 3+ enemies, in AF, MP < 3000 → 星靈移位(149)
   3. [S] 3+ enemies, UI MP full → 星靈移位(149)
   4. [S] 3+ enemies, MP not full → 中暴雪(25793)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)

**THM.b6：Lv20–25** Lv20 traits: 極性精通II (2 stacks: AF2 fire +60%, ice -20%; UI2 ice hit +5000 MP) and 技能效果提高 (x1.1 damage). Transpose still lands at stack 1; Fire/Blizzard add one stack per cast.
- 單體：
   1. [S] in AF and MP for another Fire → 火焰(141)
   2. [S] in AF and MP spent → 星靈移位(149)
   3. [S] in UI and MP full → 星靈移位(149)
   4. [I] no aspect and MP full (pull) → 火焰(141)
   5. [S] UI or none, MP not full → 暴雪(142)
   6. [I] fallback → 暴雪(142)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies, in AF with MP for Fire II → 中火焰(147)
   2. [S] 3+ enemies, in AF MP < 3000 → 星靈移位(149)
   3. [S] 3+ enemies, UI MP full → 星靈移位(149)
   4. [S] 3+ enemies, MP not full → 中暴雪(25793)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)

**THM.b7：Lv26–30** 中雷電 (7447, Lv26): AoE thunder 60 + DoT 30 per tick for 18s (shares the one-thunder-DoT limit). Lv30 (class cap): 魔法護盾 (157, quest-gated). The BLM job-change quest at Lv30 opens BLM.b1.
- 單體：
   1. [S] in AF and MP for another Fire → 火焰(141)
   2. [S] in AF and MP spent → 星靈移位(149)
   3. [S] in UI and MP full → 星靈移位(149)
   4. [I] no aspect and MP full (pull) → 火焰(141)
   5. [S] UI or none, MP not full → 暴雪(142)
   6. [I] fallback → 暴雪(142)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies, in AF with MP for Fire II → 中火焰(147)
   2. [S] 3+ enemies, in AF MP < 3000 → 星靈移位(149)
   3. [S] 3+ enemies, UI MP full → 星靈移位(149)
   4. [S] 3+ enemies, MP not full → 中暴雪(25793)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)
   3. [I] 3+ enemies near target and AoE DoT missing, Thunderhead up → 中雷電(7447)
   4. [S] 3+ enemies near target and AoE DoT absent or <=3s, Thunderhead up → 中雷電(7447)

### BLM 黑魔道士（job，11 個區間）

**BLM.b1：Lv30–34** Job start (job-change quest). THM kit continues with 2 stacks (極性精通II) and no Fire III/Blizzard III; 魔泉 (158, Lv30, 120s): full MP + AF at max stacks + 雲砧, needs AF. Transpose is still the swap tool.
- 單體：
   1. [S] in AF and MP for another Fire → 火焰(141)
   2. [S] in AF and MP spent: swap to UI → 星靈移位(149)
   3. [S] in UI and MP full → 星靈移位(149)
   4. [I] no aspect and MP full → 火焰(141)
   5. [S] MP not full → 暴雪(142)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies, in AF with MP for Fire II → 中火焰(147)
   2. [S] 3+ enemies, in AF MP < 3000 → 星靈移位(149)
   3. [S] 3+ enemies, UI MP full → 星靈移位(149)
   4. [S] 3+ enemies, MP not full → 中暴雪(25793)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)
   3. [I] 3+ enemies near target and AoE DoT missing, Thunderhead up → 中雷電(7447)
   4. [S] 3+ enemies near target and AoE DoT absent or <=3s, Thunderhead up → 中雷電(7447)
- 爆發：
   1. [I] Manafont (needs AF) when MP is spent → 魔泉(158)

**BLM.b2：Lv35–39** Lv35: 大火焰 (152, 290, 3.5s, 2000 MP) and 大暴雪 (154, 290, 3.5s, 800 MP) set the maximum stack (3) at once and replace Transpose as the swap; 極性精通III: AF3 fire +80%, ice -30%, ice casts halved; UI3 ice hit +10000 MP, fire -30%, fire casts halved. 靈極魂 (16506, Lv35…
- 單體：
   1. [I] no AF/UI (pull), MP full → 大火焰(152)
   2. [I] no AF/UI (after death or MP spent) → 大暴雪(154)
   3. [S] in UI and MP not full → 暴雪(142)
   4. [S] in UI with MP full (and hearts 3 at Lv58+): enter AF → 大火焰(152)
   5. [S] in AF with MP >= 1600 (hearts exhausted or none) → 火焰(141)
   6. [S] in AF, nothing affordable left: swap to Umbral Ice → 大暴雪(154)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies, in AF with MP for Fire II → 中火焰(147)
   2. [S] 3+ enemies, in AF, MP too low: swap with Blizzard II → 中暴雪(25793)
   3. [S] 3+ enemies, UI with MP full: Fire II (free in UI) enters AF3 → 中火焰(147)
   4. [S] 3+ enemies, MP not full → 中暴雪(25793)
   5. [I] 3+ enemies, no aspect, MP full → 中火焰(147)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)
   3. [I] 3+ enemies near target and AoE DoT missing, Thunderhead up → 中雷電(7447)
   4. [S] 3+ enemies near target and AoE DoT absent or <=3s, Thunderhead up → 中雷電(7447)
- 爆發：
   1. [I] Manafont (needs AF): refill when AF runs dry → 魔泉(158)
- 資源：
   1. [S] downtime with no target: refill MP → 靈極魂(16506)

**BLM.b3：Lv40–44** Lv40: 冰寒 (159, 120 AoE, UI only, 1000 MP, free in UI). Lv42: 火苗 trait (40% on Fire: next Fire III free + instant). Lv44: 沉穩詠唱 (role).
- 單體：
   1. [S] Firestarter proc up while in AF (free instant Fire III) → 大火焰(152)
   2. [I] no AF/UI (pull), MP full → 大火焰(152)
   3. [I] no AF/UI (after death or MP spent) → 大暴雪(154)
   4. [S] in UI and MP not full → 暴雪(142)
   5. [S] in UI with MP full (and hearts 3 at Lv58+): enter AF → 大火焰(152)
   6. [S] in AF with MP >= 1600 (hearts exhausted or none) → 火焰(141)
   7. [S] in AF, nothing affordable left: swap to Umbral Ice → 大暴雪(154)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies, in AF with MP for Fire II (Thunder-refresh excursion) → 中火焰(147)
   2. [S] 3+ enemies, in AF, MP spent → 星靈移位(149)
   3. [S] 3+ enemies, UI, Thunderhead missing while the AoE DoT is due → 星靈移位(149)
   4. [S] 3+ enemies, in UI: spam Freeze → 冰寒(159)
   5. [I] 3+ enemies, no aspect → 中暴雪(25793)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)
   3. [I] 3+ enemies near target and AoE DoT missing, Thunderhead up → 中雷電(7447)
   4. [S] 3+ enemies near target and AoE DoT absent or <=3s, Thunderhead up → 中雷電(7447)
- 爆發：
   1. [I] Manafont (needs AF): refill when AF runs dry → 魔泉(158)
- 資源：
   1. [S] downtime with no target: refill MP → 靈極魂(16506)

**BLM.b4：Lv45–49** Lv45: 雷電 slot becomes 大雷電 (153, 120 + 50 x 9 ticks, 27s; Thunderhead needed).
- 單體：
   1. [S] Firestarter proc up while in AF (free instant Fire III) → 大火焰(152)
   2. [I] no AF/UI (pull), MP full → 大火焰(152)
   3. [I] no AF/UI (after death or MP spent) → 大暴雪(154)
   4. [S] in UI and MP not full → 暴雪(142)
   5. [S] in UI with MP full (and hearts 3 at Lv58+): enter AF → 大火焰(152)
   6. [S] in AF with MP >= 1600 (hearts exhausted or none) → 火焰(141)
   7. [S] in AF, nothing affordable left: swap to Umbral Ice → 大暴雪(154)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies, in AF with MP for Fire II (Thunder-refresh excursion) → 中火焰(147)
   2. [S] 3+ enemies, in AF, MP spent → 星靈移位(149)
   3. [S] 3+ enemies, UI, Thunderhead missing while the AoE DoT is due → 星靈移位(149)
   4. [S] 3+ enemies, in UI: spam Freeze → 冰寒(159)
   5. [I] 3+ enemies, no aspect → 中暴雪(25793)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)
   3. [I] 3+ enemies near target and AoE DoT missing, Thunderhead up → 中雷電(7447)
   4. [S] 3+ enemies near target and AoE DoT absent or <=3s, Thunderhead up → 中雷電(7447)
- 爆發：
   1. [I] Manafont (needs AF): refill when AF runs dry → 魔泉(158)
- 資源：
   1. [S] downtime with no target: refill MP → 靈極魂(16506)

**BLM.b5：Lv50–57** Lv50: 火光 (162, 240 AoE, cost type 4 = remaining MP, others -30%); 乙太步 (155, 10s: moves the caster to a party member; reposition tool, not in the damage loop). Lv52: 黑魔紋 (3573, 120s, 2 charges, 20s, -15% cast/recast). Lv56: 天語 trait +5% damage while AF/UI (kee…
- 單體：
   1. [S] Firestarter proc up while in AF (free instant Fire III) → 大火焰(152)
   2. [I] no AF/UI (pull), MP full → 大火焰(152)
   3. [I] no AF/UI (after death or MP spent) → 大暴雪(154)
   4. [S] in UI and MP not full → 暴雪(142)
   5. [S] in UI with MP full (and hearts 3 at Lv58+): enter AF → 大火焰(152)
   6. [S] in AF with MP >= 1600 (hearts exhausted or none) → 火焰(141)
   7. [S] in AF, nothing affordable left: swap to Umbral Ice → 大暴雪(154)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies, in AF right after Fire II → 火光(162)
   2. [S] 3+ enemies, in AF right after Flare → 星靈移位(149)
   3. [S] 3+ enemies, in AF with MP for Fire II → 中火焰(147)
   4. [I] 3+ enemies, in AF, MP < 3000 → 火光(162)
   5. [I] 3+ enemies, UI with MP >= 5000 (Freeze x2) → 星靈移位(149)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)
   3. [I] 3+ enemies near target and AoE DoT missing, Thunderhead up → 中雷電(7447)
   4. [S] 3+ enemies near target and AoE DoT absent or <=3s, Thunderhead up → 中雷電(7447)
- 爆發：
   1. [I] Manafont (needs AF): refill when AF runs dry → 魔泉(158)
   2. [I] Ley Lines on cooldown vs a target that lives 20s+ → 黑魔紋(3573)
- 資源：
   1. [S] downtime with no target: refill MP → 靈極魂(16506)

**BLM.b6：Lv58–59** Lv58: 超暴雪 (3576, Blizzard IV, 300, UI only, free in UI, grants 3 靈極心); 冰寒 and 靈極魂 also grant hearts (Freeze 3, Umbral Soul 1; Manafont 3). A heart cancels the AF x2 cost of one Fire-type cast (Fire = 800 instead of 1600); 火光 consumes all hearts and costs 2/3.…
- 單體：
   1. [S] Firestarter proc up while in AF (free instant Fire III) → 大火焰(152)
   2. [I] no AF/UI (pull), MP full → 大火焰(152)
   3. [I] no AF/UI (after death or MP spent) → 大暴雪(154)
   4. [S] in UI and fewer than 3 hearts → 超暴雪(3576)
   5. [S] in UI and MP not full → 超暴雪(3576)
   6. [S] in UI with MP full (and hearts 3 at Lv58+): enter AF → 大火焰(152)
   7. [S] in AF with an Umbral Heart and MP for one more (a heart cancels the AF x2 cost: 800 instead of 1600) → 火焰(141)
   8. [S] in AF with MP >= 1600 (hearts exhausted or none) → 火焰(141)
   9. [S] in AF, nothing affordable left: swap to Umbral Ice → 大暴雪(154)
- 範圍技（臨界敵數 3）：
   1. [S] 2+ enemies, in AF with MP for Flare → 火光(162)
   2. [S] in AF with MP spent: back to UI → 星靈移位(149)
   3. [S] 3+ enemies, in UI with fewer than 3 hearts → 冰寒(159)
   4. [S] exactly 2 enemies, in UI with fewer than 3 hearts → 超暴雪(3576)
   5. [S] 2+ enemies, UI with 3 hearts: Transpose to AF → 星靈移位(149)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)
   3. [I] 3+ enemies near target and AoE DoT missing, Thunderhead up → 中雷電(7447)
   4. [S] 3+ enemies near target and AoE DoT absent or <=3s, Thunderhead up → 中雷電(7447)
- 爆發：
   1. [I] Manafont (needs AF): refill when AF runs dry → 魔泉(158)
   2. [I] Ley Lines on cooldown vs a target that lives 20s+ → 黑魔紋(3573)
- 資源：
   1. [S] downtime with no target: refill MP → 靈極魂(16506)
   2. [I] downtime with no target: hearts → 靈極魂(16506)

**BLM.b7：Lv60–71** Lv60: 超火焰 (3577, Fire IV, 300, AF only, 2.0s, 800 MP) is the AF spender; Fire I is no longer cast. Lv62: 魔紋步 (7419). Lv64: 中雷電 -> 超雷電 (7420). Lv66: 三連詠唱 (7421, 2 charges). Lv70: 穢濁 (7422, 600 AoE unaspected, 2.0s cast, needs 通曉) and the 天語 trait grants one 通曉…
- 單體：
   1. [S] Polyglot available (cap 1 until Lv80) → 穢濁(7422)
   2. [S] Firestarter proc up while in AF (free instant Fire III) → 大火焰(152)
   3. [I] no AF/UI (pull), MP full → 大火焰(152)
   4. [I] no AF/UI (after death or MP spent) → 大暴雪(154)
   5. [S] in UI and fewer than 3 hearts → 超暴雪(3576)
   6. [S] in UI and MP not full → 超暴雪(3576)
   7. [S] in UI with MP full (and hearts 3 at Lv58+): enter AF → 大火焰(152)
   8. [S] in AF with an Umbral Heart and MP for one more (a heart cancels the AF x2 cost: 800 instead of 1600) → 超火焰(3577)
   9. [S] in AF with MP >= 1600 (hearts exhausted or none) → 超火焰(3577)
   10. [S] in AF, nothing affordable left: swap to Umbral Ice → 大暴雪(154)
- 範圍技（臨界敵數 3）：
   1. [S] 2+ enemies, in AF with MP for Flare → 火光(162)
   2. [S] in AF with MP spent: back to UI → 星靈移位(149)
   3. [S] 3+ enemies, in UI with fewer than 3 hearts → 冰寒(159)
   4. [S] exactly 2 enemies, in UI with fewer than 3 hearts → 超暴雪(3576)
   5. [S] 2+ enemies, UI with 3 hearts, Polyglot ready (Transpose wait) → 穢濁(7422)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)
   3. [I] 3+ enemies near target and AoE DoT missing, Thunderhead up → 中雷電(7447)
   4. [S] 3+ enemies near target and AoE DoT absent or <=3s, Thunderhead up → 中雷電(7447)
- 爆發：
   1. [I] Manafont (needs AF): refill when AF runs dry → 魔泉(158)
   2. [I] Ley Lines on cooldown vs a target that lives 20s+ → 黑魔紋(3573)
   3. [I] Triplecast charge about to cap, entering UI → 三連詠唱(7421)
- 資源：
   1. [S] downtime with no target: refill MP → 靈極魂(16506)
   2. [I] downtime with no target: hearts → 靈極魂(16506)

**BLM.b8：Lv72–79** Lv72: 絕望 (16505, 350 fire, AF only, 2.0s, cost type 4 = all remaining MP, sheet minimum 800). Lv78: Enochian +15%. Loop = Blizzard III > Blizzard IV > Fire III > Fire IV x7 > Despair (S3).
- 單體：
   1. [S] Polyglot available (cap 1 until Lv80) → 穢濁(7422)
   2. [S] Firestarter proc up while in AF (free instant Fire III) → 大火焰(152)
   3. [I] no AF/UI (pull), MP full → 大火焰(152)
   4. [I] no AF/UI (after death or MP spent) → 大暴雪(154)
   5. [S] in UI and fewer than 3 hearts → 超暴雪(3576)
   6. [S] in UI and MP not full → 超暴雪(3576)
   7. [S] in UI with MP full (and hearts 3 at Lv58+): enter AF → 大火焰(152)
   8. [S] in AF with an Umbral Heart and MP for one more (a heart cancels the AF x2 cost: 800 instead of 1600) → 超火焰(3577)
   9. [S] in AF with MP >= 1600 (hearts exhausted or none) → 超火焰(3577)
   10. [S] in AF, MP too low for Fire IV but at the Despair minimum → 絕望(16505)
   11. [S] in AF, nothing affordable left: swap to Umbral Ice → 大暴雪(154)
- 範圍技（臨界敵數 3）：
   1. [S] 2+ enemies, in AF with MP for Flare → 火光(162)
   2. [S] in AF with MP spent: back to UI → 星靈移位(149)
   3. [S] 3+ enemies, in UI with fewer than 3 hearts → 冰寒(159)
   4. [S] exactly 2 enemies, in UI with fewer than 3 hearts → 超暴雪(3576)
   5. [S] 2+ enemies, UI with 3 hearts, Polyglot ready (Transpose wait) → 穢濁(7422)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)
   3. [I] 3+ enemies near target and AoE DoT missing, Thunderhead up → 中雷電(7447)
   4. [S] 3+ enemies near target and AoE DoT absent or <=3s, Thunderhead up → 中雷電(7447)
- 爆發：
   1. [I] Manafont (needs AF): refill when AF runs dry → 魔泉(158)
   2. [I] Ley Lines on cooldown vs a target that lives 20s+ → 黑魔紋(3573)
   3. [I] Triplecast charge about to cap, entering UI → 三連詠唱(7421)
- 資源：
   1. [S] downtime with no target: refill MP → 靈極魂(16506)
   2. [I] downtime with no target: hearts → 靈極魂(16506)

**BLM.b9：Lv80–89** Lv80: 異言 (16507, 890 unaspected, instant, uses 通曉); Polyglot cap 2; 穢濁 no cast time. Lv82: 高階中火焰/高階中暴雪 (25794/25795, 100 AoE, 3.0s) replace Fire II/Blizzard II (S3: they are skipped). Lv84: 魔泉 recast 100s. Lv86: 詳述 (25796, +1 通曉, 120s); Enochian +22%.
- 單體：
   1. [S] Polyglot at cap 2 (do not overcap) → 異言(16507)
   2. [I] Polyglot available inside a Ley Lines window (stand-in for burst.window) → 異言(16507)
   3. [S] Firestarter proc up while in AF (free instant Fire III) → 大火焰(152)
   4. [I] no AF/UI (pull), MP full → 大火焰(152)
   5. [I] no AF/UI (after death or MP spent) → 大暴雪(154)
   6. [S] in UI and fewer than 3 hearts → 超暴雪(3576)
   7. [S] in UI and MP not full → 超暴雪(3576)
   8. [S] in UI with MP full (and hearts 3 at Lv58+): enter AF → 大火焰(152)
   9. [S] in AF with an Umbral Heart and MP for one more (a heart cancels the AF x2 cost: 800 instead of 1600) → 超火焰(3577)
   10. [S] in AF with MP >= 1600 (hearts exhausted or none) → 超火焰(3577)
   11. [S] in AF, MP too low for Fire IV but at the Despair minimum → 絕望(16505)
   12. [S] in AF, nothing affordable left: swap to Umbral Ice → 大暴雪(154)
- 範圍技（臨界敵數 3）：
   1. [S] 2+ enemies, in AF with MP for Flare → 火光(162)
   2. [S] in AF with MP spent: back to UI → 星靈移位(149)
   3. [S] 3+ enemies, in UI with fewer than 3 hearts → 冰寒(159)
   4. [S] exactly 2 enemies, in UI with fewer than 3 hearts → 超暴雪(3576)
   5. [S] 2+ enemies, UI with 3 hearts, Polyglot ready (Transpose wait) → 穢濁(7422)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)
   3. [I] 3+ enemies near target and AoE DoT missing, Thunderhead up → 中雷電(7447)
   4. [S] 3+ enemies near target and AoE DoT absent or <=3s, Thunderhead up → 中雷電(7447)
- 爆發：
   1. [I] Manafont (needs AF): refill when AF runs dry → 魔泉(158)
   2. [I] Ley Lines on cooldown vs a target that lives 20s+ → 黑魔紋(3573)
   3. [S] Amplifier (cap 2): +1 Polyglot, on cooldown without overcapping → 詳述(25796)
   4. [I] Triplecast charge about to cap, entering UI → 三連詠唱(7421)
- 資源：
   1. [S] downtime with no target: refill MP → 靈極魂(16506)
   2. [I] downtime with no target: hearts → 靈極魂(16506)

**BLM.b10：Lv90–99** Lv90: 悖論 (25797, hidden row ClassJob 0; 540 unaspected, instant, 1600 MP; in AF grants 火苗, in UI free). The crystal 悖論水晶 lights on UI3+3 hearts -> AF and on AF3 -> UI; while lit Fire/Blizzard are replaced by Paradox. Lv92: 雷電 slot -> 高階雷電 (36986, 150 + 10 x 6…
- 單體：
   1. [S] Polyglot at cap 3 (do not overcap) → 異言(16507)
   2. [S] Polyglot at cap 2 (do not overcap) → 異言(16507)
   3. [I] Polyglot available inside a Ley Lines window (stand-in for burst.window) → 異言(16507)
   4. [S] Paradox crystal lit while in AF (Fire slot becomes Paradox) → 火焰(141)
   5. [I] no AF/UI (pull), MP full → 大火焰(152)
   6. [I] no AF/UI (after death or MP spent) → 大暴雪(154)
   7. [S] in UI and fewer than 3 hearts → 超暴雪(3576)
   8. [S] in UI and MP not full → 超暴雪(3576)
   9. [S] Paradox crystal lit while in UI (Blizzard slot becomes Paradox) → 暴雪(142)
   10. [S] in UI with MP full (and hearts 3 at Lv58+): enter AF → 大火焰(152)
   11. [S] in AF with an Umbral Heart and MP for one more (a heart cancels the AF x2 cost: 800 instead of 1600) → 超火焰(3577)
   12. [S] in AF with MP >= 1600 (hearts exhausted or none) → 超火焰(3577)
- 範圍技（臨界敵數 3）：
   1. [S] 2+ enemies, in AF with MP for Flare → 火光(162)
   2. [S] in AF with MP spent: back to UI → 星靈移位(149)
   3. [S] 3+ enemies, in UI with fewer than 3 hearts → 冰寒(159)
   4. [S] exactly 2 enemies, in UI with fewer than 3 hearts → 超暴雪(3576)
   5. [S] 2+ enemies, UI with 3 hearts, Polyglot ready (Transpose wait) → 穢濁(7422)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)
   3. [I] 3+ enemies near target and AoE DoT missing, Thunderhead up → 中雷電(7447)
   4. [S] 3+ enemies near target and AoE DoT absent or <=3s, Thunderhead up → 中雷電(7447)
- 爆發：
   1. [I] Manafont (needs AF): refill when AF runs dry → 魔泉(158)
   2. [I] Ley Lines on cooldown vs a target that lives 20s+ → 黑魔紋(3573)
   3. [I] Amplifier at Lv98+ (cap 3): +1 Polyglot, on cooldown without overcapping → 詳述(25796)
   4. [S] Amplifier (cap 2): +1 Polyglot, on cooldown without overcapping → 詳述(25796)
- 資源：
   1. [S] downtime with no target: refill MP → 靈極魂(16506)
   2. [I] downtime with no target: hearts → 靈極魂(16506)

**BLM.b11：Lv100–100** Lv100: 耀星 (36989, Flare Star, fire 500, others -65%, 2.0s, needs 6 星極魂; Fire IV +1, Flare +3; cleared on leaving AF); Despair becomes instant. Loop (S3/S4/S9): Blizzard III > Blizzard IV > Paradox > Fire III > Fire IV x3 > Paradox > Fire IV x3 > Flare Star > …
- 單體：
   1. [S] Polyglot at cap 3 (do not overcap) → 異言(16507)
   2. [S] Polyglot at cap 2 (do not overcap) → 異言(16507)
   3. [I] Polyglot available inside a Ley Lines window (stand-in for burst.window) → 異言(16507)
   4. [S] Astral Soul full (6) → 耀星(36989)
   5. [S] Paradox crystal lit while in AF (Fire slot becomes Paradox) → 火焰(141)
   6. [I] no AF/UI (pull), MP full → 大火焰(152)
   7. [I] no AF/UI (after death or MP spent) → 大暴雪(154)
   8. [S] in UI and fewer than 3 hearts → 超暴雪(3576)
   9. [S] in UI and MP not full → 超暴雪(3576)
   10. [S] Paradox crystal lit while in UI (Blizzard slot becomes Paradox) → 暴雪(142)
   11. [S] in UI with MP full (and hearts 3 at Lv58+): enter AF → 大火焰(152)
   12. [S] in AF with an Umbral Heart and MP for one more (a heart cancels the AF x2 cost: 800 instead of 1600) → 超火焰(3577)
- 範圍技（臨界敵數 3）：
   1. [S] Astral Soul full in AF → 耀星(36989)
   2. [S] 2+ enemies, in AF with MP for Flare → 火光(162)
   3. [S] in AF with MP spent: back to UI → 星靈移位(149)
   4. [S] 3+ enemies, in UI with fewer than 3 hearts → 冰寒(159)
   5. [S] exactly 2 enemies, in UI with fewer than 3 hearts → 超暴雪(3576)
- 維持：
   1. [S] own thunder DoT absent or <=3s left, Thunderhead up → 雷電(144)
   2. [I] own thunder DoT missing entirely (fresh target), Thunderhead up → 雷電(144)
   3. [I] 3+ enemies near target and AoE DoT missing, Thunderhead up → 中雷電(7447)
   4. [S] 3+ enemies near target and AoE DoT absent or <=3s, Thunderhead up → 中雷電(7447)
- 爆發：
   1. [S] Manafont (needs AF): refill when AF runs dry → 魔泉(158)
   2. [I] Ley Lines on cooldown vs a target that lives 20s+ → 黑魔紋(3573)
   3. [I] Amplifier at Lv98+ (cap 3): +1 Polyglot, on cooldown without overcapping → 詳述(25796)
   4. [S] Amplifier (cap 2): +1 Polyglot, on cooldown without overcapping → 詳述(25796)
- 資源：
   1. [S] downtime with no target: refill MP → 靈極魂(16506)
   2. [I] downtime with no target: hearts → 靈極魂(16506)

### ARC 弓術士（class，5 個區間）

**ARC.b1：Lv1–5** Start of class: 強力射擊 (97, Lv1) and 直線射擊 (98, Lv2, requires the 鷹眼 proc from Heavy Shot); 猛者強擊 (101) at Lv4.
- 單體：
   1. [S] 鷹眼 proc is up: spend it on 直線射擊 (does not expire for 30 s, so no loss in using it next GCD) → 直線射擊(98)
   2. [S] otherwise 強力射擊 (filler, 20% chance to give 鷹眼 from Lv2) → 強力射擊(97)
- 爆發：
   1. [S] Raging Strikes on cooldown, pressed just before the DoT so the DoT snapshots the buff; hold only if target.tt… → 猛者強擊(101)

**ARC.b2：Lv6–11** 毒咬箭 (100, Lv6) adds a 45 s DoT; role actions 傷腿 (Lv6), 內丹 (Lv8), 傷足 (Lv10) arrive.
- 單體：
   1. [S] target lacks my 毒咬箭 DoT (or it has <=2.5 s left) and the target will live long enough: DoT before Straight Sh… → 毒咬箭(100)
   2. [S] 鷹眼 proc is up: spend it on 直線射擊 (does not expire for 30 s, so no loss in using it next GCD) → 直線射擊(98)
   3. [S] otherwise 強力射擊 (filler, 20% chance to give 鷹眼 from Lv2) → 強力射擊(97)
- 維持：
   1. [I] my DoT has <=2.5 s left: reapply → 毒咬箭(100)
- 爆發：
   1. [S] Raging Strikes on cooldown, pressed just before the DoT so the DoT snapshots the buff; hold only if target.tt… → 猛者強擊(101)

**ARC.b3：Lv12–17** 失血箭 (110, Lv12): 130 potency oGCD with 2 charges, used whenever a charge is ready; 後躍射擊 (112) at Lv15.
- 單體：
   1. [S] target lacks my 毒咬箭 DoT (or it has <=2.5 s left) and the target will live long enough: DoT before Straight Sh… → 毒咬箭(100)
   2. [S] 鷹眼 proc is up: spend it on 直線射擊 (does not expire for 30 s, so no loss in using it next GCD) → 直線射擊(98)
   3. [S] otherwise 強力射擊 (filler, 20% chance to give 鷹眼 from Lv2) → 強力射擊(97)
- 維持：
   1. [I] my DoT has <=2.5 s left: reapply → 毒咬箭(100)
- 爆發：
   1. [S] Raging Strikes on cooldown, pressed just before the DoT so the DoT snapshots the buff; hold only if target.tt… → 猛者強擊(101)
- 資源：
   1. [S] Bloodletter at 2 charges: use one immediately → 失血箭(110)
   2. [S] Bloodletter: use whenever a charge is available (never sit at 2 charges); it is an oGCD so it does not cost a… → 失血箭(110)

**ARC.b4：Lv18–24** 連珠箭 (106, Lv18) is the AoE GCD; 速行 (Lv20) and 傷頭 (Lv24).
- 單體：
   1. [S] target lacks my 毒咬箭 DoT (or it has <=2.5 s left) and the target will live long enough: DoT before Straight Sh… → 毒咬箭(100)
   2. [S] 鷹眼 proc is up: spend it on 直線射擊 (does not expire for 30 s, so no loss in using it next GCD) → 直線射擊(98)
   3. [S] otherwise 強力射擊 (filler, 20% chance to give 鷹眼 from Lv2) → 強力射擊(97)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies in the fan: 連珠箭 (110 each) instead of single-target filler → 連珠箭(106)
- 維持：
   1. [I] my DoT has <=2.5 s left: reapply → 毒咬箭(100)
- 爆發：
   1. [S] Raging Strikes on cooldown, pressed just before the DoT so the DoT snapshots the buff; hold only if target.tt… → 猛者強擊(101)
- 資源：
   1. [S] Bloodletter at 2 charges: use one immediately → 失血箭(110)
   2. [S] Bloodletter: use whenever a charge is available (never sit at 2 charges); it is an oGCD so it does not cost a… → 失血箭(110)

**ARC.b5：Lv25–30** 廣域群射 (36974, Lv25): AoE counterpart of 直線射擊 that spends 鷹眼; 連珠箭 now also procs 鷹眼 (trait Lv25). Lv30: 風蝕箭 (113) exists but only after the class quest which turns the player into a Bard (see BRD).
- 單體：
   1. [S] Lv30 (class cap): 風蝕箭 only after the class quest unlock; treat as BRD (see BRD.b1) → 風蝕箭(113)
   2. [S] target lacks my 毒咬箭 DoT (or it has <=2.5 s left) and the target will live long enough: DoT before Straight Sh… → 毒咬箭(100)
   3. [S] 鷹眼 proc is up: spend it on 直線射擊 (does not expire for 30 s, so no loss in using it next GCD) → 直線射擊(98)
   4. [S] otherwise 強力射擊 (filler, 20% chance to give 鷹眼 from Lv2) → 強力射擊(97)
- 範圍技（臨界敵數 2）：
   1. [S] 鷹眼 proc up and 2+ enemies within 5 of the target: 廣域群射 (140 each, circle) in place of 連珠箭 → 廣域群射(36974)
   2. [S] 2+ enemies in the fan: 連珠箭 (110 each) instead of single-target filler → 連珠箭(106)
   3. [I] 連珠箭 from Lv25 also has a 20% chance of 鷹眼, so spamming it keeps feeding 廣域群射 → 連珠箭(106)
- 維持：
   1. [I] my DoT has <=2.5 s left: reapply → 毒咬箭(100)
- 爆發：
   1. [S] Raging Strikes on cooldown, pressed just before the DoT so the DoT snapshots the buff; hold only if target.tt… → 猛者強擊(101)
- 資源：
   1. [S] Bloodletter at 2 charges: use one immediately → 失血箭(110)
   2. [S] Bloodletter: use whenever a charge is available (never sit at 2 charges); it is an oGCD so it does not cost a… → 失血箭(110)

### BRD 吟遊詩人（job，13 個區間）

**BRD.b1：Lv30–39** Job change at 30 vs class: 風蝕箭 (113) adds a second DoT (60 + 20/tick), 賢者的敘事謠 (114) is the first song, 親疏自行 (Lv32), 光陰神的禮讚凱歌 (3561, Lv35), 紛亂箭 (107, Lv38).
- 單體：
   1. [S] my 風蝕箭 is absent (or <=2.5 s left) and target.ttk is long enough: apply before filler. Windbite first (higher… → 風蝕箭(113)
   2. [S] my 毒咬箭 (中毒) is absent (or <=2.5 s left) and target.ttk is long enough: apply → 毒咬箭(100)
   3. [S] 紛亂箭 active: 直線射擊 fires as 3 hits (usable without 鷹眼) → 直線射擊(98)
   4. [S] 鷹眼 up: 直線射擊 → 直線射擊(98)
   5. [S] filler: 強力射擊 (Heavy Shot) → 強力射擊(97)
- 範圍技（臨界敵數 2）：
   1. [S] 紛亂箭 up and 3+ in the circle: 廣域群射 (220 per target while Barrage is up); with 2 targets use the Barrage Straig… → 廣域群射(36974)
   2. [S] 鷹眼 up (no Barrage) and 2+ in the 5 m circle: 廣域群射 → 廣域群射(36974)
   3. [S] 2+ enemies in the fan: 連珠箭 (110 each) instead of single-target filler → 連珠箭(106)
- 爆發：
   1. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   2. [S] Lv38-51: 紛亂箭 on cooldown, lined up with 猛者強擊 (and 戰鬥之聲 at Lv50+) → 紛亂箭(107)
- 資源：
   1. [S] in combat and no song is active (or 賢者的敘事謠 about to end) and it is ready: 賢者的敘事謠 → 賢者的敘事謠(114)
   2. [S] 失血箭/死亡箭雨 charges at max: use one now (never cap) → 失血箭(110)
   3. [S] Lv12-51 style: use 失血箭 whenever a charge is ready → 失血箭(110)

**BRD.b2：Lv40–51** 軍神的讚美歌 (116, Lv40) second song (haste stacks), 死亡箭雨 (117, Lv45) AoE counterpart of 失血箭, 戰鬥之聲 (118, Lv50).
- 單體：
   1. [S] my 風蝕箭 is absent (or <=2.5 s left) and target.ttk is long enough: apply before filler. Windbite first (higher… → 風蝕箭(113)
   2. [S] my 毒咬箭 (中毒) is absent (or <=2.5 s left) and target.ttk is long enough: apply → 毒咬箭(100)
   3. [S] 紛亂箭 active: 直線射擊 fires as 3 hits (usable without 鷹眼) → 直線射擊(98)
   4. [S] 鷹眼 up: 直線射擊 → 直線射擊(98)
   5. [S] filler: 強力射擊 (Heavy Shot) → 強力射擊(97)
- 範圍技（臨界敵數 2）：
   1. [S] 紛亂箭 up and 3+ in the circle: 廣域群射 (220 per target while Barrage is up); with 2 targets use the Barrage Straig… → 廣域群射(36974)
   2. [S] 鷹眼 up (no Barrage) and 2+ in the 5 m circle: 廣域群射 → 廣域群射(36974)
   3. [S] 2+ enemies in the fan: 連珠箭 (110 each) instead of single-target filler → 連珠箭(106)
   4. [S] 2+ enemies near the target: 死亡箭雨 instead of 失血箭 (same shared charges) → 死亡箭雨(117)
- 爆發：
   1. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   2. [S] 戰鬥之聲 in the window during the Minuet → 戰鬥之聲(118)
   3. [S] Lv38-51: 紛亂箭 on cooldown, lined up with 猛者強擊 (and 戰鬥之聲 at Lv50+) → 紛亂箭(107)
- 資源：
   1. [S] in combat and no song is active (or 賢者的敘事謠 about to end) and it is ready: 賢者的敘事謠 → 賢者的敘事謠(114)
   2. [S] Lv40-51 song choice: Ballad first (stronger), then Army's Paeon when Ballad is on cooldown and no song is act… → 軍神的讚美歌(116)
   3. [S] 失血箭/死亡箭雨 charges at max: use one now (never cap) → 失血箭(110)
   4. [S] Lv12-51 style: use 失血箭 whenever a charge is ready → 失血箭(110)

**BRD.b3：Lv52–63** 放浪神的小步舞曲 (3559, Lv52) and 完美音調 (7404) start the three-song cycle; 九天連箭 (3558, Lv54), 伶牙俐齒 (3560, Lv56) Iron Jaws, 側風誘導箭 (3562, Lv60), 行吟 (7405, Lv62).
- 單體：
   1. [S] my 風蝕箭 is absent (or <=2.5 s left) and target.ttk is long enough: apply before filler. Windbite first (higher… → 風蝕箭(113)
   2. [S] my 毒咬箭 (中毒) is absent (or <=2.5 s left) and target.ttk is long enough: apply → 毒咬箭(100)
   3. [S] Lv56+: both my DoTs are on the target and the sooner-expiring one has <=7 s left (aim 4-7 s): 伶牙俐齒 refreshes … → 伶牙俐齒(3560)
   4. [S] 紛亂箭 active: 直線射擊 fires as 3 hits (usable without 鷹眼) → 直線射擊(98)
   5. [S] 鷹眼 up: 直線射擊 → 直線射擊(98)
   6. [S] filler: 強力射擊 (Heavy Shot) → 強力射擊(97)
- 範圍技（臨界敵數 2）：
   1. [S] 紛亂箭 up and 3+ in the circle: 廣域群射 (220 per target while Barrage is up); with 2 targets use the Barrage Straig… → 廣域群射(36974)
   2. [S] 鷹眼 up (no Barrage) and 2+ in the 5 m circle: 廣域群射 → 廣域群射(36974)
   3. [S] 2+ enemies in the fan: 連珠箭 (110 each) instead of single-target filler → 連珠箭(106)
   4. [S] 2+ enemies near the target: 死亡箭雨 instead of 失血箭 (same shared charges) → 死亡箭雨(117)
- 維持：
   1. [S] Lv56+: both my DoTs are on the target and the sooner-expiring one has <=7 s left (aim 4-7 s): 伶牙俐齒 refreshes … → 伶牙俐齒(3560)
- 爆發：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   3. [S] 戰鬥之聲 in the window during the Minuet → 戰鬥之聲(118)
   4. [S] 紛亂箭 under the 2-minute buffs (on cooldown, but not while a Refulgent proc is already up) → 紛亂箭(107)
- 資源：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] Ballad next in the cycle: cast when Minuet has 3-2 s left (or ended) and Ballad is ready → 賢者的敘事謠(114)
   3. [S] Paeon next in the cycle: cast when Ballad has 3-2 s left and Paeon is ready → 軍神的讚美歌(116)
   4. [S] Army's Paeon active with <=12 s left and Minuet ready: cast Minuet now → 放浪神的小步舞曲(3559)

**BRD.b4：Lv64–69** 烈毒咬箭 (7406) and 狂風蝕箭 (7407) replace the DoTs (trait Lv64); 大地神的抒情戀歌 (7408, Lv66); Lv68 trait gives 九天連箭 a Repertoire proc.
- 單體：
   1. [S] my 狂風蝕箭 (Stormbite) absent: apply (always worth it) → 狂風蝕箭(7407)
   2. [S] my 烈毒咬箭 (Caustic Bite) absent: apply → 烈毒咬箭(7406)
   3. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
   4. [S] 紛亂箭 active: 直線射擊 fires as 3 hits (usable without 鷹眼) → 直線射擊(98)
   5. [S] 鷹眼 up: 直線射擊 → 直線射擊(98)
   6. [S] filler: 強力射擊 (Heavy Shot) → 強力射擊(97)
- 範圍技（臨界敵數 2）：
   1. [S] 紛亂箭 up and 3+ in the circle: 廣域群射 (220 per target while Barrage is up); with 2 targets use the Barrage Straig… → 廣域群射(36974)
   2. [S] 鷹眼 up (no Barrage) and 2+ in the 5 m circle: 廣域群射 → 廣域群射(36974)
   3. [S] 2+ enemies in the fan: 連珠箭 (110 each) instead of single-target filler → 連珠箭(106)
   4. [S] 2+ enemies near the target: 死亡箭雨 instead of 失血箭 (same shared charges) → 死亡箭雨(117)
- 維持：
   1. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
- 爆發：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   3. [S] 戰鬥之聲 in the window during the Minuet → 戰鬥之聲(118)
   4. [S] 紛亂箭 under the 2-minute buffs (on cooldown, but not while a Refulgent proc is already up) → 紛亂箭(107)
- 資源：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] Ballad next in the cycle: cast when Minuet has 3-2 s left (or ended) and Ballad is ready → 賢者的敘事謠(114)
   3. [S] Paeon next in the cycle: cast when Ballad has 3-2 s left and Paeon is ready → 軍神的讚美歌(116)
   4. [S] Army's Paeon active with <=12 s left and Minuet ready: cast Minuet now → 放浪神的小步舞曲(3559)

**BRD.b5：Lv70–71** 直線射擊 becomes 輝煌箭 (7409, Lv70, 260). Barrage now triples Refulgent Arrow.
- 單體：
   1. [S] my 狂風蝕箭 (Stormbite) absent: apply (always worth it) → 狂風蝕箭(7407)
   2. [S] my 烈毒咬箭 (Caustic Bite) absent: apply → 烈毒咬箭(7406)
   3. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
   4. [S] 紛亂箭 active: 輝煌箭 fires as 3 hits → 輝煌箭(7409)
   5. [S] 鷹眼 or 紛亂箭 up: 輝煌箭 (Refulgent Arrow) → 輝煌箭(7409)
   6. [S] filler: 強力射擊 (Heavy Shot) → 強力射擊(97)
- 範圍技（臨界敵數 2）：
   1. [S] Lv70-71: 紛亂箭 up and 4+ in the circle: 廣域群射 (220 per target) over Barrage Refulgent (780) → 廣域群射(36974)
   2. [S] 鷹眼 up (no Barrage) and 2+ in the 5 m circle: 廣域群射 → 廣域群射(36974)
   3. [S] 2+ enemies in the fan: 連珠箭 (110 each) instead of single-target filler → 連珠箭(106)
   4. [S] 2+ enemies near the target: 死亡箭雨 instead of 失血箭 (same shared charges) → 死亡箭雨(117)
- 維持：
   1. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
- 爆發：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   3. [S] 戰鬥之聲 in the window during the Minuet → 戰鬥之聲(118)
   4. [S] 紛亂箭 under the 2-minute buffs (on cooldown, but not while a Refulgent proc is already up) → 紛亂箭(107)
- 資源：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] Ballad next in the cycle: cast when Minuet has 3-2 s left (or ended) and Ballad is ready → 賢者的敘事謠(114)
   3. [S] Paeon next in the cycle: cast when Ballad has 3-2 s left and Paeon is ready → 軍神的讚美歌(116)
   4. [S] Army's Paeon active with <=12 s left and Minuet ready: cast Minuet now → 放浪神的小步舞曲(3559)

**BRD.b6：Lv72–75** 廣域群射 becomes 影噬箭 (16494, Lv72; 200, 300 with Barrage).
- 單體：
   1. [S] my 狂風蝕箭 (Stormbite) absent: apply (always worth it) → 狂風蝕箭(7407)
   2. [S] my 烈毒咬箭 (Caustic Bite) absent: apply → 烈毒咬箭(7406)
   3. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
   4. [S] 紛亂箭 active: 輝煌箭 fires as 3 hits → 輝煌箭(7409)
   5. [S] 鷹眼 or 紛亂箭 up: 輝煌箭 (Refulgent Arrow) → 輝煌箭(7409)
   6. [S] filler: 強力射擊 (Heavy Shot) → 強力射擊(97)
- 範圍技（臨界敵數 2）：
   1. [S] 鷹眼/紛亂箭 up and 2+ targets: 影噬箭 → 影噬箭(16494)
   2. [S] 2+ enemies in the fan: 連珠箭 (110 each) instead of single-target filler → 連珠箭(106)
   3. [S] 2+ enemies near the target: 死亡箭雨 instead of 失血箭 (same shared charges) → 死亡箭雨(117)
- 維持：
   1. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
- 爆發：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   3. [S] 戰鬥之聲 in the window during the Minuet → 戰鬥之聲(118)
   4. [S] 紛亂箭 under the 2-minute buffs (on cooldown, but not while a Refulgent proc is already up) → 紛亂箭(107)
- 資源：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] Ballad next in the cycle: cast when Minuet has 3-2 s left (or ended) and Ballad is ready → 賢者的敘事謠(114)
   3. [S] Paeon next in the cycle: cast when Ballad has 3-2 s left and Paeon is ready → 軍神的讚美歌(116)
   4. [S] Army's Paeon active with <=12 s left and Minuet ready: cast Minuet now → 放浪神的小步舞曲(3559)

**BRD.b7：Lv76–79** 強力射擊 becomes 爆裂射擊 (16495, Lv76, 200, 35% 鷹眼); 狂風/烈毒/伶牙俐齒 now proc 鷹眼 at 35%.
- 單體：
   1. [S] my 狂風蝕箭 (Stormbite) absent: apply (always worth it) → 狂風蝕箭(7407)
   2. [S] my 烈毒咬箭 (Caustic Bite) absent: apply → 烈毒咬箭(7406)
   3. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
   4. [S] 紛亂箭 active: 輝煌箭 fires as 3 hits → 輝煌箭(7409)
   5. [S] 鷹眼 or 紛亂箭 up: 輝煌箭 (Refulgent Arrow) → 輝煌箭(7409)
   6. [S] filler: 爆裂射擊 (Burst Shot) → 爆裂射擊(16495)
- 範圍技（臨界敵數 3）：
   1. [S] 鷹眼/紛亂箭 up and 2+ targets: 影噬箭 → 影噬箭(16494)
   2. [I] Lv76-81: 3+ enemies in the fan: 連珠箭 over 爆裂射擊 → 連珠箭(106)
   3. [S] 2+ enemies near the target: 死亡箭雨 instead of 失血箭 (same shared charges) → 死亡箭雨(117)
- 維持：
   1. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
- 爆發：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   3. [S] 戰鬥之聲 in the window during the Minuet → 戰鬥之聲(118)
   4. [S] 紛亂箭 under the 2-minute buffs (on cooldown, but not while a Refulgent proc is already up) → 紛亂箭(107)
- 資源：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] Ballad next in the cycle: cast when Minuet has 3-2 s left (or ended) and Ballad is ready → 賢者的敘事謠(114)
   3. [S] Paeon next in the cycle: cast when Ballad has 3-2 s left and Paeon is ready → 軍神的讚美歌(116)
   4. [S] Army's Paeon active with <=12 s left and Minuet ready: cast Minuet now → 放浪神的小步舞曲(3559)

**BRD.b8：Lv80–81** 絕峰箭 (16496, Lv80) spends Soul Voice (Repertoire +5 per proc); Lv80 trait grants 5 gauge on each proc.
- 單體：
   1. [S] my 狂風蝕箭 (Stormbite) absent: apply (always worth it) → 狂風蝕箭(7407)
   2. [S] my 烈毒咬箭 (Caustic Bite) absent: apply → 烈毒咬箭(7406)
   3. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
   4. [S] soul voice 100: 絕峰箭 at once (never overcap) → 絕峰箭(16496)
   5. [S] 紛亂箭 active: 輝煌箭 fires as 3 hits → 輝煌箭(7409)
   6. [S] 鷹眼 or 紛亂箭 up: 輝煌箭 (Refulgent Arrow) → 輝煌箭(7409)
   7. [S] filler: 爆裂射擊 (Burst Shot) → 爆裂射擊(16495)
- 範圍技（臨界敵數 3）：
   1. [S] 鷹眼/紛亂箭 up and 2+ targets: 影噬箭 → 影噬箭(16494)
   2. [I] Lv76-81: 3+ enemies in the fan: 連珠箭 over 爆裂射擊 → 連珠箭(106)
   3. [S] 2+ enemies near the target: 死亡箭雨 instead of 失血箭 (same shared charges) → 死亡箭雨(117)
- 維持：
   1. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
- 爆發：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   3. [S] 戰鬥之聲 in the window during the Minuet → 戰鬥之聲(118)
   4. [S] 紛亂箭 under the 2-minute buffs (on cooldown, but not while a Refulgent proc is already up) → 紛亂箭(107)
- 資源：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] Ballad next in the cycle: cast when Minuet has 3-2 s left (or ended) and Ballad is ready → 賢者的敘事謠(114)
   3. [S] Paeon next in the cycle: cast when Ballad has 3-2 s left and Paeon is ready → 軍神的讚美歌(116)
   4. [S] Army's Paeon active with <=12 s left and Minuet ready: cast Minuet now → 放浪神的小步舞曲(3559)

**BRD.b9：Lv82–89** 連珠箭 becomes 百首龍牙箭 (25783, Lv82, 140, 35% 鷹眼); Lv84 trait: 失血箭/死亡箭雨 gain a third charge; 爆破箭 (25784, Lv86) follows Apex Arrow at >=80 gauge; 行吟 recast shortened Lv88.
- 單體：
   1. [S] my 狂風蝕箭 (Stormbite) absent: apply (always worth it) → 狂風蝕箭(7407)
   2. [S] my 烈毒咬箭 (Caustic Bite) absent: apply → 烈毒咬箭(7406)
   3. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
   4. [S] 爆破箭預備 active: 爆破箭 immediately after Apex Arrow → 絕峰箭(16496)
   5. [S] soul voice 100: 絕峰箭 at once (never overcap) → 絕峰箭(16496)
   6. [S] 紛亂箭 active: 輝煌箭 fires as 3 hits → 輝煌箭(7409)
   7. [S] 鷹眼 or 紛亂箭 up: 輝煌箭 (Refulgent Arrow) → 輝煌箭(7409)
   8. [S] filler: 爆裂射擊 (Burst Shot) → 爆裂射擊(16495)
- 範圍技（臨界敵數 3）：
   1. [S] 鷹眼/紛亂箭 up and 2+ targets: 影噬箭 → 影噬箭(16494)
   2. [S] Lv82+: 3+ enemies in the fan: 百首龍牙箭 (Ladonsbite) over 爆裂射擊 → 百首龍牙箭(25783)
   3. [S] 2+ enemies near the target: 死亡箭雨 instead of 失血箭 (same shared charges) → 死亡箭雨(117)
- 維持：
   1. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
- 爆發：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   3. [S] 戰鬥之聲 in the window during the Minuet → 戰鬥之聲(118)
   4. [S] 紛亂箭 under the 2-minute buffs (on cooldown, but not while a Refulgent proc is already up) → 紛亂箭(107)
- 資源：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] Ballad next in the cycle: cast when Minuet has 3-2 s left (or ended) and Ballad is ready → 賢者的敘事謠(114)
   3. [S] Paeon next in the cycle: cast when Ballad has 3-2 s left and Paeon is ready → 軍神的讚美歌(116)
   4. [S] Army's Paeon active with <=12 s left and Minuet ready: cast Minuet now → 放浪神的小步舞曲(3559)

**BRD.b10：Lv90–91** 光明神的最終樂章 (25785, Lv90) and codas: casting each song once gives a coda; RF buff 2/4/6% for 1/2/3 types.
- 單體：
   1. [S] my 狂風蝕箭 (Stormbite) absent: apply (always worth it) → 狂風蝕箭(7407)
   2. [S] my 烈毒咬箭 (Caustic Bite) absent: apply → 烈毒咬箭(7406)
   3. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
   4. [S] 爆破箭預備 active: 爆破箭 immediately after Apex Arrow → 絕峰箭(16496)
   5. [S] soul voice 100: 絕峰箭 at once (never overcap) → 絕峰箭(16496)
   6. [S] 紛亂箭 active: 輝煌箭 fires as 3 hits → 輝煌箭(7409)
   7. [S] 鷹眼 or 紛亂箭 up: 輝煌箭 (Refulgent Arrow) → 輝煌箭(7409)
   8. [S] filler: 爆裂射擊 (Burst Shot) → 爆裂射擊(16495)
- 範圍技（臨界敵數 3）：
   1. [S] 鷹眼/紛亂箭 up and 2+ targets: 影噬箭 → 影噬箭(16494)
   2. [S] Lv82+: 3+ enemies in the fan: 百首龍牙箭 (Ladonsbite) over 爆裂射擊 → 百首龍牙箭(25783)
   3. [S] 2+ enemies near the target: 死亡箭雨 instead of 失血箭 (same shared charges) → 死亡箭雨(117)
- 維持：
   1. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
- 爆發：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] 光明神的最終樂章 as the first/second two-minute buff, before BV and RS when you only have one coda; it is 110 s but t… → 光明神的最終樂章(25785)
   3. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   4. [S] 戰鬥之聲 in the window during the Minuet → 戰鬥之聲(118)
- 資源：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] Ballad next in the cycle: cast when Minuet has 3-2 s left (or ended) and Ballad is ready → 賢者的敘事謠(114)
   3. [S] Paeon next in the cycle: cast when Ballad has 3-2 s left and Paeon is ready → 軍神的讚美歌(116)
   4. [S] Army's Paeon active with <=12 s left and Minuet ready: cast Minuet now → 放浪神的小步舞曲(3559)

**BRD.b11：Lv92–95** 失血箭 becomes 碎心箭 (36975, Lv92, 180); Lv94 potency increases (Empyreal 260, Sidewinder 400, Refulgent 280, Burst Shot 220, Apex 120-600).
- 單體：
   1. [S] my 狂風蝕箭 (Stormbite) absent: apply (always worth it) → 狂風蝕箭(7407)
   2. [S] my 烈毒咬箭 (Caustic Bite) absent: apply → 烈毒咬箭(7406)
   3. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
   4. [S] 爆破箭預備 active: 爆破箭 immediately after Apex Arrow → 絕峰箭(16496)
   5. [S] soul voice 100: 絕峰箭 at once (never overcap) → 絕峰箭(16496)
   6. [S] 紛亂箭 active: 輝煌箭 fires as 3 hits → 輝煌箭(7409)
   7. [S] 鷹眼 or 紛亂箭 up: 輝煌箭 (Refulgent Arrow) → 輝煌箭(7409)
   8. [S] filler: 爆裂射擊 (Burst Shot) → 爆裂射擊(16495)
- 範圍技（臨界敵數 3）：
   1. [S] 鷹眼/紛亂箭 up and 2+ targets: 影噬箭 → 影噬箭(16494)
   2. [S] Lv82+: 3+ enemies in the fan: 百首龍牙箭 (Ladonsbite) over 爆裂射擊 → 百首龍牙箭(25783)
   3. [S] 2+ enemies near the target: 死亡箭雨 instead of 失血箭 (same shared charges) → 死亡箭雨(117)
- 維持：
   1. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
- 爆發：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] 光明神的最終樂章 as the first/second two-minute buff, before BV and RS when you only have one coda; it is 110 s but t… → 光明神的最終樂章(25785)
   3. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   4. [S] 戰鬥之聲 in the window during the Minuet → 戰鬥之聲(118)
- 資源：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] Ballad next in the cycle: cast when Minuet has 3-2 s left (or ended) and Ballad is ready → 賢者的敘事謠(114)
   3. [S] Paeon next in the cycle: cast when Ballad has 3-2 s left and Paeon is ready → 軍神的讚美歌(116)
   4. [S] Army's Paeon active with <=12 s left and Minuet ready: cast Minuet now → 放浪神的小步舞曲(3559)

**BRD.b12：Lv96–99** 共鳴箭 (36976, Lv96): Barrage grants 共鳴箭預備 (30 s) for a 640 potency GCD; 行吟 trait (15%) at Lv98.
- 單體：
   1. [S] my 狂風蝕箭 (Stormbite) absent: apply (always worth it) → 狂風蝕箭(7407)
   2. [S] my 烈毒咬箭 (Caustic Bite) absent: apply → 烈毒咬箭(7406)
   3. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
   4. [S] 爆破箭預備 active: 爆破箭 immediately after Apex Arrow → 絕峰箭(16496)
   5. [S] soul voice 100: 絕峰箭 at once (never overcap) → 絕峰箭(16496)
   6. [S] 共鳴箭預備 (after Barrage): 共鳴箭 inside the buffs → 共鳴箭(36976)
   7. [S] 紛亂箭 active: 輝煌箭 fires as 3 hits → 輝煌箭(7409)
   8. [S] 鷹眼 or 紛亂箭 up: 輝煌箭 (Refulgent Arrow) → 輝煌箭(7409)
   9. [S] filler: 爆裂射擊 (Burst Shot) → 爆裂射擊(16495)
- 範圍技（臨界敵數 3）：
   1. [S] 鷹眼/紛亂箭 up and 2+ targets: 影噬箭 → 影噬箭(16494)
   2. [S] Lv82+: 3+ enemies in the fan: 百首龍牙箭 (Ladonsbite) over 爆裂射擊 → 百首龍牙箭(25783)
   3. [S] 2+ enemies near the target: 死亡箭雨 instead of 失血箭 (same shared charges) → 死亡箭雨(117)
- 維持：
   1. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
- 爆發：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] 光明神的最終樂章 as the first/second two-minute buff, before BV and RS when you only have one coda; it is 110 s but t… → 光明神的最終樂章(25785)
   3. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   4. [S] 戰鬥之聲 in the window during the Minuet → 戰鬥之聲(118)
- 資源：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] Ballad next in the cycle: cast when Minuet has 3-2 s left (or ended) and Ballad is ready → 賢者的敘事謠(114)
   3. [S] Paeon next in the cycle: cast when Ballad has 3-2 s left and Paeon is ready → 軍神的讚美歌(116)
   4. [S] Army's Paeon active with <=12 s left and Minuet ready: cast Minuet now → 放浪神的小步舞曲(3559)

**BRD.b13：Lv100–100** 光明神的返場餘音 (36977, Lv100): Radiant Finale grants the Encore for 600/700/1000 potency.
- 單體：
   1. [S] my 狂風蝕箭 (Stormbite) absent: apply (always worth it) → 狂風蝕箭(7407)
   2. [S] my 烈毒咬箭 (Caustic Bite) absent: apply → 烈毒咬箭(7406)
   3. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
   4. [S] 爆破箭預備 active: 爆破箭 immediately after Apex Arrow → 絕峰箭(16496)
   5. [S] soul voice 100: 絕峰箭 at once (never overcap) → 絕峰箭(16496)
   6. [S] 光明神的返場餘音預備 after Radiant Finale: 光明神的返場餘音 in the buffs → 光明神的返場餘音(36977)
   7. [S] 共鳴箭預備 (after Barrage): 共鳴箭 inside the buffs → 共鳴箭(36976)
   8. [S] 紛亂箭 active: 輝煌箭 fires as 3 hits → 輝煌箭(7409)
   9. [S] 鷹眼 or 紛亂箭 up: 輝煌箭 (Refulgent Arrow) → 輝煌箭(7409)
   10. [S] filler: 爆裂射擊 (Burst Shot) → 爆裂射擊(16495)
- 範圍技（臨界敵數 3）：
   1. [S] 鷹眼/紛亂箭 up and 2+ targets: 影噬箭 → 影噬箭(16494)
   2. [S] Lv82+: 3+ enemies in the fan: 百首龍牙箭 (Ladonsbite) over 爆裂射擊 → 百首龍牙箭(25783)
   3. [S] 2+ enemies near the target: 死亡箭雨 instead of 失血箭 (same shared charges) → 死亡箭雨(117)
- 維持：
   1. [S] Lv64+: both DoTs present and the shorter has <=7 s left: 伶牙俐齒 → 伶牙俐齒(3560)
- 爆發：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] 光明神的最終樂章 as the first/second two-minute buff, before BV and RS when you only have one coda; it is 110 s but t… → 光明神的最終樂章(25785)
   3. [S] 猛者強擊 in the two-minute window (Lv4 on cooldown; with BV/RF from Lv50) → 猛者強擊(101)
   4. [S] 戰鬥之聲 in the window during the Minuet → 戰鬥之聲(118)
- 資源：
   1. [S] Lv52+: 放浪神的小步舞曲 (Minuet) when it is ready: cast it when the previous song has 3-12 s left (late-weave); it st… → 放浪神的小步舞曲(3559)
   2. [S] Ballad next in the cycle: cast when Minuet has 3-2 s left (or ended) and Ballad is ready → 賢者的敘事謠(114)
   3. [S] Paeon next in the cycle: cast when Ballad has 3-2 s left and Paeon is ready → 軍神的讚美歌(116)
   4. [S] Army's Paeon active with <=12 s left and Minuet ready: cast Minuet now → 放浪神的小步舞曲(3559)

### CNJ 幻術士（class，4 個區間）

**CNJ.c1：Lv1–3** Start of class: 巨岩 (119, potency 140, 1.5s cast) and 療傷 (120, Lv2). No instant GCD and no DoT yet.
- 單體：
   1. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 巨岩(119)

**CNJ.c2：Lv4–9** 勁風 (121, Lv4): instant, 50 direct + 30 DoT potency for 30s. 沉靜 (16560, Lv8) is a role crowd-control action and is not part of auto-cast.
- 單體：
   1. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 勁風(121)
   2. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 巨岩(119)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 勁風(121)

**CNJ.c3：Lv10–17** 醫治 (124, Lv10, party heal), 復原 (7568, Lv10, cleanse), 復活 (125, Lv12, 8.0s cast), 醒夢 (7562, Lv14, MP regen).
- 單體：
   1. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 勁風(121)
   2. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 巨岩(119)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 勁風(121)

**CNJ.c4：Lv18–29** 中巨岩 (127, potency 190) replaces 巨岩 via trait 179; 即刻詠唱 (7561, Lv18) enables an instant raise. Trait 23 (Lv20) adds +10% damage and healing.
- 單體：
   1. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 勁風(121)
   2. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 中巨岩(127) / 巨岩(119)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 勁風(121)

### WHM 白魔道士（job，10 個區間）

**WHM.w1：Lv30–34** Job change at Lv30: 中療傷 (135, 2.0s cast, 1000 MP) becomes the main single-target GCD heal, 神速詠唱 (136) arrives. Trait 25 (Lv32) gives 療傷 a 15% chance to make the next 中療傷 free of MP (Freecure).
- 單體：
   1. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 勁風(121)
   2. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 中巨岩(127) / 巨岩(119)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 勁風(121)
- 爆發：
   1. [S] Presence of Mind on cooldown (2 min); at Lv92+ it also grants 3 Glare IV charges → 神速詠唱(136)

**WHM.w2：Lv35–44** 再生 (137, Lv35) HoT, 大療傷 (131, Lv40) AoE-centred heal, 乙太變移 (37008, Lv40) dash. 沉穩詠唱 (7559) at Lv44.
- 單體：
   1. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 勁風(121)
   2. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 中巨岩(127) / 巨岩(119)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 勁風(121)
- 爆發：
   1. [S] Presence of Mind on cooldown (2 min); at Lv92+ it also grants 3 Glare IV charges → 神速詠唱(136)

**WHM.w3：Lv45–51** 神聖 (139, Lv45) AoE damage + stun, 中勁風 (132, Lv46) stronger DoT, 營救 (7571, Lv48), 醫濟 (133, Lv50), 天賜祝福 (140, Lv50).
- 單體：
   1. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 中勁風(132) / 勁風(121)
   2. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 中巨岩(127) / 巨岩(119)
- 範圍技（臨界敵數 2）：
   1. [S] 3 or more enemies within 8m (or any pack that must be stunned): cast Holy (Holy III from Lv82) → 神聖(139)
   2. [S] 2 enemies and the pack is dangerous or must be stunned: Holy for the stun only → 神聖(139)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 中勁風(132) / 勁風(121)
- 爆發：
   1. [S] Presence of Mind on cooldown (2 min); at Lv92+ it also grants 3 Glare IV charges → 神速詠唱(136)

**WHM.w4：Lv52–57** Lily system (trait 196, Lv52): 安慰之心 (16531, 0 MP), 庇護所 (3569), 大巨岩 (3568, Lv54), 法令 (3571, Lv56).
- 單體：
   1. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 中勁風(132) / 勁風(121)
   2. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 大巨岩(3568) / 中巨岩(127) / 巨岩(119)
- 範圍技（臨界敵數 2）：
   1. [S] 3 or more enemies within 8m (or any pack that must be stunned): cast Holy (Holy III from Lv82) → 神聖(139)
   2. [S] 2 enemies and the pack is dangerous or must be stunned: Holy for the stun only → 神聖(139)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 中勁風(132) / 勁風(121)
- 爆發：
   1. [S] Presence of Mind on cooldown (2 min); at Lv92+ it also grants 3 Glare IV charges → 神速詠唱(136)
   2. [S] Assize on cooldown (40s) as damage + heal; delay only to line up healing or multi-target value → 法令(3571)
- 資源：
   1. [S] Spend Lilies as heals when healing is needed; dump Lilies in downtime and finish partial sets before the figh… → 安慰之心(16531)

**WHM.w5：Lv58–65** 無中生有 (7430, Lv58), 神名 (3570, Lv60), 超巨岩 (7431, Lv64).
- 單體：
   1. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 中勁風(132) / 勁風(121)
   2. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 超巨岩(7431) / 大巨岩(3568) / 中巨岩(127) / 巨岩(119)
- 範圍技（臨界敵數 2）：
   1. [S] 3 or more enemies within 8m (or any pack that must be stunned): cast Holy (Holy III from Lv82) → 神聖(139)
   2. [S] 2 enemies and the pack is dangerous or must be stunned: Holy for the stun only → 神聖(139)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 中勁風(132) / 勁風(121)
- 爆發：
   1. [S] Presence of Mind on cooldown (2 min); at Lv92+ it also grants 3 Glare IV charges → 神速詠唱(136)
   2. [S] Assize on cooldown (40s) as damage + heal; delay only to line up healing or multi-target value → 法令(3571)
- 資源：
   1. [S] Spend Lilies as heals when healing is needed; dump Lilies in downtime and finish partial sets before the figh… → 安慰之心(16531)
   2. [S] Hold Thin Air for MP-costing heals and Raise; do not spend it on damage spells unless MP is tight → 無中生有(7430)

**WHM.w6：Lv66–71** 神祝禱 (7432, Lv66) shield, 全大赦 (7433, Lv70) boosts Medica/Medica II/Cure III.
- 單體：
   1. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 中勁風(132) / 勁風(121)
   2. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 超巨岩(7431) / 大巨岩(3568) / 中巨岩(127) / 巨岩(119)
- 範圍技（臨界敵數 2）：
   1. [S] 3 or more enemies within 8m (or any pack that must be stunned): cast Holy (Holy III from Lv82) → 神聖(139)
   2. [S] 2 enemies and the pack is dangerous or must be stunned: Holy for the stun only → 神聖(139)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 中勁風(132) / 勁風(121)
- 爆發：
   1. [S] Presence of Mind on cooldown (2 min); at Lv92+ it also grants 3 Glare IV charges → 神速詠唱(136)
   2. [S] Assize on cooldown (40s) as damage + heal; delay only to line up healing or multi-target value → 法令(3571)
- 資源：
   1. [S] Spend Lilies as heals when healing is needed; dump Lilies in downtime and finish partial sets before the figh… → 安慰之心(16531)
   2. [S] Hold Thin Air for MP-costing heals and Raise; do not spend it on damage spells unless MP is tight → 無中生有(7430)

**WHM.w7：Lv72–79** 天輝 (Dia, 16532) replaces 勁風 line and 閃耀 (Glare, 16533) replaces 超巨岩 at Lv72; 苦難之心 (16535, Lv74, Blood Lily); 狂喜之心 (16534, Lv76).
- 單體：
   1. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 天輝(16532) / 中勁風(132) / 勁風(121)
   2. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 閃耀(16533) / 超巨岩(7431) / 大巨岩(3568) / 中巨岩(127) / 巨岩(119)
- 範圍技（臨界敵數 2）：
   1. [S] 3 or more enemies within 8m (or any pack that must be stunned): cast Holy (Holy III from Lv82) → 神聖(139)
   2. [S] 2 enemies and the pack is dangerous or must be stunned: Holy for the stun only → 神聖(139)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 天輝(16532) / 中勁風(132) / 勁風(121)
- 爆發：
   1. [S] Presence of Mind on cooldown (2 min); at Lv92+ it also grants 3 Glare IV charges → 神速詠唱(136)
   2. [S] Assize on cooldown (40s) as damage + heal; delay only to line up healing or multi-target value → 法令(3571)
   3. [S] Afflatus Misery under raid buffs when Blood Lily is full; use before starting a new Lily set so Blood Lily do… → 苦難之心(16535)
- 資源：
   1. [S] Spend Lilies as heals when healing is needed; dump Lilies in downtime and finish partial sets before the figh… → 安慰之心(16531) / 狂喜之心(16534)
   2. [S] Hold Thin Air for MP-costing heals and Raise; do not spend it on damage spells unless MP is tight → 無中生有(7430)

**WHM.w8：Lv80–91** 節制 (16536, Lv80), 閃灼 (Glare III, 25859) and 大神聖 (Holy III, 25860) at Lv82, 水流幕 (25861, Lv86), 禮儀之鈴 (25862, Lv90). Trait 489 (Lv85) raises heal potencies.
- 單體：
   1. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 天輝(16532) / 中勁風(132) / 勁風(121)
   2. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 閃灼(25859) / 閃耀(16533) / 超巨岩(7431) / 大巨岩(3568) / 中巨岩(127) / 巨岩(119)
- 範圍技（臨界敵數 2）：
   1. [S] 3 or more enemies within 8m (or any pack that must be stunned): cast Holy (Holy III from Lv82) → 大神聖(25860) / 神聖(139)
   2. [S] 2 enemies and the pack is dangerous or must be stunned: Holy for the stun only → 大神聖(25860) / 神聖(139)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 天輝(16532) / 中勁風(132) / 勁風(121)
- 爆發：
   1. [S] Presence of Mind on cooldown (2 min); at Lv92+ it also grants 3 Glare IV charges → 神速詠唱(136)
   2. [S] Assize on cooldown (40s) as damage + heal; delay only to line up healing or multi-target value → 法令(3571)
   3. [S] Afflatus Misery under raid buffs when Blood Lily is full; use before starting a new Lily set so Blood Lily do… → 苦難之心(16535)
- 資源：
   1. [S] Spend Lilies as heals when healing is needed; dump Lilies in downtime and finish partial sets before the figh… → 安慰之心(16531) / 狂喜之心(16534)
   2. [S] Hold Thin Air for MP-costing heals and Raise; do not spend it on damage spells unless MP is tight → 無中生有(7430)

**WHM.w9：Lv92–95** 閃颯 (Glare IV, 37009, instant 640) from Lv92 via 神速詠唱 (3 charges of 閃颯預備, trait 623). Trait 651 (Lv94) raises Dia, Misery and Glare III potency.
- 單體：
   1. [S] Sacred Sight stacks (閃颯預備) from Presence of Mind are up: cast the instant 640-potency Glare IV → 閃颯(37009)
   2. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 天輝(16532) / 中勁風(132) / 勁風(121)
   3. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 閃灼(25859) / 閃耀(16533) / 超巨岩(7431) / 大巨岩(3568) / 中巨岩(127) / 巨岩(119)
- 範圍技（臨界敵數 2）：
   1. [S] 3 or more enemies within 8m (or any pack that must be stunned): cast Holy (Holy III from Lv82) → 大神聖(25860) / 神聖(139)
   2. [S] 2 enemies and the pack is dangerous or must be stunned: Holy for the stun only → 大神聖(25860) / 神聖(139)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 天輝(16532) / 中勁風(132) / 勁風(121)
- 爆發：
   1. [S] Presence of Mind on cooldown (2 min); at Lv92+ it also grants 3 Glare IV charges → 神速詠唱(136)
   2. [S] Assize on cooldown (40s) as damage + heal; delay only to line up healing or multi-target value → 法令(3571)
   3. [S] Afflatus Misery under raid buffs when Blood Lily is full; use before starting a new Lily set so Blood Lily do… → 苦難之心(16535)
- 資源：
   1. [S] Spend Lilies as heals when healing is needed; dump Lilies in downtime and finish partial sets before the figh… → 安慰之心(16531) / 狂喜之心(16534)
   2. [S] Hold Thin Air for MP-costing heals and Raise; do not spend it on damage spells unless MP is tight → 無中生有(7430)

**WHM.w10：Lv96–100** 醫養 (Medica III, 37010, Lv96) replaces 醫濟; 神名 gets 2 charges at Lv98; 神愛撫 (37011, Lv100) after 節制 (trait 626).
- 單體：
   1. [S] Sacred Sight stacks (閃颯預備) from Presence of Mind are up: cast the instant 640-potency Glare IV → 閃颯(37009)
   2. [S] DoT missing or about to fall off on the boss/long-lived target: refresh the DoT → 天輝(16532) / 中勁風(132) / 勁風(121)
   3. [S] Otherwise cast the best available Stone/Glare filler (hard-cast; Glare III from Lv82 is 1.5s) → 閃灼(25859) / 閃耀(16533) / 超巨岩(7431) / 大巨岩(3568) / 中巨岩(127) / 巨岩(119)
- 範圍技（臨界敵數 2）：
   1. [S] 3 or more enemies within 8m (or any pack that must be stunned): cast Holy (Holy III from Lv82) → 大神聖(25860) / 神聖(139)
   2. [S] 2 enemies and the pack is dangerous or must be stunned: Holy for the stun only → 大神聖(25860) / 神聖(139)
- 維持：
   1. [S] Keep the DoT on a boss; on trash, apply while the tank gathers, then switch to filler → 天輝(16532) / 中勁風(132) / 勁風(121)
- 爆發：
   1. [S] Presence of Mind on cooldown (2 min); at Lv92+ it also grants 3 Glare IV charges → 神速詠唱(136)
   2. [S] Assize on cooldown (40s) as damage + heal; delay only to line up healing or multi-target value → 法令(3571)
   3. [S] Afflatus Misery under raid buffs when Blood Lily is full; use before starting a new Lily set so Blood Lily do… → 苦難之心(16535)
- 資源：
   1. [S] Spend Lilies as heals when healing is needed; dump Lilies in downtime and finish partial sets before the figh… → 安慰之心(16531) / 狂喜之心(16534)
   2. [S] Hold Thin Air for MP-costing heals and Raise; do not spend it on damage spells unless MP is tight → 無中生有(7430)

### MRD 斧術士（class，6 個區間）

**MRD.b1：Lv1–3** Start of class: 重劈 (31, 150) is the only attack; no stance or role action yet. Tank Mastery trait (防護精通) gives the 20% damage reduction.
- 單體：
   1. [S] otherwise 重劈 (combo starter); also the opener of every combo → 重劈(31)

**MRD.b2：Lv4–5** 凶殘裂 (37, Lv4): Heavy Swing -> Maim loop 200 per GCD.
- 單體：
   1. [S] combo.last 重劈: 凶殘裂 (combo 250 vs 100 uncombo) → 凶殘裂(37)
   2. [S] otherwise 重劈 (combo starter); also the opener of every combo → 重劈(31)

**MRD.b3：Lv6–9** 狂暴 (38, Lv6) 3-stack crit+direct hit buff, 鐵壁 (7531, Lv8).
- 單體：
   1. [S] combo.last 重劈: 凶殘裂 (combo 250 vs 100 uncombo) → 凶殘裂(37)
   2. [S] otherwise 重劈 (combo starter); also the opener of every combo → 重劈(31)
- 爆發：
   1. [I] use 狂暴 only if the fight lasts >=15 s → 狂暴(38)
   2. [S] keep 狂暴 on cooldown (3 stacks, 15 s, weaponskills guaranteed critical + direct hit); no downside at this level → 狂暴(38)

**MRD.b4：Lv10–14** 超壓斧 (41, Lv10) AoE; 守護 (48, Lv10) stance; 下踢 (7540, Lv12).
- 單體：
   1. [S] combo.last 重劈: 凶殘裂 (combo 250 vs 100 uncombo) → 凶殘裂(37)
   2. [S] otherwise 重劈 (combo starter); also the opener of every combo → 重劈(31)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies within 5 y: 超壓斧 instead of the single-target combo (Lv10-25, no Storm's Path yet) → 超壓斧(41)
- 爆發：
   1. [I] use 狂暴 only if the fight lasts >=15 s → 狂暴(38)
   2. [S] keep 狂暴 on cooldown (3 stacks, 15 s, weaponskills guaranteed critical + direct hit); no downside at this level → 狂暴(38)

**MRD.b5：Lv15–25** 飛斧 (46, Lv15) ranged pull; 挑釁 (7533, Lv15); 插言 (7538, Lv18); 雪仇 (7535, Lv22).
- 單體：
   1. [S] combo.last 重劈: 凶殘裂 (combo 250 vs 100 uncombo) → 凶殘裂(37)
   2. [S] otherwise 重劈 (combo starter); also the opener of every combo → 重劈(31)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies within 5 y: 超壓斧 instead of the single-target combo (Lv10-25, no Storm's Path yet) → 超壓斧(41)
- 爆發：
   1. [I] use 狂暴 only if the fight lasts >=15 s → 狂暴(38)
   2. [S] keep 狂暴 on cooldown (3 stacks, 15 s, weaponskills guaranteed critical + direct hit); no downside at this level → 狂暴(38)

**MRD.b6：Lv26–30** 暴風斬 (42, Lv26): 3-step loop 260 per GCD; 戰慄 (40, Lv30).
- 單體：
   1. [S] combo.last 凶殘裂: 暴風斬 (380 in combo; heals 250 on success) → 暴風斬(42)
   2. [S] combo.last 重劈: 凶殘裂 (combo 250 vs 100 uncombo) → 凶殘裂(37)
   3. [S] otherwise 重劈 (combo starter); also the opener of every combo → 重劈(31)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies within 5 y: 超壓斧 (Lv26+; with Storm's Path the loop is 260) → 超壓斧(41)
- 爆發：
   1. [I] use 狂暴 only if the fight lasts >=15 s → 狂暴(38)
   2. [S] keep 狂暴 on cooldown (3 stacks, 15 s, weaponskills guaranteed critical + direct hit); no downside at this level → 狂暴(38)

### WAR 戰士（job，15 個區間）

**WAR.b1：Lv30–34** Job change at 30: no new GCD vs the class (戰慄 (40) was already in the class list at Lv30); 親疏自行 (7548, Lv32).
- 單體：
   1. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   2. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   3. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies within 5 y: 超壓斧 combo starter (then 秘銀暴風) → 超壓斧(41)
- 爆發：
   1. [S] Lv6+: 狂暴 on cooldown (3 stacks, 15 s, guaranteed crit + direct hit, extends 戰場風暴 10 s from Lv40) → 狂暴(38)

**WAR.b2：Lv35–39** Beast Gauge: Maim +10, Storm's Path +20 (trait Lv35); 原初之魂 (49, Lv35, 50 gauge, 330); 復仇 (44, Lv38).
- 單體：
   1. [S] 原初之魂 when gauge >=50 and 狂暴 is up (spend while the buff covers it) → 原初之魂(49)
   2. [S] 原初之魂 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 原初之魂(49)
   3. [S] 原初之魂 before 凶殘裂 would overcap (gauge >=91) → 原初之魂(49)
   4. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   5. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   6. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies within 5 y: 超壓斧 combo starter (then 秘銀暴風) → 超壓斧(41)
- 爆發：
   1. [S] Lv6+: 狂暴 on cooldown (3 stacks, 15 s, guaranteed crit + direct hit, extends 戰場風暴 10 s from Lv40) → 狂暴(38)
- 資源：
   1. [S] 原初之魂 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 原初之魂(49)

**WAR.b3：Lv40–49** 秘銀暴風 (16462, Lv40): AoE combo 100/140 that grants 戰場風暴 (狂暴 extends it 10 s); 死鬥 (43, Lv42); 鋼鐵旋風 (51, Lv45) 160 per target AoE spender; 退避 (7537, Lv48).
- 單體：
   1. [S] 原初之魂 when gauge >=50 and 狂暴 is up (spend while the buff covers it) → 原初之魂(49)
   2. [S] 原初之魂 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 原初之魂(49)
   3. [S] 原初之魂 before 凶殘裂 would overcap (gauge >=91) → 原初之魂(49)
   4. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   5. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   6. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 2）：
   1. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   2. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
   3. [S] Lv45-53: 3+ enemies and gauge >=50: 鋼鐵旋風 over 原初之魂 → 鋼鐵旋風(51)
   4. [S] 2+ enemies within 5 y: 超壓斧 (110, raises enmity) combo starter → 超壓斧(41)
- 維持：
   1. [I] Lv40-49 single target: do not detour into Overpower -> Mythril Tempest only for 戰場風暴; the buff comes only fro… → (行為規則)
- 爆發：
   1. [S] Lv6+: 狂暴 on cooldown (3 stacks, 15 s, guaranteed crit + direct hit, extends 戰場風暴 10 s from Lv40) → 狂暴(38)
- 資源：
   1. [S] 原初之魂 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 原初之魂(49)

**WAR.b4：Lv50–53** 暴風碎 (45, Lv50): Storm's Eye combo finisher (380, +10 gauge) grants 戰場風暴; 戰嚎 (52, Lv50): +50 gauge, 2 charges.
- 單體：
   1. [S] 原初之魂 when gauge >=50 and 狂暴 is up (spend while the buff covers it) → 原初之魂(49)
   2. [S] 原初之魂 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 原初之魂(49)
   3. [S] 原初之魂 before 凶殘裂 would overcap (gauge >=91) → 原初之魂(49)
   4. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   5. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
   6. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   7. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   8. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 3）：
   1. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   2. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
   3. [S] Lv45-53: 3+ enemies and gauge >=50: 鋼鐵旋風 over 原初之魂 → 鋼鐵旋風(51)
   4. [S] 3+ enemies within 5 y: 超壓斧 combo starter (then 秘銀暴風) → 超壓斧(41)
- 維持：
   1. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   2. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
- 爆發：
   1. [S] Lv6+: 狂暴 on cooldown (3 stacks, 15 s, guaranteed crit + direct hit, extends 戰場風暴 10 s from Lv40) → 狂暴(38)
- 資源：
   1. [S] Infuriate at 2 charges and gauge <=50: press now → 戰嚎(52)
   2. [S] Lv50+: 戰嚎 (Infuriate, +50 gauge, 2 charges) when gauge <=50 and inside the burst window or at 2 charges; do n… → 戰嚎(52)
   3. [S] 原初之魂 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 原初之魂(49)

**WAR.b5：Lv54–59** 原初之魂 becomes 裂石飛環 (3549, Lv54, 520); 原初的直覺 (3551, Lv56); 泰然自若 (3552, Lv58).
- 單體：
   1. [S] 裂石飛環 when gauge >=50 and 狂暴 is up (spend while the buff covers it) → 裂石飛環(3549)
   2. [S] 裂石飛環 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 裂石飛環(3549)
   3. [S] 裂石飛環 before 凶殘裂 would overcap (gauge >=91) → 裂石飛環(3549)
   4. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   5. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
   6. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   7. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   8. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 4）：
   1. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   2. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
   3. [I] Lv54-59: 4+ enemies and gauge >=50: 鋼鐵旋風 over 裂石飛環 → 鋼鐵旋風(51)
   4. [S] 3+ enemies within 5 y: 超壓斧 combo starter (then 秘銀暴風) → 超壓斧(41)
- 維持：
   1. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   2. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
- 爆發：
   1. [S] Lv6+: 狂暴 on cooldown (3 stacks, 15 s, guaranteed crit + direct hit, extends 戰場風暴 10 s from Lv40) → 狂暴(38)
- 資源：
   1. [S] Infuriate at 2 charges and gauge <=50: press now → 戰嚎(52)
   2. [S] Lv50+: 戰嚎 (Infuriate, +50 gauge, 2 charges) when gauge <=50 and inside the burst window or at 2 charges; do n… → 戰嚎(52)
   3. [S] 裂石飛環 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 裂石飛環(3549)

**WAR.b6：Lv60–63** 鋼鐵旋風 becomes 地毀人亡 (3550, Lv60, 180); 猛攻 (7386, Lv62).
- 單體：
   1. [S] 裂石飛環 when gauge >=50 and 狂暴 is up (spend while the buff covers it) → 裂石飛環(3549)
   2. [S] 裂石飛環 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 裂石飛環(3549)
   3. [S] 裂石飛環 before 凶殘裂 would overcap (gauge >=91) → 裂石飛環(3549)
   4. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   5. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
   6. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   7. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   8. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 3）：
   1. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   2. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
   3. [S] Lv60-93: 3+ enemies and gauge >=50: 地毀人亡 over 裂石飛環 → 地毀人亡(3550)
   4. [S] 3+ enemies within 5 y: 超壓斧 combo starter (then 秘銀暴風) → 超壓斧(41)
- 維持：
   1. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   2. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
- 爆發：
   1. [S] Lv6+: 狂暴 on cooldown (3 stacks, 15 s, guaranteed crit + direct hit, extends 戰場風暴 10 s from Lv40) → 狂暴(38)
   2. [S] Lv62+: 猛攻 inside the burst window (150 potency oGCD, also a gap closer) → 猛攻(7386)
   3. [S] Lv62+: 猛攻 charges at max: use one now (also usable to close distance) → 猛攻(7386)
- 資源：
   1. [S] Infuriate at 2 charges and gauge <=50: press now → 戰嚎(52)
   2. [S] Lv50+: 戰嚎 (Infuriate, +50 gauge, 2 charges) when gauge <=50 and inside the burst window or at 2 charges; do n… → 戰嚎(52)
   3. [S] 裂石飛環 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 裂石飛環(3549)

**WAR.b7：Lv64–69** 動亂 (7387, Lv64) 400 oGCD on 30 s; trait Lv66: 裂石飛環/地毀人亡 hits cut 戰嚎 recharge 5 s; 擺脫 (7388, Lv68).
- 單體：
   1. [S] 裂石飛環 when gauge >=50 and 狂暴 is up (spend while the buff covers it) → 裂石飛環(3549)
   2. [S] 裂石飛環 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 裂石飛環(3549)
   3. [S] 裂石飛環 before 凶殘裂 would overcap (gauge >=91) → 裂石飛環(3549)
   4. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   5. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
   6. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   7. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   8. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 3）：
   1. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   2. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
   3. [S] Lv60-93: 3+ enemies and gauge >=50: 地毀人亡 over 裂石飛環 → 地毀人亡(3550)
   4. [S] 3+ enemies within 5 y: 超壓斧 combo starter (then 秘銀暴風) → 超壓斧(41)
- 維持：
   1. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   2. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
- 爆發：
   1. [S] Lv6+: 狂暴 on cooldown (3 stacks, 15 s, guaranteed crit + direct hit, extends 戰場風暴 10 s from Lv40) → 狂暴(38)
   2. [S] Lv64+: 動亂 on cooldown (400 potency, 420 from Lv94); no gauge cost → 動亂(7387)
   3. [S] Lv62+: 猛攻 inside the burst window (150 potency oGCD, also a gap closer) → 猛攻(7386)
   4. [S] Lv62+: 猛攻 charges at max: use one now (also usable to close distance) → 猛攻(7386)
- 資源：
   1. [S] Infuriate at 2 charges and gauge <=50: press now → 戰嚎(52)
   2. [S] Lv50+: 戰嚎 (Infuriate, +50 gauge, 2 charges) when gauge <=50 and inside the burst window or at 2 charges; do n… → 戰嚎(52)
   3. [S] 裂石飛環 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 裂石飛環(3549)

**WAR.b8：Lv70–71** 狂暴 becomes 原初的解放 (7389, Lv70): free 裂石飛環/地毀人亡 with guaranteed crit + direct hit, +10 s 戰場風暴.
- 單體：
   1. [S] Inner Release active: 裂石飛環 for free (any gauge; 3 stacks, each guaranteed critical + direct hit) → 裂石飛環(3549)
   2. [S] 裂石飛環 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 裂石飛環(3549)
   3. [S] 裂石飛環 before 凶殘裂 would overcap (gauge >=91) → 裂石飛環(3549)
   4. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   5. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
   6. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   7. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   8. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 3）：
   1. [S] Inner Release active and 3+ enemies: 地毀人亡 (free) instead of 裂石飛環 → 地毀人亡(3550)
   2. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   3. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
   4. [S] Lv60-93: 3+ enemies and gauge >=50: 地毀人亡 over 裂石飛環 → 地毀人亡(3550)
   5. [S] 3+ enemies within 5 y: 超壓斧 combo starter (then 秘銀暴風) → 超壓斧(41)
- 維持：
   1. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   2. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
- 爆發：
   1. [S] Lv70+: 原初的解放 on cooldown, ideally right after refreshing 戰場風暴 (it adds 10 s and unlocks 蠻荒崩裂 from Lv90) → 原初的解放(7389)
   2. [S] Lv64+: 動亂 on cooldown (400 potency, 420 from Lv94); no gauge cost → 動亂(7387)
   3. [S] Lv62+: 猛攻 inside the burst window (150 potency oGCD, also a gap closer) → 猛攻(7386)
   4. [S] Lv62+: 猛攻 charges at max: use one now (also usable to close distance) → 猛攻(7386)
- 資源：
   1. [S] Infuriate at 2 charges and gauge <=50: press now → 戰嚎(52)
   2. [S] Lv50+: 戰嚎 (Infuriate, +50 gauge, 2 charges) when gauge <=50 and inside the burst window or at 2 charges; do n… → 戰嚎(52)
   3. [S] 裂石飛環 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 裂石飛環(3549)

**WAR.b9：Lv72–79** 戰嚎 also grants 原初的混沌 (Nascent Chaos, Lv72): 地毀人亡 becomes 混沌旋風 (16463, 200); Lv74: 秘銀暴風 combo also gives +20 gauge; 原初的勇猛 / Nascent Flash (16464, Lv76).
- 單體：
   1. [S] Inner Release active: 裂石飛環 for free (any gauge; 3 stacks, each guaranteed critical + direct hit) → 裂石飛環(3549)
   2. [S] 裂石飛環 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 裂石飛環(3549)
   3. [S] 裂石飛環 before 凶殘裂 would overcap (gauge >=91) → 裂石飛環(3549)
   4. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   5. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
   6. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   7. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   8. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 2）：
   1. [S] Lv72-79: 原初的混沌 active, gauge >=50 and 2+ enemies: 混沌旋風 → 地毀人亡(3550)
   2. [S] Inner Release active and 3+ enemies: 地毀人亡 (free) instead of 裂石飛環 → 地毀人亡(3550)
   3. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   4. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
   5. [S] Lv60-93: 3+ enemies and gauge >=50: 地毀人亡 over 裂石飛環 → 地毀人亡(3550)
- 維持：
   1. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   2. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
- 爆發：
   1. [S] Lv70+: 原初的解放 on cooldown, ideally right after refreshing 戰場風暴 (it adds 10 s and unlocks 蠻荒崩裂 from Lv90) → 原初的解放(7389)
   2. [S] Lv64+: 動亂 on cooldown (400 potency, 420 from Lv94); no gauge cost → 動亂(7387)
   3. [S] Lv62+: 猛攻 inside the burst window (150 potency oGCD, also a gap closer) → 猛攻(7386)
   4. [S] Lv62+: 猛攻 charges at max: use one now (also usable to close distance) → 猛攻(7386)
- 資源：
   1. [S] Infuriate at 2 charges and gauge <=50: press now → 戰嚎(52)
   2. [S] Lv50+: 戰嚎 (Infuriate, +50 gauge, 2 charges) when gauge <=50 and inside the burst window or at 2 charges; do n… → 戰嚎(52)
   3. [S] 裂石飛環 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 裂石飛環(3549)

**WAR.b10：Lv80–81** 狂魂 (16465, Lv80, 660): with 原初的混沌, 裂石飛環 becomes Inner Chaos, always crit + direct hit and not an IR stack.
- 單體：
   1. [S] Lv80+: 原初的混沌 (Nascent Chaos) active and gauge >=50: 狂魂 (Inner Chaos, always crit + direct hit; does not use a… → 裂石飛環(3549)
   2. [S] Inner Release active: 裂石飛環 for free (any gauge; 3 stacks, each guaranteed critical + direct hit) → 裂石飛環(3549)
   3. [S] 裂石飛環 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 裂石飛環(3549)
   4. [S] 裂石飛環 before 凶殘裂 would overcap (gauge >=91) → 裂石飛環(3549)
   5. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   6. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
   7. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   8. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   9. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 4）：
   1. [S] Lv80+: 原初的混沌 active, gauge >=50 and 4+ enemies: 混沌旋風 instead of 狂魂 → 地毀人亡(3550)
   2. [S] Inner Release active and 3+ enemies: 地毀人亡 (free) instead of 裂石飛環 → 地毀人亡(3550)
   3. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   4. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
   5. [S] Lv60-93: 3+ enemies and gauge >=50: 地毀人亡 over 裂石飛環 → 地毀人亡(3550)
- 維持：
   1. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   2. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
- 爆發：
   1. [S] Lv70+: 原初的解放 on cooldown, ideally right after refreshing 戰場風暴 (it adds 10 s and unlocks 蠻荒崩裂 from Lv90) → 原初的解放(7389)
   2. [S] Lv64+: 動亂 on cooldown (400 potency, 420 from Lv94); no gauge cost → 動亂(7387)
   3. [S] Lv62+: 猛攻 inside the burst window (150 potency oGCD, also a gap closer) → 猛攻(7386)
   4. [S] Lv62+: 猛攻 charges at max: use one now (also usable to close distance) → 猛攻(7386)
- 資源：
   1. [S] Infuriate at 2 charges and gauge <=50: press now → 戰嚎(52)
   2. [S] Lv50+: 戰嚎 (Infuriate, +50 gauge, 2 charges) when gauge <=50 and inside the burst window or at 2 charges; do n… → 戰嚎(52)
   3. [S] 裂石飛環 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 裂石飛環(3549)

**WAR.b11：Lv82–89** 原初的直覺 becomes 原初的血氣 (Bloodwhetting, 25751, Lv82); Lv84 potency (Heavy Swing 200, Maim 300, Storm's Path/Eye 440) and Equilibrium regen; 群山隆起 (Orogeny, 25752, Lv86); Lv88 猛攻 3 charges.
- 單體：
   1. [S] Lv80+: 原初的混沌 (Nascent Chaos) active and gauge >=50: 狂魂 (Inner Chaos, always crit + direct hit; does not use a… → 裂石飛環(3549)
   2. [S] Inner Release active: 裂石飛環 for free (any gauge; 3 stacks, each guaranteed critical + direct hit) → 裂石飛環(3549)
   3. [S] 裂石飛環 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 裂石飛環(3549)
   4. [S] 裂石飛環 before 凶殘裂 would overcap (gauge >=91) → 裂石飛環(3549)
   5. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   6. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
   7. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   8. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   9. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 3）：
   1. [S] Lv86+: 3+ enemies: 群山隆起 instead of 動亂 (shared timer) → 群山隆起(25752)
   2. [S] Lv80+: 原初的混沌 active, gauge >=50 and 4+ enemies: 混沌旋風 instead of 狂魂 → 地毀人亡(3550)
   3. [S] Inner Release active and 3+ enemies: 地毀人亡 (free) instead of 裂石飛環 → 地毀人亡(3550)
   4. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   5. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
- 維持：
   1. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   2. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
- 爆發：
   1. [S] Lv70+: 原初的解放 on cooldown, ideally right after refreshing 戰場風暴 (it adds 10 s and unlocks 蠻荒崩裂 from Lv90) → 原初的解放(7389)
   2. [S] Lv64+: 動亂 on cooldown (400 potency, 420 from Lv94); no gauge cost → 動亂(7387)
   3. [S] Lv62+: 猛攻 inside the burst window (150 potency oGCD, also a gap closer) → 猛攻(7386)
   4. [S] Lv88+: 猛攻 at 3 charges: use one now → 猛攻(7386)
- 資源：
   1. [S] Infuriate at 2 charges and gauge <=50: press now → 戰嚎(52)
   2. [S] Lv50+: 戰嚎 (Infuriate, +50 gauge, 2 charges) when gauge <=50 and inside the burst window or at 2 charges; do n… → 戰嚎(52)
   3. [S] 裂石飛環 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 裂石飛環(3549)

**WAR.b12：Lv90–91** 蠻荒崩裂 (25753, Lv90): after 原初的解放 a 700 potency leap, always crit + direct hit.
- 單體：
   1. [S] Lv90+: 蠻荒崩裂 right after 原初的解放 (hold at most 30 s; it leaps, so stand in melee range) → 蠻荒崩裂(25753)
   2. [S] Lv80+: 原初的混沌 (Nascent Chaos) active and gauge >=50: 狂魂 (Inner Chaos, always crit + direct hit; does not use a… → 裂石飛環(3549)
   3. [S] Inner Release active: 裂石飛環 for free (any gauge; 3 stacks, each guaranteed critical + direct hit) → 裂石飛環(3549)
   4. [S] 裂石飛環 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 裂石飛環(3549)
   5. [S] 裂石飛環 before 凶殘裂 would overcap (gauge >=91) → 裂石飛環(3549)
   6. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   7. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
   8. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   9. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   10. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 3）：
   1. [S] Lv86+: 3+ enemies: 群山隆起 instead of 動亂 (shared timer) → 群山隆起(25752)
   2. [S] Lv80+: 原初的混沌 active, gauge >=50 and 4+ enemies: 混沌旋風 instead of 狂魂 → 地毀人亡(3550)
   3. [S] Inner Release active and 3+ enemies: 地毀人亡 (free) instead of 裂石飛環 → 地毀人亡(3550)
   4. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   5. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
- 維持：
   1. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   2. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
- 爆發：
   1. [S] Lv70+: 原初的解放 on cooldown, ideally right after refreshing 戰場風暴 (it adds 10 s and unlocks 蠻荒崩裂 from Lv90) → 原初的解放(7389)
   2. [S] Lv90+: 蠻荒崩裂 right after 原初的解放 (hold at most 30 s; it leaps, so stand in melee range) → 蠻荒崩裂(25753)
   3. [S] Lv64+: 動亂 on cooldown (400 potency, 420 from Lv94); no gauge cost → 動亂(7387)
   4. [S] Lv62+: 猛攻 inside the burst window (150 potency oGCD, also a gap closer) → 猛攻(7386)
- 資源：
   1. [S] Infuriate at 2 charges and gauge <=50: press now → 戰嚎(52)
   2. [S] Lv50+: 戰嚎 (Infuriate, +50 gauge, 2 charges) when gauge <=50 and inside the burst window or at 2 charges; do n… → 戰嚎(52)
   3. [S] 裂石飛環 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 裂石飛環(3549)

**WAR.b13：Lv92–95** 復仇 becomes 戮罪 (Damnation, 36923, Lv92: 40%, regen afterwards); Lv94 potencies (Heavy Swing 240, Maim 340, Storm's Path/Eye 500, Fell Cleave 580, Upheaval 420).
- 單體：
   1. [S] Lv90+: 蠻荒崩裂 right after 原初的解放 (hold at most 30 s; it leaps, so stand in melee range) → 蠻荒崩裂(25753)
   2. [S] Lv80+: 原初的混沌 (Nascent Chaos) active and gauge >=50: 狂魂 (Inner Chaos, always crit + direct hit; does not use a… → 裂石飛環(3549)
   3. [S] Inner Release active: 裂石飛環 for free (any gauge; 3 stacks, each guaranteed critical + direct hit) → 裂石飛環(3549)
   4. [S] 裂石飛環 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 裂石飛環(3549)
   5. [S] 裂石飛環 before 凶殘裂 would overcap (gauge >=91) → 裂石飛環(3549)
   6. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   7. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
   8. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   9. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   10. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 3）：
   1. [S] Lv86+: 3+ enemies: 群山隆起 instead of 動亂 (shared timer) → 群山隆起(25752)
   2. [S] Lv80+: 原初的混沌 active, gauge >=50 and 4+ enemies: 混沌旋風 instead of 狂魂 → 地毀人亡(3550)
   3. [S] Lv94+: Inner Release active and 4+ enemies: 地毀人亡 (free) → 地毀人亡(3550)
   4. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   5. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
- 維持：
   1. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   2. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
- 爆發：
   1. [S] Lv70+: 原初的解放 on cooldown, ideally right after refreshing 戰場風暴 (it adds 10 s and unlocks 蠻荒崩裂 from Lv90) → 原初的解放(7389)
   2. [S] Lv90+: 蠻荒崩裂 right after 原初的解放 (hold at most 30 s; it leaps, so stand in melee range) → 蠻荒崩裂(25753)
   3. [S] Lv64+: 動亂 on cooldown (400 potency, 420 from Lv94); no gauge cost → 動亂(7387)
   4. [S] Lv62+: 猛攻 inside the burst window (150 potency oGCD, also a gap closer) → 猛攻(7386)
- 資源：
   1. [S] Infuriate at 2 charges and gauge <=50: press now → 戰嚎(52)
   2. [S] Lv50+: 戰嚎 (Infuriate, +50 gauge, 2 charges) when gauge <=50 and inside the burst window or at 2 charges; do n… → 戰嚎(52)
   3. [S] 裂石飛環 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 裂石飛環(3549)

**WAR.b14：Lv96–99** 原初的解放 now builds 原初的搏動 (Burgeoning Fury) from each Fell Cleave/Decimate; 3 stacks give 原初的怒震 (36924, 700 AoE oGCD); IR window is 6 GCDs, 3 of them Fell Cleave.
- 單體：
   1. [S] Lv90+: 蠻荒崩裂 right after 原初的解放 (hold at most 30 s; it leaps, so stand in melee range) → 蠻荒崩裂(25753)
   2. [S] Lv80+: 原初的混沌 (Nascent Chaos) active and gauge >=50: 狂魂 (Inner Chaos, always crit + direct hit; does not use a… → 裂石飛環(3549)
   3. [S] Inner Release active: 裂石飛環 for free (any gauge; 3 stacks, each guaranteed critical + direct hit) → 裂石飛環(3549)
   4. [S] 裂石飛環 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 裂石飛環(3549)
   5. [S] 裂石飛環 before 凶殘裂 would overcap (gauge >=91) → 裂石飛環(3549)
   6. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   7. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
   8. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   9. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   10. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 3）：
   1. [S] Lv86+: 3+ enemies: 群山隆起 instead of 動亂 (shared timer) → 群山隆起(25752)
   2. [S] Lv80+: 原初的混沌 active, gauge >=50 and 4+ enemies: 混沌旋風 instead of 狂魂 → 地毀人亡(3550)
   3. [S] Lv94+: Inner Release active and 4+ enemies: 地毀人亡 (free) → 地毀人亡(3550)
   4. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   5. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
- 維持：
   1. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   2. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
- 爆發：
   1. [S] Lv70+: 原初的解放 on cooldown, ideally right after refreshing 戰場風暴 (it adds 10 s and unlocks 蠻荒崩裂 from Lv90) → 原初的解放(7389)
   2. [S] Lv90+: 蠻荒崩裂 right after 原初的解放 (hold at most 30 s; it leaps, so stand in melee range) → 蠻荒崩裂(25753)
   3. [S] Lv96+: 原初的怒震預備 (3 Burgeoning Fury): 原初的怒震 oGCD right after the three IR Fell Cleaves/Decimates → 原初的解放(7389)
   4. [S] Lv64+: 動亂 on cooldown (400 potency, 420 from Lv94); no gauge cost → 動亂(7387)
- 資源：
   1. [S] Infuriate at 2 charges and gauge <=50: press now → 戰嚎(52)
   2. [S] Lv50+: 戰嚎 (Infuriate, +50 gauge, 2 charges) when gauge <=50 and inside the burst window or at 2 charges; do n… → 戰嚎(52)
   3. [S] 裂石飛環 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 裂石飛環(3549)

**WAR.b15：Lv100–100** 盡毀 (36925, Lv100): 780 potency GCD that follows 蠻荒崩裂 within 20 s.
- 單體：
   1. [S] Lv100: 盡毀預備 (after Primal Rend, 20 s): 盡毀 → 蠻荒崩裂(25753)
   2. [S] Lv90+: 蠻荒崩裂 right after 原初的解放 (hold at most 30 s; it leaps, so stand in melee range) → 蠻荒崩裂(25753)
   3. [S] Lv80+: 原初的混沌 (Nascent Chaos) active and gauge >=50: 狂魂 (Inner Chaos, always crit + direct hit; does not use a… → 裂石飛環(3549)
   4. [S] Inner Release active: 裂石飛環 for free (any gauge; 3 stacks, each guaranteed critical + direct hit) → 裂石飛環(3549)
   5. [S] 裂石飛環 before 暴風斬/暴風碎 would overcap (gauge >=81 and combo at step 3) → 裂石飛環(3549)
   6. [S] 裂石飛環 before 凶殘裂 would overcap (gauge >=91) → 裂石飛環(3549)
   7. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   8. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
   9. [S] combo.last 凶殘裂: 暴風斬 (380/440/500; +20 gauge from Lv35) → 暴風斬(42)
   10. [S] combo.last 重劈: 凶殘裂 → 凶殘裂(37)
   11. [S] otherwise 重劈 (combo starter) → 重劈(31)
- 範圍技（臨界敵數 3）：
   1. [S] Lv86+: 3+ enemies: 群山隆起 instead of 動亂 (shared timer) → 群山隆起(25752)
   2. [S] Lv80+: 原初的混沌 active, gauge >=50 and 4+ enemies: 混沌旋風 instead of 狂魂 → 地毀人亡(3550)
   3. [S] Lv94+: Inner Release active and 4+ enemies: 地毀人亡 (free) → 地毀人亡(3550)
   4. [S] AoE: 秘銀暴風 also refreshes 戰場風暴 (30 s each, cap 60 s); no separate Storm's Eye is needed (behavior note, empty … → (行為規則)
   5. [S] combo.last 超壓斧: 秘銀暴風 (140 in combo; grants 戰場風暴; +20 gauge from Lv74) → 秘銀暴風(16462)
- 維持：
   1. [S] Lv50+: 戰場風暴 is absent and the combo is at step 3: 暴風碎 instead of 暴風斬 (Storm's Eye grants the 10% buff) → 暴風碎(45)
   2. [S] Lv50+: at combo step 3 and 戰場風暴 has <=15 s left (refresh window 7-15 s, never above 31 s): 暴風碎 → 暴風碎(45)
- 爆發：
   1. [S] Lv70+: 原初的解放 on cooldown, ideally right after refreshing 戰場風暴 (it adds 10 s and unlocks 蠻荒崩裂 from Lv90) → 原初的解放(7389)
   2. [S] Lv90+: 蠻荒崩裂 right after 原初的解放 (hold at most 30 s; it leaps, so stand in melee range) → 蠻荒崩裂(25753)
   3. [S] Lv100: 盡毀預備 (after Primal Rend, 20 s): 盡毀 → 蠻荒崩裂(25753)
   4. [S] Lv96+: 原初的怒震預備 (3 Burgeoning Fury): 原初的怒震 oGCD right after the three IR Fell Cleaves/Decimates → 原初的解放(7389)
- 資源：
   1. [S] Infuriate at 2 charges and gauge <=50: press now → 戰嚎(52)
   2. [S] Lv50+: 戰嚎 (Infuriate, +50 gauge, 2 charges) when gauge <=50 and inside the burst window or at 2 charges; do n… → 戰嚎(52)
   3. [S] 裂石飛環 on gauge >=50 when no better use is pending (gauge does not expire; hold only for a coming burst window) → 裂石飛環(3549)

### GLA 劍術士（class，6 個區間）

**GLA.b1：Lv1–3** 先鋒劍 (9) is the only GCD; 戰逃反應 (20) arrives at Lv2. Passive 防護精通 (20% less damage) from Lv1.
- 單體：
   1. [I] only GCD available → 先鋒劍(9)
- 爆發：
   1. [S] Fight or Flight is ready and the target will live long enough to use the 20 s window (late-weave it after a G… → 戰逃反應(20)

**GLA.b2：Lv4–5** 暴亂劍 (15, Lv4) becomes the combo second step (combo from 先鋒劍).
- 單體：
   1. [I] previous GCD was 先鋒劍 and the combo window is open → 暴亂劍(15)
   2. [I] otherwise start the combo → 先鋒劍(9)
- 爆發：
   1. [S] Fight or Flight is ready and the target will live long enough to use the 20 s window (late-weave it after a G… → 戰逃反應(20)

**GLA.b3：Lv6–9** 日全蝕 (7381, Lv6) AoE with enmity; 鐵壁 (7531, Lv8) first mitigation.
- 單體：
   1. [I] previous GCD was 先鋒劍 → 暴亂劍(15)
   2. [I] otherwise → 先鋒劍(9)
- 範圍技（臨界敵數 2）：
   1. [I] 2+ enemies in range 5 around me (at least 3 if holding combo for a boss add) → 日全蝕(7381)
   2. [S] only 1-2 enemies remain → 先鋒劍(9)
- 爆發：
   1. [S] Fight or Flight is ready and the target will live long enough to use the 20 s window (late-weave it after a G… → 戰逃反應(20)

**GLA.b4：Lv10–17** 盾牌猛擊 (16, stun GCD) and 鋼鐵信念 (28, tank stance) at Lv10; 下踢 (7540) Lv12; 投盾 (24, ranged pull) and 挑釁 (7533) Lv15. Tank toolkit starts.
- 單體：
   1. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   2. [S] otherwise → 先鋒劍(9)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies in range 5 → 日全蝕(7381)
- 爆發：
   1. [S] Fight or Flight is ready and the target will live long enough to use the 20 s window (late-weave it after a G… → 戰逃反應(20)

**GLA.b5：Lv18–25** 插言 (7538, Lv18) interrupt and 雪仇 (7535, Lv22) party-wide enemy damage reduction.
- 單體：
   1. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   2. [S] otherwise → 先鋒劍(9)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies in range 5 → 日全蝕(7381)
- 爆發：
   1. [S] Fight or Flight is ready and the target will live long enough to use the 20 s window (late-weave it after a G… → 戰逃反應(20)

**GLA.b6：Lv26–30** 戰女神之怒 (21, Lv26) finishes the combo. Class cap is 30; Paladin takes over at 30 with 深奧之靈.
- 單體：
   1. [S] previous GCD was 暴亂劍 → 戰女神之怒(21)
   2. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   3. [S] otherwise → 先鋒劍(9)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies in range 5 → 日全蝕(7381)
   2. [I] 2 enemies and I am not mid-combo, or enmity on the second enemy is lost → 日全蝕(7381)
- 爆發：
   1. [S] Fight or Flight is ready and the target will live long enough to use the 20 s window (late-weave it after a G… → 戰逃反應(20)

### PGL 格鬥士（class，7 個區間）

**PGL.b1：Lv1–3** Only 連擊 (53, Bootshine) at Lv1. Passive 疾風迅雷 (5% faster GCD/auto-attack).
- 單體：
   1. [I] only GCD → 連擊(53)

**PGL.b2：Lv4–5** 正拳 (54, True Strike, Lv4) as the Raptor step. Forms: 連擊 -> 盜龍身形 -> 正拳 -> 猛虎身形; the Coeurl step arrives at Lv6.
- 單體：
   1. [S] Raptor form (盜龍身形) → 正拳(54)
   2. [S] Opo-opo form or no form → 連擊(53)

**PGL.b3：Lv6–14** 崩拳 (56, Snap Punch, Lv6) finishes the three-form cycle (flank +60). 內丹 (7541, Lv8), 掃腿 (7863, Lv10), 浴血 (7542, Lv12) role actions.
- 單體：
   1. [S] Opo-opo step (no form or Opo-opo form): Bootshine, guaranteed critical in Opo-opo form → 連擊(53)
   2. [S] Raptor step (盜龍身形): True Strike → 正拳(54)
   3. [S] Coeurl step (猛虎身形): Snap Punch (flank positional +60) → 崩拳(56)
   4. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 連擊(53)
- 爆發：
   1. [I] no burst cooldowns exist at this level → (行為規則)

**PGL.b4：Lv15–17** 鐵山鬥氣 (36940, Steeled Meditation) and 鐵山靠 (25761, Steel Peak, 180, needs 5 chakra and combat) at Lv15 via quest. Chakra only from Meditation at this level (the crit-chakra trait is Lv38).
- 單體：
   1. [S] Opo-opo step (no form or Opo-opo form): Bootshine, guaranteed critical in Opo-opo form → 連擊(53)
   2. [S] Raptor step (盜龍身形): True Strike → 正拳(54)
   3. [S] Coeurl step (猛虎身形): Snap Punch (flank positional +60) → 崩拳(56)
   4. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 連擊(53)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with Steel Peak in a weave slot (single target); never let chakra sit… → 鐵山靠(25761)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 鐵山鬥氣(36940)

**PGL.b5：Lv18–25** 雙掌打 (61, Twin Snakes, Lv18): Raptor gainer that grants 盜龍功力 so the next 正拳 is 460 instead of 260. 疾風迅雷 rises to 10% (Lv20). 牽制 (7549, Lv22).
- 單體：
   1. [S] Opo-opo step (no form or Opo-opo form): Bootshine, guaranteed critical in Opo-opo form → 連擊(53)
   2. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   3. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   4. [S] Coeurl step (猛虎身形): Snap Punch (flank positional +60) → 崩拳(56)
   5. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 連擊(53)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with Steel Peak in a weave slot (single target); never let chakra sit… → 鐵山靠(25761)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 鐵山鬥氣(36940)

**PGL.b6：Lv26–29** 破壞神衝 (62, Arm of the Destroyer, Lv26): self-centered AoE 110 (120 from Opo-opo form), grants 盜龍身形.
- 單體：
   1. [S] Opo-opo step (no form or Opo-opo form): Bootshine, guaranteed critical in Opo-opo form → 連擊(53)
   2. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   3. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   4. [S] Coeurl step (猛虎身形): Snap Punch (flank positional +60) → 崩拳(56)
   5. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 連擊(53)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [I] Raptor step in an AoE loop before Lv45: the single-target Raptor step (True Strike / Twin Snakes) keeps the f… → 雙掌打(61)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with Steel Peak in a weave slot (single target); never let chakra sit… → 鐵山靠(25761)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 鐵山鬥氣(36940)

**PGL.b7：Lv30–30** 破碎拳 (66, Demolish, Lv30, class cap): Coeurl gainer from the rear, grants 2 stacks of 猛虎功力 that the next two 崩拳 spend. Monk (Lv30+) takes over with 地烈勁 (Rockbreaker).
- 單體：
   1. [S] Opo-opo step (no form or Opo-opo form): Bootshine, guaranteed critical in Opo-opo form → 連擊(53)
   2. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   3. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   4. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 崩拳(56)
   5. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   6. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 連擊(53)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [I] Raptor step in an AoE loop before Lv45: the single-target Raptor step (True Strike / Twin Snakes) keeps the f… → 雙掌打(61)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with Steel Peak in a weave slot (single target); never let chakra sit… → 鐵山靠(25761)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 鐵山鬥氣(36940)

### LNC 槍術士（class，4 個區間）

**LNC.b1：Lv1–3** Class start: only 精準刺 (75).
- 單體：
   1. [I] Only GCD available → 精準刺(75)

**LNC.b2：Lv4–17** 貫通刺 (78, Lv4, combo from 75) forms the 2-hit combo; 龍劍 (83, Lv6) guarantees a crit and heals; role actions 內丹 (Lv8), 掃腿 (Lv10), 浴血 (Lv12); 貫穿尖 (90, Lv15, ranged filler, quest-gated).
- 單體：
   1. [S] Previous GCD was 精準刺 and the combo window is open → 貫通刺(78)
   2. [S] Otherwise start the combo → 精準刺(75)
- 爆發：
   1. [S] Life Surge right before the combo finisher (貫通刺) whenever ready → 龍劍(83)

**LNC.b3：Lv18–25** 開膛槍 (87, Lv18, combo from 75) is the buffing 2-hit combo (sets the +10% 龍槍 buff per the Balance); 牽制 (7549, Lv22).
- 單體：
   1. [S] Previous GCD was 精準刺 and the 龍槍 buff is missing or about to lapse → 開膛槍(87)
   2. [I] Same step but buff has <=5s left (refresh before it can lapse) → 開膛槍(87)
   3. [S] Previous GCD was 精準刺, buff healthy → 貫通刺(78)
   4. [S] Otherwise start the combo → 精準刺(75)
- 爆發：
   1. [S] Life Surge with 貫通刺 (the Balance keeps it on Vorpal Thrust until Full Thrust exists) → 龍劍(83)

**LNC.b4：Lv26–30** 直刺 (84, Lv26, 3rd hit after 貫通刺, combo 380 potency). Class cap is Lv30; 猛槍 (85, Lv30, quest-gated 65975) appears in the LNC sheet but is a DRG action in practice.
- 單體：
   1. [S] Previous GCD was 貫通刺 → 直刺(84)
   2. [S] Previous GCD was 精準刺 and the 龍槍 buff is missing or <=7.5s → 開膛槍(87)
   3. [I] Same step, buff <=7.5s left → 開膛槍(87)
   4. [S] Previous GCD was 精準刺, buff healthy → 貫通刺(78)
   5. [S] Otherwise start the combo → 精準刺(75)
- 維持：
   1. [R] Refresh 牽制 / use 浴血 / 內丹 as in earlier bracket → 內丹(7541)
- 爆發：
   1. [S] Life Surge on 直刺 (now the strongest finisher) → 龍劍(83)

### ACN 巴術士（class，6 個區間）

**ACN.b1：Lv1–5** Start of class (Summoner-style kit; the TC sheet lists NO Bio on the Arcanist, contrary to the old Bio/Ruin/Physick kit): 毀滅 (163, 240 potency, 1.5s cast, MP 300), 卡邦庫爾召喚 (25798, Lv2, pet), 守護之光 (25799, Lv2, 30s shield worth 20% max HP, 60s), 醫術 (16230, Lv4, …
- 單體：
   1. [S] Always: Ruin as often as possible → 毀滅(163)
- 維持：
   1. [S] Carbuncle not out (out of combat or after death) → 卡邦庫爾召喚(25798)

**ACN.b2：Lv6–9** 乙太蓄能 (25800, Lv6, 60s): 15s of +50 potency on 毀滅/中毀滅/大毀滅 and grants 紅寶石的奧秘 (Lv15 trait adds 黃寶石, Lv22 adds 綠寶石). 紅寶石召喚 (25802): instant GCD, 400 potency fire hit, 2 stacks of 火屬性乙太. 寶石耀 (25883, 2.5s cast) spends one stack. 昏亂 (7560, Lv8).
- 單體：
   1. [S] Ruby attunement stacks left: cast 寶石耀 → 寶石耀(25883)
   2. [S] 紅寶石的奧秘 present: summon Ruby → 紅寶石召喚(25802)
   3. [S] Otherwise Ruin → 毀滅(163)
- 維持：
   1. [S] Carbuncle absent → 卡邦庫爾召喚(25798)
- 爆發：
   1. [S] 乙太蓄能 on cooldown, in combat with Carbuncle out → 乙太蓄能(25800)

**ACN.b3：Lv10–14** 吸取能量 (16508, Lv10, 60s, 200 potency, grants 2 乙太超流 stacks) and 潰爛爆發 (181, 340 potency oGCD, spends a stack). 催眠 (25880, Lv10), 復生 (173, Lv12, 8s cast), 醒夢 (7562, Lv14).
- 單體：
   1. [S] Stacks / arcanum rules as ACN.b2 → 寶石耀(25883)
   2. [S] 紅寶石的奧秘 present → 紅寶石召喚(25802)
   3. [S] Otherwise Ruin → 毀滅(163)
- 爆發：
   1. [S] 吸取能量 on cooldown → 吸取能量(16508)
   2. [S] Spend every 乙太超流 stack with 潰爛爆發 (oGCD weave) → 潰爛爆發(181)
- 資源：
   1. [I] Aetherflow value → 吸取能量(16508)
   2. [R] Lucid Dreaming when MP is low (Lv14) → 醒夢(7562)

**ACN.b4：Lv15–21** 黃寶石召喚 (25803, Lv15, quest-gated 66639): 400 potency earth hit, 4 stacks of 土屬性乙太. Trait 466 (Lv15): 乙太蓄能 also grants 黃寶石的奧秘. Trait 66 (Lv20): damage x1.1. 即刻詠唱 (7561, Lv18).
- 單體：
   1. [S] Attunement stacks present (fire or earth) → 寶石耀(25883)
   2. [S] Earth stacks present → 寶石耀(25883)
   3. [S] Arcanum present: Ruby then Topaz → 紅寶石召喚(25802) / 黃寶石召喚(25803)
   4. [S] Otherwise Ruin → 毀滅(163)
- 爆發：
   1. [S] 乙太蓄能 on cooldown; 吸取能量 on cooldown; 潰爛爆發 to spend stacks → 乙太蓄能(25800)
- 資源：
   1. [S] Fester with stacks → 潰爛爆發(181)

**ACN.b5：Lv22–25** 綠寶石召喚 (25804, Lv22): 400 potency wind hit, 4 stacks of 風屬性乙太; trait 467 grants all three arcana per 乙太蓄能. Order of use is now Ruby, Topaz, Emerald (each spent before the next).
- 單體：
   1. [S] Spend current attunement (fire, earth or wind) → 寶石耀(25883)
   2. [S] Spend earth/wind stacks → 寶石耀(25883)
   3. [S] Spend wind stacks → 寶石耀(25883)
   4. [S] Next arcanum: Ruby -> Topaz -> Emerald → 紅寶石召喚(25802) / 黃寶石召喚(25803) / 綠寶石召喚(25804)
   5. [S] Otherwise Ruin → 毀滅(163)
- 爆發：
   1. [S] 乙太蓄能 / 吸取能量 on cooldown → 乙太蓄能(25800)
- 資源：
   1. [S] Fester with stacks → 潰爛爆發(181)

**ACN.b6：Lv26–30** 迸裂 (16511, Lv26, AoE 100 potency, MP 300) and 寶石輝 (25884, Lv26): AoE counterpart of 寶石耀. Lv30: 毀滅 -> 中毀滅 (172, 270 potency, quest-gated 65997); class cap 30, job change to SMN/SCH.
- 單體：
   1. [S] Spend attunement (fire / earth / wind) → 寶石耀(25883)
   2. [S] Spend attunement (earth) → 寶石耀(25883)
   3. [S] Spend attunement (fire) → 寶石耀(25883)
   4. [S] Arcanum available: Ruby -> Topaz -> Emerald → 紅寶石召喚(25802) / 黃寶石召喚(25803) / 綠寶石召喚(25804)
   5. [I] Lv30+ with the job quest: Ruin II (270 > 240) → 中毀滅(172) / 毀滅(163)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies within 5 of the target, attunement stacks left → 寶石輝(25884)
   2. [S] 3+ enemies, no stacks → 迸裂(16511)
- 爆發：
   1. [S] 乙太蓄能 / 吸取能量 / 潰爛爆發 as ACN.b5 → 乙太蓄能(25800)
- 資源：
   1. [R] Lucid Dreaming at low MP; Outburst/Ruin cost 3 MP-units each → 醒夢(7562)

### ROG 雙劍士（class，6 個區間）

**ROG.b1：Lv1–3** Class start: 雙刃旋 (2240, Lv1); 殘影 (2241, Lv2) is a 20s shield on a 120s cooldown. Only one damage GCD exists.
- 單體：
   1. [I] always → 雙刃旋(2240)

**ROG.b2：Lv4–7** 絕風 (2242, Lv4) adds the second combo step after 雙刃旋.
- 單體：
   1. [S] combo.last is 雙刃旋 → 絕風(2242)
   2. [S] otherwise (combo not running or expired) → 雙刃旋(2240)

**ROG.b3：Lv8–14** Role actions arrive: 內丹 (7541, Lv8), 隱遁 (2245, Lv10), 掃腿 (7863, Lv10), 浴血 (7542, Lv12). Trait Lv14 reduces fall damage only. No new damage GCD.
- 單體：
   1. [S] combo.last is 雙刃旋 (two-step loop) → 絕風(2242)
   2. [S] otherwise → 雙刃旋(2240)

**ROG.b4：Lv15–17** 飛刀 (2247, Lv15, ranged GCD, 20 yalm) and 奪取 (2248, Lv15, 150 potency + 5% damage-taken debuff for 20s, 120s recast) arrive. Both have quest unlock links.
- 單體：
   1. [S] combo.last is 雙刃旋 → 絕風(2242)
   2. [S] otherwise → 雙刃旋(2240)
- 爆發：
   1. [S] Mug off cooldown while in melee range → 奪取(2248)

**ROG.b5：Lv18–25** 攻其不備 (2258, Lv18): 300 potency (400 from the rear), 60s recast, usable only from 隱遁, +10% damage taken by target for 15s. 牽制 (7549, Lv22, role).
- 單體：
   1. [S] combo.last is 雙刃旋 → 絕風(2242)
   2. [S] otherwise → 雙刃旋(2240)
- 爆發：
   1. [S] Mug off cooldown → 奪取(2248)

**ROG.b6：Lv26–30** 旋風刃 (2255, Lv26) becomes the combo finisher after 絕風 and is the main damage jump; it has a rear-positional bonus (sheet text). At Lv30 the class ends; 血雨飛花 (Lv38) and all AoE belong to NIN only.
- 單體：
   1. [S] combo.last is 絕風 → 旋風刃(2255)
   2. [S] combo.last is 雙刃旋 → 絕風(2242)
   3. [S] otherwise → 雙刃旋(2240)
- 範圍技（臨界敵數 —）：
   1. [S] Lv<=30: no AoE ability exists → 雙刃旋(2240)
- 爆發：
   1. [S] Mug off cooldown → 奪取(2248)

### PLD 騎士（job，14 個區間）

**PLD.b1：Lv30–34** Paladin at Lv30 gains 深奧之靈 (29). Otherwise identical to GLA Lv26-29 (the class file covers actions below 30); 親疏自行 (7548, Lv32) is a role action. Single-target loop is the 3-step 先鋒劍-暴亂劍-戰女神之怒 combo.
- 單體：
   1. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   2. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   3. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies in range 5 → 日全蝕(7381)
- 爆發：
   1. [S] Fight or Flight is ready and the target will live long enough to use the 20 s window (late-weave it after a G… → 戰逃反應(20)
   2. [S] Spirits Within (Lv30) on cooldown, inside and outside the burst window → 償贖劍(25747) / 深奧之靈(29)

**PLD.b2：Lv35–44** 忠義精通 (Lv35 trait) adds the Oath gauge (+5 per landed auto-attack) and 盾陣 (3542); 預警 (17, Lv38); 日珥斬 (16457, Lv40) AoE combo second step; 保護 (27) arrives Lv45 (next bracket).
- 單體：
   1. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   2. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   3. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 2）：
   1. [S] previous GCD was 日全蝕 and 2+ enemies → 日珥斬(16457)
   2. [S] 2+ enemies and no AoE combo running → 日全蝕(7381)
- 爆發：
   1. [S] Fight or Flight is ready and the target will live long enough to use the 20 s window (late-weave it after a G… → 戰逃反應(20)
   2. [S] Spirits Within (Lv30) on cooldown, inside and outside the burst window → 償贖劍(25747) / 深奧之靈(29)
- 資源：
   1. [R] Oath gauge is capped or about to cap while no pull needs it: spend 50 on Sheltron instead of wasting auto-att… → 盾陣(3542)

**PLD.b3：Lv45–53** 保護 (27, Lv45), 退避 (7537, Lv48), 厄運流轉 (23, Lv50 Circle of Scorn), 神聖領域 (30, Lv50), 壁壘 (22, Lv52).
- 單體：
   1. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   2. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   3. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 2）：
   1. [S] previous GCD was 日全蝕 and 2+ enemies → 日珥斬(16457)
   2. [S] 2+ enemies → 日全蝕(7381)
- 維持：
   1. [I] Circle of Scorn DoT is carried by the cooldown itself; no separate refresh → 厄運流轉(23)
- 爆發：
   1. [S] Fight or Flight is ready and the target will live long enough to use the 20 s window (late-weave it after a G… → 戰逃反應(20)
   2. [S] Spirits Within (Lv30) on cooldown, inside and outside the burst window → 償贖劍(25747) / 深奧之靈(29)
   3. [S] Circle of Scorn (Lv50) on cooldown → 厄運流轉(23)

**PLD.b4：Lv54–59** 瀝血劍 (3538, Lv54, Goring Blade): 戰逃反應 now also grants 瀝血劍預備 (30 s), a 700-potency GCD that does not break combo. 聖光幕簾 (3540, Lv56), 深仁厚澤 (3541, Lv58) and the MP trait 騎士精神 (暴亂劍 and 深奧之靈 restore MP). 壁壘 etc. from b3.
- 單體：
   1. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   2. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   3. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 2）：
   1. [S] previous GCD was 日全蝕 and 2+ enemies → 日珥斬(16457)
   2. [S] 2+ enemies → 日全蝕(7381)
- 爆發：
   1. [S] inside Fight or Flight with 瀝血劍預備: press Goring Blade on the first free GCD; it does not break the combo, so … → 瀝血劍(3538)
   2. [S] Fight or Flight is ready and the target will live long enough to use the 20 s window (late-weave it after a G… → 戰逃反應(20)
   3. [S] Spirits Within (Lv30) on cooldown, inside and outside the burst window → 償贖劍(25747) / 深奧之靈(29)
   4. [S] Circle of Scorn (Lv50) on cooldown → 厄運流轉(23)

**PLD.b5：Lv60–63** 戰女神之怒 becomes 王權劍 (3539, Lv60, combo potency 360). 干預 (7382, Lv62). 深奧之靈 now also restores MP (decode).
- 單體：
   1. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   2. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   3. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 2）：
   1. [S] previous GCD was 日全蝕 and 2+ enemies → 日珥斬(16457)
   2. [S] 2+ enemies → 日全蝕(7381)
- 爆發：
   1. [S] Goring Blade inside the FoF window → 瀝血劍(3538)
   2. [S] Fight or Flight is ready and the target will live long enough to use the 20 s window (late-weave it after a G… → 戰逃反應(20)
   3. [S] Spirits Within (Lv30) on cooldown, inside and outside the burst window → 償贖劍(25747) / 深奧之靈(29)
   4. [S] Circle of Scorn (Lv50) on cooldown → 厄運流轉(23)

**PLD.b6：Lv64–67** 神聖魔法精通 (Lv64 trait): all spell MP costs halved and casts are not interrupted by damage; 聖靈 (7384, Lv64) spell. Completing 王權劍 grants 神聖魔法效果提高 (30 s): the next 聖靈 is instant with +100 potency. 調停 (16461, Lv66, 2 charges) gap-closer.
- 單體：
   1. [S] 神聖魔法效果提高 (Divine Might, from a completed Royal Authority combo) is up: spend it on Holy Spirit (instant, rang… → 聖靈(7384)
   2. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   3. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   4. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 2）：
   1. [S] previous GCD was 日全蝕 and 2+ enemies → 日珥斬(16457)
   2. [S] 2+ enemies → 日全蝕(7381)
- 爆發：
   1. [S] inside Fight or Flight: Goring Blade, then two Royal Authority combos each with a Divine Might Holy Spirit → 瀝血劍(3538)
   2. [S] Intervene (Lv66): use both charges inside the FoF window; outside it only to regain melee range → 調停(16461)
   3. [S] Fight or Flight is ready and the target will live long enough to use the 20 s window (late-weave it after a G… → 戰逃反應(20)
   4. [S] Spirits Within (Lv30) on cooldown, inside and outside the burst window → 償贖劍(25747) / 深奧之靈(29)

**PLD.b7：Lv68–71** 安魂祈禱 (7383, Lv68, Requiescat): 320 potency, grants 4 stacks (30 s): spell casts become instant and Holy Spirit 600 potency. 武裝戍衛 (7385, Lv70).
- 單體：
   1. [S] 神聖魔法效果提高 (Divine Might, from a completed Royal Authority combo) is up: spend it on Holy Spirit (instant, rang… → 聖靈(7384)
   2. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   3. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   4. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 2）：
   1. [S] previous GCD was 日全蝕 and 2+ enemies → 日珥斬(16457)
   2. [S] 2+ enemies → 日全蝕(7381)
- 爆發：
   1. [S] Requiescat immediately after Fight or Flight so the 4 spells land inside the window → 安魂祈禱(7383)
   2. [S] spend Requiescat stacks on Holy Spirit (one stack each) → 聖靈(7384)
   3. [S] Goring Blade inside FoF → 瀝血劍(3538)
   4. [S] Intervene x2 inside FoF → 調停(16461)
- 資源：
   1. [S] spend Divine Might before pressing Requiescat: when both are active a Holy Spirit consumes Divine Might (400)… → 聖靈(7384)

**PLD.b8：Lv72–75** 聖環 (16458, Lv72, Holy Circle) AoE spell; 日珥斬 combo now restores MP and grants 神聖魔法效果提高 (Divine Might) for AoE; 盾陣 duration 6 s (Lv74).
- 單體：
   1. [S] 神聖魔法效果提高 (Divine Might, from a completed Royal Authority combo) is up: spend it on Holy Spirit (instant, rang… → 聖靈(7384)
   2. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   3. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   4. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 2）：
   1. [S] Divine Might or Requiescat up and 2+ enemies: Holy Circle (instant, potency 250 under Divine Might / 350 unde… → 聖環(16458)
   2. [S] previous GCD was 日全蝕 and 2+ enemies → 日珥斬(16457)
   3. [S] 2+ enemies → 日全蝕(7381)
- 爆發：
   1. [S] Requiescat in the FoF window; spend 4 stacks on Holy Spirit (single target) or Holy Circle (AoE) → 安魂祈禱(7383)
   2. [S] Requiescat stacks -> Holy Spirit → 聖靈(7384)
   3. [S] Goring Blade in FoF → 瀝血劍(3538)
   4. [S] Intervene x2 in FoF → 調停(16461)

**PLD.b9：Lv76–79** 贖罪劍 (16460, Lv76) chain Atonement -> Supplication (36918) -> Sepulchre (36919): Royal Authority combo completion grants 贖罪劍預備 (trait 忠義之劍). Also 贖罪劍 chain restores MP.
- 單體：
   1. [S] 神聖魔法效果提高 (Divine Might, from a completed Royal Authority combo) is up: spend it on Holy Spirit (instant, rang… → 聖靈(7384)
   2. [S] 贖罪劍預備 is up (granted by completing Royal Authority, 30 s): press Atonement; it turns into Supplication then S… → 贖罪劍(16460)
   3. [S] 祈告劍預備 (Supplication ready): press the same button → 祈告劍(36918)
   4. [S] 葬送劍預備 (Sepulchre ready): press the same button → 葬送劍(36919)
   5. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   6. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   7. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 3）：
   1. [S] Holy Circle under Divine Might/Requiescat → 聖環(16458)
   2. [S] previous GCD was 日全蝕 → 日珥斬(16457)
   3. [S] 3+ enemies → 日全蝕(7381)
- 爆發：
   1. [S] Requiescat right after FoF; 4 stacks on Holy Spirit; plus Goring Blade and 3 filler GCDs (Holy Spirit with Di… → 安魂祈禱(7383)
   2. [S] Requiescat stacks -> Holy Spirit → 聖靈(7384)
   3. [S] Goring Blade in FoF → 瀝血劍(3538)
   4. [S] Intervene x2 in FoF → 調停(16461)
- 資源：
   1. [S] procs (Divine Might, Atonement chain) are spent before the next Royal Authority; outside burst they are spent… → (行為規則)

**PLD.b10：Lv80–85** 悔罪 (16459, Lv80) enters the Requiescat window (安魂祈禱 grants 悔罪預備). 聖盾陣 and 干預 enhancements (Lv82), spells heal 400 (Lv84), potency trait Lv84 (先鋒劍 200, 暴亂劍 140/300, 王權劍 140/400, 聖靈 350/450-DM/650-Req, 贖罪劍 400, 祈告劍 420, 葬送劍 440).
- 單體：
   1. [S] 神聖魔法效果提高 (Divine Might, from a completed Royal Authority combo) is up: spend it on Holy Spirit (instant, rang… → 聖靈(7384)
   2. [S] 贖罪劍預備 is up (granted by completing Royal Authority, 30 s): press Atonement; it turns into Supplication then S… → 贖罪劍(16460)
   3. [S] 祈告劍預備 (Supplication ready): press the same button → 祈告劍(36918)
   4. [S] 葬送劍預備 (Sepulchre ready): press the same button → 葬送劍(36919)
   5. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   6. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   7. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 3）：
   1. [S] Requiescat window with 悔罪預備: Confiteor on the first stack (AoE), then Holy Circle → 悔罪(16459)
   2. [S] Holy Circle under Divine Might/Requiescat → 聖環(16458)
   3. [S] previous GCD was 日全蝕 → 日珥斬(16457)
   4. [S] 3+ enemies → 日全蝕(7381)
- 爆發：
   1. [S] Requiescat right after FoF → 安魂祈禱(7383)
   2. [S] Confiteor (Lv80, 悔罪預備 from Requiescat, 1000 MP): replaces the first Holy Spirit of the Requiescat window; pot… → 悔罪(16459)
   3. [S] remaining Requiescat stacks -> Holy Spirit → 聖靈(7384)
   4. [S] Goring Blade in FoF → 瀝血劍(3538)

**PLD.b11：Lv86–89** 深奧之靈 becomes 償贖劍 (25747, Lv86): AoE 450 potency, restores MP. 聖光幕簾 heals 400 (Lv88/90).
- 單體：
   1. [S] 神聖魔法效果提高 (Divine Might, from a completed Royal Authority combo) is up: spend it on Holy Spirit (instant, rang… → 聖靈(7384)
   2. [S] 贖罪劍預備 is up (granted by completing Royal Authority, 30 s): press Atonement; it turns into Supplication then S… → 贖罪劍(16460)
   3. [S] 祈告劍預備 (Supplication ready): press the same button → 祈告劍(36918)
   4. [S] 葬送劍預備 (Sepulchre ready): press the same button → 葬送劍(36919)
   5. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   6. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   7. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 3）：
   1. [S] Confiteor (AoE) on first Requiescat stack → 悔罪(16459)
   2. [S] Holy Circle under Divine Might/Requiescat → 聖環(16458)
   3. [S] previous GCD was 日全蝕 → 日珥斬(16457)
   4. [S] 3+ enemies → 日全蝕(7381)
- 爆發：
   1. [S] Requiescat right after FoF → 安魂祈禱(7383)
   2. [S] Confiteor (Lv80, 悔罪預備 from Requiescat, 1000 MP): replaces the first Holy Spirit of the Requiescat window; pot… → 悔罪(16459)
   3. [S] remaining Requiescat stacks -> Holy Spirit → 聖靈(7384)
   4. [S] Goring Blade in FoF → 瀝血劍(3538)

**PLD.b12：Lv90–95** 信念之劍 (25748), 真理之劍 (25749), 英勇之劍 (25750) chain after 悔罪 (Lv90); 預警 becomes 極致防禦 (36920, Lv92); 技能威力提高II at Lv94 (先鋒劍 220, 暴亂劍 170/330, 王權劍 200/460, 聖靈 400/500-DM/700-Req, 贖罪劍 460, 祈告劍 500, 葬送劍 540, 悔罪 500/1000, 信念 260/760, 真理 380/880, 英勇 500/1000).
- 單體：
   1. [S] Lv94+: Sepulchre before Divine Might Holy Spirit (inside FoF first) → 葬送劍(36919)
   2. [S] 神聖魔法效果提高 (Divine Might, from a completed Royal Authority combo) is up: spend it on Holy Spirit (instant, rang… → 聖靈(7384)
   3. [S] 贖罪劍預備 is up (granted by completing Royal Authority, 30 s): press Atonement; it turns into Supplication then S… → 贖罪劍(16460)
   4. [S] 祈告劍預備 (Supplication ready): press the same button → 祈告劍(36918)
   5. [S] 葬送劍預備 (Sepulchre ready): press the same button → 葬送劍(36919)
   6. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   7. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   8. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 3）：
   1. [S] Confiteor then the chain (falloff 60% on secondary targets) → 悔罪(16459)
   2. [S] Holy Circle under Divine Might/Requiescat → 聖環(16458)
   3. [S] previous GCD was 日全蝕 → 日珥斬(16457)
   4. [S] 3+ enemies → 日全蝕(7381)
- 爆發：
   1. [S] Requiescat right after FoF → 安魂祈禱(7383)
   2. [S] Confiteor (Lv80, 悔罪預備 from Requiescat, 1000 MP): replaces the first Holy Spirit of the Requiescat window; pot… → 悔罪(16459)
   3. [S] Confiteor chain: after Confiteor use 信念之劍 -> 真理之劍 -> 英勇之劍 (each consumes one Requiescat stack; the button cha… → 信念之劍(25748) / 真理之劍(25749) / 英勇之劍(25750)
   4. [S] Goring Blade in FoF → 瀝血劍(3538)

**PLD.b13：Lv96–99** 安魂祈禱 becomes 絕對統治 (36921, Lv96, Imperator): AoE 580 (60% falloff), 4 stacks and 悔罪預備; recast 60 s on cd 12 (shares the Requiescat group).
- 單體：
   1. [S] Lv94+: Sepulchre before Divine Might Holy Spirit → 葬送劍(36919)
   2. [S] 神聖魔法效果提高 (Divine Might, from a completed Royal Authority combo) is up: spend it on Holy Spirit (instant, rang… → 聖靈(7384)
   3. [S] 贖罪劍預備 is up (granted by completing Royal Authority, 30 s): press Atonement; it turns into Supplication then S… → 贖罪劍(16460)
   4. [S] 祈告劍預備 (Supplication ready): press the same button → 祈告劍(36918)
   5. [S] 葬送劍預備 (Sepulchre ready): press the same button → 葬送劍(36919)
   6. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   7. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   8. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 3）：
   1. [S] Imperator is AoE by itself (580, 60% falloff): use at burst start on 2+ targets as on one → 絕對統治(36921)
   2. [S] Confiteor chain in AoE → 悔罪(16459)
   3. [S] Holy Circle → 聖環(16458)
   4. [S] previous GCD was 日全蝕 → 日珥斬(16457)
   5. [S] 3+ enemies → 日全蝕(7381)
- 爆發：
   1. [S] Imperator immediately after Fight or Flight (double-weave at 2.5 s GCD), before Confiteor → 絕對統治(36921)
   2. [S] Confiteor (Lv80, 悔罪預備 from Requiescat, 1000 MP): replaces the first Holy Spirit of the Requiescat window; pot… → 悔罪(16459)
   3. [S] Confiteor chain: after Confiteor use 信念之劍 -> 真理之劍 -> 英勇之劍 (each consumes one Requiescat stack; the button cha… → 信念之劍(25748) / 真理之劍(25749) / 英勇之劍(25750)
   4. [S] Goring Blade → 瀝血劍(3538)

**PLD.b14：Lv100–100** 英勇之劍 grants 榮耀之劍預備 (30 s): 榮耀之劍 (36922, Blade of Honor, 1000 potency AoE, 60% falloff) replaces Imperator's button after Blade of Valor. 英勇之劍 trait 效果提高 (Lv100).
- 單體：
   1. [S] Lv94+: Sepulchre before Divine Might Holy Spirit → 葬送劍(36919)
   2. [S] 神聖魔法效果提高 (Divine Might, from a completed Royal Authority combo) is up: spend it on Holy Spirit (instant, rang… → 聖靈(7384)
   3. [S] 贖罪劍預備 is up (granted by completing Royal Authority, 30 s): press Atonement; it turns into Supplication then S… → 贖罪劍(16460)
   4. [S] 祈告劍預備 (Supplication ready): press the same button → 祈告劍(36918)
   5. [S] 葬送劍預備 (Sepulchre ready): press the same button → 葬送劍(36919)
   6. [S] previous GCD was 暴亂劍 (combo finisher; Royal Authority 王權劍 from Lv60) → 王權劍(3539) / 戰女神之怒(21)
   7. [S] previous GCD was 先鋒劍 → 暴亂劍(15)
   8. [S] otherwise start the combo → 先鋒劍(9)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies: Total Eclipse -> Prominence, Holy Circle in place of Holy Spirit → 日全蝕(7381)
- 爆發：
   1. [S] Imperator after FoF → 絕對統治(36921)
   2. [S] Confiteor (Lv80, 悔罪預備 from Requiescat, 1000 MP): replaces the first Holy Spirit of the Requiescat window; pot… → 悔罪(16459)
   3. [S] Confiteor chain: after Confiteor use 信念之劍 -> 真理之劍 -> 英勇之劍 (each consumes one Requiescat stack; the button cha… → 信念之劍(25748) / 真理之劍(25749) / 英勇之劍(25750)
   4. [S] Blade of Honor (榮耀之劍預備) right after Blade of Valor → 榮耀之劍(36922)

### MNK 武僧（job，14 個區間）

**MNK.b1：Lv30–34** Monk adds 地烈勁 (70, Rockbreaker, Lv30, Coeurl AoE 150 -> Opo-opo form; needs 猛虎身形). Otherwise the PGL Lv30 kit: forms, 雙掌打/破碎拳 gainers, 鐵山靠. 親疏自行 (Lv32).
- 單體：
   1. [S] Opo-opo step (no form or Opo-opo form): Bootshine, guaranteed critical in Opo-opo form → 連擊(53)
   2. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   3. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   4. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 崩拳(56)
   5. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   6. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 連擊(53)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [I] Raptor step in an AoE loop before Lv45: the single-target Raptor step (True Strike / Twin Snakes) keeps the f… → 雙掌打(61)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with Steel Peak in a weave slot (single target); never let chakra sit… → 鐵山靠(25761)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 鐵山鬥氣(36940)

**MNK.b2：Lv35–39** 輕身步法 (25762, Thunderclap, Lv35, 2 charges) gap closer; trait 鬥氣累積提高 (Lv38): weaponskill crits grant 鬥氣 at 80% (chakra starts to flow in combat).
- 單體：
   1. [S] Opo-opo step (no form or Opo-opo form): Bootshine, guaranteed critical in Opo-opo form → 連擊(53)
   2. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   3. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   4. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 崩拳(56)
   5. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   6. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 連擊(53)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [I] Raptor step in an AoE loop before Lv45: the single-target Raptor step (True Strike / Twin Snakes) keeps the f… → 雙掌打(61)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with Steel Peak in a weave slot (single target); never let chakra sit… → 鐵山靠(25761)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 鐵山鬥氣(36940)
   3. [I] critical weaponskills now refill chakra (80%): keep Opo-opo skills flowing (Bootshine/Dragon Kick guaranteed … → 鐵山靠(25761)

**MNK.b3：Lv40–44** 空鳴拳 (25763, Howling Fist, Lv40, line AoE 100, chakra spender) and 空鳴鬥氣; 疾風迅雷 15% (GCD 2.125 s); 真言 (65, Lv42).
- 單體：
   1. [S] Opo-opo step (no form or Opo-opo form): Bootshine, guaranteed critical in Opo-opo form → 連擊(53)
   2. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   3. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   4. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 崩拳(56)
   5. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   6. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 連擊(53)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [I] Raptor step in an AoE loop before Lv45: the single-target Raptor step (True Strike / Twin Snakes) keeps the f… → 雙掌打(61)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with Steel Peak in a weave slot (single target); never let chakra sit… → 鐵山靠(25761)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 空鳴鬥氣(36941)
   3. [S] 2+ enemies in a line within 10 y: spend 5 chakra on Howling Fist (Lv74: Enlightenment) instead of the single-… → 空鳴拳(25763)

**MNK.b4：Lv45–49** 四面腳 (16473, Four-point Fury, Lv45): Raptor-form AoE 140 -> 猛虎身形; the AoE loop is now Arm of the Destroyer -> Four-point Fury -> Rockbreaker.
- 單體：
   1. [S] Opo-opo step (no form or Opo-opo form): Bootshine, guaranteed critical in Opo-opo form → 連擊(53)
   2. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   3. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   4. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 崩拳(56)
   5. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   6. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 連擊(53)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [S] Raptor step with enough enemies: Four-point Fury (140 in the TC sheet; S4 quotes 120) → 四面腳(16473)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with Steel Peak in a weave slot (single target); never let chakra sit… → 鐵山靠(25761)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 空鳴鬥氣(36941)
   3. [S] 2+ enemies in a line within 10 y: spend 5 chakra on Howling Fist (Lv74: Enlightenment) instead of the single-… → 空鳴拳(25763)

**MNK.b5：Lv50–53** 雙龍腳 (74, Dragon Kick, Lv50): Opo-opo gainer granting 魔猿功力 (next Bootshine 380). 震腳 (69, Perfect Balance, Lv50) 2 charges. 真北 (7546) Lv50. 演武 (4262, Form Shift, Lv52): GCD that grants 無相身形.
- 單體：
   1. [S] Opo-opo step (no form, Opo-opo form, or Formless Fist) and 魔猿功力 (Opo fury) is up: spender → 連擊(53)
   2. [S] Opo-opo step and no 魔猿功力: Dragon Kick (gainer, grants 魔猿功力 for the next Opo-opo spender) → 雙龍腳(74)
   3. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   4. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   5. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 崩拳(56)
   6. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   7. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 雙龍腳(74)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [S] Raptor step with enough enemies: Four-point Fury (140 in the TC sheet; S4 quotes 120) → 四面腳(16473)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with Steel Peak in a weave slot (single target); never let chakra sit… → 鐵山靠(25761)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 空鳴鬥氣(36941)
   3. [S] 2+ enemies in a line within 10 y: spend 5 chakra on Howling Fist (Lv74: Enlightenment) instead of the single-… → 空鳴拳(25763)
   4. [S] Perfect Balance (Lv50, 3 stacks, 20 s, 2 charges, 40 s) on cooldown when the next step is Opo-opo: spend its … → 震腳(69)

**MNK.b6：Lv54–59** 陰陽鬥氣斬 (3547, The Forbidden Chakra, Lv54, 310; 400 from Lv84) replaces 鐵山靠; 陰陽鬥氣 (36942) is the matching Meditation. Howling Fist stays the AoE spender.
- 單體：
   1. [S] 無相身形 (Formless Fist) is up: treat the next GCD as the Opo-opo step; always spend Formless Fist on Opo-opo GCDs → 雙龍腳(74) / 連擊(53)
   2. [S] Opo-opo step (no form, Opo-opo form, or Formless Fist) and 魔猿功力 (Opo fury) is up: spender → 連擊(53)
   3. [S] Opo-opo step and no 魔猿功力: Dragon Kick (gainer, grants 魔猿功力 for the next Opo-opo spender) → 雙龍腳(74)
   4. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   5. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   6. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 崩拳(56)
   7. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   8. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 雙龍腳(74)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [S] Raptor step with enough enemies: Four-point Fury (140 in the TC sheet; S4 quotes 120) → 四面腳(16473)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with The Forbidden Chakra in a weave slot (single target); never let … → 陰陽鬥氣斬(3547)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 陰陽鬥氣(36942)
   3. [S] 2+ enemies in a line within 10 y: spend 5 chakra on Howling Fist (Lv74: Enlightenment) instead of the single-… → 空鳴拳(25763)
   4. [S] Perfect Balance (Lv50, 3 stacks, 20 s, 2 charges, 40 s) on cooldown when the next step is Opo-opo: spend its … → 震腳(69)

**MNK.b7：Lv60–63** 必殺技 (25764, Masterful Blitz, Lv60): 3 Beast Chakra from 震腳 (trait Lv60) -> 蒼氣砲 (3 same, Lunar Nadi, 800), 爆裂腳 (3 different, Solar Nadi, 800), 翻天腳 (600), 鬥魂旋風腳 (both Nadi, 1200). Perfect Balance stops being a potency loss.
- 單體：
   1. [S] 無相身形 (Formless Fist) is up: treat the next GCD as the Opo-opo step; always spend Formless Fist on Opo-opo GCDs → 雙龍腳(74) / 連擊(53)
   2. [S] Opo-opo step (no form, Opo-opo form, or Formless Fist) and 魔猿功力 (Opo fury) is up: spender → 連擊(53)
   3. [S] Opo-opo step and no 魔猿功力: Dragon Kick (gainer, grants 魔猿功力 for the next Opo-opo spender) → 雙龍腳(74)
   4. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   5. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   6. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 崩拳(56)
   7. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   8. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 雙龍腳(74)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [S] Raptor step with enough enemies: Four-point Fury (140 in the TC sheet; S4 quotes 120) → 四面腳(16473)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 爆發：
   1. [S] Perfect Balance on cooldown; fit the Masterful Blitz inside Riddle of Fire when it exists (Lv68), otherwise o… → 震腳(69)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with The Forbidden Chakra in a weave slot (single target); never let … → 陰陽鬥氣斬(3547)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 陰陽鬥氣(36942)
   3. [S] 2+ enemies in a line within 10 y: spend 5 chakra on Howling Fist (Lv74: Enlightenment) instead of the single-… → 空鳴拳(25763)
   4. [S] Perfect Balance active with 3 stacks: spend them on three weaponskills chosen by Nadi plan (3x Opo-opo -> Lun… → 雙龍腳(74)

**MNK.b8：Lv64–67** 金剛極意 (7394, Riddle of Earth, Lv64): 20% mitigation 10 s and 金剛周天 (36944, Earth's Reply) party heal.
- 單體：
   1. [S] 無相身形 (Formless Fist) is up: treat the next GCD as the Opo-opo step; always spend Formless Fist on Opo-opo GCDs → 雙龍腳(74) / 連擊(53)
   2. [S] Opo-opo step (no form, Opo-opo form, or Formless Fist) and 魔猿功力 (Opo fury) is up: spender → 連擊(53)
   3. [S] Opo-opo step and no 魔猿功力: Dragon Kick (gainer, grants 魔猿功力 for the next Opo-opo spender) → 雙龍腳(74)
   4. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   5. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   6. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 崩拳(56)
   7. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   8. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 雙龍腳(74)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [S] Raptor step with enough enemies: Four-point Fury (140 in the TC sheet; S4 quotes 120) → 四面腳(16473)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 爆發：
   1. [S] Perfect Balance on cooldown → 震腳(69)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with The Forbidden Chakra in a weave slot (single target); never let … → 陰陽鬥氣斬(3547)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 陰陽鬥氣(36942)
   3. [S] 2+ enemies in a line within 10 y: spend 5 chakra on Howling Fist (Lv74: Enlightenment) instead of the single-… → 空鳴拳(25763)
   4. [S] Perfect Balance active with 3 stacks: spend them on three weaponskills chosen by Nadi plan (3x Opo-opo -> Lun… → 雙龍腳(74)

**MNK.b9：Lv68–71** 紅蓮極意 (7395, Riddle of Fire, Lv68, +15% 20 s). 義結金蘭 (7396, Brotherhood, Lv70, +5% party damage, chakra cap 10, chakra from party hits).
- 單體：
   1. [S] 無相身形 (Formless Fist) is up: treat the next GCD as the Opo-opo step; always spend Formless Fist on Opo-opo GCDs → 雙龍腳(74) / 連擊(53)
   2. [S] Opo-opo step (no form, Opo-opo form, or Formless Fist) and 魔猿功力 (Opo fury) is up: spender → 連擊(53)
   3. [S] Opo-opo step and no 魔猿功力: Dragon Kick (gainer, grants 魔猿功力 for the next Opo-opo spender) → 雙龍腳(74)
   4. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   5. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   6. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 崩拳(56)
   7. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   8. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 雙龍腳(74)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [S] Raptor step with enough enemies: Four-point Fury (140 in the TC sheet; S4 quotes 120) → 四面腳(16473)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 爆發：
   1. [S] Riddle of Fire (+15% damage 20 s, 60 s recast) on cooldown; weave it late so the buff covers an extra GCD, an… → 紅蓮極意(7395)
   2. [S] Brotherhood (+5% party damage 20 s, 120 s recast; chakra cap 10; party hits grant chakra) on cooldown, as clo… → 義結金蘭(7396)
   3. [S] Perfect Balance so the Blitz lands inside Riddle of Fire (before RoF in odd windows, per S4 at Lv100) → 震腳(69)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with The Forbidden Chakra in a weave slot (single target); never let … → 陰陽鬥氣斬(3547)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 陰陽鬥氣(36942)
   3. [S] 2+ enemies in a line within 10 y: spend 5 chakra on Howling Fist (Lv74: Enlightenment) instead of the single-… → 空鳴拳(25763)
   4. [S] Perfect Balance active with 3 stacks: spend them on three weaponskills chosen by Nadi plan (3x Opo-opo -> Lun… → 雙龍腳(74)

**MNK.b10：Lv72–79** 疾風極意 (25766, Riddle of Wind, Lv72). 萬象鬥氣圈 (16474, Enlightenment, Lv74; 160 line AoE) replaces Howling Fist; 鬥氣累積提高II (Lv74): crit chakra chance 100%. 疾風迅雷 20% at Lv76 (GCD 2.0 s).
- 單體：
   1. [S] 無相身形 (Formless Fist) is up: treat the next GCD as the Opo-opo step; always spend Formless Fist on Opo-opo GCDs → 雙龍腳(74) / 連擊(53)
   2. [S] Opo-opo step (no form, Opo-opo form, or Formless Fist) and 魔猿功力 (Opo fury) is up: spender → 連擊(53)
   3. [S] Opo-opo step and no 魔猿功力: Dragon Kick (gainer, grants 魔猿功力 for the next Opo-opo spender) → 雙龍腳(74)
   4. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   5. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   6. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 崩拳(56)
   7. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   8. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 雙龍腳(74)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [S] Raptor step with enough enemies: Four-point Fury (140 in the TC sheet; S4 quotes 120) → 四面腳(16473)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 爆發：
   1. [S] Riddle of Fire (+15% damage 20 s, 60 s recast) on cooldown; weave it late so the buff covers an extra GCD, an… → 紅蓮極意(7395)
   2. [S] Brotherhood (+5% party damage 20 s, 120 s recast; chakra cap 10; party hits grant chakra) on cooldown, as clo… → 義結金蘭(7396)
   3. [S] Riddle of Wind (auto-attack delay -50% for 15 s, 90 s recast) on cooldown → 疾風極意(25766)
   4. [S] Perfect Balance on cooldown (aim a Blitz at each Riddle of Fire window) → 震腳(69)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with The Forbidden Chakra in a weave slot (single target); never let … → 陰陽鬥氣斬(3547)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 陰陽鬥氣(36942)
   3. [S] 2+ enemies in a line within 10 y: spend 5 chakra on Howling Fist (Lv74: Enlightenment) instead of the single-… → 空鳴拳(25763)
   4. [S] Perfect Balance active with 3 stacks: spend them on three weaponskills chosen by Nadi plan (3x Opo-opo -> Lun… → 雙龍腳(74)

**MNK.b11：Lv80–91** 六合星導腳 (16476, Lv80, Six-sided Star: 710 + 80 per chakra stack, 5 s recast, consumes chakra) is not part of the loop. 破壞神腳 (25767, Lv82) replaces Arm of the Destroyer (adds forced crit). 輕身步法 3 charges (Lv84); potency trait Lv84 (連擊 220, 正拳 300, 崩拳 270, 雙掌打 38…
- 單體：
   1. [S] 無相身形 (Formless Fist) is up: treat the next GCD as the Opo-opo step; always spend Formless Fist on Opo-opo GCDs → 雙龍腳(74) / 連擊(53)
   2. [S] Opo-opo step (no form, Opo-opo form, or Formless Fist) and 魔猿功力 (Opo fury) is up: spender → 連擊(53)
   3. [S] Opo-opo step and no 魔猿功力: Dragon Kick (gainer, grants 魔猿功力 for the next Opo-opo spender) → 雙龍腳(74)
   4. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 正拳(54)
   5. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   6. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 崩拳(56)
   7. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   8. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 雙龍腳(74)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神衝(62)
   2. [S] Raptor step with enough enemies: Four-point Fury (140 in the TC sheet; S4 quotes 120) → 四面腳(16473)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 爆發：
   1. [S] Riddle of Fire (+15% damage 20 s, 60 s recast) on cooldown; weave it late so the buff covers an extra GCD, an… → 紅蓮極意(7395)
   2. [S] Brotherhood (+5% party damage 20 s, 120 s recast; chakra cap 10; party hits grant chakra) on cooldown, as clo… → 義結金蘭(7396)
   3. [S] Riddle of Wind (auto-attack delay -50% for 15 s, 90 s recast) on cooldown → 疾風極意(25766)
   4. [S] Phantom Rush plan: Lunar Blitz (3 same) + Solar Blitz (3 different) set both Nadi; the third Blitz is Phantom… → 必殺技(25764)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with The Forbidden Chakra in a weave slot (single target); never let … → 陰陽鬥氣斬(3547)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 萬象鬥氣(36943)
   3. [S] 2+ enemies in a line within 10 y: spend 5 chakra on Howling Fist (Lv74: Enlightenment) instead of the single-… → 萬象鬥氣圈(16474)
   4. [S] Perfect Balance active with 3 stacks: spend them on three weaponskills chosen by Nadi plan (3x Opo-opo -> Lun… → 雙龍腳(74)

**MNK.b12：Lv92–95** 象形拳 (Lv92): 連擊/正拳/崩拳 become 猿舞連擊 (36945, 260/460), 龍顎正拳 (36946, 340/540), 虎襲崩拳 (36947, 310/460, flank 370/520); 蒼氣砲 becomes 真空波 (36948, Elixir Burst, 900). Lv94: 雙掌打 420, 破碎拳 360, 雙龍腳 320, 六合星導腳 780, 夢幻鬥舞 1500.
- 單體：
   1. [S] 無相身形 (Formless Fist) is up: treat the next GCD as the Opo-opo step; always spend Formless Fist on Opo-opo GCDs → 雙龍腳(74) / 猿舞連擊(36945)
   2. [S] Opo-opo step (no form, Opo-opo form, or Formless Fist) and 魔猿功力 (Opo fury) is up: spender → 猿舞連擊(36945)
   3. [S] Opo-opo step and no 魔猿功力: Dragon Kick (gainer, grants 魔猿功力 for the next Opo-opo spender) → 雙龍腳(74)
   4. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 龍顎正拳(36946)
   5. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   6. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 虎襲崩拳(36947)
   7. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   8. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 雙龍腳(74)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神腳(25767)
   2. [S] Raptor step with enough enemies: Four-point Fury (140 in the TC sheet; S4 quotes 120) → 四面腳(16473)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 爆發：
   1. [S] Riddle of Fire (+15% damage 20 s, 60 s recast) on cooldown; weave it late so the buff covers an extra GCD, an… → 紅蓮極意(7395)
   2. [S] Brotherhood (+5% party damage 20 s, 120 s recast; chakra cap 10; party hits grant chakra) on cooldown, as clo… → 義結金蘭(7396)
   3. [S] Riddle of Wind (auto-attack delay -50% for 15 s, 90 s recast) on cooldown → 疾風極意(25766)
   4. [S] Perfect Balance after an Opo-opo GCD; 3 PBs per Phantom Rush → 震腳(69)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with The Forbidden Chakra in a weave slot (single target); never let … → 陰陽鬥氣斬(3547)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 萬象鬥氣(36943)
   3. [S] 2+ enemies in a line within 10 y: spend 5 chakra on Howling Fist (Lv74: Enlightenment) instead of the single-… → 萬象鬥氣圈(16474)
   4. [S] Perfect Balance active with 3 stacks: spend them on three weaponskills chosen by Nadi plan (3x Opo-opo -> Lun… → 雙龍腳(74)

**MNK.b13：Lv96–99** 絕空拳 (36949, Wind's Reply, Lv96): 疾風極意 grants 絕空拳預備 (15 s); 1040 line AoE, usable any time during Riddle of Wind, does not break form chain.
- 單體：
   1. [S] 無相身形 (Formless Fist) is up: treat the next GCD as the Opo-opo step; always spend Formless Fist on Opo-opo GCDs → 雙龍腳(74) / 猿舞連擊(36945)
   2. [S] Opo-opo step (no form, Opo-opo form, or Formless Fist) and 魔猿功力 (Opo fury) is up: spender → 猿舞連擊(36945)
   3. [S] Opo-opo step and no 魔猿功力: Dragon Kick (gainer, grants 魔猿功力 for the next Opo-opo spender) → 雙龍腳(74)
   4. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 龍顎正拳(36946)
   5. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   6. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 虎襲崩拳(36947)
   7. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   8. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 雙龍腳(74)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神腳(25767)
   2. [S] Raptor step with enough enemies: Four-point Fury (140 in the TC sheet; S4 quotes 120) → 四面腳(16473)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 爆發：
   1. [S] Riddle of Fire (+15% damage 20 s, 60 s recast) on cooldown; weave it late so the buff covers an extra GCD, an… → 紅蓮極意(7395)
   2. [S] Brotherhood (+5% party damage 20 s, 120 s recast; chakra cap 10; party hits grant chakra) on cooldown, as clo… → 義結金蘭(7396)
   3. [S] Riddle of Wind (auto-attack delay -50% for 15 s, 90 s recast) on cooldown → 疾風極意(25766)
   4. [S] 絕空拳預備 is up (within Riddle of Wind): Wind's Reply (1040, 10 y line, 35% falloff), ideally right after an Opo-… → 絕空拳(36949)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with The Forbidden Chakra in a weave slot (single target); never let … → 陰陽鬥氣斬(3547)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 萬象鬥氣(36943)
   3. [S] 2+ enemies in a line within 10 y: spend 5 chakra on Howling Fist (Lv74: Enlightenment) instead of the single-… → 萬象鬥氣圈(16474)
   4. [S] Perfect Balance active with 3 stacks: spend them on three weaponskills chosen by Nadi plan (3x Opo-opo -> Lun… → 雙龍腳(74)

**MNK.b14：Lv100–100** 乾坤鬥氣彈 (36950, Fire's Reply, Lv100): Riddle of Fire grants 乾坤鬥氣彈預備 (20 s): 1400 AoE (35% falloff), 20 y range, grants Formless Fist. Sheet shows cast 0.0; S3 lists a 2 s cast.
- 單體：
   1. [S] 無相身形 (Formless Fist) is up: treat the next GCD as the Opo-opo step; always spend Formless Fist on Opo-opo GCDs → 雙龍腳(74) / 猿舞連擊(36945)
   2. [S] Opo-opo step (no form, Opo-opo form, or Formless Fist) and 魔猿功力 (Opo fury) is up: spender → 猿舞連擊(36945)
   3. [S] Opo-opo step and no 魔猿功力: Dragon Kick (gainer, grants 魔猿功力 for the next Opo-opo spender) → 雙龍腳(74)
   4. [S] Raptor step (盜龍身形) and 盜龍功力 is up: True Strike spender → 龍顎正拳(36946)
   5. [S] Raptor step and no 盜龍功力: Twin Snakes (gainer) → 雙掌打(61)
   6. [S] Coeurl step (猛虎身形) and 猛虎功力 stack is up: Snap Punch spender (flank positional) → 虎襲崩拳(36947)
   7. [S] Coeurl step and no 猛虎功力: Demolish (gainer, 2 stacks), from the rear → 破碎拳(66)
   8. [I] form lapsed or unknown (30 s form timer expired, or after downtime): restart at the Opo-opo step → 雙龍腳(74)
- 範圍技（臨界敵數 3）：
   1. [S] Opo-opo step (no form/Opo-opo/Formless Fist) with enough enemies in range 5: Arm of the Destroyer (Shadow of … → 破壞神腳(25767)
   2. [S] Raptor step with enough enemies: Four-point Fury (140 in the TC sheet; S4 quotes 120) → 四面腳(16473)
   3. [S] Coeurl step with enough enemies: Rockbreaker (150, grants Opo-opo form) → 地烈勁(70)
- 爆發：
   1. [S] Riddle of Fire (+15% damage 20 s, 60 s recast) on cooldown; weave it late so the buff covers an extra GCD, an… → 紅蓮極意(7395)
   2. [S] Brotherhood (+5% party damage 20 s, 120 s recast; chakra cap 10; party hits grant chakra) on cooldown, as clo… → 義結金蘭(7396)
   3. [S] Riddle of Wind (auto-attack delay -50% for 15 s, 90 s recast) on cooldown → 疾風極意(25766)
   4. [S] Even windows (Riddle of Fire + Brotherhood together): 2 Masterful Blitzes, Fire's Reply and 2 PB sequences, P… → 必殺技(25764)
- 資源：
   1. [I] 鬥氣 is at 5 and I am in combat: spend it with The Forbidden Chakra in a weave slot (single target); never let … → 陰陽鬥氣斬(3547)
   2. [S] out of combat or no target in reach (downtime) and 鬥氣 < 5: Meditation (opens chakra; out of combat it opens a… → 萬象鬥氣(36943)
   3. [S] 2+ enemies in a line within 10 y: spend 5 chakra on Howling Fist (Lv74: Enlightenment) instead of the single-… → 萬象鬥氣圈(16474)
   4. [S] Perfect Balance active with 3 stacks: spend them on three weaponskills chosen by Nadi plan (3x Opo-opo -> Lun… → 雙龍腳(74)

### DRG 龍騎士（job，13 個區間）

**DRG.b1：Lv30–39** Job change at Lv30 (quest-gated). New: 猛槍 (85, +10% damage 20s, 60s), 跳躍 (92, 30s, jump attack), 親疏自行 (Lv32 role, knockback immunity), 迴避跳躍 (94, Lv35, jumps 15 back and empowers 貫穿尖 for 15s). GCD loop unchanged from LNC.b4.
- 單體：
   1. [S] Previous GCD was 貫通刺 → 直刺(84)
   2. [S] 2nd-hit decision, 龍槍 missing → 開膛槍(87)
   3. [I] 2nd-hit decision, 龍槍 <=7.5s → 開膛槍(87)
   4. [S] 2nd-hit decision, buff healthy → 貫通刺(78)
   5. [S] Otherwise start combo → 精準刺(75)
- 爆發：
   1. [S] 猛槍 on cooldown (use at pull, then every 60s) → 猛槍(85)
   2. [S] 跳躍 on cooldown as an oGCD weave → 跳躍(92)
   3. [S] Life Surge on 直刺 → 龍劍(83)

**DRG.b2：Lv40–49** 死天槍 (86, Lv40): first AoE weaponskill, 110 potency line. 龍翼滑翔 (36951, Lv45): 60s gap closer.
- 單體：
   1. [S] Previous GCD was 貫通刺 → 直刺(84)
   2. [I] 2nd-hit decision, 龍槍 absent or <=7.5s → 開膛槍(87)
   3. [S] 2nd-hit decision, buff healthy → 貫通刺(78)
   4. [S] Otherwise start combo → 精準刺(75)
- 範圍技（臨界敵數 3）：
   1. [S] Three or more enemies in the 10-range line → 死天槍(86)
   2. [S] Life Surge on 死天槍 in AoE (guaranteed crit on each target hit) → 龍劍(83)
- 爆發：
   1. [S] 猛槍 / 跳躍 / 龍劍 as in DRG.b1 → 猛槍(85)

**DRG.b3：Lv50–55** 櫻花怒放 (88, Lv50): DoT finisher of the Disembowel combo (rear positional). 龍炎衝 (96, Lv50): 500 potency AoE jump, 120s. 真北 (Lv50 role). 戰鬥連禱 (3557, Lv52): party +10% crit. Trait L54: 跳躍 potency 320.
- 單體：
   1. [S] Previous GCD was 開膛槍 → 櫻花怒放(88)
   2. [S] Previous GCD was 貫通刺 → 直刺(84)
   3. [I] 2nd-hit decision: 龍槍 missing/<=7.5s OR 櫻花怒放 DoT missing/<=10s on target → 開膛槍(87)
   4. [S] 2nd-hit decision otherwise → 貫通刺(78)
   5. [S] Otherwise start combo → 精準刺(75)
- 範圍技（臨界敵數 3）：
   1. [S] Three or more enemies in line → 死天槍(86)
- 維持：
   1. [S] Keep 櫻花怒放 (DoT) and 龍槍 up; on two targets apply the DoT to both before pure combos → 櫻花怒放(88)
- 爆發：
   1. [S] 猛槍 on cooldown → 猛槍(85)
   2. [S] 戰鬥連禱 on cooldown, aligned to party burst; solo/offline: with 猛槍 → 戰鬥連禱(3557)
   3. [I] 龍炎衝 on cooldown even on a single target, inside the 猛槍 window → 龍炎衝(96)
   4. [S] 跳躍 on cooldown → 跳躍(92)

**DRG.b4：Lv56–59** 龍牙龍爪 (3554, Lv56): 4th hit after 直刺, flank positional. 龍尾大迴旋 (3556, Lv58): 4th hit after 櫻花怒放, rear positional. Both chains are now 4 hits.
- 單體：
   1. [S] Previous GCD was 龍牙龍爪 / 龍尾大迴旋 (chain complete) - restart → 精準刺(75)
   2. [S] After 櫻花怒放 (Lv58+) → 龍尾大迴旋(3556)
   3. [S] After 直刺 → 龍牙龍爪(3554)
   4. [S] After 開膛槍 → 櫻花怒放(88)
   5. [S] After 貫通刺 → 直刺(84)
   6. [I] 2nd-hit decision: 龍槍 <=10s or DoT <=12.5s → 開膛槍(87)
   7. [S] 2nd-hit decision otherwise → 貫通刺(78)
   8. [S] Otherwise start combo → 精準刺(75)
- 範圍技（臨界敵數 3）：
   1. [S] Three or more enemies, 死天槍 first → 死天槍(86)
- 爆發：
   1. [S] 猛槍 / 戰鬥連禱 / 跳躍 / 龍炎衝 on cooldown as in DRG.b3 → 猛槍(85)
   2. [S] Life Surge on the chain's strongest hit (直刺) → 龍劍(83)

**DRG.b5：Lv60–63** 武神槍 (3555, Lv60): 60s line oGCD that opens a 20s 蒼天龍血 window (the sheet's conditional text shows +10% damage for 蒼天龍血; +15% 紅蓮龍血 and 死者之岸預備 arrive with the Lv70 trait). 音速刺 (7397, Lv62): second AoE combo hit, applies 龍槍.
- 單體：
   1. [S] Chain rules as DRG.b4 → 龍牙龍爪(3554)
   2. [S] After 開膛槍 → 櫻花怒放(88)
   3. [S] After 櫻花怒放 → 龍尾大迴旋(3556)
   4. [I] 2nd-hit decision: 龍槍 <=10s or DoT <=12.5s → 開膛槍(87)
   5. [S] 2nd-hit decision otherwise → 貫通刺(78)
   6. [S] Otherwise start combo → 精準刺(75)
- 範圍技（臨界敵數 3）：
   1. [S] Previous GCD was 死天槍 → 音速刺(7397)
   2. [S] Three or more enemies → 死天槍(86)
   3. [S] Life Surge on 音速刺 (AoE finisher at this level) → 龍劍(83)
- 爆發：
   1. [S] 武神槍 on cooldown, together with 猛槍 and 戰鬥連禱 → 武神槍(3555)
   2. [S] 猛槍, 戰鬥連禱, 龍炎衝, 跳躍 on cooldown → 猛槍(85)
   3. [S] Life Surge on 直刺 → 龍劍(83)

**DRG.b6：Lv64–69** 雲蒸龍變 (36952, Lv64) becomes hit 5 of both chains (after 龍牙龍爪 or 龍尾大迴旋); chains alternate forever (10 GCD, 25s). 幻象衝 (7399, Lv68): oGCD from 跳躍. AoE loop is still 死天槍 -> 音速刺 (山境酷刑 arrives Lv72 in the sheet).
- 單體：
   1. [S] After 龍牙龍爪 or 龍尾大迴旋: finisher → 雲蒸龍變(36952)
   2. [S] After 櫻花怒放 → 龍尾大迴旋(3556)
   3. [S] After 直刺 → 龍牙龍爪(3554)
   4. [S] After 開膛槍 → 櫻花怒放(88)
   5. [S] After 貫通刺 → 直刺(84)
   6. [S] 2nd-hit decision: previous completed chain was the pure chain or none -> buffing chain → 開膛槍(87)
   7. [S] 2nd-hit decision: previous chain was the buffing chain -> pure chain → 貫通刺(78)
   8. [S] Otherwise start combo → 精準刺(75)
- 範圍技（臨界敵數 3）：
   1. [S] After 死天槍 → 音速刺(7397)
   2. [S] Three or more enemies → 死天槍(86)
- 維持：
   1. [I] Fixed alternation keeps 龍槍 up (5 GCD chains, 25s cycle < 30s) ; DoT (24s) lapses ~1s per cycle → 櫻花怒放(88)
- 爆發：
   1. [S] 幻象衝 whenever 幻象衝預備 is up (after 跳躍) → 幻象衝(7399)
   2. [S] 武神槍 on cooldown with 猛槍 and 戰鬥連禱 → 武神槍(3555)
   3. [S] Life Surge on 雲蒸龍變 → 龍劍(83)
   4. [S] 跳躍 / 龍炎衝 / 猛槍 / 戰鬥連禱 on cooldown → 跳躍(92)

**DRG.b7：Lv70–75** Trait 紅蓮龍血 (Lv70, 163): 武神槍 now grants 紅蓮龍血 (+15% damage, 20s) and 死者之岸預備; 死者之岸 (7400, Lv70). 山境酷刑 (16477, Lv72): third AoE hit. 高跳 (16478, Lv74) replaces 跳躍: 400 potency, returns to origin.
- 單體：
   1. [S] After 龍牙龍爪 / 龍尾大迴旋 → 雲蒸龍變(36952)
   2. [S] After 櫻花怒放 → 龍尾大迴旋(3556)
   3. [S] After 直刺 → 龍牙龍爪(3554)
   4. [S] After 開膛槍 → 櫻花怒放(88)
   5. [S] After 貫通刺 → 直刺(84)
   6. [S] 2nd hit: alternate buffing / pure → 開膛槍(87)
   7. [S] 2nd hit: pure after buffing → 貫通刺(78)
   8. [S] Otherwise start combo → 精準刺(75)
- 範圍技（臨界敵數 3）：
   1. [S] After 音速刺 (Lv72+) → 山境酷刑(16477)
   2. [S] After 死天槍 → 音速刺(7397)
   3. [S] Three or more enemies → 死天槍(86)
   4. [S] Life Surge on 山境酷刑 → 龍劍(83)
- 爆發：
   1. [S] 武神槍 first inside the 猛槍 + 戰鬥連禱 window; then 死者之岸 while 死者之岸預備 is up → 死者之岸(7400)
   2. [S] 武神槍 on cooldown (opens 紅蓮龍血) → 武神槍(3555)
   3. [S] 高跳 on cooldown (replaces 跳躍 at Lv74); 幻象衝 after it → 高跳(16478)
   4. [S] 幻象衝 when ready → 幻象衝(7399)

**DRG.b8：Lv76–79** Trait 長槍精通 (247, Lv76): 雲蒸龍變 success grants 龍眼 (30s); while 龍眼 is up 精準刺 becomes 龍眼雷電. Base potencies listed in the trait: 精準刺 230, 貫通刺 130, 開膛槍 140, 貫穿尖 200 (350 enhanced).
- 單體：
   1. [S] Start of every chain: press 精準刺 first so 龍眼 is consumed as 龍眼雷電 → 精準刺(75)
   2. [S] After 龍牙龍爪 / 龍尾大迴旋 → 雲蒸龍變(36952)
   3. [S] After 櫻花怒放 → 龍尾大迴旋(3556)
   4. [S] After 直刺 → 龍牙龍爪(3554)
   5. [S] After 開膛槍 → 櫻花怒放(88)
   6. [S] After 貫通刺 → 直刺(84)
   7. [S] 2nd hit alternation → 開膛槍(87)
   8. [S] 2nd hit alternation (pure) → 貫通刺(78)
   9. [S] Otherwise start combo → 精準刺(75)
- 範圍技（臨界敵數 3）：
   1. [S] After 音速刺 → 山境酷刑(16477)
   2. [S] After 死天槍 → 音速刺(7397)
   3. [S] Three or more enemies → 死天槍(86)
- 爆發：
   1. [S] 死者之岸 while 死者之岸預備 up → 死者之岸(7400)
   2. [S] 武神槍 on cooldown with 猛槍 and 戰鬥連禱 → 武神槍(3555)
   3. [S] 高跳 on cooldown → 高跳(16478)
   4. [S] 幻象衝 when ready → 幻象衝(7399)

**DRG.b9：Lv80–85** 墜星衝 (16480, Lv80): 30s fire jump, usable only inside 紅蓮龍血 (once per window). Lv82: 山境酷刑 success grants 龍眼 so 死天槍 becomes 龍眼蒼天 (AoE start). Lv84: 龍翼滑翔 gets 2 charges.
- 單體：
   1. [S] Start of chain → 精準刺(75)
   2. [S] After 龍牙龍爪 / 龍尾大迴旋 → 雲蒸龍變(36952)
   3. [S] After 櫻花怒放 → 龍尾大迴旋(3556)
   4. [S] After 直刺 → 龍牙龍爪(3554)
   5. [S] After 開膛槍 → 櫻花怒放(88)
   6. [S] After 貫通刺 → 直刺(84)
   7. [S] Alternation → 開膛槍(87)
   8. [S] Alternation (pure) → 貫通刺(78)
   9. [S] Otherwise start combo → 精準刺(75)
- 範圍技（臨界敵數 3）：
   1. [S] After 音速刺 → 山境酷刑(16477)
   2. [S] After 死天槍/龍眼蒼天 → 音速刺(7397)
   3. [S] Three or more enemies → 死天槍(86)
- 爆發：
   1. [S] 墜星衝 once per 紅蓮龍血 window, weaved alone → 墜星衝(16480)
   2. [S] 死者之岸 while ready → 死者之岸(7400)
   3. [S] 武神槍 on cooldown with 猛槍 + 戰鬥連禱 → 武神槍(3555)
   4. [S] 高跳 / 幻象衝 / 龍炎衝 / 猛槍 / 戰鬥連禱 on cooldown → 高跳(16478)

**DRG.b10：Lv86–89** Trait 437 (Lv86): 直刺 -> 蒼天刺 (25771), 櫻花怒放 -> 櫻花繚亂 (25772), 雲蒸龍變 potency 400. Lv88 trait 438: 龍劍 gets 2 charges.
- 單體：
   1. [S] Start of chain → 精準刺(75)
   2. [S] After 龍牙龍爪 / 龍尾大迴旋 → 雲蒸龍變(36952)
   3. [S] After 櫻花繚亂 → 龍尾大迴旋(3556)
   4. [S] After 蒼天刺 → 龍牙龍爪(3554)
   5. [S] After 開膛槍 → 櫻花繚亂(25772) / 櫻花怒放(88)
   6. [S] After 貫通刺 → 蒼天刺(25771) / 直刺(84)
   7. [S] 2nd hit: buffing chain next → 開膛槍(87)
   8. [S] 2nd hit: pure chain next → 貫通刺(78)
   9. [S] Otherwise start combo → 精準刺(75)
- 範圍技（臨界敵數 3）：
   1. [S] After 音速刺 → 山境酷刑(16477)
   2. [S] After 死天槍 / 龍眼蒼天 → 音速刺(7397)
   3. [S] Three or more enemies → 死天槍(86)
- 維持：
   1. [S] Two enemies: drop Heavens' Thrust and alternate the DoT combo between targets → 開膛槍(87) / 櫻花繚亂(25772)
- 爆發：
   1. [S] Life Surge: hold one charge for odd-minute windows, both for even-minute windows → 龍劍(83)
   2. [S] 武神槍 / 死者之岸 / 墜星衝 / 高跳 / 幻象衝 / 龍炎衝 / 猛槍 / 戰鬥連禱 → 武神槍(3555)
   3. [S] 死者之岸 → 死者之岸(7400)
   4. [S] 墜星衝 (once per 紅蓮龍血 window) → 墜星衝(16480)

**DRG.b11：Lv90–95** 天龍點睛 (25773, Lv90): needs 2 stacks of 天龍眼 (each 龍眼雷電 / 龍眼蒼天 adds one). 龍炎昇 (36953, Lv92): follow-up to 龍炎衝 (龍炎昇預備, 30s), 550 potency AoE. Traits: 武神槍 280 and 死者之岸 720 potency (Lv90), potency increases at Lv94.
- 單體：
   1. [S] Chain start with 龍眼 (builds 天龍眼) → 精準刺(75)
   2. [S] After 龍牙龍爪 / 龍尾大迴旋 → 雲蒸龍變(36952)
   3. [S] After 櫻花繚亂 → 龍尾大迴旋(3556)
   4. [S] After 蒼天刺 → 龍牙龍爪(3554)
   5. [S] After 開膛槍 → 櫻花繚亂(25772)
   6. [S] After 貫通刺 → 蒼天刺(25771)
   7. [S] 2nd hit: buffing chain next → 開膛槍(87)
   8. [S] 2nd hit: pure chain next → 貫通刺(78)
   9. [S] Otherwise start combo → 精準刺(75)
- 範圍技（臨界敵數 3）：
   1. [S] After 音速刺 → 山境酷刑(16477)
   2. [S] After 死天槍 / 龍眼蒼天 → 音速刺(7397)
   3. [S] Three or more enemies → 死天槍(86)
- 爆發：
   1. [S] 天龍點睛 whenever 天龍眼 = 2, before the next 龍眼雷電/龍眼蒼天 would overflow it → 天龍點睛(25773)
   2. [S] 龍炎昇 immediately after 龍炎衝 (while 龍炎昇預備 is up) → 龍炎昇(36953)
   3. [S] 死者之岸 / 墜星衝 / 武神槍 / 高跳 / 幻象衝 / 龍炎衝 / 猛槍 / 戰鬥連禱 / Life Surge on cooldown (same as DRG.b10) → 武神槍(3555)
   4. [S] Life Surge on 雲蒸龍變 / 蒼天刺 → 龍劍(83)

**DRG.b12：Lv96–99** Trait 582 (Lv96): 貫通刺 -> 前衝刺 (36954), 開膛槍 -> 螺旋擊 (36955; combo success grants 龍槍). Rotation unchanged. Lv98 none.
- 單體：
   1. [S] Chain start → 精準刺(75)
   2. [S] After 龍牙龍爪 / 龍尾大迴旋 → 雲蒸龍變(36952)
   3. [S] After 櫻花繚亂 → 龍尾大迴旋(3556)
   4. [S] After 蒼天刺 → 龍牙龍爪(3554)
   5. [S] After 螺旋擊 → 櫻花繚亂(25772)
   6. [S] After 前衝刺 → 蒼天刺(25771)
   7. [S] 2nd hit: buffing chain next → 螺旋擊(36955)
   8. [S] 2nd hit: pure chain next → 前衝刺(36954)
   9. [S] Otherwise start combo → 精準刺(75)
- 範圍技（臨界敵數 3）：
   1. [S] After 音速刺 → 山境酷刑(16477)
   2. [S] After 死天槍 / 龍眼蒼天 → 音速刺(7397)
   3. [S] Three or more enemies → 死天槍(86)
- 爆發：
   1. [S] oGCD set as DRG.b11; 天龍點睛 at 2 stacks → 天龍點睛(25773)
   2. [S] 龍炎昇 after 龍炎衝 → 龍炎昇(36953)
   3. [S] 武神槍 on cooldown with party buffs → 武神槍(3555)
   4. [S] 死者之岸 → 死者之岸(7400)

**DRG.b13：Lv100–100** Trait 583 (Lv100): 墜星衝 grants 渡星衝預備 (20s, ends with 紅蓮龍血) enabling 渡星衝 (36956, 1000 potency AoE, 1.0s recast, short lock).
- 單體：
   1. [S] Chain start → 精準刺(75)
   2. [S] After 龍牙龍爪 / 龍尾大迴旋 → 雲蒸龍變(36952)
   3. [S] After 櫻花繚亂 → 龍尾大迴旋(3556)
   4. [S] After 蒼天刺 → 龍牙龍爪(3554)
   5. [S] After 螺旋擊 → 櫻花繚亂(25772)
   6. [S] After 前衝刺 → 蒼天刺(25771)
   7. [S] 2nd hit: buffing chain next → 螺旋擊(36955)
   8. [S] 2nd hit: pure chain next → 前衝刺(36954)
   9. [S] Otherwise start combo → 精準刺(75)
- 範圍技（臨界敵數 3）：
   1. [S] After 音速刺 → 山境酷刑(16477)
   2. [S] After 死天槍 / 龍眼蒼天 → 音速刺(7397)
   3. [S] Three or more enemies → 死天槍(86)
- 維持：
   1. [S] Two enemies: skip Heavens' Thrust chain, alternate Chaotic Spring between targets → 櫻花繚亂(25772)
- 爆發：
   1. [S] 渡星衝 immediately after 墜星衝 inside 紅蓮龍血 (short animation, may be double-weaved) → 渡星衝(36956)
   2. [S] 墜星衝 once per window, alone → 墜星衝(16480)
   3. [S] 死者之岸 while Ready → 死者之岸(7400)
   4. [S] 武神槍 on cooldown with 猛槍 + 戰鬥連禱 (even minutes: align with party buffs) → 武神槍(3555)

### NIN 忍者（job，16 個區間）

**NIN.b1：Lv30–34** Job unlock Lv30 (class quest). 天之印 (2259) and 忍術 (2260) arrive: one mudra then 忍術 gives 風魔手裏劍 (2265, ranged). 親疏自行 (7548, Lv32 role). Melee kit is still the ROG 3-step combo.
- 單體：
   1. [I] combo.last is 絕風 (finisher) → 旋風刃(2255)
   2. [I] combo.last is 雙刃旋 → 絕風(2242)
   3. [I] otherwise → 雙刃旋(2240)
   4. [I] target outside melee reach and moving, mudra charge available → 序列
- 爆發：
   1. [I] Mug off cooldown → 奪取(2248)
   2. [I] pull from hide when practical → 攻其不備(2258)
- 資源：
   1. [I] mudra charges at 2 (cap wastes recharge) → 序列

**NIN.b2：Lv35–39** 地之印 (2261, Lv35): 火遁之術 (2266, AoE 350 per sheet) by 地->天, 雷遁之術 (2267) by 天->地. 血雨飛花 (2254, Lv38) is the first AoE.
- 單體：
   1. [I] combo.last is 絕風 (finisher) → 旋風刃(2255)
   2. [I] combo.last is 雙刃旋 → 絕風(2242)
   3. [I] otherwise → 雙刃旋(2240)
   4. [R] mudra charges at 2, single target → 序列
- 範圍技（臨界敵數 3）：
   1. [I] 2+ targets in 5y of target and mudra charges>=2 → 序列
   2. [R] 3+ targets, AoE combo → 血雨飛花(2254)
- 爆發：
   1. [I] Mug off cooldown → 奪取(2248)
   2. [I] Trick Attack with 忍隱/Hide (replaced by Kunai's Bane at Lv92) → 攻其不備(2258)
- 資源：
   1. [I] mudra charges at 2 → 序列

**NIN.b3：Lv40–44** 斷絕 (2246, Lv40, 200 potency, 60s oGCD) and 縮地 (2262, Lv40, gap-closer, 20y, 60s) added. Ninjutsu set unchanged (Fuma/Katon/Raiton).
- 單體：
   1. [I] combo.last is 絕風 (finisher) → 旋風刃(2255)
   2. [I] combo.last is 雙刃旋 → 絕風(2242)
   3. [I] otherwise → 雙刃旋(2240)
- 範圍技（臨界敵數 2）：
   1. [I] 2+ targets → 序列
   2. [R] AoE combo start → 血雨飛花(2254)
- 爆發：
   1. [I] Assassinate off cooldown, in a weave slot → 斷絕(2246)
   2. [I] Mug off cooldown → 奪取(2248)
   3. [I] Trick Attack with 忍隱/Hide (replaced by Kunai's Bane at Lv92) → 攻其不備(2258)
- 資源：
   1. [I] mudra charges at 2 → 序列

**NIN.b4：Lv45–49** 人之印 (2263, Lv45): 冰遁之術 (2268, bind), 風遁之術 (2269, AoE 240 + 忍隱 per TC sheet), 土遁之術 (2270, 80/tick area, 18s, +40% damage taken), 水遁之術 (2271, ST + 忍隱). Trait Lv45: recast/cast/auto-attack -15% (2.5s -> about 2.125s). 忍隱 lets stealth-gated actions fire once with…
- 單體：
   1. [I] combo.last is 絕風 (finisher) → 旋風刃(2255)
   2. [I] combo.last is 雙刃旋 → 絕風(2242)
   3. [I] otherwise → 雙刃旋(2240)
   4. [R] mudra charges at 2, single target → 序列
- 範圍技（臨界敵數 2）：
   1. [I] 3+ targets staying 12s+ (Doton) → 序列
   2. [I] 2+ targets → 序列
   3. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   4. [R] AoE combo start → 血雨飛花(2254)
- 維持：
   1. [I] Trick Attack cooldown under ~20s and 2 mudra charges: prepare Suiton → 序列
- 爆發：
   1. [I] 忍隱 present and Trick Attack ready → 攻其不備(2258)
   2. [I] Assassinate / Mug off cooldown → 斷絕(2246)
   3. [I] Mug off cooldown (replaced by Dokumori at Lv66) → 奪取(2248)
- 資源：
   1. [I] mudra charges at 2 → 序列

**NIN.b5：Lv50–53** 活殺自在 (2264, Lv50, 60s): next ninjutsu ignores mudra charges, +30%. 真北 role (7546). Lv52: 八卦無刃殺 (16488) as AoE combo finisher (血雨飛花 100 -> 120).
- 單體：
   1. [I] combo.last is 絕風 (finisher) → 旋風刃(2255)
   2. [I] combo.last is 雙刃旋 → 絕風(2242)
   3. [I] otherwise → 雙刃旋(2240)
- 範圍技（臨界敵數 3）：
   1. [R] combo.last is 血雨飛花 with 3+ targets → 八卦無刃殺(16488)
   2. [R] 3+ targets, start AoE combo → 血雨飛花(2254)
   3. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   4. [S] Doton at 3+ targets staying 12s+ → 土遁之術(2270)
- 維持：
   1. [I] Suiton before Trick Attack/Kunai's Bane is ready → 水遁之術(2271)
- 爆發：
   1. [S] Kassatsu off cooldown, before the next 1-minute window → 活殺自在(2264)
   2. [I] Kassatsu active, 1-2 targets → 序列
   3. [I] Kassatsu active, 3+ targets → 序列
   4. [S] Trick Attack with 忍隱 → 攻其不備(2258)
- 資源：
   1. [I] mudra charges at 2 → 序列

**NIN.b6：Lv54–61** 強甲破點突 (3563, Lv54): combo from 絕風 (flank bonus); success gives 2 stacks of 風纏 (max 5); 旋風刃 gains +100 potency with 風纏. Lv56: 斷絕 becomes 夢幻三段 (3566, 3x180).
- 單體：
   1. [S] combo.last is 絕風 and 風纏 stacks>=1 → 旋風刃(2255)
   2. [S] combo.last is 絕風 and 風纏 stacks<=3 → 強甲破點突(3563)
   3. [S] combo.last is 絕風 and 風纏 stacks>=4 → 旋風刃(2255)
   4. [I] combo.last is 雙刃旋 → 絕風(2242)
   5. [I] otherwise → 雙刃旋(2240)
- 範圍技（臨界敵數 3）：
   1. [R] combo.last is 血雨飛花 → 八卦無刃殺(16488)
   2. [R] 3+ targets → 血雨飛花(2254)
   3. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   4. [S] Doton at 3+ targets staying 12s+ → 土遁之術(2270)
- 維持：
   1. [I] Suiton before Trick Attack/Kunai's Bane is ready → 水遁之術(2271)
- 爆發：
   1. [I] Dream Within a Dream (Lv56+) off cooldown → 夢幻三段(3566)
   2. [S] Kassatsu / Trick / Mug as b5 → 活殺自在(2264)
   3. [I] Mug off cooldown (replaced by Dokumori at Lv66) → 奪取(2248)
   4. [I] Trick Attack with 忍隱/Hide (replaced by Kunai's Bane at Lv92) → 攻其不備(2258)
- 資源：
   1. [I] Katon at mudra cap, 2+ targets → 火遁之術(2266)
   2. [I] Raiton at mudra cap → 雷遁之術(2267)

**NIN.b7：Lv62–65** Lv62 trait 集氣法 adds the 忍氣 gauge (+5 per qualifying weaponskill hit / combo success). 通靈之術・大蝦蟆 (7401, 50 忍氣, AoE 250). Lv64: Raiton/Katon/Hyoton hits reset 縮地.
- 單體：
   1. [S] combo.last is 絕風 and 風纏 stacks>=1 → 旋風刃(2255)
   2. [S] combo.last is 絕風 and 風纏 stacks<=3 → 強甲破點突(3563)
   3. [S] combo.last is 絕風 and 風纏 stacks>=4 → 旋風刃(2255)
   4. [I] combo.last is 雙刃旋 → 絕風(2242)
   5. [I] otherwise → 雙刃旋(2240)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ targets, 忍氣>=50 → 通靈之術・大蝦蟆(7401)
   2. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   3. [S] Doton at 3+ targets staying 12s+ → 土遁之術(2270)
   4. [R] AoE combo start → 血雨飛花(2254)
   5. [R] AoE combo finisher → 八卦無刃殺(16488)
- 維持：
   1. [I] Suiton before Trick Attack/Kunai's Bane is ready → 水遁之術(2271)
- 爆發：
   1. [S] Kassatsu / Trick / Mug as b5-b6 → 活殺自在(2264)
   2. [I] Mug off cooldown (replaced by Dokumori at Lv66) → 奪取(2248)
   3. [I] Trick Attack with 忍隱/Hide (replaced by Kunai's Bane at Lv92) → 攻其不備(2258)
   4. [I] Dream Within a Dream off cooldown → 夢幻三段(3566)
- 資源：
   1. [S] pool 忍氣 for the Trick window → 通靈之術・大蝦蟆(7401)
   2. [I] 忍氣 would cap before burst → 通靈之術・大蝦蟆(7401)
   3. [I] Katon at mudra cap, 2+ targets → 火遁之術(2266)
   4. [I] Raiton at mudra cap → 雷遁之術(2267)

**NIN.b8：Lv66–71** Lv66: 奪取 becomes 介毒之術 (36957: 400 fan, +40 忍氣, +5% damage taken 20s, 120s). Lv68: 六道輪迴 (7402, ST 50 忍氣 spender). Lv70: 天地人 (7403, 120s: Fuma > Raiton > Suiton or Fuma > Katon > Doton within 6s).
- 單體：
   1. [S] combo.last is 絕風 and 風纏 stacks>=1 → 旋風刃(2255)
   2. [S] combo.last is 絕風 and 風纏 stacks<=3 → 強甲破點突(3563)
   3. [S] combo.last is 絕風 and 風纏 stacks>=4 → 旋風刃(2255)
   4. [I] combo.last is 雙刃旋 → 絕風(2242)
   5. [I] otherwise → 雙刃旋(2240)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ targets, 忍氣>=50 → 通靈之術・大蝦蟆(7401)
   2. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   3. [S] Doton at 3+ targets staying 12s+ → 土遁之術(2270)
   4. [R] AoE combo start → 血雨飛花(2254)
   5. [R] AoE combo finisher → 八卦無刃殺(16488)
- 爆發：
   1. [S] Dokumori in the Trick window → 介毒之術(36957)
   2. [S] Ten Chi Jin in burst, 1-2 targets (Fuma > Raiton > Suiton) → 序列
   3. [S] Ten Chi Jin, 3+ targets (Fuma > Katon > Doton) → 天地人(7403)
   4. [I] Trick Attack with 忍隱/Hide (replaced by Kunai's Bane at Lv92) → 攻其不備(2258)
- 資源：
   1. [S] spend 忍氣 inside the Trick window, <3 targets → 六道輪迴(7402)
   2. [I] Katon at mudra cap, 2+ targets → 火遁之術(2266)
   3. [I] Raiton at mudra cap → 雷遁之術(2267)

**NIN.b9：Lv72–75** 命水 (16489, Lv72, 120s): consumes 忍隱 -> +50 忍氣. Lv74: 縮地 2 charges; trait sets 絕風 120, 旋風刃 140, 強甲破點突 140 (+100 風纏 on 旋風刃).
- 單體：
   1. [S] combo.last is 絕風 and 風纏 stacks>=1 → 旋風刃(2255)
   2. [S] combo.last is 絕風 and 風纏 stacks<=3 → 強甲破點突(3563)
   3. [S] combo.last is 絕風 and 風纏 stacks>=4 → 旋風刃(2255)
   4. [I] combo.last is 雙刃旋 → 絕風(2242)
   5. [I] otherwise → 雙刃旋(2240)
   6. [I] 風纏 economy check (Lv74+) → 強甲破點突(3563)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ targets → 通靈之術・大蝦蟆(7401)
   2. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   3. [S] Doton at 3+ targets staying 12s+ → 土遁之術(2270)
   4. [R] AoE combo start → 血雨飛花(2254)
   5. [R] AoE combo finisher → 八卦無刃殺(16488)
- 維持：
   1. [I] Suiton before Trick Attack/Kunai's Bane is ready → 水遁之術(2271)
- 爆發：
   1. [S] Dokumori / Trick / Kassatsu / TCJ as b8 → 介毒之術(36957)
   2. [S] 忍氣>=50 in window → 六道輪迴(7402)
   3. [I] Trick Attack with 忍隱/Hide (replaced by Kunai's Bane at Lv92) → 攻其不備(2258)
   4. [I] Dream Within a Dream off cooldown → 夢幻三段(3566)
- 資源：
   1. [I] Suiton just cast (忍隱 up) and 忍氣<=50 → 命水(16489)
   2. [I] Katon at mudra cap, 2+ targets → 火遁之術(2266)
   3. [I] Raiton at mudra cap → 雷遁之術(2267)

**NIN.b10：Lv76–79** Kassatsu upgrade (trait 76): during Kassatsu the ninjutsu become 劫火滅卻之術 (16491, 600 AoE) and 冰晶亂流之術 (16492, 1300 single). Trait 78: 旋風刃/強甲破點突 combo gives 10 忍氣.
- 單體：
   1. [S] combo.last is 絕風 and 風纏 stacks>=1 → 旋風刃(2255)
   2. [S] combo.last is 絕風 and 風纏 stacks<=3 → 強甲破點突(3563)
   3. [S] combo.last is 絕風 and 風纏 stacks>=4 → 旋風刃(2255)
   4. [I] combo.last is 雙刃旋 → 絕風(2242)
   5. [I] otherwise → 雙刃旋(2240)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ targets → 通靈之術・大蝦蟆(7401)
   2. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   3. [S] Doton at 3+ targets staying 12s+ → 土遁之術(2270)
   4. [R] AoE combo start → 血雨飛花(2254)
   5. [R] AoE combo finisher → 八卦無刃殺(16488)
- 維持：
   1. [I] Suiton before Trick Attack/Kunai's Bane is ready → 水遁之術(2271)
- 爆發：
   1. [S] Kassatsu active, 1-2 targets: Hyosho Ranryu → 序列
   2. [S] Kassatsu active, 3+ targets: Goka Mekkyaku → 序列
   3. [I] Trick Attack with 忍隱/Hide (replaced by Kunai's Bane at Lv92) → 攻其不備(2258)
   4. [I] Dream Within a Dream off cooldown → 夢幻三段(3566)
- 資源：
   1. [S] spend 忍氣>=50 in window → 六道輪迴(7402)
   2. [I] Meisui after Suiton (忍隱) when 忍氣<=50 → 命水(16489)
   3. [I] Katon at mudra cap, 2+ targets → 火遁之術(2266)
   4. [I] Raiton at mudra cap → 雷遁之術(2267)

**NIN.b11：Lv80–81** 分身術 (16493, Lv80, 90s, needs 50 忍氣): 5 stacks for 30s; each weaponskill triggers a fixed-potency clone hit (160 melee/ranged, 80 AoE) and +5 忍氣.
- 單體：
   1. [S] combo.last is 絕風 and 風纏 stacks>=1 → 旋風刃(2255)
   2. [S] combo.last is 絕風 and 風纏 stacks<=3 → 強甲破點突(3563)
   3. [S] combo.last is 絕風 and 風纏 stacks>=4 → 旋風刃(2255)
   4. [I] combo.last is 雙刃旋 → 絕風(2242)
   5. [I] otherwise → 雙刃旋(2240)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ targets → 通靈之術・大蝦蟆(7401)
   2. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   3. [S] Doton at 3+ targets staying 12s+ → 土遁之術(2270)
   4. [R] AoE combo start → 血雨飛花(2254)
   5. [R] AoE combo finisher → 八卦無刃殺(16488)
- 維持：
   1. [I] Suiton before Trick Attack/Kunai's Bane is ready → 水遁之術(2271)
- 爆發：
   1. [S] Bunshin on cooldown → 分身術(16493)
   2. [S] Kassatsu / Dokumori / Trick / TCJ as b8-b10 → 活殺自在(2264)
   3. [I] Trick Attack with 忍隱/Hide (replaced by Kunai's Bane at Lv92) → 攻其不備(2258)
   4. [I] Dream Within a Dream off cooldown → 夢幻三段(3566)
- 資源：
   1. [S] spend 忍氣>=50 in window → 六道輪迴(7402)
   2. [I] Meisui after Suiton (忍隱) when 忍氣<=50 → 命水(16489)
   3. [I] Katon at mudra cap, 2+ targets → 火遁之術(2266)
   4. [I] Raiton at mudra cap → 雷遁之術(2267)

**NIN.b12：Lv82–89** 殘影鐮鼬 (25774, Lv82): ranged AoE 700 (+10 忍氣), usable in 殘影鐮鼬預備 (45s after Bunshin). Lv84: 雙刃旋 220, 絕風 160, 飛刀 200. Lv88: 命水 empowers the next 六道輪迴 (500 per trait text).
- 單體：
   1. [S] combo.last is 絕風 and 風纏 stacks>=1 → 旋風刃(2255)
   2. [S] combo.last is 絕風 and 風纏 stacks<=3 → 強甲破點突(3563)
   3. [S] combo.last is 絕風 and 風纏 stacks>=4 → 旋風刃(2255)
   4. [I] combo.last is 雙刃旋 → 絕風(2242)
   5. [I] otherwise → 雙刃旋(2240)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ targets → 通靈之術・大蝦蟆(7401)
   2. [I] combo AoE → 血雨飛花(2254)
   3. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   4. [S] Doton at 3+ targets staying 12s+ → 土遁之術(2270)
   5. [R] AoE combo finisher → 八卦無刃殺(16488)
- 維持：
   1. [I] Suiton before Trick Attack/Kunai's Bane is ready → 水遁之術(2271)
- 爆發：
   1. [S] 殘影鐮鼬預備 present, in the Trick/Dokumori window → 殘影鐮鼬(25774)
   2. [I] 殘影鐮鼬預備 about to expire → 殘影鐮鼬(25774)
   3. [I] Trick Attack with 忍隱/Hide (replaced by Kunai's Bane at Lv92) → 攻其不備(2258)
   4. [I] Dream Within a Dream off cooldown → 夢幻三段(3566)
- 資源：
   1. [S] Meisui after Suiton for a stronger Bhavacakra (Lv88+) → 命水(16489)
   2. [I] Katon at mudra cap, 2+ targets → 火遁之術(2266)
   3. [I] Raiton at mudra cap → 雷遁之術(2267)

**NIN.b13：Lv90–91** 雷遁之術 grants 月影雷獸預備 (3 stacks, 30s; sheet: ends when a melee combo weaponskill is used). 月影雷獸爪 (25777, dash, ranged) / 月影雷獸牙 (25778, melee), each +5 忍氣.
- 單體：
   1. [S] 月影雷獸預備 present, in melee range → 月影雷獸牙(25778)
   2. [S] 月影雷獸預備 present, target outside melee → 月影雷獸爪(25777)
   3. [S] combo.last is 絕風 and 風纏 stacks>=1 → 旋風刃(2255)
   4. [S] combo.last is 絕風 and 風纏 stacks<=3 → 強甲破點突(3563)
   5. [S] combo.last is 絕風 and 風纏 stacks>=4 → 旋風刃(2255)
   6. [I] combo.last is 雙刃旋 → 絕風(2242)
   7. [I] otherwise → 雙刃旋(2240)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ targets → 通靈之術・大蝦蟆(7401)
   2. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   3. [S] Doton at 3+ targets staying 12s+ → 土遁之術(2270)
   4. [R] AoE combo start → 血雨飛花(2254)
   5. [R] AoE combo finisher → 八卦無刃殺(16488)
- 維持：
   1. [I] Suiton before Trick Attack/Kunai's Bane is ready → 水遁之術(2271)
- 爆發：
   1. [S] Raiton in the window to create Raiju stacks → 序列
   2. [I] Trick Attack with 忍隱/Hide (replaced by Kunai's Bane at Lv92) → 攻其不備(2258)
   3. [I] Dream Within a Dream off cooldown → 夢幻三段(3566)
   4. [S] Kassatsu off cooldown → 活殺自在(2264)
- 資源：
   1. [I] Meisui after Suiton (忍隱) when 忍氣<=50 → 命水(16489)
   2. [I] Katon at mudra cap, 2+ targets → 火遁之術(2266)

**NIN.b14：Lv92–95** Trick Attack becomes 百雷銃 (36958, Kunai's Bane, 700 AoE, +10% 15s, needs 忍隱). Lv94: 雙刃旋 300, 絕風 240, 旋風刃 220 (+100), 強甲 240, 風魔手裏劍 500, 雷遁 740, 水遁 580, 六道輪迴 400 (550 under 命水), Raiju 700.
- 單體：
   1. [S] combo.last is 絕風 and 風纏 stacks>=1 → 旋風刃(2255)
   2. [S] combo.last is 絕風 and 風纏 stacks<=3 → 強甲破點突(3563)
   3. [S] combo.last is 絕風 and 風纏 stacks>=4 → 旋風刃(2255)
   4. [I] combo.last is 雙刃旋 → 絕風(2242)
   5. [I] otherwise → 雙刃旋(2240)
   6. [S] Raiju stacks present → 月影雷獸牙(25778)
- 範圍技（臨界敵數 4）：
   1. [S] combo AoE at 4+ (3+ with Doton) → 血雨飛花(2254)
   2. [S] Katon 2+ with Doton else 3+; Doton 2+ if they stay the full duration → 序列
   3. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   4. [S] Doton at 3+ targets staying 12s+ → 土遁之術(2270)
   5. [R] AoE combo finisher → 八卦無刃殺(16488)
- 爆發：
   1. [S] Kunai's Bane with 忍隱 up, on cooldown → 百雷銃(36958)
   2. [I] Dream Within a Dream off cooldown → 夢幻三段(3566)
   3. [S] Kassatsu off cooldown → 活殺自在(2264)
   4. [S] Dokumori in the Trick window → 介毒之術(36957)
- 資源：
   1. [S] spend 忍氣, 1-2 targets → 六道輪迴(7402)
   2. [I] Meisui after Suiton (忍隱) when 忍氣<=50 → 命水(16489)
   3. [S] Hellfrog Medium to spend 忍氣 at 3+ targets → 通靈之術・大蝦蟆(7401)
   4. [I] Raiton at mudra cap → 雷遁之術(2267)

**NIN.b15：Lv96–99** Lv96: 介毒之術 grants 秘技預備 (30s): 六道輪迴 -> 是生滅法 (36960, 700; 850 under 命水), 通靈之術・大蝦蟆 -> 通靈之術・蝦蟆仙 (36959, 400 AoE).
- 單體：
   1. [S] combo.last is 絕風 and 風纏 stacks>=1 → 旋風刃(2255)
   2. [S] combo.last is 絕風 and 風纏 stacks<=3 → 強甲破點突(3563)
   3. [S] combo.last is 絕風 and 風纏 stacks>=4 → 旋風刃(2255)
   4. [I] combo.last is 雙刃旋 → 絕風(2242)
   5. [I] otherwise → 雙刃旋(2240)
- 範圍技（臨界敵數 14）：
   1. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   2. [S] Doton at 3+ targets staying 12s+ → 土遁之術(2270)
   3. [R] AoE combo start → 血雨飛花(2254)
   4. [R] AoE combo finisher → 八卦無刃殺(16488)
   5. [S] Goka Mekkyaku under Kassatsu at 3+ targets → 劫火滅卻之術(16491)
- 維持：
   1. [I] Suiton before Trick Attack/Kunai's Bane is ready → 水遁之術(2271)
- 爆發：
   1. [S] 秘技預備: Zesho Meppo at 1 target → 是生滅法(36960)
   2. [S] 秘技預備: Deathfrog Medium at 2+ targets → 通靈之術・蝦蟆仙(36959)
   3. [S] Dokumori at the start of the 2-minute window → 介毒之術(36957)
   4. [I] Dream Within a Dream off cooldown → 夢幻三段(3566)
- 資源：
   1. [I] Meisui after Suiton (忍隱) when 忍氣<=50 → 命水(16489)
   2. [S] Hellfrog Medium to spend 忍氣 at 3+ targets → 通靈之術・大蝦蟆(7401)
   3. [I] Katon at mudra cap, 2+ targets → 火遁之術(2266)
   4. [I] Raiton at mudra cap → 雷遁之術(2267)

**NIN.b16：Lv100–100** 天地人 grants 天理人道預備 (30s): 天理人道 (36961, 1100 AoE). Level cap kit.
- 單體：
   1. [S] combo.last is 絕風 and 風纏 stacks>=1 → 旋風刃(2255)
   2. [S] combo.last is 絕風 and 風纏 stacks<=3 → 強甲破點突(3563)
   3. [S] combo.last is 絕風 and 風纏 stacks>=4 → 旋風刃(2255)
   4. [I] combo.last is 雙刃旋 → 絕風(2242)
   5. [I] otherwise → 雙刃旋(2240)
- 範圍技（臨界敵數 4）：
   1. [S] Huton at 3+ targets (instead of Suiton) → 風遁之術(2269)
   2. [S] Doton at 3+ targets staying 12s+ → 土遁之術(2270)
   3. [R] AoE combo start → 血雨飛花(2254)
   4. [R] AoE combo finisher → 八卦無刃殺(16488)
   5. [S] Goka Mekkyaku under Kassatsu at 3+ targets → 劫火滅卻之術(16491)
- 爆發：
   1. [S] 天理人道預備 present: use after TCJ → 天理人道(36961)
   2. [S] 2-minute window: Ten Chi Jin → 天地人(7403)
   3. [I] Dream Within a Dream off cooldown → 夢幻三段(3566)
   4. [S] Kassatsu off cooldown → 活殺自在(2264)
- 資源：
   1. [I] Meisui after Suiton (忍隱) when 忍氣<=50 → 命水(16489)
   2. [S] Hellfrog Medium to spend 忍氣 at 3+ targets → 通靈之術・大蝦蟆(7401)
   3. [I] Katon at mudra cap, 2+ targets → 火遁之術(2266)
   4. [I] Raiton at mudra cap → 雷遁之術(2267)

### SMN 召喚士（job，12 個區間）

**SMN.b1：Lv30–39** Job change at Lv30 (quest-gated). 火神召喚 (25805, replaces 紅寶石召喚, 500 potency Ifrit hit, 2 fire stacks), 土神召喚 (25806, Lv35, replaces 黃寶石召喚, 4 earth stacks), 中毀滅 (172, 270 potency).
- 單體：
   1. [S] Spend attunement (any) → 寶石耀(25883)
   2. [S] Spend attunement (earth) → 寶石耀(25883)
   3. [R] Arcanum present: Ifrit then Titan (Lv35) then Emerald/Garuda line → 火神召喚(25805) / 土神召喚(25806)
   4. [S] Emerald arcanum (Lv30-44 uses 綠寶石召喚 until Garuda at Lv45) → 綠寶石召喚(25804)
   5. [I] Filler: Ruin II (270) → 中毀滅(172)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies, attunement stacks left: Precious Brilliance → 寶石輝(25884)
   2. [S] 3+ enemies filler → 迸裂(16511)
- 爆發：
   1. [S] 乙太蓄能 on cooldown, then primals → 乙太蓄能(25800)
   2. [S] 吸取能量 on cooldown → 吸取能量(16508)
- 資源：
   1. [S] Fester single target with stacks (AoE spender arrives Lv40) → 潰爛爆發(181)
   2. [R] Lucid Dreaming at low MP → 醒夢(7562)

**SMN.b2：Lv40–49** 痛苦火光 (3578, Lv40, 150 potency AoE oGCD, spends stacks), 沉穩詠唱 (7559, Lv44), 風神召喚 (25807, Lv45, replaces 綠寶石召喚). Trait 69 (Lv40): damage x1.3.
- 單體：
   1. [S] Spend attunement → 寶石耀(25883)
   2. [R] Arcanum present: Titan, Garuda (Lv45), Ifrit → 土神召喚(25806) / 風神召喚(25807) / 火神召喚(25805)
   3. [S] Filler Ruin II → 中毀滅(172)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies: Painflare as the stack spender → 痛苦火光(3578)
   2. [S] 3+ enemies with stacks of attunement → 寶石輝(25884)
   3. [S] 3+ enemies → 迸裂(16511)
- 爆發：
   1. [S] 乙太蓄能 / 吸取能量 on cooldown → 乙太蓄能(25800)
- 資源：
   1. [S] Fester (single target) with stacks → 潰爛爆發(181)

**SMN.b3：Lv50–57** Trait 471 (Lv50): primal strikes upgrade (燃燒強擊 -> 地獄火焰, a 600 potency 5m cone per row 25805 text; 碎岩 -> 大地之怒; 大氣斬 -> 大氣爆發). 能量抽取 (16510, Lv52): AoE Energy Drain (100 potency, shares cd with 吸取能量). 大毀滅 (3579, Lv54, replaces 中毀滅). Trait 473.
- 單體：
   1. [S] Filler: Ruin III → 大毀滅(3579) / 中毀滅(172)
   2. [S] Spend attunement (any) → 寶石耀(25883)
   3. [R] Arcanum: Titan, Garuda, Ifrit → 土神召喚(25806) / 風神召喚(25807) / 火神召喚(25805)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies: Energy Siphon replaces Energy Drain → 能量抽取(16510)
   2. [S] 3+ enemies: Painflare → 痛苦火光(3578)
   3. [S] 3+ enemies: Precious Brilliance while attunement stacks → 寶石輝(25884)
   4. [S] 3+ enemies: Outburst → 迸裂(16511)
- 爆發：
   1. [S] 吸取能量 on cooldown (1-2 targets) → 吸取能量(16508)
   2. [S] 乙太蓄能 on cooldown; primals in order → 乙太蓄能(25800)
- 資源：
   1. [S] Fester single target → 潰爛爆發(181)

**SMN.b4：Lv58–65** 乙太蓄能 becomes 龍神附體 (3581, Lv58, 60s own cooldown, 15s: 大毀滅 -> 星極脈衝, 迸裂 -> 星極火光, grants all three arcana). 星極超流 (25822, Lv60): becomes Deathflare after the trance. 超毀滅 (7426, Lv62): Ruin IV from Energy Drain/Siphon (60s, AoE with 60% falloff).
- 單體：
   1. [S] While 龍神附體 is active: spam 星極脈衝 (the transformed Ruin III) → 大毀滅(3579)
   2. [S] Ruin IV (Lv62) when 超毀滅預備 is up and no trance/primal is running → 超毀滅(7426)
   3. [S] Spend attunement (any) → 寶石耀(25883)
   4. [R] Arcanum: Titan, Garuda, Ifrit → 土神召喚(25806) / 風神召喚(25807) / 火神召喚(25805)
   5. [S] Filler Ruin III → 大毀滅(3579)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies during trance: 星極火光 (迸裂 button) → 迸裂(16511)
   2. [S] 3+ enemies: Energy Siphon / Painflare / Precious Brilliance / Outburst → 能量抽取(16510)
   3. [S] 3+ enemies: Painflare → 痛苦火光(3578)
   4. [S] 3+ enemies: Outburst → 迸裂(16511)
- 爆發：
   1. [S] 龍神附體 on cooldown in combat (starts the burst window) → 龍神附體(3581)
   2. [S] 星極超流 once, inside the trance (becomes Deathflare) → 星極超流(25822)
   3. [S] 吸取能量 on cooldown → 吸取能量(16508)
- 資源：
   1. [S] Fester inside the trance window (hold stacks for it) → 潰爛爆發(181)

**SMN.b5：Lv66–69** 灼熱之光 (25801, Lv66, 120s): +5% damage for self and party for 20s (TC sheet; the Balance leveling page still says 3%).
- 單體：
   1. [S] In trance: 星極脈衝 → 大毀滅(3579)
   2. [S] Ruin IV when ready (not during trance) → 超毀滅(7426)
   3. [S] Spend attunement → 寶石耀(25883)
   4. [R] Arcanum: Titan, Garuda, Ifrit; filler Ruin III → 土神召喚(25806) / 風神召喚(25807) / 火神召喚(25805)
   5. [S] Filler → 大毀滅(3579)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies: Outburst / Painflare / Energy Siphon → 迸裂(16511)
- 爆發：
   1. [S] 灼熱之光 on its cooldown, aligned with other party raid buffs, first oGCD of the trance window → 灼熱之光(25801)
   2. [S] 龍神附體 on cooldown → 龍神附體(3581)
   3. [S] 星極超流 in trance → 星極超流(25822)
   4. [S] 吸取能量 on cooldown → 吸取能量(16508)
- 資源：
   1. [S] Fester / 吸取能量 → 潰爛爆發(181)

**SMN.b6：Lv70–73** 龍神附體 becomes 龍神召喚 (7427, Lv70): 15s, summons the demi-primal (Bahamut), enables 龍神迸發 (7429, Enkindle, 1300 potency, 20s). Lv72: 寶石耀 becomes Ruby/Topaz/Emerald Rite.
- 單體：
   1. [S] In window: 星極脈衝 → 大毀滅(3579)
   2. [S] After the window: Titan, Ifrit, Garuda in turn, spending every attunement stack → 土神召喚(25806) / 火神召喚(25805) / 風神召喚(25807)
   3. [S] Ruin IV between windows (not during demi) → 超毀滅(7426)
   4. [S] Filler Ruin III → 大毀滅(3579)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies → 迸裂(16511)
- 爆發：
   1. [S] 龍神召喚 on cooldown in combat (the 60s cycle) → 龍神召喚(7427)
   2. [S] 龍神迸發 (Enkindle Bahamut) as soon as the demi-primal is out → 龍神迸發(7429)
   3. [S] 灼熱之光 early in the window → 灼熱之光(25801)
   4. [S] 吸取能量 on cooldown → 吸取能量(16508)
- 資源：
   1. [S] Hold Aetherflow for the demi window: Fester x2 after Enkindle, then Deathflare → 潰爛爆發(181)

**SMN.b7：Lv74–79** 迸裂 -> 三重災禍 (25826, Lv74, 120 potency AoE). Lv72 Rite spells already active (寶石耀 replaced by Ruby/Topaz/Emerald Rite).
- 單體：
   1. [S] In window: 星極脈衝 → 大毀滅(3579)
   2. [S] Spend attunement via Rite spells → 寶石耀(25883)
   3. [S] Primals in turn → 土神召喚(25806) / 火神召喚(25805) / 風神召喚(25807)
   4. [S] Ruin IV → 超毀滅(7426)
   5. [S] Filler Ruin III → 大毀滅(3579)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies: Tri-disaster → 三重災禍(25826)
   2. [S] 3+ enemies: Painflare / Energy Siphon / Precious Brilliance → 痛苦火光(3578)
- 爆發：
   1. [S] 龍神召喚 / 龍神迸發 / 灼熱之光 on cooldown → 龍神召喚(7427)
   2. [S] 吸取能量 → 吸取能量(16508)
- 資源：
   1. [S] Fester (hold for demi window) → 潰爛爆發(181)

**SMN.b8：Lv80–85** Lv80: 龍神召喚 becomes 鳳凰召喚 after a Bahamut window (Phoenix: 星極脈衝 -> Fountain of Fire, Rekindle heal; shares the button and cooldown, alternate Bahamut/Phoenix). Lv82: 寶石輝 -> Ruby/Topaz/Emerald Catastrophe. Lv84 trait 479: 大毀滅 310, 紅寶石之儀 510, 黃寶石之儀 330, 綠寶石之儀 230.
- 單體：
   1. [S] In window: 星極脈衝 / Fountain of Fire → 大毀滅(3579)
   2. [I] Ruby Rite (510) > Topaz Rite (330) vs Ruin III (310) vs Emerald Rite (230): spend Ruby and Topaz stacks first… → 寶石耀(25883)
   3. [S] Primals Titan, Ifrit, Garuda in turn → 土神召喚(25806) / 火神召喚(25805) / 風神召喚(25807)
   4. [S] Ruin IV (between demi phases) → 超毀滅(7426)
   5. [S] Filler Ruin III → 大毀滅(3579)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies: Tri-disaster / Catastrophe / Astral Flare / Painflare / Energy Siphon → 三重災禍(25826)
- 爆發：
   1. [S] 龍神召喚 / 鳳凰召喚 on the 60s cycle; Phoenix on odd minutes → 龍神召喚(7427)
   2. [S] Enkindle (龍神迸發) when the demi appears → 龍神迸發(7429)
   3. [S] 灼熱之光 aligned with party buffs → 灼熱之光(25801)
   4. [S] 吸取能量 → 吸取能量(16508)
- 資源：
   1. [S] Spend stacks in the demi window (Fester x2 per drain) → 潰爛爆發(181)

**SMN.b9：Lv86–89** Trait 503 (Lv86): 星極超流 changes after a primal: 深紅旋風 (Crimson Cyclone, after Ifrit), 山崩 (Mountain Buster, after Topaz Rite/Catastrophe), 螺旋氣流 (Slipstream, after Garuda). Lv88: 守護之光 gets 2 charges.
- 單體：
   1. [S] 螺旋氣流 (Slipstream): 3s hardcast GCD after Garuda; can be swiftcast under buffs → 星極超流(25822)
   2. [S] 深紅旋風 then 深紅強襲 (Ifrit) only when melee range is safe → 星極超流(25822)
   3. [S] Spend Rite stacks (Ruby, Topaz, then Emerald) → 寶石耀(25883)
   4. [S] Primals: Titan first in opener → 土神召喚(25806) / 風神召喚(25807) / 火神召喚(25805)
   5. [S] Ruin IV → 超毀滅(7426)
   6. [S] Filler Ruin III → 大毀滅(3579)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies → 三重災禍(25826)
- 爆發：
   1. [S] 山崩 (Mountain Buster) immediately after each Topaz Rite/Catastrophe → 星極超流(25822)
   2. [S] 龍神召喚 / 鳳凰召喚 and Enkindle on the 60s cycle → 龍神召喚(7427)
   3. [S] 灼熱之光 aligned with party buffs → 灼熱之光(25801)
- 資源：
   1. [S] Fester x2 per Energy Drain inside demi windows → 潰爛爆發(181)

**SMN.b10：Lv90–95** Lv90 trait 481: 火/土/風神召喚 become II versions (Ifrit II etc., 800 potency AoE strikes after the Lv94 trait). Lv92: 潰爛爆發 -> 壞死爆發 (36990, 460 potency). Lv94 trait 664: 大毀滅 400, 星極脈衝 500, 超毀滅 520, 紅寶石之儀 580, 黃寶石之儀 340, 綠寶石之儀 280.
- 單體：
   1. [S] Primals II: Titan II / Garuda II / Ifrit II then Rite spells; 山崩/螺旋氣流/深紅旋風 as in SMN.b9 → 土神召喚II(25839) / 風神召喚II(25840) / 火神召喚II(25838)
   2. [S] Spend Rite stacks → 寶石耀(25883)
   3. [S] Ruin IV (520 at Lv94) one per gap between demi phases; never during a demi phase → 超毀滅(7426)
   4. [S] Filler Ruin III (400 at Lv94) → 大毀滅(3579)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies: Painflare as stack spender → 痛苦火光(3578)
   2. [S] 3+ enemies: Tri-disaster / Energy Siphon → 三重災禍(25826)
- 爆發：
   1. [S] 吸取能量 on cooldown (2 stacks + Ruin IV) → 吸取能量(16508)
   2. [S] 龍神召喚 / 鳳凰召喚 / 龍神迸發 → 龍神召喚(7427)
   3. [S] 灼熱之光 → 灼熱之光(25801)
- 資源：
   1. [S] Spend Aetherflow with 壞死爆發, preferably inside the demi/raid-buff window → 壞死爆發(36990)

**SMN.b11：Lv96–99** 灼熱之閃 (36991, Lv96): 600 potency AoE, usable for 30s after 灼熱之光 (灼熱之閃預備).
- 單體：
   1. [S] Ruin IV and Ruin III as SMN.b10 → 超毀滅(7426)
   2. [S] Primals II / Rite spells → 土神召喚II(25839) / 風神召喚II(25840) / 火神召喚II(25838)
   3. [S] Filler → 大毀滅(3579)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies → 三重災禍(25826)
- 爆發：
   1. [S] 灼熱之閃 right after 灼熱之光 (inside the 20s window) → 灼熱之閃(36991)
   2. [S] 灼熱之光 aligned with party buffs → 灼熱之光(25801)
   3. [S] 吸取能量 on cooldown → 吸取能量(16508)
   4. [S] 龍神召喚 / 鳳凰召喚 / 龍神迸發 → 龍神召喚(7427)
- 資源：
   1. [S] 壞死爆發 in windows → 壞死爆發(36990)

**SMN.b12：Lv100–100** Trait 619 (Lv100): Solar Bahamut (烈日龍神召喚; same button 7427) joins Bahamut and Phoenix: Umbral Impulse/Umbral Flare, Sunflare; 日光普照 (36997, 500 heal) after Solar Bahamut. Demi order: Solar Bahamut (0s) -> Bahamut (60s) -> Solar Bahamut (120s) -> Phoenix (180s).
- 單體：
   1. [S] Solar Bahamut window: Umbral Impulse (transformed Ruin III) spam, Sunflare via Astral Flow, Enkindle Solar Ba… → 大毀滅(3579) / 星極超流(25822) / 龍神迸發(7429)
   2. [S] Between demis: three primals with Titan first, Ruin III + Ruin IV once each → 土神召喚II(25839) / 風神召喚II(25840) / 火神召喚II(25838)
   3. [S] Ruin IV → 超毀滅(7426)
   4. [S] Filler → 大毀滅(3579)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies → 三重災禍(25826)
- 爆發：
   1. [S] Demi order by 60s: Solar, Bahamut, Solar, Phoenix → 龍神召喚(7427)
   2. [S] Hold Aetherflow in Bahamut/Phoenix phases and dump into the next 120s Solar window: four buffed 壞死爆發 → 壞死爆發(36990)
   3. [S] 灼熱之光 then 灼熱之閃 → 灼熱之光(25801)
   4. [S] 灼熱之閃 → 灼熱之閃(36991)

### SCH 學者（job，13 個區間）

**SCH.s1：Lv1–17** Level-synced SCH kit (own cj28 rows, not ACN rows): 毀滅 (17869, 150 potency, MP 300), 毒化 (17864, Lv2, 20/tick 30s, instant, MP 300), 醫術 (190, Lv4), 朝日召喚 (17215, Lv4, Eos), 沉靜 (16560, Lv8, never use), 復原 (7568, Lv10), 復生 (173, Lv12), 醒夢 (7562, Lv14).
- 單體：
   1. [S] Otherwise Ruin → 毀滅(17869)
- 維持：
   1. [S] Eos not out → 朝日召喚(17215)
   2. [S] Target lacks own 毒化 or it has <=2.5s left (instant GCD, reapply only on expiry) → 毒化(17864)
   3. [I] Refresh timing → 毒化(17864)

**SCH.s2：Lv18–29** 即刻詠唱 (7561, Lv18), 仙光的低語 (16537, Lv20), 中度毒化 (17865, Lv26, replaces 毒化, 40/tick).
- 單體：
   1. [S] Stationary: Ruin → 毀滅(17869)
- 維持：
   1. [S] Target lacks own 中度毒化 or it has <=2.5s left (instant GCD, reapply only on expiry) → 中度毒化(17865)
   2. [I] Refresh timing → 中度毒化(17865)
   3. [S] While running between pulls: apply the DoT to as many mobs as possible → 毒化(17864) / 中度毒化(17865)

**SCH.c1：Lv30–37** Job change (quest-gated 66633): 鼓舞激勵之策 (185, Lv30, 300 heal + 鼓舞 shield; crit gives 激勵), 士氣高揚之策 (186, Lv35, AoE 200 heal + shield, quest 66634).
- 單體：
   1. [S] Ruin → 毀滅(17869)
- 維持：
   1. [S] Target lacks own 中度毒化 or it has <=2.5s left (instant GCD, reapply only on expiry) → 中度毒化(17865)
   2. [I] Refresh timing → 中度毒化(17865)

**SCH.c2：Lv38–44** 中毀滅 (17870, Lv38, instant, lower damage than Ruin), 異想的幻光 (16538, Lv40: +10% healing and magic mitigation), 沉穩詠唱 (7559, Lv44).
- 單體：
   1. [S] Ruin (hard cast 1.5s) → 毀滅(17869)
- 維持：
   1. [S] Target lacks own 中度毒化 or it has <=2.5s left (instant GCD, reapply only on expiry) → 中度毒化(17865)
   2. [I] Refresh timing → 中度毒化(17865)

**SCH.c3：Lv45–53** Aetherflow system: 乙太超流 (166, Lv45, 60s, MP +20% max, fills 3 stacks, combat only); 吸取能量 (167, Lv45, 100 potency, costs 1 stack); 生命活性法 (189, Lv45, 600 heal, 1 stack, quest-gated); 破陣法 (16539, Lv46, AoE around self); 營救 (7571, Lv48); 野戰治療陣 (188, Lv50, 1 stack…
- 單體：
   1. [S] 1 target: Ruin (same damage as Art of War here per Balance) → 毀滅(17869)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies within 5 of self: DoT all, then Art of War → 破陣法(16539)
- 維持：
   1. [S] Target lacks own 中度毒化 or it has <=2.5s left (instant GCD, reapply only on expiry) → 中度毒化(17865)
   2. [I] Refresh timing → 中度毒化(17865)
- 資源：
   1. [S] Use Aetherflow on cooldown after spending existing stacks → 乙太超流(166)
   2. [S] Spend leftover stacks on Energy Drain when Aetherflow is about to come off cooldown → 吸取能量(167)

**SCH.c4：Lv54–61** Lv54 trait 214: 毀滅 -> 氣炎法 (3584, Broil, 220), 中毀滅 160, 破陣法 165. 展開戰術 (3585, Lv56), 應急戰術 (3586, Lv58, 15s), 轉化 (3587, Lv60, 180s: fairy removed 30s, 3 Aetherflow stacks, +20% healing).
- 單體：
   1. [S] 1 target: Broil → 氣炎法(3584)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies: Art of War → 破陣法(16539)
- 維持：
   1. [S] Target lacks own 中度毒化 or it has <=2.5s left (instant GCD, reapply only on expiry) → 中度毒化(17865)
   2. [I] Refresh timing → 中度毒化(17865)
- 資源：
   1. [S] Aetherflow on cooldown when stacks are spent; leftovers to Energy Drain → 乙太超流(166)
   2. [S] Energy Drain overflow → 吸取能量(167)

**SCH.c5：Lv62–69** 深謀遠慮之策 (7434, Lv62, delayed 800 heal at <50% HP or on expiry, 1 stack), 魔炎法 (7435, Lv64, Broil II 240; Ruin II 180), 連環計 (7436, Lv66, 120s, +10% crit taken, 20s).
- 單體：
   1. [S] 1 target: Broil II (Ruin II if moving) → 魔炎法(7435)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies → 破陣法(16539)
- 維持：
   1. [S] Target lacks own 中度毒化 or it has <=2.5s left (instant GCD, reapply only on expiry) → 中度毒化(17865)
   2. [I] Refresh timing → 中度毒化(17865)
- 爆發：
   1. [S] Chain Stratagem on cooldown in raids; dungeons: use on a pack if the next boss is >2 minutes away, else save … → 連環計(7436)
- 資源：
   1. [S] Energy Drain overflow / Aetherflow → 吸取能量(167)
   2. [S] Aetherflow when stacks are 0 → 乙太超流(166)

**SCH.c6：Lv70–73** 乙太契約 (7437, Lv70): spends 10 fairy gauge per 3s tick for 300 HoT on a target within 30 of the fairy; gauge gains 10 per Aetherflow-spending action while the fairy/Seraph is out. Lv72: 毒化 -> 蠱毒法 (16540, Biolysis), 氣炎法 -> 死炎法 (16541, Broil III 255), Ruin II 200.
- 單體：
   1. [S] 1 target: Broil III (Ruin II if moving) → 死炎法(16541)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies: DoT all, then Art of War → 破陣法(16539)
- 維持：
   1. [S] Target lacks own 蠱毒法 or it has <=2.5s left (instant GCD, reapply only on expiry) → 蠱毒法(16540)
   2. [I] Refresh timing → 蠱毒法(16540)
- 爆發：
   1. [S] Chain Stratagem as c5 → 連環計(7436)
- 資源：
   1. [S] Aetherflow / Energy Drain overflow → 吸取能量(167)

**SCH.c7：Lv74–79** 秘策 (16542, Lv74, 90s: next Adloquium/Succor/Indomitability/Excogitation free and guaranteed crit, 15s), 異想的祥光 (16543, Lv76, Fey Blessing 320 AoE), Lv78 trait 313: 野戰治療陣 gains a regen (top Aetherflow heal).
- 單體：
   1. [S] 1 target: Broil III (Ruin II if moving) → 死炎法(16541)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies → 破陣法(16539)
- 維持：
   1. [S] Target lacks own 蠱毒法 or it has <=2.5s left (instant GCD, reapply only on expiry) → 蠱毒法(16540)
   2. [I] Refresh timing → 蠱毒法(16540)
- 爆發：
   1. [S] Chain Stratagem → 連環計(7436)
- 資源：
   1. [S] Energy Drain overflow before Aetherflow is ready → 吸取能量(167)

**SCH.c8：Lv80–84** 熾天召喚 (16545, Lv80, 120s, Eos replaced by Seraph for 22s, Seraph commands) and 慰藉 (16546, Lv80, 2 charges, 250 heal + shield 100%). Lv82: 氣炎系 -> 極炎法 (25865, Broil IV), 破陣法 -> 裂陣法 (25866, 180).
- 單體：
   1. [S] 1 target: Broil IV (Ruin II if moving) → 極炎法(25865) / 死炎法(16541)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies → 裂陣法(25866)
- 維持：
   1. [S] Target lacks own 蠱毒法 or it has <=2.5s left (instant GCD, reapply only on expiry) → 蠱毒法(16540)
   2. [I] Refresh timing → 蠱毒法(16540)
- 爆發：
   1. [S] Chain Stratagem → 連環計(7436)
- 資源：
   1. [S] Energy Drain overflow → 吸取能量(167)

**SCH.c9：Lv85–91** Lv85 trait 493: 醫術 450, 仙光的擁抱 180, 鼓舞激勵之策 shield 180% of healing, 士氣高揚之策 160%, 熾天的幕簾 180. 生命回生法 (25867, Lv86, Protraction), 展開戰術 recast 90s (Lv88), 疾風怒濤之計 (25868, Lv90, Expedient).
- 單體：
   1. [S] 1 target: Broil IV (Ruin II if moving) → 極炎法(25865)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies → 裂陣法(25866)
- 維持：
   1. [S] Target lacks own 蠱毒法 or it has <=2.5s left (instant GCD, reapply only on expiry) → 蠱毒法(16540)
   2. [I] Refresh timing → 蠱毒法(16540)
- 爆發：
   1. [S] Chain Stratagem → 連環計(7436)
- 資源：
   1. [S] Energy Drain overflow → 吸取能量(167)

**SCH.c10：Lv92–99** Lv92 trait 627: 連環計 grants 埋伏之毒預備 (30s) for 埋伏之毒 (37012, 140 AoE DoT 15s). Lv94 trait 656: 蠱毒法 DoT 80 per tick (TC), 極炎法 320. Lv96: 士氣高揚之策 -> 意氣軒昂之策 (37013). Lv98: 秘策 recast 60s.
- 單體：
   1. [S] 1 target: Broil IV (320 at Lv94), Ruin II if moving → 極炎法(25865)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies → 裂陣法(25866)
- 維持：
   1. [S] Target lacks own 蠱毒法 or it has <=2.5s left (instant GCD, reapply only on expiry) → 蠱毒法(16540)
   2. [I] Refresh timing → 蠱毒法(16540)
- 爆發：
   1. [S] Chain Stratagem on cooldown; then Baneful Impaction within 30s during raid buffs (single target) or at the st… → 連環計(7436)
   2. [S] 埋伏之毒 while 埋伏之毒預備 is up, inside the buff window → 埋伏之毒(37012)
- 資源：
   1. [S] Energy Drain overflow; Game8 Lv100 rotation: Aetherflow after Biolysis, then Energy Drain between Broil IVs → 吸取能量(167)

**SCH.c11：Lv100–100** 熾天附體 (37014, Lv100, 180s, 20s HoT 100, 鼓舞激勵之策 -> 顯靈之章, 意氣軒昂之策 -> 降臨之章 instant, Emergency Tactics reset to 1s recast, cannot be used with Dissipation).
- 單體：
   1. [S] Broil IV, Ruin II if moving → 極炎法(25865)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies → 裂陣法(25866)
- 維持：
   1. [S] Target lacks own 蠱毒法 or it has <=2.5s left (instant GCD, reapply only on expiry) → 蠱毒法(16540)
   2. [I] Refresh timing → 蠱毒法(16540)
- 爆發：
   1. [S] Chain Stratagem + Baneful Impaction inside raid buffs → 連環計(7436) / 埋伏之毒(37012)
   2. [S] Dissipation as damage: spend its 3 stacks on Energy Drain after the fairy abilities → 轉化(3587)
- 資源：
   1. [S] Energy Drain overflow → 吸取能量(167)

### DRK 暗黑騎士（job，13 個區間）

**DRK.b1：Lv1–29** Sync-only: DRK is not startable below Lv30 (S11 Console Games Wiki: job starts at Lv30; Balance S2 labels Lv1-25 as background). Kit by sheet: 重斬 (1), 吸收斬 (2), 釋放 (6, AoE with enmity), 鐵壁 (8), 深惡痛絕 (10, Grit), 下踢 (12), 傷殘 (15 Unmend) and 挑釁 (15), 插言 (18), 雪仇 …
（僅等級同步，不可直接開始）
- 單體：
   1. [I] combo.last is 吸收斬 (Lv26+) → 噬魂斬(3632)
   2. [S] combo.last is 重斬 (Lv2+) → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ targets (Lv6+) → 釋放(3621)

**DRK.b2：Lv30–34** Startable from Lv30 (S11). 暗黑波動 (16466, 3000 MP, 100 potency line AoE) grants 暗黑 (Darkside: +10% damage 30s, +30s per cast, cap 60s). 親疏自行 (Lv32, role).
- 單體：
   1. [S] combo.last is 吸收斬 → 噬魂斬(3632)
   2. [S] combo.last is 重斬 → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ targets (Lv30-39) → 釋放(3621)
- 維持：
   1. [S] Darkside absent → 暗黑波動(16466)
- 資源：
   1. [S] MP >= 3000: cast Flood at pull start and whenever Darkside would lapse → 暗黑波動(16466)

**DRK.b3：Lv35–39** 嗜血 (3625, Lv35, 60s): 3 stacks over 15s, each hit restores MP. 暗影牆 (3636, Lv38).
- 單體：
   1. [S] combo.last is 吸收斬 → 噬魂斬(3632)
   2. [S] combo.last is 重斬 → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ targets → 釋放(3621)
- 爆發：
   1. [S] Blood Weapon on cooldown during pulls → 嗜血(3625)
- 資源：
   1. [S] MP >= 3000 and Darkside <=30s → 暗黑波動(16466)

**DRK.b4：Lv40–49** 暗黑鋒 (16467, 300 potency single target, 3000 MP) and 剛魂 (16468, AoE combo finisher after 釋放, combo success restores MP and +20 暗血). 棄明投暗 (3634, Lv45), 退避 (7537, Lv48).
- 單體：
   1. [S] combo.last is 吸收斬 → 噬魂斬(3632)
   2. [S] combo.last is 重斬 → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
- 範圍技（臨界敵數 2）：
   1. [S] combo.last is 釋放 → 剛魂(16468)
   2. [S] 2+ targets: Unleash > Stalwart Soul combo → 釋放(3621)
- 爆發：
   1. [S] Blood Weapon on cooldown → 嗜血(3625)
- 資源：
   1. [S] MP>=3000, 1-2 targets: Edge of Darkness → 暗黑鋒(16467)
   2. [S] MP>=3000, 3+ targets: Flood of Darkness → 暗黑波動(16466)

**DRK.b5：Lv50–55** 行屍走肉 (3638, Lv50, 300s), 腐穢大地 (3639, Lv52, 90s, ground 50 potency x 15s), 暗影步 (36926, Lv54, 2 charges, 30s, enmity).
- 單體：
   1. [S] combo.last is 吸收斬 → 噬魂斬(3632)
   2. [S] combo.last is 重斬 → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
- 範圍技（臨界敵數 2）：
   1. [S] combo.last is 釋放 → 剛魂(16468)
   2. [S] 2+ targets → 釋放(3621)
- 爆發：
   1. [S] Salted Earth on cooldown, at the start of a pull of long-lived targets → 腐穢大地(3639)
   2. [S] Blood Weapon on cooldown → 嗜血(3625)
- 資源：
   1. [S] MP>=3000 1-2 targets → 暗黑鋒(16467)
   2. [S] MP>=3000 3+ targets → 暗黑波動(16466)

**DRK.b6：Lv56–61** 吸血深淵 (3641, Lv56, AoE 240, restores HP 500 and MP, 60s), 精雕怒斬 (3643, Lv60, ST, shares cooldown). Lv62 follows in b7.
- 單體：
   1. [S] combo.last is 吸收斬 → 噬魂斬(3632)
   2. [S] combo.last is 重斬 → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
- 範圍技（臨界敵數 2）：
   1. [S] combo.last is 釋放 → 剛魂(16468)
   2. [S] 2+ targets → 釋放(3621)
   3. [S] 3+ targets: Abyssal Drain on cooldown → 吸血深淵(3641)
- 爆發：
   1. [S] Carve and Spit on cooldown, 1-2 targets (Lv60) → 精雕怒斬(3643)
   2. [S] Salted Earth / Blood Weapon on cooldown → 腐穢大地(3639)
- 資源：
   1. [S] MP>=3000 1-2 targets → 暗黑鋒(16467)
   2. [S] MP>=3000 3+ targets → 暗黑波動(16466)

**DRK.b7：Lv62–67** Blood gauge (暗血) system: 血濺 (7392, Lv62, ST, 50 暗血) and 寂滅 (7391, Lv64, AoE, 50 暗血); 噬魂斬/剛魂 combo success +20 暗血; Lv66 trait adds +10 暗血 per hit during 嗜血. 暗黑佈道 (16471, Lv66).
- 單體：
   1. [S] combo.last is 吸收斬 → 噬魂斬(3632)
   2. [S] combo.last is 重斬 → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
   4. [S] 暗血>=50, 1-2 targets (spend before combo overcap) → 血濺(7392)
- 範圍技（臨界敵數 2）：
   1. [S] 暗血>=50, 3+ targets → 寂滅(7391)
   2. [S] combo.last is 釋放 → 剛魂(16468)
   3. [S] 2+ targets → 釋放(3621)
   4. [S] Abyssal Drain on cooldown at 3+ targets → 吸血深淵(3641)
- 爆發：
   1. [S] Carve and Spit / Abyssal Drain / Salted Earth on cooldown → 精雕怒斬(3643)
   2. [S] Salted Earth on cooldown → 腐穢大地(3639)
- 資源：
   1. [I] gauge: never cap 暗血 at 100; spend at 50+ when next combo finisher would overflow → 血濺(7392)
   2. [S] MP>=3000 → 暗黑鋒(16467)
   3. [S] Flood of Darkness, MP>=3000, 3+ targets or Darkside refresh → 暗黑波動(16466)

**DRK.b8：Lv68–73** 血亂 (7390, Lv68, 60s) replaces 嗜血: 3 stacks of 血亂 + 嗜血 for 15s, Bloodspiller/Quietus cost no 暗血 and give MP. 至黑之夜 (7393, Lv70).
- 單體：
   1. [S] combo.last is 吸收斬 → 噬魂斬(3632)
   2. [S] combo.last is 重斬 → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
   4. [S] 血亂 stacks present: free Bloodspiller → 血濺(7392)
   5. [S] 暗血>=50, 1-2 targets → 血濺(7392)
- 範圍技（臨界敵數 2）：
   1. [S] 血亂 stacks present, 3+ targets → 寂滅(7391)
   2. [S] 暗血>=50, 3+ targets → 寂滅(7391)
   3. [S] combo.last is 釋放 → 剛魂(16468)
   4. [S] 2+ targets → 釋放(3621)
   5. [S] Abyssal Drain on cooldown at 3+ targets → 吸血深淵(3641)
- 爆發：
   1. [S] Delirium on cooldown → 血亂(7390)
   2. [S] Carve and Spit / Abyssal Drain / Salted Earth on cooldown → 精雕怒斬(3643)
   3. [S] Salted Earth on cooldown → 腐穢大地(3639)
- 資源：
   1. [S] MP>=3000 spend: Edge 1-2 targets (Dark Arts from TBN makes it free) → 暗黑鋒(16467)
   2. [I] Dark Arts (暗技) present: free Edge/Flood → 暗黑鋒(16467)
   3. [S] Flood of Darkness, MP>=3000, 3+ targets or Darkside refresh → 暗黑波動(16466)

**DRK.b9：Lv74–79** Trait 74 (暗黑精通): 暗黑波動 -> 暗影波動 (16469, 160) and 暗黑鋒 -> 暗影鋒 (16470, 460). Edge 460 vs Flood 160/target: 3 targets 480 > 460.
- 單體：
   1. [S] combo.last is 吸收斬 → 噬魂斬(3632)
   2. [S] combo.last is 重斬 → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
   4. [S] 血亂 up or 暗血>=50, 1-2 targets → 血濺(7392)
- 範圍技（臨界敵數 2）：
   1. [S] 血亂 up or 暗血>=50, 3+ targets → 寂滅(7391)
   2. [S] combo AoE → 剛魂(16468)
   3. [S] 2+ targets (below Lv94) → 釋放(3621)
   4. [S] Abyssal Drain on cooldown at 3+ targets → 吸血深淵(3641)
- 維持：
   1. [I] Darkside <=30s remaining or absent, MP>=3000 (or Dark Arts) → 暗影鋒(16470)
- 爆發：
   1. [S] Delirium on cooldown → 血亂(7390)
   2. [S] Carve and Spit 1-2 / Abyssal 3+, Salted Earth → 精雕怒斬(3643)
   3. [S] Salted Earth on cooldown → 腐穢大地(3639)
- 資源：
   1. [S] MP>=3000 1-2 targets: Edge of Shadow → 暗影鋒(16470)
   2. [S] MP>=3000 3+ targets: Flood of Shadow → 暗影波動(16469)

**DRK.b10：Lv80–89** 掠影示現 (16472, Lv80, 120s, 20s): clone fights alongside you. 獻奉 (25754, Lv82). Lv84 traits: 重斬 180, 吸收斬 120, 噬魂斬 140; 傷殘 shortens 暗影步 cd by 5s. 腐穢黑暗 (25755, Lv86, 500 AoE, needs 腐穢大地). Lv88: Living Shadow hits 420.
- 單體：
   1. [S] combo.last is 吸收斬 → 噬魂斬(3632)
   2. [S] combo.last is 重斬 → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
   4. [S] 暗血>=50 / 血亂 up, 1-2 targets → 血濺(7392)
- 範圍技（臨界敵數 2）：
   1. [S] 3+ targets: Quietus → 寂滅(7391)
   2. [S] combo AoE (2+) → 釋放(3621)
   3. [S] Abyssal Drain on cooldown at 3+ targets → 吸血深淵(3641)
- 爆發：
   1. [S] Living Shadow as often as possible (after Abyssal Drain, before Bloodspiller) → 掠影示現(16472)
   2. [S] Delirium on cooldown → 血亂(7390)
   3. [S] Salt and Darkness while 腐穢大地 is active → 腐穢黑暗(25755)
   4. [S] Salted Earth on cooldown → 腐穢大地(3639)
- 資源：
   1. [S] MP>=3000 spend as b9 → 暗影鋒(16470)
   2. [S] MP>=3000, 3+ targets → 暗影波動(16469)

**DRK.b11：Lv90–95** 暗影使者 (25757, Lv90, 600 line AoE, 2 charges, 60s, needs 暗黑 status; sheet shows no HP/MP cost). Lv92: 暗影牆 -> 暗影衛 (36927). Lv94: 重斬 300, 吸收斬 240, 噬魂斬 260, 剛魂 120, 精雕怒斬 540, 血濺 600, 寂滅 240.
- 單體：
   1. [S] combo.last is 吸收斬 → 噬魂斬(3632)
   2. [S] combo.last is 重斬 → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
   4. [S] 暗血>=50 or 血亂 up, 1-2 targets → 血濺(7392)
- 範圍技（臨界敵數 2）：
   1. [S] combo AoE at 3+ (Lv94+) / 2+ (Lv90-93) → 釋放(3621)
   2. [S] Abyssal Drain on cooldown at 3+ targets → 吸血深淵(3641)
   3. [S] Quietus at 50 Blood (or Delirium stacks), 3+ targets → 寂滅(7391)
- 爆發：
   1. [S] Shadowbringer within the Delirium/Living Shadow window, 暗黑 up → 暗影使者(25757)
   2. [S] Living Shadow on cooldown → 掠影示現(16472)
   3. [S] Delirium on cooldown → 血亂(7390)
   4. [S] Salt and Darkness → 腐穢黑暗(25755)
- 資源：
   1. [S] MP>=3000 1-2 targets → 暗影鋒(16470)
   2. [S] MP>=3000 3+ targets → 暗影波動(16469)

**DRK.b12：Lv96–99** 血亂 effect: 血濺 -> 血紅亂 (36928, 620) > 報應 (36929, 720) > 戮山 (36930, 820, restores MP) combo; 寂滅 -> 刺穿 (36931, 300). Impalement breaks the Torcleaver combo.
- 單體：
   1. [S] combo.last is 吸收斬 → 噬魂斬(3632)
   2. [S] combo.last is 重斬 → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
   4. [S] 血亂 stacks present, 1-2 targets: Scarlet Delirium combo → 血紅亂(36928)
   5. [S] combo.last is 血紅亂 → 報應(36929)
   6. [S] combo.last is 報應 → 戮山(36930)
   7. [S] 暗血>=50 outside Delirium → 血濺(7392)
- 範圍技（臨界敵數 3）：
   1. [S] 血亂 up, 3+ targets → 刺穿(36931)
   2. [S] combo AoE at 3+ → 釋放(3621)
   3. [S] Abyssal Drain on cooldown at 3+ targets → 吸血深淵(3641)
   4. [S] Quietus at 50 Blood (or Delirium stacks), 3+ targets → 寂滅(7391)
- 爆發：
   1. [S] Delirium / Living Shadow / Shadowbringer / Salted Earth / Salt and Darkness on cooldown (as b11) → 血亂(7390)
   2. [S] Salted Earth on cooldown → 腐穢大地(3639)
   3. [S] Salt and Darkness while Salted Earth is active → 腐穢黑暗(25755)
   4. [S] Living Shadow on cooldown → 掠影示現(16472)
- 資源：
   1. [S] MP>=3000 → 暗影鋒(16470)
   2. [S] Flood of Shadow, MP>=3000, 3+ targets → 暗影波動(16469)

**DRK.b13：Lv100–100** Living Shadow grants 掠影的蔑視預備 (30s): 掠影的蔑視 (36932, 1000 line AoE, GCD) is usable once per Living Shadow cast. Level cap.
- 單體：
   1. [S] combo.last is 吸收斬 → 噬魂斬(3632)
   2. [S] combo.last is 重斬 → 吸收斬(3623)
   3. [S] otherwise → 重斬(3617)
   4. [S] 血亂 up: Scarlet Delirium combo → 血紅亂(36928)
   5. [S] Bloodspiller at 50 Blood (or Delirium stacks), 1-2 targets → 血濺(7392)
   6. [S] combo.last is Scarlet Delirium → 報應(36929)
   7. [S] combo.last is Comeuppance → 戮山(36930)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ targets: AoE combo, Impalement, Quietus, Flood, Abyssal Drain → 釋放(3621)
   2. [S] Abyssal Drain on cooldown at 3+ targets → 吸血深淵(3641)
   3. [S] Quietus at 50 Blood (or Delirium stacks), 3+ targets → 寂滅(7391)
   4. [S] Impalement under Delirium at 3+ targets → 刺穿(36931)
- 爆發：
   1. [S] Disesteem when 掠影的蔑視預備 present → 掠影的蔑視(36932)
   2. [S] Living Shadow early in the opener → 掠影示現(16472)
   3. [S] Shadowbringer: hold both charges for the 2-minute buffs → 暗影使者(25757)
   4. [S] Delirium: enter with 暗血<=70 to avoid overcap → 血亂(7390)
- 資源：
   1. [S] MP: Edge when about to overcap, lose Darkside or in burst; keep 5 spenders per buff window → 暗影鋒(16470)
   2. [S] Disesteem/Torcleaver/Blood Weapon MP gain: weave Edge before the MP-granting hit lands → 暗影鋒(16470)
   3. [S] Flood of Shadow, MP>=3000, 3+ targets → 暗影波動(16469)

### AST 占星術師（job，9 個區間）

起始等級：30。

**AST.b1：Lv30–39** Job start. All Lv1-26 base actions are available at once: 凶星 (3596, cast 1.5, 150 potency), 燒灼 DoT (3599, 50 per tick, 30s, instant), 吉星 (3594), 福星 (3610), 陽星 (3600), 先天稟賦 (3614), 光速, 即刻詠唱, 醒夢, 復原, 生辰. New at 30: 星極抽卡 (37017) + 出卡I-III with six arcana. 吉星相位 (…
- 單體：
   1. [S] Target will live >= 15s and 燒灼 is absent or has <= 3s left → 燒灼(3599)
   2. [S] 燒灼 has <= 3s left (refresh before expiry, do not clip a running tick more than needed) → 燒灼(3599)
   3. [I] Otherwise (DoT healthy, or target dying within 15s) → 凶星(3596)
- 爆發：
   1. [S] Draw is ready (55s recast) and the previous arcana set was fully played or the party is in combat → 星極抽卡(37017)
   2. [S] Holding 太陽神之衡 (Balance) or 戰爭神之槍 (Spear) → 出卡I(37019)
- 資源：
   1. [R] MP at or below ~80% and 醒夢 ready → 醒夢(7562)
   2. [I] Each Draw → 星極抽卡(37017)

**AST.b2：Lv40–49** 陽星相位 (3601, Lv40, quest unlock) is the group HoT+shield-capable heal; trait 技能效果提高II raises damage/heal to 1.3x (Lv40); 沉穩詠唱 (Lv44); 重力 (3615, Lv45, 120 potency AoE, quest unlock); 熾灼 (3608, Lv46) replaces 燒灼 at 60 per tick; 營救 (Lv48).
- 單體：
   1. [S] Target will live >= 15s and 熾灼 (燒灼 before Lv46) is absent or <= 3s left → 熾灼(3608) / 燒灼(3599)
   2. [I] Otherwise → 凶星(3596)
- 範圍技（臨界敵數 2）：
   1. [I] Two or more enemies within 8y of the target → 重力(3615)
- 爆發：
   1. [S] Draw ready → 星極抽卡(37017)
   2. [S] Holding a damage card → 出卡I(37019)
- 資源：
   1. [R] MP at or below ~80% → 醒夢(7562)

**AST.b3：Lv50–57** 占卜 (16552, Lv50, 120s, +6% damage 20s to self and nearby party), 星位合圖 (3612, Lv50, 120s, 20s: the partner receives 40% of your single-target heals).
- 單體：
   1. [S] Target will live >= 15s and 熾灼 absent or <= 3s → 熾灼(3608)
   2. [I] Lv54+ filler → 災星(3598)
   3. [I] Lv50-53 filler → 凶星(3596)
- 範圍技（臨界敵數 2）：
   1. [I] Two or more enemies near target → 重力(3615)
- 爆發：
   1. [S] Divination ready and the target will live >= 20s (use on trash packs too) → 占卜(16552)
   2. [I] Holding Balance/Spear and Divination is ready or active → 出卡I(37019)
   3. [S] Draw ready → 星極抽卡(37017)
- 資源：
   1. [R] MP at or below ~80% → 醒夢(7562)

**AST.b4：Lv58–63** 命運之輪 (3613, Lv58, 60s, 10% mitigation 5s + HoT 15s in a ring), 天星衝日 (16553, Lv60, 60s, 200 potency group heal + HoT), 地星 (7439, Lv62, 60s, 205 damage/540 heal after 10s, 310/720 after 20s). Trait: none new for damage.
- 單體：
   1. [S] Target lives >= 15s and 熾灼 absent or <= 3s → 熾灼(3608)
   2. [I] Filler → 災星(3598)
- 範圍技（臨界敵數 2）：
   1. [I] Two or more enemies near target → 重力(3615)
   2. [S] Pack of 3+ and Earthly Star ready (Lv62+) → 地星(7439)
- 爆發：
   1. [S] Divination ready → 占卜(16552)
   2. [I] Holding a damage card → 出卡I(37019)
   3. [S] Draw ready → 星極抽卡(37017)
- 資源：
   1. [I] Detonation window of the Star ending soon → 地星(7439)

**AST.b5：Lv64–71** 禍星 (7442, Lv64, 190 potency) replaces 災星. 光速 recharge shortens from 90s to 60s at Lv68. 小奧秘卡 (37022, Lv70) with trait 小奧秘卡精通: every Draw also grants 王冠之領主 (400 AoE damage, 7444) or 王冠之貴婦 (400 group heal, 7445).
- 單體：
   1. [S] Target lives >= 15s and 熾灼 absent or <= 3s → 熾灼(3608)
   2. [I] Filler → 禍星(7442)
- 範圍技（臨界敵數 2）：
   1. [I] Two or more enemies near target → 重力(3615)
   2. [S] Lord of Crowns held (Lv70+) and 2+ enemies → 小奧秘卡(37022)
- 爆發：
   1. [S] Divination ready → 占卜(16552)
   2. [I] Holding Balance/Spear/Lord of Crowns and Divination ready or active → 出卡I(37019) / 小奧秘卡(37022)
   3. [S] Draw ready → 星極抽卡(37017)
- 資源：
   1. [I] MP low → 星極抽卡(37017)
   2. [R] MP at or below ~80% → 醒夢(7562)

**AST.b6：Lv72–79** 焚灼 (16554, Lv72, DoT tick blank in sheet; 70 at Lv94) replaces 熾灼; 煞星 (16555, Lv72, 230 potency) replaces 禍星. 天星交錯 (16556, Lv74, 30s, 200 heal + shield 200% of heal, 30s). 天宮圖 (16557, Lv76, 60s, stored group heal). 先天稟賦 becomes 2 charges at Lv78.
- 單體：
   1. [S] Target lives >= 12-15s and 焚灼 absent or <= 3s → 焚灼(16554)
   2. [I] Filler → 煞星(16555)
- 範圍技（臨界敵數 3）：
   1. [I] Three or more enemies near target → 重力(3615)
   2. [S] Lord of Crowns held and 2+ enemies → 小奧秘卡(37022)
   3. [S] Earthly Star ready and 3+ enemies → 地星(7439)
- 爆發：
   1. [S] Divination ready → 占卜(16552)
   2. [I] Holding Balance/Spear (and Lord of Crowns) and Divination ready/active → 出卡I(37019) / 小奧秘卡(37022)
   3. [S] Draw ready → 星極抽卡(37017)
- 資源：
   1. [R] MP <= 80% → 醒夢(7562)
   2. [I] MP <= 70% and Draw ready → 星極抽卡(37017)

**AST.b7：Lv80–89** 中間學派 (16559, Lv80, 120s, 20s: +20% healing potency and barriers from 吉星相位/陽星相位). 落陷凶星 (25871) and 中重力 (25872) at Lv82. 擢升 (25873, Lv86, 60s, -10% damage 8s then 500 heal). Trait Lv85: 吉星 500, 陽星 400, 福星 800, 吉星相位 250, 陽星相位 250 potency. 天星交錯 becomes 2 charges …
- 單體：
   1. [S] Target lives >= 12-15s and 焚灼 absent or <= 3s → 焚灼(16554)
   2. [I] Lv82+ filler → 落陷凶星(25871)
   3. [I] Lv80-81 filler → 煞星(16555)
- 範圍技（臨界敵數 3）：
   1. [S] Three or more enemies near target → 中重力(25872) / 重力(3615)
   2. [S] Lord of Crowns held and 2+ enemies → 小奧秘卡(37022)
   3. [S] Earthly Star ready and 3+ enemies → 地星(7439)
- 爆發：
   1. [S] Divination ready → 占卜(16552)
   2. [I] Holding Balance/Spear/Lord and Divination ready or active → 出卡I(37019) / 小奧秘卡(37022)
   3. [S] Draw ready → 星極抽卡(37017)
- 資源：
   1. [R] MP <= 80% → 醒夢(7562)
   2. [I] MP <= 70% and Draw ready → 星極抽卡(37017)

**AST.b8：Lv90–99** 大宇宙 (25874, Lv90, 180s, GCD-less 270 AoE damage + damage-storing ring; 小宇宙 25875 releases it). 神諭 (37029, Lv92, 860 potency AoE oGCD, usable after 占卜 grants 神諭預備 30s). 先天稟賦 / 天星交錯 etc. unchanged. Lv94: 焚灼 tick 70, 落陷凶星 270, 中重力 140, 大宇宙 270. 陽星合相 (37030, Lv96…
- 單體：
   1. [S] 焚灼 absent or <= 3s and target lives >= 15s → 焚灼(16554)
   2. [S] Filler → 落陷凶星(25871)
- 範圍技（臨界敵數 3）：
   1. [S] Three or more enemies → 中重力(25872)
   2. [S] Oracle available (神諭預備, Lv92+) → 神諭(37029)
   3. [S] Pull start with a large pack → 大宇宙(25874)
   4. [S] Lord of Crowns held → 小奧秘卡(37022)
   5. [S] Earthly Star ready → 地星(7439)
- 爆發：
   1. [S] Divination ready (use on cooldown, trash included) → 占卜(16552)
   2. [S] Oracle available → 神諭(37029)
   3. [S] Hold Balance/Spear and Lord of Crowns for the two-minute Divination window → 出卡I(37019) / 小奧秘卡(37022)
   4. [S] Draw ready → 星極抽卡(37017)
- 資源：
   1. [R] MP <= 80% → 醒夢(7562)
   2. [I] MP <= 70% and Draw ready → 星極抽卡(37017)

**AST.b9：Lv100–100** 太陽星座 (37031, Lv100, 60s window 15s): after 中間學派 grants 太陽星座預備 (30s), Sun Sign gives 10% damage reduction to self and nearby party for 15s. Trait 中間學派效果提高 (Lv100).
- 單體：
   1. [S] 焚灼 absent or <= 3s, target lives >= 15s → 焚灼(16554)
   2. [S] Filler → 落陷凶星(25871)
- 範圍技（臨界敵數 3）：
   1. [S] Three or more enemies → 中重力(25872)
   2. [S] Oracle ready → 神諭(37029)
   3. [S] Pull start, Macrocosmos → 大宇宙(25874)
- 爆發：
   1. [S] Divination on cooldown, Oracle inside it → 占卜(16552) / 神諭(37029)
   2. [S] Hold Balance/Spear and Lord of Crowns for the 2-minute window → 出卡I(37019) / 小奧秘卡(37022)
   3. [S] Draw → 星極抽卡(37017)
- 資源：
   1. [R] MP <= 80% → 醒夢(7562)
   2. [I] MP <= 70% and Draw ready → 星極抽卡(37017)

### MCH 機工士（job，10 個區間）

起始等級：30。

**MCH.b1：Lv30–34** Job start. 3-hit combo 分裂彈 (2866, 140) -> 獨頭彈 (2868, 100/210 combo) -> 狙擊彈 (2873, 100/270 combo). 熱彈 (2872, Lv4, 40s, 240 per sheet; 300 per S2). 整備 (2876, Lv10, 55s, next weaponskill auto crit+direct). 虹吸彈 (2874, Lv15, 2 charges, 30s, 130). 散射 (2870, Lv18 co…
- 單體：
   1. [S] 熱彈 is ready (40s) → 熱彈(2872)
   2. [S] Last combo step was 獨頭彈 → 狙擊彈(2873)
   3. [S] Last combo step was 分裂彈 → 獨頭彈(2868)
   4. [S] Start / combo dropped → 分裂彈(2866)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies in the 12y cone → 散射(2870)
- 爆發：
   1. [S] Combo is at 獨頭彈 step and 整備 ready → 整備(2876)
   2. [S] Multi-target pack and 整備 ready → 整備(2876)
- 資源：
   1. [S] Heat >= 50 → 超荷(17209)

**MCH.b2：Lv35–39** 高熱衝擊波 (7410, Lv35, 200 potency, only during 過熱; each cast cuts 虹吸彈 and 跳彈射擊 recast by 15s).
- 單體：
   1. [S] Overheated (過熱 stacks left) → 高熱衝擊波(7410)
   2. [S] 熱彈 ready → 熱彈(2872)
   3. [S] Combo: last was 獨頭彈 → 狙擊彈(2873)
   4. [S] Combo: last was 分裂彈 → 獨頭彈(2868)
   5. [S] Otherwise → 分裂彈(2866)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies in cone → 散射(2870)
- 爆發：
   1. [S] Combo at 獨頭彈 step and 整備 ready → 整備(2876)
- 資源：
   1. [S] Heat >= 50 and 熱彈 will not be delayed by more than the window → 超荷(17209)
   2. [S] Overheated: between Heat Blasts → 虹吸彈(2874)

**MCH.b3：Lv40–49** 車型浮游砲塔 (2864, Lv40; needs 50 Battery; 9s turret; 35-70 per volley) and 超檔車型砲塔 (7415, 160-320). Battery gain: 熱彈 +20, completed combo (狙擊彈) +10 (S4). 野火 (2878, Lv45, 120s; becomes 起爆 16766).
- 單體：
   1. [S] Overheated → 高熱衝擊波(7410)
   2. [S] 熱彈 ready → 熱彈(2872)
   3. [S] Last was 獨頭彈 → 狙擊彈(2873)
   4. [S] Last was 分裂彈 → 獨頭彈(2868)
   5. [S] Otherwise → 分裂彈(2866)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies in cone → 散射(2870)
- 爆發：
   1. [S] Wildfire ready, Heat >= 50, boss or long fight (Lv45+) → 野火(2878) / 超荷(17209)
   2. [S] Combo at 獨頭彈 step and 整備 ready → 整備(2876)
- 資源：
   1. [S] Heat >= 50, Wildfire not ready or not worth using → 超荷(17209)
   2. [S] Battery >= 80 or burst window or fight ending, with Battery >= 50 → 車型浮游砲塔(2864)
   3. [S] Overheated: between Heat Blasts → 虹吸彈(2874)

**MCH.b4：Lv50–57** 跳彈射擊 (2890, Lv50, 2 charges, 30s, 130 AoE, -30% on others). 自動連弩 (16497, Lv52, cone, needs 過熱). 熱分裂彈 (7411, Lv54) replaces 分裂彈 (potency blank in sheet). 策動 (16889, Lv56, 120s party mitigation).
- 單體：
   1. [S] Overheated → 高熱衝擊波(7410)
   2. [S] 熱彈 ready → 熱彈(2872)
   3. [S] Last was 獨頭彈 (Lv54+: 熱獨頭彈 not yet; Clean until Lv58) → 狙擊彈(2873)
   4. [S] Last was 熱分裂彈/分裂彈 → 獨頭彈(2868)
   5. [S] Lv54+ start of combo → 熱分裂彈(7411)
   6. [S] Lv50-53 start of combo → 分裂彈(2866)
- 範圍技（臨界敵數 3）：
   1. [S] Overheated and 3+ enemies in cone → 自動連弩(16497)
   2. [S] 3+ enemies, not overheated → 散射(2870)
   3. [S] Ricochet with 2+ enemies → 跳彈射擊(2890)
- 爆發：
   1. [S] Wildfire ready, Heat >= 50, boss → 野火(2878) / 超荷(17209)
   2. [S] Combo at the 3rd step and 整備 ready → 整備(2876)
- 資源：
   1. [S] Heat >= 50 and Wildfire unavailable for > 20s → 超荷(17209)
   2. [S] Battery >= 80, burst, or fight ending, with Battery >= 50 → 車型浮游砲塔(2864)
   3. [S] Overheated gaps: alternate Gauss Round and Ricochet → 虹吸彈(2874) / 跳彈射擊(2890)

**MCH.b5：Lv58–65** 鑽頭 (16498, Lv58, 620 potency, 20s, own cooldown). 熱獨頭彈 (7412, Lv60), 熱狙擊彈 (7413, Lv64). 武裝解除 (2887, Lv62, 120s). The combo is now Heated Split/Slug/Clean; Clean Shot is no longer the best single GCD.
- 單體：
   1. [S] Overheated → 高熱衝擊波(7410)
   2. [S] 鑽頭 ready (20s) → 鑽頭(16498)
   3. [S] 熱彈 ready → 熱彈(2872)
   4. [S] Combo step 3 → 熱狙擊彈(7413) / 狙擊彈(2873)
   5. [S] Combo step 2 → 熱獨頭彈(7412) / 獨頭彈(2868)
   6. [S] Combo step 1 → 熱分裂彈(7411)
- 範圍技（臨界敵數 3）：
   1. [S] Overheated and 3+ enemies → 自動連弩(16497)
   2. [S] 3+ enemies, not overheated → 散射(2870)
- 爆發：
   1. [S] Wildfire ready, Heat >= 50, boss → 野火(2878) / 超荷(17209)
   2. [S] 整備 ready and 鑽頭 ready → 整備(2876) / 鑽頭(16498)
   3. [S] 整備 ready and 3+ enemies → 整備(2876)
- 資源：
   1. [S] Heat >= 50 and Wildfire not coming up within ~20s → 超荷(17209)
   2. [S] Battery >= 80, burst, or fight ending, with Battery >= 50 → 車型浮游砲塔(2864)
   3. [S] Overheated gaps → 虹吸彈(2874) / 跳彈射擊(2890)

**MCH.b6：Lv66–75** 槍管加熱 (7414, Lv66, 120s): 超荷預備 (a free Hypercharge, 30s; S2 still says it grants 50 Heat). 烈焰彈 (36978, Lv68) replaces 高熱衝擊波 (potency blank). 火焰噴射器 (7418, Lv70, 60s, 120/s for 10s, quest unlock). 毒化衝擊 (16499, Lv72, 20s shared with Drill, 50 + 50 DoT 15s). 虹吸彈/跳…
- 單體：
   1. [S] Overheated (Lv68+: Blazing Shot; below: Heat Blast) → 烈焰彈(36978) / 高熱衝擊波(7410)
   2. [S] 鑽頭 ready → 鑽頭(16498)
   3. [S] 熱彈 ready → 熱彈(2872)
   4. [S] Combo step 3 → 熱狙擊彈(7413)
   5. [S] Combo step 2 → 熱獨頭彈(7412)
   6. [S] Combo step 1 → 熱分裂彈(7411)
- 範圍技（臨界敵數 3）：
   1. [S] Heat >= 50 or overheated, 6+ enemies, Auto Crossbow vs Blazing Shot → 自動連弩(16497)
   2. [S] Pack that will live >= 15s, 3+ enemies, Lv72+ → 毒化衝擊(16499)
   3. [S] Pack of 2+ and gauge unusable, Lv70+ → 火焰噴射器(7418)
   4. [S] 3+ enemies, filler → 散射(2870)
   5. [S] Ricochet with 2+ enemies → 跳彈射擊(2890)
- 爆發：
   1. [S] Wildfire and Barrel Stabilizer both ready, boss → 槍管加熱(7414) / 野火(2878) / 超荷(17209)
   2. [S] 整備 ready and 鑽頭 ready → 整備(2876) / 鑽頭(16498)
   3. [S] Wildfire ready, Heat >= 50 → 野火(2878) / 超荷(17209)
- 資源：
   1. [S] Heat >= 50 (or 超荷預備 active) and Wildfire not due within ~20s → 超荷(17209)
   2. [S] Battery >= 80, burst, or fight ending, with Battery >= 50 → 車型浮游砲塔(2864)
   3. [S] Overheated gaps → 虹吸彈(2874) / 跳彈射擊(2890)

**MCH.b7：Lv76–79** 空氣錨 (16500, Lv76) replaces 熱彈: 620 potency, 40s, +20 Battery, own cooldown. Trait Lv78: 野火 per-hit potency 240.
- 單體：
   1. [S] Overheated → 烈焰彈(36978)
   2. [S] 空氣錨 ready → 空氣錨(16500)
   3. [S] 鑽頭 ready → 鑽頭(16498)
   4. [S] Combo step 3 → 熱狙擊彈(7413)
   5. [S] Combo step 2 → 熱獨頭彈(7412)
   6. [S] Combo step 1 → 熱分裂彈(7411)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies, Bioblaster → 毒化衝擊(16499)
   2. [S] 2+ enemies, Flamethrower when gauge unusable → 火焰噴射器(7418)
   3. [S] 3+ enemies filler → 散射(2870)
   4. [S] 6+ enemies overheated → 自動連弩(16497)
- 爆發：
   1. [S] Wildfire + Barrel Stabilizer + Hypercharge together → 槍管加熱(7414) / 野火(2878) / 超荷(17209)
   2. [S] 整備 ready and Drill/Air Anchor ready → 整備(2876)
- 資源：
   1. [S] Heat >= 50 (or 超荷預備) → 超荷(17209)
   2. [S] Battery >= 80, burst or fight ending, with >= 50 → 車型浮游砲塔(2864)
   3. [S] Overheated gaps → 虹吸彈(2874) / 跳彈射擊(2890)

**MCH.b8：Lv80–89** 后型自走人偶 (16501, Lv80) replaces the Rook (needs 50 Battery, 12s; Pile Bunker 340-680 via 超檔后型人偶 16502). 霰彈槍 (25786, Lv82) replaces 散射. 整備 2 charges and heated combo potencies 200/120/120 (Lv84). 后翼棄兵 Lv86: Crowned Collider after Pile Bunker (390-780). 策動 90s (L…
- 單體：
   1. [S] Overheated → 烈焰彈(36978)
   2. [S] 空氣錨 ready → 空氣錨(16500)
   3. [S] 鑽頭 ready → 鑽頭(16498)
   4. [S] Combo step 3 → 熱狙擊彈(7413)
   5. [S] Combo step 2 → 熱獨頭彈(7412)
   6. [S] Combo step 1 → 熱分裂彈(7411)
- 範圍技（臨界敵數 3）：
   1. [S] Lv82-83: 2+ enemies in cone → 霰彈槍(25786)
   2. [S] Lv84+: 3+ enemies in cone → 霰彈槍(25786)
   3. [S] Lv80-81: 3+ enemies → 散射(2870)
   4. [S] Overheated with 2 targets → 烈焰彈(36978)
   5. [S] Pack, Bioblaster → 毒化衝擊(16499)
- 爆發：
   1. [S] Wildfire + Barrel Stabilizer + Hypercharge → 槍管加熱(7414) / 野火(2878) / 超荷(17209)
   2. [S] Queen inside the raid-buff window → 后型自走人偶(16501)
   3. [S] 整備 on Air Anchor/Drill (Lv84+ two charges) → 整備(2876)
- 資源：
   1. [S] Heat >= 50 (or 超荷預備) → 超荷(17209)
   2. [S] Battery >= 80 or burst or fight ending, with >= 50 → 后型自走人偶(16501)
   3. [S] Overheated gaps → 虹吸彈(2874) / 跳彈射擊(2890)

**MCH.b9：Lv90–99** 迴轉飛鋸 (25788, Lv90, 620 line AoE, 60s, +20 Battery). 雙將 (36979) and 將死 (36980) replace 虹吸彈/跳彈射擊 at Lv92 (180, 3 charges, cleave). 94: 鑽頭 and 毒化衝擊 2 charges, potency traits. 96: 掘地飛輪 (Excavator, 36981, resolved from 迴轉飛鋸 slot 25788, 620, +20 Battery). 98: 策動 15…
- 單體：
   1. [S] Overheated (Blazing Shot) → 烈焰彈(36978)
   2. [S] 空氣錨 ready → 空氣錨(16500)
   3. [S] 鑽頭 ready (do not sit at 2/2 stacks from Lv94) → 鑽頭(16498)
   4. [S] 迴轉飛鋸 ready → 迴轉飛鋸(25788)
   5. [S] 掘地飛輪預備 present (Lv96+), may wait up to 30s → 迴轉飛鋸(25788)
   6. [S] Combo step 3 → 熱狙擊彈(7413)
   7. [S] Combo step 2 → 熱獨頭彈(7412)
   8. [S] Combo step 1 → 熱分裂彈(7411)
- 範圍技（臨界敵數 3）：
   1. [S] Chain Saw / Excavator ready → 迴轉飛鋸(25788)
   2. [S] 3+ enemies, Bioblaster over Drill → 毒化衝擊(16499)
   3. [S] Air Anchor vs Bioblaster: Bioblaster wins at 4+ → 毒化衝擊(16499)
   4. [S] 6+ enemies, overheated → 自動連弩(16497)
   5. [S] 2+ enemies and gauge unusable, no cooldown due → 火焰噴射器(7418)
- 爆發：
   1. [S] Wildfire + Hypercharge window → 野火(2878) / 超荷(17209)
   2. [S] Reassemble on any of Drill, Air Anchor, Chain Saw, Excavator under raid buffs → 整備(2876)
   3. [S] Queen, 1-minute burst → 后型自走人偶(16501)
   4. [S] Barrel Stabilizer → 槍管加熱(7414)
- 資源：
   1. [S] Heat >= 50: Hypercharge unless Air Anchor/Drill/Chain Saw < 8s from ready → 超荷(17209)
   2. [S] Double Check / Checkmate charges at max → 雙將(36979) / 將死(36980)
   3. [S] Battery overcap risk → 后型自走人偶(16501)

**MCH.b10：Lv100–100** 全金屬爆發 (36982, Lv100): 槍管加熱 also grants 全金屬爆發預備 (30s). 900 potency AoE auto crit+direct; Reassemble does not apply. Trait 槍管加熱效果提高.
- 單體：
   1. [S] Overheated (Blazing Shot) → 烈焰彈(36978)
   2. [S] Burst order: 空氣錨 > 鑽頭 > 迴轉飛鋸 > 掘地飛輪 > 全金屬爆發 > (超荷 + 野火) → 空氣錨(16500)
   3. [S] 鑽頭 ready → 鑽頭(16498)
   4. [S] 迴轉飛鋸 ready → 迴轉飛鋸(25788)
   5. [S] Excavator ready → 迴轉飛鋸(25788)
   6. [S] 全金屬爆發預備 present → 全金屬爆發(36982)
   7. [S] Combo step 3 → 熱狙擊彈(7413)
   8. [S] Combo step 2 → 熱獨頭彈(7412)
   9. [S] Combo step 1 → 熱分裂彈(7411)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies filler → 霰彈槍(25786)
   2. [S] 3+ enemies, Bioblaster over Drill → 毒化衝擊(16499)
   3. [S] 6+ enemies overheated → 自動連弩(16497)
   4. [S] Full Metal Field in AoE → 全金屬爆發(36982)
- 爆發：
   1. [S] Wildfire + Hypercharge, post-opener double Hypercharge → 野火(2878) / 超荷(17209)
   2. [S] Queen schedule → 后型自走人偶(16501)
   3. [S] Barrel Stabilizer → 槍管加熱(7414)
   4. [S] Reassemble charges on Drill/Air Anchor/Chain Saw/Excavator under raid buffs → 整備(2876)
- 資源：
   1. [S] Heat >= 50, none of Air Anchor/Drill/Chain Saw within 8s → 超荷(17209)
   2. [S] Double Check / Checkmate near cap → 雙將(36979) / 將死(36980)
   3. [S] Battery >= 80 outside the scheduled windows → 后型自走人偶(16501)

### SAM 武士（job，9 個區間）

起始等級：50。

**SAM.b1：Lv1–17** 刃風 (7477, Lv1) -> 陣風 (7478, Lv4, combo, applies 風月 for 40s on combo success per the sheet); 心眼 (7498, Lv6); 燕飛 (7486, Lv15, 100 potency, range 20). Role: 內丹 Lv8, 掃腿 Lv10, 浴血 Lv12.
- 單體：
   1. [I] combo step 2 (Hakaze just hit) → 陣風(7478)
   2. [I] otherwise (combo starter) → 刃風(7477)

**SAM.b2：Lv18–29** 士風 (7479, Lv18, combo from 7477, applies 風花 for 40s: shorter recast); 牽制 Lv22 (role); 風雅 (7483, Lv26, 90 potency cone, range 8).
- 單體：
   1. [I] combo step 2 and 風花 is missing or lower than 風月 → 士風(7479)
   2. [I] combo step 2 otherwise → 陣風(7478)
   3. [I] combo starter → 刃風(7477)
- 範圍技（臨界敵數 3）：
   1. [R] several enemies in the 8m cone → 風雅(7483)

**SAM.b3：Lv30–49** 月光 (7481, Lv30, Jinpu->Gekko, grants 月之閃 Sen); 居合術 (7867, Lv30, cast 1.8s, 1 Sen=彼岸花 7489); 滿月 (7484, Lv35, Fuga->Mangetsu); 花車 (7482, Lv40, Shifu->Kasha, 花之閃); 天下五劍 (7488, Lv40, 2 Sen); 櫻花 (7485, Lv45, Fuga->Oka). 親疏自行 Lv32 role. Only Getsu and Ka Sen exist …
- 單體：
   1. [I] 2 Sen: Tenka Goken → 居合術(7867)
   2. [R] 1 Sen on a boss, Higanbana due → 居合術(7867)
   3. [I] step 3 after Jinpu → 月光(7481)
   4. [I] step 3 after Shifu (Lv40+) → 花車(7482)
   5. [I] step 2: Shifu if Ka missing (Lv40+) → 士風(7479)
   6. [I] step 2: Jinpu (Getsu path) → 陣風(7478)
   7. [I] combo starter → 刃風(7477)
- 範圍技（臨界敵數 3）：
   1. [I] 2 Sen held on a pack → 居合術(7867)
   2. [I] AoE combo step 2 → 滿月(7484)
   3. [I] AoE combo step 2 → 櫻花(7485)
   4. [R] AoE starter → 風雅(7483)

**SAM.b4：Lv50–59** 雪風 (7480, Lv50, Hakaze->Yukikaze, 雪之閃), 紛亂雪月花 (7487, 3 Sen) via 居合術; 明鏡止水 (7499, Lv50, 55s, 1 charge); 真北 (role); Kenki gauge (trait 劍氣精通 Lv52): 必殺劍・震天 (7490, Lv52, 250 potency, 25 Kenki), 曉天 (7492, Lv54, gap-closer 100), 夜天 (7493, Lv56, 100, back-hop).
- 單體：
   1. [S] 3 Sen held: Midare Setsugekka → 居合術(7867)
   2. [S] 1 Sen on a boss, Higanbana due → 居合術(7867)
   3. [S] Meikyo ready and few Sen held → 明鏡止水(7499)
   4. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 月光(7481)
   5. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 花車(7482)
   6. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 雪風(7480)
   7. [S] combo step 3 after Jinpu → 月光(7481)
   8. [S] combo step 3 after Shifu → 花車(7482)
   9. [S] combo step 2: branch by the missing Sen / buff → 士風(7479)
   10. [S] combo step 2: branch by the missing Sen / buff → 陣風(7478)
   11. [S] combo step 2: branch by the missing Sen / buff → 雪風(7480)
   12. [I] combo starter → 刃風(7477)
- 範圍技（臨界敵數 3）：
   1. [I] 2 Sen on pack → 居合術(7867)
   2. [I] AoE finisher → 滿月(7484)
   3. [I] AoE finisher → 櫻花(7485)
   4. [I] pack of 3+ → 風雅(7483)
- 爆發：
   1. [S] Meikyo ready and 0-1 Sen held → 明鏡止水(7499)
- 資源：
   1. [S] Kenki about to cap → 必殺劍・震天(7490)

**SAM.b5：Lv60–73** 默想 (7497, Lv60 via quest, 60s, 15s channel: Kenki over time); 必殺劍・九天 (7491, Lv62 AoE 100); 葉隱 (7495, Lv68) and 意氣衝天 (16482, Lv68, +50 Kenki, 120s); 必殺劍・紅蓮 (7496, Lv70, 400 line, 120s); 必殺劍・閃影 (16481, Lv72, 800 single, shares cooldown with Guren). Traits: 劍氣精通…
- 單體：
   1. [S] 3 Sen held: Midare Setsugekka → 居合術(7867)
   2. [S] 1 Sen on a boss, Higanbana due → 居合術(7867)
   3. [S] Meikyo ready and few Sen held → 明鏡止水(7499)
   4. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 月光(7481)
   5. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 花車(7482)
   6. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 雪風(7480)
   7. [S] combo step 3 after Jinpu → 月光(7481)
   8. [S] combo step 3 after Shifu → 花車(7482)
   9. [S] combo step 2: branch by the missing Sen / buff → 士風(7479)
   10. [S] combo step 2: branch by the missing Sen / buff → 陣風(7478)
   11. [S] combo step 2: branch by the missing Sen / buff → 雪風(7480)
   12. [I] combo starter → 刃風(7477)
- 範圍技（臨界敵數 2）：
   1. [S] Kenki spender for 3+ targets → 必殺劍・九天(7491)
   2. [S] Guren on 2+ targets when ready → 必殺劍・紅蓮(7496)
   3. [S] 2 Sen on a pack: Tenka Goken → 居合術(7867)
   4. [S] Meikyo for fast Sen on a pack → 明鏡止水(7499)
   5. [S] AoE step 2 → 滿月(7484)
- 爆發：
   1. [S] every 120s → 意氣衝天(16482)
   2. [S] every 120s → 必殺劍・閃影(16481)
   3. [S] every 120s → 必殺劍・紅蓮(7496)
   4. [S] every 60s: Meikyo-built Midare + Higanbana → 明鏡止水(7499)
- 資源：
   1. [I] Kenki above 50 before Ikishoten → 必殺劍・震天(7490)
   2. [S] Kenki near cap → 必殺劍・震天(7490)
   3. [I] downtime: no valid target → 默想(7497)
   4. [S] dungeon clean-up: Sen left at the end of a pull → 葉隱(7495)

**SAM.b6：Lv74–79** 燕回返 (16483, Lv74) with 回返五劍 (16485) / 回返雪月花 (16486): after any Iaijutsu except Higanbana, 燕回返預備 (30s) lets you repeat it; Iaijutsu cast 1.3s (trait Lv74). 明鏡止水 gets 2 charges at Lv76; Fugetsu/Fuka effect 13% at Lv78.
- 單體：
   1. [S] 3 Sen held: Midare Setsugekka → 居合術(7867)
   2. [S] 1 Sen on a boss, Higanbana due → 居合術(7867)
   3. [S] Higanbana within 15s of expiry: spend Meikyo to reach the Sen → 明鏡止水(7499)
   4. [S] Meikyo ready and few Sen held → 明鏡止水(7499)
   5. [S] Tsubame-gaeshi window nearly over → 燕回返(16483)
   6. [S] Tsubame-gaeshi inside a burst → 燕回返(16483)
   7. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 月光(7481)
   8. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 花車(7482)
   9. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 雪風(7480)
   10. [S] combo step 3 after Jinpu → 月光(7481)
   11. [S] combo step 3 after Shifu → 花車(7482)
   12. [S] combo step 2: branch by the missing Sen / buff → 士風(7479)
- 範圍技（臨界敵數 2）：
   1. [S] Kenki spender for 3+ targets → 必殺劍・九天(7491)
   2. [S] Guren on 2+ targets when ready → 必殺劍・紅蓮(7496)
   3. [S] 2 Sen on a pack: Tenka Goken → 居合術(7867)
   4. [I] Kaeshi after Tenka Goken → 燕回返(16483)
   5. [S] Meikyo for fast Sen on a pack → 明鏡止水(7499)
- 爆發：
   1. [I] 60s window → 明鏡止水(7499)
   2. [I] 60s window → 居合術(7867)
   3. [I] 60s window → 燕回返(16483)
   4. [I] 120s: Ikishoten + Senei/Guren + Shinten → 意氣衝天(16482)
- 資源：
   1. [S] Kenki near cap → 必殺劍・震天(7490)
   2. [I] downtime → 默想(7497)

**SAM.b7：Lv80–89** 照破 (16487, Lv80): line AoE spending 3 Kenpu (劍壓), gained from Meditate, Iaijutsu and Ogi Namikiri; 天眼通 (36962, Lv82, replaces Third Eye, +10 Kenki and a delayed heal); 風光 (25780, Lv86, replaces Fuga, +10 Kenki); traits Lv82/84/86 raise combo potencies.
- 單體：
   1. [S] 3 Kenpu: Shoha → 照破(16487)
   2. [S] 3 Sen held: Midare Setsugekka → 居合術(7867)
   3. [S] 1 Sen on a boss, Higanbana due → 居合術(7867)
   4. [S] Higanbana within 15s of expiry: spend Meikyo to reach the Sen → 明鏡止水(7499)
   5. [S] Meikyo ready and few Sen held → 明鏡止水(7499)
   6. [S] Tsubame-gaeshi window nearly over → 燕回返(16483)
   7. [S] Tsubame-gaeshi inside a burst → 燕回返(16483)
   8. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 月光(7481)
   9. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 花車(7482)
   10. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 雪風(7480)
   11. [S] combo step 3 after Jinpu → 月光(7481)
   12. [S] combo step 3 after Shifu → 花車(7482)
- 範圍技（臨界敵數 2）：
   1. [I] Shoha as soon as Kenpu is full → 照破(16487)
   2. [I] Kenki spender for 3+ targets → 必殺劍・九天(7491)
   3. [I] Guren on 2+ targets when ready → 必殺劍・紅蓮(7496)
   4. [I] 2 Sen on a pack: Tenka Goken → 居合術(7867)
   5. [I] Kaeshi after Tenka Goken → 燕回返(16483)
- 爆發：
   1. [I] 120s → 意氣衝天(16482)
   2. [I] 120s → 必殺劍・閃影(16481)
   3. [I] 120s → 照破(16487)
- 資源：
   1. [I] Kenki → 必殺劍・震天(7490)
   2. [I] downtime → 默想(7497)

**SAM.b8：Lv90–99** 奧義斬浪 (25781, Lv90, cast 1.8s, always crits, needs 奧義斬浪預備 from 意氣衝天) + 回返斬浪 (25782); 曉風 (36963, Lv92, replaces Hakaze, +5 Kenki); 殘心 (36964, Lv96, 940 potency, 50 Kenki, needs 殘心預備 from Ikishoten); Lv94 traits: 紅蓮/閃影 recast 60s and potency raises (Ogi 1000, Mi…
- 單體：
   1. [S] Ogi Namikiri ready (from Ikishoten) → 奧義斬浪(25781)
   2. [S] Kaeshi: Namikiri → 回返斬浪(25782)
   3. [S] Zanshin ready with 50 Kenki → 殘心(36964)
   4. [S] 3 Kenpu: Shoha → 照破(16487)
   5. [S] 3 Sen held: Midare Setsugekka → 居合術(7867)
   6. [S] 1 Sen on a boss, Higanbana due → 居合術(7867)
   7. [S] Higanbana within 15s of expiry: spend Meikyo to reach the Sen → 明鏡止水(7499)
   8. [S] Meikyo ready and few Sen held → 明鏡止水(7499)
   9. [S] Tsubame-gaeshi window nearly over → 燕回返(16483)
   10. [S] Tsubame-gaeshi inside a burst → 燕回返(16483)
   11. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 月光(7481)
   12. [S] Meikyo active: Gekko, Kasha, then Yukikaze → 花車(7482)
- 範圍技（臨界敵數 2）：
   1. [S] Shoha as soon as Kenpu is full → 照破(16487)
   2. [S] Kenki spender for 3+ targets → 必殺劍・九天(7491)
   3. [S] Guren on 2+ targets when ready → 必殺劍・紅蓮(7496)
   4. [I] 2 Sen on a pack: Tenka Goken → 居合術(7867)
   5. [S] Kaeshi after Tenka Goken → 燕回返(16483)
- 爆發：
   1. [S] every 60s → 必殺劍・閃影(16481)
   2. [S] every 60s → 燕回返(16483)
   3. [S] every 60s → 明鏡止水(7499)
   4. [S] every 120s → 意氣衝天(16482)
- 資源：
   1. [S] Kenki before Ikishoten → 必殺劍・震天(7490)
   2. [S] downtime → 默想(7497)

**SAM.b9：Lv100–100** 明鏡止水 grants 天道 (trait Lv100, 30s): 天下五劍 -> 天道五劍 (36965), 紛亂雪月花 -> 天道雪月花 (36966).
- 單體：
   1. [S] 天道 active, 3 Sen: Tendo Setsugekka → 天道雪月花(36966)
   2. [I] 天道 active, 2 Sen: Tendo Goken → 天道五劍(36965)
   3. [S] Ogi Namikiri ready (from Ikishoten) → 奧義斬浪(25781)
   4. [I] Kaeshi: Namikiri → 回返斬浪(25782)
   5. [S] Zanshin ready with 50 Kenki → 殘心(36964)
   6. [S] 3 Kenpu: Shoha → 照破(16487)
   7. [S] 3 Sen held: Midare Setsugekka → 居合術(7867)
   8. [S] 1 Sen on a boss, Higanbana due → 居合術(7867)
   9. [S] Higanbana within 15s of expiry: spend Meikyo to reach the Sen → 明鏡止水(7499)
   10. [S] Meikyo ready and few Sen held → 明鏡止水(7499)
   11. [S] Tsubame-gaeshi window nearly over → 燕回返(16483)
   12. [S] Tsubame-gaeshi inside a burst → 燕回返(16483)
- 範圍技（臨界敵數 2）：
   1. [I] Shoha as soon as Kenpu is full → 照破(16487)
   2. [S] Guren on 2+ targets when ready → 必殺劍・紅蓮(7496)
   3. [I] 2 Sen on a pack: Tenka Goken → 居合術(7867)
   4. [I] Kaeshi after Tenka Goken → 燕回返(16483)
   5. [S] Meikyo for fast Sen on a pack → 明鏡止水(7499)
- 爆發：
   1. [S] Meikyo with Tendo each 60s → 明鏡止水(7499)
   2. [S] Meikyo with Tendo each 60s → 天道雪月花(36966)

### RDM 赤魔道士（job，8 個區間）

起始等級：50。

**RDM.b1：Lv1–17** Dualcast (trait 連續魔法, Lv1): casting a spell with cast time makes the next cast instant. 回刺 (7504, Lv1, melee), 搖盪 (7503, Lv2, cast 2.0s, +2 black +2 white), 赤雷電 (7505, Lv4, cast 5.0s), 短兵相接 (7506, Lv6, 35s, 2 charges), 赤勁風 (7507, Lv10, cast 5.0s), 散碎 (7509, L…
- 單體：
   1. [I] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤雷電(7505)
   2. [I] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤勁風(7507)
   3. [I] start melee at 20|20 mana, no Dualcast pending → 魔回刺(7527)
   4. [I] otherwise: short cast that grants Dualcast → 搖盪(7503)
   5. [I] Lv1 only → 回刺(7504)
- 範圍技（臨界敵數 3）：
   1. [R] Dualcast up on 3+ enemies near the target → 散碎(7509)
- 資源：
   1. [I] Corps-a-corps on cooldown → 短兵相接(7506)

**RDM.b2：Lv18–34** 即刻詠唱 Lv18 (role), 赤中雷電 (16524, Lv18, AoE cast 2.0s, +7 black), 赤中勁風 (16525, Lv22, +7 white), 赤火焰 (7510, Lv26, cast 2.0s, +5 black; 50% proc from Verthunder), 赤巨岩 (7511, Lv30, +5 white; 50% proc from Veraero). Trait 技能效果提高 Lv20 (x1.1).
- 單體：
   1. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤雷電(7505)
   2. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤勁風(7507)
   3. [S] start melee at 20|20 mana, no Dualcast pending → 魔回刺(7527)
   4. [S] Verfire/Verstone proc (30s) matching the lower mana → 赤火焰(7510)
   5. [S] Verfire/Verstone proc (30s) matching the lower mana → 赤巨岩(7511)
   6. [S] otherwise → 搖盪(7503)
- 範圍技（臨界敵數 3）：
   1. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 散碎(7509)
   2. [S] 3+ enemies, no Dualcast: Verthunder II or Veraero II (lower mana) → 赤中雷電(16524)
   3. [S] 3+ enemies, no Dualcast: Verthunder II or Veraero II (lower mana) → 赤中勁風(16525)
- 資源：
   1. [S] Corps-a-corps on cooldown → 短兵相接(7506)

**RDM.b3：Lv35–49** 交擊斬 (7512, Lv35, step 2 of the melee chain; Enchanted version 7528 needs 15|15); 移轉 (7515) / 交劍 (16527) at Lv40 (35s, 2 charges, shared); Trait 技能效果提高II Lv40 (x1.3); 飛刺 (7517, Lv45, 25s oGCD); 沉穩詠唱 Lv44.
- 單體：
   1. [S] melee step 2 → 魔交擊斬(7528)
   2. [S] start melee at 35|35 mana, no Dualcast pending → 魔回刺(7527)
   3. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤雷電(7505)
   4. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤勁風(7507)
   5. [S] Verfire/Verstone proc → 赤火焰(7510)
   6. [S] Verfire/Verstone proc → 赤巨岩(7511)
   7. [S] otherwise → 搖盪(7503)
- 範圍技（臨界敵數 3）：
   1. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 散碎(7509)
   2. [S] 3+ enemies, no Dualcast → 赤中雷電(16524)
   3. [S] 3+ enemies, no Dualcast → 赤中勁風(16525)
- 資源：
   1. [S] Fleche on cooldown (Lv45) → 飛刺(7517)
   2. [S] Engagement (not Displacement) / Corps-a-corps on cooldown → 交劍(16527)
   3. [S] Corps-a-corps on cooldown → 短兵相接(7506)

**RDM.b4：Lv50–59** 連攻 (7516, Lv50, step 3: full 50|50 combo), 促進 (7518, Lv50, 55s, 1 charge: next Verthunder/Veraero/Scatter instant and the proc guaranteed), 劃圓斬 (7513, Lv52 cone 8m, Enchanted 7530 at 20|20; Deux/Trois 37002/37003 at 15|15), 赤療傷 (7514, Lv54), 六分反擊 (7519, Lv56,…
- 單體：
   1. [S] melee step 3 → 魔連攻(7529)
   2. [S] melee step 2 → 魔交擊斬(7528)
   3. [S] start melee at 50|50 mana, no Dualcast pending → 魔回刺(7527)
   4. [S] Acceleration ready, Dualcast not up, no melee in progress → 促進(7518)
   5. [S] Verfire/Verstone proc → 赤火焰(7510)
   6. [S] Verfire/Verstone proc → 赤巨岩(7511)
   7. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤雷電(7505)
   8. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤勁風(7507)
   9. [S] otherwise → 搖盪(7503)
- 範圍技（臨界敵數 3）：
   1. [S] Moulinet step 3 → 魔劃圓斬・三段(37003)
   2. [S] Moulinet step 2 → 魔劃圓斬・二段(37002)
   3. [S] start Moulinet at 50|50 (or free stacks) → 魔劃圓斬・一段(7530)
   4. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 散碎(7509)
   5. [S] 3+ enemies, no Dualcast → 赤中雷電(16524)
- 爆發：
   1. [S] Embolden on cooldown → 鼓勵(7520)
   2. [S] Fleche, Contre Sixte, Engagement, Corps-a-corps on cooldown → 飛刺(7517)
   3. [S] Fleche, Contre Sixte, Engagement, Corps-a-corps on cooldown → 六分反擊(7519)
   4. [S] Fleche, Contre Sixte, Engagement, Corps-a-corps on cooldown → 交劍(16527)

**RDM.b5：Lv60–67** 魔元化 (7521, Lv60 via quest, 120s: 對自身附加3階魔法劍術, 魔回刺/魔交擊斬/魔連攻 and Moulinet cost no mana; it cancels a combo in progress and extends melee range per S7); 震盪 (7524, Lv62, 280 potency, Jolt II); 赤復活 (7523, Lv64, cast 10s, 24 MP); 衝擊 (16526, Lv66, replaces Scatter).…
- 單體：
   1. [S] Manafication ready and not mid-combo; mana for the combo is high or Embolden is coming → 魔元化(7521)
   2. [S] melee step 3 → 魔連攻(7529)
   3. [S] melee step 2 → 魔交擊斬(7528)
   4. [S] start melee with free Magicked Swordplay stacks → 魔回刺(7527)
   5. [S] start melee at 50|50 mana, no Dualcast pending → 魔回刺(7527)
   6. [S] Acceleration on cooldown → 促進(7518)
   7. [S] Verfire/Verstone proc → 赤火焰(7510)
   8. [S] Verfire/Verstone proc → 赤巨岩(7511)
   9. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤雷電(7505)
   10. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤勁風(7507)
   11. [S] otherwise → 震盪(7524)
   12. [I] Jolt at Lv60-61 (Jolt II unlocks at 62) → 搖盪(7503)
- 範圍技（臨界敵數 3）：
   1. [S] Moulinet step 3 → 魔劃圓斬・三段(37003)
   2. [S] Moulinet step 2 → 魔劃圓斬・二段(37002)
   3. [S] start Moulinet at 50|50 (or free stacks) → 魔劃圓斬・一段(7530)
   4. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 衝擊(16526)
   5. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 散碎(7509)
- 爆發：
   1. [I] party burst → 鼓勵(7520)
   2. [I] party burst → 魔元化(7521)
   3. [S] oGCDs on cooldown → 飛刺(7517)
   4. [S] oGCDs on cooldown → 六分反擊(7519)

**RDM.b6：Lv68–79** 魔元集 trait (Lv68): the 3 melee hits (or 3 Moulinets) give 3 mana stacks; then Verthunder/Verthunder II turn into 赤火光 (7525, Lv68, +11 black) and Veraero/Veraero II into 赤神聖 (7526, Lv70, +11 white). 續斬 (16529, Lv76, Enchanted Reprise 16528 at 5|5). 六分反擊 recast …
- 單體：
   1. [S] 3 mana stacks: finisher of the lower mana → 赤神聖(7526)
   2. [S] 3 mana stacks: finisher of the lower mana → 赤火光(7525)
   3. [S] melee step 3 → 魔連攻(7529)
   4. [S] melee step 2 → 魔交擊斬(7528)
   5. [S] start melee with free Magicked Swordplay stacks → 魔回刺(7527)
   6. [S] start melee at 50|50 mana, no Dualcast pending → 魔回刺(7527)
   7. [S] Manafication → 魔元化(7521)
   8. [S] Acceleration → 促進(7518)
   9. [S] procs → 赤火焰(7510)
   10. [S] procs → 赤巨岩(7511)
   11. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤雷電(7505)
   12. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤勁風(7507)
- 範圍技（臨界敵數 3）：
   1. [S] 3 stacks → 赤神聖(7526)
   2. [S] 3 stacks → 赤火光(7525)
   3. [S] Moulinet step 3 → 魔劃圓斬・三段(37003)
   4. [S] Moulinet step 2 → 魔劃圓斬・二段(37002)
   5. [S] start Moulinet at 50|50 (or free stacks) → 魔劃圓斬・一段(7530)
- 爆發：
   1. [I] party burst → 鼓勵(7520)
   2. [I] party burst → 魔元化(7521)
   3. [S] oGCDs → 飛刺(7517)
   4. [S] oGCDs → 六分反擊(7519)

**RDM.b7：Lv80–89** 焦熱 (16530, Lv80, the 5th hit after the finisher, +4 each mana); 赤大雷電/赤大勁風 (25855/25856, Lv82); 激盪 (37004, Lv84, Jolt III 360 potency); 抗死 (25857, Lv86, party -10% magic damage, +5% healing, 10s); 促進 gets 2 charges at Lv88.
- 單體：
   1. [S] Scorch after the finisher → 焦熱(16530)
   2. [S] 3 stacks → 赤神聖(7526)
   3. [S] 3 stacks → 赤火光(7525)
   4. [S] melee step 3 → 魔連攻(7529)
   5. [S] melee step 2 → 魔交擊斬(7528)
   6. [S] start melee with free Magicked Swordplay stacks → 魔回刺(7527)
   7. [S] start melee at 50|50 mana, no Dualcast pending → 魔回刺(7527)
   8. [S] procs over Jolt III → 赤火焰(7510)
   9. [S] procs over Jolt III → 赤巨岩(7511)
   10. [I] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤大雷電(25855)
   11. [I] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤大勁風(25856)
   12. [I] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤雷電(7505)
- 範圍技（臨界敵數 3）：
   1. [I] 3 stacks → 赤神聖(7526)
   2. [I] 3 stacks → 赤火光(7525)
   3. [I] 3 stacks → 焦熱(16530)
   4. [S] Moulinet step 3 → 魔劃圓斬・三段(37003)
   5. [S] Moulinet step 2 → 魔劃圓斬・二段(37002)
- 爆發：
   1. [I] 120s party buff window → 鼓勵(7520)
   2. [I] 120s party buff window → 魔元化(7521)
   3. [S] oGCDs → 飛刺(7517)
   4. [S] oGCDs → 六分反擊(7519)
- 資源：
   1. [S] Acceleration: keep a charge for movement → 促進(7518)

**RDM.b8：Lv90–100** 決斷 (25858, Lv90, line AoE, step after Scorch, +4 each mana); 魔元化 up to 6 stacks (Lv90 trait); 荊棘環繞 (37005, Lv92, granted by Embolden); 顯貴衝擊 (37006, Lv96, granted by Acceleration, replaces Jolt III/Impact); 光芒四射 (37007, Lv100, after all Manafication stacks are…
- 單體：
   1. [S] Resolution after Scorch → 決斷(25858)
   2. [S] Scorch after the finisher → 焦熱(16530)
   3. [S] 3 stacks → 赤神聖(7526)
   4. [S] 3 stacks → 赤火光(7525)
   5. [S] melee step 3 → 魔連攻(7529)
   6. [S] melee step 2 → 魔交擊斬(7528)
   7. [S] start melee with free Magicked Swordplay stacks → 魔回刺(7527)
   8. [S] start melee at 50|50 mana, no Dualcast pending → 魔回刺(7527)
   9. [S] Grand Impact ready (from Acceleration, Lv96) → 顯貴衝擊(37006)
   10. [S] procs → 赤火焰(7510)
   11. [S] procs → 赤巨岩(7511)
   12. [S] Dualcast (連續魔法) is up: spend it on the long-cast spell of the lower mana → 赤大雷電(25855)
- 範圍技（臨界敵數 3）：
   1. [S] 3 stacks, Scorch, Resolution → 決斷(25858)
   2. [S] 3 stacks, Scorch, Resolution → 赤神聖(7526)
   3. [S] 3 stacks, Scorch, Resolution → 赤火光(7525)
   4. [S] 3 stacks, Scorch, Resolution → 焦熱(16530)
   5. [S] Moulinet step 3 → 魔劃圓斬・三段(37003)
- 爆發：
   1. [S] Embolden window → 鼓勵(7520)
   2. [S] Embolden window → 荊棘環繞(37005)
   3. [S] Embolden window → 魔元化(7521)
   4. [S] Prefulgence under buffs (Lv100) → 光芒四射(37007)
- 資源：
   1. [S] Acceleration charge handling → 促進(7518)

### GNB 絕槍戰士（job，18 個區間）

**GNB.b1：Lv1–9** Sync-only (retail start Lv60 per S11; S4 says the first action 利刃斬 is Lv1). 利刃斬 (16137, Lv1), 無情 (16138, Lv2, +20% 20s, 60s), 殘暴彈 (16139, Lv4), 偽裝 (16140, Lv6), 鐵壁 (7531, Lv8).
（僅等級同步，不可直接開始）
- 單體：
   1. [I] combo.last is 利刃斬 (Lv4+) → 殘暴彈(16139)
   2. [I] otherwise → 利刃斬(16137)
- 爆發：
   1. [S] No Mercy off cooldown in combat → 無情(16138)

**GNB.b2：Lv10–25** 惡魔切 (16141, Lv10, AoE 100 with enmity), 王家之盾 (16142, Lv10, tank stance), 下踢 (12), 雷電彈 (16143, Lv15 ranged 150), 挑釁 (15), 插言 (18), 危險帶 (16144, Lv18, 250, 30s), 雪仇 (22).
（僅等級同步，不可直接開始）
- 單體：
   1. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   2. [S] otherwise → 利刃斬(16137)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ targets → 惡魔切(16141)
- 爆發：
   1. [S] No Mercy off cooldown → 無情(16138)
   2. [S] Danger Zone on cooldown (any target count) → 危險帶(16144)

**GNB.b3：Lv26–29** 迅連斬 (16145, Lv26): third combo step. No cartridge system yet (the cartridge trait is Lv30).
（僅等級同步，不可直接開始）
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ targets (Demon Slice) → 惡魔切(16141)
- 爆發：
   1. [S] No Mercy / Danger Zone on cooldown → 無情(16138)
   2. [S] Danger Zone on cooldown, any target count → 危險帶(16144)

**GNB.b4：Lv30–39** 爆發擊 (16162, Lv30): spends 1 cartridge; trait Lv30 gives cartridge on 迅連斬 combo success (cap 2). 親疏自行 (Lv32). 星雲 (16148, Lv38).
（僅等級同步，不可直接開始）
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ targets: Demon Slice; stop Burst Strike at 3+ targets → 惡魔切(16141)
- 爆發：
   1. [S] Burst Strike inside No Mercy → 爆發擊(16162)
   2. [S] No Mercy off cooldown → 無情(16138)
   3. [S] Danger Zone on cooldown → 危險帶(16144)
- 資源：
   1. [S] Burst Strike only when the next combo finisher would overfill cartridges, or during No Mercy → 爆發擊(16162)

**GNB.b5：Lv40–49** 惡魔殺 (16149, Lv40): AoE combo finisher (160 in combo), gives cartridge. 極光 (16151, Lv45, HoT). 退避 (Lv48).
（僅等級同步，不可直接開始）
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
- 範圍技（臨界敵數 2）：
   1. [S] combo.last is 惡魔切 → 惡魔殺(16149)
   2. [S] 2+ targets: Demon Slice > Demon Slaughter combo → 惡魔切(16141)
- 爆發：
   1. [S] No Mercy / Danger Zone on cooldown → 無情(16138)
   2. [S] Danger Zone on cooldown, any target count → 危險帶(16144)
- 資源：
   1. [S] Burst Strike only inside No Mercy or to avoid overflow; not at 3+ targets → 爆發擊(16162)

**GNB.b6：Lv50–53** 超火流星 (16152, Lv50, 360s). Lv52: 殘暴彈 combo success grants a 30s shield equal to the heal.
（僅等級同步，不可直接開始）
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ targets → 惡魔切(16141)
- 爆發：
   1. [S] No Mercy / Danger Zone on cooldown → 無情(16138)
   2. [S] Danger Zone on cooldown, any target count → 危險帶(16144)
- 資源：
   1. [S] Burst Strike inside No Mercy / avoid overflow; not at 3+ → 爆發擊(16162)

**GNB.b7：Lv54–59** 音速破 (16153, Lv54): 300 + DoT 60 x 30s, needs 音速破預備 (granted by 無情, trait Lv54). 彈道 (36934, Lv56).
（僅等級同步，不可直接開始）
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ targets (stop Burst Strike at 3+; stop Sonic Break at 7+) → 惡魔切(16141)
- 爆發：
   1. [S] Sonic Break right after No Mercy (while 音速破預備) → 音速破(16153)
   2. [S] Burst Strike inside No Mercy → 爆發擊(16162)
   3. [S] No Mercy off cooldown; Danger Zone on cooldown → 無情(16138)
   4. [S] Danger Zone on cooldown, any target count → 危險帶(16144)

**GNB.b8：Lv60–61** Retail start level 60 (S11). 烈牙 (16146, 30s cd, 1 cartridge) opens a three-step chain 烈牙 > 猛獸爪 (16147) > 凶禽爪 (16150), each combo hit prepares a Continuation follow-up in 10s (Lv70).
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
   4. [S] chain step 2 → 猛獸爪(16147)
   5. [S] chain step 3 → 凶禽爪(16150)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ targets (Gnashing Fang off at 4+) → 惡魔切(16141)
- 爆發：
   1. [S] Gnashing Fang inside No Mercy, again outside it each minute → 烈牙(16146)
   2. [S] Sonic Break after No Mercy → 音速破(16153)
   3. [S] Burst Strike inside No Mercy → 爆發擊(16162)
   4. [S] No Mercy / Danger Zone on cooldown → 無情(16138)

**GNB.b9：Lv62–69** 弓形衝波 (16159, Lv62, 150 + DoT 60/15s, 60s). 光之心 (16160, Lv64, party mitigation). 石之心 (16161, Lv68).
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
   4. [S] Gnashing Fang chain step 2 → 猛獸爪(16147)
   5. [S] Gnashing Fang chain step 3 → 凶禽爪(16150)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ targets → 惡魔切(16141)
- 爆發：
   1. [S] Bow Shock on cooldown, any number of targets → 弓形衝波(16159)
   2. [S] Gnashing Fang chain as b8 → 烈牙(16146)
   3. [S] Sonic Break / Burst Strike in No Mercy → 音速破(16153)
   4. [S] No Mercy / Danger Zone on cooldown → 無情(16138)

**GNB.b10：Lv70–71** 續劍 (16155, Lv70): after 烈牙 -> 撕喉 (16156), after 猛獸爪 -> 裂膛 (16157), after 凶禽爪 -> 穿目 (16158); each oGCD is available 10s after its trigger and is lost if another weaponskill is used first.
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
   4. [S] chain steps → 猛獸爪(16147)
   5. [S] Gnashing Fang chain step 3 → 凶禽爪(16150)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ targets → 惡魔切(16141)
- 爆發：
   1. [S] Continuation follow-up immediately after each chain step (weave) → 撕喉(16156)
   2. [S] Continuation after Savage Claw → 裂膛(16157)
   3. [S] Continuation after Wicked Talon → 穿目(16158)
   4. [S] Gnashing Fang (once inside No Mercy, once outside); stop at 6+ targets at Lv70 → 烈牙(16146)

**GNB.b11：Lv72–75** 命運之環 (16163, Lv72, AoE 300, 1 cartridge).
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
   4. [S] Gnashing Fang chain step 2 → 猛獸爪(16147)
   5. [S] Gnashing Fang chain step 3 → 凶禽爪(16150)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ targets: Fated Circle → 命運之環(16163)
   2. [S] combo.last is 惡魔切 → 惡魔殺(16149)
   3. [S] 2+ targets: Demon Slice → 惡魔切(16141)
- 爆發：
   1. [S] Gnashing Fang chain, Continuation, Sonic Break, Bow Shock, Danger Zone, No Mercy as b10 → 烈牙(16146)
   2. [S] No Mercy off cooldown in combat → 無情(16138)
   3. [S] Danger Zone on cooldown, any target count → 危險帶(16144)
   4. [S] Sonic Break during No Mercy → 音速破(16153)

**GNB.b12：Lv76–79** 血壤 (16164, Lv76, 120s): refills cartridges (amount is unresolved in the sheet before Lv88; S4 says 3) and later grants 心有靈獅.
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
   4. [S] Gnashing Fang chain step 2 → 猛獸爪(16147)
   5. [S] Gnashing Fang chain step 3 → 凶禽爪(16150)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ targets: Fated Circle; combo AoE → 命運之環(16163)
   2. [S] AoE combo start at 3+ targets → 惡魔切(16141)
- 爆發：
   1. [S] Bloodfest only with an empty gauge, normally inside No Mercy → 血壤(16164)
   2. [S] Spend cartridges after Bloodfest inside No Mercy → 爆發擊(16162)
   3. [S] Gnashing Fang chain / Continuation / Sonic Break / Bow Shock / Danger Zone / No Mercy → 烈牙(16146)
   4. [S] No Mercy off cooldown in combat → 無情(16138)

**GNB.b13：Lv80–87** 爆破領域 (16165, Lv80, replaces 危險帶, 30s). 剛玉之心 (25758, Lv82). Lv84: 極光 2 charges; 利刃斬 200, 殘暴彈 160, 迅連斬 140. Lv86: 爆發擊 grants 超高速預備 -> 超高速 (25759, oGCD via 續劍).
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
   4. [S] Gnashing Fang chain step 2 → 猛獸爪(16147)
   5. [S] Gnashing Fang chain step 3 → 凶禽爪(16150)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ targets: Fated Circle; Demon Slaughter combo at 2+ → 命運之環(16163)
   2. [S] AoE combo start at 3+ targets → 惡魔切(16141)
- 爆發：
   1. [S] Blasting Zone on cooldown (any target count) → 爆破領域(16165)
   2. [S] Hypervelocity after Burst Strike (weave, within 10s) → 超高速(25759)
   3. [S] Gnashing Fang chain with Continuation weaves → 烈牙(16146)
   4. [S] Bloodfest only with empty gauge (inside No Mercy) → 血壤(16164)

**GNB.b14：Lv88–89** 晶壤 cap 3 (trait 88); 血壤 grants 3 cartridges. S3's 'Bloodfest raises the cap to 6' is not in the TC sheet (cap 3 only), so Bloodfest is used at 0 cartridges.
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
   4. [S] Gnashing Fang chain step 2 → 猛獸爪(16147)
   5. [S] Gnashing Fang chain step 3 → 凶禽爪(16150)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ targets: Fated Circle → 命運之環(16163)
   2. [S] AoE combo start at 3+ targets → 惡魔切(16141)
- 爆發：
   1. [S] Bloodfest at 0 cartridges, inside No Mercy → 血壤(16164)
   2. [S] Gnashing Fang chain, Blasting Zone, Bow Shock, Sonic Break, No Mercy as b13 → 烈牙(16146)
   3. [S] No Mercy off cooldown in combat → 無情(16138)
   4. [S] Blasting Zone on cooldown, any target count → 爆破領域(16165)
- 資源：
   1. [I] cartridges at 3: spend 爆發擊/命運之環 before the next finisher overflows → 爆發擊(16162)

**GNB.b15：Lv90–93** 倍攻 (25760, Lv90, 1200 AoE, 60s own cooldown; sheet cost 1 cartridge while S3/S4 say 2). 大星雲 (36935, Lv92, replaces 星雲).
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
   4. [S] Gnashing Fang chain step 2 → 猛獸爪(16147)
   5. [S] Gnashing Fang chain step 3 → 凶禽爪(16150)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ targets: Fated Circle; Demon Slaughter combo at 2+ (until Lv94) → 命運之環(16163)
   2. [S] AoE combo start at 3+ targets → 惡魔切(16141)
- 爆發：
   1. [S] Double Down first inside No Mercy (any target count) → 倍攻(25760)
   2. [S] Gnashing Fang chain inside No Mercy → 烈牙(16146)
   3. [S] Sonic Break inside No Mercy → 音速破(16153)
   4. [S] No Mercy on cooldown (Blasting Zone and Bow Shock in any order are separate rules) → 無情(16138)

**GNB.b16：Lv94–95** Potency traits (Lv94): 利刃斬 300, 殘暴彈 240, 迅連斬 240, 爆發擊 460, 烈牙 500 / 猛獸爪 560 / 凶禽爪 620, 撕喉 240 / 裂膛 280 / 穿目 320, 爆破領域 800, 超高速 200.
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
   4. [S] Gnashing Fang chain step 2 → 猛獸爪(16147)
   5. [S] Gnashing Fang chain step 3 → 凶禽爪(16150)
- 範圍技（臨界敵數 3）：
   1. [S] combo AoE at 3+ targets from Lv94 → 惡魔切(16141)
   2. [S] Fated Circle at 2+ → 命運之環(16163)
   3. [S] Gnashing Fang stops at 3+ targets (Lv94+); Sonic Break stops at 5+ → 命運之環(16163)
- 爆發：
   1. [S] Double Down inside No Mercy; Gnashing Fang chain; Sonic Break; Blasting Zone; Bow Shock; Bloodfest at 0 cartr… → 倍攻(25760)
   2. [S] Continuation weaves after each trigger → 撕喉(16156)
   3. [S] No Mercy off cooldown in combat → 無情(16138)
   4. [S] Blasting Zone on cooldown, any target count → 爆破領域(16165)
- 資源：
   1. [I] spend cartridges before overflow at cap 3 → 爆發擊(16162)

**GNB.b17：Lv96–99** 續劍 II (Lv96): 命運之環 grants 命運之印預備 -> 命運之印 (36936, oGCD, 120 AoE) via 續劍.
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
   4. [S] Gnashing Fang chain step 2 → 猛獸爪(16147)
   5. [S] Gnashing Fang chain step 3 → 凶禽爪(16150)
- 範圍技（臨界敵數 3）：
   1. [S] combo AoE at 3+, Fated Circle at 2+ → 命運之環(16163)
   2. [S] AoE combo start at 3+ targets → 惡魔切(16141)
- 爆發：
   1. [S] Fated Brand (Continuation) after Fated Circle → 命運之印(36936)
   2. [S] Double Down inside No Mercy; Gnashing Fang chain; Sonic Break; Blasting Zone; Bow Shock; Bloodfest → 倍攻(25760)
   3. [S] No Mercy off cooldown in combat → 無情(16138)
   4. [S] Blasting Zone on cooldown, any target count → 爆破領域(16165)
- 資源：
   1. [I] spend cartridges before overflow → 爆發擊(16162)

**GNB.b18：Lv100–100** 血壤 grants 心有靈獅 (30s): 崛起之心 (36937, 1000, -60% others) > 支配之心 (36938, 1100) > 終結之心 (36939, 1200) chain. Level cap.
- 單體：
   1. [S] combo.last is 殘暴彈 → 迅連斬(16145)
   2. [S] combo.last is 利刃斬 → 殘暴彈(16139)
   3. [S] otherwise → 利刃斬(16137)
   4. [S] Gnashing Fang chain step 2 → 猛獸爪(16147)
   5. [S] Gnashing Fang chain step 3 → 凶禽爪(16150)
- 範圍技（臨界敵數 3）：
   1. [S] combo AoE at 3+; Fated Circle at 2+; Double Down any count; Gnashing Fang stops at 3+; Sonic Break up to 5 → 命運之環(16163)
   2. [S] AoE combo start at 3+ targets → 惡魔切(16141)
- 爆發：
   1. [S] Reign of Beasts inside No Mercy, any target count → 崛起之心(36937)
   2. [S] Reign chain step 2 → 支配之心(36938)
   3. [S] Reign chain step 3 → 終結之心(36939)
   4. [S] Double Down then Gnashing Fang then Sonic Break inside No Mercy (hard before soft cooldowns) → 倍攻(25760)

### DNC 舞者（job，8 個區間）

起始等級：60。

**DNC.s1：Lv1–29** Sheet lists 瀑瀉 (15989, Lv1) -> 噴泉 (15990, Lv2 combo), 風車 (15993, Lv15, AoE), 標準舞步 (15997, Lv15, 30s dance), 逆瀑瀉 (15991, Lv20, needs 對稱投擲), 落刃雨 (15994, Lv25, combo 160). Reached only by level sync (earliest duty Lv15).
- 單體：
   1. [S] 對稱投擲 present (Lv20+) → 逆瀑瀉(15991)
   2. [S] Last GCD was 瀑瀉 (combo) → 噴泉(15990)
   3. [S] Otherwise → 瀑瀉(15989)
- 範圍技（臨界敵數 2）：
   1. [S] 2+ enemies within 5y → 風車(15993)
   2. [S] Last GCD was 風車 (Lv25+) → 落刃雨(15994)
- 資源：
   1. [S] Standard Step ready (Lv15+), safe moment → 標準舞步(15997)

**DNC.s2：Lv30–59** 扇舞・序 (16007, Lv30; Fourfold Feathers trait Lv30), 升風車 (15995, Lv35), 墜噴泉 (15992, Lv40), 落血雨 (15996, Lv45), 扇舞・破 (16008, Lv50 AoE), 前衝步 (16010, Lv50), 治療之華爾滋 (Lv52), 防守之桑巴 (Lv56). Trait Lv50 +10% damage.
- 單體：
   1. [S] 對稱投擲 present → 逆瀑瀉(15991)
   2. [S] Lv40+ 非對稱投擲 present → 墜噴泉(15992)
   3. [S] Last GCD was 瀑瀉 → 噴泉(15990)
   4. [S] Otherwise → 瀑瀉(15989)
   5. [S] Feathers == 4 (spend before a proc would overcap), Lv30+ → 扇舞・序(16007)
   6. [I] Feathers >= 1 and a free weave slot (no burst planning below Lv60) → 扇舞・序(16007)
- 範圍技（臨界敵數 2）：
   1. [S] Lv35+ 對稱投擲 present → 升風車(15995)
   2. [S] Lv45+ 非對稱投擲 present → 落血雨(15996)
   3. [S] Last GCD was 風車 → 落刃雨(15994)
   4. [S] Otherwise 2+ enemies → 風車(15993)
   5. [S] Lv50+ feathers >= 4 on 2+ enemies → 扇舞・破(16008)
- 資源：
   1. [S] Standard Step ready, safe moment → 標準舞步(15997)

**DNC.b1：Lv60–69** Job start. 閉式舞姿 (16006, Lv60) sets a Dance Partner (shares Standard Finish, Devilment, Curing Waltz). Trait Lv60 +10% (to 1.2x). 進攻之探戈 (16011, Lv62, 120s, +20% crit and direct hit for 20s, shared with the partner). 扇舞・急 (16009, Lv66): 扇舞・序/扇舞・破 have a 50% cha…
- 單體：
   1. [S] 扇舞・急預備 present (Lv66+) → 扇舞・急(16009)
   2. [S] 對稱投擲 present → 逆瀑瀉(15991)
   3. [S] 非對稱投擲 present → 墜噴泉(15992)
   4. [S] Last GCD was 瀑瀉 → 噴泉(15990)
   5. [S] Otherwise → 瀑瀉(15989)
   6. [S] Feathers == 4 → 扇舞・序(16007)
   7. [S] Devilment active or ready: spend feathers during it → 扇舞・序(16007)
- 範圍技（臨界敵數 2）：
   1. [S] 扇舞・急預備 present → 扇舞・急(16009)
   2. [S] 對稱投擲 present → 升風車(15995)
   3. [S] 非對稱投擲 present → 落血雨(15996)
   4. [S] Last GCD was 風車 → 落刃雨(15994)
   5. [S] Otherwise → 風車(15993)
- 維持：
   1. [S] Standard Step ready, no enemy about to die → 標準舞步(15997)
   2. [I] Partner dropped / changed → 閉式舞姿(16006)
- 爆發：
   1. [S] Devilment ready, in combat, target lives >= 20s → 進攻之探戈(16011)
- 資源：
   1. [S] Feathers >= 4 → 扇舞・序(16007)

**DNC.b2：Lv70–75** 技巧舞步 (15998, Lv70, 120s, needs quest "Save the Last Dance for Me"): a 4-step dance, Technical Finish 350/540/720/900/1300 potency for 0-4 steps and a party buff of 1-5% for 20s. 百花爭艷 (16013, Lv72, 60s): grants 對稱投擲・百花爭艷, 非對稱投擲・百花爭艷, 扇舞・急預備 for 30s.
- 單體：
   1. [S] 扇舞・急預備 present → 扇舞・急(16009)
   2. [S] Either symmetric proc present (incl. 百花爭艷 variants) → 逆瀑瀉(15991) / 墜噴泉(15992)
   3. [S] Last GCD was 瀑瀉 → 噴泉(15990)
   4. [S] Otherwise → 瀑瀉(15989)
   5. [S] Feathers == 4 or Devilment/Technical window → 扇舞・序(16007)
- 範圍技（臨界敵數 2）：
   1. [S] 扇舞・急預備 → 扇舞・急(16009)
   2. [S] Proc present, 2+ enemies → 升風車(15995) / 落血雨(15996)
   3. [S] Last was 風車 → 落刃雨(15994)
   4. [S] Otherwise → 風車(15993)
   5. [S] Feathers == 4 → 扇舞・破(16008)
- 維持：
   1. [S] Standard Step ready, Technical Step not within 6s → 標準舞步(15997)
- 爆發：
   1. [S] Technical Step ready and Standard Step not due within 6s (otherwise hold Standard Step) → 技巧舞步(15998)
   2. [S] Technical Finish just applied → 進攻之探戈(16011)
   3. [S] Flourish ready in combat (Lv72+), no Fan Dance III active → 百花爭艷(16013)
- 資源：
   1. [S] Feathers >= 4 → 扇舞・序(16007)
   2. [I] Before Technical Step: bank 3 feathers → 扇舞・序(16007)

**DNC.b3：Lv76–85** Esprit gauge (Lv76 trait 伶俐): Standard/Technical Finish grant Esprit to you and partner/party; combo actions +5. 劍舞 (16005, Lv76, 50 Esprit). 前衝步 3 charges (Lv78). 即興表演 (16014, Lv80, 120s). 提拉納 (25790, Lv82, 600, +50 Esprit, after Technical Finish, trait 提拉納預…
- 單體：
   1. [S] Saber Dance when Esprit would overcap (Esprit >= 80) → 劍舞(16005)
   2. [S] Tillana ready (Lv82+) and Esprit <= 30 → 技巧舞步(15998)
   3. [S] 扇舞・急預備 present → 扇舞・急(16009)
   4. [S] Either proc present → 逆瀑瀉(15991) / 墜噴泉(15992)
   5. [S] Last GCD was 瀑瀉 → 噴泉(15990)
   6. [S] Otherwise → 瀑瀉(15989)
- 範圍技（臨界敵數 2）：
   1. [S] 扇舞・急預備 → 扇舞・急(16009)
   2. [S] Esprit >= 80 → 劍舞(16005)
   3. [S] Proc present, 2+ enemies → 升風車(15995) / 落血雨(15996)
   4. [S] Last was 風車 → 落刃雨(15994)
   5. [S] Otherwise → 風車(15993)
- 維持：
   1. [S] Standard Step ready, Technical Step not within 6s → 標準舞步(15997)
- 爆發：
   1. [S] Technical Step ready (hold Standard Step if due within 6s) → 技巧舞步(15998)
   2. [S] Right after Technical Finish → 進攻之探戈(16011)
   3. [S] Tillana window after Technical Finish → 技巧舞步(15998)
   4. [S] Flourish ready, no Fan Dance III active → 百花爭艷(16013)
- 資源：
   1. [S] Feathers >= 4 → 扇舞・序(16007)
   2. [S] Esprit >= 80 outside burst → 劍舞(16005)

**DNC.b4：Lv86–91** 扇舞・終 (25791, Lv86, 15y cone oGCD): Flourish grants 扇舞・終預備 (30s). 防守之桑巴 90s (Lv88). 流星舞 (25792, Lv90, 600, auto crit+direct, line): Devilment grants 流星舞預備 (20s).
- 單體：
   1. [S] Esprit >= 80 → 劍舞(16005)
   2. [S] 流星舞預備 about to expire (Devilment ending) → 流星舞(25792)
   3. [S] Tillana ready and Esprit <= 30 → 技巧舞步(15998)
   4. [S] 扇舞・終預備 present → 扇舞・終(25791)
   5. [S] 扇舞・急預備 present → 扇舞・急(16009)
   6. [S] Either proc present → 逆瀑瀉(15991) / 墜噴泉(15992)
   7. [S] Last GCD was 瀑瀉 → 噴泉(15990)
   8. [S] Otherwise → 瀑瀉(15989)
- 範圍技（臨界敵數 2）：
   1. [S] 扇舞・終預備 → 扇舞・終(25791)
   2. [S] 流星舞預備 → 流星舞(25792)
   3. [S] 扇舞・急預備 → 扇舞・急(16009)
   4. [S] Esprit >= 80 → 劍舞(16005)
   5. [S] Proc present, 2+ enemies → 升風車(15995) / 落血雨(15996)
- 維持：
   1. [S] Standard Step ready, Technical Step not within 6s → 標準舞步(15997)
- 爆發：
   1. [S] Technical Step → 技巧舞步(15998)
   2. [S] Right after Technical Finish: Devilment → 進攻之探戈(16011)
   3. [S] Tillana → 技巧舞步(15998)
   4. [S] Flourish (no Fan Dance III active) → 百花爭艷(16013)
- 資源：
   1. [S] Feathers >= 4 → 扇舞・序(16007)
   2. [S] Esprit >= 80 outside burst → 劍舞(16005)

**DNC.b5：Lv92–99** 落幕舞 (36983, Lv92): Standard Finish grants 落幕舞預備 (30s); 520 potency, splash. Lv94 potency traits (傾瀉/瀑瀉 220, 噴泉 120, 逆瀑瀉 280, 墜噴泉 340, 扇舞・序 180, 扇舞・急 220, 劍舞 520, 扇舞・終 420, 雙色標準舞步結束 850, 四色技巧舞步結束 1300). Lv96: 結束動作 (36984, 850) from Flourish, replaces Standard …
- 單體：
   1. [S] Esprit >= 80 (or in burst) → 劍舞(16005)
   2. [S] 流星舞預備 present: use before it expires → 流星舞(25792)
   3. [S] Tillana ready and Esprit <= 30 → 技巧舞步(15998)
   4. [S] 落幕舞預備 present, use before the 30s window ends → 落幕舞(36983)
   5. [S] Finishing Move ready (Lv96+) during burst → 標準舞步(15997)
   6. [S] 扇舞・終預備 → 扇舞・終(25791)
   7. [S] 扇舞・急預備 → 扇舞・急(16009)
   8. [S] Either proc present → 逆瀑瀉(15991) / 墜噴泉(15992)
   9. [S] Last GCD was 瀑瀉 → 噴泉(15990)
   10. [S] Otherwise → 瀑瀉(15989)
- 範圍技（臨界敵數 2）：
   1. [S] Burst buttons first (Starfall, Tillana, Last Dance, Saber Dance, Fan Dance IV/III) → 流星舞(25792) / 技巧舞步(15998) / 落幕舞(36983) / 劍舞(16005) / 扇舞・終(25791) / 扇舞・急(16009)
   2. [S] Proc present, 2+ enemies → 升風車(15995) / 落血雨(15996)
   3. [S] Last was 風車 → 落刃雨(15994)
   4. [S] Otherwise 2+ enemies → 風車(15993)
   5. [S] Feathers == 4 on 2+ enemies → 扇舞・破(16008)
- 維持：
   1. [S] Standard Step / Finishing Move ready, Technical Step not within 6s → 標準舞步(15997)
- 爆發：
   1. [S] Technical Step ready (Standard Step not due within 6s) → 技巧舞步(15998)
   2. [S] After Technical Finish: Devilment → 進攻之探戈(16011)
   3. [S] Flourish ready (no Fan Dance III active) → 百花爭艷(16013)
   4. [S] Burst window: feathers and Esprit spenders → 扇舞・序(16007) / 劍舞(16005)
- 資源：
   1. [S] Feathers >= 4 → 扇舞・序(16007)
   2. [S] Esprit >= 80 outside burst → 劍舞(16005)

**DNC.b6：Lv100–100** 拂曉舞 (36985, Lv100): Technical Finish grants 拂曉舞預備 (30s); the first 劍舞 (needs 50 Esprit) while it is active becomes 拂曉舞 (1000 potency, ~2x).
- 單體：
   1. [S] 拂曉舞預備 present and Esprit >= 50 → 劍舞(16005)
   2. [S] Esprit >= 80 → 劍舞(16005)
   3. [S] 流星舞預備 about to expire → 流星舞(25792)
   4. [S] Tillana, Esprit <= 30 (else after spending Esprit) → 技巧舞步(15998)
   5. [S] 落幕舞預備 → 落幕舞(36983)
   6. [S] Finishing Move in burst → 標準舞步(15997)
   7. [S] 扇舞・終預備 / 扇舞・急預備 → 扇舞・終(25791) / 扇舞・急(16009)
   8. [S] Either proc present → 逆瀑瀉(15991) / 墜噴泉(15992)
   9. [S] Last GCD was 瀑瀉 → 噴泉(15990)
   10. [S] Otherwise → 瀑瀉(15989)
- 範圍技（臨界敵數 2）：
   1. [S] Burst buttons (cleave) → 劍舞(16005) / 流星舞(25792) / 技巧舞步(15998) / 落幕舞(36983) / 劍舞(16005) / 扇舞・終(25791) / 扇舞・急(16009)
   2. [S] Proc present, 2+ enemies → 升風車(15995) / 落血雨(15996)
   3. [S] Last was 風車 → 落刃雨(15994)
   4. [S] Otherwise → 風車(15993)
   5. [S] Feathers == 4 → 扇舞・破(16008)
- 維持：
   1. [S] Standard Step / Finishing Move on cooldown unless Technical Step is within 6s → 標準舞步(15997)
- 爆發：
   1. [S] Technical Step → 技巧舞步(15998)
   2. [S] Devilment right after Technical Finish → 進攻之探戈(16011)
   3. [S] Flourish (no Fan Dance III active) → 百花爭艷(16013)
   4. [S] Hold >= 3 feathers for burst, spend a 4th → 扇舞・序(16007)
- 資源：
   1. [S] Esprit: enter burst with as much as possible; spend at 80+ otherwise → 劍舞(16005)
   2. [S] Feathers >= 4 → 扇舞・序(16007)

### RPR 奪魂者（job，8 個區間）

起始等級：70。

**RPR.b1：Lv1–14** 切割 (24373, Lv1), 增盈切割 (24374, Lv5, combo), 死亡之影 (24378, Lv10: applies 死亡烙印 +10% damage taken by the target from you, 30s, extendable to 60s). Role: 內丹 Lv8, 掃腿 Lv10, 浴血 Lv12.
- 單體：
   1. [S] keep Shadow of Death up (Lv10+) → 死亡之影(24378)
   2. [S] combo step 2 → 增盈切割(24374)
   3. [S] combo starter → 切割(24373)

**RPR.b2：Lv15–29** 勾刃 (24386, Lv15, cast 1.3s ranged), 地獄入境/地獄出境 (24401/24402, Lv20, 15m dash, makes the next Harpe instant), 牽制 Lv22, 旋轉切割 (24376, Lv25, AoE).
- 單體：
   1. [S] keep Shadow of Death up → 死亡之影(24378)
   2. [S] combo step 2 → 增盈切割(24374)
   3. [S] combo starter → 切割(24373)
- 範圍技（臨界敵數 3）：
   1. [S] 3+ enemies → 旋轉切割(24376)

**RPR.b3：Lv30–49** 地獄切割 (24375, Lv30, combo step 3), 親疏自行 Lv32, 死亡之渦 (24379, Lv35, AoE debuff), 神秘紋 (24404, Lv40, shield 10% max HP, 5s), 惡夢切割 (24377, Lv45, AoE combo step 2).
- 單體：
   1. [S] Shadow of Death → 死亡之影(24378)
   2. [S] combo step 3 → 地獄切割(24375)
   3. [S] combo step 2 → 增盈切割(24374)
   4. [S] starter → 切割(24373)
- 範圍技（臨界敵數 3）：
   1. [S] maintain Whorl of Death → 死亡之渦(24379)
   2. [S] AoE combo step 2 → 惡夢切割(24377)
   3. [S] AoE starter → 旋轉切割(24376)

**RPR.b4：Lv50–69** Soul gauge (trait 靈魂 Lv50): weapon skills grant Soul (Slice +10). 隱匿揮割 (24389, Lv50, oGCD, 340 potency, spends 50 Soul), 束縛揮割 (24392, Lv55, AoE), 靈魂切片 (24380, Lv60, +50 Soul, 30s, shared with Soul Scythe), 靈魂鐮刀 (24381, Lv65, AoE +50 Soul). Lv60 trait raises S…
- 單體：
   1. [S] Shadow of Death → 死亡之影(24378)
   2. [S] Soul Slice on cooldown while Soul <= 50 → 靈魂切片(24380)
   3. [S] spend 50 Soul → 隱匿揮割(24389)
   4. [S] combo filler → 地獄切割(24375)
   5. [S] combo step 2 → 增盈切割(24374)
   6. [S] starter → 切割(24373)
- 範圍技（臨界敵數 3）：
   1. [S] maintain Whorl of Death → 死亡之渦(24379)
   2. [S] Soul Scythe on cooldown while Soul <= 50 → 靈魂鐮刀(24381)
   3. [S] Grim Swathe at 50+ Soul → 束縛揮割(24392)
   4. [S] AoE combo → 惡夢切割(24377)
   5. [S] AoE starter → 旋轉切割(24376)
- 資源：
   1. [I] avoid Soul overcap (cap 100) → 隱匿揮割(24389)
   2. [I] avoid Soul overcap (cap 100) → 束縛揮割(24392)

**RPR.b5：Lv70–79** Soul Reaver (trait Lv70): Blood Stalk/Grim Swathe (and Unveiled variants 絞決爪/縊殺爪) give 妖異之鐮 (30s); then 絞決 (24382) / 縊殺 (24383, flank/rear 500 at Lv94) or 斷首 (24384, AoE cone) are enabled; each of Gibbet/Gallows buffs the other (絞決效果提高 / 縊殺效果提高 60s). 神秘環 (244…
- 單體：
   1. [S] Arcane Circle on cooldown → 神秘環(24405)
   2. [S] Keep 死亡烙印 up → 死亡之影(24378)
   3. [S] Gallows with the Gallows buff → 縊殺(24383)
   4. [S] Gibbet otherwise → 絞決(24382)
   5. [S] Gluttony on cooldown at 50 Soul → 暴食(24393)
   6. [S] Soul Slice at 50 Soul or less → 靈魂切片(24380)
   7. [S] Unveiled Gallows with the Gallows buff → 縊殺爪(24391)
   8. [S] Unveiled Gibbet with the Gibbet buff → 絞決爪(24390)
   9. [S] Blood Stalk at 50 Soul → 隱匿揮割(24389)
   10. [S] combo step 3 → 地獄切割(24375)
   11. [S] combo step 2 → 增盈切割(24374)
   12. [S] combo starter → 切割(24373)
- 範圍技（臨界敵數 2）：
   1. [S] Arcane Circle on cooldown → 神秘環(24405)
   2. [S] Whorl of Death to refresh 死亡烙印 → 死亡之渦(24379)
   3. [S] Guillotine with Soul Reaver → 斷首(24384)
   4. [S] Gluttony at 50 Soul → 暴食(24393)
   5. [S] Soul Scythe at 50 Soul or less → 靈魂鐮刀(24381)

**RPR.b6：Lv80–87** 夜遊魂衣 (24394, Lv80, oGCD 5s recast, 50 Shroud): 虛無收割 (24395) / 交錯收割 (24396) single target and 陰冷收割 (24397) AoE replace the loop with 1.5s GCDs; Shroud (魂衣) comes from Gibbet/Gallows/Guillotine (+10 each). 播魂種 (24387, Lv82; instant out of combat, 5s cast in com…
- 單體：
   1. [S] Arcane Circle on cooldown → 神秘環(24405)
   2. [S] Lemure's Slice with 2 Void Orbs → 夜遊魂收割(24400)
   3. [R] Cross Reaping after Void Reaping → 交錯收割(24396)
   4. [S] Void Reaping otherwise during Enshroud → 虛無收割(24395)
   5. [I] Enshroud at 50 Shroud → 夜遊魂衣(24394)
   6. [I] Enshroud at 100 Shroud to avoid overcap → 夜遊魂衣(24394)
   7. [S] Keep 死亡烙印 up → 死亡之影(24378)
   8. [S] Gallows with the Gallows buff → 縊殺(24383)
   9. [S] Gibbet otherwise → 絞決(24382)
   10. [S] Gluttony on cooldown at 50 Soul → 暴食(24393)
   11. [S] Soul Slice at 50 Soul or less → 靈魂切片(24380)
   12. [S] Unveiled Gallows with the Gallows buff → 縊殺爪(24391)
- 範圍技（臨界敵數 2）：
   1. [S] Arcane Circle on cooldown → 神秘環(24405)
   2. [S] Lemure's Scythe with 2 Void Orbs → 夜遊魂切割(24399)
   3. [S] Grim Reaping in Enshroud → 陰冷收割(24397)
   4. [I] Enshroud at 50 Shroud → 夜遊魂衣(24394)
   5. [S] Whorl of Death to refresh 死亡烙印 → 死亡之渦(24379)
- 資源：
   1. [S] Soul Sow between pulls → 播魂種(24387)

**RPR.b7：Lv88–99** 大豐收 (24385, Lv88): line weaponskill whose potency (720-1000) scales with Immortal Sacrifice stacks (from Arcane Circle, max 8, 4 in light parties), grants 夜遊魂衣預備 (free Enshroud) and 補完. 團契 (24398, Lv90, last GCD of Enshroud, ends it, grants 完人預備 after Plentif…
- 單體：
   1. [S] Arcane Circle on cooldown → 神秘環(24405)
   2. [S] Lemure's Slice with 2 Void Orbs → 夜遊魂收割(24400)
   3. [S] Communio as the last Enshroud GCD → 團契(24398)
   4. [S] Sacrificium during Enshroud → 祭牲(36969)
   5. [R] Cross Reaping after Void Reaping → 交錯收割(24396)
   6. [S] Void Reaping otherwise during Enshroud → 虛無收割(24395)
   7. [S] Plentiful Harvest with Immortal Sacrifice → 大豐收(24385)
   8. [S] Free Enshroud after Plentiful Harvest → 夜遊魂衣(24394)
   9. [I] Enshroud at 50 Shroud → 夜遊魂衣(24394)
   10. [I] Enshroud at 100 Shroud to avoid overcap → 夜遊魂衣(24394)
   11. [S] Keep 死亡烙印 up → 死亡之影(24378)
   12. [S] Executioner's Gallows with the Gallows buff → 縊殺處刑(36971)
- 範圍技（臨界敵數 2）：
   1. [S] Arcane Circle on cooldown → 神秘環(24405)
   2. [S] Communio as the last Enshroud GCD → 團契(24398)
   3. [S] Sacrificium during Enshroud → 祭牲(36969)
   4. [S] Lemure's Scythe with 2 Void Orbs → 夜遊魂切割(24399)
   5. [S] Grim Reaping in Enshroud → 陰冷收割(24397)
- 資源：
   1. [S] Soul Sow between pulls → 播魂種(24387)

**RPR.b8：Lv100–100** 完人 (36973, Lv100): ranged weaponskill replacing Communio under 完人預備 (from Plentiful Harvest's 補完 + Communio). Burst window pairs Communio x2 and Perfectio inside Arcane Circle (S7).
- 單體：
   1. [S] Arcane Circle on cooldown → 神秘環(24405)
   2. [S] Perfectio when 完人預備 is up → 完人(36973)
   3. [S] Lemure's Slice with 2 Void Orbs → 夜遊魂收割(24400)
   4. [S] Communio as the last Enshroud GCD → 團契(24398)
   5. [S] Sacrificium during Enshroud → 祭牲(36969)
   6. [R] Cross Reaping after Void Reaping → 交錯收割(24396)
   7. [S] Void Reaping otherwise during Enshroud → 虛無收割(24395)
   8. [S] Plentiful Harvest with Immortal Sacrifice → 大豐收(24385)
   9. [S] Free Enshroud after Plentiful Harvest → 夜遊魂衣(24394)
   10. [I] Enshroud at 50 Shroud → 夜遊魂衣(24394)
   11. [S] Enshroud inside Arcane Circle at 50 Shroud (Lv100 window) → 夜遊魂衣(24394)
   12. [I] Enshroud at 100 Shroud to avoid overcap → 夜遊魂衣(24394)
- 範圍技（臨界敵數 2）：
   1. [S] Arcane Circle on cooldown → 神秘環(24405)
   2. [S] Perfectio → 完人(36973)
   3. [S] Communio as the last Enshroud GCD → 團契(24398)
   4. [S] Sacrificium during Enshroud → 祭牲(36969)
   5. [S] Lemure's Scythe with 2 Void Orbs → 夜遊魂切割(24399)

### SGE 賢者（job，7 個區間）

起始等級：70。

**SGE.b1：Lv1–9** 注藥 (24283, Lv1, cast 1.5s, 300 MP-units 3), 診斷 (24284, Lv2, cast 1.5s heal), 心關 (24285, Lv4, oGCD, 5s recast: your attack spells heal the Kardia target), 沉靜 (16560, Lv8, role sleep).
- 單體：
   1. [I] always → 注藥(24283)

**SGE.b2：Lv10–29** 預後 (24286, Lv10, cast 2.0s party heal 300), 復原 (7568, Lv10, role), 復甦 (24287, Lv12, raise, cast 8.0s), 醒夢 Lv14, 即刻詠唱 Lv18, 自生 (24288, Lv20, regen 100 per tick 15s, 60s), 發炎 (24289, Lv26, 2 charges, instant, AoE, range 6). Trait Lv20 x1.1.
- 單體：
   1. [S] Phlegma charge → 發炎(24289)
   2. [S] filler → 注藥(24283)
- 範圍技（臨界敵數 2）：
   1. [I] Phlegma on 2+ targets → 發炎(24289)

**SGE.b3：Lv30–44** 均衡 (24290, Lv30): the next Dosis/Diagnosis/Prognosis becomes Eukrasian: 均衡注藥 (24293) 30s DoT, 均衡診斷 (24291) shield, 均衡預後 (24292) party shield (Eukrasia is a 1s GCD then the Eukrasian spell, 2.5s total per S7). 拯救 (24294, Lv35, 90s: Kardia heals x1.7 for 4 stac…
- 單體：
   1. [S] cast the Eukrasian DoT right after Eukrasia → 均衡注藥(24293)
   2. [S] press Eukrasia when the DoT is about to lapse → 均衡(24290)
   3. [S] Phlegma charge → 發炎(24289)
   4. [S] filler → 注藥(24283)
- 範圍技（臨界敵數 2）：
   1. [I] Phlegma on 2+ targets → 發炎(24289)

**SGE.b4：Lv45–65** 蛇膽 trait (Lv45): Addersgall, 1 stack per 20s, max 3, also gained out of combat. 靈橡清汁 (24296, Lv45, oGCD 600, 1s recast, 7% MP), 失衡 (24297, Lv46, PBAoE 160 instant), 營救 (7571, Lv48, role), 堅角清汁 (24298, Lv50, 10% party mitigation 15s, 30s), 寄生清汁 (24299, Lv52, 4…
- 單體：
   1. [S] cast the Eukrasian DoT right after Eukrasia → 均衡注藥(24293)
   2. [S] press Eukrasia when the DoT is about to lapse → 均衡(24290)
   3. [S] Phlegma charge → 發炎(24289)
   4. [S] filler → 注藥(24283)
- 範圍技（臨界敵數 2）：
   1. [I] Phlegma on 2+ targets → 發炎(24289)
   2. [S] Dyskrasia on 3+ targets → 失衡(24297)
- 資源：
   1. [I] spend Addersgall before it caps at 3 → 靈橡清汁(24296)

**SGE.b5：Lv66–79** 蛇刺 trait (Lv66): gained when a 均衡診斷 (or self 均衡預後) shield is fully consumed, max 3. 箭毒 (24304, Lv66, instant AoE, needs Addersting), 輸血 (24305, Lv70, shield 300 + Haima stacks), 注藥II/發炎II/均衡注藥II (Lv72, Dosis II 320, Phlegma II 490), 根素 (24309, Lv74), 整體論 (243…
- 單體：
   1. [S] cast the Eukrasian DoT right after Eukrasia → 均衡注藥(24293)
   2. [S] press Eukrasia when the DoT is about to lapse → 均衡(24290)
   3. [S] cast the Eukrasian DoT right after Eukrasia → 均衡注藥II(24308)
   4. [S] Phlegma charge → 發炎(24289)
   5. [S] Phlegma charge → 發炎II(24307)
   6. [S] spend Addersting while moving → 箭毒(24304)
   7. [R] Addersting at the cap → 箭毒(24304)
   8. [S] filler → 注藥(24283)
   9. [S] filler → 注藥II(24306)
- 範圍技（臨界敵數 2）：
   1. [I] Phlegma on 2+ targets → 發炎(24289)
   2. [I] Phlegma on 2+ targets → 發炎II(24307)
   3. [S] Dyskrasia on 3+ targets → 失衡(24297)
   4. [S] Toxikon on 3+ targets → 箭毒(24304)
- 資源：
   1. [S] Rhizomata when Addersgall is low → 根素(24309)
   2. [I] spend Addersgall before it caps at 3 → 靈橡清汁(24296)

**SGE.b6：Lv80–89** 泛輸血 (24311, Lv80, party Haima: 200 shield + 5 stacks, 120s), 注藥III/發炎III/均衡注藥III (Lv82), 均衡失衡 (37032, Lv82, AoE DoT), 失衡II/箭毒II (Lv82), 治療技能效果提高 (Lv85: Diagnosis 450, Kardia 170, E-Diagnosis shield 180%, E-Prognosis 320%), 混合 (24317, Lv86, +20% healing receiv…
- 單體：
   1. [S] cast the Eukrasian DoT right after Eukrasia → 均衡注藥II(24308)
   2. [S] press Eukrasia when the DoT is about to lapse → 均衡(24290)
   3. [S] cast the Eukrasian DoT right after Eukrasia → 均衡注藥III(24314)
   4. [S] Phlegma charge → 發炎II(24307)
   5. [S] Phlegma charge → 發炎III(24313)
   6. [S] spend Addersting while moving → 箭毒(24304)
   7. [S] spend Addersting while moving → 箭毒II(24316)
   8. [R] Addersting at the cap → 箭毒(24304)
   9. [R] Addersting at the cap → 箭毒II(24316)
   10. [S] filler → 注藥II(24306)
   11. [S] filler → 注藥III(24312)
- 範圍技（臨界敵數 2）：
   1. [I] Phlegma on 2+ targets → 發炎II(24307)
   2. [I] Phlegma on 2+ targets → 發炎III(24313)
   3. [S] press Eukrasia to apply the AoE DoT → 均衡(24290)
   4. [S] Eukrasian Dyskrasia → 均衡失衡(37032)
   5. [S] Dyskrasia on 3+ targets → 失衡(24297)
- 資源：
   1. [S] Rhizomata when Addersgall is low → 根素(24309)
   2. [I] spend Addersgall before it caps at 3 → 靈橡清汁(24296)

**SGE.b7：Lv90–100** 魂靈風息 (24318, Lv90, cast 1.5s line AoE, 120s, heals party 600, needs no Addersting), 心神風息 (37033, Lv92, oGCD AoE 600, 60s), 拯救 recast 60s (Lv94), 注藥III/箭毒II/魂靈風息 380 (Lv94 trait), 均衡預後II (37034, Lv96, 360p shield + 100p heal), 自生II buff 15s (Lv98), 智慧之愛 (37035…
- 單體：
   1. [S] Psyche on cooldown → 心神風息(37033)
   2. [S] Pneuma when the party is hurt → 魂靈風息(24318)
   3. [S] cast the Eukrasian DoT right after Eukrasia → 均衡注藥III(24314)
   4. [S] press Eukrasia when the DoT is about to lapse → 均衡(24290)
   5. [S] Phlegma charge → 發炎III(24313)
   6. [S] spend Addersting while moving → 箭毒II(24316)
   7. [R] Addersting at the cap → 箭毒II(24316)
   8. [S] filler → 注藥III(24312)
- 範圍技（臨界敵數 2）：
   1. [I] Phlegma on 2+ targets → 發炎III(24313)
   2. [S] press Eukrasia to apply the AoE DoT → 均衡(24290)
   3. [S] Eukrasian Dyskrasia → 均衡失衡(37032)
   4. [S] Dyskrasia on 3+ targets → 失衡II(24315)
   5. [S] Toxikon on 3+ targets → 箭毒II(24316)
- 資源：
   1. [S] Rhizomata when Addersgall is low → 根素(24309)
   2. [I] spend Addersgall before it caps at 3 → 靈橡清汁(24296)

### VPR 毒蛇劍士（job，10 個區間）

**VPR.b1：Lv1–29** Class-less job. Fang line: 壹之牙【咬創】(Lv1), 貳之牙【猛襲】(Lv5), 壹之牙【穿裂】(Lv10), 飛蛇之牙 (Lv15), 貳之牙【疾速】(Lv20), 壹之大牙【咬創】(Lv25). Sheet StartingLevel for VPR is 80, so Lv1-79 content is reachable only through level-synced/limited content, not by a fresh character.
- 單體：
   1. [S] start of the 3-step cycle: Honed Reavers is up (granted by 咬創), so Reaving Fangs is the +100 version → 壹之牙【穿裂】(34607)
   2. [S] start of the cycle: Honed Steel is up (granted by 穿裂), or no Honed buff → 壹之牙【咬創】(34606)
   3. [S] step 2 and Swiftscaled is missing → 貳之牙【疾速】(34609)
   4. [S] step 2 and Hunter's Instinct is missing → 貳之牙【猛襲】(34608)
   5. [S] step 2, both buffs present: alternate → 貳之牙【猛襲】(34608) / 貳之牙【疾速】(34609)
- 範圍技（臨界敵數 3）：
   1. [I] 3 or more enemies in melee range, Lv25+ → 壹之大牙【咬創】(34614)
- 維持：
   1. [S] keep both second-step buffs rolling (Lv20+) → 貳之牙【猛襲】(34608)

**VPR.b2：Lv30–54** Finishers: 參之牙【側擊/側裂/背擊/背裂】 (Lv30), 壹之大牙【穿裂】 (Lv35), 貳之大牙【猛襲】 (Lv40) and 【疾速】 (Lv45), 參之大牙【亂擊/亂裂】 (Lv50), 蛇行 (Lv40), 真北 (Lv50). The single-target loop is now the full 3-step flank/rear cycle.
- 單體：
   1. [S] start of the 3-step cycle: Honed Reavers is up (granted by 咬創), so Reaving Fangs is the +100 version → 壹之牙【穿裂】(34607)
   2. [S] start of the cycle: Honed Steel is up (granted by 穿裂), or no Honed buff → 壹之牙【咬創】(34606)
   3. [S] step 2 and Swiftscaled is missing → 貳之牙【疾速】(34609)
   4. [S] step 2 and Hunter's Instinct is missing → 貳之牙【猛襲】(34608)
   5. [S] step 2, both buffs present: alternate → 貳之牙【猛襲】(34608) / 貳之牙【疾速】(34609)
   6. [S] step 3 after Hunter's Sting, Flanksting venom is up → 參之牙【側擊】(34610)
   7. [S] step 3 after Hunter's Sting, Flankbane venom is up → 參之牙【側裂】(34611)
   8. [S] step 3 after Swiftskin's Sting, Hindsting venom is up → 參之牙【背擊】(34612)
   9. [S] step 3 after Swiftskin's Sting, Hindsbane venom is up → 參之牙【背裂】(34613)
   10. [I] step 3 with no venom status (first cycle of a fight) → 參之牙【側擊】(34610) / 參之牙【背擊】(34612)
   11. [I] positional cannot be hit in time → 真北(7546)
- 範圍技（臨界敵數 3）：
   1. [S] start of AoE cycle, Honed Reavers up (Lv35+) → 壹之大牙【穿裂】(34615)
   2. [S] start of AoE cycle → 壹之大牙【咬創】(34614)
   3. [S] AoE step 2 (Lv40 猛襲, Lv45 疾速) → 貳之大牙【疾速】(34617)
   4. [S] AoE step 2, otherwise → 貳之大牙【猛襲】(34616)
   5. [S] AoE step 3 (Lv50), Jagged Maw venom up → 參之大牙【亂擊】(34618)

**VPR.b3：Lv55–64** oGCD tail: 蛇尾術 (Lv55) -> 蛇尾擊 after a fang finisher (trait 524), -> 蛇尾閃 after a maw finisher (Lv60, trait 525). GCD sequence is unchanged from Lv50.
- 單體：
   1. [S] start of the 3-step cycle: Honed Reavers is up (granted by 咬創), so Reaving Fangs is the +100 version → 壹之牙【穿裂】(34607)
   2. [S] start of the cycle: Honed Steel is up (granted by 穿裂), or no Honed buff → 壹之牙【咬創】(34606)
   3. [S] step 2 and Swiftscaled is missing → 貳之牙【疾速】(34609)
   4. [S] step 2 and Hunter's Instinct is missing → 貳之牙【猛襲】(34608)
   5. [S] step 2, both buffs present: alternate → 貳之牙【猛襲】(34608) / 貳之牙【疾速】(34609)
   6. [S] step 3 after Hunter's Sting, Flanksting venom is up → 參之牙【側擊】(34610)
   7. [S] step 3 after Hunter's Sting, Flankbane venom is up → 參之牙【側裂】(34611)
   8. [S] step 3 after Swiftskin's Sting, Hindsting venom is up → 參之牙【背擊】(34612)
   9. [S] step 3 after Swiftskin's Sting, Hindsbane venom is up → 參之牙【背裂】(34613)
   10. [I] step 3 with no venom status (first cycle of a fight) → 參之牙【側擊】(34610) / 參之牙【背擊】(34612)
   11. [I] positional cannot be hit in time → 真北(7546)
- 範圍技（臨界敵數 3）：
   1. [S] start of AoE cycle, Honed Reavers up (Lv35+) → 壹之大牙【穿裂】(34615)
   2. [S] start of AoE cycle → 壹之大牙【咬創】(34614)
   3. [S] AoE step 2 (Lv40 猛襲, Lv45 疾速) → 貳之大牙【疾速】(34617)
   4. [S] AoE step 2, otherwise → 貳之大牙【猛襲】(34616)
   5. [S] AoE step 3 (Lv50), Jagged Maw venom up → 參之大牙【亂擊】(34618)
- 資源：
   1. [S] a single-target finisher has just hit (Lv55+) → 蛇尾擊(34634)
   2. [S] an AoE finisher has just hit (Lv60+) → 蛇尾閃(34635)

**VPR.b4：Lv65–74** Vicewinder line: 壹之蛇【強碎】 (Lv65, 2 charges, 40s) -> 貳之蛇【猛襲/疾速】 (Lv65); Vicepit line 壹之大蛇【強碎】 -> 貳之大蛇 (Lv70). Trait 674 (Lv74) raises fang potencies to 200/200/300/300. Vicewinder/Vicepit share one cooldown group. The Rattling Coil gauge and Twin oGCDs do not e…
- 單體：
   1. [S] start of the 3-step cycle: Honed Reavers is up (granted by 咬創), so Reaving Fangs is the +100 version → 壹之牙【穿裂】(34607)
   2. [S] start of the cycle: Honed Steel is up (granted by 穿裂), or no Honed buff → 壹之牙【咬創】(34606)
   3. [S] step 2 and Swiftscaled is missing → 貳之牙【疾速】(34609)
   4. [S] step 2 and Hunter's Instinct is missing → 貳之牙【猛襲】(34608)
   5. [S] step 2, both buffs present: alternate → 貳之牙【猛襲】(34608) / 貳之牙【疾速】(34609)
   6. [S] step 3 after Hunter's Sting, Flanksting venom is up → 參之牙【側擊】(34610)
   7. [S] step 3 after Hunter's Sting, Flankbane venom is up → 參之牙【側裂】(34611)
   8. [S] step 3 after Swiftskin's Sting, Hindsting venom is up → 參之牙【背擊】(34612)
   9. [S] step 3 after Swiftskin's Sting, Hindsbane venom is up → 參之牙【背裂】(34613)
   10. [I] step 3 with no venom status (first cycle of a fight) → 參之牙【側擊】(34610) / 參之牙【背擊】(34612)
   11. [I] positional cannot be hit in time → 真北(7546)
   12. [S] Vicewinder has 2 charges (or the next charge returns before the next fang step) → 壹之蛇【強碎】(34620)
- 範圍技（臨界敵數 3）：
   1. [S] start of AoE cycle, Honed Reavers up (Lv35+) → 壹之大牙【穿裂】(34615)
   2. [S] start of AoE cycle → 壹之大牙【咬創】(34614)
   3. [S] AoE step 2 (Lv40 猛襲, Lv45 疾速) → 貳之大牙【疾速】(34617)
   4. [S] AoE step 2, otherwise → 貳之大牙【猛襲】(34616)
   5. [S] AoE step 3 (Lv50), Jagged Maw venom up → 參之大牙【亂擊】(34618)
- 爆發：
   1. [S] even-minute party buff window → 壹之蛇【強碎】(34620)

**VPR.b5：Lv75–81** Twin oGCDs: 雙牙連術/雙牙亂術 (Lv75, trait 526) -> 雙牙連擊/雙牙亂擊 after Vicewinder coils; 雙牙連閃/雙牙亂閃 after Vicepit dens (Lv80, trait 527). Lv80 is the retail and sheet start level for a new VPR: a fresh character starts here with the full 1-80 kit.
- 單體：
   1. [S] start of the 3-step cycle: Honed Reavers is up (granted by 咬創), so Reaving Fangs is the +100 version → 壹之牙【穿裂】(34607)
   2. [S] start of the cycle: Honed Steel is up (granted by 穿裂), or no Honed buff → 壹之牙【咬創】(34606)
   3. [S] step 2 and Swiftscaled is missing → 貳之牙【疾速】(34609)
   4. [S] step 2 and Hunter's Instinct is missing → 貳之牙【猛襲】(34608)
   5. [S] step 2, both buffs present: alternate → 貳之牙【猛襲】(34608) / 貳之牙【疾速】(34609)
   6. [S] step 3 after Hunter's Sting, Flanksting venom is up → 參之牙【側擊】(34610)
   7. [S] step 3 after Hunter's Sting, Flankbane venom is up → 參之牙【側裂】(34611)
   8. [S] step 3 after Swiftskin's Sting, Hindsting venom is up → 參之牙【背擊】(34612)
   9. [S] step 3 after Swiftskin's Sting, Hindsbane venom is up → 參之牙【背裂】(34613)
   10. [I] step 3 with no venom status (first cycle of a fight) → 參之牙【側擊】(34610) / 參之牙【背擊】(34612)
   11. [I] positional cannot be hit in time → 真北(7546)
   12. [S] Vicewinder has 2 charges (or the next charge returns before the next fang step) → 壹之蛇【強碎】(34620)
- 範圍技（臨界敵數 3）：
   1. [S] start of AoE cycle, Honed Reavers up (Lv35+) → 壹之大牙【穿裂】(34615)
   2. [S] start of AoE cycle → 壹之大牙【咬創】(34614)
   3. [S] AoE step 2 (Lv40 猛襲, Lv45 疾速) → 貳之大牙【疾速】(34617)
   4. [S] AoE step 2, otherwise → 貳之大牙【猛襲】(34616)
   5. [S] AoE step 3 (Lv50), Jagged Maw venom up → 參之大牙【亂擊】(34618)
- 爆發：
   1. [S] even-minute window (pre-Lv90 shape) → 壹之蛇【強碎】(34620)
- 資源：
   1. [S] after Hunter's Coil: Twinfang first → 雙牙連擊(34636) / 雙牙亂擊(34637)
   2. [S] after Swiftskin's Coil: Twinblood first → 雙牙亂擊(34637) / 雙牙連擊(34636)
   3. [S] after Hunter's Den (Lv80): Twinfang Thresh first → 雙牙連閃(34638) / 雙牙亂閃(34639)
   4. [S] after Swiftskin's Den (Lv80) → 雙牙亂閃(34639) / 雙牙連閃(34638)

**VPR.b6：Lv82–85** Trait 528 (Lv82): Vicewinder/Vicepit grant Rattling Coil (max 2). 飛蛇之尾 (Uncoiled Fury, Lv82, 680 potency, 3.5s GCD, range 20) spends one; no follow-up oGCDs yet. Trait 529 (Lv84): Slither 3 charges; trait 675: finishers 340.
- 單體：
   1. [S] start of the 3-step cycle: Honed Reavers is up (granted by 咬創), so Reaving Fangs is the +100 version → 壹之牙【穿裂】(34607)
   2. [S] start of the cycle: Honed Steel is up (granted by 穿裂), or no Honed buff → 壹之牙【咬創】(34606)
   3. [S] step 2 and Swiftscaled is missing → 貳之牙【疾速】(34609)
   4. [S] step 2 and Hunter's Instinct is missing → 貳之牙【猛襲】(34608)
   5. [S] step 2, both buffs present: alternate → 貳之牙【猛襲】(34608) / 貳之牙【疾速】(34609)
   6. [S] step 3 after Hunter's Sting, Flanksting venom is up → 參之牙【側擊】(34610)
   7. [S] step 3 after Hunter's Sting, Flankbane venom is up → 參之牙【側裂】(34611)
   8. [S] step 3 after Swiftskin's Sting, Hindsting venom is up → 參之牙【背擊】(34612)
   9. [S] step 3 after Swiftskin's Sting, Hindsbane venom is up → 參之牙【背裂】(34613)
   10. [I] step 3 with no venom status (first cycle of a fight) → 參之牙【側擊】(34610) / 參之牙【背擊】(34612)
   11. [I] positional cannot be hit in time → 真北(7546)
   12. [S] Vicewinder has 2 charges (or the next charge returns before the next fang step) → 壹之蛇【強碎】(34620)
- 範圍技（臨界敵數 3）：
   1. [S] start of AoE cycle, Honed Reavers up (Lv35+) → 壹之大牙【穿裂】(34615)
   2. [S] start of AoE cycle → 壹之大牙【咬創】(34614)
   3. [S] AoE step 2 (Lv40 猛襲, Lv45 疾速) → 貳之大牙【疾速】(34617)
   4. [S] AoE step 2, otherwise → 貳之大牙【猛襲】(34616)
   5. [S] AoE step 3 (Lv50), Jagged Maw venom up → 參之大牙【亂擊】(34618)
- 爆發：
   1. [S] even-minute window (pre-Lv90 shape) → 壹之蛇【強碎】(34620)
- 資源：
   1. [S] after Hunter's Coil: Twinfang first → 雙牙連擊(34636) / 雙牙亂擊(34637)
   2. [S] after Swiftskin's Coil: Twinblood first → 雙牙亂擊(34637) / 雙牙連擊(34636)
   3. [S] after Hunter's Den (Lv80): Twinfang Thresh first → 雙牙連閃(34638) / 雙牙亂閃(34639)
   4. [S] after Swiftskin's Den (Lv80) → 雙牙亂閃(34639) / 雙牙連閃(34638)

**VPR.b7：Lv86–89** 蛇靈氣 (Serpent's Ire, Lv86, 120s oGCD) grants a Rattling Coil. Trait 530 (Lv88): Rattling Coil max 3 (S5 'Enhanced Viper's Rattle' at Lv88; the TC trait is 飛蛇之魂效果提高 q88).
- 單體：
   1. [S] start of the 3-step cycle: Honed Reavers is up (granted by 咬創), so Reaving Fangs is the +100 version → 壹之牙【穿裂】(34607)
   2. [S] start of the cycle: Honed Steel is up (granted by 穿裂), or no Honed buff → 壹之牙【咬創】(34606)
   3. [S] step 2 and Swiftscaled is missing → 貳之牙【疾速】(34609)
   4. [S] step 2 and Hunter's Instinct is missing → 貳之牙【猛襲】(34608)
   5. [S] step 2, both buffs present: alternate → 貳之牙【猛襲】(34608) / 貳之牙【疾速】(34609)
   6. [S] step 3 after Hunter's Sting, Flanksting venom is up → 參之牙【側擊】(34610)
   7. [S] step 3 after Hunter's Sting, Flankbane venom is up → 參之牙【側裂】(34611)
   8. [S] step 3 after Swiftskin's Sting, Hindsting venom is up → 參之牙【背擊】(34612)
   9. [S] step 3 after Swiftskin's Sting, Hindsbane venom is up → 參之牙【背裂】(34613)
   10. [I] step 3 with no venom status (first cycle of a fight) → 參之牙【側擊】(34610) / 參之牙【背擊】(34612)
   11. [I] positional cannot be hit in time → 真北(7546)
   12. [S] Vicewinder has 2 charges (or the next charge returns before the next fang step) → 壹之蛇【強碎】(34620)
- 範圍技（臨界敵數 3）：
   1. [S] start of AoE cycle, Honed Reavers up (Lv35+) → 壹之大牙【穿裂】(34615)
   2. [S] start of AoE cycle → 壹之大牙【咬創】(34614)
   3. [S] AoE step 2 (Lv40 猛襲, Lv45 疾速) → 貳之大牙【疾速】(34617)
   4. [S] AoE step 2, otherwise → 貳之大牙【猛襲】(34616)
   5. [S] AoE step 3 (Lv50), Jagged Maw venom up → 參之大牙【亂擊】(34618)
- 爆發：
   1. [S] even-minute window (pre-Lv90 shape) → 壹之蛇【強碎】(34620)
- 資源：
   1. [I] Serpent's Ire ready and in combat → 蛇靈氣(34647)
   2. [S] spend coils before Ire to avoid overcap → 飛蛇之尾(34633)

**VPR.b8：Lv90–95** Reawaken: 祖靈降臨 (Lv90, 2.2s GCD, 50 Serpent Offerings or free with Ready to Reawaken from Ire; AoE 750) -> 祖靈之牙【壹】-【肆】 (Lv90, 2.0s GCDs, 1 Anguine Tribute each). 蛇靈氣 now also grants the Ready-to-Reawaken status (trait 531). 飛蛇連尾擊/飛蛇亂尾擊 oGCDs (Lv92, trait 532).…
- 單體：
   1. [S] start of the 3-step cycle: Honed Reavers is up (granted by 咬創), so Reaving Fangs is the +100 version → 壹之牙【穿裂】(34607)
   2. [S] start of the cycle: Honed Steel is up (granted by 穿裂), or no Honed buff → 壹之牙【咬創】(34606)
   3. [S] step 2 and Swiftscaled is missing → 貳之牙【疾速】(34609)
   4. [S] step 2 and Hunter's Instinct is missing → 貳之牙【猛襲】(34608)
   5. [S] step 2, both buffs present: alternate → 貳之牙【猛襲】(34608) / 貳之牙【疾速】(34609)
   6. [S] step 3 after Hunter's Sting, Flanksting venom is up → 參之牙【側擊】(34610)
   7. [S] step 3 after Hunter's Sting, Flankbane venom is up → 參之牙【側裂】(34611)
   8. [S] step 3 after Swiftskin's Sting, Hindsting venom is up → 參之牙【背擊】(34612)
   9. [S] step 3 after Swiftskin's Sting, Hindsbane venom is up → 參之牙【背裂】(34613)
   10. [I] step 3 with no venom status (first cycle of a fight) → 參之牙【側擊】(34610) / 參之牙【背擊】(34612)
   11. [I] positional cannot be hit in time → 真北(7546)
   12. [S] Vicewinder has 2 charges (or the next charge returns before the next fang step) → 壹之蛇【強碎】(34620)
- 範圍技（臨界敵數 3）：
   1. [S] start of AoE cycle, Honed Reavers up (Lv35+) → 壹之大牙【穿裂】(34615)
   2. [S] start of AoE cycle → 壹之大牙【咬創】(34614)
   3. [S] AoE step 2 (Lv40 猛襲, Lv45 疾速) → 貳之大牙【疾速】(34617)
   4. [S] AoE step 2, otherwise → 貳之大牙【猛襲】(34616)
   5. [S] AoE step 3 (Lv50), Jagged Maw venom up → 參之大牙【亂擊】(34618)
- 爆發：
   1. [S] even-minute window, Serpent's Ire ready → 蛇靈氣(34647)
   2. [S] filler between Ire and Reawaken (two GCDs pre-96) → 壹之蛇【強碎】(34620) / 飛蛇之尾(34633)
   3. [S] end of window: spend coil → 飛蛇之尾(34633)
- 資源：
   1. [I] Serpent's Ire ready and in combat → 蛇靈氣(34647)
   2. [S] spend coils before Ire to avoid overcap → 飛蛇之尾(34633)
   3. [S] after Uncoiled Fury (Lv92 trait 532) → 飛蛇連尾擊(34644) / 飛蛇亂尾擊(34645)

**VPR.b9：Lv96–99** 祖靈大蛇牙 Ouroboros (Lv96, trait 533): 5th chain GCD, 1150 potency; Anguine Tribute max 5.
- 單體：
   1. [S] start of the 3-step cycle: Honed Reavers is up (granted by 咬創), so Reaving Fangs is the +100 version → 壹之牙【穿裂】(34607)
   2. [S] start of the cycle: Honed Steel is up (granted by 穿裂), or no Honed buff → 壹之牙【咬創】(34606)
   3. [S] step 2 and Swiftscaled is missing → 貳之牙【疾速】(34609)
   4. [S] step 2 and Hunter's Instinct is missing → 貳之牙【猛襲】(34608)
   5. [S] step 2, both buffs present: alternate → 貳之牙【猛襲】(34608) / 貳之牙【疾速】(34609)
   6. [S] step 3 after Hunter's Sting, Flanksting venom is up → 參之牙【側擊】(34610)
   7. [S] step 3 after Hunter's Sting, Flankbane venom is up → 參之牙【側裂】(34611)
   8. [S] step 3 after Swiftskin's Sting, Hindsting venom is up → 參之牙【背擊】(34612)
   9. [S] step 3 after Swiftskin's Sting, Hindsbane venom is up → 參之牙【背裂】(34613)
   10. [I] step 3 with no venom status (first cycle of a fight) → 參之牙【側擊】(34610) / 參之牙【背擊】(34612)
   11. [I] positional cannot be hit in time → 真北(7546)
   12. [S] Vicewinder has 2 charges (or the next charge returns before the next fang step) → 壹之蛇【強碎】(34620)
- 範圍技（臨界敵數 3）：
   1. [S] start of AoE cycle, Honed Reavers up (Lv35+) → 壹之大牙【穿裂】(34615)
   2. [S] start of AoE cycle → 壹之大牙【咬創】(34614)
   3. [S] AoE step 2 (Lv40 猛襲, Lv45 疾速) → 貳之大牙【疾速】(34617)
   4. [S] AoE step 2, otherwise → 貳之大牙【猛襲】(34616)
   5. [S] AoE step 3 (Lv50), Jagged Maw venom up → 參之大牙【亂擊】(34618)
- 爆發：
   1. [S] even-minute window, Serpent's Ire ready → 蛇靈氣(34647)
   2. [S] filler between Ire and Reawaken (one GCD from Lv96) → 壹之蛇【強碎】(34620) / 飛蛇之尾(34633)
   3. [S] end of window: spend coil → 飛蛇之尾(34633)
- 資源：
   1. [I] Serpent's Ire ready and in combat → 蛇靈氣(34647)
   2. [S] spend coils before Ire to avoid overcap → 飛蛇之尾(34633)
   3. [S] after Uncoiled Fury (Lv92 trait 532) → 飛蛇連尾擊(34644) / 飛蛇亂尾擊(34645)

**VPR.b10：Lv100–100** 祖靈之蛇【壹】-【肆】 (Legacy oGCDs, Lv100, trait 534) after each Generation.
- 單體：
   1. [S] start of the 3-step cycle: Honed Reavers is up (granted by 咬創), so Reaving Fangs is the +100 version → 壹之牙【穿裂】(34607)
   2. [S] start of the cycle: Honed Steel is up (granted by 穿裂), or no Honed buff → 壹之牙【咬創】(34606)
   3. [S] step 2 and Swiftscaled is missing → 貳之牙【疾速】(34609)
   4. [S] step 2 and Hunter's Instinct is missing → 貳之牙【猛襲】(34608)
   5. [S] step 2, both buffs present: alternate → 貳之牙【猛襲】(34608) / 貳之牙【疾速】(34609)
   6. [S] step 3 after Hunter's Sting, Flanksting venom is up → 參之牙【側擊】(34610)
   7. [S] step 3 after Hunter's Sting, Flankbane venom is up → 參之牙【側裂】(34611)
   8. [S] step 3 after Swiftskin's Sting, Hindsting venom is up → 參之牙【背擊】(34612)
   9. [S] step 3 after Swiftskin's Sting, Hindsbane venom is up → 參之牙【背裂】(34613)
   10. [I] step 3 with no venom status (first cycle of a fight) → 參之牙【側擊】(34610) / 參之牙【背擊】(34612)
   11. [I] positional cannot be hit in time → 真北(7546)
   12. [S] Vicewinder has 2 charges (or the next charge returns before the next fang step) → 壹之蛇【強碎】(34620)
- 範圍技（臨界敵數 3）：
   1. [S] start of AoE cycle, Honed Reavers up (Lv35+) → 壹之大牙【穿裂】(34615)
   2. [S] start of AoE cycle → 壹之大牙【咬創】(34614)
   3. [S] AoE step 2 (Lv40 猛襲, Lv45 疾速) → 貳之大牙【疾速】(34617)
   4. [S] AoE step 2, otherwise → 貳之大牙【猛襲】(34616)
   5. [S] AoE step 3 (Lv50), Jagged Maw venom up → 參之大牙【亂擊】(34618)
- 爆發：
   1. [S] even-minute window, Serpent's Ire ready → 蛇靈氣(34647)
   2. [S] filler between Ire and Reawaken (one GCD from Lv96) → 壹之蛇【強碎】(34620) / 飛蛇之尾(34633)
   3. [S] end of window: spend coil → 飛蛇之尾(34633)
- 資源：
   1. [I] Serpent's Ire ready and in combat → 蛇靈氣(34647)
   2. [S] spend coils before Ire to avoid overcap → 飛蛇之尾(34633)
   3. [S] after Uncoiled Fury (Lv92 trait 532) → 飛蛇連尾擊(34644) / 飛蛇亂尾擊(34645)
   4. [S] after First Generation (Lv100, trait 534) → 祖靈之蛇【壹】(34640)

### PCT 繪靈法師（job，11 個區間）

**PCT.b1：Lv1–14** Lv1 火焰之紅 (Fire in Red, 1.5s cast, 2.5s GCD), Lv5 勁風之綠 (Aero in Green, needs Aetherhues), Lv8 昏亂, Lv10 坦培拉塗層 and 催眠, Lv14 醒夢. Sheet StartingLevel for PCT is 80.
- 單體：
   1. [S] Aetherhues is up (after Fire in Red) → 勁風之綠(34651)
   2. [S] otherwise → 火焰之紅(34650)

**PCT.b2：Lv15–29** Lv15 水花之藍 completes the 3-spell chain Fire -> Aero -> Water (Water builds Palette Gauge from Lv60 trait 537, White Paint from Lv80 trait 538); Lv18 即刻詠唱, Lv20 速塗 (Smudge) and trait 670 (x1.1 damage), Lv25 中火焰之紅 (Fire II).
- 單體：
   1. [S] Aetherhues II is up (after Aero in Green) → 水花之藍(34652)
   2. [S] Aetherhues is up (after Fire in Red) → 勁風之綠(34651)
   3. [S] otherwise → 火焰之紅(34650)
- 範圍技（臨界敵數 4）：
   1. [S] 4 or more targets, Lv25+ → 中火焰之紅(34656)
   2. [S] exactly 3 targets: Fire II as opener of the single chain → 中火焰之紅(34656)

**PCT.b3：Lv30–49** Creature canvas: 動物彩繪/動物構想 (Lv30) with 絨球彩繪 (Pom) and 翅膀彩繪 (Wing) -> 絨球構想/翅膀構想 (Pom/Winged Muse); Moogle portrait from both -> 莫古利激流 (Mog of the Ages, Lv30). Lv35 中勁風之綠, Lv40 trait 671 (x1.3) , Lv44 沉穩詠唱, Lv45 中水花之藍.
- 單體：
   1. [S] Aetherhues II is up (after Aero in Green) → 水花之藍(34652)
   2. [S] Aetherhues is up (after Fire in Red) → 勁風之綠(34651)
   3. [S] otherwise → 火焰之紅(34650)
- 範圍技（臨界敵數 4）：
   1. [S] 4 or more targets, Lv25+ → 中火焰之紅(34656)
   2. [S] exactly 3 targets: Fire II as opener of the single chain → 中火焰之紅(34656)
   3. [I] 3+ targets, Lv35 Aero II → 中勁風之綠(34657)
   4. [I] 4+ targets, Lv45 Water II → 中水花之藍(34658)
- 資源：
   1. [S] creature canvas empty and a Muse could be consumed soon → 絨球彩繪(34664) / 翅膀彩繪(34665)
   2. [S] Pom/Wing painting exists and Living Muse has a charge → 絨球構想(34670) / 翅膀構想(34671)
   3. [S] Moogle portrait ready (Pom + Wing both rendered) → 莫古利激流(34676)

**PCT.b4：Lv50–59** Weapon canvas: 武器彩繪/武器構想 (Lv50) -> 重錘彩繪 -> 重錘構想 (Striking Muse), granting Hammer Time (重錘連擊); 重錘敲章 (Hammer Stamp, Lv50). Trait 672 (Lv54) raises Fire/Aero/Water to 310/350/390, Mog 800, Stamp 420.
- 單體：
   1. [S] Hammer Time active (Striking Muse used) → 重錘敲章(34678)
   2. [S] Aetherhues II is up (after Aero in Green) → 水花之藍(34652)
   3. [S] Aetherhues is up (after Fire in Red) → 勁風之綠(34651)
   4. [S] otherwise → 火焰之紅(34650)
- 範圍技（臨界敵數 4）：
   1. [S] 4 or more targets, Lv25+ → 中火焰之紅(34656)
   2. [S] exactly 3 targets: Fire II as opener of the single chain → 中火焰之紅(34656)
   3. [I] 3+ targets, Lv35 Aero II → 中勁風之綠(34657)
   4. [I] 4+ targets, Lv45 Water II → 中水花之藍(34658)
   5. [S] Hammer Time active in an AoE pack (Lv50-54 first) → 重錘敲章(34678)
- 資源：
   1. [S] creature canvas empty and a Muse could be consumed soon → 絨球彩繪(34664) / 翅膀彩繪(34665)
   2. [S] Pom/Wing painting exists and Living Muse has a charge → 絨球構想(34670) / 翅膀構想(34671)
   3. [S] Moogle portrait ready (Pom + Wing both rendered) → 莫古利激流(34676)
   4. [S] weapon canvas empty and not moving → 武器彩繪(34690)

**PCT.b5：Lv60–69** Subtractive Palette (Lv60, 50 gauge, 3 stacks) turns the basic chain into 暴雪之藍青/巨岩之純黃/雷電之品紅 (2.3s cast, 3.3s GCD) and the AoE II versions; trait 537 (Lv60) makes Water in Blue build Palette Gauge.
- 單體：
   1. [S] Hammer Time active (Striking Muse used) → 重錘敲章(34678)
   2. [S] Subtractive Palette active, Aetherhues II up → 雷電之品紅(34655)
   3. [S] Subtractive Palette active, Aetherhues up → 巨岩之純黃(34654)
   4. [S] Subtractive Palette active, start of chain → 暴雪之藍青(34653)
   5. [S] Aetherhues II is up (after Aero in Green) → 水花之藍(34652)
   6. [S] Aetherhues is up (after Fire in Red) → 勁風之綠(34651)
   7. [S] otherwise → 火焰之紅(34650)
- 範圍技（臨界敵數 3）：
   1. [S] 4 or more targets, Lv25+ → 中火焰之紅(34656)
   2. [S] exactly 3 targets: Fire II as opener of the single chain → 中火焰之紅(34656)
   3. [I] 3+ targets, Lv35 Aero II → 中勁風之綠(34657)
   4. [I] 4+ targets, Lv45 Water II → 中水花之藍(34658)
   5. [S] Hammer Time active in an AoE pack (Lv50-54 first) → 重錘敲章(34678)
- 資源：
   1. [S] creature canvas empty and a Muse could be consumed soon → 絨球彩繪(34664) / 翅膀彩繪(34665)
   2. [S] Pom/Wing painting exists and Living Muse has a charge → 絨球構想(34670) / 翅膀構想(34671)
   3. [S] Moogle portrait ready (Pom + Wing both rendered) → 莫古利激流(34676)
   4. [S] weapon canvas empty and not moving → 武器彩繪(34690)

**PCT.b6：Lv70–79** Landscape canvas: 風景彩繪/風景構想 (Lv70) -> 星空彩繪/星空構想 (Starry Muse, 120s): party damage up 20s. Trait 676 (Lv74) raises Fire/Aero/Water to 380/420/460, Blizzard/Stone/Thunder to 680/720/760.
- 單體：
   1. [S] Hammer Time active (Striking Muse used) → 重錘敲章(34678)
   2. [S] Subtractive Palette active, Aetherhues II up → 雷電之品紅(34655)
   3. [S] Subtractive Palette active, Aetherhues up → 巨岩之純黃(34654)
   4. [S] Subtractive Palette active, start of chain → 暴雪之藍青(34653)
   5. [S] Aetherhues II is up (after Aero in Green) → 水花之藍(34652)
   6. [S] Aetherhues is up (after Fire in Red) → 勁風之綠(34651)
   7. [S] otherwise → 火焰之紅(34650)
- 範圍技（臨界敵數 3）：
   1. [S] 4 or more targets, Lv25+ → 中火焰之紅(34656)
   2. [S] exactly 3 targets: Fire II as opener of the single chain → 中火焰之紅(34656)
   3. [I] 3+ targets, Lv35 Aero II → 中勁風之綠(34657)
   4. [I] 4+ targets, Lv45 Water II → 中水花之藍(34658)
   5. [S] Hammer Time active in an AoE pack (Lv50-54 first) → 重錘敲章(34678)
- 爆發：
   1. [S] before each 2-minute window → 重錘構想(34674) / 星空構想(34675)
- 資源：
   1. [S] creature canvas empty and a Muse could be consumed soon → 絨球彩繪(34664) / 翅膀彩繪(34665)
   2. [S] Pom/Wing painting exists and Living Muse has a charge → 絨球構想(34670) / 翅膀構想(34671)
   3. [S] Moogle portrait ready (Pom + Wing both rendered) → 莫古利激流(34676)
   4. [S] weapon canvas empty and not moving → 武器彩繪(34690)

**PCT.b7：Lv80–89** 神聖之白 (Holy in White, Lv80, instant, spends White Paint); trait 538 (Lv80) gives White Paint from Water/Thunder; trait 546 (Lv82) 5 stacks of 繪靈幻景 (Hyperphantasia) after Starry Muse; trait 539 (Lv84) Smudge speed; trait 540 (Lv86) Hammer Stamp -> 重錘掠刷 -> 重錘拋光 …
- 單體：
   1. [S] moving, or White Paint would overcap → 神聖之白(34662)
   2. [I] White Paint at 5 (cap) → 神聖之白(34662)
   3. [S] Hammer Time active (Striking Muse used) → 重錘敲章(34678)
   4. [S] Subtractive Palette active, Aetherhues II up → 雷電之品紅(34655)
   5. [S] Subtractive Palette active, Aetherhues up → 巨岩之純黃(34654)
   6. [S] Subtractive Palette active, start of chain → 暴雪之藍青(34653)
   7. [S] Aetherhues II is up (after Aero in Green) → 水花之藍(34652)
   8. [S] Aetherhues is up (after Fire in Red) → 勁風之綠(34651)
   9. [S] otherwise → 火焰之紅(34650)
   10. [S] Hammer Time: Brush after Stamp (Lv86) → 重錘掠刷(34679)
   11. [S] Hammer Time: Polishing Hammer (Lv86) → 重錘拋光(34680)
- 範圍技（臨界敵數 3）：
   1. [S] 2+ targets with White Paint → 神聖之白(34662)
   2. [S] 4 or more targets, Lv25+ → 中火焰之紅(34656)
   3. [S] exactly 3 targets: Fire II as opener of the single chain → 中火焰之紅(34656)
   4. [I] 3+ targets, Lv35 Aero II → 中勁風之綠(34657)
   5. [I] 4+ targets, Lv45 Water II → 中水花之藍(34658)
- 爆發：
   1. [S] before each 2-minute window → 重錘構想(34674) / 星空構想(34675)
   2. [S] inside Starry Muse window: spend Hyperphantasia on aetherhue casts → 火焰之紅(34650) / 勁風之綠(34651) / 水花之藍(34652)
- 資源：
   1. [S] creature canvas empty and a Muse could be consumed soon → 絨球彩繪(34664) / 翅膀彩繪(34665)
   2. [S] Pom/Wing painting exists and Living Muse has a charge → 絨球構想(34670) / 翅膀構想(34671)
   3. [S] Moogle portrait ready (Pom + Wing both rendered) → 莫古利激流(34676)
   4. [S] weapon canvas empty and not moving → 武器彩繪(34690)

**PCT.b8：Lv90–91** 隕星之黑 (Comet in Black, Lv90): Subtractive Palette (trait 542) converts 1 White Paint to Black Paint (色調反轉); Comet spends it.
- 單體：
   1. [S] Black Paint held and Inverted Colors active → 隕星之黑(34663)
   2. [S] moving, or White Paint would overcap → 神聖之白(34662)
   3. [I] White Paint at 5 (cap) → 神聖之白(34662)
   4. [S] Hammer Time active (Striking Muse used) → 重錘敲章(34678)
   5. [S] Subtractive Palette active, Aetherhues II up → 雷電之品紅(34655)
   6. [S] Subtractive Palette active, Aetherhues up → 巨岩之純黃(34654)
   7. [S] Subtractive Palette active, start of chain → 暴雪之藍青(34653)
   8. [S] Aetherhues II is up (after Aero in Green) → 水花之藍(34652)
   9. [S] Aetherhues is up (after Fire in Red) → 勁風之綠(34651)
   10. [S] otherwise → 火焰之紅(34650)
   11. [S] Hammer Time: Brush after Stamp (Lv86) → 重錘掠刷(34679)
   12. [S] Hammer Time: Polishing Hammer (Lv86) → 重錘拋光(34680)
- 範圍技（臨界敵數 3）：
   1. [S] Black Paint held, Muses already used → 隕星之黑(34663)
   2. [S] 2+ targets with White Paint → 神聖之白(34662)
   3. [S] 4 or more targets, Lv25+ → 中火焰之紅(34656)
   4. [S] exactly 3 targets: Fire II as opener of the single chain → 中火焰之紅(34656)
   5. [I] 3+ targets, Lv35 Aero II → 中勁風之綠(34657)
- 爆發：
   1. [S] before each 2-minute window → 重錘構想(34674) / 星空構想(34675)
   2. [S] inside Starry Muse window: spend Hyperphantasia on aetherhue casts → 火焰之紅(34650) / 勁風之綠(34651) / 水花之藍(34652)
- 資源：
   1. [S] creature canvas empty and a Muse could be consumed soon → 絨球彩繪(34664) / 翅膀彩繪(34665)
   2. [S] Pom/Wing painting exists and Living Muse has a charge → 絨球構想(34670) / 翅膀構想(34671)
   3. [S] Moogle portrait ready (Pom + Wing both rendered) → 莫古利激流(34676)
   4. [S] weapon canvas empty and not moving → 武器彩繪(34690)

**PCT.b9：Lv92–95** 彩虹點滴 (Rainbow Drip, Lv92): 1000 potency, 4.0s cast/6.0s recast, instant when 彩虹點滴效果提高 is up (trait 543); spends no resource and adds White Paint. Trait 678 (Lv94): Fire/Aero/Water 490/530/570, Blizzard/Stone/Thunder 860/900/940, Holy 570.
- 單體：
   1. [S] Rainbow Bright (Rainbow Drip Enhanced) is up → 彩虹點滴(34688)
   2. [S] pre-pull / before downtime or boss death (hardcast pre-pull ~4s; Swiftcast otherwise) → 彩虹點滴(34688)
   3. [S] Black Paint held and Inverted Colors active → 隕星之黑(34663)
   4. [S] moving, or White Paint would overcap → 神聖之白(34662)
   5. [I] White Paint at 5 (cap) → 神聖之白(34662)
   6. [S] Hammer Time active (Striking Muse used) → 重錘敲章(34678)
   7. [S] Subtractive Palette active, Aetherhues II up → 雷電之品紅(34655)
   8. [S] Subtractive Palette active, Aetherhues up → 巨岩之純黃(34654)
   9. [S] Subtractive Palette active, start of chain → 暴雪之藍青(34653)
   10. [S] Aetherhues II is up (after Aero in Green) → 水花之藍(34652)
   11. [S] Aetherhues is up (after Fire in Red) → 勁風之綠(34651)
   12. [S] otherwise → 火焰之紅(34650)
- 範圍技（臨界敵數 3）：
   1. [S] Subtractive ready: Comet beats Holy (Lv94+) → 隕星之黑(34663)
   2. [S] Black Paint held, Muses already used → 隕星之黑(34663)
   3. [S] 2+ targets with White Paint → 神聖之白(34662)
   4. [S] 4 or more targets, Lv25+ → 中火焰之紅(34656)
   5. [S] exactly 3 targets: Fire II as opener of the single chain → 中火焰之紅(34656)
- 爆發：
   1. [S] before each 2-minute window → 重錘構想(34674) / 星空構想(34675)
   2. [S] inside Starry Muse window: spend Hyperphantasia on aetherhue casts → 火焰之紅(34650) / 勁風之綠(34651) / 水花之藍(34652)
- 資源：
   1. [S] creature canvas empty and a Muse could be consumed soon → 絨球彩繪(34664) / 翅膀彩繪(34665)
   2. [S] Pom/Wing painting exists and Living Muse has a charge → 絨球構想(34670) / 翅膀構想(34671)
   3. [S] Moogle portrait ready (Pom + Wing both rendered) → 莫古利激流(34676)
   4. [S] weapon canvas empty and not moving → 武器彩繪(34690)

**PCT.b10：Lv96–99** Creature canvas gains 獸爪彩繪 (Claw) and 尖牙彩繪 (Maw) -> 獸爪構想/尖牙構想; 馬蒂恩懲罰 (Retribution of the Madeen, Lv96); Living Muse charges 2 -> 3 (trait 545).
- 單體：
   1. [S] Rainbow Bright (Rainbow Drip Enhanced) is up → 彩虹點滴(34688)
   2. [S] pre-pull / before downtime or boss death (hardcast pre-pull ~4s; Swiftcast otherwise) → 彩虹點滴(34688)
   3. [S] Black Paint held and Inverted Colors active → 隕星之黑(34663)
   4. [S] moving, or White Paint would overcap → 神聖之白(34662)
   5. [I] White Paint at 5 (cap) → 神聖之白(34662)
   6. [S] Hammer Time active (Striking Muse used) → 重錘敲章(34678)
   7. [S] Subtractive Palette active, Aetherhues II up → 雷電之品紅(34655)
   8. [S] Subtractive Palette active, Aetherhues up → 巨岩之純黃(34654)
   9. [S] Subtractive Palette active, start of chain → 暴雪之藍青(34653)
   10. [S] Aetherhues II is up (after Aero in Green) → 水花之藍(34652)
   11. [S] Aetherhues is up (after Fire in Red) → 勁風之綠(34651)
   12. [S] otherwise → 火焰之紅(34650)
- 範圍技（臨界敵數 3）：
   1. [S] Subtractive ready: Comet beats Holy (Lv94+) → 隕星之黑(34663)
   2. [S] Black Paint held, Muses already used → 隕星之黑(34663)
   3. [S] 2+ targets with White Paint → 神聖之白(34662)
   4. [S] 4 or more targets, Lv25+ → 中火焰之紅(34656)
   5. [S] exactly 3 targets: Fire II as opener of the single chain → 中火焰之紅(34656)
- 爆發：
   1. [S] before each 2-minute window → 重錘構想(34674) / 星空構想(34675)
   2. [S] inside Starry Muse window: spend Hyperphantasia on aetherhue casts → 火焰之紅(34650) / 勁風之綠(34651) / 水花之藍(34652)
- 資源：
   1. [S] creature canvas empty and a Muse could be consumed soon → 絨球彩繪(34664) / 翅膀彩繪(34665)
   2. [S] Pom/Wing painting exists and Living Muse has a charge → 絨球構想(34670) / 翅膀構想(34671)
   3. [S] Moogle portrait ready (Pom + Wing both rendered) → 莫古利激流(34676)
   4. [S] weapon canvas empty and not moving → 武器彩繪(34690)

**PCT.b11：Lv100–100** 天星棱光 (Star Prism, Lv100): Starry Muse grants 天星棱光預備 for 20s (trait 544); instant 1100 potency AoE with a 400 party heal.
- 單體：
   1. [S] Starstruck from Starry Muse (天星棱光預備) is up → 天星棱光(34681)
   2. [S] Rainbow Bright (Rainbow Drip Enhanced) is up → 彩虹點滴(34688)
   3. [S] pre-pull / before downtime or boss death (hardcast pre-pull ~4s; Swiftcast otherwise) → 彩虹點滴(34688)
   4. [S] Black Paint held and Inverted Colors active → 隕星之黑(34663)
   5. [S] moving, or White Paint would overcap → 神聖之白(34662)
   6. [I] White Paint at 5 (cap) → 神聖之白(34662)
   7. [S] Hammer Time active (Striking Muse used) → 重錘敲章(34678)
   8. [S] Subtractive Palette active, Aetherhues II up → 雷電之品紅(34655)
   9. [S] Subtractive Palette active, Aetherhues up → 巨岩之純黃(34654)
   10. [S] Subtractive Palette active, start of chain → 暴雪之藍青(34653)
   11. [S] Aetherhues II is up (after Aero in Green) → 水花之藍(34652)
   12. [S] Aetherhues is up (after Fire in Red) → 勁風之綠(34651)
- 範圍技（臨界敵數 3）：
   1. [S] Star Prism available with 2+ targets or any party damage → 天星棱光(34681)
   2. [S] Subtractive ready: Comet beats Holy (Lv94+) → 隕星之黑(34663)
   3. [S] Black Paint held, Muses already used → 隕星之黑(34663)
   4. [S] 2+ targets with White Paint → 神聖之白(34662)
   5. [S] 4 or more targets, Lv25+ → 中火焰之紅(34656)
- 爆發：
   1. [S] before each 2-minute window → 重錘構想(34674) / 星空構想(34675)
   2. [S] inside Starry Muse window: spend Hyperphantasia on aetherhue casts → 火焰之紅(34650) / 勁風之綠(34651) / 水花之藍(34652)
- 資源：
   1. [S] creature canvas empty and a Muse could be consumed soon → 絨球彩繪(34664) / 翅膀彩繪(34665)
   2. [S] Pom/Wing painting exists and Living Muse has a charge → 絨球構想(34670) / 翅膀構想(34671)
   3. [S] Moogle portrait ready (Pom + Wing both rendered) → 莫古利激流(34676)
   4. [S] weapon canvas empty and not moving → 武器彩繪(34690)

### BLU 青魔道士（job，6 個區間）

**BLU.b1：Lv1–9** Start of job (sheet StartingLevel 1, cap 80). Trait 219 學習. No level-gated spells; the active set is built from learned spells. Spells are learned from monsters (not by level, S2/S3); sheet lists all 125 spells as level 1 with UnlockLink gates. Trait multipli…
- 單體：
   1. [I] high-potency cooldown spells, in descending potency per cast (use on cooldown) → 終有一死(34582) / 月下彼岸花(23290) / 魚叉三段(23264) / 斷罪飛翔(34576)
   2. [I] filler GCD → 音爆(18308) / 水槍(11385)
- 維持：
   1. [I] target lacks the long DoT → 必滅之炎(34579)
- 爆發：
   1. [I] open the damage window: Off-guard / Peculiar Light on the target → 破防(11411) / 驚奇光(11421)
   2. [I] window start: Moon Flute → 月之笛(11415)
   3. [I] next spell is a big hit: buff it first → 怒髮衝冠(11393) / 口笛(18309)
   4. [I] last action of the fight: Final Sting → 最終刺針(11407)
- 資源：
   1. [I] start of fight: choose Aetherial Mimicry from the party's DPS/healer/tank → 乙太複製(18322)
   2. [I] MP low → 魔法錘(18305) / 糖果手杖(34578)

**BLU.b2：Lv10–19** Lv10 trait x1.1, 催眠 (Sleep, 25880) Lv10, 昏亂 (Addle) Lv8, 醒夢 Lv14, 即刻詠唱 Lv18. Spell-set shape unchanged.
- 單體：
   1. [I] high-potency cooldown spells, in descending potency per cast (use on cooldown) → 終有一死(34582) / 月下彼岸花(23290) / 魚叉三段(23264) / 斷罪飛翔(34576)
   2. [I] filler GCD → 音爆(18308) / 水槍(11385)
- 維持：
   1. [I] target lacks the long DoT → 必滅之炎(34579)
- 爆發：
   1. [I] open the damage window: Off-guard / Peculiar Light on the target → 破防(11411) / 驚奇光(11421)
   2. [I] window start: Moon Flute → 月之笛(11415)
   3. [I] next spell is a big hit: buff it first → 怒髮衝冠(11393) / 口笛(18309)
   4. [I] last action of the fight: Final Sting → 最終刺針(11407)
- 資源：
   1. [I] start of fight: choose Aetherial Mimicry from the party's DPS/healer/tank → 乙太複製(18322)
   2. [I] MP low → 魔法錘(18305) / 糖果手杖(34578)

**BLU.b3：Lv20–29** Lv20 trait x1.2.
- 單體：
   1. [I] high-potency cooldown spells, in descending potency per cast (use on cooldown) → 終有一死(34582) / 月下彼岸花(23290) / 魚叉三段(23264) / 斷罪飛翔(34576)
   2. [I] filler GCD → 音爆(18308) / 水槍(11385)
- 維持：
   1. [I] target lacks the long DoT → 必滅之炎(34579)
- 爆發：
   1. [I] open the damage window: Off-guard / Peculiar Light on the target → 破防(11411) / 驚奇光(11421)
   2. [I] window start: Moon Flute → 月之笛(11415)
   3. [I] next spell is a big hit: buff it first → 怒髮衝冠(11393) / 口笛(18309)
   4. [I] last action of the fight: Final Sting → 最終刺針(11407)
- 資源：
   1. [I] start of fight: choose Aetherial Mimicry from the party's DPS/healer/tank → 乙太複製(18322)
   2. [I] MP low → 魔法錘(18305) / 糖果手杖(34578)

**BLU.b4：Lv30–39** Lv30 trait x1.3.
- 單體：
   1. [I] high-potency cooldown spells, in descending potency per cast (use on cooldown) → 終有一死(34582) / 月下彼岸花(23290) / 魚叉三段(23264) / 斷罪飛翔(34576)
   2. [I] filler GCD → 音爆(18308) / 水槍(11385)
- 維持：
   1. [I] target lacks the long DoT → 必滅之炎(34579)
- 爆發：
   1. [I] open the damage window: Off-guard / Peculiar Light on the target → 破防(11411) / 驚奇光(11421)
   2. [I] window start: Moon Flute → 月之笛(11415)
   3. [I] next spell is a big hit: buff it first → 怒髮衝冠(11393) / 口笛(18309)
   4. [I] last action of the fight: Final Sting → 最終刺針(11407)
- 資源：
   1. [I] start of fight: choose Aetherial Mimicry from the party's DPS/healer/tank → 乙太複製(18322)
   2. [I] MP low → 魔法錘(18305) / 糖果手杖(34578)

**BLU.b5：Lv40–49** Lv40 trait x1.4; Lv44 沉穩詠唱 (Surecast).
- 單體：
   1. [I] high-potency cooldown spells, in descending potency per cast (use on cooldown) → 終有一死(34582) / 月下彼岸花(23290) / 魚叉三段(23264) / 斷罪飛翔(34576)
   2. [I] filler GCD → 音爆(18308) / 水槍(11385)
- 維持：
   1. [I] target lacks the long DoT → 必滅之炎(34579)
- 爆發：
   1. [I] open the damage window: Off-guard / Peculiar Light on the target → 破防(11411) / 驚奇光(11421)
   2. [I] window start: Moon Flute → 月之笛(11415)
   3. [I] next spell is a big hit: buff it first → 怒髮衝冠(11393) / 口笛(18309)
   4. [I] last action of the fight: Final Sting → 最終刺針(11407)
- 資源：
   1. [I] start of fight: choose Aetherial Mimicry from the party's DPS/healer/tank → 乙太複製(18322)
   2. [I] MP low → 魔法錘(18305) / 糖果手杖(34578)

**BLU.b6：Lv50–80** Lv50 trait x1.5; Masked Carnivale entry at Lv50 (S2). Level cap 80 (S2, S3), so this bracket runs to the cap.
- 單體：
   1. [I] high-potency cooldown spells, in descending potency per cast (use on cooldown) → 終有一死(34582) / 月下彼岸花(23290) / 魚叉三段(23264) / 斷罪飛翔(34576)
   2. [I] filler GCD → 音爆(18308) / 水槍(11385)
- 維持：
   1. [I] target lacks the long DoT → 必滅之炎(34579)
- 爆發：
   1. [I] open the damage window: Off-guard / Peculiar Light on the target → 破防(11411) / 驚奇光(11421)
   2. [I] window start: Moon Flute → 月之笛(11415)
   3. [I] next spell is a big hit: buff it first → 怒髮衝冠(11393) / 口笛(18309)
   4. [I] last action of the fight: Final Sting → 最終刺針(11407)
- 資源：
   1. [I] start of fight: choose Aetherial Mimicry from the party's DPS/healer/tank → 乙太複製(18322)
   2. [I] MP low → 魔法錘(18305) / 糖果手杖(34578)

