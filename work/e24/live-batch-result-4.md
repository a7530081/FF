# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T22:19:39. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e24-pkthm30 | E23 pacing THM Lv30 at 153, level-typical gear, 300 s (>=5 kills), zero input | 316 | - | 14 | RULES rotation mode=1; EFFECT player=22; TEST LEVEL=1; start near=0; ENGAGE=39; STATS=16; OF_PREGRANT=1; OF_TEST_GEAR=2; QUEST LOCK=1 | work\e16\live\accept-e24-pkthm30.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e24-pkthm30-1796767249 |
| e24-pkgla40 | E23 pacing GLA Lv40 at 153, level-typical gear, 300 s (>=5 kills), zero input | 317 | - | 14 | RULES rotation mode=1; EFFECT player=197; TEST LEVEL=1; start near=0; ENGAGE=33; STATS=16; OF_PREGRANT=1; OF_TEST_GEAR=2; QUEST LOCK=1 | work\e16\live\accept-e24-pkgla40.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e24-pkgla40-1796767566 |
| e24-dsas | E24 duty combat world: Sastasha (cfc 4) simulated by the rules (instance map 1036, 100 BNpcName-bound placements, party of 4 recruited); TEST AID OF_DUTY_AUTOWALK=bosses moves the party to each boss; clear -> coffer -> leave; zero input | 496 | - | 76 | DUTY WORLD=16; DUTY TESTAID=10; DUTY result=8; DIRECTOR send=12; DIRECTOR client CT=5; ZONE change=6; SPAWN=134; refuse=6; TRAVEL arrive=1; actor-downed=0 | - | listen 0 game 0 | state\original-client-runs\e24-dsas-1796767883 |
