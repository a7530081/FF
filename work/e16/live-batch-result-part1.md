# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-07T19:40:22. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e16-a4 | teleport (Aetheryte 53) + Return cast-bar frames (redo of e15-a4) | 186 | - | 228 | TRAVEL client 473 teleport=0; TRAVEL result teleport-commit accepted=True=0; TRAVEL client 473 return=1; TRAVEL result return accepted=True=1; TRAVEL arrival failed=0 | - | listen 0 game 0 | state\original-client-runs\e16-a4-1796671814 |
| e16-p1 | recruit PLD/SCH/NIN: party list icons, levels, HP, companion looks (redo of e15-p1) | 166 | - | 67 | recruit pld sch nin=1; SPAWN ally=3; PARTY=4 | - | listen 0 game 0 | state\original-client-runs\e16-p1-1796672000 |
