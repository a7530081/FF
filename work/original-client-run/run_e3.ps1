# Stage E3: one command per experiment, no keyboard/mouse needed (with -AutoLogin). Loopback only.
#   .\run_e3.ps1 -Name load  -AutoLogin -ServerArgs '--e3-load quests,daily'
#   .\run_e3.ps1 -Name fight -AutoLogin -ServerArgs '--e3-move --e3-monster --e3-allies --e3-combat --e3-load quests,daily --e3-script 10:spawn,14:recruit,20:fight,120:disband'
# Starts zone_c.py (lobby 54994 + zone 54995) with the given flags, launches the game copy through run_e1.ps1
# (E3_AUTO_START / E3_AUTO_CHARA patches when -AutoLogin), saves window captures, then stops the game and the server.
# -NoGame runs only the server and the capture loop (for checking this script itself).
# Stage E4 (docs/original-client-play.md): -Bridge also starts the .NET rules host (src/Reimagined.OriginalFront, scratch build in
# work\original-front-build) on 127.0.0.1:54996 and adds '--bridge 54996' to the server; -CastQueue sets E4_CAST_QUEUE=1 for
# launch_mem.py (native cast bar through the client's own action queue). -ShotEvery accepts fractions (e.g. 0.5).
#   .\run_e3.ps1 -Name play -AutoLogin -Bridge -CastQueue -Seconds 170 -ShotEvery 2 -Shots 80 -ServerArgs '--e3-load all --e3-move --e3-allies --e3-party helpers --e3-script 20:recruit'
# Charamake (docs/original-client-charamake.md): -SelectOnly passes the title screen but stops at the native character list
# (E3_AUTO_START=1, E3_AUTO_CHARA=0); add '--chara-state <per-run folder>\lobby-characters.json' to -ServerArgs for lobby records.
param([string]$Name='e3', [string]$ServerArgs='', [int]$Seconds=240, [switch]$AutoLogin, [switch]$SelectOnly, [int]$Shots=12, [double]$ShotEvery=15, [switch]$KeepGame, [switch]$NoGame, [switch]$Bridge, [switch]$CastQueue, [string]$BridgeArgs='--start-near-monster', [string]$BridgeState='state\original-client-runs', [switch]$ShotTrigger, [switch]$StatusProbe, [switch]$FlightProbe, [int]$Burst=4, [double]$BurstEvery=0.15)
$ErrorActionPreference='Stop'
$run="D:\Download\remake\work\original-client-run"; $py="D:\Download\remake\work\original-client-study\venv\Scripts\python.exe"
Set-Location $run
# E16: refuse before anything starts when Windows has no physical display (read-only check, never wakes anything); -NoGame needs none
if (-not $NoGame) { . "$run\display_check.ps1"; $disp = Test-PhysicalDisplay; if (-not $disp.Ok) { $disp.Message; "($($disp.Detail))"; exit 2 } }
if (Get-NetTCPConnection -State Listen -LocalPort 54994,54995 -ErrorAction SilentlyContinue) { "PORTS BUSY: close the earlier server first"; exit 1 }
if (Get-Process ffxiv_dx11 -ErrorAction SilentlyContinue) { "GAME ALREADY RUNNING: close it first"; exit 1 }
$stamp=[int][double]::Parse((Get-Date -UFormat %s)); $tag="-$Name"
$host_=$null
if ($Bridge) {
  if (Get-NetTCPConnection -State Listen -LocalPort 54996 -ErrorAction SilentlyContinue) { "PORT 54996 BUSY"; exit 1 }
  $env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$root="D:\Download\remake"; $env:DOTNET_CLI_HOME="$root\work\engine_route\dotnet-home"
  $dll="$root\work\original-front-build\bin\Reimagined.OriginalFront\release\Reimagined.OriginalFront.dll"
  if (-not (Test-Path $dll)) { "BRIDGE NOT BUILT: sh work/original-front-build.sh"; exit 1 }
  $hargs=('"{0}" --project-root "{1}" --state "{1}\{2}" --port 54996 {3}' -f $dll, $root, $BridgeState, $BridgeArgs).Trim()
  $host_=Start-Process -PassThru -WindowStyle Minimized -FilePath "$root\work\engine_route\dotnet\dotnet.exe" -ArgumentList $hargs -RedirectStandardOutput "logs\$Name-$stamp-rules.log" -RedirectStandardError "logs\$Name-$stamp-rules-err.log"
  Start-Sleep -Seconds 4
  if ($host_.HasExited) { "RULES HOST EXITED early, see logs\$Name-$stamp-rules*.log"; exit 1 }
  $ServerArgs = "--bridge 54996 $ServerArgs"
}
# PS 5.1 Start-Process joins -ArgumentList elements without quoting, so each call gets one pre-built string
# E7: -ShotTrigger: the front appends a line to logs\$Name-$stamp-trigger.txt when an ally acts; capture_window.py takes a burst
$trig="logs\$Name-$stamp-trigger.txt"
if ($ShotTrigger) { $ServerArgs = "$ServerArgs --bridge-shot-trigger $trig"; New-Item -ItemType File $trig -Force | Out-Null }
$srvArgs=("-B zone_c.py --duration {0} --tag={1} {2}" -f ($Seconds+60), $tag, $ServerArgs).Trim()
$srv=Start-Process -PassThru -WindowStyle Minimized -FilePath $py -ArgumentList $srvArgs -RedirectStandardOutput "logs\$Name-$stamp-stdout.log" -RedirectStandardError "logs\$Name-$stamp-stderr.log"
Start-Sleep -Seconds $(if ($Bridge) { 8 } else { 3 })
if ($srv.HasExited) { "SERVER EXITED early, see logs\$Name-$stamp-stderr.log"; if ($host_ -and -not $host_.HasExited) { Stop-Process -Id $host_.Id -Force }; exit 1 }
# E12 item 3: the client's list cursor follows LastLogin0/1 in userdata\FFXIV.cfg; -AutoLogin sets it to slot 0 of the lobby file
if ($AutoLogin) { $lob = if ($ServerArgs -match '--chara-state\s+"?([^"]+?\.json)') { $Matches[1] } else { '' }; & $py -B set_last_login.py "$run\userdata\FFXIV.cfg" $lob }
if ($AutoLogin) { $env:E3_AUTO_START='1'; $env:E3_AUTO_CHARA='1' } elseif ($SelectOnly) { $env:E3_AUTO_START='1'; $env:E3_AUTO_CHARA='0' } else { $env:E3_AUTO_START='0'; $env:E3_AUTO_CHARA='0' }
$env:E4_CAST_QUEUE = $(if ($CastQueue) { '1' } else { '0' })
$capArgs="-B capture_window.py --process ffxiv_dx11.exe --out logs\$Name-$stamp-%02d.png --every $ShotEvery --count $Shots$(if ($ShotTrigger) { " --trigger $trig --burst $Burst --burst-every $BurstEvery" } else { '' })"
$cap=Start-Process -PassThru -WindowStyle Minimized -FilePath $py -ArgumentList $capArgs -RedirectStandardOutput "logs\$Name-$stamp-shots.log" -RedirectStandardError "logs\$Name-$stamp-shots-err.log"
# E8: -StatusProbe: read-only memory probe of the local player's StatusManager (e8_status_probe.py) once the game process exists
$probe=$null
if ($StatusProbe) {
  $probe=Start-Job -ArgumentList $run,$py,$Name,$stamp,$Seconds -ScriptBlock { param($run,$py,$Name,$stamp,$Seconds)
    for ($i=0; $i -lt 120; $i++) { $g=Get-Process ffxiv_dx11 -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$run\game\*" } | Select-Object -First 1; if ($g) { break }; Start-Sleep -Milliseconds 500 }
    if ($g) { & $py -B "$run\e8_status_probe.py" $g.Id $Seconds 0.5 "$run\logs\$Name-$stamp-status-probe.txt" } }
}
# E17: -FlightProbe: read-only memory probe of flight / dive / pillion state (work\e17\flight_probe.py, measurements 1-7); off unless asked
$fprobe=$null
if ($FlightProbe) {
  $fprobe=Start-Job -ArgumentList $run,$py,$Name,$stamp,$Seconds -ScriptBlock { param($run,$py,$Name,$stamp,$Seconds)
    for ($i=0; $i -lt 120; $i++) { $g=Get-Process ffxiv_dx11 -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$run\game\*" } | Select-Object -First 1; if ($g) { break }; Start-Sleep -Milliseconds 500 }
    if ($g) { & $py -I -B "$run\..\e17\flight_probe.py" $g.Id $Seconds 0.5 "$run\logs\$Name-$stamp-flight-probe.txt" } }
}
if ($NoGame) { "NoGame: server and capture only for $Seconds s"; Start-Sleep -Seconds $Seconds } else { & "$run\run_e1.ps1" -Seconds $Seconds }
if (-not $KeepGame) { Get-Process ffxiv_dx11 -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$run\game\*" } | Stop-Process -Force }
if (-not $cap.HasExited) { Stop-Process -Id $cap.Id -Force }
if ($probe) { Stop-Job $probe -ErrorAction SilentlyContinue; Remove-Job $probe -Force -ErrorAction SilentlyContinue }
if ($fprobe) { Stop-Job $fprobe -ErrorAction SilentlyContinue; Remove-Job $fprobe -Force -ErrorAction SilentlyContinue }
if (-not $srv.HasExited) { Stop-Process -Id $srv.Id -Force }
if ($host_ -and -not $host_.HasExited) { Stop-Process -Id $host_.Id -Force }
Start-Sleep -Seconds 1
$log = Get-ChildItem "logs\lobby-b-*$tag.log" | Sort-Object LastWriteTime | Select-Object -Last 1
"server log: $(if ($log) { $log.FullName } else { 'NONE' })"
"shots: logs\$Name-$stamp-*.png (method per shot in logs\$Name-$stamp-shots.log)"
if ($log) { Select-String -Path $log.FullName -Pattern 'LISTEN|LOADWAIT|E3 (MONSTER|ALLY|PARTY|FIGHT|DEATH|ACTIONREQ|THREAD ERROR|CMD|FREEFORM|BRIDGE|SPAWN ally|CAST player|EFFECT player|ZONE|CHAT|RULES)|HANDLER ERROR|CLOSE' | Select-Object -First 60 | ForEach-Object { $_.Line.Substring(0, [Math]::Min(220, $_.Line.Length)) } }
"listeners left: " + ((Get-NetTCPConnection -State Listen -LocalPort 54994,54995,54996 -ErrorAction SilentlyContinue | Measure-Object).Count)
