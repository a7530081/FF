# Offline only. Do not launch the host executable. No paths or arguments from outside the tree.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$out = Join-Path $root 'work/e27/suite/duty-identity'
[void][IO.Directory]::CreateDirectory($out)
if ((Get-Item -LiteralPath $out).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected link' }
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$feed = Join-Path $root 'work/engine_route/nuget'
$vars = @{
    DOTNET_CLI_HOME=$out; DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_NOLOGO='1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE='0'; DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='0'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    DOTNET_PROCESSOR_COUNT='2'; DOTNET_DbgEnableMiniDump='0'; TEMP=$out; TMP=$out
    NUGET_PACKAGES=(Join-Path $out 'nuget')
}
$old = @{}
Push-Location -LiteralPath $root
try {
    foreach ($k in $vars.Keys) {
        $old[$k] = [Environment]::GetEnvironmentVariable($k,'Process')
        [Environment]::SetEnvironmentVariable($k,$vars[$k],'Process')
    }
    $project = Join-Path $PSScriptRoot 'DutyIdentity.Checks.csproj'
    & $net build $project -c Release --source $feed --artifacts-path $out --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -p:ServerV2=true -v:q -m:1
    if ($LASTEXITCODE) {throw 'Duty identity build failed'}
    $dll = Join-Path $out 'bin/DutyIdentity.Checks/release/DutyIdentity.Checks.dll'
    $failed = @()
    foreach ($profile in 'base','systems','bound') {
        & $net $dll $profile
        if ($LASTEXITCODE) {$failed += $profile}
    }
    if ($failed.Count -gt 0) {throw "Duty identity checks failed for $failed"}
} finally {
    Pop-Location
    foreach ($k in $old.Keys) { [Environment]::SetEnvironmentVariable($k,$old[$k],'Process') }
}
