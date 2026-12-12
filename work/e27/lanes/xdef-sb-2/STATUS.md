# xdef-sb-2 STATUS (2026-12-13)
Slice: 紅蓮 chain positions 42-82 (68217 .. 68051), 41 quests, sizes [41,41,41,39]/162 (same boundaries as x-sb-2). Engineering data only; nothing played, no server/client run.
Method (MEASURED): builder = adaptation of xdef-sb-1's builder (side-north pipeline: Quest sheet, decoded Lua scene runs, QuestListenerParams, ENpcResident/BNpcName/Level sheets) run read-only; NPC placements from blk-npcs-sb patch applied in scratch (npcs 613/614/622/681 etc.).
Output: 41 definition files <id>.json (steps, NPC placements with Level row/instance/policy, eobj, kills, items, instances, capability tokens, level, prerequisites), scenes/<id>.json, register.json, check.py, test_check.py (85 files).
Results: definitionComplete 8 (68217 68019 68020 68023 68027 68028 68166 68037), open items 393 = scene-pin-open 372 (order-dp only alignment: listener-to-scene pin is candidate, not structural), kill-name-open 18 (BNpcBase kill target without BNpcName binding), kill-target-open 1 (68018), quest-battle-data 2 (68034 QB 163; 68051 QB 5008 has no QuestBattle sheet row).
Per-quest exact missing datum: each definition's definition.open[] lists datum text + sequence/actor/candidateScenes.
Territories: 292 614 622 613 674 681 685 688 1143: still no served-index entry (zone conversion g3/e3 not in cache = OPEN, outside this lane); NPC tables exist for 613 614 622 681 only meaningfully (292/674/685/688/1143 have 0 NPCs, eobjs only).
Known problems: 67150/67181 are Heavensward, not in this slice; 68498 is chain position 123 (slice 3), not here; 68217/68215/68489 are the join for 68017 (prevJoin all). Not run: check_enemy_names.py, dotnet, client.
Ran: builder (9 s), make_patch, git apply --check (OK), apply to empty dir + check.py (rc 0) + test_check.py (rc 0).
