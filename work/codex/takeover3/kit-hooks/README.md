# WAVE6B 職業套件接線預審

四職業已整合，預設關閉。由 5a6fe5bf 起依序使用 kit-dependencies.patch、BLM+MNK+WAR+WHM.patch、guards.patch。已整合的主樹直接跑 tools/suite/run.py fast --only KitHooks,job-kit-data。下列產生步驟保留當時基準供審查，已接線版本勿直接重套。

guards.patch 加入缺檔與失敗驗證。BLM 先用獨立技能清單和深複製的舊段落做檢查，通過後才寫入。WAR 和 MNK 先確認必要檔，兩個宿主明確要求 BLM 或 WHM 而找不到套件時拒絕載入。未裝 MNK 規則時省略義結金蘭狀態掃描，啟用時保留隊友觸發。

21 份 HOOKS.md 與各自補丁（PLD 優先 FINAL）已比對現行主樹。inventory.json 記錄新增來源、補丁路徑、技能表與目前 manifest 已載入的 ID 交集。僅計算頂層 abilities 陣列內的 id，不涵蓋自訂 replace、巢狀欄位、C# 執行時加入或不同 kit 之間的相依性。

## 可重跑

專案根目錄以專案 Python 執行 `python -I -B -X utf8 work/codex/takeover3/kit-hooks/compose.py --selftest`。只會在本目錄重建 inventory.json 與所選組合的 .patch，不碰共用 C#、資料或環境變數。預設輸出 BLM+MNK+WAR+WHM.patch（六個檔、16 處）。尚未有 kit 新增檔時可預覽，整合前用 `--installed` 檢查選定來源與資料目錄存在。等五組都通過再一次指定 `--jobs WAR MNK BLM WHM SCH`，不要疊加舊組合差異。

31 種非空組合正反順序產生相同結果。5 個負例拒絕未審職業、重複指定、已接線、重複錨點及缺錨點。另核對 WAR、MNK、SCH 載入器原始碼開關及既有 kit 預設資料。這部分是靜態查核。四職業隔離建置結果另列如下。

## 四職業依賴與離線回歸

專案根目錄執行 `pwsh -NoProfile -File work/codex/takeover3/kit-hooks/verify-isolated.ps1`。每次以新 work/e27/suite/tmp/e28-kit-four-* 目錄建置，不共用編譯輸出，NuGet 僅使用專案既有 work/engine_route/nuget。重跑器只複製 Runs、Combat、Geometry 程式與所需職業 JSON。沒有已安裝的資料才從本機四份 lane patch 讀新增的 JSON。遇到只裝部分掛鉤會停止。若四組掛鉤俱在，採用主樹已安裝的七個來源與專案測試檔複驗。

1. `dependencies.py` 由 kit-BLM、kit-MNK、kit-WAR、kit-WHM 的補丁提取七個 C# 原始檔，搭配 whm-stage.cs.inc、Program.cs.inc 及測試 csproj 範本，產生只新增 9 檔的 kit-dependencies.patch。此修補不含職業 JSON。整合時先比對這七個來源是否已另行安裝，WHM 應採本版，不重複套來源補丁。
2. 目錄的職業資料與上述依賴就緒後，才可使用 BLM+MNK+WAR+WHM.patch。卸載測試開關時保留原戰鬥資料。主樹已整合，實機仍待驗。
3. 測試專案 tests/Reimagined.E28KitHooks.Checks 需兩個參數，依次為專案根目錄和專用暫存目錄。僅在行程內切換旗標。先確認預設無新增技能，再檢查 WAR/MNK 同時載入和 WHM/BLM 明確呼叫。未驗證主機端啟動、遊戲互動或實戰平衡。

兩次獨立重跑皆為建置 0 警告、0 錯誤。預設關閉及四職業同時載入通過。WHM 七個故障注入（無效替換、無效綁定、非法等級、錯誤範圍、區間斷裂、技能驗證失敗、最後一次 ValidateSpec 拒絕）及重複呼叫均未改動原資料。ValidateSpec 會重建保留段落的 Parsed，故 WHM 先複製職業與保留段落，完成所有資料驗證後才更新記憶體物件。這項保證針對單執行緒載入時的資料錯誤，未測並行存取。

## 先接的組合

