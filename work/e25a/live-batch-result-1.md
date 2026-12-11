# E16 live batch result

Started from work\e16\live-batch.ps1 at 2026-12-09T03:42:52. Every line below is a TESTAID-driven or no-input run, not acceptance play.

Abort: none  |  non-loopback connections (conn-watch since batch start): 0  |  listeners left at end: 0

| run | purpose | s | DirectX/watchdog | frames | evidence counts | accept_run | left | state |
|---|---|---|---|---|---|---|---|---|
| e25-mob153 | E25 field monster skills: THM Lv35 in 153 near monsters, auto on; MOBSKILL cast/resolve/status logs, ActorCast with TC action ids and omens (frames every 2 s); zero input | 197 | - | 79 | MOBSKILL=24; MOBCAST=11; ENGAGE=62; actor-downed=0; refuse=2; incapacitated=0; silenced=0 | - | listen 0 game 0 | state\original-client-runs\e25-mob153-1796786805 |
| e25-dsas25 | E25 Sastasha with monster skills (351/556/9/1000/555/835), Madison #1 retreat at 50 %, clear -> exit shown (AC 106) -> TEST AID setpos onto 退出點 -> proximity Talk -> yes/no frame -> TEST AID gimmickreturn 0 -> leave to the pre-duty position; zero input | 477 | - | 143 | MOBSKILL=0; MOBCAST=0; DUTY WORLD=12; DUTY TESTAID=8; DUTY result=7; DUTY EOBJ=8; DIRECTOR=22; CONDITIONS 792=11; ZONE change=6; TRAVEL arrive=1; actor-downed=0; CT 819=0; UNHANDLED client=1 | - | listen 0 game 0 | state\original-client-runs\e25-dsas25-1796787002 |
| e25-dsasall | E25 EObj freeze test: OF_DUTY_EOBJS=all with the separate object index pool 39..8 and PopType 1 filter (E24 froze on the loading screen with actor indices); zero input | 146 | - | 40 | DUTY EOBJ=41; DIRECTOR=19; ZONE change=2; FinishZoning=8; TRAVEL arrive=0 | - | listen 0 game 0 | state\original-client-runs\e25-dsasall-1796787479 |
| e25-dsasname | E25 duty-name experiment: InitZone extra flag 0x20 (OF_DUTY_INITZONE_EXTRA) -> does 「「」任務開始。」 show the name; zero input | 146 | - | 57 | DUTY InitZone=1; DIRECTOR=16; ZONE change=2; LogMessage=0; TRAVEL arrive=0 | - | listen 0 game 0 | state\original-client-runs\e25-dsasname-1796787626 |
