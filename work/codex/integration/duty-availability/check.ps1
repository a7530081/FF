# Isolated offline build. The executable calls Bridge.Load/Handle directly.
param([switch]$Combat,[switch]$Adjusted,[switch]$Equipment,[switch]$Synced,[switch]$Titan,[switch]$TitanSystems,[switch]$VigilSystems,[switch]$VigilRewardWeapon,[switch]$WindSystems,[switch]$Leviathan,[switch]$FinaleRelay,[switch]$Isolated)
if ((@($Combat,$Adjusted,$Equipment,$Synced,$Titan,$TitanSystems,$VigilSystems,$VigilRewardWeapon,$WindSystems,$Leviathan,$FinaleRelay) | Where-Object {$_}).Count -gt 1) {throw 'Choose one mode'}
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$feed = Join-Path $root 'work/engine_route/nuget'
if ($Isolated) {
    foreach ($part in 'work','work/e27','work/e27/suite','work/e27/suite/results') {
        $folder=Get-Item -LiteralPath (Join-Path $root $part)
        if (-not $folder.PSIsContainer -or ($folder.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Unexpected suite directory' }
    }
    $out=Join-Path $root ('work/e27/suite/results/finale-live-host-'+[guid]::NewGuid().ToString('N'))
    $created=New-Item -ItemType Directory -Path $out
    if ($created.FullName -ne $out) { throw 'Wrong suite output path' }
    Write-Output $created.Name
} else {
    $out = Join-Path $PSScriptRoot '_out'
    [void][IO.Directory]::CreateDirectory($out)
}
if ((Get-Item -LiteralPath $out).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected output link'}
$set = @{
    DOTNET_CLI_HOME=$out; DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_NOLOGO='1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE='0'; DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='0'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    DOTNET_PROCESSOR_COUNT='2'; DOTNET_DbgEnableMiniDump='0'; TEMP=$out; TMP=$out
    NUGET_PACKAGES=(Join-Path $out nuget)
}
$old = @{}
Push-Location -LiteralPath $root
try {
    foreach ($k in $set.Keys) {
        $old[$k] = [Environment]::GetEnvironmentVariable($k,'Process')
        [Environment]::SetEnvironmentVariable($k,$set[$k],'Process')
    }
    $proj = Join-Path $PSScriptRoot 'DutyAvailability.Checks.csproj'
    & $net build $proj -c Release --source $feed --artifacts-path $out --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -v:q -m:2
    if ($LASTEXITCODE) {throw 'Duty availability build failed'}
    $dll = Join-Path $out 'bin/DutyAvailability.Checks/release/DutyAvailability.Checks.dll'
    if ($FinaleRelay) {& $net $dll --finale-relay} elseif ($Leviathan) {& $net $dll --leviathan} elseif ($WindSystems) {& $net $dll --wind-systems} elseif ($VigilRewardWeapon) {& $net $dll --vigil-reward} elseif ($VigilSystems) {& $net $dll --vigil-systems} elseif ($TitanSystems) {& $net $dll --titan-systems} elseif ($Titan) {& $net $dll --titan} elseif ($Combat) {& $net $dll --combat} elseif ($Adjusted) {& $net $dll --adjusted} elseif ($Equipment) {& $net $dll --equipment} elseif ($Synced) {& $net $dll --synced} else {& $net $dll}
    if ($LASTEXITCODE) {throw 'Duty availability validation failed'}
} finally {
    Pop-Location
    foreach ($k in $old.Keys) {[Environment]::SetEnvironmentVariable($k,$old[$k],'Process')}
}
