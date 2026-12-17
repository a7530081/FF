# 蒼天三職離線引擎驗證

**戰鬥測試通過，正式轉職仍為 OPEN。** 2026-12-17 使用本機 SDK 建置，0 警告、0 錯誤。共 3,387 個檢查、72 個自動戰鬥樣本。26 個直接任務鎖均在兩種完成紀錄下驗過技能習得等級和前一級，共 52 組。全程只用新建合成角色，不啟動遊戲或服務。

## 重跑

在專案根目錄以 PowerShell 執行 `& ./work/codex/integration/optional-engine/Run-Checks.ps1`。只用 `work/engine_route` 內建 SDK 和本地套件來源。每次輸出到新的 `work/e27/suite/results/optional-engine-<GUID>/`，其中 `synthetic/summary.json` 收錄入口、資料來源、各場獲授技能、AI 選擇、命中與未支援技能。任何斷言失敗會傳回非零結束碼。已知入口阻塞另印 OPEN，不能把 PASS 當成正式玩家可轉職。

## 驗證範圍

| 職業 | 前導 → 轉職 | 水晶、武器、身體、腿部 | 動作列／直接任務鎖 | 30 級獲授／實際命中種類 | 100 級後續任務前 → 後 | 同步 18 級 → 解除 |
|---|---|---|---|---|---|---|
| DRK | 67646 → 67589 | 8839、10400、3102、3370 | 41／10 | 11／3 | 28 → 38 | 9 → 38 |
| MCH | 67645 → 67232 | 8574、10462、3100、3367 | 40／10 | 12／5 | 22 → 30 | 9 → 30 |
| AST | 67659 → 67548 | 8840、10524、3090、3355 | 47／6 | 20／2 | 34 → 39 | 11 → 39 |

- `Program.cs` 的 `VerifySources` 核對 `data/original-client/quests/e27-hw-jobs/` 的 65964 前置關係與六份未註冊資料，連同 `data/original-client/items/items.json` 的物品 ID、數量、欄位、品級、裝備等級及職業相容性。占星兩件防具為 27 級，其他所列裝備均為 30 級。另對照職業資料的 128 筆技能來源、技能等級與任務門檻。50 級取得資格、30 級起始且不依附基礎職業，亦見[官方 3.0 說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/464263b3ce6026cdf98a49bf8f98c204c6199e5a)。
- `Run` 先證明創角不可直接選這三職，再用獨立的 30 級合成角色。只在測試檔建立假設已取得的角色資格與裝備，不自行填入戰鬥狀態或合法招式。`RunService.EnterFieldRun` 走 `GrantOriginalKit`，以 `GrantCareerExperience` 升級，`RefreshOriginalKit` 在同場逐一更新任務鎖。關閉 `QuestLockInterim`。同步寫入模式使用 `jobquest.N`，延遲寫入模式使用 `ClientQuests.Completed`，兩條路徑的技能及門檻集合完全一致。
- `Sample` 使用 `CombatWorld` 和 30 秒靶場，驗證跨職、未達等級及缺任務的技能無法注入，武器未就緒時拒絕手動攻擊且無自動傷害。每職每條路徑各 12 場，包含初始、無武器、後續任務前後、18／30／50／60／70／80／90 級同步和恢復 100 級。66 場武器就緒都有 AI 選招及已獲授技能命中，6 場無武器均無攻擊。此處只量測能施招的種類，不推算角色傷害或治療量。
- 未指定選配時 `OptionalJobCatalog.Load` 回傳空，測試前、載入期間與結束後都比對預設 19 職的序列化內容。測試只開啟獨立三職目錄，沒有把三職併入正式目錄。

## 已重現的缺口與安全接法

1. **轉職和裝備仍有阻塞。** `ProbeEntry` 使用另一份獨立資料，讓前職達 50、前置和轉職均有完成與領獎紀錄。未給職業旗標時 `UnlockJob` 拒絕。給對應旗標後三職皆只取得 1 級，`QualifiedJobs` 仍未登錄。背包水晶預覽移到欄位 13 時皆回 `soul-job-locked`，預覽沒有改變裝備。選配目錄本身也沒有註冊職業任務。`src/Reimagined.Runs/RunService.cs` 的 `UnlockJob` 讀 `PromotionLevel` 並建預設進度，`RunService.Items.cs` 的 `SoulPromotion`、`SoulChange` 依賴基礎職業關係。應由獨立轉職流程驗證指定任務、前職等級及領獎，原子寫入資格、首次起始等級和獎勵，重播不可重發或下調既有等級，並驗證實體水晶及武器。未完成前維持關閉。
2. **能力值未校準。** `src/Reimagined.Server/PlayerStatPipeline.cs` 對三職的 `Knows(job, 30)` 都為假，`ReferenceK(job, 30)` 皆為零。待取得實際職業係數、等級與裝備基準，再測生命值、傷害和治療。不能沿用其他職業的數值當成已驗證。
3. **占星有一招未實作。** `ast.earthly_star` 在這批 70 級以上場次會進入技能表，手動請求回 `ability-effect-unimplemented`，AI 沒有選用。保持拒絕，待處理落點、延時和引爆後再驗證。
4. **尚待驗證。** 真實接任、領取獎勵、換裝、重登、原版客戶端技能列及隊伍治療未涵蓋。僅在前三項補齊後安排實機。
