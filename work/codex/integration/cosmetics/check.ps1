[CmdletBinding()]
param([switch] $Regression)
$ErrorActionPreference = "Stop"
$base = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$dotnet = Join-Path $base 'work/engine_route/dotnet/dotnet.exe'
$out = Join-Path $PSScriptRoot '.scratch'
$envs = @{
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
DOTNET_CLI_HOME = Join-Path $out 'dotnet-home'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_NOLOGO = '1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    NUGET_PACKAGES = Join-Path $out 'nuget'
    TEMP = Join-Path $out 'tmp'
    TMP = Join-Path $out 'tmp'
    REIMAGINED_SAVE_VERIFY = '1'
}
if ($Regression) {
    $fixtures = Join-Path $out ('regression-' + [Guid]::NewGuid().ToString('N'))
    $envs += @{
        REIMAGINED_ITEMS_TMP = Join-Path $fixtures 'lane-items/tmp'
        REIMAGINED_QUESTS_TMP = Join-Path $fixtures 'lane-events/tmp'
        E27_MARKET_ROOT = $base
        E27_MARKET_DATA_ROOT = $base
        E27_MARKET_TMP = Join-Path $fixtures 'adapt-market/tmp'
        OF_E27_GLAMOUR = '0'
    }
}
[void][IO.Directory]::CreateDirectory($envs.TEMP)
$previous = @{}
try {
    foreach ($k in $envs.Keys) {
        $previous[$k] = [Environment]::GetEnvironmentVariable($k)
        [Environment]::SetEnvironmentVariable($k, $envs[$k])
    }
    & $dotnet build (Join-Path $PSScriptRoot 'CosmeticsSmoke.csproj') --source (Join-Path $base 'work/engine_route/nuget') --disable-build-servers --artifacts-path $out -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 --nologo --verbosity quiet
    if ($LASTEXITCODE -ne 0) { throw 'Cosmetics offline build failed' }
    & $dotnet (Join-Path $out 'bin/CosmeticsSmoke/debug/CosmeticsSmoke.dll') $base (Join-Path $out 'replays')
    if ($LASTEXITCODE -ne 0) { throw 'Cosmetics offline replay failed' }
    & (Join-Path $base 'work/original-client-study/venv/Scripts/python.exe') -I -B -X utf8 (Join-Path $PSScriptRoot 'verify_display.py')
    if ($LASTEXITCODE -ne 0) { throw 'Cosmetics display replay failed' }
    if ($Regression) {
        Push-Location -LiteralPath $base
        try {
            foreach ($part in 'Items','Quests','E27AdaptMarket','E27AdaptMarket.Glue') {
                $name = "Reimagined.$part.Checks"
                & $dotnet build (Join-Path $base "tests/$name/$name.csproj") --source (Join-Path $base 'work/engine_route/nuget') --disable-build-servers --artifacts-path $out -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 --nologo --verbosity quiet
                if ($LASTEXITCODE) { throw "$name offline build failed" }
                foreach ($mode in '0', '1') {
                    $env:OF_E27_GLAMOUR = $mode
                    $result = & $dotnet (Join-Path $out "bin/$name/debug/$name.dll")
                    $code = $LASTEXITCODE
                    $result | Where-Object { $_ -match '^FAIL|CHECKS|checks,.*failed' } | ForEach-Object { Write-Output "$part ($mode) $_" }
                    if ($code) { throw "$name regression failed" }
                }
            }
        } finally { Pop-Location }
    }
} finally {
    foreach ($k in $previous.Keys) { [Environment]::SetEnvironmentVariable($k, $previous[$k]) }
}
