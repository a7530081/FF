# 製作與採集職業的離線驗證

**可試用**　11 職共 22 筆入會和領工具的任務已接到主機。選用後，主機核對 33 步場景、位置、前置與回應。8 個製作職限城內，3 個採集職可選擇開放野外移動。回到戰鬥職需要換回已解鎖職業的實體武器。

**仍待實機確認**　任務對話、工具換職與移動已做離線重播。後續 33 筆交件中，32 筆已經接到預設關閉的主機入口並以合成選格驗證，66149 拒絕單次交付。客戶端選格仍缺實機證據，前端沒有啟用實際轉送。

## 開關與權限

| 作用 | 條件 | 主機預期行為 |
| --- | --- | --- |
| 職業資料 | `OF_DOH=1` | 載入 ClassJob 8 至 18，按職業各自累積等級。保留戰鬥技能池檢查，不允許用新角建立、手動解鎖、同伴指令或一般切職繞過入會。 |
| 入會與領工具 | 再開 `OF_DOH_INTRO=1`、`OF_SCENES_NEW=1`，任務服務可用 | 已有兵裝系統或完成符合條件的戰鬥職 10 級任務才列出入會資格。入會不給工具。交付入門任務後才解鎖。背包無法收取獎勵時保留任務。 |
| 換裝 | 既有 `OF_CLASS_CHANGE` 不得為 0，城內且未進入戰鬥、副本、換區等狀態 | 核對手上工具、職業與已領獎紀錄，同一筆交易收起不相容裝備。同職換工具不重新換區。裝有特職水晶時必須先依原規則處理水晶。 |
| 採集職野外移動 | `OF_DOH=1`、`OF_DOH_FIELD=1` | MIN、BTN、FSH 需已解鎖並裝備對應工具。無戰鬥技能、同伴、擊殺經驗或掉落。關閉後僅可續接已保存的採集區域，再回城換回戰鬥武器。新地點被拒絕不扣傳送費。 |
| 交件主機 | 入會條件另加 `OF_DOH_HANDIN=65741` 或其他已核准的完整清單 | 主機確認完整前置鏈、已領獎、等級、對應工具、接取狀態與逐格實物。只有明確確認獎勵才能扣貨。 |

## 來源與測試界限

- `data/original-client/systems/doh-stage1/stage1.json` 提供 11 職、入門任務、獎勵、需求與 54 個非戰鬥行動編號。行動查詢依職業、等級和任務條件過濾。此表沒有漁師行動，另見 `data/original-client/e27-sys-fishing/spots.json`。本測試不推論行動效果、採集成功率或咬鉤條件。
- `data/original-client/items/items.json` 核對工具槽位、類別、等級與物品資料。[入會步驟](../artisan-front/plans.json) 由同目錄的 `verify.py` 對應場景與 NPC。主機另核對載入的常駐 NPC、區域、實例及 6 公尺內的三維位置。來源或步驟檔異動需核對後更新摘要，不能直接沿用測試結果。
- [交件核對](../artisan-front/handins.md) 列出 11 筆直接單格、15 筆動態單格和 6 筆三格各一件。離線依此要求單格同品質足量，三格必須各取一件，暫允許三格混合品質。客戶端是否支援混交或單格跨堆疊仍待確認。交換使用容器、格位、物品、原數量、交件數、品質的快照。拒絕重複、過期、穿戴中、改裝或已損耗物品。收款、指定獎勵與染色均先在交易副本處理，失敗不扣貨。
- `data/original-client/quests/e27-doh-GSM/66149.json` 的工作序列是 1 查驗、2 交付、255 回報。第二個 NPC 1004097 與委託人 1004093 不同，現有單次交易不能替代這個流程。即使背包足量也禁止註冊和結算。
- `tests/Reimagined.Artisan.Checks` 使用全新合成角色。兵裝資格、等級及交件材料為測試準備資料，沒有驗證從零取得原料。實際經過任務主機、規則、背包、儲存與重新載入，並在現有區域 140 測試移動及傳送回 130。無需啟動遊戲或監聽服務。

## 交件主機合約

以下是本機規則主機和離線前端約定的訊息。使用者提供的 Lua 場景能核對物品、數量與流程，尚無法判斷客戶端實際回傳的格位。合成測試可以明確提供格位，實機的普通背包交件仍不轉送。

