$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$dotnet = Join-Path $repo 'work/engine_route/dotnet/dotnet.exe'
$nuget = Join-Path $repo 'work/engine_route/nuget'
$out = Join-Path $PSScriptRoot '.artifacts'
$project = Join-Path $PSScriptRoot 'OptionalJobChecks.csproj'
if (!(Test-Path -LiteralPath $dotnet -PathType Leaf) -or !(Test-Path -LiteralPath $nuget -PathType Container)) {
    throw 'Local SDK or package source missing.'
}
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
$env:DOTNET_CLI_HOME = Join-Path $out 'cli'
$env:DOTNET_NOLOGO = '1'
$env:DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
$env:NUGET_PACKAGES = Join-Path $out 'nuget'
$env:NUGET_HTTP_CACHE_PATH = Join-Path $out 'nuget-http'
& $dotnet build $project --artifacts-path $out --configuration Release --source $nuget --disable-build-servers -p:NuGetAudit=false -p:UseSharedCompilation=false -m:1 --verbosity quiet
if ($LASTEXITCODE) { throw "Offline build failed ($LASTEXITCODE)." }
& $dotnet (Join-Path $out 'bin/OptionalJobChecks/release/OptionalJobChecks.dll') $repo
if ($LASTEXITCODE) { throw "Optional job checks failed ($LASTEXITCODE)." }
