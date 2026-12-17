[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$dotnet = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$source = Join-Path $root 'work/engine_route/nuget'
$output = Join-Path $root ('work/e27/suite/results/flight-' + [Guid]::NewGuid().ToString('N'))
$project = Join-Path $PSScriptRoot 'FlightProgressChecks.csproj'
$settings = @{
    APPDATA = Join-Path $output 'home/roaming'
    LOCALAPPDATA = Join-Path $output 'home/local'
    DOTNET_CLI_HOME = Join-Path $output 'home'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
    DOTNET_MULTILEVEL_LOOKUP = '0'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_NOLOGO = '1'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    NUGET_PACKAGES = Join-Path $output 'packages'
    NUGET_HTTP_CACHE_PATH = Join-Path $output 'nuget-http'
    REIMAGINED_SAVE_VERIFY = '1'
    TEMP = Join-Path $output 'tmp'
    TMP = Join-Path $output 'tmp'
}
[void][IO.Directory]::CreateDirectory($settings.TEMP)
[void][IO.Directory]::CreateDirectory($settings.APPDATA)
[void][IO.Directory]::CreateDirectory($settings.LOCALAPPDATA)
$prior = @{}
try {
    foreach ($key in $settings.Keys) {
        $prior[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $settings[$key])
    }
    Write-Host ("Flight fixture: " + (Split-Path $output -Leaf))
    $python = Join-Path $root 'work/original-client-study/venv/Scripts/python.exe'
    & $python -I -B -X utf8 (Join-Path $PSScriptRoot 'verify.py')
    if ($LASTEXITCODE) { throw "Flight data audit failed ($LASTEXITCODE)." }
    & $python -I -B -X utf8 (Join-Path $PSScriptRoot 'verify_cases.py')
    if ($LASTEXITCODE) { throw "Flight data validation cases failed ($LASTEXITCODE)." }
    & $dotnet build $project -c Release --artifacts-path $output --configfile (Join-Path $PSScriptRoot 'NuGet.Config') --source $source --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 -v:q
    if ($LASTEXITCODE) { throw "Flight evidence build failed ($LASTEXITCODE)." }
    & $dotnet (Join-Path $output 'bin/FlightProgressChecks/release/FlightProgressChecks.dll') $root $output
    if ($LASTEXITCODE) { throw "Flight evidence tests failed ($LASTEXITCODE)." }
}
finally {
    foreach ($key in $prior.Keys) { [Environment]::SetEnvironmentVariable($key, $prior[$key]) }
}
