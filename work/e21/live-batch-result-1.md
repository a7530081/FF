# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T10:07:13. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e21-eq3 | E21 quest flow end-to-end without clicks: 65881 accept, talk, kills (test questkill), report; clicks replaced by injected EventReturn (travel evreturn) | 151 | - | 107 | TRAVEL TESTAID=13; EVENTS=6; op=710=3; quest-op=0; quest-result=0; quest-update=0; QuestActiveList=3; QuestTracker=12; WARP=2 | - | listen 0 game 0 | state\original-client-runs\e21-eq3-1796723888 |
| e21-edr | E20 item 8: player KO (AC 14, SetMode 2), Revive dialog frame after 3 s, return (TESTAID = CT 200 arg 8) to the home point with 衰弱 43 | 136 | - | 97 | DEATH=7; death-return=3; weakness=1; REVIVE=3; ZONE change=3; TRAVEL=5 | - | listen 0 game 0 | state\original-client-runs\e21-edr-1796724040 |
| e21-xcnj | E19 CNJ Lv1 pacing, then setlevel 15/35 (lily stage) | 256 | - | 74 | EFFECT player=34; GAUGE=4; TEST LEVEL=2 | work\e16\live\accept-e21-xcnj.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e21-xcnj-1796724177 |
