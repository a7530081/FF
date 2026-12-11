# 08 離線檢查重跑

在 Windows PowerShell 執行。需要既有的本機 Git、.NET SDK 8.0.428 與專案的 Python 環境。每次建立新的副本，並在副本根目錄執行所有建置與測試。以下只使用本機 Git 物件與本機空套件來源。四項測試均無監聽服務或視窗。

```powershell
$ErrorActionPreference = 'Stop'
$repo = 'D:\Download\remake'
$layer = Join-Path $repo 'work\codex\arr-base\08-eobj'
$clone = Join-Path $layer ('local-' + [Guid]::NewGuid().ToString('N'))
$base = 'c62ae1760c82ea606bfab278c74213632d634958'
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
& $python -B (Join-Path $layer 'apply-08.py') --root $clone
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
$env:REIMAGINED_QUESTS_TMP = Join-Path $clone 'lane-events/quest-checks-08'
$offline = New-Item -ItemType Directory -Path (Join-Path $clone '.offline-packages')
& $dotnet restore tests/Reimagined.Quests.Checks --source $offline.FullName -p:NuGetAudit=false -p:UseSharedCompilation=false --disable-build-servers
CheckExit
& $dotnet run --project tests/Reimagined.Quests.Checks --no-restore --disable-build-servers -p:UseSharedCompilation=false
CheckExit
```

只從原專案複製上列三個歷史可玩清單，雜湊見同層 `test-results.json`。儲存測試在副本的 `lane-events/quest-checks-08` 產生合成資料，無須讀取既有存檔或複製 state。已驗證結果為場景流程 61/61、戰鬥結果 12/12、事件流程 65/65、Quests.Checks 53/53。兩份 EOL 紀錄包含六個修補目標的正規化 SHA；與隔離測試版逐檔一致。一般 EObj 讀條、客戶端完成回報與實際進度仍待實機。
