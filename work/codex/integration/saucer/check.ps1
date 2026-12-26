[CmdletBinding()]
param([ValidateRange(1, 20)] [int] $Repeat = 1, [switch] $WriterFault)
$ErrorActionPreference = 'Stop'
$here = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$tool = Join-Path $here 'work/engine_route/dotnet/dotnet.exe'
$out = Join-Path $here 'work/e27/suite/saucer-checks'
$settings = @{
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
DOTNET_CLI_HOME = Join-Path $out 'dotnet-home'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_NOLOGO = '1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    NUGET_PACKAGES = Join-Path $out 'nuget'
    TEMP = Join-Path $out 'temp'
    TMP = Join-Path $out 'temp'
}
[void][IO.Directory]::CreateDirectory($settings.TEMP)
$previous = @{}
try {
    foreach ($key in $settings.Keys) {
        $previous[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $settings[$key])
    }
    & $tool build (Join-Path $PSScriptRoot 'SaucerSmoke.csproj') --source (Join-Path $here 'work/engine_route/nuget') --disable-build-servers --artifacts-path $out -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 --nologo --verbosity quiet
    if ($LASTEXITCODE -ne 0) { throw 'Saucer offline build failed' }
    $options = @()
    if ($WriterFault) { $options += '--writer-fault' }
    for ($i = 0; $i -lt $Repeat; ++$i) {
        & $tool (Join-Path $out 'bin/SaucerSmoke/debug/SaucerSmoke.dll') $here (Join-Path $out 'replays') @options
        if ($LASTEXITCODE -ne 0) { throw 'Saucer offline replay failed' }
    }
}
finally {
    foreach ($key in $previous.Keys) {
        [Environment]::SetEnvironmentVariable($key, $previous[$key])
    }
}
