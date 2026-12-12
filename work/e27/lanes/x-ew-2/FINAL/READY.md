# READY: x-ew-2 (2026-12-12, HEAD 26eea7f6)
## Verdict
**ready-data-only.** Endwalker main story slice 2 (positions 40-78, 69932-69970): inventory plus 4 inert drafts.
## Codex version
**None.** work/codex/takeover2/x-ew-2 does not exist. Codex ew-base is a clue source only.
## Files the patch adds
FINAL/x-ew-2.patch (identical bytes to x-ew-2-e27-definitions.patch; SHA-256 e0a118ec8c8d64f5649fb91b6420870f5fdc8989c7120d6a96f61c23ae08f271) adds 10 new files, edits nothing, all under data/original-client/quests/e27-x-ew-2/: build_xew2.py, check_xew2.py, inventory.json, inventory.md, register.json, territories.md, drafts 69937, 69939, 69954, 69967. FINAL/register.json is a copy of the patched register.
## Fixes applied
No REVIEW.md existed: a review was done and written (REVIEW.md). No must-fix item; patch unchanged.
## Hooks the integrator must add
None. Switch name: none (registered/enabled/live all false; nothing reads the folder).
## Quests / duties it would make playable
0 now (quests[] empty). 39 quests, every one blocked by territory. Each still needs:
- NPC data for 16 territories (959, 961, 957, 963 and event/instance rows; the npcs folder has only 37 files, ids 128-418 and 1053);
- scene dispatch measured in the client (28 complete=false, 9 inferred-order, 2 speaker-join: 69957, 69962);
- closed capabilities: eobj-interact 35 (9 arrival-only), event-enemies 9, instance-duty 2 (69934, 69945), emote 2 (69940, 69961), quest-battle 1 (69968 QB 5046).
No quest is territory-only (onlyTerritoryBlocked is empty), so even after NPC data the best case is 0 playable until scene dispatch is measured for the 4 drafts. Nothing is client-verified.
## Checks run (scratch apply outside the repo)
- git apply --check at HEAD: OK.
- check_xew2.py with XEW2_ROOT=repo, XEW2_DIR=scratch folder: 0 failures; --selftest: 0 failures, 8 planted mistakes caught.
- Independent spot check: 10 random inventory names vs data/story quests: 10/10 equal.
- Not run: game, server, dotnet, run-suites.
## Conflicts with other lanes
- No shared quest id with x-ew-1, x-ew-3, x-dt-*. No path collision.
- c5-ew-duties FINAL register defines duty content for 69934, 69945, 69968 (this slice); complementary, kept closed here.
- c5-ew-jobs FINAL register lists 69954 under prerequisitesOutside; 69954 is a draft of this lane (inert). No duplicate definition, but the integrator should know the job quests depend on it being playable.
