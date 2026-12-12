# 測試分層（run-suites.sh 的 fast / full / legacy）

依據 work/e27/test-audit.md 第 4 節。用法：`sh work/e14/run-suites.sh <輸出資料夾> fast|full|legacy`。
舊模式 `dotnet`、`python`、`all` 沒有改，行為與以前相同（`all` 仍是全部串行跑，約 40 分鐘以上）。
同一時間只能有一份 run-suites 在跑（lane 檢查用固定名的暫存資料夾），也不要兩份共用同一個輸出資料夾。

## 各層跑什麼（白話）

- **fast**：建置後，並行跑四組 .NET 與 Python。
  1. 核心規則：Combat、Runs、JobQuests、JobEngine。
  2. 各 lane 檢查（Items、Quests、Travel、Duty、Store、IntroTour、QuestTrial、QuestRange、RoomWarp、StationTrial、TradeMulti）。
  3. OriginalFront 自我測試（前端主機本身）。
  4. Server.Checks 只跑行程內部分（`SKIP_STORY=1`、`IN_PROCESS_ONLY=1`：territory／town／field／pacing／limit），不跑 story 長走、不跑 HTTP、不佔埠。
  5. Python 測試最多 6 支同時跑（不含會開桌面視窗的 store_host／store_overlay），失敗的自動重跑一次；另加旅行與副本資料檢查。
  預計 4 分鐘（無競爭）、有別的 .NET 程序同時跑時約 6 分鐘。
- **full**：fast 再加 JobSim 的 rotation、roles、starters 三項並行。預計 4–7 分鐘。
- **legacy**：只跑舊 Godot 路線的檢查：Domain.Checks、Server.Checks 完整版（story 約 18.6 分、HTTP、town）、JobSim golden、Python store_host／store_overlay。預計約 25 分鐘。

結果寫在 `<輸出資料夾>/logs/summary.txt`（每組各自寫檔，最後合併），細節在 `logs/run-*.log`、`logs/py-*.log`。

## 何時用哪一層

- 每個實作階段結束：`fast`。
- 每次 commit 之前：`full`。
- 只有動到 Server 的 story／town／HTTP（`AuthorityHost`、`StoryQuestHost*`、`TownPresence`、`SessionStore`）或舊 planner 程式、或需要確認舊路線沒壞時：`legacy`。
- 目前路線（OriginalFront、Runs 的 Client*、Combat、前端 Python）的改動不需要 legacy。

## 保護缺口（來自審計 3.2）

JobSim 的 rotation／roles／starters（以及 golden）用 `Golden.FullKit`，規則是預設的 `CombatRules`（`SpecRotations=false`），`tests/Reimagined.JobSim` 內沒有任何 `OriginalKit`／`SpecRotations` 的引用。所以這三項凍結的是舊 planner 的輪替輸出，不是目前前端實際使用的 OriginalKit／SpecRotations 路徑。目前路線的「依擁有技能打最佳輸出」只被 OriginalFront 自我測試的 TIMELINE 與 JobEngine 的 scripted_fight 間接涵蓋，沒有凍結檔直接保護。full 層跑它們仍有價值（偵測舊 planner 被動到），但不要把它們通過當成目前輪替正確的證據。補法是另開工作，讓 JobSim 以 OriginalKit＋SpecRotations 產生並凍結輸出。
