# Each project has its own synthetic state. Reuse the shared host build between stages.
param([ValidateSet('aftermath','highlands','vigil','return','camp','wind','rescue','council','finale','dawn','trail','relay','relay72','relay77','all')][string]$Stage='all')
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath "$PSScriptRoot/../../../..").Path
$cache=Join-Path $root 'work/codex/cache/arr-route-host'
[void][IO.Directory]::CreateDirectory($cache)
if ((Get-Item -LiteralPath $cache).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected cache link' }
$dotnet=Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$settings=@{
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
TEMP=$cache; TMP=$cache; DOTNET_CLI_HOME=$cache; NUGET_PACKAGES="$cache/packages"
    DOTNET_GENERATE_ASPNET_CERTIFICATE='false'; DOTNET_CLI_TELEMETRY_OPTOUT='1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_NOLOGO='1'
}
$old=@{}
Push-Location -LiteralPath $root
try {
    foreach ($key in $settings.Keys) {
        $old[$key]=[Environment]::GetEnvironmentVariable($key,'Process')
        [Environment]::SetEnvironmentVariable($key,$settings[$key],'Process')
    }
    $chain=$Stage -in 'relay','relay72','relay77'
    if ($chain) {
        $nonce=[guid]::NewGuid().ToString('N')
        $relay=Join-Path $cache "relay-$nonce"
        if (Test-Path -LiteralPath $relay) { throw 'Existing relay' }
        [void][IO.Directory]::CreateDirectory($relay)
    }
    # Tidal cannot be run independently. Its eight characters must come from Trail.
    $names='Aftermath','Highlands','Vigil','Return','Camp','Wind','Rescue','Council','Finale','Dawn','Trail'
    if ($chain) { $names='Finale','Dawn','Trail','Tidal' }
    if ($Stage -in 'relay72','relay77') { $names+='Undertow' }
    foreach ($name in $names) {
        if (!$chain -and $Stage -ne 'all' -and $Stage -ne $name) { continue }
        $folder=$name.ToLowerInvariant()+'-host'
        & $dotnet build "$PSScriptRoot/$folder/$name.csproj" --source work/engine_route/nuget --artifacts-path $cache -c Release -p:NuGetAudit=false -p:UseSharedCompilation=false --disable-build-servers -m:1 -v:q
        if ($LASTEXITCODE) { throw "$name build failed" }
        $dll="$cache/bin/$name/release/$name.dll"
        if ($name -eq 'Undertow') {
            # End each process before checking the next handoff. Do not project a second result.
            foreach ($phase in 'project','report','follow') {
                & $dotnet $dll --relay $nonce $phase
                if ($LASTEXITCODE) { throw "$name $phase replay failed" }
            }
            continue
        }
        if ($chain) { & $dotnet $dll --relay $nonce }
        else { & $dotnet $dll }
        if ($LASTEXITCODE) { throw "$name replay failed" }
    }
    if ($Stage -eq 'relay77') {
        # Only pass the fresh nonce after all seven upstream processes have succeeded.
        # The admission check copies this synthetic relay and verifies it stays unchanged.
        & (Join-Path $PSScriptRoot '../duty-77/check.ps1') -Relay $nonce
        if (!$?) { throw 'CFC 77 admission check failed' }
    }
    if ($chain) { Write-Output "PASS $Stage relay-$nonce" }
} finally {
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key,$old[$key],'Process') }
    Pop-Location
}
