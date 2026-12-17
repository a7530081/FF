$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$work=Join-Path $root 'work/codex/integration/difficulty'
$dotnet=Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$feed=Join-Path $root 'work/engine_route/nuget'
$out=Join-Path $work '_out'
[void][IO.Directory]::CreateDirectory($out)
$old = @{}
foreach ($key in @('DOTNET_CLI_HOME', 'DOTNET_CLI_TELEMETRY_OPTOUT', 'DOTNET_NOLOGO', 'DOTNET_GENERATE_ASPNET_CERTIFICATE', 'DOTNET_ADD_GLOBAL_TOOLS_TO_PATH', 'NUGET_PACKAGES', 'DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE', 'DOTNET_SKIP_FIRST_TIME_EXPERIENCE', 'TEMP', 'TMP', 'REIMAGINED_DUTY_TMP', 'REIMAGINED_STATION_TMP', 'DOTNET_PROCESSOR_COUNT')) {
    $old[$key] = [Environment]::GetEnvironmentVariable($key, 'Process')
}
Push-Location -LiteralPath $root
try {
    $env:DOTNET_CLI_HOME=$out
    $env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
    $env:DOTNET_NOLOGO='1'
    $env:DOTNET_GENERATE_ASPNET_CERTIFICATE='0'
    $env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='0'
    $env:NUGET_PACKAGES=Join-Path $out 'nuget'
    $env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='1'
    $env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    $env:TEMP=$out
    $env:TMP=$out
    $env:REIMAGINED_DUTY_TMP=Join-Path $out 'tmp/duty'
    $env:REIMAGINED_STATION_TMP=Join-Path $out 'tmp/station'
    $env:DOTNET_PROCESSOR_COUNT='2'
    function Invoke-DifficultyChecks([string]$project) {
       $name = [IO.Path]::GetFileNameWithoutExtension($project)
       & $dotnet build $project -c Release --artifacts-path $out --source $feed --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -v:q
       if ($LASTEXITCODE) {throw "Build failed: $name"}
       & $dotnet (Join-Path $out "bin/$name/release/$name.dll") $root
       if ($LASTEXITCODE) {throw "Test failed: $name"}
    }
    Invoke-DifficultyChecks (Join-Path $work 'DutyDifficulty.Checks.csproj')
    Invoke-DifficultyChecks (Join-Path $root 'tests/Reimagined.Duty.Checks/Reimagined.Duty.Checks.csproj')
    Invoke-DifficultyChecks (Join-Path $root 'tests/Reimagined.StationTrial.Checks/Reimagined.StationTrial.Checks.csproj')
} finally {
    Pop-Location
    foreach ($key in $old.Keys) {
        [Environment]::SetEnvironmentVariable($key, $old[$key], 'Process')
    }
}
