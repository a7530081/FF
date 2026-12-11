# 官方職業指南（台服官網）對照與取得條件稽核

狀態：2026-12-05。這是參考資料與資料稽核，沒有改動 `src/`、catalog、curated 或 strategies，也沒有實機驗證。

## 1. 方法

- **來源**：台服官網職業指南，每個職業一頁，格式 `https://www.ffxiv.com.tw/web/intro/guide/battle/<slug>/`。22 頁（21 個一般職業含 SCH／SMN，另加青魔道士）。基礎職業（劍術士、格鬥士等）沒有自己的頁面，它們的技能出現在對應職業頁，以「學習條件」欄的職業圖示（如「劍術士」）區分。頁面內容以 Lv100 顯示。PvP 區塊不處理。
- **抓取**：2026-12-05 依序抓取、每頁間隔 1.5 秒、通用 User-Agent、不帶任何個人資料。原始 HTML 存於 `work/official_guide/raw/`（僅本機，不入 Git），抓取紀錄在 `work/official_guide/fetch-log.json`。
- **解析**：`tools/job_audit/parse_official_guide.py` → `data/jobs/reference/official-guide/<job>.json` 與 `index.json`。每個技能／特性保留 TC 名稱、等級、取得方式、種類、詠唱、冷卻、MP、距離、範圍、效果文字、頁面圖示相對路徑。取得方式照頁面註記轉成固定值：`level`（無註記）、`class-quest`（註記「透過職業任務獲得」）、`job-quest`（註記「透過特職任務獲得」）；另有 1 筆註記「前提任務」，已原樣保留於 `acquisitionNote`。量譜／介面區段只存文字與圖片網址（沒有下載圖片；介面圖必須來自本機安裝檔）。
- **對照**：`tools/job_audit/audit_official_guide.py`，比對 `data/jobs/generated/<job>/{actions,traits}.json`（本機 TC sheet）。以名稱配對，同名時以等級區分。名稱用 NFKC 與兩個字形變體（残→殘、隠→隱）正規化後仍配不上的，再到完整 Action sheet 以名稱＋等級查找。數值比較：種類、詠唱、冷卻、MP（type 3 ×100）、距離（sheet 為 -1 的武器射程略過）、範圍、威力（頁面與本機 Lv100 區間文字中所有「威力：N」）。**本機 sheet 為準**，差異都記錄雙方數值。
- **取得稽核**：頁面標為任務取得的技能，用 sheet `Action.UnlockLink`（generated `sheet.unlockQuest`）綁定實際任務列，名稱取自 Quest sheet。再對照我方資料：catalog `abilities[].requiredQuestId`（`catalog-manifest.json` 列出的 8 個檔）、curated draftPool／kit levelBindings、`job-promotions.json` 與各 catalog 的 `jobs[].requiredUnlocks`、`job-quests.json`。引擎只依 `AbilityDefinition.RequiredQuestId`（旗標 `jobquest.<id>`）把技能擋在任務之後（`RunService.PermanentlyEligible`），所以「沒有 requiredQuestId」即「沒有閘門」。技能的 job 若其 `requiredUnlocks` 已含該任務（升職任務），判為「升職任務已涵蓋」。
- 輸出：`data/jobs/reference/acquisition-audit.json`（逐列判定）、`data/jobs/reference/official-guide-crosscheck.json`（對照差異）。重跑：先 `parse_official_guide.py`，再 `audit_official_guide.py`，再 `make_official_guide_doc.py`。

## 2. 涵蓋範圍

| 職業 | 頁面 | Last Update | 專用技能 | 職能技能 | 特性 | 職能特性 | 頁面標任務的技能 | 量譜／介面區段 |
|---|---|---|---|---|---|---|---|---|
| PLD 騎士 | paladin | 2026/09/29 | 39 | 7 | 20 | 2 | 11 | 2 |
| WAR 戰士 | warrior | 2026/09/29 | 33 | 7 | 19 | 2 | 11 | 2 |
| DRK 暗黑騎士 | darkknight | 2026/09/29 | 35 | 7 | 13 | 2 | 10 | 3 |
| GNB 絕槍戰士 | gunbreaker | 2026/09/29 | 38 | 7 | 14 | 2 | 1 | 2 |
| WHM 白魔道士 | whitemage | 2026/09/29 | 36 | 6 | 21 | 1 | 12 | 2 |
| SCH 學者 | scholar | 2026/09/29 | 41 | 6 | 16 | 1 | 10 | 3 |
| AST 占星術師 | astrologian | 2026/09/29 | 40 | 6 | 20 | 1 | 6 | 2 |
| SGE 賢者 | sage | 2026/09/29 | 40 | 6 | 16 | 1 | 1 | 3 |
| MNK 武僧 | monk | 2026/09/29 | 41 | 6 | 19 | 2 | 10 | 3 |
| DRG 龍騎士 | dragoon | 2026/09/29 | 33 | 6 | 13 | 2 | 12 | 2 |
| NIN 忍者 | ninja | 2026/09/29 | 33 | 6 | 19 | 2 | 11 | 3 |
| SAM 武士 | samurai | 2026/09/29 | 30 | 6 | 15 | 2 | 2 | 4 |
| RPR 奪魂者 | reaper | 2026/09/29 | 38 | 6 | 14 | 2 | 1 | 4 |
| VPR 毒蛇劍士 | viper | 2026/09/29 | 45 | 6 | 13 | 2 | 0 | 3 |
| BRD 吟遊詩人 | bard | 2026/09/29 | 34 | 6 | 22 | 1 | 12 | 2 |
| MCH 機工士 | machinist | 2026/09/29 | 39 | 6 | 21 | 1 | 10 | 2 |
| DNC 舞者 | dancer | 2026/09/29 | 31 | 6 | 16 | 1 | 1 | 3 |
| BLM 黑魔道士 | blackmage | 2026/09/29 | 34 | 5 | 23 | 2 | 11 | 3 |
| SMN 召喚士 | summoner | 2026/09/29 | 79 | 5 | 25 | 2 | 11 | 3 |
| RDM 赤魔道士 | redmage | 2026/09/29 | 43 | 5 | 17 | 2 | 2 | 2 |
| PCT 繪靈法師 | pictomancer | 2026/09/29 | 43 | 5 | 16 | 2 | 0 | 5 |
| BLU 青魔道士 | bluemage | （無技能表） | 0 | 0 | 0 | 0 | 0 | 0 |

頁面 Last Update 都是 2026/09/29（PvP 區塊 2026/11/17，不處理）。本機 TC 用戶端為 2026.11.05，因此頁面可能略舊於本機 sheet。SMN 頁含巨龍／不死鳥等形態技能，因此技能數特別多；SCH／SMN 另有召喚獸技能表、AST 有奧秘卡表、NIN／SAM／DNC 有忍術／居合術／舞步表，這些放在 JSON 的 `extraTables`（只有帶等級的列進入稽核）。

## 3. 重點結論

- 頁面標任務取得的專用技能共 145 個（職能技能沒有任何任務條件），全部都能在本機 sheet 綁到實際任務列；**沒有 unbound**。頁面與 sheet 的任務標記相符：頁面標任務的技能，sheet 都有 `UnlockLink`。反方向 sheet 有任務但頁面沒標的另有 39 個（多為替換／變化形態，其任務與母技能相同，例如忍術、鬥魂旋風腳、虛無收割），已列入各職業表。
- 稽核涵蓋的任務取得技能共 184 個：未實作 147、**缺閘門 32**、正確 5。沒有任何「等級錯誤」與「任務錯誤」。
- 已實作的 10 個職業中，缺閘門的技能見第 4 節總表與第 5 節各表。其中真正可補的做法：在對應 catalog ability 加 `requiredQuestId`，並把該任務加進 `job-quests.json`（目前 20 筆 class／1 筆 job 之外，多數 job quest 不在專案任務資料裡，補閘門前必須先有可玩任務，否則技能永遠無法解鎖）。
- 頁面有 1 筆註記「前提任務」（DRK 腐穢黑暗 Lv86），不是 class／job 任務標記，原樣保留。
- 頁面特性有 33 項標任務取得；我方資料沒有特性層級的任務閘門欄位，所以特性只記錄不判定。

## 4. 缺閘門總表（已實作但沒有 requiredQuestId）

