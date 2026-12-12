# E27 第五波（c5-*）支線摘要（給協調者與擁有者）

日期 2026-12-12。範圍：work/e27/lanes/c5-* 共 40 條支線，分三類：
- 系統類 19 條（c5-sys-*）；
- 資料片類 20 條（HW、SB、ShB、EW、DT 各有 duties、jobs、currents、optional 四條）；
- 2.0 收尾 1 條（c5-arr-post）。

依據是各支線的 STATUS.md、REVIEW.md 和 patch 說明。另外對照了 WAVE3-SUMMARY.md、adapt-mail、adapt-market、adapt-crafting-gathering 三條支線的 STATUS，以及擁有者 2026-12-12 對郵件、市場、製作採集的決定。

這份只是工程盤點：我沒有啟動遊戲、伺服器或套件，也沒有跑任何檢查器或 `git apply`。表中的「apply OK」和名稱抽查結果，都是各審查自己記下的。
各審查是在不同的 HEAD 上做的（883b2545、6834b1cc、6b6b0b52、fb0e1baf、b0bd7137 等）。工作樹裡 c5-hw-optional 和 c5-dt-duties 的檔案有未提交的修改，可能比審查還新。合入時每條都要重跑 `git apply --check`。

## 0. 先講決定（保守預設都已採用）

1. **判定結果**：integrate 34 條，integrate-after-fix 5 條，hold 1 條，合計 40 條。
   - integrate-after-fix 的 5 條：c5-sys-weather-time、c5-sys-chocobo-companion、c5-sys-loot-coffers、c5-sys-treasure-hunt、c5-hw-optional。
   - hold 的 1 條：c5-sys-market。
   - 有 8 條的資料夾裡沒有 REVIEW.md，判定只取自任務摘要，合入前要補一份審查：c5-dt-optional、c5-ew-currents、c5-ew-optional、c5-hw-currents、c5-sb-currents、c5-shb-currents、c5-sys-mail、c5-sys-npc。
2. **合入第五波不會多出任何可玩內容。**
   - 40 條全部 inert：資料片類的 register 是空的或 `enabled:false`；系統類都要設 `OF_*` 開關，而且大多還沒有呼叫者。
   - 唯一會改到現有行為的是 c5-sys-loot-coffers 的修正：「滿包時寶箱被消耗」的缺陷（31423 會遺失）。它要等 HOOKS 加上、開關打開才生效。
3. **郵件、市場、釣魚的保守預設已經過時。** 擁有者 2026-12-12 已決定：郵件和市場做 NPC 模擬版（改編），製作採集照原版。
   - c5-sys-mail（只留商城信）和 c5-sys-market（關閉）寫的「沒有擁有者決定」已不成立。
   - 接手的版本是 adapt-mail（9 個新檔，開關 OF_ADAPT_MAIL*）和 adapt-market（兩個 patch，NPC 模擬交易板，預設關閉）。兩條都沒有 REVIEW.md，要補。
   - c5-sys-mail、c5-sys-market 降為參考：前者的引用（ClientStore.cs Mailbox、352 mail claim）可以給 adapt-mail 用；後者標 superseded。
   - c5-sys-fishing 預設「釣魚不在範圍」也和「製作採集照原版」衝突。我改記為「在範圍內，等封包」：它的釣場資料照接；adapt-crafting-gathering 的 DESIGN 第 6 節也把釣魚規則和封包列為 OPEN，兩邊一致。