| 職業 | 差異與前置 |
|---|---|
| BLM | OF_E28_BLM_KIT=1。OriginalFront/Program.cs 150 與 Server/Program.cs 27 後各一次。JobData.cs 內 THM 先跑，BLM 取代自己的 30–100 級欄位。測試自己呼叫 Apply，勿再加第二次。 |
| WHM | OF_E28_WHM_KIT=1。前端在 CnjSpecOverlay 之後，使用 Path.Combine(project, "data/jobs")，避免套用文件裡不存在的區域變數。伺服器在 LoadManifest 後。 |
| WAR | OF_E28_KIT_WAR=1。RoleActionCatalog.Extend 之後、Apply 之前 Prepare。JobData.cs 54 的 OF_MRD_CLASS_SPEC 之後覆蓋 WAR/MRD。保留六個測試標記。 |
| MNK | OF_E28_KITS 清單含 MNK 才呼叫，僅傳 MNK 給共用多職業 overload。保留 Casting.cs 285 既有 PGL 加成。Kit.cs 389 已改 cast?.Id，不能套舊 H6 錨點。 |
| SCH | OF_E28_KIT_SCH=1。依摘要預設不產出，須先核對 ACN。當前 manifest 中新增 20 個技能無 ID 重複，仍須重跑 SCH 資料檢查及 ACN 回歸。Kit.cs 395 後已改成 cast 分支。WAR、SCH 都使用 e28Rules，戰鬥呼叫各自限制 JobId。 |

## 其他 16 份暫不共用套用

| 職業 | 合併位置與衝突 |
|---|---|
| DRG | E28Kits.Enabled 用 != "0"，未設即開。ExtendCatalog 還會掃同層其他 catalog.json（PLD、WAR、DRK）。改為明確白名單才能接 H1–H4。與主樹重疊 6 個 ID，不能單純 append。 |
| AST | H2/H4 與 DRG 重複，保留單一 Resolve。H1 的 astrologian.json 與 H3 的 strategy.json 要另設明確開關。AstCastReduction 接在 SAM 基準調整之後。 |
| DRK | 先通過 catalog、curated、kit、strategy、spec 選路，再接 DarkKnightRestriction/Transactions/Tick。不要讓無關職業提早 return。 |
| GNB | H1 與 RDM H4 同為 actor.PermanentLevel >= fromLevel，只留一次。UseUtility 的 else if 要與 DNC 共用同一分支鏈。 |
| RDM | 不重複 H4。另接 Dualcast、加速、白黑魔元消耗。Casting.cs 共用加速和瞬發判斷。 |
| DNC | dancer 鍵、狀態判斷及工具 GCD 要整組接。SpecRotation.cs 32 的 SpecOffGlobal 必須與 SMN 合成一次，保留現有 CastSelfUtility。 |
| SMN | rotation-ACN 0001、0003、0002 後，先處理 SCH，再做 D2 只換 SMN 清單。D1 在 arcanist-rotation.json 之後，不能覆寫 ACN。 |
| SAM | H7b 更改 Casting.cs 96 施法時間，AST 另加減秒。comboPositionalPotency 與 DRG 只註冊一次，兩個 potency helper 依職業分流。 |
| BRD | Merge 在 ApplyQuestLocks 前，Finish 在 CheckValues 無錯後。以職業開關包兩處，避免有檔即觸發。取代 ARC 對 BRD 的舊 overlay，保留 ARC。 |
| MCH | 依 HOOKS 第二節可數出 7 處（Casting 2、Kit 4、GameplayKeys 1），READY 提 9。先核對實作與開關，ClassJob 31 不在 ClientQuests.cs 122–124。 |
| NIN | overlay/rogue-starter.json 與現行 7 個 ID 重疊。先與 c5-shb-jobs 逐欄核對 D1–D7，連同 8 個 gameplay 鍵及 NinjaGaugeTransactions 一起驗。 |
| PCT | 與 c5-dt-jobs 相同列只留一份。PCT cast utility、瞬發、GCD、PlanDamageLoop 要連同鍵表測，不能只複製 manifest。 |
| PLD | 先整合 PLD allowed/role/project 清單與 SupersededAbilities，再重跑 GLA。不可覆蓋 shared starter 或無條件換 spec。 |
| RPR | 起始技能歸本 kit。ReaperTransactions 置於 consumesStatus 後，ExpireBoundGauges 在 GenerateGauges 後。StatusLevelWindow 需保留上限。 |
| SGE | 起始技能歸本 kit。Tier A/B 互斥，B 要一起接 GameplayKeys、Gameplay.IsAttack 與 Enemies、EncounterEffects 兩種護盾耗盡。 |
| VPR | Tier A/B 互斥。與 c5-dt-jobs 重疊列先對齊，VprSpend 在一般 gaugeCost 前，注意 SAM/MCH 的 GCD 調整。 |

新增職業進入清單仍需處理 ClientQuests.cs 的職業對應、等級上限、職業任務與啟用條件。資料存在不代表能執行。
