# 利姆薩 65643 到 65998 規則驗證

**兩條分支在隔離規則層都可完成 65998 並接到 65999。正式路線仍為 OPEN。** 兩職業各六種入門目標順序，共 12/12 通過。起始角色為 1 級，不授予前置、不直接給經驗。擊殺只使用合成的規則計數，不計任何戰鬥經驗。無實機、場景、移動或戰鬥驗收。

| 角色 | 入口、入門 | 等級不足時的職業任務 | 結果 |
|---|---|---|---|
| MRD，起始職業 3 | 65643 試驗 → 65644 既有入門 | 65847 → 65848 | 4 級，65998 完成，65999 接取 |
| ACN，起始職業 26 | 65643 試驗 → 65645 試驗 | 65989 → 65990 | 4 級，65998 完成，65999 接取 |

正式 189 個任務、7 個入門變體不變。65643 取自 data/original-client/quests/trial/65643.json，兩條路都需要它。65645 只取 e27-gap-data-2/65645.json 的 definition 與 introTourRow，由兩端直接讀取，限本次試驗附加入門表。使用 Play-Trial 的入門、新場景、交件設定並指定 `OF_QUEST_TRIAL=65643,65645`。不動原檔，不將試驗登記到正式清單。只開 65643 的清單 190/7，兩者同開為 191/8。正式路線確認缺 65643，單加 65643 仍沒有 65645。四個來源檔雜湊前後相同。

## 通過與邊界

- 以 data/original-client/catalogue/msq.json 與對應定義核對 NPC、等級、前置和分支。先以 1001028 接受，1002732 推進，1002697 回報。錯誤 NPC、略過升降梯、重複回報均拒絕。接入門時由 1002697 發放，OpeningRules.ExitCity 評估 181 → 128。此處只檢查出口規則。
- 重用 tests/Reimagined.QuestTrial.Checks、Reimagined.IntroTour.Checks 和 Reimagined.Quests.Checks 的檢查方式。每種排列都從全新合成角色開始。a 為大水晶 8，g 為行會，m 為商人。逐項核對計數及交件品，第三項才進入 255，拒絕未調和、提前交件、重複計數和其他職業入門。於 1000972 回報，僅完成其一即可滿足 65998 的 any 前置。
- 65643 獲 133，入門獲 178，達 3 級 11/300。原始 65998 被 level 擋下。第一個職業任務交件得 190，達 201/300，仍差 99。若實戰所得已補足則毋須再走後續職業任務。本試驗用後續任務的 190 補足，達 4 級 91/400。經驗公式見 src/Reimagined.Runs/RunService.Quests.cs 217–226、RunService.cs 828、842–844。
- 後續任務使用專案 IC-QUEST-ALIAS 規則。65847 滿足 65846，65989 滿足 65988，並未直接完成另一個入門變體或另一份同名任務。見 playable.json 58–63、88–93 及 ClientQuests.cs 400–414。這是專案相容規則，原版行為未確認。
- 65998 的回報人為 1002626，未選獎勵時拒絕，測試選擇索引 0，回報一次後重送拒絕。最後由同一角色接取 65999。

## 仍需驗證

- 65643 的 5、13 與 11→12 順序維持 OPEN。未判定場景、升降梯實際移動和 128→129→134 換區。
- 只直接測試 RunService 的 QuestIntroAccept / QuestIntroTodo 和 QuestTrial.Resolve。標準 QuestCatalog.Reachable 仍對兩個 attune 入門與 65998 回傳 false，因通用能力表不處理 attune，專用入門路徑須另附 IntroTourTable。試驗與入門同場能否經客戶端實際派發仍 OPEN。見 work/e28/live-checklist.md 60、102–104 及 docs/claude/handover-2026-12-13.md 115–118、152。
- 兩個起始職業任務用 StarterDefeat 驗證合成目標，後續用 QuestKill 核對本機定義的計數。未驗證任務在實際 NPC 選單出現、戰鬥觸發、怪物生成或野外經驗。僅有計數的差額不能認定為實機經驗不足。

## 重跑

在專案根目錄執行 `pwsh -NoProfile -File work/codex/takeover3/arr-limsa/verify.ps1`。需要專案現有 venv、本機 .NET SDK 和離線來源。每次在 work/e27/suite/tmp/arr-limsa-* 建立專屬副本，只有 Reimagined.Runs、QuestTrial.cs、OpeningData.cs 和小型規則試驗。只使用新的合成角色，不讀現有存檔，不啟動遊戲或服務。加 `-Emit` 才更新本目錄 results.json。