4. **跨支線衝突，合入時必須先處理：**
   - **66060 坐騎門檻**：c5-shb-currents、c5-ew-currents、c5-dt-currents 的解鎖提案都把 66060 當成飛行門檻。但 WAVE3 已把 66060 判為退役版本（永不提供，後繼 70058），c5-hw-currents 也量到 66060 不在 chain.json。所以 c5-hw-currents 的 H1（set 19 的門檻 66060 改成 70058）是所有資料片飛行規則的前提，三條提案裡的 66060 都要改成 70058。這是我的推論，還要擁有者確認。
   - **`replay()` 早一階段**：c5-dt-duties 和 c5-ew-duties 指出，c5-hw-duties 和 c5-sb-duties 的離線 `replay()` 從 `completesSeq-1` 開始記，早了一階段。這兩條的審查沒提到這點，仍判 integrate。它們的 `clearSequence` 數字是對的，錯的是參考實作和測試。合入前要統一。
   - **`DutyQuestResults` 只用 CFC 當鍵**：CFC 60／67881（HW）和 CFC 59／68025（SB）會和 2.0 的合約撞鍵，要改成用 (cfc, quest) 當鍵。這是共用程式的修改。
   - **67645、67646、67659**：c5-hw-optional 的審查要求刪掉這 3 個鏡像檔，改由 Codex job-quests 定義。c5-hw-jobs 的 patch 沒有用這三個 id 定義任務（我用 grep 確認過），它的審查說的「MCH/DRK/AST 不要再合 Codex job-quests」只指它自己的 id。所以兩邊不衝突：這 3 條歸 job-quests，c5-hw-optional 刪檔。
   - **重複定義**：70358、70363、70384 同時是 c5-dt-jobs 和 c5-dt-optional 的「要改」；c5-shb-jobs 和 c5-shb-optional 有 7 個 id 重疊。一律以 jobs 支線為準，optional 的同 id 檔不合入，各資料片的數字也不重複計。
   - **FATE 三份目錄**：c5-sys-fates 之後又出現了 fate-1、fate-2。規則只有一套，由 c5-sys-fates 的 FateSession.cs 承擔。位置和怪物取自 e27-fate-1/2，fates-2x.json 只當觀測清單。col 39 不能拿來當交付物品來源。
   - **c5-arr-post**：合入時從 e27-msq2x-24-25 的 `open[]` 拿掉 65963。66711「拂曉之所在」是已安裝的任務：HEAD 在 5 段對話裡講完第 1 段就推進，這是現存的錯誤，要放進共用規則佇列（建議方案 A）。
5. **選版原則**：凡是 Claude 支線和 Codex 提案都有的主題，一律只留一套規則（見第 2 節）。只有市場是 Codex 唯一的規則，但它被 hold，現由 adapt-market 取代。

## 1. 逐支線表

縮寫：I = integrate，IAF = integrate-after-fix，H = hold，(摘) = 沒有 REVIEW.md、判定取自任務摘要。

### 1.1 系統類

