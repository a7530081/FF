[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$project = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$dotnet = Join-Path $project 'work/engine_route/dotnet/dotnet.exe'
$python = Join-Path $project 'work/original-client-study/venv/Scripts/python.exe'
$output = Join-Path $PSScriptRoot '.scratch'
$envs = @{
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
DOTNET_CLI_HOME = Join-Path $output 'home'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_NOLOGO = '1'
    NUGET_PACKAGES = Join-Path $output 'packages'
    TEMP = Join-Path $output 'tmp'
    TMP = Join-Path $output 'tmp'
}
[void][IO.Directory]::CreateDirectory($envs.TEMP)
$saved = @{}
try {
    foreach ($key in $envs.Keys) {
        $saved[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $envs[$key])
    }
    & $dotnet build (Join-Path $PSScriptRoot 'WeatherChecks.csproj') --source (Join-Path $project 'work/engine_route/nuget') --disable-build-servers --artifacts-path $output -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 --nologo --verbosity quiet
    if ($LASTEXITCODE) { throw 'Offline weather build failed.' }
    $reference = & $python -B -I (Join-Path $PSScriptRoot 'reference.py')
    if ($LASTEXITCODE -or $reference -notmatch '^[0-9a-fA-F]{64}$') { throw 'Weather reference failed.' }
    & $dotnet (Join-Path $output 'bin/WeatherChecks/debug/WeatherChecks.dll') $project $output $reference
    if ($LASTEXITCODE) { throw 'Weather replay failed.' }
}
finally {
    foreach ($key in $saved.Keys) {
        [Environment]::SetEnvironmentVariable($key, $saved[$key])
    }
}
