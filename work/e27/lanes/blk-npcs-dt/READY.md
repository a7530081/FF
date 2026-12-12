# blk-npcs-dt READY (2026-12-12)

Verdict: READY to merge as additive data (36 new NPC files, 2 travel supplements, 32 source files); `git apply --check work/e27/lanes/blk-npcs-dt/blk-npcs-dt.patch` OK; checker 0 failures + selftest 5/5.
Engineering data only: nothing spawned or seen in the client.

Unblocks: the "territory without NPC data in data/original-client/npcs" blocker of x-dt-1/2/3 for 36 of their 43 territories (condition (a) of the x-dt-1 registration rule); every one of the 830 quest NPC
placements named by the three x-dt inventories is present at its Level row. Quests still blocked after merge: those that also need an unserved capability (eobj-interact, event-enemies, emote, QB, duties) or
a scene dispatch, and any step in the 7 withheld ids (1210-1213, 1221, 1244, 1312: no Level attribution).

Merge notes for the integrator:
1. Apply the patch at the repo root (new files only). Run `python -I -B -X utf8 work/e27/lanes/blk-npcs-dt/check_blk_npcs_dt.py` (about 20 s; re-runs the three x-dt build scripts into a temp dir).
2. work/lane-world-data/out already holds level-only 962.json and 1185.json (MERGE.md step 1): these files SUPERSEDE them (full layout + appearance); do not merge both.
3. travel supplements are separate files (zone-lines-dt.json, aetherytes-dt.json); consumers of zone-lines.json/aetherytes.json must be taught to read them or they must be concatenated at merge (same entry shape, disjoint bgs).
4. Remaining open items are listed in STATUS.md (collision/scene packs for the server, served-index, QB copy placements, questUses).
