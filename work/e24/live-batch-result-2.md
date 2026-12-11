# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T21:19:37. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e24-q1 | OF_SCENES_NEW=1 (SceneRun hook; hand-over off): 65881 accept at 雅雅凱 (1002279) through the real Talk route (TESTAID evtalk) + scene 2 alone | 136 | - | 92 | TRAVEL TESTAID travel evtalk=1; EventPlay=2; op=710=1; quest-op=0; SCENES mode=1; SceneRun on=1; SceneRun over interaction=1 | - | listen 0 game 0 | state\original-client-runs\e24-q1-1796764312 |
| e24-pkrog20 | E24 item 4 ROG live pacing Lv20 at 153 (TEST AID: injected ROG lobby record, not the guild + weapon route), level gear, 300 s, zero input | 316 | - | 14 | RULES rotation mode=1; EFFECT player=0; TEST LEVEL=0; start near=0; ENGAGE=0; STATS=6; OF_PREGRANT=0; OF_TEST_GEAR=1; QUEST LOCK=1; TIMELINE damage=0 | work\e16\live\accept-e24-pkrog20.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e24-pkrog20-1796764448 |
| e24-pkrog30 | E24 item 4 ROG live pacing Lv30 at 153 (TEST AID: injected ROG lobby record), level gear, 300 s, zero input | 6 | - | 0 | RULES rotation mode=0; EFFECT player=0; TEST LEVEL=0; start near=0; ENGAGE=0; STATS=0; OF_PREGRANT=0; OF_TEST_GEAR=0; QUEST LOCK=0; TIMELINE damage=0 | - | listen 0 game 0 | state\original-client-runs\e24-pkrog30-1796764765 |
| e24-dsas | E24 duty combat world: Sastasha (cfc 4) simulated by the rules (instance map 1036, 100 BNpcName-bound placements, party of 4 recruited); TEST AID OF_DUTY_AUTOWALK=bosses moves the party to each boss; clear -> coffer -> leave; zero input | 6 | - | 0 | DUTY WORLD=0; DUTY TESTAID=0; DUTY result=0; DIRECTOR send=0; DIRECTOR client CT=0; ZONE change=0; SPAWN=0; refuse=0; TRAVEL arrive=0; actor-downed=0 | - | listen 0 game 0 | state\original-client-runs\e24-dsas-1796764771 |
