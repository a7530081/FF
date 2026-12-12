# READY xdef-hw-2

Verdict: READY as data-only. All 35 quests of slice 2 are defined (steps, NPC placements, scenes per step, items, EObjs, kills, duties by id, tokens, level, prerequisites); the gaps are named exactly in STATUS.md OPEN.
Switch: none. No code reads these files; nothing becomes offerable (see HOOKS.md 5).
Unblocks: the Heavensward 3.0 slice-2 quest definitions for integration into definitions/playable once the front serves eobj-interact, event-enemies, instance-duty and quest-battle; replaces lane x-hw-2's empty-placement inventory for this slice.
Dependencies: lane blk-npcs-hw patch (sha256 b45b64bb...) for territories 398 400 401 419 428 433 462; apply it first.
Conflicts: none with x-hw-1 / x-hw-3 (disjoint ids; 67150 and 67182 belong to them); 68498 is Expansion 2 (not Heavensward), belongs to x-sb. Folder e28-xdef-hw-2 is new. One difference from x-hw-2: no enter-area token (area steps use eobj-interact per e25d).
Patch: 0001-e28-xdef-hw-2.patch, sha256 9c50b3f198af57884a66466c822e5803543bd96965fe5b7d1b324b536ccc5980, `git apply --check` OK.
