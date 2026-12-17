[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$dotnet = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$source = Join-Path $root 'work/engine_route/nuget'
$output = Join-Path $root 'work/e27/suite/transaction-guards'
$project = Join-Path $PSScriptRoot 'TransactionGuards.csproj'
$settings = @{
    APPDATA = Join-Path $output 'home/roaming'
    LOCALAPPDATA = Join-Path $output 'home/local'
    DOTNET_CLI_HOME = Join-Path $output 'home'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
    DOTNET_MULTILEVEL_LOOKUP = '0'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_NOLOGO = '1'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    NUGET_PACKAGES = Join-Path $output 'packages'
    NUGET_HTTP_CACHE_PATH = Join-Path $output 'nuget-http'
    REIMAGINED_SAVE_VERIFY = '1'
    TEMP = Join-Path $output 'tmp'
    TMP = Join-Path $output 'tmp'
}
[void][IO.Directory]::CreateDirectory($settings.TEMP)
[void][IO.Directory]::CreateDirectory($settings.APPDATA)
[void][IO.Directory]::CreateDirectory($settings.LOCALAPPDATA)
$prior = @{}
try {
    foreach ($key in $settings.Keys) {
        $prior[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $settings[$key])
    }
    & $dotnet build $project -c Release --artifacts-path $output --configfile (Join-Path $PSScriptRoot 'NuGet.Config') --source $source --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 -v:q
    if ($LASTEXITCODE) { throw "Offline transaction guard build failed ($LASTEXITCODE)." }
    & $dotnet (Join-Path $output 'bin/TransactionGuards/release/TransactionGuards.dll') (Join-Path $output 'synthetic')
    if ($LASTEXITCODE) { throw "Transaction guards failed ($LASTEXITCODE)." }
}
finally {
    foreach ($key in $prior.Keys) { [Environment]::SetEnvironmentVariable($key, $prior[$key]) }
}