`OF_DOH_HANDIN` 只接受互不重複的五位 ASCII 任務編號，逗號分隔且不含空白。值 `1`、未知編號、漏列低階前置、重疊的現有試驗、66149、來源摘要不符都不會新增交件。前置可以無序列出，例如 `65675,65741`。還需要入會相關開關。清單不涵蓋任何自動發放或自動扣件權限。

| 主機操作 | 需要的依據 | 成功後的狀態 |
| --- | --- | --- |
| `artisan-offer` | 正確職業、主手、已領獎前置、等級與接取者，已確認接取場景 | 任務進度 255，未扣貨 |
| `artisan-select` | 交給正確收件者。提供本人實選的 `container`、`slot`、`itemId`、`beforeCount`、`quantity`、`hq`，不接受從需求表推算的格位 | 只保留一份短期選取狀態，沒有扣貨或發獎 |
| `artisan-cancel` | 對應選取時的 `selectionCtx` 和取消結果 | 清除選取，任務仍可交付 |
| `artisan-confirm` | 相同角色、收件者、交件與獎勵場景順序、原 `selectionCtx`、更新的請求編號，以及獎勵確認。無選獎時 `choice=-1` | 再驗背包、任務與位置，通過後只結算一次。回覆中的變更格是最終內容，包含直接覆用剛釋出的格位 |

- `ArtisanRouteGate` 依[核對表](../artisan-front/handin-plans.json)核對常駐角色、三維位置與場景。`ArtisanHandInHost` 的選取暫存不寫入角色檔。預設有效期最多 60 秒或 3,600 個伺服器更新週期。轉頭、移動、跨區、換角、其他交談、斷線、庫存變更、取消或不完整確認都需重新選擇。時間和位移門檻為本機保護規則，未宣稱等同官方。
- `QuestHost` 會拒絕一般接取、回報、交件與測試代領，保留放棄任務的途徑。交易最終交由 `RunService.QuestArtisanHandIn` 在原獎勵交易裡處理。背包空間不足、選獎錯誤與過期選格均不扣貨。
- 65741 先獨立重播，再跑 32 筆對照。五筆不同交付角色皆已驗證交給原接取者時會被拒絕。另一組完全獨立的低階規則測試涵蓋重送、混合品質、染色、重讀合成角色及發獎失敗回滾。

本輪隔離驗證通過 2,741 項斷言，建置零警告、零錯誤。這些數字涵蓋拒絕與回滾情境，並不代表已在客戶端遊玩過的任務數。

## 從專案根目錄重跑

測試使用專案既有工具與本機資料，輸出集中於已忽略的 `.scratch/`。建議使用獨立 PowerShell 程序，以下環境變數只需在該程序有效。

```powershell
$ErrorActionPreference='Stop'
$art=(Join-Path (Get-Location) 'work/codex/integration/artisan/.scratch')
$env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
$env:DOTNET_NOLOGO='1'
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='1'
$env:DOTNET_CLI_HOME="$art/home"
$env:NUGET_PACKAGES="$art/packages"
New-Item -Force -ItemType Directory -Path "$art/empty" | Out-Null
& work/engine_route/dotnet/dotnet.exe build tests/Reimagined.Artisan.Checks/Reimagined.Artisan.Checks.csproj -c Release --artifacts-path "$art/binout" --disable-build-servers -p:UseSharedCompilation=false --source "$art/empty" -p:NuGetAudit=false -v:q -clp:ErrorsOnly
if ($LASTEXITCODE) {throw "build failed"}
& work/engine_route/dotnet/dotnet.exe "$art/binout/bin/Reimagined.Artisan.Checks/release/Reimagined.Artisan.Checks.dll"
if ($LASTEXITCODE) {throw "checks failed"}
```

## 下次集中實測

1. 以已有兵裝資格的角色測一次入會取消、重談、接受入門、回報領工具。重登入後確認資格消失，背包工具沒有重複。以漁師可同時核對 99 份餌。
2. 城內換上工具，核對職業與動作列，再前往採集區、回城、換回原武器。觀察是否有多餘讀圖、隊伍殘留或戰鬥技能仍可使用。
3. 待具備可驗證的選格回報後，再核對單格堆疊、三件分格、混合品質、取消與重試。66149 另記查驗是否扣貨、實際交付對象及最終回報的成功條件。在取得這些資料之前不開正式交件。