| 職業 | 技能 | Lv | 任務 | 任務在 job-quests.json |
|---|---|---|---|---|
| GLA | 投盾 | 15 | 65798 箭雨中的勝機 | 在（class） |
| MRD | 飛斧 | 15 | 65852 斧刃之聲 | 在（class） |
| MRD | 秘銀暴風 | 40 | 66587 原始熔岩 | 不在 |
| ARC | 風蝕箭 | 30 | 65612 毫無迷惘的眼瞳 | 在（class） |
| ARC | 軍神的讚美歌 | 40 | 66623 光陰神的境地 | 不在 |
| CNJ | 中療傷 | 30 | 65977 領悟自然 | 在（class） |
| THM | 崩潰 | 15 | 65886 狂猛之危 | 在（class） |
| THM | 魔法護盾 | 30 | 65889 膽小之人的勇氣 | 在（class） |
| PLD | 盾陣 | 35 | 66592 敬仰的背影 | 不在 |
| PLD | 日珥斬 | 40 | 66593 失望、憤怒、責任 | 不在 |
| PLD | 神聖領域 | 50 | 66596 高舉騎士的聖劍 | 不在 |
| WAR | 原初之魂 | 35 | 66586 破壁 | 不在 |
| WAR | 鋼鐵旋風 | 45 | 66589 較量 | 不在 |
| WAR | 戰嚎 | 50 | 66590 頂級戰士 | 不在 |
| BRD | 死亡箭雨 | 45 | 66624 罪孽深重的愚者 | 不在 |
| BRD | 戰鬥之聲 | 50 | 66626 生命的讚歌 | 不在 |
| BRD | 放浪神的小步舞曲 | 52 | 67250 詩人的風情 | 不在 |
| BRD | 九天連箭 | 54 | 67251 風雪中的悲歌 | 不在 |
| BRD | 側風誘導箭 | 60 | 67254 終焉的戰歌 | 不在 |
| WHM | 再生 | 35 | 66616 森林的哀嘆 | 不在 |
| WHM | 大療傷 | 40 | 66617 角尊的榮譽 | 不在 |
| WHM | 神聖 | 45 | 66619 惡徒的報應 | 不在 |
| WHM | 天賜祝福 | 50 | 66620 鎮撫的儀式 | 不在 |
| BLM | 大暴雪 | 35 | 66610 預言的時刻，獻祭的鮮血 | 不在 |
| BLM | 冰寒 | 40 | 66611 他鄉的知己，異族的友人 | 不在 |
| BLM | 大雷電 | 45 | 66612 勸誘的迷霧，陰沉的門扉 | 不在 |
| BLM | 火光 | 50 | 66614 黑魔的引導，法師的真實 | 不在 |
| BLM | 黑魔紋 | 52 | 67215 意外的行程，懲惡的法師 | 不在 |
| BLM | 超暴雪 | 58 | 67218 魯莽的制裁，正義的光輝 | 不在 |
| BLM | 超火焰 | 60 | 67219 破壞的烈焰，治癒的清流 | 不在 |
| BLM | 穢濁 | 70 | 68128 通向未來的記憶 | 不在 |
| BLM | 魔紋重置 | 96 | 67215 意外的行程，懲惡的法師 | 不在 |

## 5. 各職業任務取得表（只列有任務條件的專用技能）

欄位：頁面＝頁面註記（class-quest／job-quest／無註記但 sheet 有任務，記為 sheet-only）；任務＝sheet `UnlockLink` 對應的 Quest 列；專案任務資料＝是否在 `job-quests.json`；目前閘門＝我方 catalog 的 requiredQuestId。

### GLA 劍術士

專用技能 11（頁面）、特性 1、任務取得技能 1（頁面標 1）、unbound 0、已實作 10。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 投盾 | 15 | class-quest | 65798 箭雨中的勝機 | 在（class） | 無 requiredQuestId | missing gate |

### PGL 格鬥士

專用技能 10（頁面）、特性 2、任務取得技能 2（頁面標 1）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 鐵山靠 | 15 | class-quest | 66094 鬥魂不再 | 在（class） | 未實作 | not implemented |
| 鐵山鬥氣 | 15 | sheet-only | 66094 鬥魂不再 | 在（class） | 未實作 | not implemented |

### MRD 斧術士

專用技能 12（頁面）、特性 1、任務取得技能 3（頁面標 3）、unbound 0、已實作 10。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 飛斧 | 15 | class-quest | 65852 斧刃之聲 | 在（class） | 無 requiredQuestId | missing gate |
| 戰慄 | 30 | class-quest | 65855 斬斷宿怨之日 | 在（class） | 未實作 | not implemented |
| 秘銀暴風 | 40 | job-quest | 66587 原始熔岩 | 不在 | 無 requiredQuestId | missing gate |

### LNC 槍術士

專用技能 8（頁面）、特性 0、任務取得技能 2（頁面標 2）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 貫穿尖 | 15 | class-quest | 65591 實力的證明 | 在（class） | 未實作 | not implemented |
| 猛槍 | 30 | class-quest | 65975 勇氣的證明 | 在（class） | 未實作 | not implemented |

### ARC 弓術士

專用技能 11（頁面）、特性 4、任務取得技能 3（頁面標 3）、unbound 0、已實作 10。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 後躍射擊 | 15 | class-quest | 65604 西爾瓦爾的弓術訓練 | 在（class） | 未實作 | not implemented |
| 風蝕箭 | 30 | class-quest | 65612 毫無迷惘的眼瞳 | 在（class） | 無 requiredQuestId | missing gate |
| 軍神的讚美歌 | 40 | job-quest | 66623 光陰神的境地 | 不在 | 無 requiredQuestId | missing gate |

### CNJ 幻術士

專用技能 9（頁面）、特性 5、任務取得技能 1（頁面標 1）、unbound 0、已實作 9。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 中療傷 | 30 | class-quest | 65977 領悟自然 | 在（class） | 無 requiredQuestId | missing gate |

### THM 咒術士

專用技能 11（頁面）、特性 6、任務取得技能 2（頁面標 2）、unbound 0、已實作 11。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 崩潰 | 15 | class-quest | 65886 狂猛之危 | 在（class） | 無 requiredQuestId | missing gate |
| 魔法護盾 | 30 | class-quest | 65889 膽小之人的勇氣 | 在（class） | 無 requiredQuestId | missing gate |

### PLD 騎士

專用技能 28（頁面）、特性 19、任務取得技能 10（頁面標 10）、unbound 0、已實作 4。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 深奧之靈 | 30 | job-quest | 66591 自由騎士的誓約 | 在（promotion） | 無 requiredQuestId（升職任務已涵蓋） | ok |
| 盾陣 | 35 | job-quest | 66592 敬仰的背影 | 不在 | 無 requiredQuestId | missing gate |
| 日珥斬 | 40 | job-quest | 66593 失望、憤怒、責任 | 不在 | 無 requiredQuestId | missing gate |
| 保護 | 45 | job-quest | 66595 各懷異心 | 不在 | 未實作 | not implemented |
| 神聖領域 | 50 | job-quest | 66596 高舉騎士的聖劍 | 不在 | 無 requiredQuestId | missing gate |
| 瀝血劍 | 54 | job-quest | 67570 心中聖劍 | 不在 | 未實作 | not implemented |
| 聖光幕簾 | 56 | job-quest | 67571 靈魂水晶 | 不在 | 未實作 | not implemented |
| 深仁厚澤 | 58 | job-quest | 67572 消滅毒蠍 | 不在 | 未實作 | not implemented |
| 王權劍 | 60 | job-quest | 67573 真正的騎士 | 不在 | 未實作 | not implemented |
| 武裝戍衛 | 70 | job-quest | 68111 為了更強 | 不在 | 未實作 | not implemented |

### MNK 武僧

