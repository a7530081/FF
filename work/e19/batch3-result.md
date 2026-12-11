# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T02:56:24. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e19d-xdir | E19 OF_DUTY director chain: Sastasha (cfc 4) ACS100 -> CT801 -> 834 -> commence timer; wipe fade; clear banner+WinBGM 18; chest 240/940/926; ACS101 on leave | 197 | - | 157 | DIRECTOR begin=1; DIRECTOR send=14; DIRECTOR client CT=5; DIRECTOR commence before=0; DIRECTOR TESTAID=0; DUTY result=8; ZONE change=6; BRIDGE ready=3 | - | listen 0 game 0 | state\original-client-runs\e19d-xdir-1796697588 |
| e19d-xdir3 | E19 clear variant B: 0x40000003 {1} instead of 0x40000002 | 127 | - | 92 | DIRECTOR begin=1; DIRECTOR send=7; DIRECTOR client CT=5; DUTY result=5; ZONE change=2 | - | listen 0 game 0 | state\original-client-runs\e19d-xdir3-1796697786 |
| e19d-xdirq | E19 measurement 6: ACS100 type 0x8006 (no timer expected) vs 0x8003 test director in 141 | 107 | - | 73 | DIRECTOR send=5; DIRECTOR client CT=1; DIRECTOR TESTAID=1 | - | listen 0 game 0 | state\original-client-runs\e19d-xdirq-1796697913 |
| e19d-xq1 | E19 quests: 雅雅凱 (1002279) beside the player; evtalk 65719 (guild join, instance target) then 65880 offer | 167 | - | 120 | TRAVEL TESTAID travel evtalk=2; EventPlay=1; op=710=0; quest-op=0; SceneRun=2; no plan=0; guild-join=0 | - | listen 0 game 0 | state\original-client-runs\e19d-xq1-1796698021 |
| e19d-thm | E19 smoke: existing career login + auto-fight in 141 (no test aid) | 197 | - | 56 | CAST player=0; EFFECT player=18; CT3 =2; CT104=0; CT105=0; CT306=1; CT500=0; ITEM =0; GAUGE=14 | work\e16\live\accept-e19d-thm.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e19d-thm-1796698190 |
| e19d-own | E19 owner-test switch set (handover, scenes-new, flight 141, owner aids): login + auto-fight in 141, grant potion + use via ACS 0x750 2 | 197 | - | 56 | CAST player=0; EFFECT player=13; ITEM =2; CT3 =3; inv-loot=0; TRAVEL result mount accepted=True=1; LOGOUT=0 | work\e16\live\accept-e19d-own.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e19d-own-1796698387 |
