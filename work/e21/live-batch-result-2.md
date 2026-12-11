# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T10:40:26. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e21-eop | E21 C: opening territory 182 (w1t1_opening) served at the inferred entry, opening 0x130003 scene 0/1 probe (EventStart type 15) | 6 | - | 0 | TRAVEL TESTAID=0; EVENTS=0; op=710=0; EventStart=0; EventPlay=0; EventFinish=0; REPLY 479=0; InitZone=0 | - | listen 0 game 0 | state\original-client-runs\e21-eop-1796725356 |
| e21-eat | E21 A1-A6 attune probes (EventAction 19 cast via ACS 522 / AC 921, cancel AC 15, ACS 509, notice 484/271, shard scene 3) + B1 aethernet VFX 112 to 131 | 141 | - | 98 | FREEFORM=8; TRAVEL=16; ZONE=369; EVENTS=3; op=710=1; LogMessage=0; aethernet FX=1 | - | listen 0 game 0 | state\original-client-runs\e21-eat-1796725362 |
| e21-eq4 | E21 65881 report scene 4 in a fresh session (eq3 end state, quest at seq 255): does the reward dialogue play when no earlier scene is stuck? then the injected reward return completes it | 126 | - | 86 | TRAVEL TESTAID=3; EVENTS=3; op=710=1; quest-op=0; quest-result=0; UpdateQuest=0; QuestCompleteList=3; inv-loot=0; reward=0 | - | listen 0 game 0 | state\original-client-runs\e21-eq4-1796725504 |
| e21-ecc | E21 E: guild join 65718 (questop test aid) unlocks CNJ, grant CNJ weapon 1995, equip it -> class change THM->CNJ (126 + re-zone), then back with 2055 | 146 | - | 102 | QUESTTEST=1; quest-result=1; INVTEST=2; class-change=1; class change=2; UpdateClassInfo=6; ZONE=340; GAUGE=3; inv-result=0 | - | listen 0 game 0 | state\original-client-runs\e21-ecc-1796725631 |
| e21-edr | E20 item 8: player KO (AC 14, SetMode 2), Revive dialog frame after 3 s, return (TESTAID = CT 200 arg 8) to the home point with 衰弱 43 | 136 | - | 95 | DEATH=7; death-return=3; weakness=1; REVIVE=3; ZONE change=3; TRAVEL=5 | - | listen 0 game 0 | state\original-client-runs\e21-edr-1796725777 |
| e21-xthm | E19 THM Lv1 pacing, then setlevel 15/35 (gauge AF/UI stages) | 257 | - | 74 | EFFECT player=57; GAUGE=8; TEST LEVEL=2 | work\e16\live\accept-e21-xthm.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e21-xthm-1796725913 |
| e21-xcnj | E19 CNJ Lv1 pacing, then setlevel 15/35 (lily stage) | 256 | - | 74 | EFFECT player=28; GAUGE=4; TEST LEVEL=2 | work\e16\live\accept-e21-xcnj.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e21-xcnj-1796726170 |