專用技能 31（頁面）、特性 17、任務取得技能 15（頁面標 9）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 地烈勁 | 30 | job-quest | 66597 亡國的雷鳴 | 在（promotion） | 未實作 | not implemented |
| 輕身步法 | 35 | job-quest | 66598 藍色的戰場 | 不在 | 未實作 | not implemented |
| 空鳴拳 | 40 | job-quest | 66599 不和的旋律 | 不在 | 未實作 | not implemented |
| 空鳴鬥氣 | 40 | sheet-only | 66599 不和的旋律 | 不在 | 未實作 | not implemented |
| 四面腳 | 45 | job-quest | 66600 脈輪的波紋 | 不在 | 未實作 | not implemented |
| 震腳 | 50 | job-quest | 66602 廢王的回歸 | 不在 | 未實作 | not implemented |
| 演武 | 52 | job-quest | 67563 太陰與太陽 | 不在 | 未實作 | not implemented |
| 陰陽鬥氣 | 54 | sheet-only | 67564 杰恩茶與夏可哈 | 不在 | 未實作 | not implemented |
| 陰陽鬥氣斬 | 54 | job-quest | 67564 杰恩茶與夏可哈 | 不在 | 未實作 | not implemented |
| 必殺技 | 60 | job-quest | 67567 力量與責任 | 不在 | 未實作 | not implemented |
| 爆裂腳 | 60 | sheet-only | 67567 力量與責任 | 不在 | 未實作 | not implemented |
| 翻天腳 | 60 | sheet-only | 67567 力量與責任 | 不在 | 未實作 | not implemented |
| 蒼氣砲 | 60 | sheet-only | 67567 力量與責任 | 不在 | 未實作 | not implemented |
| 鬥魂旋風腳 | 60 | sheet-only | 67567 力量與責任 | 不在 | 未實作 | not implemented |
| 義結金蘭 | 70 | job-quest | 67966 守護之力 | 不在 | 未實作 | not implemented |

### WAR 戰士

專用技能 21（頁面）、特性 18、任務取得技能 8（頁面標 8）、unbound 0、已實作 3。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 原初之魂 | 35 | job-quest | 66586 破壁 | 不在 | 無 requiredQuestId | missing gate |
| 鋼鐵旋風 | 45 | job-quest | 66589 較量 | 不在 | 無 requiredQuestId | missing gate |
| 戰嚎 | 50 | job-quest | 66590 頂級戰士 | 不在 | 無 requiredQuestId | missing gate |
| 裂石飛環 | 54 | job-quest | 66124 追尋上古英雄 | 不在 | 未實作 | not implemented |
| 原初的直覺 | 56 | job-quest | 66132 不可測的共振 | 不在 | 未實作 | not implemented |
| 泰然自若 | 58 | job-quest | 66134 斬不斷的恐懼 | 不在 | 未實作 | not implemented |
| 地毀人亡 | 60 | job-quest | 66137 為保護一切的亂擊 | 不在 | 未實作 | not implemented |
| 原初的解放 | 70 | job-quest | 68440 燃燒吧高吉 | 不在 | 未實作 | not implemented |

### DRG 龍騎士

專用技能 25（頁面）、特性 13、任務取得技能 11（頁面標 10）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 跳躍 | 30 | job-quest | 66603 龍眼 | 在（promotion） | 未實作 | not implemented |
| 迴避跳躍 | 35 | job-quest | 66604 戰神之槍 | 不在 | 未實作 | not implemented |
| 死天槍 | 40 | job-quest | 66605 無法抹消的爪痕 | 不在 | 未實作 | not implemented |
| 龍翼滑翔 | 45 | job-quest | 66607 邪龍之聲 | 不在 | 未實作 | not implemented |
| 龍炎衝 | 50 | job-quest | 66608 蒼天之龍騎士 | 不在 | 未實作 | not implemented |
| 戰鬥連禱 | 52 | job-quest | 67226 與眾不同的力量 | 不在 | 未實作 | not implemented |
| 龍牙龍爪 | 56 | job-quest | 67229 龍騎士的使命 | 不在 | 未實作 | not implemented |
| 龍尾大迴旋 | 58 | job-quest | 67230 血染的命運 | 不在 | 未實作 | not implemented |
| 武神槍 | 60 | job-quest | 67231 誓言與槍同在 | 不在 | 未實作 | not implemented |
| 死者之岸 | 70 | job-quest | 68450 紅血之龍騎士 | 不在 | 未實作 | not implemented |
| 龍炎昇 | 92 | sheet-only | 66608 蒼天之龍騎士 | 不在 | 未實作 | not implemented |

### BRD 吟遊詩人

專用技能 23（頁面）、特性 18、任務取得技能 9（頁面標 9）、unbound 0、已實作 8。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 賢者的敘事謠 | 30 | job-quest | 66621 詩與弓交織的旋律 | 在（promotion） | 無 requiredQuestId（升職任務已涵蓋） | ok |
| 光陰神的禮讚凱歌 | 35 | job-quest | 66622 弓兵的戰歌 | 在（job） | requiredQuestId=66622 | ok |
| 死亡箭雨 | 45 | job-quest | 66624 罪孽深重的愚者 | 不在 | 無 requiredQuestId | missing gate |
| 戰鬥之聲 | 50 | job-quest | 66626 生命的讚歌 | 不在 | 無 requiredQuestId | missing gate |
| 放浪神的小步舞曲 | 52 | job-quest | 67250 詩人的風情 | 不在 | 無 requiredQuestId | missing gate |
| 九天連箭 | 54 | job-quest | 67251 風雪中的悲歌 | 不在 | 無 requiredQuestId | missing gate |
| 伶牙俐齒 | 56 | job-quest | 67252 為信仰而歌唱 | 不在 | 未實作 | not implemented |
| 側風誘導箭 | 60 | job-quest | 67254 終焉的戰歌 | 不在 | 無 requiredQuestId | missing gate |
| 輝煌箭 | 70 | job-quest | 68430 和平頌歌 | 不在 | 未實作 | not implemented |

### WHM 白魔道士

專用技能 27（頁面）、特性 16、任務取得技能 11（頁面標 11）、unbound 0、已實作 8。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 神速詠唱 | 30 | job-quest | 66615 偉人的後繼者 | 在（promotion） | 無 requiredQuestId（升職任務已涵蓋） | ok |
| 再生 | 35 | job-quest | 66616 森林的哀嘆 | 不在 | 無 requiredQuestId | missing gate |
| 大療傷 | 40 | job-quest | 66617 角尊的榮譽 | 不在 | 無 requiredQuestId | missing gate |
| 神聖 | 45 | job-quest | 66619 惡徒的報應 | 不在 | 無 requiredQuestId | missing gate |
| 天賜祝福 | 50 | job-quest | 66620 鎮撫的儀式 | 不在 | 無 requiredQuestId | missing gate |
| 庇護所 | 52 | job-quest | 67256 踏上淨化之旅 | 不在 | 未實作 | not implemented |
| 大巨岩 | 54 | job-quest | 67257 收集龍屍的女性 | 不在 | 未實作 | not implemented |
| 法令 | 56 | job-quest | 67258 蠢蠢欲動的污穢 | 不在 | 未實作 | not implemented |
| 無中生有 | 58 | job-quest | 67259 否定我的人 | 不在 | 未實作 | not implemented |
| 神名 | 60 | job-quest | 67261 治癒之手 | 不在 | 未實作 | not implemented |
| 全大赦 | 70 | job-quest | 67954 角尊的寶貝 | 不在 | 未實作 | not implemented |

### BLM 黑魔道士

專用技能 23（頁面）、特性 17、任務取得技能 10（頁面標 9）、unbound 0、已實作 23。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 魔泉 | 30 | job-quest | 66609 罪人的低語，命運的神諭 | 在（promotion） | 無 requiredQuestId（升職任務已涵蓋） | ok |
| 大暴雪 | 35 | job-quest | 66610 預言的時刻，獻祭的鮮血 | 不在 | 無 requiredQuestId | missing gate |
| 冰寒 | 40 | job-quest | 66611 他鄉的知己，異族的友人 | 不在 | 無 requiredQuestId | missing gate |
| 大雷電 | 45 | job-quest | 66612 勸誘的迷霧，陰沉的門扉 | 不在 | 無 requiredQuestId | missing gate |
| 火光 | 50 | job-quest | 66614 黑魔的引導，法師的真實 | 不在 | 無 requiredQuestId | missing gate |
| 黑魔紋 | 52 | job-quest | 67215 意外的行程，懲惡的法師 | 不在 | 無 requiredQuestId | missing gate |
| 超暴雪 | 58 | job-quest | 67218 魯莽的制裁，正義的光輝 | 不在 | 無 requiredQuestId | missing gate |
| 超火焰 | 60 | job-quest | 67219 破壞的烈焰，治癒的清流 | 不在 | 無 requiredQuestId | missing gate |
| 穢濁 | 70 | job-quest | 68128 通向未來的記憶 | 不在 | 無 requiredQuestId | missing gate |
| 魔紋重置 | 96 | sheet-only | 67215 意外的行程，懲惡的法師 | 不在 | 無 requiredQuestId | missing gate |

### ACN 巴術士

