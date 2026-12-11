# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-07T22:36:25. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e19-thm | E19 smoke: existing career login + auto-fight in 141 (no test aid) | 197 | - | 55 | CAST player=0; EFFECT player=6; CT3 =0; CT104=0; CT105=0; CT306=1; CT500=0; ITEM =0; GAUGE=6 | work\e16\live\accept-e19-thm.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e19-thm-1796682529 |
| e19-gla | new GLA character in 140 (TEST AID OF_TEST_TERRITORY), auto-fight (melee stand-off 2.0 m / reach 2.6 m) | 258 | - | 74 | RANGE player job=1; CAST player=0; EFFECT player=100; melee=101; TEST AID OF_TEST_TERRITORY=0 | work\e16\live\accept-e19-gla.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e19-gla-1796682727 |
