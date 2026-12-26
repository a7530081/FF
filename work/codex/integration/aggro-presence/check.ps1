$ErrorActionPreference='Stop'
$dotnet=Join-Path $PWD 'work/engine_route/dotnet/dotnet.exe'
$cache=Join-Path $PWD 'work/engine_route/nuget'
$out=Join-Path $PWD ("work/e27/suite/results/aggro-presence-"+[Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $out|Out-Null
Write-Output $out
$env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME=$out
& $dotnet build work/codex/integration/aggro-presence/Presence.csproj -c Release --artifacts-path $out --source $cache --disable-build-servers -p:NuGetAudit=false -p:UseSharedCompilation=false -v:q *> "$out/build.log"
if($LASTEXITCODE){Get-Content "$out/build.log" -Tail 10;throw "build"}
& $dotnet "$out/bin/Presence/release/Presence.dll" "$PWD" "$out" *> "$out/check.log"
$rc=$LASTEXITCODE
Get-Content "$out/check.log" -Tail 16
exit $rc