| 支線 | 決定（接／要改／先留） | 審查 | 首要阻擋 |
|---|---|---|---|
| sys-achievements | Codex AchievementBook 要改；TC Achievement 3824 列中 708 列接（任務完成 361、職業等級 262、全成就 66…）；物品獎勵和封包先留 | I | 成就封包（清單、進度、完成提示、稱號）沒有文件 |
| sys-weather-time | 接 3／要改 1／先留 6；副本天氣取副本領地的 WeatherRate（只用單一條目的列） | IAF：`cfcName` 誤用 source col 0（內部短碼），應該用 col 43（顯示名），要重建 JSON 和 patch | 副本的 InitZone 實機沒看過；207 列多條目的天氣率沒量 |
| sys-chocobo-companion | 接 3（召喚規則、30 分鐘疊到 2 倍、66698 解鎖）／要改 1（BuddyAction 只做狀態）／先留 6 | IAF：STATUS 裡的使用者暫存路徑要拿掉；H3 要把 `GetQuestSnapshot` 包進 try/catch RuleException | 同伴生成封包 OPEN，目前所有召喚一律拒絕 |
| sys-grand-company | 接 3（軍票兌換 911 列、購買檢查、66219-21 入隊）／要改 1（Codex company.py）／先留 6 | I（要在 open-grand-company-0001 之後合） | 軍票在 container 2000 的槽位 OPEN；GrandCompanyInfo 的 opcode 未知 |
| sys-fates | 接 3（151 個 ARR FATE 目錄、FateSession.cs、inert 前端）；Codex sample 要改；fates.py 先留 | I | FATE 開始、進度、結束封包未知；目標、時長、獎勵 OPEN |
| sys-fishing | 接 1（FishingSpot 候選資料）／要改 1（Codex Cast）／先留 3 | I | 沒有釣魚封包文件；餌和魚的對應、機率在本機沒有資料 |
| sys-glamour | 接 3（416/835/420 顯示欄位、glamtest 測試輔助、資料）；Codex Dresser 和 Stain 要改；其餘 6 項先留 | I | 投影、染色、解除的用戶端請求封包 OPEN；沒有持久化欄位 |
| sys-leves | Codex leves.py 換成 LeveJournal.cs；接上限 16、執行中不可放棄、失敗後重試；配給券先留 | I | 前端 F1/F2 掛鉤還沒加；配給券恢復和戰鬥理符 EXP 未知 |
| sys-loot-coffers | 沿用主樹 E24 規則；滿包消耗寶箱 要改（H1-H3＋F1）；機率和依點擊寶箱選池先留 | IAF：STATUS 的使用者路徑；repro 寫死了 D:/Download/remake | 修正後沒跑 Duty checks；第二次點已開的寶箱實機沒量 |
| sys-retainers | 接（雇員探索 976 列中 176 列開放）；Codex rules.patch 要改；隨機探索、物品轉移先留 | I | 雇員容器轉移流程沒有文件（錯誤的 container id 會讓用戶端當掉） |
| sys-emotes | 接 3（278 列目錄、任務情感動作交叉核對、CT500 日誌）／要改 0／先留 5 | I | UnlockLink 的意義和取消封包 OPEN |
| sys-collections | 接 1（探索筆記 340 列）；樂譜由商城支線負責，先留 2 | I | 位置半徑判定可能比原版嚴；實機封包沒量 |
| sys-treasure-hunt | 接 4／要改 3／先留 5；G1 地圖 45 個點均勻抽、3D 30 m 內挖掘 | IAF：H2 的 `GetQuestSnapshot` 要接 RuleException；HEAD 註記要更新 | 寶箱生成和開箱封包、寶箱內容在本機沒資料；66747 不在 playable |
| sys-beast-tribes | Codex tribe.py 要改，改用 BeastTribeHost.cs（OF_TRIBE）；19 族 9 階、每日 12 條接 | I | 每日重置時刻、每族上限 OPEN；任何友好部族任務都還不可玩 |
| sys-hunts | 接 3（全資料片懸賞表、ARR 日／週懸賞規則 HuntBills.cs）；FATE 標記、精英先留 | I | 精英怪沒有生成群；獎勵貨幣 id OPEN；日／週共用同一個 Period（nit） |
| sys-blue-mage | 接 4（124 招目錄、先目擊後擊殺、24 個啟用招）；敵人與招式配對留空 | I | 本機沒有敵人到招式的連結；學習機率未知 |
| sys-npc | 要改 1（美容和改名兩段式交易）／先留 3 | I (摘) | 美容師傳喚鈴事件、費用、可選髮型都不存在 |
| sys-mail | 接 1（只是註記）／先留 4；現由 adapt-mail 取代 | I (摘)，只有 STATUS | RequestMailbox 的 opcode 還沒認出來 |
| sys-market | 接 0／先留 5；現由 adapt-market 取代 | H | 市場板封包沒有版面；擁有者已決定做 NPC 模擬（見第 0 節第 3 點） |

### 1.2 資料片類與 2.0 收尾

