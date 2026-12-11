# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T14:38:00. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e22-pthm1 | E22 spec-rotation pacing THM Lv1 then Lv10 (setlevel + goto level) at 140, zero input | 167 | - | 27 | RULES rotation mode=1; EFFECT player=40; TEST LEVEL=1; start near=1; ENGAGE=17; killed=0; STATS=37 | work\e16\live\accept-e22-pthm1.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e22-pthm1-1796739440 |
| e22-pthm2 | E22 spec-rotation pacing THM Lv20/30/40/50 at 153 (OF_PREGRANT setlevel 20, then setlevel + goto level), zero input | 246 | - | 43 | RULES rotation mode=1; EFFECT player=46; TEST LEVEL=4; start near=3; ENGAGE=22; killed=0; STATS=29; OF_PREGRANT=1 | work\e16\live\accept-e22-pthm2.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e22-pthm2-1796739608 |
| e22-pcnj1 | E22 spec-rotation pacing CNJ Lv1 then Lv10 (setlevel + goto level) at 140, zero input | 166 | - | 27 | RULES rotation mode=1; EFFECT player=41; TEST LEVEL=1; start near=1; ENGAGE=14; killed=0; STATS=31 | work\e16\live\accept-e22-pcnj1.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e22-pcnj1-1796739854 |
| e22-pcnj2 | E22 spec-rotation pacing CNJ Lv20/30/40/50 at 153 (OF_PREGRANT setlevel 20, then setlevel + goto level), zero input | 246 | - | 43 | RULES rotation mode=1; EFFECT player=63; TEST LEVEL=4; start near=3; ENGAGE=15; killed=0; STATS=29; OF_PREGRANT=1 | work\e16\live\accept-e22-pcnj2.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e22-pcnj2-1796740021 |
| e22-pgla1 | E22 spec-rotation pacing GLA Lv1 then Lv10 (setlevel + goto level) at 140, zero input | 166 | - | 27 | RULES rotation mode=1; EFFECT player=69; TEST LEVEL=1; start near=1; ENGAGE=41; killed=0; STATS=37 | work\e16\live\accept-e22-pgla1.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e22-pgla1-1796740267 |
| e22-pgla2 | E22 spec-rotation pacing GLA Lv20/30/40/50 at 153 (OF_PREGRANT setlevel 20, then setlevel + goto level), zero input | 247 | - | 43 | RULES rotation mode=1; EFFECT player=74; TEST LEVEL=4; start near=3; ENGAGE=23; killed=0; STATS=29; OF_PREGRANT=1 | work\e16\live\accept-e22-pgla2.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e22-pgla2-1796740434 |
