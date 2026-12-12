# E27 第二波修補支線摘要（給協調者與擁有者）

日期 2026-12-12。範圍：qb-1..4、job-* 9 條、open-* 10 條、doh-* 11 條、msq2x-* 3 條、sys-* 8 條、xrev-* 10 條，共 55 條。
依據：各支線的 STATUS.md、REVIEW.md 與 REVIEW-FOR-CODEX.md（都在 work/e27/lanes/<支線>/）。本文只是摘要。數字以各檔原文為準。
全部都是工程檢查。沒有任何一條在用戶端、伺服器或套件裡跑過，所以本文對用戶端行為一律不下結論。

## 0. 先講決定

1. **判定計數**：integrate 34 條，integrate-after-fix 10 條，hold 1 條（sys-shops），inventory-only 10 條（xrev-*，只有審查，沒有修補），合計 55 條。
2. **合入後真正多出「可接」任務的只有 msq2x 三條**：69415、66993、65588、65963。
   - 光是 `git apply` 不會改變任何東西，還要照各支線 register.json 的 merge 步驟手動合併。
   - 合併後還要 `OF_SCENES_NEW=1` 加 questgrant 才走得到。
   - 其餘 42 條修補支線（含暫緩的 sys-shops）只加資料、清單或檢查器。其中 doh-WVR 的 register 列了 2 條，MIN 與 FSH 也有可接清單，但沒有任何程式讀這些資料夾，所以合入後遊戲行為不變。
3. **生產者支線（doh-*）請統一處理**：WVR（65725、66070）、MIN（65728、66133）、FSH（66670、66643）各自提出 2 條在現有能力下就能接的任務。CRP、CUL、ARM、GSM、BSM、ALC 遇到的卻是同一個缺口：程式裡沒有生產職業的模型，所以 ClassJobIds 與 CategoryJobs 都沒有這些職業，任何戰鬥職業都能接；guild-join-results 也沒有它們，加入公會後什麼都不會解鎖。**建議**：在決定生產職業模型之前，WVR、MIN、FSH 的這 6 條任務一律不登記，只合入資料。
4. **合入前要重跑 `git apply --check`**：各支線記錄的 HEAD 都不同（f2baac1、ba05409、b0fb1bd、1d5c77b、70a50a6、501c7e7 等），而且都早於目前的 d6c0aa4。工作樹也有未提交的修改。各支線的「可套用」只代表當時的 HEAD。
5. **sys-shops 暫緩**：價值低，而且 0002 要改正在修改中的 QuestHost.cs。
6. **xrev-* 的修正不在本專案動手**，交給 Codex（見第 4 節）。所有擴充片的所有副本都是 `bosses: []`，任何擴充片副本在 BNpcName 首領綁定完成前都不開放。

## 1. 判定表

「僅摘要」= 該支線資料夾裡沒有 REVIEW.md，判定取自任務摘要。這種判定在合入前要補一次審查。

