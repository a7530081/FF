[CmdletBinding()]
param([switch]$ServerV2)
if ($ServerV2) { Write-Verbose '-ServerV2 is accepted for compatibility only. This check uses the shared build.' }
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$project = Join-Path $PSScriptRoot 'MistLanding.csproj'
$results = Join-Path $root 'work/e27/suite/results'
$session = Join-Path $results ('mist-landing-' + [Guid]::NewGuid().ToString('N'))
if (Test-Path -LiteralPath $session) { throw 'Unexpected scratch collision' }
$null = New-Item -ItemType Directory -Path $session
$settings = @{
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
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
    Write-Output ("work/e27/suite/results/" + (Split-Path $session -Leaf))
    $config = Join-Path $session 'NuGet.Config'
    [IO.File]::WriteAllText($config, '<configuration><packageSources><clear /></packageSources></configuration>')
    & $net build $project --configfile $config --source (Join-Path $root 'work/engine_route/nuget') --disable-build-servers --artifacts-path $session -c Release -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 --nologo --verbosity quiet *> (Join-Path $session 'build.log')
    if ($LASTEXITCODE) {
        Get-Content -LiteralPath (Join-Path $session 'build.log') -Tail 20
        throw 'Mist landing build failed'
    }
    $assembly = Join-Path $session 'bin/MistLanding/release/Reimagined.OriginalFront.dll'
    & $net $assembly $root $session *> (Join-Path $session 'check.log')
    $status = $LASTEXITCODE
    Get-Content -LiteralPath (Join-Path $session 'check.log') -Tail 16
    if ($status) { throw 'Mist landing check failed' }
}
finally {
    foreach ($key in $previous.Keys) { [Environment]::SetEnvironmentVariable($key, $previous[$key]) }
}
