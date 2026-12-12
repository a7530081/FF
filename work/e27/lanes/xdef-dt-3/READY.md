# xdef-dt-3 READY (2026-12-13)

Verdict: ready-data-only (inert). 41 quest definitions (70480 .. 70909, 7.0 tail + all of 7.1/7.2/7.3) as 85 NEW files; `0001-e28-xdef-dt-3.patch` (`git apply --check` OK at HEAD f9c044d8). Never seen in the client.
Switch: none; `registered=false enabled=false live=false`; merge = the two `git apply` lines in HOOKS.md (blk-npcs-dt first), then check.py (0 problems) and test_check.py (0 failures).
Honest status: 8 of 41 definition-complete (70480 70482 70484 70780 70784 70838 70839 70841); 33 list exact open data (142 scene pins, 33 EObj placements, 5 kill names, 5 todo triggers, QB 5081 row, 1 NPC without Level row). 19 quests need eobj-interact, 5 instance-duty, 4 event-enemies, 1 quest-battle, 1 emote, none of which is served yet.
Unblocks: exact placements/steps/scenes/items per quest for the integrator, replacing x-dt-3's inventory and 12 drafts. Does not make any quest playable by itself.
Conflicts: requires blk-npcs-dt (checker fails without it unless --npcs overlay is given); supersedes e27-x-dt-3 (do not load both); disjoint from xdef-dt-1/2 folders.
