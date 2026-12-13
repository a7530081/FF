param([switch]$Emit)
# Run in a child PowerShell process. All .NET outputs go to a fresh, isolated directory.
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
Set-Location -LiteralPath $repo
$py = Join-Path $repo 'work/original-client-study/venv/Scripts/python.exe'
$relative = & $py -I -B -X utf8 (Join-Path $PSScriptRoot 'stage.py')
if ($LASTEXITCODE -ne 0 -or $relative -notmatch '^work/e27/suite/tmp/arr-limsa-[a-z0-9_]+$') {
    throw 'Could not prepare a dedicated Limsa test tree.'
}
$scratch = (Resolve-Path -LiteralPath $relative).Path
if ((Split-Path $scratch) -ne (Resolve-Path 'work/e27/suite/tmp').Path) { throw 'Unexpected scratch folder' }
Write-Output $relative
$dotnet=(Resolve-Path 'work/engine_route/dotnet/dotnet.exe').Path
$env:RestoreSources=(Resolve-Path work/engine_route/nuget).Path
$env:NuGetAudit='false'
$env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'
$env:DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER='1'
$env:DOTNET_NOLOGO='true'
$env:DOTNET_GENERATE_ASPNET_CERTIFICATE='false'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'
$env:DOTNET_MULTILEVEL_LOOKUP='0'
$env:DOTNET_ROOT=Split-Path $dotnet
$env:TEMP=$env:TMP=$env:DOTNET_CLI_HOME=$scratch
$env:NUGET_PACKAGES=Join-Path $scratch 'packages'
$env:NUGET_HTTP_CACHE_PATH=Join-Path $scratch 'http'
$env:MSBuildEnableWorkloadResolver='false'
Get-ChildItem Env: | Where-Object { $_.Name.StartsWith('OF_') } | ForEach-Object { [Environment]::SetEnvironmentVariable($_.Name, $null, 'Process') }
Set-Location -LiteralPath $scratch
$proj='tests/Limsa'
& $dotnet build "$proj/Limsa.csproj" --disable-build-servers --configfile "$scratch/NuGet.Config" -p:NuGetAudit=false -p:UseSharedCompilation=false -v:q
if ($LASTEXITCODE) {exit $LASTEXITCODE}
& $dotnet "$proj/bin/Debug/net8.0/Limsa.dll" "$repo" "$scratch"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
$extra = @()
if ($Emit) { $extra += '--emit' }
& $py -I -B -X utf8 (Join-Path $PSScriptRoot 'stage.py') $scratch @extra
exit $LASTEXITCODE
