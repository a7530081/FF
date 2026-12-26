#requires -Version 7.0
[CmdletBinding()]
param([switch]$Baseline)
if ($Baseline) { Write-Verbose '-Baseline is accepted for compatibility only. This check uses the shared build.' }
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../../../..'))
$results = Join-Path $root 'work/e27/suite/results'
if ((Get-Item -LiteralPath $results).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked output folder' }
$scratch = Join-Path $results ('qb59-world-' + [Guid]::NewGuid().ToString('N'))
if (Test-Path -LiteralPath $scratch) { throw 'Output exists' }
$settings = @{
    DOTNET_ROOT = Join-Path $root 'work/engine_route/dotnet'
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
DOTNET_CLI_HOME = Join-Path $scratch 'home'
    APPDATA = Join-Path $scratch 'home/roaming'
    LOCALAPPDATA = Join-Path $scratch 'home/local'
    DOTNET_CLI_UI_LANGUAGE = 'en-US'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    DOTNET_NOLOGO = '1'
    DOTNET_MULTILEVEL_LOOKUP = '0'
    DOTNET_PROCESSOR_COUNT = '2'
    MSBuildEnableWorkloadResolver = 'false'
    DOTNET_DbgEnableMiniDump = '0'
    NUGET_PACKAGES = Join-Path $scratch 'nuget'
    NUGET_HTTP_CACHE_PATH = Join-Path $scratch 'cache'
    TEMP = Join-Path $scratch 'tmp'
    TMP = Join-Path $scratch 'tmp'
}
foreach ($path in @($settings.APPDATA, $settings.LOCALAPPDATA, $settings.TEMP)) {
    [void][IO.Directory]::CreateDirectory($path)
}
$saved = @{}
try {
    foreach ($name in $settings.Keys) {
        $saved[$name] = [Environment]::GetEnvironmentVariable($name)
        [Environment]::SetEnvironmentVariable($name, $settings[$name])
    }
    $tool = Join-Path $settings.DOTNET_ROOT 'dotnet.exe'
    Write-Output "Output $(Split-Path -Leaf $scratch)"
    & $tool build (Join-Path $PSScriptRoot 'World.csproj') -c Release --disable-build-servers --artifacts-path $scratch --configfile (Join-Path $PSScriptRoot '../NuGet.Config') --source (Join-Path $root 'work/engine_route/nuget') -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 -v:q
    if ($LASTEXITCODE) { throw 'QB59 world build failed' }
    & $tool (Join-Path $scratch 'bin/World/release/Reimagined.Server.Checks.dll') $root $scratch
    if ($LASTEXITCODE) { throw 'QB59 world checks failed' }
} finally {
    foreach ($name in $saved.Keys) { [Environment]::SetEnvironmentVariable($name, $saved[$name]) }
}
