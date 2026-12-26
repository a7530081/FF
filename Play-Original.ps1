# One command for the owner: the original-client route (docs/original-client-play.md).
# Starts the .NET rules host (Reimagined.OriginalFront, 127.0.0.1:54996, save state\original-client), the Python protocol front
# (zone_c.py: lobby 54994 + zone 54995, loopback only), then the unmodified game copy with in-memory patches and no-input login.
# When the game exits, everything is stopped. No input automation; the non-loopback connection watch of run_e1.ps1 stays on.
# Options: -NoCastQueue (server ActorCast instead of the native cast bar patch), -StartNearMonster, -Seconds (watch limit),
# -Roam (opt-in, E10 rule original-front-roam-v1 / original-front-chain-pull-v1: with auto on, after a pack dies the character
# walks to the next idle monster of level L-3+ within 300 m and the next one is pulled before the last falls; off by default;
# the walk is the client's own run (E10 native MoveTo; keys are ignored until it arrives, stops, or "auto off"),
# -MoveProbe (E10: read-only memory log of the movement gates, conditions and WASD input, logs\play-<stamp>-move-probe.txt).
# In game: type "recruit" / "disband" / "auto on" / "auto off" / "goto <placement instance id>" in /say, or append the line to
# work\original-client-run\logs\play-control.txt. The character starts alone; allies join only on "recruit" and leave on
# "disband" or when the character leaves the field. Save: state\original-client\careers.json (levels, EXP, drafts persist).
# Monsters of 140/141/145 come from data\original-client\spawns (labelled dataset; docs/original-client-spawns.md).
# Character select (docs/original-client-charamake.md): the game stops at its own character list (lobby records in
# state\original-client\lobby-characters.json; the existing save is slot 0). Create, delete and log in there with the client's
# own screens. -AutoLogin restores the old no-input login with the first character in the list.
# E19: -State <dir> runs on another save folder (work\e19\Play-OwnerTest.cmd uses a copy under state\original-client-runs); default unchanged.
param([int]$Seconds=14400, [switch]$NoCastQueue, [switch]$StartNearMonster, [switch]$Roam, [switch]$MoveProbe, [switch]$AutoLogin, [string]$State='')
$ErrorActionPreference='Stop'
$root=$PSScriptRoot; $stateDir=$(if ($State) { $State } else { "$root\state\original-client" });$run="$root\work\original-client-run"; $py="$root\work\original-client-study\venv\Scripts\python.exe"
. "$run\content_profile.ps1"
$contentOverlay = Get-ProjectContentOverlay -Python $py
# E16: refuse before anything starts when Windows has no physical display (read-only check, never wakes anything)
. "$run\display_check.ps1"; $disp = Test-PhysicalDisplay
if (-not $disp.Ok) { $disp.Message; "($($disp.Detail))"; exit 2 }
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$dotnet="$root\work\engine_route\dotnet\dotnet.exe"; $env:DOTNET_CLI_HOME="$root\work\engine_route\dotnet-home"
$dll="$root\work\original-front-build\bin\Reimagined.OriginalFront\release\Reimagined.OriginalFront.dll"
Set-Location $run
function Assert-SessionAvailable {
    if (Get-NetTCPConnection -State Listen -LocalPort 54994,54995,54996 -ErrorAction SilentlyContinue) { "PORTS BUSY (54994-54996): an earlier session is still running"; exit 1 }
    if (Get-Process ffxiv_dx11 -ErrorAction SilentlyContinue) { "GAME ALREADY RUNNING"; exit 1 }
}
Assert-SessionAvailable
# Verify the current sources before using the DLL. A failed build can leave a previous DLL behind.
$env:NUGET_PACKAGES="$root\work\engine_route\nuget"; $env:MSBuildEnableWorkloadResolver='false'
$env:DOTNET_CLI_TELEMETRY_OPTOUT='1'; $env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'
"Checking the local rules build ..."
& $dotnet build "$root\src\Reimagined.OriginalFront\Reimagined.OriginalFront.csproj" -c Release --artifacts-path "$root\work\original-front-build" -m:1 -p:BuildInParallel=false --source $env:NUGET_PACKAGES -p:NuGetAudit=false --disable-build-servers -p:UseSharedCompilation=false -nologo -v:quiet
$buildExit = $LASTEXITCODE
if ($buildExit -ne 0) { "BUILD FAILED (exit $buildExit). Refusing to use a previous build."; exit $buildExit }
if (-not (Test-Path -LiteralPath $dll -PathType Leaf)) { "BUILD FAILED (missing output)"; exit 1 }
Assert-SessionAvailable
$stamp=[int][double]::Parse((Get-Date -UFormat %s))
# E8: player casts start at the client's own request (native queue); with -NoCastQueue there is no queue, so the rules time them
$hargs=('"{0}" --project-root "{1}" --state "{5}" --port 54996{2}{3}{4}' -f $dll, $root, $(if ($StartNearMonster) { ' --start-near-monster' } else { '' }), $(if ($NoCastQueue) { ' --server-timed' } else { '' }), $(if ($Roam) { ' --roam' } else { '' }), $stateDir)
$started = [Collections.Generic.List[object]]::new()
$prepared = $false
try {
    $rules=Invoke-WithProjectContent -Started $started -Overlay $contentOverlay -Action { Start-Process -PassThru -WindowStyle Hidden -FilePath $dotnet -ArgumentList $hargs -RedirectStandardOutput "logs\play-$stamp-rules.log" -RedirectStandardError "logs\play-$stamp-rules-err.log" }
    Start-Sleep -Seconds 4
    if ($rules.HasExited) { "RULES HOST EXITED, see logs\play-$stamp-rules-err.log"; exit 1 }
    $ctl="logs\play-control.txt"; if (-not (Test-Path $ctl)) { New-Item -ItemType File $ctl | Out-Null }
    $cast=$(if ($NoCastQueue) { 'actorcast' } else { 'queue' })
    $srvArgs="-B zone_c.py --duration $($Seconds+120) --tag=-play --bridge 54996 --bridge-player-cast $cast --client-replies on --howto-seen 1 --e3-load all --e3-move --e3-allies --e3-party partylist --e3-control $ctl --chara-state `"$stateDir\lobby-characters.json`""
    $srv=Invoke-WithProjectContent -Started $started -Overlay $contentOverlay -Action { Start-Process -PassThru -WindowStyle Hidden -FilePath $py -ArgumentList $srvArgs -RedirectStandardOutput "logs\play-$stamp-front.log" -RedirectStandardError "logs\play-$stamp-front-err.log" }
    Start-Sleep -Seconds 5
    if ($srv.HasExited) { "FRONT EXITED, see logs\play-$stamp-front-err.log"; exit 1 }
    # E12: -AutoLogin logs in slot 0 (the list cursor follows LastLogin0/1 in the game's own userdata\FFXIV.cfg copy)
    if ($AutoLogin) { & $py -B "$run\set_last_login.py" "$run\userdata\FFXIV.cfg" "$stateDir\lobby-characters.json" }
    $env:E3_AUTO_START='1'; $env:E3_AUTO_CHARA=$(if ($AutoLogin) { '1' } else { '0' });$env:E4_CAST_QUEUE=$(if ($NoCastQueue) { '0' } else { '1' })
    $probe=$null
    if ($MoveProbe) {
      $probe=Start-Job -ArgumentList $run,$py,$stamp,$Seconds -ScriptBlock { param($run,$py,$stamp,$Seconds)
        for ($i=0; $i -lt 240; $i++) { $g=Get-Process ffxiv_dx11 -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$run\game\*" } | Select-Object -First 1; if ($g) { break }; Start-Sleep -Milliseconds 500 }
        if ($g) { & $py -I -B "$run\..\e10\automove\move_probe.py" $g.Id $Seconds 0.25 "$run\logs\play-$stamp-move-probe.txt" } }
    }
    $prepared = $true
} finally {
    if (-not $prepared) { Stop-ProjectHosts $started }
}
try { & "$run\run_e1.ps1" -Seconds $Seconds 2>$null }
finally {
  try {
    Get-Process ffxiv_dx11 -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$run\game\*" } | Stop-Process -Force
    if ($probe) { Stop-Job $probe -ErrorAction SilentlyContinue; Remove-Job $probe -Force -ErrorAction SilentlyContinue }
  } finally {
    Stop-ProjectHosts $started
  }
  Start-Sleep -Seconds 1
  "stopped. listeners left: " + ((Get-NetTCPConnection -State Listen -LocalPort 54994,54995,54996 -ErrorAction SilentlyContinue | Measure-Object).Count)
}
