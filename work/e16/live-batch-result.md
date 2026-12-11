# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-07T20:09:33. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e16-gla | new GLA character, auto-fight (melee stand-off 2.0 m / reach 2.6 m) | 256 | - | 74 | RANGE player job=0; CAST player=0; EFFECT player=0; melee=0 | work\e16\live\accept-e16-gla.json | listen 0 game 0 | state\original-client-runs\e16-gla-1796672447 |
| e16-s152a | E10-S152 party scenario, OF_PREPULL=0 (control) | 316 | - | 93 | chain-none=15; prepull-start=0; roam-start=1 | work\e16\live\accept-e16-s152a.json | listen 0 game 0 | state\original-client-runs\e16-s152a-1796672703 |
| e16-s152b | E10-S152 party scenario, OF_PREPULL=1 (pre-pull on) | 316 | - | 92 | chain-none=12; prepull-start=0; roam-start=0 | work\e16\live\accept-e16-s152b.json | listen 0 game 0 | state\original-client-runs\e16-s152b-1796673019 |
| e16-m1 | M1 cutscene flags: travel evscene 66130 4 0xC01 vs flags 0 (TESTAID, target = the player) | 126 | - | 143 | TRAVEL TESTAID travel evscene=2; EventPlay=2; op=710=2; CONDITIONS=4 | - | listen 0 game 0 | state\original-client-runs\e16-m1-1796673336 |
| e16-q1 | OF_SCENES_NEW=1 (SceneRun hook; hand-over off): 65881 accept at 雅雅凱 (1002279) through the real Talk route (TESTAID evtalk) + scene 2 alone | 136 | - | 94 | TRAVEL TESTAID travel evtalk=1; EventPlay=3; op=710=2; quest-op=0; SCENES mode=1; SceneRun on=1; SceneRun over interaction=1 | - | listen 0 game 0 | state\original-client-runs\e16-q1-1796673462 |
| e16-f1 | M1-M3 + dive link: OF_FLIGHT=1 with TEST AID zone 141 (login InitZone 0x12 -> PS+0x5e9 1), ACS 165 {0}/{1}, ACS 164 set 19; OF_DIVE=1 PlayerSetup link 340 | 136 | - | 53 | E17 login InitZone flag 0x10 SET=1; FLIGHT TESTAID=5; FLIGHT state=3; E17 flight state at login=1; flight-probe lines=35 | - | listen 0 game 0 | state\original-client-runs\e16-f1-1796673599 |
| e16-f4 | M4-M5: player Mount 814 (mode 4, +0x1cd2) and the E14 companion own-mount path (+0x22e8 of recruited BattleNpcs) | 166 | - | 60 | TRAVEL result mount accepted=True=1; TRAVEL result seat=2; TRAVEL result dismount=2; flight-probe lines=147 | - | listen 0 game 0 | state\original-client-runs\e16-f4-1796673735 |
| e16-f6 | M6: OF_PILLION=1 board_steps on 雷格里亞TYPE-G (mount 151, ExtraSeats 3): passenger +0x2354==10, +0x2355==seat0+1, +0x88==owner, seat table | 166 | - | 119 | OF_PILLION auto-seat=2; TRAVEL result seat=2; TRAVEL result seat accepted=True=1; TRAVEL result dismount=2; flight-probe lines=76 | - | listen 0 game 0 | state\original-client-runs\e16-f6-1796673901 |
| e16-f7 | M7: ACS 41 {340,1} (TESTAID dive unlock) -> UIState unlock link 340 (no OF_DIVE, so the login has it clear) | 106 | - | 28 | FLIGHT TESTAID dive unlock=1flight-probe lines=25 | - | listen 0 game 0 | state\original-client-runs\e16-f7-1796674068 |
