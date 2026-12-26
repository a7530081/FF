$ErrorActionPreference='Stop'
$project=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
# Scope the offline SDK settings to this run, including when the script is called from an existing shell.
$previous=@{}
foreach ($key in @('TEMP','TMP','DOTNET_ADD_GLOBAL_TOOLS_TO_PATH','DOTNET_CLI_HOME','DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE','DOTNET_SKIP_FIRST_TIME_EXPERIENCE','DOTNET_CLI_TELEMETRY_OPTOUT','DOTNET_NOLOGO','DOTNET_PROCESSOR_COUNT','MSBUILDDISABLENODEREUSE','NUGET_PACKAGES','DOTNET_EnableDiagnostics')) {
    $previous[$key] = [Environment]::GetEnvironmentVariable($key, 'Process')
}
Push-Location -LiteralPath $project
try {
    $w=Join-Path $project "work/codex/integration/market-coverage/obj"
    New-Item -ItemType Directory -Force -Path "$w/tmp" | Out-Null
    $env:TEMP="$w/tmp"
    $env:TMP="$w/tmp"
    $env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME="$w/dotnet-home"
    $env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'
    $env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    $env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
    $env:DOTNET_NOLOGO='1'
    $env:DOTNET_PROCESSOR_COUNT='2'
    $env:MSBUILDDISABLENODEREUSE='1'
    $env:NUGET_PACKAGES="$w/packages"
    $env:DOTNET_EnableDiagnostics='0'
    $runner=Join-Path $project 'work/engine_route/dotnet/dotnet.exe'
    $target="MarketItemCoverage.Checks"
    & $runner build "$PSScriptRoot/$target.csproj" --artifacts-path "$w/artifacts" -c Release --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false --source "$project/work/engine_route/nuget" -m:1 -v:q
    if ($LASTEXITCODE -ne 0) { throw 'offline build failed' }
    & $runner "$w/artifacts/bin/$target/release/$target.dll"
    if ($LASTEXITCODE -ne 0) { throw 'Market item coverage check failed.' }
} finally {
    Pop-Location
    foreach ($key in $previous.Keys) { [Environment]::SetEnvironmentVariable($key, $previous[$key], 'Process') }
}
