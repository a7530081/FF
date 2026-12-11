# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T11:28:41. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e21-store-page | E21 store DELTA 8 P0/P2: OF_STORE_PAGE=1 injects the 商城 sheet pages (cave 0x1fcdec0, hook 0x1f561bf); the chat route (test aid storepage) sends EventStart/EventPlay of InclusionShop handler 0x3A000C 3801100 with the player as target: does the client open it or drop it (unregistered handler, MS 0xb726b0)? | 87 | - | 56 | STORE=19; EventStart=4; EventPlay=4; op=710=2; op=711=0; launch-patch=0; store-page=3; EVENT=13 | - | listen 0 game 0 | state\original-client-runs\e21-store-page-1796729088 |
| e21-ecc | E21 E: guild join 65718 (questop test aid) unlocks CNJ, grant CNJ weapon 1995, equip it -> class change THM->CNJ (126 + re-zone), then back with 2055 | 147 | - | 103 | QUESTTEST=1; quest-result=1; INVTEST=2; class-change=1; class change=2; UpdateClassInfo=6; ZONE=346; GAUGE=3; inv-result=0 | - | listen 0 game 0 | state\original-client-runs\e21-ecc-1796729174 |
