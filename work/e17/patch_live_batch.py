# E17: add the flight / dive / pillion zero-input runs (measurements 1-7) to work/e16/live-batch.ps1 (keeps BOM and line endings).
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'e16', 'live-batch.ps1')
raw = open(p, 'rb').read(); bom = raw.startswith(b'\xef\xbb\xbf'); s = raw.decode('utf-8-sig')
def rep(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)
rep(r"""     Grep=@('TRAVEL TESTAID travel evtalk', 'EventPlay', 'op=710', 'quest-op', 'SCENES mode', 'SceneRun on', 'SceneRun over interaction') }
)""", r"""     Grep=@('TRAVEL TESTAID travel evtalk', 'EventPlay', 'op=710', 'quest-op', 'SCENES mode', 'SceneRun on', 'SceneRun over interaction') }
  # ---- E17 (code only, never run by E17): flight / dive / pillion measurements 1-7 of work/lane-flight/proposal.md. Zero input: TESTAID lines
  # and the read-only probe work\e17\flight_probe.py (run_e3 -FlightProbe -> logs\<run>-<stamp>-flight-probe.txt). See docs/original-client-play.md E17.
  @{ Id='f1'; Purpose='M1-M3 + dive link: OF_FLIGHT=1 with TEST AID zone 141 (login InitZone 0x12 -> PS+0x5e9 1), ACS 165 {0}/{1}, ACS 164 set 19; OF_DIVE=1 PlayerSetup link 340'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=120; ShotEvery=2; Shots=60; Probe=$true
     Env=@{ OF_FLIGHT='1'; OF_FLIGHT_TEST_ZONES='141'; OF_DIVE='1' }; Accept=$false
     Drive=@('25:flight canfly 0', '40:flight canfly 1', '55:flight canfly 0', '70:flight current 2818308 19', '85:flight state')
     Grep=@('E17 login InitZone flag 0x10 SET', 'FLIGHT TESTAID', 'FLIGHT state', 'E17 flight state at login') }
  @{ Id='f4'; Purpose='M4-M5: player Mount 814 (mode 4, +0x1cd2) and the E14 companion own-mount path (+0x22e8 of recruited BattleNpcs)'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=150; ShotEvery=2; Shots=75; Probe=$true; Env=@{}; Accept=$false
     Drive=@('15:recruit pld sch nin', '35:travel unlock-mount 1', '40:travel mount 1', '60:travel seat', '100:travel dismount')
     Grep=@('TRAVEL result mount accepted=True', 'TRAVEL result seat', 'TRAVEL result dismount') }
  @{ Id='f6'; Purpose='M6: OF_PILLION=1 board_steps on 雷格里亞TYPE-G (mount 151, ExtraSeats 3): passenger +0x2354==10, +0x2355==seat0+1, +0x88==owner, seat table'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=150; ShotEvery=1; Shots=140; Probe=$true
     Env=@{ OF_PILLION='1' }; Accept=$false
     Drive=@('15:recruit pld sch nin', '35:travel unlock-mount 151', '40:travel mount 151', '100:travel dismount')
     Grep=@('OF_PILLION auto-seat', 'TRAVEL result seat', 'TRAVEL result seat accepted=True', 'TRAVEL result dismount') }
  @{ Id='f7'; Purpose='M7: ACS 41 {340,1} (TESTAID dive unlock) -> UIState unlock link 340 (no OF_DIVE, so the login has it clear)'
     Src='state\original-client-runs\e15-p1'; Chara=''; BridgeArgs='--territory 141'; Seconds=90; ShotEvery=3; Shots=30; Probe=$true
     Env=@{ OF_FLIGHT='1' }; Accept=$false
     Drive=@('30:dive unlock')
     Grep=@('FLIGHT TESTAID dive unlock') }
)""")
rep(r"""  $plan += "    run_e3 : -Name e16-$($r.Id) -AutoLogin -Bridge -CastQueue -Seconds $($r.Seconds) -ShotEvery $($r.ShotEvery) -Shots $($r.Shots) -BridgeArgs '$($r.BridgeArgs)'"
""", r"""  $plan += "    run_e3 : -Name e16-$($r.Id) -AutoLogin -Bridge -CastQueue -Seconds $($r.Seconds) -ShotEvery $($r.ShotEvery) -Shots $($r.Shots) -BridgeArgs '$($r.BridgeArgs)'$(if ($r.Probe) { ' -FlightProbe' } else { '' })"
""")
rep(r"""foreach ($f in "$run\run_e3.ps1", "$run\display_check.ps1", "$root\work\e13\drive.py", "$root\work\e15\inject.py", "$run\accept_run.py", "$e16\dx_watch.py", "$root\work\e13\display_on.py", $py) {""",
    r"""foreach ($f in "$run\run_e3.ps1", "$run\display_check.ps1", "$root\work\e13\drive.py", "$root\work\e15\inject.py", "$run\accept_run.py", "$e16\dx_watch.py", "$root\work\e13\display_on.py", $py,
              "$root\work\e17\flight_probe.py", "$run\flight_front.py", "$root\data\original-client\travel\flight-e17.json") {""")
