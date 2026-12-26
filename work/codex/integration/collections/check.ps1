[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$project = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$dotnet = Join-Path $project 'work/engine_route/dotnet/dotnet.exe'
$output = Join-Path $PSScriptRoot '.scratch'
$vars = @{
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
[void][IO.Directory]::CreateDirectory($vars.TEMP)
$saved = @{}
try {
    foreach ($key in $vars.Keys) {
        $saved[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $vars[$key])
    }
    & $dotnet build (Join-Path $PSScriptRoot 'CollectionChecks.csproj') --source (Join-Path $project 'work/engine_route/nuget') --disable-build-servers --artifacts-path $output -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 --nologo --verbosity quiet
    if ($LASTEXITCODE) { throw 'Offline collection build failed.' }
    & $dotnet (Join-Path $output 'bin/CollectionChecks/debug/CollectionChecks.dll') $project (Join-Path $output 'synthetic')
    if ($LASTEXITCODE) { throw 'Collection replay failed.' }
}
finally {
    foreach ($key in $saved.Keys) {
        [Environment]::SetEnvironmentVariable($key, $saved[$key])
    }
}
