# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-09T00:00:33. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e24-pkthm50 | E24 pacing THM Lv50 at 153, IC-GEAR-2 level gear + ClassJob JobMod/fDET 140, 300 s (>=5 kills), zero input | 318 | - | 14 | RULES rotation mode=1; EFFECT player=57; TEST LEVEL=1; start near=0; ENGAGE=54; STATS=16; OF_PREGRANT=1; OF_TEST_GEAR=2; QUEST LOCK=1; TIMELINE damage=69 | work\e16\live\accept-e24-pkthm50.txt (+ .json) | listen 0 game 0 | state\original-client-runs\e24-pkthm50-1796773062 |
| e24-dsas6 | E24 duty foundation: Sastasha at career Lv30 (sync 18), intro scene on, exit/shortcut EObjs, BoundByDuty 792, TEST AID autowalk bosses; clear -> coffer -> rules leave at 450 s; zero input | 497 | - | 77 | DUTY WORLD=16; DUTY TESTAID=10; DUTY result=7; DUTY EOBJ=3; DUTY SYNC=0; DIRECTOR=23; CLASSINFO=10; CONDITIONS 792=22; ZONE change=7; refuse=87; actor-downed=0; CT 819=0; UNHANDLED client=1 | - | listen 0 game 0 | state\original-client-runs\e24-dsas6-1796773381 |
| e24-dsasnointro | E24 control: as dsas6 with OF_DUTY_INTRO=0 (commence on FinishZoning, the E20 path); leave before clear at 150 s (abandon); zero input | 217 | - | 31 | DUTY WORLD=1; DUTY TESTAID=2; DUTY result=3; DUTY EOBJ=3; DUTY SYNC=0; DIRECTOR=13; CLASSINFO=6; CONDITIONS 792=2; ZONE change=7; refuse=0; actor-downed=0; CT 819=0; UNHANDLED client=1 | - | listen 0 game 0 | state\original-client-runs\e24-dsasnointro-1796773879 |
| e24-dsasexit | E24 exit prompt frames: Sastasha, TEST AID OF_DUTY_EXIT_PROMPT_S=25 plays the exit EObj Talk (yes/no shown; nobody answers); OF_DUTY_EOBJS=all for a look at every LGB EObj; zero input | 167 | - | 47 | DUTY WORLD=1; DUTY TESTAID=2; DUTY result=2; DUTY EOBJ=42; DUTY SYNC=0; DIRECTOR=12; CLASSINFO=4; CONDITIONS 792=2; ZONE change=2; refuse=0; actor-downed=0; CT 819=0; UNHANDLED client=1 | - | listen 0 game 0 | state\original-client-runs\e24-dsasexit-1796774097 |
| e24-orbs35 | E24 per-stack orbs: THM Lv35 (Fire III / Blizzard III), element statuses now default on, frames every 2 s, zero input | 167 | - | 67 | RULES rotation mode=1; EFFECT player=47; GAUGE=38; STATUS player=30; BLM=20; TEST LEVEL=1; ENGAGE=10; refuse=0; CONDITIONS 792=8 | - | listen 0 game 0 | state\original-client-runs\e24-orbs35-1796774266 |