專用技能 24（頁面）、特性 5、任務取得技能 6（頁面標 2）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 黃寶石召喚 | 15 | class-quest | 66639 黃玉的魔紋 | 在（class） | 未實作 | not implemented |
| 黃寶石毀滅 | 15 | sheet-only | 66639 黃玉的魔紋 | 在（class） | 未實作 | not implemented |
| 中毀滅 | 30 | class-quest | 65997 巴術最高級命題的證明 | 在（class） | 未實作 | not implemented |
| 紅寶石中毀滅 | 30 | sheet-only | 65997 巴術最高級命題的證明 | 在（class） | 未實作 | not implemented |
| 綠寶石中毀滅 | 30 | sheet-only | 65997 巴術最高級命題的證明 | 在（class） | 未實作 | not implemented |
| 黃寶石中毀滅 | 30 | sheet-only | 65997 巴術最高級命題的證明 | 在（class） | 未實作 | not implemented |

### SMN 召喚士

專用技能 55（頁面）、特性 20、任務取得技能 18（頁面標 9）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 火神召喚 | 30 | job-quest | 66627 業火的召喚 | 在（promotion） | 未實作 | not implemented |
| 土神召喚 | 35 | job-quest | 66628 大地的召喚 | 不在 | 未實作 | not implemented |
| 痛苦火光 | 40 | job-quest | 66629 黑色召喚士的暗影 | 不在 | 未實作 | not implemented |
| 風神召喚 | 45 | job-quest | 66631 烈風的召喚 | 不在 | 未實作 | not implemented |
| 能量抽取 | 52 | job-quest | 67637 究明事實 | 不在 | 未實作 | not implemented |
| 大毀滅 | 54 | job-quest | 67638 追尋真相 | 不在 | 未實作 | not implemented |
| 紅寶石大毀滅 | 54 | sheet-only | 67638 追尋真相 | 不在 | 未實作 | not implemented |
| 綠寶石大毀滅 | 54 | sheet-only | 67638 追尋真相 | 不在 | 未實作 | not implemented |
| 黃寶石大毀滅 | 54 | sheet-only | 67638 追尋真相 | 不在 | 未實作 | not implemented |
| 星極火光 | 58 | sheet-only | 67640 召喚遠古之力 | 不在 | 未實作 | not implemented |
| 星極脈衝 | 58 | sheet-only | 67640 召喚遠古之力 | 不在 | 未實作 | not implemented |
| 龍神附體 | 58 | job-quest | 67640 召喚遠古之力 | 不在 | 未實作 | not implemented |
| 星極超流 | 60 | job-quest | 67641 破除黑暗，綻放光明 | 不在 | 未實作 | not implemented |
| 死星火光 | 60 | sheet-only | 67641 破除黑暗，綻放光明 | 不在 | 未實作 | not implemented |
| 死亡輪迴 | 70 | sheet-only | 68165 召喚士的使命 | 不在 | 未實作 | not implemented |
| 真龍波 | 70 | sheet-only | 68165 召喚士的使命 | 不在 | 未實作 | not implemented |
| 龍神召喚 | 70 | job-quest | 68165 召喚士的使命 | 不在 | 未實作 | not implemented |
| 龍神迸發 | 70 | sheet-only | 68165 召喚士的使命 | 不在 | 未實作 | not implemented |

### SCH 學者

專用技能 45（頁面）、特性 14、任務取得技能 12（頁面標 10）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 鼓舞激勵之策 | 30 | job-quest | 66633 被遺忘的學問 | 在（promotion） | 未實作 | not implemented |
| 士氣高揚之策 | 35 | job-quest | 66634 找回失去的記憶 | 不在 | 未實作 | not implemented |
| 生命活性法 | 45 | job-quest | 66637 軍事學治療法 | 不在 | 未實作 | not implemented |
| 野戰治療陣 | 50 | job-quest | 66638 新時代的學者 | 不在 | 未實作 | not implemented |
| 不屈不撓之策 | 52 | job-quest | 67208 封印的關鍵 | 不在 | 未實作 | not implemented |
| 氣炎法 | 54 | job-quest | 67209 魔法城邦瑪哈的陰謀 | 不在 | 未實作 | not implemented |
| 展開戰術 | 56 | job-quest | 67210 海兵之魂！ | 不在 | 未實作 | not implemented |
| 應急戰術 | 58 | job-quest | 67211 消失的大妖異 | 不在 | 未實作 | not implemented |
| 轉化 | 60 | job-quest | 67212 新時代的海兵團 | 不在 | 未實作 | not implemented |
| 乙太契約 | 70 | job-quest | 68463 穿越時空的夙願 | 不在 | 未實作 | not implemented |
| 異想的融光 | 70 | sheet-only | 68463 穿越時空的夙願 | 不在 | 未實作 | not implemented |
| 融光解除 | 70 | sheet-only | 68463 穿越時空的夙願 | 不在 | 未實作 | not implemented |

### ROG 雙劍士

專用技能 9（頁面）、特性 2、任務取得技能 2（頁面標 2）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 奪取 | 15 | class-quest | 65681 以命換金 | 在（class） | 未實作 | not implemented |
| 飛刀 | 15 | class-quest | 65680 沉默的悲鳴 | 在（class） | 未實作 | not implemented |

### NIN 忍者

專用技能 33（頁面）、特性 17、任務取得技能 17（頁面標 9）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 天之印 | 30 | job-quest | 65748 月與影 | 在（promotion） | 未實作 | not implemented |
| 忍術 | 30 | sheet-only | 65748 月與影 | 在（promotion） | 未實作 | not implemented |
| 風魔手裏劍 | 30 | sheet-only | 65748 月與影 | 在（promotion） | 未實作 | not implemented |
| 地之印 | 35 | job-quest | 65750 術與印 | 不在 | 未實作 | not implemented |
| 火遁之術 | 35 | sheet-only | 65750 術與印 | 不在 | 未實作 | not implemented |
| 雷遁之術 | 35 | sheet-only | 65750 術與印 | 不在 | 未實作 | not implemented |
| 縮地 | 40 | job-quest | 65752 忍與盜 | 不在 | 未實作 | not implemented |
| 人之印 | 45 | job-quest | 65768 攻與守 | 不在 | 未實作 | not implemented |
| 冰遁之術 | 45 | sheet-only | 65768 攻與守 | 不在 | 未實作 | not implemented |
| 土遁之術 | 45 | sheet-only | 65768 攻與守 | 不在 | 未實作 | not implemented |
| 水遁之術 | 45 | sheet-only | 65768 攻與守 | 不在 | 未實作 | not implemented |
| 風遁之術 | 45 | sheet-only | 65768 攻與守 | 不在 | 未實作 | not implemented |
| 活殺自在 | 50 | job-quest | 65770 師與徒 | 不在 | 未實作 | not implemented |
| 八卦無刃殺 | 52 | job-quest | 67220 國與寶 | 不在 | 未實作 | not implemented |
| 強甲破點突 | 54 | job-quest | 67221 追與逃 | 不在 | 未實作 | not implemented |
| 夢幻三段 | 56 | job-quest | 67222 冰與命 | 不在 | 未實作 | not implemented |
| 天地人 | 70 | job-quest | 68488 影隱忍法帖 | 不在 | 未實作 | not implemented |

### MCH 機工士

專用技能 39（頁面）、特性 21、任務取得技能 10（頁面標 10）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 超荷 | 30 | job-quest | 67233 教官的考驗 | 不在 | 未實作 | not implemented |
| 高熱衝擊波 | 35 | job-quest | 67234 兵器研發 | 不在 | 未實作 | not implemented |
| 車型浮游砲塔 | 40 | job-quest | 67235 機械夥伴 | 不在 | 未實作 | not implemented |
| 跳彈射擊 | 50 | job-quest | 67240 賭上名譽的戰鬥 | 不在 | 未實作 | not implemented |
| 自動連弩 | 52 | job-quest | 67242 崩壞！青年的理想 | 不在 | 未實作 | not implemented |
| 熱分裂彈 | 54 | job-quest | 67243 漂泊！槍手的真心 | 不在 | 未實作 | not implemented |
| 策動 | 56 | job-quest | 67244 挽回！敗者的真相 | 不在 | 未實作 | not implemented |
| 鑽頭 | 58 | job-quest | 67246 包圍！縝密的謀略 | 不在 | 未實作 | not implemented |
| 熱獨頭彈 | 60 | job-quest | 67248 瞄準！我們的未來 | 不在 | 未實作 | not implemented |
| 火焰噴射器 | 70 | job-quest | 68445 認同彼此 | 不在 | 未實作 | not implemented |

