# xdef-hw-1 READY (2026-12-13)

## Verdict
ready-data-only. 35 full definitions (all of 67116 .. 67150, chain positions 1-35) plus 35 pipeline scene maps, register.json, a checker and tests, as 73 NEW files (`0001-e28-xdef-hw-1.patch`, git apply --check OK at the working tree, absent at HEAD). Inert until merged: no code hook, no switch. Never seen in the client.

## Switch
None. OF_SCENES_NEW=1 is the existing switch that makes the front read scenes/<id>.json; nothing here is wired to it.

## What it unblocks
- Every quest of the slice has an exact definition: steps, issuer/receiver and step NPCs bound to Level rows and NPC tables (blk-npcs-hw applied), event objects, kill targets, QuestBattle ids, cutscenes, rewards, emote, capability tokens, journal text, scene pins with confidence. 16 of 35 have definition.open == [] (67116 67117 67118 67119 67121 67122 67125 67126 67127 67129 67132 67136 67138 67144 67145 67149); the other 19 carry exact missing data (61 items: 30 scene pins, 18 kill names, 13 event-object placements). "Complete" means no missing datum in the definition, not playable.
- Scene pins (471 interactions, pipeline confidence): structure 71, join 200, order-exact 56, order-dp 144; 26 order-dp ones carry an extra isAcceptPin (IsAcceptEvent exact pairing, no speaker contradiction). confidence is unchanged in the scene maps, so the front's gate does not treat them as pins; the integrator decides whether to honour e28IsAcceptPin.
- 5 kill targets are bound to a BNpcName row from the quest TODO text macro (67120 冰柱元精, 67121 深瞳, 67144 多毛犛牛, 67148/67150 清水南加); for 67121 and 67144 the Quest-sheet listener ConditionValue equals the macro id. The macro decoder is a new local source for other slices' kill steps.

## Conflicts with other lanes
- x-hw-1: supersedes its 67136 entry + scene map (do not merge both). This lane's 67136 has 0 open items; x-hw-1's hand-built map is not compared line by line.
- blk-npcs-hw: must be merged FIRST (checker compares npcTable claims to the tables).
- x-hw-2: also lists 67150 first; this lane owns 67150 (position 35). 67181 is NOT in this slice (position 70, slice 2). 68498 is a Stormblood quest.
- c5-hw-duties / blk-qb-enemies: no overlap; QuestBattle ids 104 105 106 108 111 are referenced by id only (blk-qb-enemies covers QB 2-101).

## Not playable yet (play gates, per quest in playGates)
Closed capabilities (quests): eobj-interact 7, event-enemies 10, quest-battle 5, emote 1. Territories not served: [398, 455, 456, 457, 460, 479]. See STATUS.md.
