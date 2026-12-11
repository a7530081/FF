# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T11:49:58. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e21-ecc | E21 E: guild join 65718 (questop test aid) unlocks CNJ, grant CNJ weapon 1995, equip it -> class change THM->CNJ (126 + re-zone), then back with 2055 | 148 | - | 102 | QUESTTEST=1; quest-result=1; INVTEST=2; class-change=1; class change=2; UpdateClassInfo=6; ZONE=346; GAUGE=3; inv-result=0 | - | listen 0 game 0 | state\original-client-runs\e21-ecc-1796730302 |
| e21-emact | E21 mount actions zero-input: starter chocobo 1, store mount 4 古卜 (action 2437 噴嚏, then a recast refusal), multi-seat 233 (8 seats), quest mount 6 魔導裝甲 (2434/2435); mountact = TEST AID decoded 473 type 1 (request INFERRED), reply Effect anim = action id | 148 | - | 102 | MOUNTACT=10; TRAVEL result mount=8; TRAVEL result dismount=6; MOUNTS=29; BGM=0 | - | listen 0 game 0 | state\original-client-runs\e21-emact-1796730450 |
