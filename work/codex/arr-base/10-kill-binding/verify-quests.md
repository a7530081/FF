# 10 離線檢查重跑

在 Windows PowerShell 執行。需要既有的本機 Git、.NET SDK 8.0.428 與專案的 Python 環境。每次建立新的副本，並在副本根目錄執行所有建置與測試。以下只使用本機 Git 物件與本機空套件來源。四項測試均無監聽服務或視窗。

```powershell
$ErrorActionPreference = 'Stop'
$repo = 'D:\Download\remake'
$layer = Join-Path $repo 'work\codex\arr-base\10-kill-binding'
$clone = Join-Path $layer ('local-' + [Guid]::NewGuid().ToString('N'))
$base = '186bee62e940c3e4fd26746cda8b5bd18d9b93b2'
$python = Join-Path $repo 'work\original-client-study\venv\Scripts\python.exe'
$dotnet = Join-Path $repo 'work\engine_route\dotnet\dotnet.exe'
$prior06 = Join-Path $layer '..\06-scene-order\06-scene-order.patch'
function CheckExit { if ($LASTEXITCODE -ne 0) { throw "命令失敗 ($LASTEXITCODE)" } }

git -c safe.directory=D:/Download/remake clone --quiet --local --shared --no-checkout $repo $clone
CheckExit
Set-Location -LiteralPath $clone
git sparse-checkout set --cone src tests data config docs work/original-client-run work/e25c/out work/e25d/out work/e25d/tools work/e24/quest-tools/out work/e15/premerge-scenes
CheckExit
git -c advice.detachedHead=false checkout --quiet $base
CheckExit
$prior = Join-Path $layer '..\05-attune-align\05-attune-align.patch'
git apply --check --whitespace=error $prior
CheckExit
git apply --index --whitespace=error $prior
CheckExit
git apply --check --whitespace=error $prior06
CheckExit
git apply --index --whitespace=error $prior06
CheckExit
& $python -B (Join-Path $layer '..\07-quest-battle\apply-07.py') --root $clone
CheckExit
$priorTargets = @('data/original-client/quests/definitions-e25c.json', 'data/original-client/quests/playable.json', 'src/Reimagined.Runs/ClientQuests.cs', 'src/Reimagined.Runs/QuestBattles.cs', 'tests/Reimagined.Quests.Checks/Program.cs', 'work/original-client-run/scene_flow.py', 'work/original-client-run/test_scene_flow.py')
git add --update -- @priorTargets
CheckExit
& $python -B (Join-Path $layer '..\08-eobj\apply-08.py') --root $clone
CheckExit
$prior08 = @('data/original-client/quests/definitions-e25d.json','data/original-client/quests/playable.json','src/Reimagined.Runs/ClientQuests.cs','tests/Reimagined.Quests.Checks/Program.cs','work/e25d/tools/build_playable_e25d.py','work/original-client-run/test_event_flow.py')
git add --update -- @prior08
CheckExit
& $python -B (Join-Path $layer '..\07-quest-battle\catalog-sync\apply-07b.py') --root $clone
CheckExit
git add --update -- data/original-client/quests/definitions-e25d.json work/e25d/tools/build_playable_e25d.py
CheckExit
$deps = (Get-Content -Raw -Encoding utf8 (Join-Path $layer '..\08-eobj\data-evidence.json') | ConvertFrom-Json).source_dependencies.psobject.Properties
foreach ($entry in $deps) {
    $f = $entry.Name
    if (!(Test-Path -LiteralPath $f)) {
        New-Item -ItemType Directory -Force -Path (Split-Path $f) | Out-Null
        Copy-Item -LiteralPath (Join-Path $repo $f) -Destination $f
    }
    if ((Get-FileHash -LiteralPath $f).Hash -ne $entry.Value) { throw "fixture 不符 $f" }
}
& $python -B (Join-Path $layer '..\09-event-enemy\apply-09.py') --root $clone
CheckExit
$prior09 = @('data/original-client/quests/data-ready-e25d.json','work/e25d/tools/build_playable_e25d.py','src/Reimagined.Runs/ClientQuests.cs','tests/Reimagined.Quests.Checks/Program.cs','work/original-client-run/test_event_flow.py')
git add --update -- @prior09
CheckExit
& $python -I -B -X utf8 work/e25d/tools/build_playable_e25d.py .catalog-before
CheckExit
& $python -B (Join-Path $layer 'apply-10.py') --root $clone
CheckExit
& $python -I -B -X utf8 work/e25d/tools/build_playable_e25d.py .catalog-after
CheckExit
& $python -I -B -X utf8 (Join-Path $layer 'verify-policy.py') --root $clone
CheckExit

$results = Get-Content -LiteralPath (Join-Path $layer 'test-results.json') -Raw | ConvertFrom-Json
foreach ($fixture in $results.fixture_hashes) {
    $rel = $fixture.path
    if ($rel -notin @('work/e25c/out/playable-before-e25c.json',
                      'work/e25d/out/playable-before-e25d.json',
                      'work/e24/quest-tools/out/playable.installed-before-e24.json')) {
        throw "非允許的 fixture $rel"
    }
    $dest = Join-Path $clone $rel
    if (!(Test-Path -LiteralPath $dest)) {
        New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
        Copy-Item -LiteralPath (Join-Path $repo $rel) -Destination $dest
    }
    if ((Get-FileHash -LiteralPath $dest).Hash -ne $fixture.sha256) {
        throw "fixture 雜湊不符 $rel"
    }
}

& $python -I -B -X utf8 work/original-client-run/test_scene_flow.py
CheckExit
& $python -I -B -X utf8 work/original-client-run/test_quest_battle_result.py
CheckExit
& $python -I -B -X utf8 work/original-client-run/test_event_flow.py
CheckExit
$env:DOTNET_CLI_HOME = Join-Path $clone '.dotnet'
$env:DOTNET_NOLOGO = '1'
$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = '0'
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
$env:NUGET_PACKAGES = Join-Path $clone '.packages'
$env:REIMAGINED_QUESTS_TMP = Join-Path $clone 'lane-events/quest-checks-10'
$offline = New-Item -ItemType Directory -Path (Join-Path $clone '.offline-packages')
& $dotnet restore tests/Reimagined.Quests.Checks --source $offline.FullName -p:NuGetAudit=false -p:UseSharedCompilation=false --disable-build-servers
CheckExit
& $dotnet run --project tests/Reimagined.Quests.Checks --no-restore --disable-build-servers -p:UseSharedCompilation=false
CheckExit
```

生成所需三份離線輸入的路徑與雜湊見 08 的 data-evidence.json；測試使用的歷史清單雜湊見本層 test-results.json。Quests.Checks 僅在副本寫入合成存檔。已驗證結果為場景流程 61/61、戰鬥結果 12/12、事件流程 67/67、Quests.Checks 55/55。六個合成衝突均在產出目錄寫入任何 JSON 之前被拒絕，相鄰的 ToDo 綁定通過。三份來源輸入的雜湊均未改變。兩個 CRLF 副本六個目標的正規化 SHA 與測試版相同，三份資料維持純 CRLF。上游 small_gaps_e25d.py 僅單獨驗證本輪變更的 OPEN_COUNTERS 與 record_open_counters 部分，其他會重建 NPC、素材與現場分組的段落未執行。
