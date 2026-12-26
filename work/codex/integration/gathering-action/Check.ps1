[CmdletBinding()]
param([switch]$V2, [switch]$GeometryOnly)
if ($V2) { Write-Verbose '-V2 is accepted for compatibility only. This check uses the shared build.' }
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$sdk = Join-Path $root 'work/engine_route/dotnet'
$dotnet = Join-Path $sdk 'dotnet.exe'
if (!(Test-Path -LiteralPath $dotnet -PathType Leaf)) { throw 'Missing project SDK' }
$out = Join-Path $root ('work/e27/suite/results/gather-field-' + [guid]::NewGuid().ToString('N'))
if (Test-Path -LiteralPath $out) { throw 'Refuse existing output' }
[void][IO.Directory]::CreateDirectory($out)
Write-Output $out
$prior = @{}
try {
    $settings = @{
        DOTNET_CLI_TELEMETRY_OPTOUT='1'
        DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'
        DOTNET_NOLOGO='1'
        DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
        DOTNET_GENERATE_ASPNET_CERTIFICATE='false'
        DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='1'
        DOTNET_PROCESSOR_COUNT='2'
        DOTNET_EnableDiagnostics='0'
        COMPlus_DbgEnableMiniDump='0'
        DOTNET_DbgEnableMiniDump='0'
        MSBUILDDISABLENODEREUSE='1'
        DOTNET_MULTILEVEL_LOOKUP='0'
        DOTNET_ROOT=$sdk
    }
    foreach ($key in 'TEMP','TMP','DOTNET_CLI_HOME','NUGET_PACKAGES','NUGET_HTTP_CACHE_PATH','NUGET_SCRATCH','NUGET_PLUGINS_CACHE_PATH','MSBuildUserExtensionsPath','APPDATA','LOCALAPPDATA') {
        $path=Join-Path $out $key
        [void][IO.Directory]::CreateDirectory($path)
        $settings[$key]=$path
    }
    foreach ($key in $settings.Keys) {
        $prior[$key]=[Environment]::GetEnvironmentVariable($key,'Process')
        [Environment]::SetEnvironmentVariable($key,$settings[$key],'Process')
    }
    $config = Join-Path $out 'NuGet.Config'
    [IO.File]::WriteAllText($config, '<configuration><packageSources><clear /></packageSources></configuration>')
    $artifacts = Join-Path $out 'artifacts'
    & $dotnet build (Join-Path $PSScriptRoot 'GatheringAction.csproj') -c Release --artifacts-path $artifacts --configfile $config --disable-build-servers -p:NuGetAudit=false -p:UseSharedCompilation=false -m:1 -v:q 2>&1 | Tee-Object -FilePath (Join-Path $out 'build.log')
    if ($LASTEXITCODE -ne 0) { throw 'Failed to build the offline gathering exercise' }
    $mode = if ($GeometryOnly) {'geometry'} else {'full'}
    & $dotnet (Join-Path $artifacts 'bin/GatheringAction/release/GatheringAction.dll') $root $out $mode 2>&1 | Tee-Object -FilePath (Join-Path $out 'verify.log')
    if ($LASTEXITCODE -ne 0) { throw 'Failed gathering checks' }
}
finally {
    foreach ($key in $prior.Keys) { [Environment]::SetEnvironmentVariable($key,$prior[$key],'Process') }
}
