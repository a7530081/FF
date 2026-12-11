# 66079 現行目錄的戰鬥結果綁定

**套用順序為 05、06、07、08、07b。** 07 把 QB35 綁到執行時使用的 `playable.json` 與歷史 `definitions-e25c.json`。在同一份輸入上重跑 E25d 生成器時，現行定義與 R0 保留清單原先都會遺失這個欄位。07b 在 R0 合併之後，對兩組輸出的 66079、序列 2 寫入經比對的結果 ID。已安裝的 `playable.json` 已有 QB35，所以修補檔只改 E25d 生成器與 `definitions-e25d.json`。

來源為 `data/story/msq/quests/66079.json:145` 的唯一 `QUESTBATTLE0=35` 及同檔 `:246` 的第二序列完成條件。偽監聽項目 5020000 表示戰鬥結果，與 `data/original-client/quest-battles/35.json:56` 的監聽資料和 `resultSequence=2` 相符。生成器會比對任務、戰鬥、序列與唯一結果監聽項目，資料矛盾時會報錯。這不變更 EObj 與戰鬥能力開關。

兩次完整生成的六份輸出都做了結構化比對。518 筆定義與 187 筆可玩清單各補一處結果 ID，其餘四份輸出所有欄位相同。比較紀錄在 `generator-results.json`，重跑程式為 `verify-generation.py`。套用修補檔後，兩種 autocrlf 設定的目標內容雜湊均與生成測試版相符，JSON 保留純 CRLF，紀錄在 `apply-false.json` 與 `apply-true.json`。

最終堆疊在獨立副本通過 Quests.Checks 53/53，規則走查 178 個任務到交付，另有 9 個行會對話走專用流程。獨立的 K1 走查維持 33/34，原有缺口為 66728 序列 2 的進入區域條件。

## 重跑

先照 `../../08-eobj/verify-quests.md` 在全新的 Codex 本機副本套好 05–08 並備妥指定的 Quests fixtures。下列工作目錄是該副本根目錄。沿用 08 指南定義的本機 `$python` 與 `$dotnet`。套上 07b 前，必須在獨立副本備齊 08 的 `data-evidence.json` 所列三個生成輸入，依其相對路徑複製並核對 SHA256。這些檔案只用於離線重播。請用新目錄名存放生成輸出。

```powershell
$sync = 'D:\Download\remake\work\codex\arr-base\07-quest-battle\catalog-sync'
$clone = (Get-Location).Path
$inputs = (Get-Content -Raw -Encoding utf8 (Join-Path $sync '..\..\08-eobj\data-evidence.json') | ConvertFrom-Json).source_dependencies.psobject.Properties
foreach ($entry in $inputs) {
    $rel = $entry.Name
    if (!(Test-Path -LiteralPath $rel)) {
        New-Item -ItemType Directory -Path (Split-Path $rel) -Force | Out-Null
        Copy-Item -LiteralPath (Join-Path 'D:\Download\remake' $rel) -Destination $rel
    }
    if ((Get-FileHash -LiteralPath $rel).Hash -ne $entry.Value) { throw "fixture 不符 $rel" }
}
$priorTargets = @('data/original-client/quests/definitions-e25d.json','data/original-client/quests/playable.json','src/Reimagined.Runs/ClientQuests.cs','tests/Reimagined.Quests.Checks/Program.cs','work/e25d/tools/build_playable_e25d.py','work/original-client-run/test_event_flow.py')
git add --update -- @priorTargets
CheckExit
& $python -I -B -X utf8 work/e25d/tools/build_playable_e25d.py .catalog-before
CheckExit
& $python -B (Join-Path $sync 'apply-07b.py') --root $clone
CheckExit
& $python -I -B -X utf8 work/e25d/tools/build_playable_e25d.py .catalog-after
CheckExit
& $python -I -B (Join-Path $sync 'verify-generation.py') .catalog-before .catalog-after
CheckExit
$env:REIMAGINED_QUESTS_TMP = Join-Path $clone 'lane-events/quest-checks-07b'
& $dotnet run --project tests/Reimagined.Quests.Checks --no-restore --disable-build-servers -p:UseSharedCompilation=false
CheckExit
```
