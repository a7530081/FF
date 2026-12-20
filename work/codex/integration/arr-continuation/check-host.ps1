# Each project has its own synthetic state. Reuse the shared host build between stages.
param([ValidateSet('aftermath','highlands','vigil','return','camp','wind','rescue','council','finale','dawn','trail','relay','all')][string]$Stage='all')
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath "$PSScriptRoot/../../../..").Path
$cache=Join-Path $root 'work/codex/cache/arr-route-host'
[void][IO.Directory]::CreateDirectory($cache)
if ((Get-Item -LiteralPath $cache).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected cache link' }
$dotnet=Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$settings=@{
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
    if ($Stage -eq 'relay') {
        $nonce=[guid]::NewGuid().ToString('N')
        $relay=Join-Path $cache "relay-$nonce"
        if (Test-Path -LiteralPath $relay) { throw 'Existing relay' }
        [void][IO.Directory]::CreateDirectory($relay)
    }
    foreach ($name in 'Aftermath','Highlands','Vigil','Return','Camp','Wind','Rescue','Council','Finale','Dawn','Trail') {
        if ($Stage -eq 'relay') {
            if ($name -notin 'Finale','Dawn','Trail') { continue }
        } elseif ($Stage -ne 'all' -and $Stage -ne $name) { continue }
        $folder=$name.ToLowerInvariant()+'-host'
        & $dotnet build "$PSScriptRoot/$folder/$name.csproj" --source work/engine_route/nuget --artifacts-path $cache -c Release -p:NuGetAudit=false -p:UseSharedCompilation=false --disable-build-servers -m:1 -v:q
        if ($LASTEXITCODE) { throw "$name build failed" }
        $dll="$cache/bin/$name/release/$name.dll"
        if ($Stage -eq 'relay') { & $dotnet $dll --relay $nonce }
        else { & $dotnet $dll }
        if ($LASTEXITCODE) { throw "$name replay failed" }
    }
} finally {
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key,$old[$key],'Process') }
    Pop-Location
}
