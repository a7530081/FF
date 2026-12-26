[CmdletBinding()]
param([switch] $Terrain)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../../..'))
$slot = 'transit67126-' + [Guid]::NewGuid().ToString('N')
$session = Join-Path $root "work/e27/suite/results/$slot"
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$project = Join-Path $PSScriptRoot 'Transit.Checks.csproj'
if (Test-Path -LiteralPath $session) { throw 'Expected a fresh test directory' }
$null = New-Item -ItemType Directory -Path $session
Write-Output "work/e27/suite/results/$slot"
$envs = @{
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
DOTNET_CLI_HOME = Join-Path $session 'home'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_MULTILEVEL_LOOKUP = '0'
    DOTNET_NOLOGO = '1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    NUGET_PACKAGES = Join-Path $session 'nuget'
    NUGET_HTTP_CACHE_PATH = Join-Path $session 'cache'
    TEMP = Join-Path $session 'tmp'
    TMP = Join-Path $session 'tmp'
}
$prior = @{}
try {
    [void][IO.Directory]::CreateDirectory($envs.TEMP)
    foreach ($k in $envs.Keys) {
        $prior[$k] = [Environment]::GetEnvironmentVariable($k)
        [Environment]::SetEnvironmentVariable($k, $envs[$k])
    }
    $nuget = Join-Path $session 'NuGet.Config'
    [IO.File]::WriteAllText($nuget, '<configuration><packageSources><clear /></packageSources></configuration>')
    $terrainFlag = '-p:TransitTerrain=' + $Terrain.IsPresent.ToString().ToLowerInvariant()
    $buildLog = Join-Path $session 'build.log'
    & $net build $project --configfile $nuget --disable-build-servers --artifacts-path $session -c Release -p:UseSharedCompilation=false -p:NuGetAudit=false $terrainFlag -m:1 --nologo --verbosity quiet *> $buildLog
    if ($LASTEXITCODE) {
        Get-Content -LiteralPath $buildLog -Tail 12
        throw 'Build failed'
    }
    $assembly = Join-Path $session 'bin/Transit.Checks/release/Transit.Checks.dll'
    $checkLog = Join-Path $session 'check.log'
    & $net $assembly $root *> $checkLog
    $status = $LASTEXITCODE
    Get-Content -LiteralPath $checkLog -Tail 12
    if ($status) { throw 'Transit audit failed' }
} finally {
    foreach ($k in $prior.Keys) { [Environment]::SetEnvironmentVariable($k, $prior[$k]) }
}