### DRK 暗黑騎士

專用技能 35（頁面）、特性 13、任務取得技能 10（頁面標 10）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 暗黑波動 | 30 | job-quest | 67590 暗黑湧動 | 不在 | 未實作 | not implemented |
| 嗜血 | 35 | job-quest | 67591 悲鳴之聲 | 不在 | 未實作 | not implemented |
| 暗黑鋒 | 40 | job-quest | 67592 英雄所向 | 不在 | 未實作 | not implemented |
| 行屍走肉 | 50 | job-quest | 67594 英雄的幻影 | 不在 | 未實作 | not implemented |
| 腐穢大地 | 52 | job-quest | 67596 騎士與少女 | 不在 | 未實作 | not implemented |
| 暗影步 | 54 | job-quest | 67597 巨大的靈魂 | 不在 | 未實作 | not implemented |
| 吸血深淵 | 56 | job-quest | 67598 真相大白 | 不在 | 未實作 | not implemented |
| 精雕怒斬 | 60 | job-quest | 67600 消逝於雲海間 | 不在 | 未實作 | not implemented |
| 至黑之夜 | 70 | job-quest | 68455 再次相見 | 不在 | 未實作 | not implemented |
| 腐穢黑暗 | 86 | prerequisite-quest | 67596 騎士與少女 | 不在 | 未實作 | not implemented |

### AST 占星術師

專用技能 40（頁面）、特性 20、任務取得技能 6（頁面標 6）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 陽星相位 | 40 | job-quest | 67551 蕾薇瓦老師的特別授課 | 不在 | 未實作 | not implemented |
| 重力 | 45 | job-quest | 67553 智慧之水瓶 | 不在 | 未實作 | not implemented |
| 星位合圖 | 50 | job-quest | 67554 蕾薇瓦老師的特別指導 | 不在 | 未實作 | not implemented |
| 災星 | 54 | job-quest | 67558 交織的命運 | 不在 | 未實作 | not implemented |
| 命運之輪 | 58 | job-quest | 67560 守護睿智之人 | 不在 | 未實作 | not implemented |
| 天星衝日 | 60 | job-quest | 67561 命運之手 | 不在 | 未實作 | not implemented |

### SAM 武士

專用技能 39（頁面）、特性 15、任務取得技能 2（頁面標 2）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 默想 | 60 | job-quest | 68101 極惡之人木枯 | 不在 | 未實作 | not implemented |
| 必殺劍・紅蓮 | 70 | job-quest | 68106 決戰龜甲島 | 不在 | 未實作 | not implemented |

### RDM 赤魔道士

專用技能 43（頁面）、特性 17、任務取得技能 2（頁面標 2）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 魔元化 | 60 | job-quest | 68118 最後的抗爭 | 不在 | 未實作 | not implemented |
| 赤神聖 | 70 | job-quest | 68123 抗爭之力 | 不在 | 未實作 | not implemented |

### BLU 青魔道士

專用技能 0（頁面）、特性 0、任務取得技能 0（頁面標 0）、unbound 0、已實作 0。

頁面沒有技能表（見第 7 節）。

### GNB 絕槍戰士

專用技能 38（頁面）、特性 14、任務取得技能 4（頁面標 1）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 撕喉 | 70 | sheet-only | 68802 真正的絕槍戰士 | 不在 | 未實作 | not implemented |
| 穿目 | 70 | sheet-only | 68802 真正的絕槍戰士 | 不在 | 未實作 | not implemented |
| 續劍 | 70 | job-quest | 68802 真正的絕槍戰士 | 不在 | 未實作 | not implemented |
| 裂膛 | 70 | sheet-only | 68802 真正的絕槍戰士 | 不在 | 未實作 | not implemented |

### DNC 舞者

專用技能 35（頁面）、特性 16、任務取得技能 2（頁面標 1）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 技巧舞步 | 70 | job-quest | 68790 最精彩的演出 | 不在 | 未實作 | not implemented |
| 技巧舞步結束 | 70 | sheet-only | 68790 最精彩的演出 | 不在 | 未實作 | not implemented |

### RPR 奪魂者

專用技能 38（頁面）、特性 14、任務取得技能 4（頁面標 1）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 交錯收割 | 80 | sheet-only | 69614 暗殺道 | 不在 | 未實作 | not implemented |
| 夜遊魂衣 | 80 | job-quest | 69614 暗殺道 | 不在 | 未實作 | not implemented |
| 虛無收割 | 80 | sheet-only | 69614 暗殺道 | 不在 | 未實作 | not implemented |
| 陰冷收割 | 80 | sheet-only | 69614 暗殺道 | 不在 | 未實作 | not implemented |

### SGE 賢者

專用技能 40（頁面）、特性 16、任務取得技能 1（頁面標 1）、unbound 0、已實作 0。

| 技能 | Lv | 頁面 | 任務（sheet） | 專案任務資料 | 目前閘門 | 判定 |
|---|---|---|---|---|---|---|
| 泛輸血 | 80 | job-quest | 69608 生命瞬逝，術道恆久 | 不在 | 未實作 | not implemented |

### VPR 毒蛇劍士

專用技能 45（頁面）、特性 13、任務取得技能 0（頁面標 0）、unbound 0、已實作 0。

沒有任務取得的技能。

### PCT 繪靈法師

專用技能 43（頁面）、特性 16、任務取得技能 0（頁面標 0）、unbound 0、已實作 0。

沒有任務取得的技能。

## 6. 本機 sheet 與頁面的差異

以下 sheet 為準。逐筆雙方數值在 `official-guide-crosscheck.json`。

| 職業 | 配對 | 頁面有 sheet 無（generated） | sheet 有頁面無 | 等級差 | 種類差 | 數值差（Lv100 特性所致／其他） | 特性：頁面獨有／sheet 獨有／等級差 |
|---|---|---|---|---|---|---|---|
| AST | 46 | 0 | 0 | 0 | 0 | 3／0 | 0／0／0 |
| BLM | 39 | 0 | 0 | 0 | 0 | 4／0 | 0／0／0 |
| BRD | 40 | 0 | 0 | 0 | 0 | 1／1 | 0／0／0 |
| DNC | 41 | 0 | 0 | 0 | 0 | 3／4 | 1／1／0 |
| DRG | 39 | 0 | 0 | 0 | 0 | 0／0 | 0／0／0 |
| DRK | 42 | 0 | 0 | 0 | 0 | 0／0 | 0／0／0 |
| GNB | 45 | 0 | 0 | 0 | 0 | 0／0 | 0／0／0 |
| MCH | 41 | 4 | 0 | 0 | 0 | 4／0 | 0／0／0 |
| MNK | 47 | 0 | 0 | 0 | 0 | 20／5 | 0／0／0 |
| NIN | 47 | 1 | 0 | 0 | 0 | 8／3 | 0／0／0 |
| PCT | 48 | 0 | 0 | 0 | 0 | 1／14 | 0／0／0 |
| PLD | 46 | 0 | 0 | 0 | 0 | 6／1 | 0／1／1 |
| RDM | 47 | 1 | 0 | 0 | 0 | 3／0 | 0／0／0 |
| RPR | 44 | 0 | 0 | 0 | 0 | 3／1 | 0／0／0 |
| SAM | 45 | 0 | 0 | 0 | 0 | 9／0 | 0／0／0 |
| SCH | 51 | 5 | 1 | 0 | 0 | 3／4 | 0／0／0 |
| SGE | 46 | 0 | 0 | 0 | 0 | 4／1 | 0／0／0 |
| SMN | 64 | 21 | 0 | 0 | 0 | 1／1 | 0／0／0 |
| VPR | 51 | 0 | 0 | 0 | 0 | 0／0 | 0／0／0 |
| WAR | 40 | 0 | 0 | 0 | 0 | 0／0 | 0／0／0 |
| WHM | 42 | 0 | 0 | 0 | 0 | 1／1 | 0／0／0 |

名稱：所有專用技能名稱在字形正規化後都能配對。頁面使用字形變體：「残影」（sheet 為「殘影」）、「葉隠」（sheet 為「葉隱」），以及特性「暗血 II」（sheet 為「暗血II」，多一個空格）。

頁面有但 generated 沒有的列（共 32，皆為 `IsPlayerAction` 為假的替換／形態技能，generated 的成員規則沒有收進來，但完整 Action sheet 有該名稱與等級，例如 25808 紅寶石毀滅 Lv6、16504 鐵臂拳 Lv80、25776 幻影野槌 Lv86）：

