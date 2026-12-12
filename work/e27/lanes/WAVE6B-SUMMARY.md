# 第 6B 波總結（2026-12-13）

範圍：21 條職業套件（kit-*）、19 條資料片主線定義（xdef-*）、5 條區域（xter-*），以及 blk-level-cap 的升級上限計畫。內容依各 lane 資料夾的 READY.md、REVIEW.md、STATUS.md、HOOKS.md 核對；xdef 的數字是直接讀 patch 內的定義檔重算的。全部只是工程檢查：沒有一條在原版用戶端跑過，也沒有人實際玩過。本文件只是總結，沒有建置、沒跑套件、沒寫 git，也沒啟動遊戲或伺服器。

## 一、決定

1. **所有 patch 都可以整合，而且都只新增檔案。** 每個 patch 單獨套用時都不會改變行為，要裝上 hook 或開關才生效。
   - 直接整合（21 條）：kit 12 條（PLD DRK AST SGE MNK DRG SAM BRD DNC BLM RDM PCT）；xdef 13 條（hw-1~4、sb-1、shb-3、shb-4、ew-1~3、dt-1~3）；xter 3 條（hw、sb、shb）。
   - 先修再整合（16 條）：kit 9 條（WAR GNB WHM SCH NIN RPR VPR MCH SMN）；xdef 6 條（sb-2、sb-3、sb-4、shb-1、shb-2、ew-4）；xter 2 條（ew、dt）。
2. **套用順序不能變。**
   - NPC 表先上：blk-npcs-hw/sb/shb/ew/dt 要比對應的 xdef、xter 先套。shb-3 和 shb-4 還要依各自 HOOKS.md 處理 ew/shb 重疊的 7 個檔。
   - 套件的前置 lane：
     - MNK 要等 rotation-PGL FINAL 02。
     - SMN 要等 rotation-ACN 0001、0003、0002。
     - WHM 要在 rotation-CNJ 之後。
     - PLD 先套，再重跑 rotation-GLA 的檢查。
     - WAR 的 hook 3 要放在 rotation-MRD 那一行之後。
   - 套件之間：
     - SCH 和 rotation-ACN 只能選一個。
     - SMN 的 D2 要在 kit-SCH 之後。
     - RDM 的 H4 和 GNB 的 H1 是同一行，只保留一個。
     - 只能有一個 E28Kits.cs（屬於 kit-DRG）；DRG 先上的話，AST 跳過 H2/H4。
     - BRD 取代 rotation-ARC 的 BRD overlay；BLM 取代 rotation-THM 的 BLM Lv40-49。
     - NIN 的 D1-D7 要和 c5-shb-jobs 手動合併；VPR、PCT 和 c5-dt-jobs 有重複的列，以套件為準。
3. **重複的歸屬（每個只留一份）。**
   - 68498 冒險邀請在 xdef-sb-3 和 xdef-sb-4 都有定義（兩份都 complete）。
   - 67136 以 xdef-hw-1 為準，不要再合 x-hw-1 那份。
   - 67886、67891 在 x-hw-4 和 xdef-hw-4 都有，每個任務只選一個來源。
   - 621 的生怪檔：xter-sb 和 xter-ew 只留一份。
   - RPR 和 SGE 的起始技能（blk-level-cap HOOKS C），由 kit-RPR、kit-SGE 負責。
4. **3.0 現在還不能開。** 卡住的是：Lv51-59 的主屬性、HP、K 沒有來源；裝備和怪物 HP 的資料只到 Lv50；Heavensward 主線需要的 eobj-interact 等能力還沒開。依「先查再改編」，先去找 Lv51-100 的等級屬性資料（akhmorning levelmods 的 51-100 列），不要自行內插。
5. **馬上可以做的最短實機量測：** xdef-hw-4 的 67891（定義完整，不需要未開的能力）。合入 blk-npcs-hw 後，用已完成 67890 的角色到阿莉塞那裡回報，看獎勵場景。

## 二、職業套件

### 每職業涵蓋範圍

