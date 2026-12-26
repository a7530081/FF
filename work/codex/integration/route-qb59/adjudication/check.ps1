[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../../..'))
$scratch = Join-Path $root ('work/e27/suite/results/qb59-adjudication-' + [Guid]::NewGuid().ToString('N'))
$dotnetRoot = Join-Path $root 'work/engine_route/dotnet'
$tool = Join-Path $dotnetRoot 'dotnet.exe'
$project = Join-Path $PSScriptRoot 'Adjudication.Checks.csproj'
$settings = @{
    DOTNET_ROOT = $dotnetRoot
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
    & $tool build $project -c Release --disable-build-servers --artifacts-path $scratch --configfile (Join-Path $PSScriptRoot 'NuGet.Config') -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 -v:q
    if ($LASTEXITCODE) { throw 'QB59 rule check build failed' }
    $test = Join-Path $scratch 'bin/Adjudication.Checks/release/Adjudication.Checks.dll'
    & $tool $test $root
    if ($LASTEXITCODE) { throw 'QB59 offline rules failed' }
}
finally {
    foreach ($name in $saved.Keys) { [Environment]::SetEnvironmentVariable($name, $saved[$name]) }
}
