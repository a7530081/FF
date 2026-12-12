# 製作與採集：照原版的整合設計（支線 adapt-crafting-gathering）

日期 2026-12-12。範圍：伺服器端規則。畫面與操作由原版用戶端自己的製作筆記、製作視窗、採集視窗負責。
本文只是設計與工程檢查。沒有在用戶端或伺服器跑過任何東西，所以對用戶端行為一律不下結論。
標記：**MEASURED**（讀過本機 TC 表格列、檔案行或解碼後的任務 Lua）、**INFERRED**（推論）、**OPEN**（未知）、**改編**（刻意和原版不同，會寫出被取代的原版行為）。

## 0. 先講決定

1. **照原版**（擁有者 2026-12-12 的決定）：
   - 製作與採集都走用戶端原本的介面。伺服器只負責驗證和結算每一步。
   - 不做自動完成，也不做「一鍵製作」或「一鍵採集」。
   - 規則只有一套，放在 .NET。Python 前端只負責封包。
2. **數值不自己編**：
   - 本機表格能定下來的數值，規則直接用。
   - 表格定不下來的數值，一律經由 `IDohValues` 提供者取得。預設提供者 `OpenValues` 對每個這種數值都回 null，規則就以 `value-open:<名稱>` 拒絕這一步，狀態不變。
   - 所以開關打開後，製作的每一步和採集的每一次嘗試都會被拒絕，直到第 4 節的公式查證完成並填進提供者。這是刻意的。
3. **第一階段的目標**：讓 11 個生產／採集職業 Lv1–10 的職業任務都能照原版完成。每個職業 5 條，共 55 條：
   - 公會加入 1 條、介紹對話 1 條、交付物品 3 條（Lv1、5、10）。
   - 交付物品的 33 條要四樣東西：職業模型、製作或採集的結算、交付背包物品的能力，以及取得素材的路徑（商店、採集、製作）。
   - 第 7 節列出缺的部分。
4. **解除第二波的暫緩**（WAVE2-SUMMARY.md 第 0 節第 3 點）：WVR、MIN、FSH 的 6 條任務現在可以照原版模型登記。
   - 這 6 條是 65725、66070、65728、66133、66670、66643。
   - 理由（MEASURED，data/story/quests/quests/<id>.json 的 requirements）：6 條的接受條件都是 `所有職業`，沒有物品要求，也不需要製作或採集。stage1.json 的 `kind` 是 guild-join 或 talk，測試 `test_six_wave2_quests_need_no_item_or_craft` 有檢查。
   - 登記前要做兩件事，見 HOOKS.md A1、A2：
     - 在 `ClassJobIds` 補上 8–18；
     - 在 `CategoryJobs` 補上 11 個職業類別名。
   - 補上類別名以後，後面的交付任務只有該職業能接，不會像現在一樣任何戰鬥職業都能接。
   - 介紹對話任務的 questParams 帶有 `CLASSJOB`，值就是該職業（66070 → 13、66133 → 16、66643 → 18，MEASURED）。職業「解鎖」要等第一階段的職業模型（A3）。在那之前，完成這 3 條只會照表發獎勵（gil、經驗、工具），不會讓角色變成該職業。這不會傷害什麼，只是暫時沒用。
   - 其餘 CRP、BSM、ARM、GSM、LTW、ALC、CUL、BTN 的公會加入與介紹任務，結構相同，可以用同樣方式登記。它們的定義在各 doh-* 支線裡；本支線不重做定義。
5. **改編項目**：只有 4 項，都是因為原版數值未知而暫時採用的保守做法（第 3.4 節）。每項都有編號，查證後就移除。

## 1. 合併了哪些支線