| 職業 | 等級／括號 | 審查 | 主要缺口（各 lane 的 STATUS） |
|---|---|---|---|
| PLD | Lv1-100，READY 寫 22 個括號（STATUS 的建置輸出寫 brackets 20，數字不一致，整合時要再確認） | 整合 | 保護、干預等對隊友的效果；武裝戍衛；盾牌猛擊算 GCD；坦克 AI |
| WAR | MRD 1-29 + WAR 30-100，24 個括號 | 修後整合 | 36925 Lv100 威力 780 未驗證；3901 是推測值；暴擊；坦克 AI |
| DRK | Lv30-100，23 個括號 | 整合 | MP 回復量（OPEN）；減傷倍率是推測值；TBN 破盾路徑沒有測 |
| GNB | Lv1-100，19 個括號 | 修後整合 | 爆發擊 Lv94 的威力分段；H1-H4 要和資料一起上 |
| WHM | Lv30-100，10 個括號（補上 Lv54 以後的傷害鏈） | 修後整合 | Apply 會套用一半就停；閃颯預備沒有 30 秒期限；AoE 依目標選；8 個技能沒有定義 |
| SCH | Lv30-100，21 個括號 | 修後整合 | 沒有仙女寵物；隊伍治療工具沒有隊伍測試；restoreManaFraction 的既有 bug |
| AST | Lv30-100，7 個括號，測 28 個等級 | 整合 | 地星、持續施放；卡片只給自己；沒有 CompanionWeaponId，AI 隊友不會招募 AST |
| SGE | Lv1-100，18 個括號（Tier A；Tier B 要 4 個 hook） | 整合 | Lv70 起始的職業沒有等級同步下限；Kardia；護盾；均衡算 GCD |
| MNK | Lv30-100，7 個括號 | 整合 | 暴擊；方位；必殺技的按鈕對應；前端 gauge 沒接 |
| DRG | Lv1-100，28 個括號 | 整合 | 暴擊；AI 不會走到方位；直線 AoE；跳躍不會移動；gauge 沒接 |
| NIN | ROG 1-50 共 13 個 + NIN 30-100 共 31 個括號 | 修後整合 | 結印沒有逐次輸入；分身；土遁區域；隱遁；build_kit.py 寫死絕對路徑 |
| SAM | Lv50-100（STATUS 沒寫括號數，openers 取 56/66/78/84/96/100） | 整合（沒有 REVIEW.md 檔） | 方位、真北；默想（停手時間）；近戰職能技能沒有 lane 負責 |
| RPR | Lv70-100，7 個括號 | 修後整合 | 技能替換；方位；疊層條件；職業起始等級；draft-pool 只是讀取器的佔位 |
| VPR | Lv1-100，26 個括號 | 修後整合 | 威力沒有依等級分段（Lv74/84）；Lv80 起始；ClassJobIds |
| BRD | Lv30-100，28 個括號 | 整合 | 錐形、直線 AoE；暴擊／直擊；隊伍支援 AI；ARC 的行為會跟著變 |
| MCH | Lv30-100，21 個括號 | 修後整合 | 炮塔寵物；暴擊；hook 數 7 和 9 對不上；ClassJob 31 |
| DNC | Lv1-100（Lv60 起始），30 個括號 | 整合 | 舞伴；隊伍增益；暴擊；舞步隨機；trait 是 17 不是 18 |
| BLM | Lv30-100，19 個括號 | 整合 | 黑魔紋沒有位置；沒有移動的測試；AoE Lv90-92 少 4%；沒做門檻任務時 Lv56-71 少 13% |
| SMN | ACN 1-49 共 6 個 + 50-100 共 18 個括號 | 修後整合 | 寵物；地面區域；SpecOffGlobal 把 GCD 當成 oGCD（G6）；鎖定模式 Lv100 循環會卡住 |
| RDM | Lv1-100，8 個括號 | 整合 | 開場；黑白魔元失衡；增益沒有只套魔法；錐形、直線；加速的兩個呼叫點 |
| PCT | Lv1-100，18 個括號 | 整合 | 沒有屬性類型；藝術空間地面區域；寵物；暴擊；Lv80 起始；ClassJob 42 |

blk-level-cap 原本寫「11 個戰鬥職業沒有 curated kit」（AST DNC DRK GNB MCH PCT RDM RPR SAM SGE VPR），這一波已經全部補上。

### 引擎缺口（依優先順序合併各職業）

1. **Lv50 以上的整串路徑（21 職業都受影響）。** 前端 4 個 Lv50 clamp、quest-exp 只有 60 列、level_packets、fATK 斜率、每級屬性、裝備、怪物 HP v3。沒有這些，Lv51 以上只有規則引擎能跑到。見 blk-level-cap A1-A8。
2. **職業起始等級和解鎖。**
   - 沒有「職業從某級開始」和等級同步下限：GNB、DNC 從 60，RPR、SGE 從 70，VPR、PCT 從 80，AST、MCH、DRK 從 30。
   - `QuestCatalog.ClassJobIds` 只到 NIN，DRK、AST、MCH、VPR、PCT 等的任務還沒對應上。
   - AI 隊友要靠 CompanionWeaponId 招募，AST、SGE 都沒有，非起始職業可能都一樣。