| 支線 | 判定 | 數量 | 首要阻礙 |
|---|---|---|---|
| qb-1 | integrate | 28 新檔；25 場 QB2–26 全關；304 敵人（281 候選、23 open、0 bound） | 敵人沒有 BNpcName 擺放證據；L-1 開戰提示物件未定 |
| qb-2 | integrate | 29 新檔；26 場（含邊界 QB26、QB52）；307 敵人（279 候選、28 open） | 同上；QB36、QB38 有 28 個 BNpcName 0 的輔助列 |
| qb-3 | integrate | 26 新檔；24 場 QB52–75；346 敵人（322 候選、24 open） | 同上；QB53 參數不是 Level 列，7 個領地沒有 PopRange |
| qb-4 | integrate | 27 新檔；24 場 QB76–86、89–101；417 敵人（144 候選、273 open） | QB90–101 的 272 個擺放完全沒有名稱來源 |
| job-PLD | integrate | 13 新檔；11 任務全 held | 前端不支援 event-enemies、eobj-interact、quest-battle、instance-duty |
| job-MNK | integrate | 13 新檔；11 任務 held | 同上；轉職與武僧之證沒有規則讀取 |
| job-WAR | integrate | 14 新檔；11 任務 held | 同上；EXP 為 null |
| job-DRG | integrate | 11 新檔；9 任務 held | 同上；10 組敵人名配對是 INFERRED；66608 已在 playable.json，不可重複加列 |
| job-BRD | integrate（僅摘要） | 14 新檔；11 任務 held | 同上；吟遊詩人之證與轉職沒有規則掛點 |
| job-WHM | integrate（僅摘要） | 11 新檔；7 任務 held | 同上 |
| job-BLM | integrate | 11 新檔；9 任務 held | 前置是 4 場連續 QB40–43；base 1935、1936、182 沒有 BNpcName |
| job-SMN | integrate | 15 新檔；11 任務（含 ACN 65995–65997）held；67636 已在 playable.json | quest-battle 與 instance-duty 未支援 |
| job-SCH | integrate | 16 新檔；8 任務加 4 個前置 held | 前置 65997 卡在 QB53；與 job-SMN 重複收錄 65995–65997 |
| open-aetheryte | integrate-after-fix（僅摘要；修正內容在摘要中被截斷，需向協調者確認） | 4 新檔；68 列，其中 45 列有擺放、23 列缺 | 23 個水晶缺擺放資料；傳送費公式未追到 |
| open-chocobo | integrate-after-fix（僅摘要；修正內容被截斷；本文只確認修補內有 2 行絕對路徑與 1 處呼叫本地建置器的 subprocess） | 7 新檔；29 檢查 | GCShopItem 表不在 named_tables；取名視窗與驛站（porter）的封包未量測 |
| open-retainer | integrate（僅摘要） | 9 新檔；71 檢查；15 個缺口 | 雇用條件（Lv17 或 66045 之後）不明；僱員介面封包未知 |
| open-dye | integrate | 4 新檔；129 個 Stain 列；19 檢查 | 染色視窗的開啟與請求封包未知（小問題：建置器預設 D:/ 路徑） |
| open-materia | integrate（僅摘要） | 12 新檔；33 個魔晶石列；17,624 件可鑲嵌物品；43 檢查 | 解鎖效果與鑲嵌／精製的線路都沒有服務端 |
| open-glamour | integrate-after-fix | 4 新檔；4 任務、2 商店、1 投影台 | build_glamour_dossier.py:81 寫死 TC 路徑 |
| open-grand-company | integrate | 5 新檔；30 檢查 | 升階費用的計算基準未定（OPEN） |
| open-levequest | integrate | 6 新檔；16 解鎖任務、53 理符發行人、88 理符；357 檢查 | 1003888、1003889 沒有擺放；EXP 公式 |
| open-hunting-log | integrate-after-fix | 4 新檔；87 檢查 | 有 bnpcNameId 0 的空名目標列（822、783、780、484），而檢查器的名稱測試對空名照樣通過 |
| open-guildhest | integrate（僅摘要） | 8 新檔；14 行會令、10 名隊長；11 測試 | G1–G10 缺口；隊長的 0x17、0x18 處理未量測 |
| doh-CRP | integrate（僅摘要） | 20 新檔；13 任務，其中 10 條只用到已支援能力（capabilityClean） | P1 沒有生產職業模型；P2 沒有 guild-join 列；P3 交付不檢查物品 |
| doh-BSM | integrate | 35 新檔；13 任務 | 6 條要求 HQ，但 Codex 製作規則只產出 NQ；魔晶石無法表示 |
| doh-ARM | integrate | 23 新檔；14 任務（65722 為 conditional） | 實物交付與魔晶石參數未知；5 個物品名未經審查者核對 |
| doh-GSM | integrate | 22 新檔；14 任務 | craft-item 與實物交付未支援；黑蝶貝、羚羊角、狼之牙來源 OPEN |
| doh-LTW | integrate | 14 新檔；9 定義、4 阻擋 | 同上（實物交付、HQ） |
| doh-WVR | integrate-after-fix | 20 新檔；13 任務，2 條提議登記 | build_defs.py 寫死 TC 路徑；11 條需要 hand-over-inventory-item |
| doh-ALC | integrate-after-fix | 14 新檔；13 任務（8 定義） | alc_lib.py 寫死路徑；合入後要重跑檢查器確認 100 項 0 失敗 |
| doh-CUL | integrate | 16 新檔；13 任務全 held；207 檢查 | 沒有烹調師職業；65802–65806 要求 HQ 料理 |
| doh-MIN | integrate | 17 新檔；14 任務，可接 65728、66133 | 是什麼替角色加上 ClassJob 16 不明；採集節點封包未知 |
| doh-BTN | integrate-after-fix | 18 新檔；13 任務（registerNow 全 false） | _sheets.py 寫死路徑；交付數量是從文字解析出來的 |
| doh-FSH | integrate-after-fix | 11 新檔；13 任務，可接 66670、66643 | 工作樹把舊的鬆散腳本列為已刪除（git D），要有意識地提交或還原；路徑寫死；場景對應是手工做的 |
| msq2x-21-23 | integrate | 6 新檔；38 個站點，登記 2 條（69415、66993） | 會取代共用的 scenes/66993.json；需要 OF_SCENES_NEW 與 questgrant |
| msq2x-24-25 | integrate | 6 新檔；42 個站點，登記 1 條（65588） | 下一道牆是 65589（event-enemies）；65588 目前是死路 |
| msq2x-255 | integrate | 7 新檔；16 個站點，登記 1 條（65963） | POPRANGE 搬移沒有服務；需要 questgrant 65962 |
| xrev-蒼天-a | inventory-only | 69 個 HW 修補，68 個可套用；14 項修正 | 14 個副本都是 bosses: []；apply-order 漏了 42 個修補 |
| xrev-蒼天-b | inventory-only | 73 個修補；18 項修正 | EObj 被登記成 ENpc；檔案寫到專案根目錄 |
| xrev-紅蓮-a | inventory-only | 56 個修補全部可套用；15 項修正 | apply-order 漏了 29 個 C# 修補；被取代的舊修補仍在出貨 |
| xrev-紅蓮-b | inventory-only | 11 個工作／系統修補可套用；A1–A7、B1–B7、C1–C3 | SAM、RDM、BLU 沒有 JobData |
| xrev-漆黑-a | inventory-only | 60 個修補，59 個可套用；12 項修正 | amount.patch 要先套 quality.patch；15 個副本沒有首領 |
| xrev-漆黑-b | inventory-only | 62 個修補，61 個可套用；14 項修正 | 5.0 職能任務整組缺少，lv80 職業任務全部接不到 |
| xrev-曉月-a | inventory-only | 61 個修補，60 個可套用；13 項以上修正 | LunarObjectJourney.cs 被兩個修補重複建立 |
| xrev-曉月-b | inventory-only | 59 個修補可套用；13 項修正 | 6.x 職能任務 34 條沒有分層；gather.patch 寫到根目錄 |
| xrev-黃金-a | inventory-only | 48 個修補加 12 個前置可套用；A–D 組 | 19 個 C# 修補在 HEAD 上無法編譯；沒有啟用路徑 |
| xrev-黃金-b | inventory-only | 47 個修補可套用；13 項修正 | marker 為 null 時正式載入器會丟例外 |
| sys-housing | integrate-after-fix（惰性包，作者標示未排入合入） | 預期 4 檔，但修補另外夾了根目錄的 patch.diff（已在 housing.patch 第 1 行確認） | 重新產生修補，只留 tools/systems_pack/housing/ 的 4 檔 |
| sys-gold-saucer | integrate（惰性包，未排入合入） | 7 新檔；449 張卡 | 所有封包與報酬表都是 OPEN |
| sys-repair | integrate（僅摘要；惰性包） | 4 新檔；5 測試 | 修理與魔晶石請求的封包還沒擷取 |
| sys-crafting | integrate（惰性包，未排入合入） | 6 新檔；12 檢查 | 只有 3 個範例配方；沒有完整的 Recipe 表 |
| sys-gathering | integrate | 6 新檔，**其中 2 檔在 src/Reimagined.Runs**；17 檢查 | 會編進 Runs 組件，合入前要先建置；csproj 不在 run-suites.sh |
| sys-teleport | integrate-after-fix（僅摘要；修正內容被截斷；作者標示未排入合入） | 2 新檔加 1 個參考修補（會改現有檔） | 啟用開關前要先實機量測 ctx.Territory |
| sys-mounts | integrate（僅摘要；惰性包） | 4 新檔；5 測試 | 要先套 teleport 預設關閉修補，再套 mounts 預設關閉修補 |
| sys-shops | hold | 0001 5 新檔；0002 改 QuestHost.cs 一行 | 價值低；QuestHost.cs 有未提交的修改 |

