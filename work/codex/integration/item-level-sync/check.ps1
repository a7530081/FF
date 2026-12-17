# Offline, isolated stat computation. No game, listener, character file or build in the main tree.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$base = (Resolve-Path -LiteralPath (Join-Path $root 'work/e27/suite/results')).Path
if ((Get-Item -LiteralPath $base).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected output link' }
$out = Join-Path $base ('item-sync-' + [Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($out)
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$feed = Join-Path $root 'work/engine_route/nuget'
$vars = @{
    DOTNET_CLI_HOME=$out; DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_NOLOGO='1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE='0'; DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='0'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    DOTNET_PROCESSOR_COUNT='2'; DOTNET_DbgEnableMiniDump='0'; TEMP=$out; TMP=$out
    NUGET_PACKAGES=(Join-Path $out 'nuget')
}
$before = @{}
Push-Location -LiteralPath $root
try {
    foreach ($key in $vars.Keys) {
        $before[$key] = [Environment]::GetEnvironmentVariable($key,'Process')
        [Environment]::SetEnvironmentVariable($key,$vars[$key],'Process')
    }
    Write-Output (Split-Path -Leaf $out)
    $project = Join-Path $PSScriptRoot 'ItemSync.Checks.csproj'
    & $net build $project -c Release --source $feed --artifacts-path $out --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -p:ServerV2=true -v:q -m:1
    if ($LASTEXITCODE) { throw 'Item sync build failed' }
    & $net (Join-Path $out 'bin/ItemSync.Checks/release/ItemSync.Checks.dll')
    if ($LASTEXITCODE) { throw 'Item sync checks failed' }
} finally {
    Pop-Location
    foreach ($key in $before.Keys) { [Environment]::SetEnvironmentVariable($key,$before[$key],'Process') }
}
