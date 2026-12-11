# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T08:18:58. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e20-eq1 | E20 item 1: 雅雅凱 SwitchTalk 0x1F000B nested DefaultTalk text, PlayerSetup first class (quest marker over 雅雅凱), 65881 offer scene | 146 | - | 101 | TRAVEL TESTAID travel evtalk=2; EVENTS=6; EventStart=3; EventPlay=2; quest-op=0; first class=0; PlayerSetup=2 | - | listen 0 game 0 | state\original-client-runs\e20-eq1-1796717058 |
| e20-est | E20 item 3: Sprint 50 / food 48 / gauge kept across a zone change (FinishZoning status resend), status-off gate | 126 | - | 48 | STATUS=16; ZONE change=6; FinishZoning=7; TRAVEL=10 | - | listen 0 game 0 | state\original-client-runs\e20-est-1796717205 |
| e20-erg | E20 item 7: natural regen out of combat (+10 % HP/MP per 3 s), then a fight (+1 %), combat end: Conditions 792 InCombat clear, hate list empty, leash | 166 | - | 66 | test-aid=1; COMBAT=13; CONDITIONS 792=6; HP player=0; hp =2 | - | listen 0 game 0 | state\original-client-runs\e20-erg-1796717332 |
| e20-edr | E20 item 8: player KO (AC 14, SetMode 2), Revive dialog frame after 3 s, return (TESTAID = CT 200 arg 8) to the home point with 衰弱 43 | 136 | - | 94 | DEATH=6; death-return=2; weakness=1; REVIVE=7; ZONE change=0; TRAVEL=2 | - | listen 0 game 0 | state\original-client-runs\e20-edr-1796717499 |
| e20-erz | E20 item 8: raise by the healer companion (CNJ/WHM recruited) while the party fights; 衰弱 43 after the raise | 166 | - | 119 | DEATH=6; RAISE=5; weakness=1; raised=1; COMPANION=8 | - | listen 0 game 0 | state\original-client-runs\e20-erz-1796717635 |
| e20-efp | E20 item 5: flight regression probe in 140 (the owner tested in 140; E20 owner launcher opens every ARR field): InitZone 0x10, ACS 165, CT 616 | 137 | - | 52 | E17 login InitZone flag 0x10=1; FLIGHT=27; TRAVEL result mount=3; ZONE change=3; flight-probe lines=69 | - | listen 0 game 0 | state\original-client-runs\e20-efp-1796717802 |