## 2. 建議合入順序

把會碰到相關資料的支線放在同一組，每組合入後重跑該組的檢查器。

sys-teleport、sys-housing、sys-gold-saucer、sys-crafting、sys-mounts 的作者都標示「未排入合入」。套用它們只是放進一份惰性的參考包。要不要套用，由協調者決定。

**第 1 組：任務戰鬥（QB）——qb-1 → qb-2 → qb-3 → qb-4**
- QB26 重複收在 qb-1 與 qb-2，QB52 重複收在 qb-2 與 qb-3，各留一份。
- 欄位意義不一致：qb-2 的 `open:true` 代表關閉。qb-3 與 qb-4 的候選名欄位名稱也不同。工具資料夾分散在 tools/quest-battles/、tools/original-client/、tools/quest-battles-e27/ 三處。合入時統一正規化。
- 這組要排在 job-* 前面，因為職業任務的戰鬥都引用這些 QB。

**第 2 組：戰鬥職業——job-PLD、MNK、WAR、DRG、BRD、WHM、BLM、SMN、SCH**
- 65995–65997 在 SMN 與 SCH 都有收，只留一份。
- 66241 傳說中的武器工匠在 PLD、DRG、BLM、SMN、BRD 都是 OPEN 前置，而且到處都還沒收錄。
- 66608、67636 已在 playable.json，不要重複加列。
- 合入後重跑各支線的檢查器。它們以正規式讀 ClientQuests.cs 的 FrontServedCapabilities，而這個檔案正在修改中。

