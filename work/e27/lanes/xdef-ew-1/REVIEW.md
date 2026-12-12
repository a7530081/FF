# REVIEW xdef-ew-1 (read-only review, 2026-12-13)

Verdict: integrate (after blk-npcs-ew, as HOOKS.md orders).

Checked:
- `git apply --check` passes on the current dirty tree. The patch has 81 diffs, all `new file`, all under data/original-client/quests/e28-xdef-ew-1/ (42 files plus 39 scenes). sha256 prefix d6482dfc7effd471 matches READY.md.
- Inert: nothing reads the folder (HOOKS.md step 5 says no consumer exists). No code files in the patch.
- No absolute user paths or user names in the patch (grep for drive paths and a7530081 found nothing).
- Spot-check of 12 quests (69893 69899 69905 69910 69912 69917 69919 69921 69924 69927 69930 69931) against data/story/msq/chain.json: id, name and order key match (69893 order 36710, 69912 order 36900, 69917 order 37020, 69930 order 37150). Levels 80/82/83 follow the expected rising pattern. Not checked here: the Quest sheet itself, potencies/recasts (not applicable, quest data).
- Web-informed parts: STATUS says web was not used; the INFERRED parts (followAreas, scene-zone-move, 69917 NPC link) are labelled INFERRED.
- Nothing invented: 556 open items are recorded rather than filled; kill names are left open.
- test_check.py uses plain asserts and requires each of 19 mutations to make check.py exit 1. I did not run it, as instructed.
- STATUS is honest: "never seen in the client", "Ran" lists only engineering checks.

Notes:
- Builder and make_patch are lane-local and not in the patch. The patch cannot be rebuilt from the repo alone.
- x-ew-1 covers the same ids and is superseded; do not merge both as authority.
- Without blk-npcs-ew applied first, check.py reports npcTable mismatches.