| 來源 | 採用 | 不採用／修正 |
|---|---|---|
| sys-crafting（Codex 製作規則包，3 個範例配方） | 驗證順序（職業、等級、素材、背包空間）、預設關閉的做法 | `CompleteNormal` 一步完成（違反「照原版」）、只有 3 筆範例、沒有 HQ、只扣 NQ |
| wire-crafting（主機與前端進入點） | `craft-op` 的主機入口與 835 送物品的路徑。本支線的規則就是它「part B」缺的規則 | 無 |
| sys-gathering（Codex 採集規則包，3 個點） | 點的驗證（領地、類型、特殊點拒絕） | 只有 3 個點；toolType 誤用 DohDolJobIndex（doh-WVR 第 4 點、doh-FSH FSH-3）；沒有等級與職業 |
| wire-gathering（766 → 採集視窗的前端） | 主機與前端進入點，以及 766／710／177 的流程 | 數值來源（RemainingSource、YieldSource）由本支線的提供者介面接手 |
| doh-CRP…CUL、doh-MIN、BTN、FSH | 任務清單、交付物品與數量、阻擋原因 | 每條各自寫的 sheet 讀取器：本支線改用一支 build_stage1.py 一次產出 11 個職業 |
| c5-sys-fishing | 釣場資料 | 釣魚的規則和封包仍然 OPEN，本支線不碰（第 6 節） |

數量互相印證（MEASURED）：stage1.json 從 Lua 讀出的數量，和各 doh 支線記錄的一致：
- 66135 銅礦 ×10
- 66125 草布 ×12
- 66123 草布馬褲 ×3
- 66644 羅敏薩鯷魚 ×5、66645 海港鯡 ×3、66646 公主鱒 ×1

## 2. 職業模型（解除暫緩的核心）

- **職業編號**（MEASURED，ClassJob 表）：
  - 生產職業（ClassJobCategory 33）：木工師 8、鍛造師 9、甲冑師 10、金工師 11、皮革師 12、裁縫師 13、鍊金術師 14、烹調師 15。
  - 採集職業（ClassJobCategory 32）：採掘師 16、園藝師 17、漁師 18。
- **製作類型**（MEASURED）：生產職業的 `DohDolJobIndex` 0–7 剛好對應 CraftType 0–7（木工…烹調）。
  - 採集職業的同一欄是 0–2，和生產職業重疊，所以**不可以**拿它當採集類型。
  - 採集類型改用 GatheringPointBase.GatheringType（0 採掘、1 碎石、2 採伐、3 割草）。
  - 職業對應是 MIN → {0,1}、BTN → {2,3}。這是從名稱推論的（INFERRED），沒有任何表把 GatheringType 連到 ClassJob。
- **職業類別名**（MEASURED，ClassJobCategory 9–19 各只含一個職業）：
  - 木工師、鍛造師、甲冑師、金工師、皮革師、裁縫師、鍊金術師、烹調師、採掘師、園藝師、漁師。
  - 漁師另有 155，名稱也是「漁師」。
- **等級與經驗**：
  - 升級所需經驗：ParamGrow.ExpToNext（Lv1 300、Lv5 1440、Lv10 5900，MEASURED），所有職業共用。
  - 生產／採集職業的等級要另外存在 Career 裡。設計上建議和戰鬥職業的 progression track 分開，因為 catalog.Jobs 只有戰鬥職業（RunService.Quests.cs:257 的公會解鎖會因此略過）。
- **轉職**：原版是裝備該職業的主手工具後轉職，例如 66070 的獎勵 風化縫針 2442。
  - 本專案的戰鬥職業用 WeaponClassChangeTarget。生產／採集工具要補上同樣的對應。
  - 用戶端換裝時送什麼、伺服器要回什麼：OPEN（WAVE2 第 3 節第 2 點）。

## 3. 製作（stage 1）

### 3.1 開始製作（Start）：表格完全決定

- 配方存在。
- 職業的 CraftType 等於 Recipe.CraftType。
- 等級不低於 RecipeLevelTable.ClassJobLevel。
- 素材與水晶足夠。數量取 Recipe.AmountIngredient；水晶也是素材列的一部分（例如 464 草線：莫柯草 ×2、雷之碎晶 ×1）。
- 成品放得下。
- Recipe 有 SecretRecipeBook、Quest、Required* 等限制的，先拒絕為 `gate-unverified`。第一階段的 26 個配方沒有這種限制（MEASURED）。

### 3.2 視窗上限值：INFERRED