**第 3 組：主線 2.1–2.55——msq2x-21-23 → msq2x-24-25 → msq2x-255**
- 三條都會取代共用的 scenes/<id>.json（66993、65588、65963），也都會追加 playable.json 的 order。之後若由 definitions-e25d 重新產生 playable.json，這些修改會消失。
- msq2x-24-25 把 65963 列為 OPEN，msq2x-255 則登記了它。以 msq2x-255 為準。
- 各支線的 `order` 與 routeOrder（178、206、246；msq2x-255 要把 65963 放在 181 與 182 之間）都是對著未合併的 playable.json 算出來的。依序合併時要重算。
- 每條合入後執行 `check.py --merged` 或對應的 merged 檢查。

**第 4 組：生產與採集——sys-crafting、sys-gathering → doh-CRP、BSM、ARM、GSM、LTW、WVR、ALC、CUL → doh-MIN、BTN、FSH**
- 先修 doh-WVR、ALC、BTN、FSH 寫死的 TC 路徑，以及 FSH 的 git D 狀態。
- BSM 與 CUL 指出的 HQ 不符（CompleteNormal 只做 NQ）要回饋給 sys-crafting。
- 第 0 節第 3 點的生產職業模型決定好之前，只合資料，不登記任何任務。
- sys-gathering 有 src/ 檔，要先建置確認 TreatWarningsAsErrors 不會出錯。

**第 5 組：移動——open-aetheryte、sys-teleport（新檔修補）→ 參考修補 ref-default-off-teleport → sys-mounts**
- open-chocobo 的陸行鳥驛站（porters）也屬於移動，但它只套用一次，放在第 6 組。

**第 6 組：軍隊與陸行鳥——open-grand-company → open-chocobo（66236–66238 要用軍隊軍階）→ open-hunting-log**

**第 7 組：裝備與物品——open-materia、sys-repair、open-dye、open-glamour**
- 鑲嵌欄位會影響 doh-BSM 與 ARM 的魔晶石參數。

