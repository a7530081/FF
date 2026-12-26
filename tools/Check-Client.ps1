param([switch]$Render,[switch]$FullRun,[switch]$Origins,[switch]$Quarry,[switch]$FinalTrial,[switch]$Archer,[switch]$Identities,[switch]$RaceEquipment)
$ErrorActionPreference = 'Stop'
$projectPath = Split-Path $PSScriptRoot
$workspacePath = $projectPath
$env:APPDATA = Join-Path $workspacePath 'work/client-user'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME = Join-Path $workspacePath 'work/engine_route/dotnet-home'
$serverExe = Join-Path $workspacePath 'work/engine_route/dotnet/dotnet.exe'
$serverDll = Join-Path $projectPath 'src/Reimagined.Server/bin/Release/net8.0/Reimagined.Server.dll'
$testState = Join-Path $projectPath 'state/test-work/godot-integration'
$isolatedCreation = $Identities -or $RaceEquipment -or $Archer -or $Origins
if ($isolatedCreation) {
    $testRoot = (Resolve-Path -LiteralPath (Join-Path $projectPath 'state/test-work')).Path
    $testState = Join-Path $testRoot ('creator-' + [Guid]::NewGuid().ToString('N'))
}
$serverLog = Join-Path $workspacePath 'work/client-server.log'
$serverError = Join-Path $workspacePath 'work/client-server-error.log'
$serverProcess = Start-Process -FilePath $serverExe -ArgumentList @('"'+$serverDll+'"','--project-root','"'+$projectPath+'"','--state','"'+$testState+'"','--listen','http://127.0.0.1:17431') -WindowStyle Hidden -PassThru -RedirectStandardOutput $serverLog -RedirectStandardError $serverError
try {
    $mode = if ($Identities -or $RaceEquipment) { '--identities' } elseif ($Archer) { '--archer' } elseif ($Origins) { '--origins' } elseif ($FullRun -or $Quarry -or $FinalTrial) { '--full-run' } else { '--integration' }
    $modes = @($mode)
    if ($RaceEquipment) { $modes += '--race-gear' }
    if ($Quarry -or $FinalTrial) { $modes += '--quarry' }
    if ($FinalTrial) { $modes += '--final-trial' }
    $godot = Join-Path $workspacePath 'work/engine_route/godot/Godot_v4.7.2-stable_win64_console.exe'
    $clientPath = Join-Path $projectPath 'src/Reimagined.Client'
    $clientLog = Join-Path $workspacePath 'work/client-integration.log'
    $syntaxLog = Join-Path $workspacePath 'work/client-parse.log'
    & $godot --headless --path $clientPath --log-file $syntaxLog --check-only --script res://Main.gd
    if ($LASTEXITCODE -ne 0 -or (Select-String -LiteralPath $syntaxLog -Pattern 'SCRIPT ERROR:' -Quiet)) {
        throw "Godot could not compile the client. See $syntaxLog"
    }
    if ($Render) {
        $clientProcess = Start-Process -FilePath $godot -ArgumentList (@('--path','"'+$clientPath+'"','--log-file','"'+$clientLog+'"','--position','-1800,-1000','--') + $modes) -WindowStyle Hidden -PassThru
        while (-not $clientProcess.WaitForExit(2000)) {
            if ((Test-Path -LiteralPath $clientLog) -and (Select-String -LiteralPath $clientLog -Pattern '^SCRIPT ERROR:' -Quiet)) {
                Stop-Process -Id $clientProcess.Id
                throw "Godot reported a runtime script error. See $clientLog"
            }
        }
        if ($clientProcess.ExitCode -ne 0) { throw "Client render check failed: $($clientProcess.ExitCode)" }
    } else {
        & $godot --headless --path $clientPath --log-file $clientLog -- @modes
        if ($LASTEXITCODE -ne 0) { throw "Client check failed: $LASTEXITCODE" }
    }
} finally {
    if (-not $serverProcess.HasExited) { Stop-Process -Id $serverProcess.Id }
    if ($isolatedCreation -and (Test-Path -LiteralPath $testState)) {
        $resolved = (Resolve-Path -LiteralPath $testState).Path
        if ((Split-Path $resolved -Parent) -eq $testRoot -and (Split-Path $resolved -Leaf) -match '^creator-[a-f0-9]{32}$') {
            Remove-Item -LiteralPath $resolved -Recurse -Force
        }
    }
}
