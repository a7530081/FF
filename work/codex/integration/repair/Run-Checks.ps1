$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$dotnet = Join-Path $repo 'work/engine_route/dotnet/dotnet.exe'
$nuget = Join-Path $repo 'work/engine_route/nuget'
$out = Join-Path $PSScriptRoot '.artifacts'
$project = Join-Path $PSScriptRoot 'RepairChecks.csproj'
if (!(Test-Path -LiteralPath $dotnet -PathType Leaf) -or !(Test-Path -LiteralPath $nuget -PathType Container)) {
    throw 'The offline SDK or package source is missing.'
}
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME = Join-Path $out 'cli'
$env:DOTNET_NOLOGO = '1'
$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
$env:NUGET_PACKAGES = Join-Path $out 'nuget'
$env:NUGET_HTTP_CACHE_PATH = Join-Path $out 'nuget-http'
$null = New-Item -Path $out -ItemType Directory -Force
# Use exactly the bridge state definition, without loading a server executable or network host.
$source = Get-Content -Raw -LiteralPath (Join-Path $repo 'src/Reimagined.OriginalFront/RoomWarpHost.cs')
$record = [regex]::Match($source,'public sealed record RoomWarpState\([^;]+\);')
if (!$record.Success) { throw 'Cannot identify the RoomWarpState declaration.' }
Set-Content -LiteralPath (Join-Path $out 'RoomWarpState.g.cs') -Encoding utf8 -Value ("using System.Numerics; namespace Reimagined.OriginalFront; " + $record.Value)
& $dotnet build $project --artifacts-path $out --configuration Release --source $nuget --disable-build-servers -p:NuGetAudit=false -p:UseSharedCompilation=false -m:1 --verbosity quiet
if ($LASTEXITCODE) { throw "Offline build failed ($LASTEXITCODE)." }
& $dotnet (Join-Path $out 'bin/RepairChecks/release/RepairChecks.dll') $repo (Join-Path $out 'scratch')
if ($LASTEXITCODE) { throw "Offline repair checks failed ($LASTEXITCODE)." }