| 支線 | 決定 | 審查 | 首要阻擋 |
|---|---|---|---|
| hw-duties | 接 9／要改 2（CFC 60 撞鍵、Codex 03-duty-results）／先留 7 | I | 沒有實機死亡紀錄；DutyQuestResults 只用 CFC 當鍵；replay 早一階段 |
| hw-jobs | 任務：接 0／要改 2（67213、67227）／先留 154；技能 135 列 | I | 前置任務沒提供；scene 次序；Lv 上限 50 |
| hw-currents | 接 1（50 個風脈：30 任務＋20 野外）／要改 1（set 19 門檻改 70058）／先留 4 | I (摘) | 397-402 不在旅行目錄，也沒有 NPC 資料 |
| hw-optional | 144 條：接 0／要改 35／先留 109；只卡 scene 的 2 條（69493、67924） | IAF：刪掉 67645、67646、67659 三個鏡像檔 | 領地 NPC 資料、scene dispatch |
| sb-duties | 接 8（6 迷宮＋239、537 兩個討伐戰）／先留 3 held＋1 open＋CFC 59 跨片＋15 個單人戰；Codex 要改 | I | 多本體的最終死亡判定；replay 早一階段 |
| sb-jobs | 150 條：接 0／要改 3（67962、68107、68459）／先留 147；技能 112 列 | I | 職業沒有建模、不提供轉職；Lv 上限；scene |
| sb-currents | 接 2（54 個風脈、每區 9 個全完成規則當 INFERRED 參考）／要改 1／先留 5 | I (摘) | 六個領地不在旅行目錄；風脈泉互動（eobj-interact）沒開 |
| sb-optional | 430 條：0 條登記；20 條 inert 草稿（接）；410 條先留 | I | 領地、能力、scene-map；Lv61+ 的 EXP 表沒有併入 |
| shb-duties | 接 11／先留 4 held＋7 單人＋4 野外 QB；Codex 要改 1 | I | 有雙本體的討伐戰沒綁定；duties 不在 check_enemy_names 的範圍內 |
| shb-jobs | 59 條（職業 35＋職能 24）：接 0／要改 4／先留 55；17 職技能表 | I | 能力沒開（eobj 48、event-action 41）；前置任務沒提供 |
| shb-currents | 接 1（54 個風脈）／要改 1（解鎖規則只是提案）／先留 2 | I (摘) | 813-818 不在旅行目錄；提案用了 66060 |
| shb-optional | 570 條：接 0／要改 12／先留 558 | I | scene-map 0/570；80 個領地沒有 NPC 資料 |
| ew-duties | 接 16／要改 1（Codex）／先留 10（783、785 和 8 個單人戰） | I | 783 三本體、785 雙本體；沒有死亡紀錄 |
| ew-jobs | 接 1（技能表）／要改 3（整合用程式：CategoryJobs、ClassJobRequired 等）／先留 46（全部任務） | I | 46 條全都沒有職業門檻檢查；scene；領地 |
| ew-currents | 接 1（54 個風脈）／要改 1（提案）／先留 2 | I (摘) | 956-961 不在旅行目錄 |
| ew-optional | 170 條：接 3（70200、70201、70185，草稿，需前置）／要改 66／先留 101 | I (摘)；審查摘要稱全部 `enabled:false` | 962/963/957/819/956 的領地 NPC 資料（卡 157 條） |
| dt-duties | 接 11／要改 2（Codex、hw/sb 的 replay）／先留 8（831、995、984 和 5 個單人戰） | I | 雙本體和雙名稱列；沒有死亡紀錄 |
| dt-jobs | 47 條：接 0／要改 7／先留 40；技能 180 列 | I | 只剩職能任務；scene；任務戰 |
| dt-currents | 接 2（90 個風脈：30 任務＋60 野外，與 flight-e17 一致）／要改 1／先留 2 | I | 1187-1192 不在旅行目錄 |
| dt-optional | 371 條：接 0／要改 3（與 dt-jobs 重疊，以 jobs 為準）／先留 368 | I (摘) | 371 條全部沒有 scene dispatch；360 條的領地沒提供 |
| arr-post | 接 6／要改 2（65963 歸屬、66711 規則）／先留 5／範圍外 1；80 站中 37 條已安裝、39 條 OPEN | I（合入時拿掉 65963） | 66711 多目標 qty 0 的對話規則（現存錯誤） |

## 2. Claude 支線與 Codex 提案並存時選哪一版

| 主題 | 採用 | 不採用（處理方式） |
|---|---|---|
| 成就 | c5-sys-achievements（門檻由資料決定） | Codex AchievementBook（要改） |
| 天氣 | 主樹 weather_front＋本支線的副本天氣 | Codex Forecast.update 自擲天氣（拒絕） |
| 陸行鳥同伴 | c5-sys-chocobo-companion | Codex buddy.patch（要改，不合入） |
| 大國防聯軍 | open-grand-company gc_rules＋本支線的兌換清單 | Codex company.py（要改） |
| FATE | c5-sys-fates FateSession.cs（規則唯一）＋fate-1/2 的位置資料 | Codex fates.py（先留）、sample.json（要改） |
| 釣魚 | c5-sys-fishing 的資料（沒有規則） | Codex Cast（要改） |
| 投影 | c5-sys-glamour 的顯示欄位（沒有規則） | Codex Dresser（要改） |
| 理符 | LeveJournal.cs＋open-levequest 資料 | Codex leves.py、leves.patch |
| 戰利品寶箱 | 主樹 E24 規則＋滿包修正 | Codex loot.py |
| 雇員 | c5-sys-retainers 修正版 | Codex rules.patch（要改）、round25-staff |
| 情感動作 | 主樹 QuestRules.Emote | Codex rules.patch（先留） |
| 樂譜／收藏 | 商城支線（樂譜）＋本支線（探索筆記） | Codex use_roll（先留） |
| 寶物地圖 | TreasureHuntHost | Codex MapHunt（被取代） |
| 友好部族 | BeastTribeHost.cs | Codex tribe.py（要改） |
| 怪物懸賞 | HuntBills.cs | Codex hunts（要改） |
| 青魔法師 | BlueMageBook.cs | Codex rules.patch（要改） |
| 美容／改名 | e27_npc_service.py（從 Codex 的概念改寫） | Codex 原碼 |
| 郵件 | adapt-mail（擁有者決定的改編）；主樹 Mailbox 繼續管商城信 | Codex Inbox（先留） |
| 市場 | adapt-market（NPC 模擬，改編） | Codex market.py（先留） |
| 各資料片副本 | c5-*-duties | Codex 03-duty-results、sb-base/duties、shb/ew/dt duty-results（`bosses:[]`，被取代） |
| 各資料片職業任務 | c5-*-jobs 的清單 | Codex job-quests（同 id 不合入；只有 67645/67646/67659 歸 job-quests） |
| 風脈 | c5-*-currents 的資料 | Codex flight-currents.patch（先留，當規則線索） |
| 支線任務 | c5-*-optional | Codex sb optional-quests（要改，不合入） |
| 2.0 收尾 | 各 msq 支線 | Codex FiveSages.cs（先留） |

