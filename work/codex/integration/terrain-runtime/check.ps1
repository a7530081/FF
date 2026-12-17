[CmdletBinding()]
param([string[]]$Stages, [switch]$ServerV2)
if ($ServerV2) { Write-Verbose '-ServerV2 is accepted for compatibility only. This check uses the shared build.' }
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$py = Join-Path $root 'work/original-client-study/venv/Scripts/python.exe'
$project = Join-Path $PSScriptRoot 'Terrain.csproj'
$results = Join-Path $root 'work/codex/cache/terrain-checks'
$name = 'ground-' + [Guid]::NewGuid().ToString('N')
$session = Join-Path $results $name
$null = New-Item -ItemType Directory -Path $session
Write-Output $name
$settings = @{
    DOTNET_CLI_HOME = Join-Path $session 'home'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_NOLOGO = '1'
    DOTNET_MULTILEVEL_LOOKUP = '0'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    NUGET_PACKAGES = Join-Path $session 'nuget'
    NUGET_HTTP_CACHE_PATH = Join-Path $session 'cache'
    TEMP = Join-Path $session 'temp'
    TMP = Join-Path $session 'temp'
}
$previous = @{}
[void][IO.Directory]::CreateDirectory($settings.TEMP)
try {
    foreach ($key in $settings.Keys) {
        $previous[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $settings[$key])
    }
    & $py -I -S -B -X utf8 "$PSScriptRoot/stage.py" --session $name @Stages
    if ($LASTEXITCODE) { throw 'Failed local cache checks' }
    $config = Join-Path $session 'NuGet.Config'
    [IO.File]::WriteAllText($config, '<configuration><packageSources><clear /></packageSources></configuration>')
    & $net build $project --configfile $config --source (Join-Path $root 'work/engine_route/nuget') --disable-build-servers --artifacts-path $session -c Release -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 --nologo --verbosity quiet *> (Join-Path $session 'build.log')
    if ($LASTEXITCODE) {
        Get-Content -LiteralPath (Join-Path $session 'build.log') -Tail 15
        throw 'Offline build failed'
    }
    $assembly = Join-Path $session 'bin/Terrain/release/Reimagined.Server.Checks.dll'
    & $net $assembly $root $session
    if ($LASTEXITCODE) { throw 'Terrain checks failed' }
}
finally {
    foreach ($key in $previous.Keys) { [Environment]::SetEnvironmentVariable($key, $previous[$key]) }
}
