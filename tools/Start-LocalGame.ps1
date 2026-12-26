param([switch]$Verify)
$ErrorActionPreference = 'Stop'
$projectPath = Split-Path $PSScriptRoot
$workspacePath = $projectPath
$routeTools = Join-Path $workspacePath 'work/engine_route'
$dotnet = Join-Path $routeTools 'dotnet/dotnet.exe'
$godot = Join-Path $routeTools 'godot/Godot_v4.7.2-stable_win64.exe'
$clientPath = Join-Path $projectPath 'src/Reimagined.Client'
$runtime = Join-Path $projectPath 'state/local-runtime'
$serverOutput = Join-Path $runtime 'server'
$serverDll = Join-Path $serverOutput 'Reimagined.Server.dll'
$savePath = Join-Path $projectPath $(if ($Verify) { 'state/test-work/launcher' } else { 'state/server-v31' })
$endpoint = 'http://127.0.0.1:17431'
foreach ($file in @($dotnet,$godot)) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Game runtime is missing: $file" }
}

# An existing server could be using the same files. Start and own one process only.
$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback,17431)
try { $listener.Start() }
catch { throw 'The local game port is in use. Close the other local game instance first.' }
finally { $listener.Stop() }

New-Item -ItemType Directory -Path $runtime -Force | Out-Null
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME = Join-Path $routeTools 'dotnet-home'
& $dotnet build (Join-Path $projectPath 'src/Reimagined.Server/Reimagined.Server.csproj') -c Release -o $serverOutput --nologo --verbosity quiet
if ($LASTEXITCODE -ne 0) { throw 'Unable to build the local game server.' }
$server = Start-Process -FilePath $dotnet -ArgumentList @('"'+$serverDll+'"','--project-root','"'+$projectPath+'"',
    '--state','"'+$savePath+'"','--listen',$endpoint) -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $runtime 'server.log') -RedirectStandardError (Join-Path $runtime 'server-error.log')
try {
    $deadline = [DateTime]::UtcNow.AddSeconds(12)
    $running = $false
    do {
        if ($server.HasExited) { throw "Local game service exited. See $runtime\server-error.log" }
        try { $running = (Invoke-RestMethod -Uri "$endpoint/health" -TimeoutSec 1).status -eq 'ok' }
        catch { Start-Sleep -Milliseconds 120 }
    } while (-not $running -and [DateTime]::UtcNow -lt $deadline)
    if (-not $running) { throw "Local game service did not respond. See $runtime\server.log" }

    $gameArgs = @('--path','"'+$clientPath+'"','--log-file','"'+(Join-Path $runtime 'client.log')+'"')
    if ($Verify) {
        $client = Start-Process -FilePath $godot -ArgumentList (@('--headless') + $gameArgs + @('--','--smoke')) `
            -WindowStyle Hidden -PassThru -Wait
    } else {
        $client = Start-Process -FilePath $godot -ArgumentList $gameArgs -PassThru -Wait
    }
    if ($client.ExitCode -ne 0) { throw "Game exited with code $($client.ExitCode). See $runtime\client.log" }
} finally {
    if (-not $server.HasExited) { Stop-Process -InputObject $server }
}
