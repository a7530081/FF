# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-08T22:59:42. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e24-dsas | E24 duty combat world: Sastasha (cfc 4) simulated by the rules (instance map 1036, 100 BNpcName-bound placements, party of 4 recruited); TEST AID OF_DUTY_AUTOWALK=bosses moves the party to each boss; clear -> coffer -> leave; zero input | 496 | - | 72 | DUTY WORLD=16; DUTY TESTAID=10; DUTY result=8; DIRECTOR send=12; DIRECTOR client CT=8; ZONE change=6; SPAWN=170; refuse=18; TRAVEL arrive=1; actor-downed=0 | - | listen 0 game 0 | state\original-client-runs\e24-dsas-1796769756 |
| e24-orboff50 | E24 gauge 1a THM Lv50 orbs experiment, element gauge only (OF_BLM_ELEMENT_STATUS unset), frames every 3 s, zero input | 166 | - | 45 | RULES rotation mode=1; EFFECT player=4; GAUGE=6; STATUS player=25; BLM=77; TEST LEVEL=1; ENGAGE=24 | - | listen 0 game 0 | state\original-client-runs\e24-orboff50-1796770252 |
| e24-orbon50 | E24 gauge 1b THM Lv50 orbs experiment, OF_BLM_ELEMENT_STATUS=1 (AF/UI as Status 173-178), frames every 3 s, zero input | 166 | - | 46 | RULES rotation mode=1; EFFECT player=4; GAUGE=6; STATUS player=27; BLM=79; TEST LEVEL=1; ENGAGE=24 | - | listen 0 game 0 | state\original-client-runs\e24-orbon50-1796770419 |
| e24-oathpld40 | E24 gauge 2 PLD Oath 0..100 frames: GLA Lv40 + TEST AID guildjoin 66591 (PLD promotion) attempt, frames every 3 s, zero input | 196 | - | 55 | OF_PREGRANT=2; EFFECT player=107; GAUGE=4; oath=4; TEST LEVEL=1; ENGAGE=21; AUTO=253 | - | listen 0 game 0 | state\original-client-runs\e24-oathpld40-1796770586 |
