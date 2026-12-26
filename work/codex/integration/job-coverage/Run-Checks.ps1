[CmdletBinding()]
param([switch]$Refresh, [switch]$ProbeOnly)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$dotnet = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$nuget = Join-Path $root 'work/engine_route/nuget'
$python = Join-Path $root 'work/original-client-study/venv/Scripts/python.exe'
$out = Join-Path $PSScriptRoot '.artifacts'
$project = Join-Path $PSScriptRoot 'JobCoverage.csproj'
foreach ($path in @($dotnet, $nuget, $python)) {
    if (!(Test-Path -LiteralPath $path)) { throw "Missing offline dependency $path" }
}
$local = @{
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
DOTNET_CLI_HOME = Join-Path $out 'cli'
    DOTNET_NOLOGO = '1'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    NUGET_PACKAGES = Join-Path $out 'nuget'
    NUGET_HTTP_CACHE_PATH = Join-Path $out 'nuget-http'
    TEMP = Join-Path $out 'tmp'
    TMP = Join-Path $out 'tmp'
}
$previous = @{}
try {
    [void][IO.Directory]::CreateDirectory($local.TEMP)
    foreach ($key in $local.Keys) {
        $previous[$key] = [Environment]::GetEnvironmentVariable($key, 'Process')
        [Environment]::SetEnvironmentVariable($key, $local[$key], 'Process')
    }
    & $dotnet build $project --artifacts-path $out --configuration Release --source $nuget --disable-build-servers -p:NuGetAudit=false -p:UseSharedCompilation=false -m:1 --verbosity quiet
    if ($LASTEXITCODE) { throw "Offline build failed ($LASTEXITCODE)." }
    & $dotnet (Join-Path $out 'bin/JobCoverage/release/JobCoverage.dll')
    if ($LASTEXITCODE) { throw "Synthetic job probe failed ($LASTEXITCODE)." }
    if (!$ProbeOnly) {
        $mode = if ($Refresh) { '--refresh' } else { '--check' }
        & $python -B -X utf8 (Join-Path $PSScriptRoot 'audit.py') $mode
        if ($LASTEXITCODE) { throw "Data comparison failed ($LASTEXITCODE)." }
    }
}
finally {
    foreach ($key in $previous.Keys) { [Environment]::SetEnvironmentVariable($key, $previous[$key], 'Process') }
}
