# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T11:13:13. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e21-est2 | E21 store persistence after relog: the est end state logs in again; PlayerSetup unlock bits (minion 0x60b, glasses 0x2fd, links 0x363, orchestrion 0x9dd, mounts 0x2cc) patched from the saved store state | 76 | - | 26 | STORE=8; PlayerSetup=2; AC 270=0 | - | listen 0 game 0 | state\original-client-runs\e21-est2-1796727787 |
| e21-eq4 | E21 65881 report scene 4 in a fresh session (eq3 end state, quest at seq 255): does the reward dialogue play when no earlier scene is stuck? then the injected reward return completes it | 127 | - | 87 | TRAVEL TESTAID=4; EVENTS=3; op=710=0; quest-op=0; quest-result=0; UpdateQuest=1; QuestCompleteList=4; inv-loot=0; reward=0 | - | listen 0 game 0 | state\original-client-runs\e21-eq4-1796727863 |
| e21-ecc | E21 E: guild join 65718 (questop test aid) unlocks CNJ, grant CNJ weapon 1995, equip it -> class change THM->CNJ (126 + re-zone), then back with 2055 | 146 | - | 104 | QUESTTEST=1; quest-result=1; INVTEST=2; class-change=1; class change=2; UpdateClassInfo=6; ZONE=340; GAUGE=3; inv-result=0 | - | listen 0 game 0 | state\original-client-runs\e21-ecc-1796727990 |
| e21-xthm | E19 THM Lv1 pacing, then setlevel 15/35 (gauge AF/UI stages) | 257 | - | 74 | EFFECT player=37; GAUGE=20; TEST LEVEL=2 | work\e16\live\accept-e21-xthm.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e21-xthm-1796728137 |
