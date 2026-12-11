# V3.1 永久職業與局內構築實作

`src/Reimagined.Runs` 是與渲染器分離的 .NET 8 規則庫。它讀取 `data/jobs/blackmage-v31.json`，處理永久職業、局內技能抽選與結算。原有 `Reimagined.Domain` 檔案保留。本庫以 V3.1 的永久養成與局內構築規則執行，舊版黑魔法師的熱量／穩定化規則未接入本庫。

目前已完成規則與存檔層的工程驗證。實機畫面、動畫、施法節奏、首領公平性、數值平衡及真人試玩仍由後續整合驗證。

## 資料模型

- `Career` 保存角色 ID、擁有者、名稱、外觀、已解鎖職業、職業進度、裝備和副本通關次數。
- `JobDefinition` 宣告基礎職業、永久進度軌、轉職等級、解鎖旗標、其他職業等級條件、固有與職責能力。
- `RunState` 保存進入時的永久等級、當局等級與經驗、構築、隨機狀態、待選能力、重抽／排除次數及首領進度。
- `AbilityDefinition` 宣告來源 Action ID、職業、永久等級、技能家族、家族階段、當局強化上限、前置、替換、欄位成本與遊戲性中繼資料。
- `BuildDefinition` 保存起始能力、偏好標籤與家族、技能優先序、爆發策略及資源策略。額外稽核／策略欄位以 JSON 擴充資料保留。
- `Settlement` 保存單局永久經驗獎勵、通關結果、當局構築進度及結算後永久等級。

正常結算返回城鎮或野外時，玩家可直接看到本局等級、選擇次數、該職業永久等級與經驗，以及實際發放的物品。若結算讓永久等級跨過技能門檻，伺服器用同一套職業相容性、可實作技能與卡池資格判定，保存本次新增的抽選資格。技能的局內前置和抽選規則仍然適用。讀取舊存檔、重送結算或關閉摘要後輪詢都沿用原交易結果。[結算與重試檢查](../evidence/run-checks-v31.json)

名稱與外觀資料可於創角提供。`CharacterAppearance` 包含 `ModelRaceCode`、`FaceId`、`HairId`、`SkinTone`、`HairColor`、`EyeColor` 及 0～1 的 `Height`。規則庫檢查值域、色碼及名稱，實際可顯示的選項由客戶端與伺服器資產白名單決定。舊存檔缺少外觀欄位時使用安全預設。冒險期間限制外觀與職業異動。

## 永久職業與轉職

THM 與 BLM 共用資料中指定的 THM 永久進度軌。BLM 解鎖要求永久 THM 30 級與 `quest.blm_initiation` 旗標。當局經驗只增加 `RunState.Level`，轉職與永久經驗異動須在當局結算之後進行。

具備其他解鎖形式的職業可使用 `RequiredJobLevels` 及 `RequiredUnlocks`。例如沒有基礎職業的職業可指定某個既有職業等級及任務條件，不需要虛構一個基礎職業。

目前永久經驗門檻為 `100 × 當前等級`，當局門檻為 `20 + 10 × (當前局內等級 − 1)`，兩者暫設上限 100。這些是工程測試用的初始數值，需由實機成長速度與副本長度驗證後調整。

## 抽選、替換與保底

每次抽選先檢查進場永久等級、職業資格、明確技能池清單、必要全部前置、至少一項前置、前置階級、技能替換來源及當局欄位。

技能家族的 `Rank` 表示進化階段，`MaxRank` 表示同一技能可在當局強化的次數。兩者各有用途。高階火魔法可作為同一家族的後續階段，並在選取後取代其定義的前階技能。

每組抽選最多三項，先選家族再選該家族的候選能力，避免同家族解鎖多個變體後佔滿所有選項。推薦流派使偏好家族權重提高四倍。連續兩次抽選未出現偏好選項後，下一次會在符合前置的偏好能力中保底一項。其他欄位繼續隨機抽選。

六個主動欄位與六個被動欄位由副本定義傳入。若新能力需要空位，抽選明確回傳 `ReplacementRequired` 與可替換能力清單。替換不能移除固有／職責能力，也不能讓已持有的其他能力失去必要的生成器或前置。進化會回收其前階欄位。

固有、職責與情境能力在滿足永久等級及前置時直接取得。每次構築變更會重新核對條件。因此依賴黑魔紋的位移能力會在實際取得黑魔紋後開放。技能池耗盡時結束未使用的抽選提示，冒險可以繼續。

當局初始提供三次重抽、三次排除。陳舊抽選 ID 會被拒絕。排除只接受目前抽到且尚未持有的候選，並保留於本局。這些次數同樣需要實機平衡。

