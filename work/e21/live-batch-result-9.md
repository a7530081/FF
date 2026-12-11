# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T11:58:18. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e21-estore2 | E21 store persistence after relog: the estore end state logs in again; PlayerSetup unlock bits (minion 0x60b, glasses 0x2fd, links 0x363, orchestrion 0x9dd, mounts 0x2cc) patched from the saved store state | 76 | - | 26 | STORE=12; PlayerSetup=2; AC 270=0 | - | listen 0 game 0 | state\original-client-runs\e21-estore2-1796730925 |
| e21-store-web | E21 store DELTA 9 W0/W3: OF_STORE_WEB=1 starts the loopback store page (127.0.0.1:17480, per-launch token) and redirects WebURL rows; webstate/webbuy = TEST AID real HTTP requests through the same gates (no browser): buy 12066, owned 6165, owned mount 6002, three 1000 mounts then 5282 | 96 | - | 64 | STORE=47; launch-patch=0; LogMessage=14; inv-=0 | - | listen 0 game 0 | state\original-client-runs\e21-store-web-1796731002 |
