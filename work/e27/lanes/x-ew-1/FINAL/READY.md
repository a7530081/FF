# READY: x-ew-1 (2026-12-12, HEAD 26eea7f6)
## Verdict
**ready-data-only.** Endwalker main story slice 1 (positions 1-39, 69893-69931): inventory plus 6 inert drafts.
## Codex version
**None.** work/codex/takeover2/x-ew-1 does not exist. Codex ew-base is a clue source only; not merged.
## Files the patch adds
FINAL/x-ew-1.patch (identical bytes to x-ew-1.patch; SHA-256 653afaa20fcb36110bcc8ecc8ff1384c612a4727b21c09d9c457b88efde1a903) adds 12 new files, edits nothing, all under data/original-client/quests/e27-x-ew-1/: build_xew1.py, check_xew1.py, inventory.json, inventory.md, register.json, territories.md, drafts 69903, 69911, 69912, 69914, 69915, 69918. make_patch.py stays in the lane folder only. FINAL/register.json is a copy of the patched register.
## Fixes applied
No REVIEW.md existed: a review was done and written (REVIEW.md). It found no must-fix item, so the patch is unchanged.
## Hooks the integrator must add
None. Switch name: none (register.json registered/enabled/live all false; nothing reads the folder).
## Quests / duties it would make playable
0 now (register quests[] is empty). 39 quests: 6 drafts, all with the territory blocker. Each still needs:
- NPC data for 16 territories (957, 962, 963, 987, 956, 958, 621 and instance rows; none under data/original-client/npcs; the NPC-placement generator was not identified by the lane);
- scene dispatch measured in the client (21 complete=false, 13 inferred-order);
- 19 quests use script kinds beyond those already served by playable quests (list in inventory.json scriptKindsBeyondServed);
- closed capabilities: eobj-interact 33 (15 are arrival-only), event-enemies 7 (BNpcName binding open: 69898, 69900, 69907, 69909, 69921, 69924, 69929), instance-duty 2, quest-battle 2, emote 1 (69904).
Territory-only candidates: 69912, 69915 (scene maps complete/speaker-join). Best case after territory data: 2 playable, nothing is client-verified.
## Checks run (scratch apply outside the repo)
- git apply --check at HEAD: OK.
- check_xew1.py with XEW1_ROOT=repo, XEW1_DIR=scratch folder: 0 failures; --selftest: 0 failures, 14 planted mistakes caught.
- Independent spot check: 10 random inventory names vs data/story quests: 10/10 equal.
- Not run: game, server, dotnet, run-suites.
## Conflicts with other lanes
- No shared quest id with x-ew-2, x-ew-3 or x-dt-*. No path collision.
- c5-ew-duties FINAL register defines duty content for 69913, 69919, 69930, 69931 (quests in this slice); complementary, this lane keeps them closed (instance-duty / quest-battle) until the capability is opened.