MCH 鐵臂拳 Lv80 (Action 16504)；MCH 滾輪衝 Lv80 (Action 17206)；MCH 打樁槍 Lv80 (Action 16503)；MCH 王室對撞機 Lv86 (Action 25787)；NIN 幻影野槌 Lv86 (Action 25776)；RDM 顯貴衝擊 Lv96 (Action 37006)；SCH 仙光的擁抱 Lv1 (Action 802)；SCH 異想的融光 Lv70 (Action 7438)；SCH 熾天的幕簾 Lv80 (Action 16548)；SCH 天使的低語 Lv80 (Action 16550)；SCH 熾天的幻光 Lv80 (Action 16551)；SMN 紅寶石毀滅 Lv6 (Action 25808)；SMN 黃寶石毀滅 Lv15 (Action 25809)；SMN 綠寶石毀滅 Lv22 (Action 25810)；SMN 紅寶石迸裂 Lv26 (Action 25814)；SMN 黃寶石迸裂 Lv26 (Action 25815)；SMN 綠寶石迸裂 Lv26 (Action 25816)；SMN 紅寶石中毀滅 Lv30 (Action 25811)；SMN 黃寶石中毀滅 Lv30 (Action 25812)；SMN 綠寶石中毀滅 Lv30 (Action 25813)；SMN 紅寶石大毀滅 Lv54 (Action 25817)；SMN 黃寶石大毀滅 Lv54 (Action 25818)；SMN 綠寶石大毀滅 Lv54 (Action 25819)；SMN 真龍波 Lv70 (Action 7428)；SMN 紅寶石災禍 Lv74 (Action 25827)；SMN 黃寶石災禍 Lv74 (Action 25828)；SMN 綠寶石災禍 Lv74 (Action 25829)；SMN 不死鳥之翼 Lv80 (Action 16517)；SMN 赤焰 Lv80 (Action 16519)；SMN 天啟 Lv80 (Action 16518)；SMN 光芒 Lv100 (Action 36993)；SMN 眾生離絕 Lv100 (Action 36999)。

sheet 有、頁面沒有的非限制技、非條件技列：

- SCH：應急戰術 Lv100
（殘影、葉隱兩列只是字形變體，頁面實際有列出。）

數值差中非「Lv100 特性造成」的項目（頁面較高、無特性連結、或無法由特性解釋，需要人工判讀）：

| 職業 | 技能 | 欄位 | 頁面 | sheet | 備註 |
|---|---|---|---|---|---|
| BRD | 影噬箭 | potency | [180, 280] | [200, 300] | 頁面較高或不可比較，需人工判讀 |
| DNC | 薔薇曲腳步 | recast | 1.0 | 1.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| DNC | 小鳥交疊跳 | recast | 1.0 | 1.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| DNC | 綠葉小踢腿 | recast | 1.0 | 1.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| DNC | 金冠趾尖轉 | recast | 1.0 | 1.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| MNK | 地烈勁 | recast | 2.0 | 2.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| MNK | 四面腳 | recast | 2.0 | 2.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| MNK | 演武 | recast | 2.0 | 2.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| MNK | 必殺技 | recast | 2.0 | 2.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| MNK | 翻天腳 | recast | 2.0 | 2.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| NIN | 血雨飛花 | recast | 2.12 | 2.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| NIN | 八卦無刃殺 | recast | 2.12 | 2.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| NIN | 殘影鐮鼬 | recast | 2.12 | 2.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 絨球彩繪 | cast | 0.0 | 3.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 絨球彩繪 | recast | 1.5 | 4.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 翅膀彩繪 | cast | 0.0 | 3.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 翅膀彩繪 | recast | 1.5 | 4.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 武器彩繪 | recast | 1.5 | 4.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 重錘彩繪 | cast | 0.0 | 3.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 重錘彩繪 | recast | 1.5 | 4.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 風景彩繪 | recast | 1.5 | 4.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 星空彩繪 | cast | 0.0 | 3.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 星空彩繪 | recast | 1.5 | 4.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 獸爪彩繪 | cast | 0.0 | 3.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 獸爪彩繪 | recast | 1.5 | 4.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 尖牙彩繪 | cast | 0.0 | 3.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PCT | 尖牙彩繪 | recast | 1.5 | 4.0 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| PLD | 深仁厚澤 | mp | 2000.0 | 4000 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| RPR | 夜遊魂衣 | recast | 15.0 | 5.0 | 頁面較高或不可比較，需人工判讀 |
| SCH | 仙光的低語 | radius | 20.0 | 0 | 頁面較高或不可比較，需人工判讀 |
| SCH | 異想的幻光 | radius | 30.0 | 0 | 頁面較高或不可比較，需人工判讀 |
| SCH | 異想的祥光 | radius | 20.0 | 0 | 頁面較高或不可比較，需人工判讀 |
| SCH | 慰藉 | radius | 30.0 | 0 | 頁面較高或不可比較，需人工判讀 |
| SGE | 均衡 | recast | 1.0 | 2.5 | 頁面 Lv100 值較短，可能是未連結的特性（加速／減縮），待查 |
| SMN | 守護之光 | range | 30.0 | 0 | 頁面較高或不可比較，需人工判讀 |
| WHM | 禮儀之鈴 | radius | 0.0 | 1 | 頁面較高或不可比較，需人工判讀 |

頁面顯示 Lv100 的值，而 sheet 保存基礎值，凡有連結特性的 cast／recast／MP 縮短（例如即刻詠唱 60→40 秒、各職業 GCD 2.5→2.0／2.12 秒、神聖魔法精通使 MP 減半）都已在上表歸為「特性所致」，不是實際衝突。

已知的頁面本身錯誤：

- PLD 特性：頁面在 Lv94 列出「戰逃反應效果提高」（內容是威力提高），sheet 該列是「技能威力提高II」(650)；sheet 的「戰逃反應效果提高」(665) 是 Lv54、任務 67570「心中聖劍」。頁面 Lv54 那列正確。
- DNC 特性：頁面「防守之桑巴」Lv88，sheet 為「防守之桑巴效果提高」(456)。
- BRD 影噬箭：頁面威力 180／280，sheet 200／300（頁面可能略舊）。

## 7. 取得職業的方式

頁面只在 Header 寫「初始職業」（10 個有基礎職業的職業有寫）；沒有基礎職業的職業，頁面沒說解鎖等級或任務，下表的等級與任務取自本機 sheet（generated index 的 `startingLevel`、`unlockQuestId`，即 ClassJob 的前提等級與解鎖任務）與專案 `job-quests.json`。

