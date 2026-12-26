param([string]$Label = ('perf-' + (Get-Date -Format 'yyyyMMdd-HHmmss')),[switch]$Visible,[switch]$WorkstationGc)
# -WorkstationGc sets DOTNET_gcServer=0 for the authority process only (A/B for the server stall).
if ($WorkstationGc) { $env:DOTNET_gcServer = '0' }
# Opt-in rendered frame-time measurement (PerfProbe.gd). Isolated save state, muted audio.
# Uses the server build that Play.cmd runs (state/local-runtime/server) without rebuilding it.
# Output: evidence/client/perf/<Label>.json ; summarise with tools/perf/summarize_perf.py
$ErrorActionPreference = 'Stop'
$projectPath = Split-Path $PSScriptRoot
$output = Join-Path $projectPath "evidence/client/perf/$Label.json"
if (Test-Path -LiteralPath $output) { throw "Refusing to overwrite $output" }
$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback,17431)
try { $listener.Start() } catch { throw 'The local game port is in use. Close the other local game instance first.' } finally { $listener.Stop() }
$env:APPDATA = Join-Path $projectPath 'work/client-user'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME = Join-Path $projectPath 'work/engine_route/dotnet-home'
# Timestamps on the authority's own request log lines (process environment only; no code or config change).
$env:Logging__Console__FormatterName = 'simple'
$env:Logging__Console__FormatterOptions__TimestampFormat = 'HH:mm:ss.fff '
$serverExe = Join-Path $projectPath 'work/engine_route/dotnet/dotnet.exe'
$serverDll = Join-Path $projectPath 'state/local-runtime/server/Reimagined.Server.dll'
if (-not (Test-Path -LiteralPath $serverDll)) { $serverDll = Join-Path $projectPath 'src/Reimagined.Server/bin/Release/net8.0/Reimagined.Server.dll' }
$testRoot = (Resolve-Path -LiteralPath (Join-Path $projectPath 'state/test-work')).Path
$testState = Join-Path $testRoot ('perf-' + [Guid]::NewGuid().ToString('N'))
$logs = Join-Path $projectPath 'work'
$server = Start-Process -FilePath $serverExe -ArgumentList @('"'+$serverDll+'"','--project-root','"'+$projectPath+'"','--state','"'+$testState+'"','--listen','http://127.0.0.1:17431') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logs 'perf-server.log') -RedirectStandardError (Join-Path $logs 'perf-server-error.log')
try {
    $deadline = [DateTime]::UtcNow.AddSeconds(15)
    $running = $false
    do {
        if ($server.HasExited) { throw 'Server exited. See work/perf-server-error.log' }
        try { $running = (Invoke-RestMethod -Uri 'http://127.0.0.1:17431/health' -TimeoutSec 1).status -eq 'ok' } catch { Start-Sleep -Milliseconds 150 }
    } while (-not $running -and [DateTime]::UtcNow -lt $deadline)
    if (-not $running) { throw 'Server did not respond.' }
    $godot = Join-Path $projectPath 'work/engine_route/godot/Godot_v4.7.2-stable_win64_console.exe'
    $clientPath = Join-Path $projectPath 'src/Reimagined.Client'
    $clientLog = Join-Path $logs 'perf-client.log'
    $arguments = @('--path','"'+$clientPath+'"','--log-file','"'+$clientLog+'"')
    if (-not $Visible) { $arguments += @('--position','-1800,-1000') }
    $arguments += @('--','--integration','--perf',"--perf-label=$Label")
    $style = if ($Visible) { 'Normal' } else { 'Hidden' }
    $client = Start-Process -FilePath $godot -ArgumentList $arguments -WindowStyle $style -PassThru
    if (-not $client.WaitForExit(300000)) { Stop-Process -Id $client.Id; throw 'Perf client timed out.' }
    Stop-Process -Id $server.Id
    $server.WaitForExit(5000) | Out-Null
    Copy-Item -LiteralPath (Join-Path $logs 'perf-server.log') -Destination (Join-Path $projectPath "evidence/client/perf/$Label.server.log")
    "client exit$($client.ExitCode); server dll $serverDll ($((Get-Item $serverDll).LastWriteTime)); output $output"
} finally {
    if (-not $server.HasExited) { Stop-Process -Id $server.Id }
    if (Test-Path -LiteralPath $testState) {
        $resolved = (Resolve-Path -LiteralPath $testState).Path
        if ((Split-Path $resolved -Parent) -eq $testRoot -and (Split-Path $resolved -Leaf) -match '^perf-[a-f0-9]{32}$') { Remove-Item -LiteralPath $resolved -Recurse -Force }
    }
}