- 最大作業進度 = Difficulty × DifficultyFactor / 100
- 最大品質 = Quality × QualityFactor / 100
- 最大耐久 = Durability × DurabilityFactor / 100
- 例：464 草線是 9 / 80 / 40。
- 欄位名稱來自 R10 社群 schema。乘法結構是推論的。要用實機視窗上顯示的數字確認一次。

### 3.3 每一步（Step）

| 項目 | 狀態 | 來源 |
|---|---|---|
| 能用的技能與等級 | MEASURED | CraftAction 表（Lv≤10）：製作 Lv1 CP0、加工 Lv5 CP18、精修 Lv7 CP88、倉促 Lv9 CP0、高速製作 Lv9 CP0；每個職業一列，例如 WVR 製作 = 100060 |
| CP 消耗 | MEASURED | CraftAction.Cost |
| 成功率 | MEASURED（說明文字） | 製作 100%、加工 100%、倉促 60%、高速製作 50% |
| 效率 | 部分 MEASURED | 加工 100、倉促 100 在說明文字裡。製作、高速製作的效率是文字巨集（會隨等級特性變化），本機解碼器沒有展開 → OPEN |
| 耐久回復 | MEASURED | 精修「恢復30點耐久」 |
| 耐久消耗 | OPEN | Lv≤10 的說明文字沒有寫數字 |
| 一步的基本進度／品質 | OPEN | 需要 製作精度、加工精度 對 ProgressDivider、QualityDivider、ProgressModifier、QualityModifier 的公式。這 4 欄的值 MEASURED（50 / 30 / 100 / 100），公式本機沒有 |
| 成品 | MEASURED | Recipe.ItemResult × AmountResult，例如草線 ×2 |
| HQ 機率 | OPEN | 品質比例 → HQ% 的對照表，本機沒有 |
| 經驗 | OPEN | Recipe.ExpRewarded 只是旗標 |
| 失敗／中止扣素材 | OPEN | 原版失敗會損失部分素材（LogMessage 1160「製作失敗了……」MEASURED）；損失量本機沒有 |
| 屬性來源（製作精度、加工精度、CP） | OPEN | 生產裝備的 BaseParam 加總與各等級基礎值，本專案尚未建模 |

結構推論（INFERRED）：一步的增加量 = 基本值 × 效率 / 100，取整數；進度與品質都不超過上限；進度滿了就完成，耐久歸零就失敗。

### 3.4 改編（暫時、保守，查證後移除）

| 編號 | 改編內容 | 被取代的原版行為 | 依據 |
|---|---|---|---|
| IC-DOH-COND-1 | 製作狀態固定為「通常」 | 原版會隨機出現其他狀態（高品質、最高品質、低品質等）。這些配方的 RecipeLevelTable.ConditionsFlag = 15（MEASURED），各位元的意義是 INFERRED | 出現機率本機沒有 |
| IC-DOH-LOSS-1 | 失敗或中止時，提供者沒給損失量，就不扣素材，並在結果附註 | 原版會損失部分素材 | 損失量 OPEN |
| IC-DOH-HQ-1 | 提供者沒給 HQ 表時，成品一律 NQ | 原版依品質有 HQ 機率 | HQ 表 OPEN |
| IC-DOH-LEVEL-1 | 等級低於配方等級就不能開始 | 原版是否允許做高於自身等級的配方：OPEN | 和 65793（Lv10 任務要 Lv11 配方 926 渡渡鳥烤肉）直接相關，見第 7 節 |

另外有兩個實作選擇：
- 素材在開始時只檢查，完成時才扣。原版在開始時就鎖定素材；兩者的差別只在中途斷線。
- 第一階段只用 NQ 素材。HQ 素材對初期品質的影響是 OPEN。

## 4. 採集（stage 1）

- **點**（MEASURED）：
  - GatheringPoint 的 TerritoryType > 1 才算擺放在地圖上的點。0 和 1 是範本列。
  - 每個點有 GatheringPointBase（類型、等級、Item[0..7]）。Item[k] 指向 GatheringItem 列，GatheringItem 再指向 Item。
  - 第一階段資料有 379 個擺放點。例如 30409：territory 141 無刺盆地，採掘，base 153，Lv5，slot 0 = 銅礦。