| 職業 | 頁面「初始職業」 | 基礎職業 | sheet StartingLevel | sheet 解鎖任務 | 專案任務資料 | 備註 |
|---|---|---|---|---|---|---|
| GLA 劍術士 | - | - | 1 | - | - | 基礎職業，從頭可用 |
| PGL 格鬥士 | - | - | 1 | - | - | 基礎職業，從頭可用 |
| MRD 斧術士 | - | - | 1 | - | - | 基礎職業，從頭可用 |
| LNC 槍術士 | - | - | 1 | - | - | 基礎職業，從頭可用 |
| ARC 弓術士 | - | - | 1 | - | - | 基礎職業，從頭可用 |
| CNJ 幻術士 | - | - | 1 | - | - | 基礎職業，從頭可用 |
| THM 咒術士 | - | - | 1 | - | - | 基礎職業，從頭可用 |
| PLD 騎士 | 初始職業：劍術士 | GLA | 1 | 66591 自由騎士的誓約（promotion，Lv30，發布者 露露茨） | 66591 自由騎士的誓約[promotion Lv30]；65713 如何加入劍術士行會[enrollment Lv1]；65821 最強劍術士之路[enrollment Lv1]；65822 持劍在手[enrollment Lv1] |  |
| MNK 武僧 | 初始職業：格鬥士 | PGL | 1 | 66597 亡國的雷鳴（promotion，Lv30，發布者 伽伽魯納） | 66597 亡國的雷鳴[promotion Lv30] |  |
| WAR 戰士 | 初始職業：斧術士 | MRD | 1 | 66585 責任與使命（promotion，Lv30，發布者 威爾恩茲恩） | 66585 責任與使命[promotion Lv30]；65715 如何加入斧術士行會[enrollment Lv1]；65846 壓制戰場的斧術士[enrollment Lv1]；65848 豪邁的大斧[enrollment Lv1] |  |
| DRG 龍騎士 | 初始職業：槍術士 | LNC | 1 | 66603 龍眼（promotion，Lv30，發布者 伊維因） | 66603 龍眼[promotion Lv30] |  |
| BRD 吟遊詩人 | 初始職業：弓術士 | ARC | 1 | 66621 詩與弓交織的旋律（promotion，Lv30，發布者 呂西安娜） | 66621 詩與弓交織的旋律[promotion Lv30]；65717 如何加入弓術士行會[enrollment Lv1]；65667 百步穿楊的弓術士[enrollment Lv1]；65755 緊繃的弓弦[enrollment Lv1]；66622 弓兵的戰歌[job Lv35] |  |
| WHM 白魔道士 | 初始職業：幻術士 | CNJ | 1 | 66615 偉人的後繼者（promotion，Lv30，發布者 艾・斯密・雅恩） | 66615 偉人的後繼者[promotion Lv30]；65718 如何加入幻術士行會[enrollment Lv1]；65669 融入自然的幻術士[enrollment Lv1]；65747 引導之杖[enrollment Lv1] |  |
| BLM 黑魔道士 | 初始職業：咒術士 | THM | 1 | 66609 罪人的低語，命運的神諭（promotion，Lv30，發布者 雅雅凱） | 66609 罪人的低語，命運的神諭[promotion Lv30]；65719 如何加入咒術士行會[enrollment Lv1]；65880 瀕臨深淵的咒術士[enrollment Lv1]；65882 釋放破壞的衝動[enrollment Lv1] |  |
| ACN 巴術士 | - | - | 1 | - | - | 基礎職業，從頭可用 |
| SMN 召喚士 | 初始職業：巴術士 | ACN | 1 | 66627 業火的召喚（promotion，Lv30，發布者 圖比爾蓋姆） | 66627 業火的召喚[promotion Lv30] |  |
| SCH 學者 | 初始職業：巴術士 | ACN | 1 | 66633 被遺忘的學問（promotion，Lv30，發布者 繆里） | 66633 被遺忘的學問[promotion Lv30] |  |
| ROG 雙劍士 | - | - | 1 | - | - | 基礎職業，從頭可用 |
| NIN 忍者 | 初始職業：雙劍士 | ROG | 1 | 65748 月與影（promotion，Lv30，發布者 賈可） | 65748 月與影[promotion Lv30] |  |
| MCH 機工士 | - | - | 30 | 67232 工坊救星（promotion，Lv50，發布者 斯特凡尼維安） | 67645 如何成為機工士[recruitment Lv50]；67232 工坊救星[promotion Lv50] | 無基礎職業；頁面未寫解鎖條件 |
| DRK 暗黑騎士 | - | - | 30 | 67589 來自深淵（promotion，Lv50，發布者 皇都的市民） | 67646 暗黑騎士的傳言[recruitment Lv50]；67589 來自深淵[promotion Lv50] | 無基礎職業；頁面未寫解鎖條件 |
| AST 占星術師 | - | - | 30 | 67548 通往天界之路（promotion，Lv50，發布者 雅內基納爾） | 67659 如何成為占星術師[recruitment Lv50]；67548 通往天界之路[promotion Lv50] | 無基礎職業；頁面未寫解鎖條件 |
| SAM 武士 | - | - | 50 | 68095 武士之路（promotion，Lv50，發布者 沙都的居民） | 68095 武士之路[promotion Lv50] | 無基礎職業；頁面未寫解鎖條件 |
| RDM 赤魔道士 | - | - | 50 | 68112 成為赤魔道士（promotion，Lv50，發布者 淚汪汪的少女） | 68112 成為赤魔道士[promotion Lv50] | 無基礎職業；頁面未寫解鎖條件 |
| BLU 青魔道士 | - | - | 1 | 68728 自稱青魔道士的男子（promotion，Lv50，發布者 認真的警備兵） | 68728 自稱青魔道士的男子[promotion Lv50] | 設限特職（見下）；無基礎職業；頁面未寫解鎖條件 |
| GNB 絕槍戰士 | - | - | 60 | 68797 成為絕槍戰士（promotion，Lv60，發布者 耿直的神勇隊隊員） | 68797 成為絕槍戰士[promotion Lv60] | 無基礎職業；頁面未寫解鎖條件 |
| DNC 舞者 | - | - | 60 | 68785 舞者降臨（promotion，Lv60，發布者 興奮的海都居民） | 68785 舞者降臨[promotion Lv60] | 無基礎職業；頁面未寫解鎖條件 |
| RPR 奪魂者 | - | - | 70 | 69609 何謂奪魂者（promotion，Lv70，發布者 著急的傭人） | 69609 何謂奪魂者[promotion Lv70] | 無基礎職業；頁面未寫解鎖條件 |
| SGE 賢者 | - | - | 70 | 69603 賢者的誓詞（promotion，Lv70，發布者 北洋風格的女性） | 69603 賢者的誓詞[promotion Lv70] | 無基礎職業；頁面未寫解鎖條件 |
| VPR 毒蛇劍士 | - | - | 80 | 70384 自稱毒蛇劍士的男人（promotion，Lv80，發布者 煩惱的裁縫師） | 70384 自稱毒蛇劍士的男人[promotion Lv80] | 無基礎職業；頁面未寫解鎖條件 |
| PCT 繪靈法師 | - | - | 80 | 70390 繪靈法師的繼承者（promotion，Lv80，發布者 煩惱的魔道士） | 70390 繪靈法師的繼承者[promotion Lv80] | 無基礎職業；頁面未寫解鎖條件 |

青魔道士（頁面全文為說明文，沒有技能表）：

- 頁面的任務名稱「自稱青魔道士的男人」與 sheet 任務 68728 的名稱「自稱青魔道士的男子」不同（頁面此處是 NPC 稱呼），以 sheet 為準。
- 設限特職，沒有初始職業，從 Lv1 開始，等級上限 80（頁面）。不能推進主線任務，部分內容不能參加（隨機任務、優雷卡、深層迷宮等，頁面列表）。
- 解鎖：完成特職任務，由「自稱青魔道士的男人」（利薩姆羅敏薩下層甲板）接取，需先完成主線任務「超越幻想，究極武器」（頁面）。本機 sheet 的 ClassJob 解鎖任務為 68728；專案 job-quests.json 已有一筆 BLU promotion。
- 青魔法取得：用技能「學習」，在魔物使用過可學習的技能後將其擊敗，有機會學會；升級不會學習青魔法；學習與使用不受等級影響。已學青魔法登記於「青魔法書」；有效技能最多 24 個，可存 5 組有效技能組。天青圖騰（完成特職任務「藍色假面誕生」後，向來生迴廊的異男子嘎希加取得）可使用後學會部分青魔法。
- 其他內容：假面狂歡（32 關單人挑戰，需任務「第二代藍色假面」、青魔道士 Lv50）、青魔道士紀錄（全青魔道士組隊，需 Lv60 與任務「在銅鈴銅山大發雷霆之人」）。
- 本機 sheet：ClassJob 36 有 130 個動作列（含限制技），其中 0 個有 `UnlockLink` 任務；各列開放等級分佈 [1, 8, 10, 14, 18, 44]。頁面沒有逐法術表，因此學習來源（哪隻魔物）需要另找來源，未在此處驗證。

## 8. 各職業量譜與專用介面（頁面「職業專用介面」區段摘要）

頁面各職業的介面說明只描述量譜是什麼、何時出現（通常是學到某個技能或特性之後），並附圖。本節只摘要要素與開放等級；全文與圖片網址在各職業 JSON 的 `hud`。圖片尚未下載，介面素材必須自本機 ULD 取得。

