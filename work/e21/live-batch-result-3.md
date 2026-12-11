# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T10:58:30. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e21-est | E21 store lane zero-input: crystals 36656 granted (TEST AID), store balance/buy (chat test aid), item use -> unlock ACS 271/945/919/41/903 + log rows on screen, minion CT 102 -> AC 270, facewear CT 455 -> AC 944, store open away from a bed (M2, option-B patch M1), then a zone change (minion re-send) | 166 | - | 120 | STORE=61; ITEM TESTAID=6; item-result=6; inv-loot=0; LogMessage=16; ACS=11; launch-patch=0; AC 270=0; FinishZoning=6 | - | listen 0 game 0 | state\original-client-runs\e21-est-1796726815 |
| e21-ecc | E21 E: guild join 65718 (questop test aid) unlocks CNJ, grant CNJ weapon 1995, equip it -> class change THM->CNJ (126 + re-zone), then back with 2055 | 146 | - | 104 | QUESTTEST=1; quest-result=1; INVTEST=2; class-change=1; class change=2; UpdateClassInfo=6; ZONE=343; GAUGE=3; inv-result=0 | - | listen 0 game 0 | state\original-client-runs\e21-ecc-1796726981 |
| e21-est | E20 item 3: Sprint 50 / food 48 / gauge kept across a zone change (FinishZoning status resend), status-off gate | 126 | - | 49 | STATUS=16; ZONE change=6; FinishZoning=7; TRAVEL=10 | - | listen 0 game 0 | state\original-client-runs\e21-est-1796727128 |
| e21-xthm | E19 THM Lv1 pacing, then setlevel 15/35 (gauge AF/UI stages) | 257 | - | 74 | EFFECT player=33; GAUGE=22; TEST LEVEL=2 | work\e16\live\accept-e21-xthm.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e21-xthm-1796727254 |
