#requires -Version 7.2
[CmdletBinding()]
param([ValidatePattern('^[a-f0-9]{32}$')][string]$LandingRun)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../../..'))
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$project = Join-Path $PSScriptRoot 'MistUnlockChecks.csproj'
$results = Join-Path $root 'work/e27/suite/results'
$evidenceArgs = @{ AsJson = $true }
if ($LandingRun) { $evidenceArgs.LandingRun = $LandingRun }
$proof = & (Join-Path $PSScriptRoot '../check.ps1') @evidenceArgs | ConvertFrom-Json -AsHashtable
if ($proof.schema -ne 'mist-unlock-evidence/1' -or $proof.questId -ne 66750 -or $proof.validation -ne 'STATIC_MATCH' -or
    $proof.client -ne 'OPEN' -or $proof.registration -ne 'CLOSED_STEPS_NOT_TYPED') { throw 'Unexpected source plan' }
$samples = @()
if ($LandingRun) {
    if ($proof.landing -ne 'OFFLINE_WALK_ONLY') { throw 'Missing offline landing proof' }
    $source = Join-Path $results "mist-landing-$LandingRun/result.json"
    $trace = Get-Content -LiteralPath $source -Raw -Encoding utf8 | ConvertFrom-Json -AsHashtable
    $samples = @($trace.checks | Where-Object { $_.enabled -and $_.exitId -in 4387469,4323017 } | Select-Object -First 2)
    if (($samples.exitId -join ',') -ne '4387469,4323017') { throw 'Incomplete walking data' }
}
$cases = @{ actors=$proof.actors; plan=$proof.proposedObservations; samples=$samples } | ConvertTo-Json -Depth 8 -Compress
$session = Join-Path $results ('mist-unlock-prototype-' + [Guid]::NewGuid().ToString('N'))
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
        throw 'Mist unlock prototype build failed'
    }
    $assembly = Join-Path $session 'bin/MistUnlockChecks/release/MistUnlockChecks.dll'
    $output = $cases | & $net $assembly 2> (Join-Path $session 'check.log')
    if ($LASTEXITCODE) {
        Get-Content -LiteralPath (Join-Path $session 'check.log') -Tail 12
        throw 'Mist unlock prototype check failed'
    }
    $summary = $output | ConvertFrom-Json -AsHashtable
    if ($summary.status -ne 'PASS' -or $summary.settlementRequests -ne 1 -or !$summary.modelOnly -or
        $summary.ui8al -ne 'OPEN' -or $summary.liveClient) { throw 'Unexpected prototype result' }
    $summary.landingRun = $LandingRun
    $summary.evidenceChecks = $proof.assertions
    $summary | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $session 'result.json') -Encoding utf8
    $summary | ConvertTo-Json -Depth 6 -Compress
}
finally {
    foreach ($key in $previous.Keys) { [Environment]::SetEnvironmentVariable($key, $previous[$key]) }
}
