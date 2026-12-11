# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-09T04:42:06. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e25-dret1 | E25 duty return freeze A/B 1: no TerminateDirector + BoundByDuty cleared before the return zone change (defaults); duty start -> duty leave at 60 s; frames must show 中薩納蘭 in world and the log client IPC after the return; zero input | 136 | - | 37 | DIRECTOR=48; ZONE change=8; FinishZoning=11; TRAVEL arriv=3; LOADWAIT=1 | - | listen 0 game 0 | state\original-client-runs\e25-dret1-1796789400 |
| e25-dret2 | E25 duty return freeze A/B 2: ACS 101 TerminateDirector (E20-E24 behaviour) + BoundByDuty cleared; zero input | 136 | - | 37 | DIRECTOR=48; ZONE change=8; FinishZoning=11; TRAVEL arriv=3; LOADWAIT=1 | - | listen 0 game 0 | state\original-client-runs\e25-dret2-1796789537 |
| e25-dret3 | E25 duty return freeze A/B 3: no TerminateDirector, BoundByDuty kept (E24 conditions); zero input | 136 | - | 37 | DIRECTOR=48; ZONE change=7; FinishZoning=11; TRAVEL arriv=3; LOADWAIT=1 | - | listen 0 game 0 | state\original-client-runs\e25-dret3-1796789673 |
| e25-dsasdir | E25 Sastasha director sequence (duty_sastasha.py, REF Kawari s1d1_re.lua): walls/memos hidden, wrong coral first (log 2035 + 中毒 + jelly), right coral (2034, var 1), switch -> 銳牙夸爾 with seal logs, keys, doors, Madison x2 (retreat; hounds at 50 %), Denn -> clear -> exit Talk + yes -> return; monster skills with Kawari HP x0.35; TEST AID director auto (goto + injected Talk/yes) every 8 s; zero input | 1517 | - | 352 | DIRECTOR=405; MOBSKILL=1; MOBCAST=0; DUTY WORLD=1; DUTY result=2; DUTY EOBJ=87; ZONE change=2; TRAVEL arriv=1; actor-downed=0; UNHANDLED client=1 | - | listen 0 game 0 | state\original-client-runs\e25-dsasdir-1796789809 |
