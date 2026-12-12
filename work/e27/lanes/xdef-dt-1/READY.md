# xdef-dt-1 READY (2026-12-13)

## Verdict
ready-data-only. 42 full definitions (all of 70396 .. 70437, chain positions 1-42 of the 125-quest 黃金遺產 chain, 7.0 Lv 90-94) plus 42 pipeline scene maps, register.json, checker and tests as 87 NEW files (`0001-e28-xdef-dt-1.patch`, `git apply --check` and `--whitespace=error` OK at the working tree, 0 deletions). Inert until merged: no code hook, no switch. Never seen in the client.

## Switch
None (`OF_SCENES_NEW=1` is the existing switch for the front to read `scenes/<id>.json`; nothing here is wired to it).

## What it unblocks
- Every quest of the slice has an exact definition: steps, issuer/receiver and step NPCs bound to Level rows and blk-npcs-dt tables, event objects, kill targets (BNpcBase + Level rows), InstanceContent 94 / 92 / 20093 and QuestBattle 5068 by id, cutscenes, rewards, capability tokens, journal text, scene pins with confidence.
- 11 of 42 have `definition.open == []`; the other 31 carry exact missing data (153 items: scene-pin-open 123, eobj-not-placed 13, kill-name-open 10, todo-trigger-open 6, quest-battle-row-missing 1).
- The 10 x-dt-1 drafts are superseded; the x-dt-1 blocker "territory without NPC data" is gone once blk-npcs-dt is merged.

## Slice problems asked about
67150, 67181 (Heavensward) and 68498 (Stormblood) are not in this slice (checker asserts it). Joins: 70414 <- 70406 + 70413. Next slice starts 70438.

## Conflicts with other lanes
- blk-npcs-dt must be merged FIRST (checker compares npcTable claims to the tables; its 962/987 supersede work/lane-world-data level-only files).
- Different folder from x-dt-1 (e27-x-dt-1); xdef-dt-2 / xdef-dt-3 use their own e28 folders.
- Builder/checker are derived from xdef-shb-1 (derive.py); the EObj-placement fix (Level row with Object == EObj base) is not in the sibling lanes and would reduce their eobj-not-placed counts too.

## Not playable yet (play gates per quest in `playGates`)
Closed capabilities: eobj-interact 20 quests, event-enemies 5, instance-duty 3, emote 2, quest-battle 1. All 11 territories are absent from served-index. Order-dp scene pins (328) are candidates only and need live scene-dispatch measurement. See STATUS.md.
