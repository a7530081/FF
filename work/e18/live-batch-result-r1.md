# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-07T20:53:11. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e18-a4 | teleport (Aetheryte 53) + Return cast-bar frames (redo of e15-a4) | 186 | - | 222 | TRAVEL client 473 teleport=1; TRAVEL result teleport-commit accepted=True=1; TRAVEL client 473 return=1; TRAVEL result return accepted=True=1; TRAVEL arrival failed=0 | - | listen 0 game 0 | state\original-client-runs\e18-a4-1796675151 |
| e18-cnj | new CNJ character in 148 (TEST AID OF_TEST_TERRITORY), auto-fight (ranged stand-off must equal E14) | 256 | - | 72 | RANGE player job=0; CAST player=0; EFFECT player=20; TEST AID OF_TEST_TERRITORY=0 | work\e16\live\accept-e18-cnj.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e18-cnj-1796675338 |
| e18-gla | new GLA character in 140 (TEST AID OF_TEST_TERRITORY), auto-fight (melee stand-off 2.0 m / reach 2.6 m) | 256 | - | 73 | RANGE player job=0; CAST player=0; EFFECT player=7; melee=0; TEST AID OF_TEST_TERRITORY=0 | work\e16\live\accept-e18-gla.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e18-gla-1796675594 |
| e18-s152a | E10-S152 party scenario, OF_PREPULL=0 (control) | 317 | - | 93 | chain-none=52; prepull-start=0; roam-start=20; COMPANION unavailable=0; COMPANION companion=6; SPAWN ally=3 | work\e16\live\accept-e18-s152a.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e18-s152a-1796675850 |
| e18-s152b | E10-S152 party scenario, OF_PREPULL=1 (pre-pull on) | 316 | - | 92 | chain-none=51; prepull-start=9; roam-start=22; COMPANION unavailable=0; COMPANION companion=6; SPAWN ally=3 | work\e16\live\accept-e18-s152b.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e18-s152b-1796676167 |
| e18-w1 | character select (no login): world column of 5 lobby records saved with the old world 63 must read 巴哈姆特 | 86 | - | 31 | DistWorldInfo=1; chara entry slot=5 | - | listen 0 game 0 | state\original-client-runs\e18-w1-1796676484 |
| e18-w2 | login of slot 0 of the same 5-record lobby file (worldId 63 saved): HUD top-right world must read 巴哈姆特 | 76 | - | 27 | CHARA SELECT=1; chara entry slot=5 | - | listen 0 game 0 | state\original-client-runs\e18-w2-1796676570 |
| e18-v1 | speeds in 141 (49.3 m MoveTo legs): on foot, 衝刺 (client 473 via ACS 0x750 1 3), refused 2nd 衝刺 (recast), mount 1; HUD world (lobby default) | 146 | - | 105 | SPRINT client 473=1; SPRINT seq=2; TIMELINE sprint=1; TRAVEL result mount accepted=True=1; STATUS player=2 | - | listen 0 game 0 | state\original-client-runs\e18-v1-1796676646 |
