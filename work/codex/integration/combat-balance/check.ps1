# Synthetic host only. No network, game client, real state path or service loop.
param([switch]$Range)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$feed = Join-Path $root 'work/engine_route/nuget'
$out = Join-Path $root 'work/e27/suite/field-balance'
[void][IO.Directory]::CreateDirectory($out)
if ((Get-Item -LiteralPath $out).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected output link'}
$settings = @{
  DOTNET_CLI_HOME=$out; DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_NOLOGO='1'
  DOTNET_GENERATE_ASPNET_CERTIFICATE='0'; DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='0'
  DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
  DOTNET_PROCESSOR_COUNT='2'; DOTNET_DbgEnableMiniDump='0'; TEMP=$out; TMP=$out
  NUGET_PACKAGES=(Join-Path $out 'nuget')
}
$old = @{}
Push-Location -LiteralPath $root
try {
    foreach ($key in $settings.Keys) {
        $old[$key]=[Environment]::GetEnvironmentVariable($key,'Process')
        [Environment]::SetEnvironmentVariable($key,$settings[$key],'Process')
    }
    & $net build (Join-Path $PSScriptRoot 'CombatBalance.Checks.csproj') -c Release --source $feed --artifacts-path $out --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -p:ServerV2=true -m:1 -v:q
    if ($LASTEXITCODE) {throw 'Balance test build failed'}
    $assembly = Join-Path $out 'bin/CombatBalance.Checks/release/CombatBalance.Checks.dll'
    if ($Range) { & $net $assembly --range } else { & $net $assembly }
    if ($LASTEXITCODE) {throw 'Balance test failed'}
} finally {
    Pop-Location
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key,$old[$key],'Process') }
}
