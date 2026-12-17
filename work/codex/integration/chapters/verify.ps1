$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$dotnet = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$source = Join-Path $root 'work/engine_route/nuget'
$base = Join-Path $root 'work/e27/suite/chapter-readiness'
$project = Join-Path $PSScriptRoot 'ChapterChecks.csproj'
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
$env:DOTNET_CLI_HOME = Join-Path $base 'home'
$env:DOTNET_MULTILEVEL_LOOKUP = '0'
$env:DOTNET_NOLOGO = '1'
$env:DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
$env:DOTNET_DbgEnableMiniDump = '0'
$env:NUGET_PACKAGES = Join-Path $base 'packages'
$env:NUGET_HTTP_CACHE_PATH = Join-Path $base 'nuget-http'
$env:TEMP = Join-Path $base 'tmp'
$env:TMP = $env:TEMP
$null = New-Item -ItemType Directory -Force -Path $env:TEMP
& (Join-Path $root 'work/original-client-study/venv/Scripts/python.exe') -I -S -B (Join-Path $PSScriptRoot 'build_index.py')
if ($LASTEXITCODE) { throw "Offline index verification failed" }
& $dotnet build $project --artifacts-path $base -c Release --source $source --disable-build-servers -p:NuGetAudit=false -p:UseSharedCompilation=false -m:1 -v:q
if ($LASTEXITCODE) { throw "Offline build failed ($LASTEXITCODE)." }
& $dotnet (Join-Path $base 'bin/ChapterChecks/release/ChapterChecks.dll') $root $base
if ($LASTEXITCODE) { throw "Chapter checks failed ($LASTEXITCODE)." }
