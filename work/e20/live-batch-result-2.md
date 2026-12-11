# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T08:56:38. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e20-ebb | E20 item 4: shop window opened with a buy-back line (TESTAID bbfake: 221-param EventPlay, 255-capacity family) at 扎吉爾斯維爾德 0x40047 | 116 | - | 82 | SHOP TESTAID=1; TRAVEL TESTAID travel evtalk=1; EventPlay=2; op=710=1; op=486=0; shop=2 | - | listen 0 game 0 | state\original-client-runs\e20-ebb-1796718980 |
| e20-xthm | E19 THM Lv1 pacing, then setlevel 15/35 (gauge AF/UI stages) | 256 | - | 74 | EFFECT player=76; GAUGE=18; TEST LEVEL=2 | work\e16\live\accept-e20-xthm.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e20-xthm-1796719096 |
| e20-xcnj | E19 CNJ Lv1 pacing, then setlevel 15/35 (lily stage) | 256 | - | 74 | EFFECT player=48; GAUGE=4; TEST LEVEL=2 | work\e16\live\accept-e20-xcnj.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e20-xcnj-1796719353 |
| e20-xmrd | E19 MRD Lv1 pacing, then setlevel 35 (beast gauge stage) | 226 | - | 65 | EFFECT player=122; GAUGE=4; TEST LEVEL=1 | work\e16\live\accept-e20-xmrd.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e20-xmrd-1796719609 |
| e20-xarc | E19 ARC Lv1 pacing, then setlevel 35 (repertoire stage) | 226 | - | 65 | EFFECT player=131; GAUGE=4; TEST LEVEL=1 | work\e16\live\accept-e20-xarc.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e20-xarc-1796719836 |
| e20-q1 | OF_SCENES_NEW=1 (SceneRun hook; hand-over off): 65881 accept at 雅雅凱 (1002279) through the real Talk route (TESTAID evtalk) + scene 2 alone | 136 | - | 97 | TRAVEL TESTAID travel evtalk=1; EventPlay=3; op=710=2; quest-op=0; SCENES mode=1; SceneRun on=1; SceneRun over interaction=1 | - | listen 0 game 0 | state\original-client-runs\e20-q1-1796720062 |