**第 8 組：其他內容——open-levequest、open-guildhest、open-retainer、sys-gold-saucer、sys-housing（重產修補後）**

**暫緩**：sys-shops。

## 3. 只有實機能回答的問題（依主題合併）

各支線的問題清單在各自的 STATUS.md「Questions only a live session can answer」段落。下面按主題合併，每個主題一次量測就能同時回答多條支線。

1. **NpcTrade 交付實物（M2）**：交付背包裡的真實物品時，用戶端回傳什麼（物品格、數量、HQ 旗標）？「查看」步驟會不會消耗物品？誰負責扣除？
   - 一次量測可解 doh-CRP、BSM、ARM、GSM、LTW、WVR、ALC、CUL、MIN、BTN、FSH 共 11 條。
2. **轉職與職業解鎖封包**：取得某某之證、轉職提示、UNLOCK_IMAGE、GEARSET_UNLOCK、配方書，是否需要伺服器送封包？
   - 涉及 job-PLD、MNK、WAR、BRD、WHM、BLM、SCH、SMN，以及 doh-CRP、GSM、WVR、MIN、BTN、FSH、CUL。
3. **任務戰鬥 L-1、L-2、L-3、L-5**：
   - L-1：哪個物件開啟 YesNo 提示？
   - L-2：在沒有 PopRange 的領地，玩家從哪裡出現？有多列 PopRange 時用哪一列？
   - L-3：贏了之後任務序列怎麼走？
   - L-5：每個敵人名牌顯示的名稱與等級。這一項把 candidate 升級為 bound。
   - 另外還有原版波次、勝負條件、劇情盟友與事件 NPC 是否參戰。
   - 涉及 qb-1..4 與所有 job-*。
4. **事件敵人（K2）**：生成與消失的觸發條件、擊殺數是否要先對話、名牌上的 BNpcName。涉及 job-DRG、BLM、SMN、WAR、BRD、WHM、MNK。
5. **EObj 互動**：指定地點、篝火、乙太測量儀等物件，點了之後播哪一個場景？涉及 job-*、open-chocobo（67096）。
6. **order-dp 場景對應**：凡是只靠順序對齊的步驟，都要量出實際播放哪一個場景。幾乎每條任務支線都有。
7. **YesNo 的回傳**：
   - 選「否」時的狀態是 0，還是 0x32、0x33？涉及 msq2x-24-25（65614）、msq2x-255（65963 場景 3）。
   - 選「是」時用什麼載體回傳？涉及 doh-WVR（65725、66070）。
8. **POPRANGE 搬移與切換區域的載體（M3）**：65963 在場景 4、場景 8 之後玩家應該在哪裡？伺服器沒有送搬移時，用戶端會不會卡住？已安裝的 33 條任務可能有同樣的缺口（INFERRED）。
9. **過場旗標（M1）與選擇獎勵視窗**：涉及 69415、66993、65588、65963、65964。
10. **系統視窗與封包**：
    - 傳送：UnlockLink 4 與 1 由誰授予、費用顯示、aethernet 使用時的 ctx.Territory。
    - 陸行鳥（open-chocobo）：取名視窗、驛站（porter）選單與抵達點、同伴召喚。
    - 僱員：雇用條件與 RetainerInformation。
    - 染色、投影、鑲嵌與精製、修理。
    - 軍隊（open-grand-company）：軍階顯示與升階費用基準。
    - 理符：GuildLeve 視窗。
    - 行會令：G2、G5、G6、G8。
    - 商店：買回（U3）。
    - 採集：U1 節點。
    - 金碟（sys-gold-saucer）：Triple Triad 視窗的封包與順序、MGP 顯示。
    - 坐騎：814、915、930 的順序。
11. **擴充片副本（xrev）**：每個副本由哪一個 BNpcName 實例的死亡結束？抵達位置與 PopRange、8 人副本的 NPC 補位、6.x 與 7.x 職能任務戰鬥的內容。

## 4. 給 Codex 的修正清單