## 3. 各資料片狀態（全部 inert，可玩數都是 0）

「已實作」在各 jobs 支線的定義不同，所以不加總。

| 資料片 | 副本（接／未定） | 職業任務 | 規則還沒實作的技能 | 風脈資料 | 支線任務 |
|---|---|---|---|---|---|
| HW 蒼天 | 接 9；未定 7（86、169、88、141、三個單人戰），CFC 60 要改 | 166 條，可接 0，要改 2 | 135 列中 120 列沒有（有 15 列在 catalog 或 kit 裡） | 50 個（set 1-6，397-402） | 144 條：要改 35，先留 109 |
| SB 紅蓮 | 接 8；未定 3 held＋1 open＋CFC 59＋15 個單人戰 | 150 條，可接 0，要改 3 | 112 列中 106 列沒有（WAR 2 列、BLM 4 列有） | 54 個（set 7-12） | 430 條：20 條草稿，410 條先留 |
| ShB 漆黑 | 接 11；未定 4 held＋7 單人＋4 野外 QB | 59 條，可接 0，要改 4 | 主表 91 列中 87 列沒有；相關列 53 列中 52 列沒有 | 54 個（set 13-18，813-818） | 570 條：要改 12，先留 558 |
| EW 曉月 | 接 16；未定 10（783、785 和 8 個單人戰） | 46 條（只有職能任務和 SGE/RPR），全部先留 | 94 列：只有 BLM 4 列是 rotation 資料，40 列 curated-only，50 列 research-only | 54 個（set 20-25，956-961） | 170 條：接 3，要改 66，先留 101 |
| DT 金曦 | 接 11；未定 8（831、995、984 和 5 個單人戰） | 47 條，可接 0，要改 7 | 180 列全部沒有 | 90 個（set 26-31，1187-1192） | 371 條：要改 3（與 jobs 重疊），先留 368 |

所有資料片共通的阻擋：
- 領地沒進旅行目錄，也沒有 NPC 資料；
- 非主線任務沒有 scene dispatch；
- 等級上限 50（`MAX_LEVEL`）；
- 職業模型和職業門檻（CategoryJobs、ClassJobRequired）；
- 任務戰和 eobj-interact 能力沒開；
- 副本最終死亡判定沒有實機紀錄；
- Combat 規則還沒實作技能，自動循環模型也只到 SCH。

## 4. 等擁有者決定的事項（目前採保守預設）

**已由擁有者決定，支線的預設已過時：**
- 郵件：只做系統和 NPC 來信，不做玩家互寄，交給 adapt-mail。
- 市場：做 NPC 模擬交易板，標示改編、預設關閉，交給 adapt-market。
- 製作採集照原版：c5-sys-fishing 的「不在範圍」作廢，改為等封包。
- 副本人數照原版，缺額由招募的 AI 隊友補。這和各 duties 支線「8 人討伐戰用依職能的通用 AI」的預設一致。範圍做到 7.3。

