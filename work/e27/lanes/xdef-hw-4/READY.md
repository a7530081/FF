# xdef-hw-4 READY (2026-12-13)

## Verdict
ready-data-only. 71 NEW files (34 definitions, 34 scene maps, register.json, check.py, test_check.py), 0001-e28-xdef-hw-4.patch, `git apply --check` OK at the working tree (dir absent at HEAD). Inert until an integrator wires it; no switch, no code hook. Never seen in the client.

## What it unblocks
- A definition for every one of the 34 stations 105-138 (67769-67895) with the exact open datum per quest (456 items: scene-pin-open 320, scene-none 73, scene-unused 35, territory-not-served 20, quest-battle-data 3, npc-not-placed 3, hook-order-violation 2). Only 2 have no open datum (67778, 67891). 67886 is not complete: its completing steps seq 1/2 are order-dp here (order-exact in x-hw-4).
- Capability tokens per quest for the integrator's gating (eobj-interact, event-enemies, event-npc, quest-battle, instance-duty, scene-zone-move, hand-over, cutscene, equip-objective).
- 15 territory ids that need served-index entries to run this slice; duty/QB ids and file status.

## Conflicts with other lanes
- x-hw-4: 67886/67891 exist in both lanes (dir e27-x-hw-4 vs e28-xdef-hw-4); use one source per quest as a playable entry, neither supersedes the other. 3 chatter scene heads of 67886 differ; x-hw-4's are recorded as `alternativeHeadScene` and look more likely (hook order).
- Requires blk-npcs-hw merged first (npcTable verdicts). No overlap with xdef-hw-1/2/3 ids.
- c5-hw-duties: duty files referenced by path in the lane patch, not copied; CFC 60 credit key issue is theirs.

## Shortest live measurement
Merge blk-npcs-hw, enable 67891 (complete, no capability needed) for a character that finished 67890, and play its report step at 阿莉塞 to see the reward scene.