完整內容請看各檔：
- work/e27/lanes/xrev-蒼天-a/REVIEW-FOR-CODEX.md（C1–C14）
- work/e27/lanes/xrev-蒼天-b/REVIEW-FOR-CODEX.md（1–18）
- work/e27/lanes/xrev-紅蓮-a/REVIEW-FOR-CODEX.md（C1–C15）
- work/e27/lanes/xrev-紅蓮-b/REVIEW-FOR-CODEX.md（A1–A7、B1–B7、C1–C3）
- work/e27/lanes/xrev-漆黑-a/REVIEW-FOR-CODEX.md（C1–C12）
- work/e27/lanes/xrev-漆黑-b/REVIEW-FOR-CODEX.md（C1–C14）
- work/e27/lanes/xrev-曉月-a/REVIEW-FOR-CODEX.md（C1–C13）
- work/e27/lanes/xrev-曉月-b/REVIEW-FOR-CODEX.md（C1–C13）
- work/e27/lanes/xrev-黃金-a/REVIEW-FOR-CODEX.md（A1–A4、B1–B9、C1–C6、D1–D6）
- work/e27/lanes/xrev-黃金-b/REVIEW-FOR-CODEX.md（C1–C13）

**所有擴充片共通（先修這些）**
1. 所有副本都是 `bosses: []`，勝利靠「測試首領」。請補上首領候選：BNpcName id、TC 原文名稱、BNpcBase，並另外記錄擺放證據，擺放保持 OPEN。
   - BNpcBase 9020、木人 541、空名的 108 不能當作身分證據。
   - 出處：蒼天-a C1–C3、紅蓮-a C4、漆黑-a C1–C2、漆黑-b C4–C5、曉月-a C1–C2、黃金-a B1–B5、黃金-b C1。
2. 任務敵人只記了 Level 與 BNpcBase，沒有 BNpcName。請補上，並跑 check_enemy_names.py 或同等的檢查。
   - 出處：蒼天-a C5、蒼天-b 16、紅蓮-a C7–C8、紅蓮-b B3、漆黑-a C4、曉月-b C2、黃金-a B7、黃金-b C3。
3. apply-order.md 過時：漏掉大量 C# 與服務修補，也沒寫跨擴充片的前置（ew lunar.patch、hw walk.patch、quality→awards、amount 需要 quality）。請以目前的 HEAD 重產一份完整的順序。
   - 出處：蒼天-a C6、C11；蒼天-b 10；紅蓮-a C1、C3；紅蓮-b C3；漆黑-a C7–C8；漆黑-b C12–C13；曉月-a C4；曉月-b C4；黃金-a A1–A3；黃金-b C9。
4. 副本 JSON 內嵌私人絕對路徑 `D:\Download\nj4h96\...`。請改成相對於素材包的寫法 `nj4h96:scenes/lgb/...`，並保留雜湊。
   - 出處：蒼天-a C8、紅蓮-a C11、漆黑-a C6、漆黑-b C6、曉月-a C3、黃金-a C2、黃金-b C11。
5. EObj id 被當成 ENpc 填進 `targetEnpc` 或 `enpcBaseId`。請依 2xxxxxx 的 id 範圍分支處理，並加上檢查。
   - 出處：蒼天-a C7、蒼天-b 1、紅蓮-a C6、漆黑-a C3、曉月-a C8。
6. 修補裡沒有附測試，Probe.cs 與 verify.py 都留在 work/codex。請每個家族附一支 repo 內的檢查器。
   - 出處：蒼天-a C14、蒼天-b 11、紅蓮-a C12、漆黑-a C9、漆黑-b C11、曉月-a C7、黃金-a D1、黃金-b C10。
7. 有檔案寫到專案根目錄（job_items.py、job_objective.py、island_gather.py、proposals/job-battle-steps/）。
   - 出處：蒼天-b 2–3、紅蓮-b C1、曉月-a C12、曉月-b C3、黃金-b C10。
8. optional-quests 沒有可以套用的修補。出處：蒼天-b 8、紅蓮-b A7、黃金-b C13。

