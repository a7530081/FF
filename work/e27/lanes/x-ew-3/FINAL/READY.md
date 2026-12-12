# READY: x-ew-3 (2026-12-12, HEAD 26eea7f6)
## Verdict
**ready-data-only.** Endwalker main story slice 3 (positions 79-117, 69971-70070): inventory, 8 inert drafts, 1 entry in quests[] (70062).
## Codex version
**None.** work/codex/takeover2/x-ew-3 does not exist. Codex ew-base is a clue source only.
## Files the patch adds
FINAL/x-ew-3.patch (identical bytes to 0001-e27-x-ew-3.patch; SHA-256 69bdd9ae7280050c5c02e6aab5004b2f7b91776f77c1ae50e0795d4eb4da755f) adds 11 new files, edits nothing: under data/original-client/quests/e27-x-ew-3/ inventory.json, register.json and drafts 69977, 69987, 69994, 69997, 70062, 70064, 70066, 70067; plus tools/original-client/quests/e27_x_ew_3/check.py. FINAL/register.json is a copy. build_xew3.py and make_patch.py stay in the lane folder.
## Fixes applied
The existing REVIEW.md found no blocker. Its caveat is kept in this verdict: 70062 is in quests[] on scene-map basis "structure" only, and its draft says scene dispatch is undetermined, so it is unverified and not to be treated as registered/playable. EObj issuer/receiver names are checked by id range only. Patch unchanged.
## Hooks the integrator must add
None. Switch name: none (registered/enabled/live false; no quest is in playable.json).
## Quests / duties it would make playable
0 now. Candidate: 70062 嶄新的冒險 (talk + cutscene, territories 156 and 351 have NPC data, scene map complete/structure). It requires 70000 (needs the 終結之戰 duty and QB 5047) and external prerequisite 69602, so it is unreachable in play until those exist; a trial needs a test grant of 70000. The other 38 are OPEN: territories without NPC data (25 territory rows), scene dispatch (26 complete=false, 6 inferred-order), closed capabilities. Territory-only quests: 69987 (962), 70064 (956, 957, 962). Nothing is client-verified.
## Checks run (scratch apply outside the repo)
- git apply --check at HEAD: OK.
- Patch applied in a scratch dir and tools/original-client/quests/e27_x_ew_3/check.py run with XEW3_ROOT=repo, XEW3_DIR=scratch folder: 0 failures; --selftest: 0 failures, 8 planted mistakes caught.
- Independent spot check: 10 random inventory names vs data/story quests: 10/10 equal.
- Not run: game, server, dotnet, run-suites.
## Conflicts with other lanes
- No shared quest id with x-ew-1, x-ew-2, x-dt-*. Paths are unique (e27-x-ew-3 and e27_x_ew_3).
- c5-ew-duties FINAL register defines duty content for 69973, 69975, 69985, 70000, 70065 (this slice), including the 終結之戰 duty that 70062 depends on; complementary, kept closed here.
