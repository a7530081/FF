[CmdletBinding()]
param([switch]$ServerV2, [ValidateRange(1, 10)] [int]$Repeat = 1)
if ($ServerV2) { Write-Verbose '-ServerV2 is accepted for compatibility only. This check uses the shared build.' }
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$project = Join-Path $PSScriptRoot 'SaucerCounterCheck.csproj'
$results = Join-Path $root 'work/e27/suite/results'
$session = Join-Path $results ('saucer-counter-' + [Guid]::NewGuid().ToString('N'))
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
    & $net build $project --source (Join-Path $root 'work/engine_route/nuget') --disable-build-servers --artifacts-path $session -c Release -p:UseSharedCompilation=false -p:NuGetAudit=false -m:2 --nologo --verbosity quiet
    if ($LASTEXITCODE) { throw 'Saucer counter integration build failed' }
    $assembly = Join-Path $session 'bin/SaucerCounterCheck/release/Reimagined.OriginalFront.dll'
    for ($n = 1; $n -le $Repeat; $n++) {
        $round = [Guid]::NewGuid().ToString('N')
        foreach ($phase in 'purchase','resume','verify') {
            & $net $assembly $root $session $round $phase
            if ($LASTEXITCODE) { throw "Saucer counter replay failed in $phase" }
        }
    }
}
finally {
    foreach ($key in $previous.Keys) { [Environment]::SetEnvironmentVariable($key, $previous[$key]) }
}