**會造成損壞或明確錯誤的單點**
- 紅蓮-a C5：TwoDutyStage 與 GroupDialogueConfirmed 在檢查 `enabled` 之前就呼叫了 `store.Mutate`。即使關閉，也會寫入存檔。
- 紅蓮-a C2：被取代的 67989-battle、68017-pirate、68030-rescue、68040-hunt 仍在出貨，與替代版同時套用會編譯失敗。
- 曉月-a C5：object-routes 與 two-objects 都會建立 LunarObjectJourney.cs，兩者不能並存。
- 黃金-b C2：6 個副本的 `entrance.marker` 是 null，ClientDuties.cs:43 會丟出例外。
- 黃金-a A4：DT 任務只存在於 proposals，C# 旅程沒有任何啟用路徑。
- 漆黑-a C1：cfc-656 的 bossNameLink 指向無關的 257 金剛爪。
- 蒼天-a C10：DutyQuestResults 只以 CFC 當鍵，HW 與 ARR 的 cfc-60 會衝突。
- 漆黑-b C1：5.0 職能任務整組缺少，所以 17 條 lv80 職業任務都接不到。
- 曉月-b C1、黃金-b C5：沒有交付職能任務的分層（6.x 有 34 條，7.x 有 35 條）。影響範圍請看原檔。
- 紅蓮-b B1：SAM、RDM、BLU（以及 31–42）沒有 JobData。
- 紅蓮-b B2：questBattleId 實際存的是 InstanceContent id。

## 5. 最有價值的十項下一步

1. **在目前 HEAD 合入第 1 組 qb-1..4**：去除重複、正規化欄位，再跑四支檢查器的 selftest。這是所有職業任務戰鬥的基礎。
2. **一次實機量測 NpcTrade 交付實物（M2）**，可解 11 條生產者支線，並做出可以檢查背包物品的交付規則。
3. **由擁有者決定生產職業怎麼建模**（ClassJobIds、CategoryJobs、等級與經驗、guild-join 列）。決定之後才登記 WVR、MIN、FSH 的 6 條可接任務。
4. **合入第 3 組 msq2x**（以 msq2x-255 為 65963 的負責方），再用 questgrant 走一次 69415、66993、65588、65963，同時量 M1、YesNo「否」、POPRANGE。
5. **前端補上 quest-battle 能力**，並用 L-1、L-5 量一場 QB。這一步可把 candidate 升級為 bound，解鎖最多職業任務。
6. **補上 eobj-interact 與 event-enemies（K2）能力**。這是所有 job-* 的第二大阻礙。
7. **量一次轉職與職業解鎖封包**，同時回答 8 條戰鬥職業支線（DRG 沒有提這個問題）與 doh 的轉職問題。
8. **修好 10 條 integrate-after-fix**：寫死的路徑、sys-housing 的 patch.diff、hunting-log 的空名列、FSH 的 git D 狀態。另外替 11 條「僅摘要」支線補審，並查明 open-aetheryte、open-chocobo、sys-teleport 被截斷的修正內容。
9. **把第 4 節的共通 8 項與單點清單交給 Codex**，請它以目前的 HEAD 重產 apply-order，並附上檢查器。
10. **收錄 66241 傳說中的武器工匠與 65589**：前者是多條職業任務的共同前置，後者是 2.4 主線的下一道牆。

## 6. 摘要與原文不一致之處（已依原文修正）

- **msq2x-255**：任務摘要寫「I ran the game」，但 STATUS.md 與 REVIEW.md 都寫沒有跑遊戲。以原文為準。
- **open-hunting-log**：REVIEW.md 寫「9 個名稱相符、3 列空名」，卻列出 4 個 id（822、783、780、484）。任務摘要寫 8 個相符與 4 個 id。數字待重新核對。
- **sys-housing**：修補第 1 個 diff 就是 `patch.diff`，確認有夾帶多餘檔案。
- 11 條支線沒有 REVIEW.md（job-BRD、job-WHM、open-aetheryte、open-chocobo、open-retainer、open-materia、open-guildhest、doh-CRP、sys-repair、sys-teleport、sys-mounts）。它們的判定只能取自任務摘要。
