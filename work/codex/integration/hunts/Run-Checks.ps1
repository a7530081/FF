$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$sdk = Join-Path $project 'work/engine_route/dotnet/dotnet.exe'
$packages = Join-Path $project 'work/engine_route/nuget'
$out = Join-Path $PSScriptRoot '.artifacts'
$null = New-Item -ItemType Directory -Force -Path $out
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME = Join-Path $out 'cli'
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
$env:DOTNET_NOLOGO = '1'
$env:NUGET_PACKAGES = Join-Path $out 'packages'
$env:NUGET_HTTP_CACHE_PATH = Join-Path $out 'http'
$env:MSBuildEnableWorkloadResolver = 'false'
$env:APPDATA = Join-Path $out 'roaming'
$env:LOCALAPPDATA = Join-Path $out 'local'
$env:USERPROFILE = Join-Path $out 'profile'
$env:TEMP = $out
$env:TMP = $out
# Reuse the exact declaration without linking an executable bridge or a listener.
$source = Get-Content -Encoding UTF8 -Raw -LiteralPath (Join-Path $project 'src/Reimagined.OriginalFront/RoomWarpHost.cs')
$record = [regex]::Match($source, 'public sealed record RoomWarpState\([^;]+\);')
if (!$record.Success) { throw 'RoomWarpState missing' }
Set-Content -Encoding UTF8 -LiteralPath (Join-Path $out 'RoomWarpState.g.cs') -Value ("using System.Numerics; namespace Reimagined.OriginalFront; " + $record.Value)
$config = Join-Path $out 'NuGet.Config'
Set-Content -Encoding UTF8 -LiteralPath $config -Value '<configuration><packageSources><clear /></packageSources></configuration>'
& $sdk build (Join-Path $PSScriptRoot 'HuntChecks.csproj') --configuration Release --disable-build-servers --artifacts-path $out --source $packages "-p:RestoreConfigFile=$config" -p:NuGetAudit=false -p:UseSharedCompilation=false -m:1 --verbosity quiet
if ($LASTEXITCODE) { throw 'Hunt build failed' }
& $sdk (Join-Path $out 'bin/HuntChecks/release/HuntChecks.dll') $project (Join-Path $out 'synthetic')
if ($LASTEXITCODE) { throw 'Hunt checks failed' }
