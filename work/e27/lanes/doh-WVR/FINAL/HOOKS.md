# HOOKS doh-WVR (integrator)
1. `git apply work/e27/lanes/doh-WVR/FINAL/doh-WVR.patch` (20 new files; nothing reads the folder).
2. Registration of 65725 and 66070: merge `register.register` (playable.json-shaped, 2 entries) into data/original-client/quests/playable.json and copy `data/original-client/quests/e27-doh-WVR/scenes/{65725,66070}.json` into data/original-client/quests/scenes/. `needsTestGrant` / `prerequisitesInList` / `order` are recomputed by work/e24/quest-tools/merge_install.py (deliberately absent). 66070 lists 65725 as previous.
3. Class model (shared with adapt-crafting-gathering A1/A2): `ClassJobIds["WVR"] = 13`, `CategoryJobs["裁縫師"] = ["WVR"]`; without it AcceptBlock lets any job accept category-14 quests.
4. The 11 held quests stay out of every list until a bag-item hand-over (reads and removes the inventory item, HQ flag, quantity) exists.
Regenerate: `tools/e27-doh-WVR/build_defs.py --tc <TC install root>` (or env E27_TC); output is byte-identical to the shipped data.