3. **共用的狀態和技能文法。** 各 lane 各自用 hook 補了：等級門檻的狀態、疊層條件、技能替換、只給狀態的 GCD、免消耗、依狀態加傷、共用 CD、資源期限、兩條量表互相比較。牽涉 WAR SAM RPR PCT NIN SGE GNB MCH WHM RDM。整合後應合併成一套引擎功能；Kit.cs、Casting.cs、GameplayKeys.cs 的 hook 位置互相重疊，是最大的合併風險。
4. **隊伍和隊友目標。** 隊伍增益、給隊友的治療／護盾／Kardia、卡片、保護、舞伴，牽涉 AST SGE SCH WHM PLD DNC BRD DRG MNK RPR SMN PCT。
5. **坦克和治療的 AI。** 仇恨、減傷時機、治療優先順序、護盾先上。PLD WAR DRK GNB 只有輸出循環；治療職業只有通用的 healer-v1。這是 NPC 隊伍打副本的前提。
6. **AoE 形狀。** 錐形、直線都簡化成圓；以施放者為中心的範圍不會套 secondaryTargetMultiplier。牽涉 13 職業：BRD DNC DRG DRK MCH MNK NIN PCT RDM RPR SAM SGE GNB。
7. **暴擊／直擊模型。** 必定暴擊、暴擊增益都還沒有作用。牽涉 11 職業：AST BRD DNC DRG GNB MCH MNK PCT SAM SCH WAR。
8. **寵物和召喚物。** SMN SCH MCH PCT 都缺；NIN 的分身、DNC 的舞伴性質相近。
9. **方位、真北和近戰職能技能。** AI 不會移到側面或背面；浴血、牽制、親疏自行、真北沒有 lane 負責。牽涉 DRG MNK NIN SAM RPR VPR。
10. **地面區域。** 黑魔紋、地星、野戰治療陣、土遁、Slipstream、藝術空間、禮儀之鈴。
11. **移動和衝刺。** 跳躍、後跳、對隊友衝刺都沒有實際位移；BLM、RDM 沒有移動的測試；NaturallyInstant 看不到光速和加速。
12. **開場前和停手時間。** 開場前的行動、留住 GCD、默想、隱遁。牽涉 DNC RDM AST GNB NIN SAM。
13. **前端 gauge 封包。** DRG MNK NIN AST 沒有對應表，WAR 的 beastGauge 格式未定；其他職業在用戶端也都還沒驗證。

## 三、資料片主線定義

全部是 inert 資料（registered、enabled、live 都是 false），要先套對應的 blk-npcs-*。每條主線的任務都已有定義檔和場景對照。「完整」的意思是定義不缺資料，不是可以玩。

| 資料片 | 已定義 | 完整 | 不完整的主因 | 需要的能力 token（任務數） |
|---|---|---|---|---|
| 蒼天 hw（4 片） | 138/138 | 21 | 場景分派只有 order-dp 候選（hw-3、hw-4 最多）、擊殺目標的 BNpcName、EObj 放置、QB/副本資料，還有 20 個區域未服務 | cutscene 92、eobj-interact 55、scene-zone-move 36、event-enemies 22、hand-over 18、quest-battle 13、instance-duty 13、event-npc 3、emote 2、say-phrase 1、equip-objective 1 |
| 紅蓮 sb（4 片） | 162（68498 重複，去重後） | 38 | 場景 pin、未分類的步驟、擊殺名、QB 155/159/5005 等，還有 50 個區域未服務 | cutscene 101、eobj-interact 61、scene-zone-move 56、event-enemies 23、hand-over 22、event-npc 16、quest-battle 15、instance-duty 11、emote 3 |
| 漆黑 shb（4 片） | 157/157 | 26 | 場景 pin、EObj 放置、擊殺名、QB 5031/5032/5035 沒有 sheet 列，還有 47 個區域未服務 | cutscene 110、eobj-interact 70、hand-over 39、scene-zone-move 38、event-enemies 24、instance-duty 13、quest-battle 11、emote 5、attune 1 |
| 曉月 ew（4 片） | 155/155 | 14 | 場景 pin（ew-1 有 524、ew-2 有 501），還有 65 個區域未服務 | cutscene 121、eobj-interact 88、event-enemies 35、scene-zone-move 32、hand-over 15、instance-duty 15、quest-battle 8、emote 4 |
| 黃金 dt（3 片） | 125/125 | 27 | 場景 pin、EObj 放置、擊殺名、QB 5081，還有 43 個區域未服務 | cutscene 101、eobj-interact 61、scene-zone-move 29、hand-over 18、event-enemies 14、instance-duty 10、quest-battle 5、emote 4 |

