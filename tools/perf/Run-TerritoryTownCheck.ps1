param([string]$Label = ('town-client-' + (Get-Date -Format 'yyyyMMdd-HHmmss')),[string]$Exits = '',[switch]$NoField,[switch]$Visible,[string]$ServerDll = '',[switch]$DungeonOnly,[int]$Port = 17431,[string]$Script = 'TerritoryTownCheck.gd',[string]$Job = '',[int]$ExitTerritory = 0)
# Rendered full-territory town check (tests/client/TerritoryTownCheck.gd) against an isolated local authority
# on port 17431, using the Release server build (src/Reimagined.Server/bin/Release, as tools/Check-Client.ps1)
# without rebuilding it: run `dotnet build -c Release` on the server first. -ServerDll overrides it.
# -Script TerritoryFieldCheck.gd runs the seamless-field check (gate -> field -> monster -> back) instead.
# Output: evidence/territories/w1t1/<Label>/check.json + screenshots. Vsync is switched off inside the check.
$ErrorActionPreference = 'Stop'
$projectPath = Split-Path (Split-Path $PSScriptRoot)
$output = Join-Path $projectPath ("evidence/territories/" + $(if ($Script -like "*Field*") { "w1f1" } else { "w1t1" }) + "/$Label")
if (Test-Path -LiteralPath (Join-Path $output 'check.json')) { throw "Refusing to overwrite $output" }
$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback,$Port)
try { $listener.Start() } catch { throw "Port $Port is in use. Close the other local game instance first (or pass -Port)." } finally { $listener.Stop() }
$env:APPDATA = Join-Path $projectPath 'work/client-user'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME = Join-Path $projectPath 'work/engine_route/dotnet-home'
$serverExe = Join-Path $projectPath 'work/engine_route/dotnet/dotnet.exe'
$serverDll = if ($ServerDll) { $ServerDll } else { Join-Path $projectPath 'src/Reimagined.Server/bin/Release/net8.0/Reimagined.Server.dll' }
if (-not (Test-Path -LiteralPath $serverDll)) { throw "Missing $serverDll (dotnet build src/Reimagined.Server -c Release)" }
$testRoot = (Resolve-Path -LiteralPath (Join-Path $projectPath 'state/test-work')).Path
$testState = Join-Path $testRoot ('town-' + [Guid]::NewGuid().ToString('N'))
$logs = Join-Path $projectPath 'work'
$server = Start-Process -FilePath $serverExe -ArgumentList @('"'+$serverDll+'"','--project-root','"'+$projectPath+'"','--state','"'+$testState+'"','--listen',"http://127.0.0.1:$Port") -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logs 'town-check-server.log') -RedirectStandardError (Join-Path $logs 'town-check-server-error.log')
try {
    $deadline = [DateTime]::UtcNow.AddSeconds(20)
    $running = $false
    do {
        if ($server.HasExited) { throw 'Server exited. See work/town-check-server-error.log' }
        try { $running = (Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 1).status -eq 'ok' } catch { Start-Sleep -Milliseconds 150 }
    } while (-not $running -and [DateTime]::UtcNow -lt $deadline)
    if (-not $running) { throw 'Server did not respond.' }
    $godot = Join-Path $projectPath 'work/engine_route/godot/Godot_v4.7.2-stable_win64_console.exe'
    $clientPath = Join-Path $projectPath 'src/Reimagined.Client'
    $clientLog = Join-Path $logs 'town-check-client.log'
    $script = Join-Path $projectPath ('tests/client/' + $Script)
    $arguments = @('--path','"'+$clientPath+'"','--log-file','"'+$clientLog+'"','--script','"'+$script+'"')
    if (-not $Visible) { $arguments += @('--position','-1800,-1000') }
    $arguments += @('--',"http://127.0.0.1:$Port","--label=$Label")
    if ($Exits) { $arguments += "--exits=$Exits" }
    if ($NoField) { $arguments += '--no-field' }
    if ($DungeonOnly) { $arguments += '--dungeon-only' }
    if ($Job) { $arguments += "--job=$Job" }
    if ($ExitTerritory) { $arguments += "--exit-territory=$ExitTerritory" }
    $style = if ($Visible) { 'Normal' } else { 'Hidden' }
    $client = Start-Process -FilePath $godot -ArgumentList $arguments -WindowStyle $style -PassThru
    if (-not $client.WaitForExit(1800000)) { Stop-Process -Id $client.Id; throw 'Town check timed out (30 min).' }
    "client exit $($client.ExitCode); server dll $serverDll ($((Get-Item $serverDll).LastWriteTime)); output $output"
} finally {
    if (-not $server.HasExited) { Stop-Process -Id $server.Id; [void]$server.WaitForExit(10000) }
    if (Test-Path -LiteralPath $testState) {
        $resolved = (Resolve-Path -LiteralPath $testState).Path
        if ((Split-Path $resolved -Parent) -eq $testRoot -and (Split-Path $resolved -Leaf) -match '^town-[a-f0-9]{32}$') { try { Remove-Item -LiteralPath $resolved -Recurse -Force } catch { "test state left at ${resolved}: $_" } }
    }
}