- **座標**：ExportedGatheringPoint 以 GatheringPointBase id 為鍵（列 id 10–1295 MEASURED）。base 153 的 X/Y/半徑和類型 0 跟 base 一致，但欄位意義仍是 INFERRED。
  - 用戶端是自己擺放節點，還是要伺服器送 ObjectSpawn kind 6：OPEN（event-packets U1、wire-gathering O7）。
- **規則**：
  - 開啟時檢查：職業能用此類型、領地一致、只接受一般點（Type 1 且沒有 GatheringSubCategory）。
  - 列出非隱藏的道具。Lv≤10 沒有能顯示隱藏道具的技能，資料裡也沒有隱藏道具。
  - 每次嘗試：依機率判定，命中就給道具；次數用完節點就關閉。
- **GP 技能**（MEASURED，Action 與 ActionTransient）：
  - 敏銳視野 Lv4 GP50 +5%、II Lv5 GP100 +15%、III Lv10 GP250 +50%；園藝師的環境探知相同。
  - 說明文字寫「僅對獲得率高於1%的道具有效」，規則照做。
  - 多個加成用加總，是 INFERRED。
- **OPEN**：
  - 節點耐久（嘗試次數）。GatheringPoint.Count 一般點是 4，可能就是次數，但只是 INFERRED，規則不直接用。
  - 基本獲得率（要 獲得力 對 GatheringItemLevel 的公式）。
  - 每次的數量（基本 1 是 INFERRED）。
  - 採集經驗。GatheringExp 表有值（1:60、5:128、10:323），但列的意義是 INFERRED（可能以道具等級為索引）。
  - 等級限制：Lv1 的 66135 要在 base 等級 5 的點採銅礦，原版低等級能不能採：OPEN。
  - 重生時間。
  - 加成點（GatheringPointBonus）的效果。

## 5. 交付背包物品（各 doh 支線缺的 hand-over-inventory-item）

- **要求**：每條交付任務的要求來自 Lua 的 GetTodoArgs（MEASURED），格式是 `GetNumOfItems(RITEMk, 篩選)` 對數量 N。
- **篩選常數的意義**（INFERRED，從名稱推論）：
  - NQ_OR_HQ 與 NQ_AND_HQ：兩種品質都算。
  - 只有 HQ 的篩選：只算 HQ。
- **扣除**：先扣 NQ（實作選擇 IC-DOH-TAKE-1）。
- **還不知道的部分**（OPEN，WAVE2 第 3 節第 1 點，NpcTrade M2）：用戶端交付視窗回傳什麼、誰扣物品。
- 本支線提供 `DohHandOver.Check/Take`。主機在報告步驟前呼叫它，取代現在什麼都不扣的 `QuestRules.HandOver`（ClientQuests.cs:553，只適用事件道具）。

## 6. 封包：已記錄與 OPEN

| 用途 | 狀態 | 出處 |
|---|---|---|
| 物品增減 835 UpdateInventorySlot、ItemInfo 416 版面 | 已記錄 | docs/original-client-inventory-packets.md:144 與 4.5 |
| 系統訊息 488（LogMessage 1150 開始製作、1156 成功、1160 失敗、1161 中止、1134、1144–1146 等） | 列文字 MEASURED；伺服器是否要送 OPEN | wire-crafting STATUS |
| 採集點點擊 766、EventStart 721、EventPlay 502 家族、EventReturn 710、EventFinish 177 | 事件家族版面已記錄 | docs/original-client-event-packets.md:94–161 |
| 採集點的 handler 類型、視窗 scene、回傳參數 | OPEN | wire-gathering O1、O5、O6 |
| CraftingLog 109、GatheringLog 936 | 只有名稱（opcodes-tc-7.3.json），版面 OPEN | |
| 製作開始的用戶端請求、每個技能的請求、伺服器回報進度／品質／耐久的封包 | 全部 OPEN（任何 packets 文件都沒有） | wire-crafting OPEN 1、2 |
| 釣魚（拋竿、咬鉤、提鉤） | OPEN | c5-sys-fishing |