- 合計 737 個任務有定義，126 個完整。
- 各片的缺項單位不同（hw-2 用 `missing`，共 84 項，2 個任務無缺項），所以缺項數不能跨片相加。
- 已經服務的能力是 cutscene、scene-zone-move、hand-over。其餘（eobj-interact、event-enemies、quest-battle、instance-duty、emote、event-npc、attune、say-phrase、equip-objective）都還沒開，每片 playGates 列的就是這些。

## 四、可以服務的區域

- **只有蒼天有機會馬上服務。** xter-hw 執行 H0（重跑 build_served_index.py）後，398 399 400 402 478 428 463 636 會變成已服務（它們的 pack 已經 bake 好，只是索引過時）；397 401 418 419 433 本來就已服務。
  - H0 也會改到 5 個非蒼天的地圖：180 136 179 177 178。
  - 397-402 的生怪要 H2 加 `OF_E27_XTER_HW=1` 才開：179 組、3307 個點，全部落地成功。這裡只確認生成和接地，aggro 等行為值是自己選的實作值。
  - 依定義檔重算，蒼天主線會碰到的區域裡，H0 之後還有 14 個沒服務：293 455 456 457 460 479 533 559 569 592 633 1112 1113 1114。
- **紅蓮、漆黑、曉月、黃金：都只有資料，一個也無法服務。** 這些區域都沒有 collision／場景 pack，要先 bake：
  - sb：47 個區域（g3/e3/o3）。
  - shb：n4f1-n4f6、n4t1、n4t2 和副本 bg。
  - ew：47 個 bg。
  - dt：32 個 bg。
  - 生怪點都是 Mappy 觀測得來的候選，預設不主動攻擊。
- 修正項目：xter-ew、xter-dt 的工具寫死 D:/ 路徑，要改成參數或環境變數；xter-sb 也有同樣的小問題。

## 五、在 2.0 之後開 3.0 的分段計畫

blk-level-cap 的 hw 階段（上限 60）：sheet 技能 80 列、trait 30 列、同步副本 72 個、牽涉 11 個 gauge 類別、ExpToNext 合計 8,987,000。Lv60 有屬性錨點；51-59 共 9 級的屬性是 OPEN。

1. **第 0 段：合入 inert 資料（不改行為）。** blk-level-cap、blk-npcs-hw、xter-hw、xdef-hw-1~4（注意 67136、67886、67891 的歸屬），以及 c5-hw-duties、blk-qb-enemies 的資料。合完重跑各自的 check.py。
2. **第 1 段：共用的引擎上限。** 做 A1-A7：
   - Lv50 clamp 改用「表內有資料的最高等級」，不要直接寫 100；
   - quest-exp-1-100；
   - level_packets 的 max_level；
   - fATK 斜率依等級讀；
   - 參考傷害和裝備；
   - monster-hp-v3 延伸到 60。
   先去找 Lv51-59 的 MAIN、HP、K 資料。找到之前，角色只能在 Lv60 錨點進入這一段，不能一路升上去。
3. **第 2 段：職業。**
   - 依第一節的順序整合 21 套件，先修 9 條「修後整合」。
   - 3.0 新職業 DRK、AST、MCH 要加進 `QuestCatalog.ClassJobIds`（32、33、31），補 Lv30 起始和職業任務解鎖，並補 CompanionWeaponId 讓 AI 隊友能招募。
   - 副本隊伍需要的坦克和治療 AI（缺口 5），要在開放副本前補上。
4. **第 3 段：區域。**
   - xter-hw 做 H0、H1（TravelCatalog 的以太之光 68→89、區域連接 87→113），再開 H2 生怪。
   - 第四節列的 14 個區域要 bake 或確認它們屬於副本／QB 由誰負責。
   - 400 和 402 沒有 ExitRange（OPEN）。
5. **第 4 段：主線能力。** 依蒼天的任務數，依序開 eobj-interact（55）、event-enemies（22）、quest-battle（13）、instance-duty（13），再開 event-npc、emote、say-phrase、equip-objective。order-dp 的場景 pin 要在實機量測場景分派後才能確認。
6. **第 5 段：開上限。** 前面幾段都完成後，才把 A8 `MAX_LEVEL` 提到 60。接著從正常入口實機走完蒼天主線的第一片，記錄證據；之後依同樣方法進 70、80、90、100（stages.json）。

## 已知不一致（整合時再確認）

- PLD 的括號數：READY 寫 22，STATUS 的建置輸出寫 20。
- MCH 的 hook 數：HOOKS.md 和 STATUS 寫 7，READY 寫 9。
- DNC 的 trait 數：寫 18，實際是 17。
- kit-SAM 沒有 REVIEW.md 檔（審查結論只在訊息裡）。
- xdef-hw-3 的 READY 說沒檢查 xdef-hw-2 的 67181；xdef-hw-2 的 patch 確實有 67181 的定義。