rep(r"""$saved = @{}; foreach ($k in 'E14_NET_GUARD', 'E5_NO_NET_VERIFY', 'OF_FIELD_NONCE', 'OF_PREPULL', 'OF_SCENES_NEW', 'OF_QUEST_TEST_AID') { $saved[$k] = [Environment]::GetEnvironmentVariable($k) }""",
    r"""$saved = @{}; foreach ($k in 'E14_NET_GUARD', 'E5_NO_NET_VERIFY', 'OF_FIELD_NONCE', 'OF_PREPULL', 'OF_SCENES_NEW', 'OF_QUEST_TEST_AID', 'OF_FLIGHT', 'OF_FLIGHT_TEST_ZONES', 'OF_DIVE', 'OF_PILLION') { $saved[$k] = [Environment]::GetEnvironmentVariable($k) }""")
rep(r"""    foreach ($k in 'OF_FIELD_NONCE', 'OF_PREPULL', 'OF_SCENES_NEW', 'OF_QUEST_TEST_AID') { [Environment]::SetEnvironmentVariable($k, $null) }""",
    r"""    foreach ($k in 'OF_FIELD_NONCE', 'OF_PREPULL', 'OF_SCENES_NEW', 'OF_QUEST_TEST_AID', 'OF_FLIGHT', 'OF_FLIGHT_TEST_ZONES', 'OF_DIVE', 'OF_PILLION') { [Environment]::SetEnvironmentVariable($k, $null) }""")
rep(r"""    try { & "$run\run_e3.ps1" -Name $name -AutoLogin -Bridge -CastQueue -Seconds $r.Seconds -ShotEvery $r.ShotEvery -Shots $r.Shots -BridgeState $stateRel -BridgeArgs $r.BridgeArgs -ServerArgs $sa 2>&1 |""",
    r"""    try { & "$run\run_e3.ps1" -Name $name -AutoLogin -Bridge -CastQueue -Seconds $r.Seconds -ShotEvery $r.ShotEvery -Shots $r.Shots -BridgeState $stateRel -BridgeArgs $r.BridgeArgs -ServerArgs $sa -FlightProbe:([bool]$r.Probe) 2>&1 |""")
rep(r"""    $hits = foreach ($g in $r.Grep) { $n = 0; foreach ($lf in @($lobby.FullName, $rulesLog) | Where-Object { $_ -and (Test-Path $_) }) { $n += @(Select-String -Path $lf -SimpleMatch $g).Count }; "$g=$n" }""",
    r"""    $hits = foreach ($g in $r.Grep) { $n = 0; foreach ($lf in @($lobby.FullName, $rulesLog) | Where-Object { $_ -and (Test-Path $_) }) { $n += @(Select-String -Path $lf -SimpleMatch $g).Count }; "$g=$n" }
    if ($r.Probe -and $runStamp) { $pf = "$run\logs\$name-$runStamp-flight-probe.txt"; $hits += "flight-probe lines=$(if (Test-Path $pf) { @(Get-Content $pf).Count } else { 'MISSING' })" }""")
out = s.encode('utf-8')
open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out)
print('patched', p)
