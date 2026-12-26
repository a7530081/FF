[CmdletBinding()]
param([switch]$ServerV2, [switch]$MainHost, [switch]$Terrain)
if ($ServerV2) { Write-Verbose '-ServerV2 is accepted for compatibility only. This check uses the shared build.' }
if ($Terrain) { $MainHost = $true }
$ErrorActionPreference = 'Stop'
$project = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
if ($MainHost -and !(Test-Path -LiteralPath (Join-Path $project 'src/Reimagined.OriginalFront/SaucerArcadePracticeActivity.cs') -PathType Leaf)) {
    throw 'Main host practice route is not integrated yet.'
}
$dotnet = Join-Path $project 'work/engine_route/dotnet/dotnet.exe'
$packages = Join-Path $project 'work/engine_route/nuget'
if (!(Test-Path -LiteralPath $dotnet -PathType Leaf) -or !(Test-Path -LiteralPath $packages -PathType Container)) {
    throw 'Missing project SDK or offline package source.'
}
$out = Join-Path $project ('work/e27/suite/results/arcade-practice-' + [Guid]::NewGuid().ToString('N'))
if (Test-Path -LiteralPath $out) { throw 'New test directory required.' }
$vars = @{
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
DOTNET_CLI_HOME = Join-Path $out 'home'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    DOTNET_NOLOGO = '1'
    DOTNET_PROCESSOR_COUNT = '1'
    NUGET_PACKAGES = Join-Path $out 'packages'
    NUGET_HTTP_CACHE_PATH = Join-Path $out 'nuget-cache'
    APPDATA = Join-Path $out 'roaming'
    LOCALAPPDATA = Join-Path $out 'local'
    TEMP = Join-Path $out 'tmp'
    TMP = Join-Path $out 'tmp'
}
foreach ($path in @($vars.TEMP, $vars.APPDATA, $vars.LOCALAPPDATA)) { [void][IO.Directory]::CreateDirectory($path) }
$saved = @{}
try {
    foreach ($key in $vars.Keys) {
        $saved[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $vars[$key])
    }
    $main = if ($MainHost) { 'true' } else { 'false' }
    & $dotnet build (Join-Path $PSScriptRoot 'GoldActivityChecks.csproj') --configuration Release --source $packages --disable-build-servers --artifacts-path $out -p:UseSharedCompilation=false -p:NuGetAudit=false "-p:CheckMainArcade=$main" "-p:RestoreConfigFile=$PSScriptRoot/NuGet.Config" -m:1 --nologo --verbosity quiet
    if ($LASTEXITCODE) { throw 'Offline practice build failed.' }
    $assembly = if ($MainHost) { 'Reimagined.OriginalFront' } else { 'GoldActivityChecks' }
    $extra = if ($Terrain) { 'terrain' } else { 'base' }
    & $dotnet (Join-Path $out "bin/GoldActivityChecks/release/$assembly.dll") $project $out $extra
    if ($LASTEXITCODE) { throw 'Arcade practice checks failed.' }
    Write-Output ([IO.Path]::GetRelativePath($project, $out))
}
finally {
    foreach ($key in $saved.Keys) {
        [Environment]::SetEnvironmentVariable($key, $saved[$key])
    }
}
