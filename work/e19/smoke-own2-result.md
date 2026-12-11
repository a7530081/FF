# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-07T22:45:15. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e19b-own | E19 owner-test switch set (handover, scenes-new, flight 141, owner aids): login + auto-fight in 141, grant potion + use via ACS 0x750 2 | 197 | - | 55 | CAST player=0; EFFECT player=7; ITEM =2; CT3 =1; inv-loot=0; TRAVEL result mount accepted=True=1; LOGOUT=0 | work\e16\live\accept-e19b-own.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e19b-own-1796683318 |