**仍待決定（括號內是目前預設）：**
1. 飛行解鎖規則：每區所有風脈都完成（不接線）；24 條左右的非主線風脈任務是否要先存在（要）；66060 是否全面改成 70058（不套用，但建議改）。
2. 副本的物品等級要求和等級同步（記錄，不強制）；只有 AkuTrack 佐證的本體（不登記）。
3. 65963 用 msq2x-255 的重新對應（登記）；66711 多目標對話（方案 A）。
4. 戰利品已擁有的唯一物品要不要跳過（不跳過，和原版一樣）；依點擊的寶箱選池（不改）。
5. 青魔法師：誰挑 24 個啟用招（不自動）；同伴可不可以是 BLU（不可以）；學習機率（不設）；假面狂歡是否在範圍內（不在）。
6. 陸行鳥：副本內不能召喚；已招募隊友時不能召喚；「離開」會清掉剩餘時間。
7. FATE：同伴的貢獻記錄但分配未定；沒有等級同步，也沒有獎勵。
8. 大國防聯軍：晉升關閉（網路參考顯示費用取「離開的那一階」的列，等確認）；不能轉隊。
9. 理符：配給券不套用；低於等級不能接；放棄不退還；沒有 EXP。
10. 友好部族：15 UTC 重置；沒有每族上限；升階時進度條歸零；前一天沒完成會擋住所有部族；整體關閉。
11. 寶物地圖：45 點均勻抽；3D 30 m；只做 G1 單人；66747 不由本支線加入。
12. 投影：照原版消耗幻象棱晶；投影範本和投影櫃不排在 2.0 之前。
13. 成就：不回溯補記；物品獎勵暫存不發。
14. 副本天氣：預設關閉，等實機看過再說。
15. 雇員：沒有市場出售；隨機探索關閉。
16. 範圍：天佑女王（Bozja）、伊甸、蜃景幻界新月島、阿卡狄亞和 Vana'diel 系列（先留，關閉）；VPR、PCT 從 Lv80 開始（關閉）；ShB 和 DT 的技能先導入哪些（不導入）；quest-exp 61-70 是否併入（不併）。

## 5. 2.0 之後建議的合入順序（工程推論，不是擁有者的決定）

1. **先修 2.0 已安裝內容的共用規則**：
   - 66711 多目標 qty 0 的對話規則；
   - loot-coffers 的滿包修正（H1-H3＋F1）。合入後要重建並跑 Duty checks。
   - 合 c5-arr-post，並拿掉 65963。
2. **處理 5 條 IAF 的小修**，一次合入所有只有資料的 inert 支線（20 條資料片類＋achievements、collections、emotes、fishing、retainers 的資料）。合入後跑 check_enemy_names.py 和各支線的檢查器。
3. **一次改好共用的前置**：
   - `DutyQuestResults` 改用 (cfc, quest) 當鍵，並統一 hw/sb 的 replay；
   - 在 work/e14/run-suites.sh 的 unset 清單一次加入所有新開關：OF_E27_*、OF_TRIBE、OF_TREASURE_HUNT、OF_COLLECTIONS、OF_ADAPT_MAIL*；
   - c5-hw-currents 的 H1（改成 70058）。
4. **2.0 範圍內的系統**：
   - open-grand-company，之後 c5-sys-grand-company（入隊 66219-21 屬於 2.0 主線）；
   - 理符、ARR 懸賞、FATE（含 fate-1/2）、陸行鳥同伴（66698）、寶物地圖 G1、ARR 友好部族、副本天氣；
   - adapt-mail、adapt-market、adapt-crafting-gathering（這三條要先補審查或修正）。
5. **開放 HW 的前置**：
   - 397-402 的領地 NPC 資料，以及旅行目錄；
   - 等級上限提到 60；
   - 職業模型（MCH/DRK/AST）和職業門檻；
   - 非主線的 scene dispatch；
   - 任務戰和 eobj-interact 能力；
   - 副本死亡紀錄的實機量測；
   - Combat 補上 120 個技能。
6. **之後依 SB → ShB → EW → DT 的順序重複第 5 步**。每個資料片都先補領地資料和旅行目錄，再處理職業和 scene。

## 6. 最先要做的五件事

1. 修 66711 的共用對話規則，並套用 loot-coffers 的修正，再跑 Duty checks。
2. 統一 `DutyQuestResults` 的 (cfc, quest) 鍵和 hw/sb 的 replay，把三條風脈提案的 66060 改成 70058。
3. 修好 5 條 IAF；為 8 條沒有審查的支線，以及 adapt-mail、adapt-market 補審查。
4. 重跑 `git apply --check` 後，批次合入 inert 支線，並跑 check_enemy_names.py 和各支線的檢查器。
5. 照順序接上 open-grand-company 和 c5-sys-grand-company，以及理符、懸賞、FATE 等 2.0 系統，並在實機上量測。