重抽時，伺服器優先從上一組未出現的能力抽選；可用家族不足三個時再以舊選項補足。保底仍優先挑流派偏好的新牌。如果唯一一張新牌與唯一的偏好舊牌同家族，本次先給新牌，偏好保底延續至下次。當前可用能力已全部列出時，重抽鍵停用，同一張選單仍可選取。舊角色存檔即使送出該次重抽，也會保留原抽數、選單及隨機狀態。[抽選與重讀存檔驗收](../evidence/run-checks-v31.json)

## 固定構築挑戰

`RunMode.FixedChallenge` 使用明確傳入的能力清單。當局經驗獎勵可以累積永久結算經驗，並保持固定構築。明確進化技能可以從目錄中的前階鏈建立，最終回收前階欄位。所有能力仍須符合永久資格與必要前置。

## 權威 API 與責任

所有異動接受 `Operation(Id, OwnerId, CharacterId)`，以擁有者與操作 ID 記錄回執。相同操作與內容重送會取得原結果；同 ID 搭配不同內容會被拒絕。

| API | 用途 |
|---|---|
| `CreateCharacter` | 建立角色、基礎職業、名稱與外觀 |
| `GetCharacter` | 讀取角色與其當局狀態 |
| `SetAppearance` | 在城鎮／局外變更名稱與外觀 |
| `GrantCareerExperience`、`GrantUnlockFlag` | 由伺服器的可信獎勵或任務邏輯呼叫 |
| `UnlockJob`、`SelectJob` | 局外檢查條件、解鎖與切換職業 |
| `GrantEquipment`、`Equip` | 可信獎勵入庫與局外裝備 |
| `EnterRun` | 建立一般構築或固定構築當局 |
| `AwardRunExperience` | 由可信戰鬥／關卡獎勵增加當局與待結算經驗 |
| `GetOffers`、`Reroll`、`ExcludeAbility`、`SelectAbility` | 玩家自己的當局構築操作 |
| `RecordBossDefeat`、`FailRun` | 由伺服器判定當局結果 |
| `SettleRun` | 一次性結算、永久經驗與副本進度入帳、局內能力重置 |

`Grant*`、`AwardRunExperience`、`RecordBossDefeat` 及 `FailRun` 是可信伺服器入口。網路層應將玩家意圖送入戰鬥規則，從實際結果呼叫這些入口。AI 使用相同技能資料、當局狀態與資源資格。

每個角色有獨立的抽選狀態。本庫沒有全世界暫停開關；多人世界仍需在客戶端顯示選單時持續執行伺服器 tick。跨角色的工程檢查確認一名角色停留於抽選時，另一名角色仍能取得經驗與構築。

## 存檔與結算

永久角色、當局、結算紀錄與操作回執寫在同一份版本化存檔。每次操作在獨佔檔案鎖內重新讀取當前狀態。失敗操作不寫入，成功操作以 SHA-256 檢查的封套、磁碟 flush 與原子檔案替換提交，保留上一版 `.previous`。

`SettleRun` 以 Run ID 另存唯一結算紀錄，所以換一個網路操作 ID 重試，也只會得到同一結算結果。通關計數、永久經驗、結算回執與當局清理在同一次提交中完成。結算後保留裝備、永久等級與解鎖，下一次進場重新建立局內等級、能力、排除和重抽次數。

損壞封套會回報錯誤並保留現有檔案。上一版備份可供後續復原流程使用。長期伺服器的大量操作回執與歷史當局仍需要有審計能力的保存／封存策略，目前的完整 JSON 提交適用於本地整合與初始私人伺服器驗證。

## 已執行驗證

從聊天工作區執行以下命令。

```powershell
$env:DOTNET_CLI_HOME=Join-Path (Get-Location) 'work/engine_route/dotnet-home'
$env:NUGET_PACKAGES=Join-Path (Get-Location) 'work/engine_route/nuget'
& work/engine_route/dotnet/dotnet.exe run --project outputs/FFXIVReimagined/tests/Reimagined.Runs.Checks/Reimagined.Runs.Checks.csproj -c Release --no-launch-profile
```

實際結果記錄於 `evidence/run-checks-v31.json`。目前 21 項通過，涵蓋轉職資格、局內／永久等級分離、進化、欄位、重抽排除、OR 前置、情境固有能力、高等級保底、角色擁有權、同時結算、毀損檔案拒絕、外觀舊檔相容，以及實際台服稽核目錄的 THM 初始構築和三種 BLM 流派結算。

本庫的測試證明規則與持久化條件。可玩副本、原作演出、技能自動施放的實際效果、機制應對與操作負擔，仍須由整合客戶端的連續遊玩驗證。


## 免雜務預設與 AI 同伴（2026-12-05）