## 7. 分階段計畫

**Stage 0（現在就能做，不需要任何製作規則）**
- HOOKS A1、A2：補上職業編號與類別名。
- 登記 6 條（WVR、MIN、FSH 各 2 條），其他 8 個職業的公會加入與介紹任務也可以照樣登記。
- 效果：可以接、可以完成、可以拿獎勵。角色還不能轉成該職業。

**Stage 1（Lv1–10 職業任務，本支線的主要目標）**
1. 職業模型：Career 存生產／採集職業的等級與經驗；介紹任務的 CLASSJOB 解鎖該職業；主手工具換裝轉職（A3、B1）。
2. 交付背包物品：`DohHandOver`（B2）。
3. 素材路徑。stage1.json 的來源表：所有樹裡的素材都有配方、擺放的採集點或商店（MEASURED，test_every_tree_item_has_a_source_except_fish），只有 海港鯡 4874 例外，只能釣。
   - 交付物品本身大多也在商店（gilShops）。原版 Lua 只數背包數量，所以用買的也能交（INFERRED，原版同樣如此）。
   - 水晶（碎晶 2–7）沒有商店列，要從 Lv5 的採掘／採伐點或怪物掉落取得。怪物掉落：OPEN。
4. 製作結算：`CraftingStage1`，加上查證後的 `IDohValues`（基本進度、耐久消耗、效率巨集、HQ 表、經驗、失敗損失）。製作封包（第 6 節）量測完成之前不能上線。
5. 採集結算：`GatheringStage1`，加上查證後的次數、機率、數量，以及 wire-gathering 的前端。
6. 已知的等級缺口：65793 助人為樂的廚藝（Lv10）要 渡渡鳥烤肉，配方 926 是 Lv11（MEASURED）。原版允許高等級配方，還是本來就要先升到 11 級：OPEN。在 IC-DOH-LEVEL-1 下要先升到 11 級。
7. 漁師 66644–66646：羅敏薩鯷魚與公主鱒有商店列（262210，價格 7 / 10，MEASURED）可以買來交，海港鯡只能釣。所以 FSH 只有在 c5-sys-fishing 有規則以後才能全部完成。

**Stage 2**：Lv11–50（HQ 交付、魔晶石鑲嵌交付、跨職業中間素材、隱藏道具）。各 doh 支線的 held 清單是輸入。

**Stage 3**：製作狀態、加成點、限時點（GatheringPointTransient、GatheringRarePopTimeTable）、收藏品。

## 8. 需要查證的公開公式來源（不可當事實照抄）

依 docs/research-sources.md 的順序，先查官方導覽與 灰機 Wiki，再查本機 TC 紀錄。下列只是「要去比對的地方」，本支線一個數字都沒有採用：
- **製作**：
  - 社群模擬器的公開原始碼，例如 Teamcraft 的 crafting simulator：基本進度、品質公式，HQ% 表，耐久消耗，各技能效率與等級特性。
  - 公開的社群製作公式整理頁。
  - 要比對的本機欄位：ProgressDivider、QualityDivider、ProgressModifier、QualityModifier，以及等級差。
  - 7.x 版本與 2.0 時代公式不同，一定要對上 7.3。
- **採集**：
  - 社群整理的獲得率與 HQ 率公式（獲得力、鑑別力 對 GatheringItemLevel、Stars）。
  - 節點耐久的版本差異。
  - Garland Tools 的節點資料只能當位置的旁證，不能當規則數字。
- **實機量測**（用戶端連本機伺服器時就能讀到）：
  - 製作視窗顯示的最大進度、品質、耐久，用來驗證 3.2。
  - 採集視窗顯示的獲得率與節點耐久。用戶端自己算還是伺服器送：OPEN。

## 9. 與擁有者其他問題的關係

- 郵件與市場的 NPC 模擬（擁有者同一則訊息）屬於 c5-sys-mail 與 c5-sys-market 支線，本支線不處理。
- 本支線沒有定任何價格。stage1.json 裡的商店價格是 data/original-client/items/shops.json 的原值（GilShop）。