- **PLD 騎士**：區段「忠義量表、簡易模式」；提到的等級 Lv35、Lv45、Lv62；點名要素 鋼鐵信念、仇恨、忠義精通、忠義量表、盾陣、干預、忠義、保護；圖 3 張。
- **WAR 戰士**：區段「獸魂量表、簡易模式」；提到的等級 Lv35、Lv45；點名要素 守護、仇恨、獸魂、獸魂量表、鋼鐵旋風、原初之魂；圖 3 張。
- **DRK 暗黑騎士**：區段「暗血量譜、暗黑量譜、簡易模式」；提到的等級 Lv40、Lv62、Lv64；點名要素 深惡痛絕、仇恨、暗血、血濺、寂滅、暗黑波動、暗黑、至黑之夜、暗技、護盾效果被消耗、暗黑鋒、掠影示現、暗血量譜、暗黑量譜；圖 9 張。
- **GNB 絕槍戰士**：區段「晶壤量譜、簡易模式」；提到的等級 Lv40、Lv60、Lv88；點名要素 晶壤裝填、晶壤、迅連斬、爆發擊、晶壤裝填效果提高、王家之盾、仇恨、晶壤量譜、惡魔殺、烈牙；圖 3 張。
- **WHM 白魔道士**：區段「百合花莖量譜、簡易模式」；提到的等級 Lv74、Lv76；點名要素 神秘百合、治療百合、安慰之心、安慰之心效果提高、百合花莖量譜、狂喜之心、血百合、苦難之心；圖 4 張。
- **SCH 學者**：區段「乙太超流量譜、異想量譜、簡易模式」；提到的等級 Lv70、Lv80；點名要素 乙太超流、深謀遠慮之策、乙太契約、異想量譜、生命活性法、熾天召喚、乙太超流量譜、異想乙太、熾天使；圖 7 張。
- **AST 占星術師**：區段「奧秘量譜、簡易模式」；提到的等級 Lv70；點名要素 星極抽卡、靈極抽卡、奧秘量譜、出卡I、出卡II、出卡III、小奧秘卡、王冠之領主、王冠之貴婦；圖 4 張。
- **SGE 賢者**：區段「均衡量譜、蛇膽量譜、簡易模式」；提到的等級 Lv50、Lv82；點名要素 均衡、注藥、診斷、預後、蛇膽、堅角清汁、蛇刺、均衡診斷、箭毒II、均衡量譜、蛇膽量譜、靈橡清汁、均衡預後、箭毒；圖 5 張。
- **MNK 武僧**：區段「鬥氣量譜、象形拳量譜、簡易模式」；提到的等級 Lv30、Lv40、Lv50、Lv54、Lv60、Lv70、Lv74；點名要素 鐵山鬥氣、鬥氣量譜、鐵山靠、空鳴拳、萬象鬥氣圈、義結金蘭、雙掌打、象形拳量譜、破碎拳擊、魔猿功力、盜龍功力、猛虎功力、震腳效果提高、脈輪；圖 8 張。
- **DRG 龍騎士**：區段「龍血量譜、簡易模式」；提到的等級 Lv70、Lv80、Lv90；點名要素 武神槍、龍血量譜、紅蓮龍血、墜星衝、長槍精通III、龍眼雷電、天龍點睛、蒼天龍血、死者之岸、龍眼蒼天、天龍眼；圖 6 張。
- **NIN 忍者**：區段「風纏量譜、忍氣量譜、簡易模式」；提到的等級 Lv62、Lv68；點名要素 強甲破點突、風纏量譜、風纏、旋風刃、集氣法、忍氣量譜、忍氣、通靈之術・大蝦蟆、六道輪迴；圖 5 張。
- **SAM 武士**：區段「雪月花量譜、劍氣量譜、劍壓量譜、簡易模式」；提到的等級 Lv52、Lv54、Lv70、Lv80、Lv90；點名要素 雪月花量譜、雪之閃、月之閃、花之閃、居合術、彼岸花、天下五劍、紛亂雪月花、劍氣精通、劍氣、心眼、必殺劍・震天、必殺劍・曉天、必殺劍・紅蓮；圖 5 張。
- **RPR 奪魂者**：區段「靈魂量譜、魂衣量譜、夜遊魂量譜、簡易模式」；提到的等級 Lv55、Lv76、Lv80、Lv86、Lv90；點名要素 靈魂、靈魂量譜、死亡之影、死亡烙印、隱匿揮割、束縛揮割、暴食、魂衣、魂衣量譜、絞決、縊殺、斷首、夜遊魂衣、夜遊魂量譜；圖 8 張。
- **VPR 毒蛇劍士**：區段「毒蛇量譜、靈力量譜、簡易模式」；提到的等級 Lv82、Lv86、Lv88、Lv90、Lv96；點名要素 毒蛇量譜、壹之牙【咬創】、壹之牙【穿裂】、左側的刀身會發光、右側的刀身會發光、飛蛇之魂、壹之蛇【強碎】、壹之大蛇【強碎】、蛇靈氣、飛蛇之尾、飛蛇之魂效果提高、祖靈之魂、靈力、祖靈降臨；圖 9 張。
- **BRD 吟遊詩人**：區段「戰歌量譜、簡易模式」；提到的等級 Lv45、Lv80、Lv90；點名要素 賢者的敘事謠、戰歌量譜、詩心、失血箭、軍神的讚美歌、放浪神的小步舞曲、靈魂吟唱、靈魂吟唱量譜、絕峰箭、戰歌效果提高、尾聲量譜、光明神的最終樂章、死亡箭雨、詩心量值；圖 9 張。
- **MCH 機工士**：區段「機工量譜、簡易模式」；提到的等級 Lv30、Lv35、Lv40、Lv52、Lv80；點名要素 超荷、槍管熱度量譜、熱度、車型浮游砲塔、電能量譜、電能、后型自走人偶、高熱衝擊波、自動連弩；圖 6 張。
- **DNC 舞者**：區段「舞步量譜、幻扇量譜、簡易模式」；提到的等級 Lv50、Lv76；點名要素 標準舞步、舞步量譜、舞步技能、標準舞步結束、閉式舞姿、技巧舞步、技巧舞步結束、幻扇、幻扇量譜、逆瀑瀉、升風車、扇舞・序、扇舞・破、伶俐；圖 8 張。
- **BLM 黑魔道士**：區段「元素量譜、星極量譜、簡易模式」；提到的等級 Lv56、Lv80、Lv90、Lv98、Lv100；點名要素 元素量譜、星極火/靈極冰、火屬性魔法、冰屬性魔法、《星極火狀態中》、《靈極冰狀態中》、天語、冰寒、超暴雪、靈極心、穢濁、異言、通曉效果提高、通曉；圖 15 張。
- **SMN 召喚士**：區段「乙太超流量譜、同調量譜、簡易模式」；提到的等級 Lv26、Lv40、Lv58、Lv70、Lv80、Lv86、Lv100；點名要素 吸取能量、乙太超流量譜、乙太超流、能量抽取、潰爛爆發、痛苦核爆、乙太蓄能、同調量譜、紅寶石的奧秘、黃寶石的奧秘、綠寶石的奧秘、火神召喚、黃寶石召喚、綠寶石召喚；圖 20 張。
- **RDM 赤魔道士**：區段「平衡量譜、簡易模式」；提到的等級 Lv68、Lv70；點名要素 白魔元、黑魔元、平衡量譜、回刺、魔回刺、交擊斬、魔交擊斬、連攻、魔連攻、劃圓斬、魔劃圓斬・一段、魔法劍效果提高、魔元集量譜、赤火光；圖 7 張。
- **PCT 繪靈法師**：區段「畫布量譜、動物畫布、武器畫布/風景畫布、調色量譜、簡易模式」；提到的等級 Lv90、Lv96；點名要素 畫布量譜、動物畫布、武器畫布、風景畫布、動物彩繪、動物標識、絨球標識、翅膀標識、莫古利標識、莫古利激流、獸爪彩繪、尖牙彩繪、馬蒂恩標識、絨球彩繪；圖 11 張。
- **BLU 青魔道士**：沒有此區段（頁面為說明文）。

## 9. 未決問題與限制

- 頁面只有 Lv100 的內容；等級區間內的數值（例如威力隨等級變化）以本機 sheet／ActionTransient 為準，頁面無法驗證。
- 青魔道士：學習來源（哪隻魔物使用哪個技能）、天青圖騰可學的法術清單，頁面與本機 sheet 都沒有逐筆資料；未驗證。
- 沒有基礎職業的職業（暗黑騎士等），頁面沒有寫解鎖等級與任務；上表採本機 sheet，未與頁面互證。
- 灰機 Wiki 位於機器人檢查之後，依指示沒有嘗試。
- `UnlockLink` 對應的任務本身是否在專案可玩任務資料裡：多數 job quest（如 PLD 66592 以後、BLM 66610 以後）不在 `job-quests.json`，要補閘門必須先建立這些任務的可玩版本；目前只有 class 任務（20 筆）、升職任務與 1 筆 job 任務存在。
- 頁面名稱錯誤與字形變體見第 6 節，採 sheet 名稱。
- 稽核只比對資料，沒有確認引擎在實機上如何呈現被閘住的技能。