### 自動選技
- 職業生涯的自動選技預設開啟（2026-12-05 伺服器整合）：存檔欄位 `Career.autoPick`（可為 null；null 視為開啟，新舊角色都適用），`AutoPickChoices` 是由它計算的屬性，狀態以唯讀的 `career.autoPickEnabled` 提供給客戶端。指令 `auto-pick {enabled}` 切換；`resolve-choices {includeNewest}` 在客戶端倒數結束時讓推薦構築接手待選項。Runs.Checks 中依賴多選項堆疊的三項檢查在檢查內關閉此開關。
- 待選項只要超過一個，`ChoicePolicy` 會依推薦構築立即處理較舊的那些（`RunService.CollapseChoices`），所以選項不會堆積。最新一個保留給玩家用一鍵改選。
- 客戶端倒數結束後呼叫 `ResolvePendingChoices`，伺服器就套用推薦構築的選擇。
- 選擇不會暫停戰鬥。
- AI 同伴與玩家自動選技使用同一條規則。

### 依職業記憶
`BuildByJob` 與 `RouteByJob` 在進入 run 或野外時記錄每個職業最後使用的構築與路線。

### AI 同伴規劃（`CompanionPlanner`，src/Reimagined.Runs/Companions.cs）
- **角色**：補足玩家缺少的角色，一坦、一補，其餘為輸出。
- **職業**：依 catalog 順序，略過玩家自己的職業線；輸出位使用不同職業。
- **升職**：達到升職等級、且進階職業有構築時，直接使用進階職業。同伴不需要做職業任務。
- **等級**：與玩家同級。
- **裝備**：`mirror-leader`，沿用玩家的武器倍率，沒有同伴裝備要管理。
- **規則**：同伴使用與玩家相同的合法技能池、等級規則與資料策略。

### 需要的客戶端介面變更（本次未修改客戶端）
1. 選技面板顯示倒數，提供一鍵改選；預設套用推薦。
2. 設定新增自動選技開關，對應 `SetAutoPickChoices`。
3. 角色面板依 `snapshot.actors[].resources` 通用顯示量譜：獸魂、治療百合／血百合、詩心、忠義。
4. 顯示 `effectStatuses`，例如戰場風暴、狂暴、再生、醫濟、紛亂箭。
5. 依 `animationLockUntil` 顯示能力技穿插的時機。
6. 依 `comboLast` / `comboUntil` 顯示連擊提示。
7. 建立角色時可選劍術士（需等伺服器改用 manifest 載入）。
8. 進入時預選該職業上次的構築與路線（`BuildByJob` / `RouteByJob`）。

### 伺服器整合掛鉤（2026-12-05 已完成，伺服器端整合）
- `src/Reimagined.Server/Program.cs` 已改用 `JobData.LoadManifest(data/jobs)`；Combat.Checks、FieldChecks、TownChecks 跟著改用 manifest。刻意保留 `SkillCatalog.Load` 的地方：Runs.Checks 的規則／存檔夾具、JobQuests.Checks 的 catalog 比對、JobSim 的 `Golden.LoadLegacy`。
- AuthorityHost 與 FieldWorld 建立同伴時改用 `CompanionPlanner.PlanRoles(catalog, 領隊職業, 領隊 PermanentLevelAtEntry, 缺少的角色)`（副本八人隊列出兩坦兩補四輸出）。`RunService.ApplyCompanionPlan` 解鎖基本職業與計畫職業、補發起始武器（只供外觀），並把等級**提高**到領隊等級；同伴自己賺到的等級與經驗不會被降低。戰鬥力用 `mirror-leader`：同伴的武器倍率與 jobWeaponReady 取自領隊。同伴照樣遵守依等級解鎖的技能。THM 領隊的同伴為 MRD／CNJ／ARC（原為 MRD／CNJ／THM）。
- 名冊穩定：`CompanionPlanner.KeepRosterJobs` 先讓已在玩計畫職業的既有同伴保留原位，名冊重排時不會改掉同伴的職業與進度。
- 同伴開關 `territory-companions`（`Career.fieldCompanions`，預設開）也適用於副本：因為同伴等級同步後一定符合副本等級，要單人進副本就關閉它。舊的「一級同伴不符合八級採石場」這條隱性單人路徑已不存在。
- 雪仇（TC Action 7535，說明「10%」，10 秒，EffectRange 5）：只做了敵人輸出傷害的掛鉤（`EnemyState.ReprisalUntil`，×0.9，套在昏亂之後，Enemies.cs 與 Healing.cs；`AdditionalEffects` 的 `reprisal` 角色效果對施放者 5 米內的敵人生效）。目前沒有任何 catalog 技能帶這個效果，所以實際不可達、未驗證。
- `tankStanceActive`：引擎負責人已把斷言改為「Lv1 架勢關閉（只有重劈）」；改的是斷言，副本進場等級沒有改。Server.Checks 的 HTTP 段落以此通過。
