param([Parameter(Mandatory=$true)][string]$Script,[Parameter(Mandatory=$true)][string]$Out,[int]$Port = 17562,[string]$SeedState = '',[string[]]$ScriptArgs = @(),[string]$ServerDll = '',[int]$TimeoutMinutes = 40,[switch]$Visible,[string]$KeepState = '')
# Rendered client check against an isolated authority on a private port (never 17431) with a throw-away state directory.
# -SeedState: a directory whose files (careers.json, sessions.json) are COPIED into the throw-away state (the original is never touched).
# -Out: evidence directory relative to the project root (passed to the check as --out=<absolute>); refuses to overwrite check.json.
# The check receives:  <base url> --out=<abs> <ScriptArgs>.  Everything the run starts is stopped and removed at the end.
$ErrorActionPreference = 'Stop'
$projectPath = Split-Path (Split-Path $PSScriptRoot)
if ($Port -eq 17431) { throw 'Port 17431 is the player game; use a private port.' }
$outAbs = Join-Path $projectPath $Out
if (Test-Path -LiteralPath (Join-Path $outAbs 'check.json')) { throw "Refusing to overwrite $outAbs" }
New-Item -ItemType Directory -Force -Path $outAbs | Out-Null
$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback,$Port)
try { $listener.Start() } catch { throw "Port $Port is in use." } finally { $listener.Stop() }
$env:APPDATA = Join-Path $projectPath 'work/client-user'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME = Join-Path $projectPath 'work/engine_route/dotnet-home'
$serverExe = Join-Path $projectPath 'work/engine_route/dotnet/dotnet.exe'
$serverDll = if ($ServerDll) { $ServerDll } else { Join-Path $projectPath 'src/Reimagined.Server/bin/Release/net8.0/Reimagined.Server.dll' }
$testRoot = (Resolve-Path -LiteralPath (Join-Path $projectPath 'state/test-work')).Path
$testState = Join-Path $testRoot ('cc-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $testState | Out-Null
if ($SeedState) { Copy-Item -Path (Join-Path $SeedState '*') -Destination $testState -Recurse -Force }
$logs = Join-Path $projectPath 'work'
$serverLog = Join-Path $logs 'cc-server.log'
$server = Start-Process -FilePath $serverExe -ArgumentList @('"'+$serverDll+'"','--project-root','"'+$projectPath+'"','--state','"'+$testState+'"','--listen',"http://127.0.0.1:$Port") -WindowStyle Hidden -PassThru -RedirectStandardOutput $serverLog -RedirectStandardError (Join-Path $logs 'cc-server-error.log')
try {
    $deadline = [DateTime]::UtcNow.AddSeconds(30)
    $running = $false
    do {
        if ($server.HasExited) { throw 'Server exited. See work/cc-server-error.log' }
        try { $running = (Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 1).status -eq 'ok' } catch { Start-Sleep -Milliseconds 200 }
    } while (-not $running -and [DateTime]::UtcNow -lt $deadline)
    if (-not $running) { throw 'Server did not respond.' }
    $godot = Join-Path $projectPath 'work/engine_route/godot/Godot_v4.7.2-stable_win64_console.exe'
    $clientPath = Join-Path $projectPath 'src/Reimagined.Client'
    $clientLog = Join-Path $logs 'cc-client.log'
    $script = Join-Path $projectPath ('tests/client/' + $Script)
    $arguments = @('--path','"'+$clientPath+'"','--log-file','"'+$clientLog+'"','--script','"'+$script+'"')
    if (-not $Visible) { $arguments += @('--position','-1800,-1000') }
    $arguments += @('--',"http://127.0.0.1:$Port","--out=$outAbs") + $ScriptArgs
    $style = if ($Visible) { 'Normal' } else { 'Hidden' }
    $client = Start-Process -FilePath $godot -ArgumentList $arguments -WindowStyle $style -PassThru
    if (-not $client.WaitForExit($TimeoutMinutes * 60000)) { Stop-Process -Id $client.Id -Force; throw "Check timed out ($TimeoutMinutes min)." }
    "client exit $($client.ExitCode); server dll $serverDll ($((Get-Item $serverDll).LastWriteTime)); output $outAbs"
} finally {
    if (-not $server.HasExited) { Stop-Process -Id $server.Id -Force; [void]$server.WaitForExit(10000) }
    if ($KeepState -and (Test-Path -LiteralPath $testState)) {
        # A copy of the finished state (careers.json, sessions.json) for a later -SeedState run; stays under state/test-work.
        $keep = Join-Path $projectPath $KeepState
        if (Test-Path -LiteralPath $keep) { Remove-Item -LiteralPath $keep -Recurse -Force }
        New-Item -ItemType Directory -Force -Path $keep | Out-Null
        Copy-Item -Path (Join-Path $testState '*') -Destination $keep -Recurse -Force
    }
    if (Test-Path -LiteralPath $testState) {
        $resolved = (Resolve-Path -LiteralPath $testState).Path
        if ((Split-Path $resolved -Parent) -eq $testRoot -and (Split-Path $resolved -Leaf) -match '^cc-[a-f0-9]{32}$') { try { Remove-Item -LiteralPath $resolved -Recurse -Force } catch { "state left at ${resolved}: $_" } }
    }
}
