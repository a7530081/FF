# blk-npcs-shb READY

**Verdict: READY (data), with one integration decision and 8 OPEN territories.** Engineering data only; nothing was seen in the client.

## Apply
- `blk-npcs-shb.patch` (37 new files, sha256 2c1a5336...c82c84) or, if `blk-npcs-ew` is applied, `blk-npcs-shb-no-overlap.patch` (30 files, sha256 89214a26...2af0). Both pass `git apply --check` at the current tree; apply only ONE of the two NPC-file sources for 621, 813, 815, 817, 819, 820, 844.
- Overlap with `blk-npcs-ew` (checked by `check_npcs_shb.py`): its versions of those 7 files are supersets of these by (ENpcBase, instanceId) (e.g. 813: 331 vs 322 entries; it also promotes level-only NPCs and adds `PUB_` layer-pattern actors, which this lane did not). Recommendation: take blk-npcs-ew for the 7, this lane's no-overlap patch for the rest. Travel supplements have different file names (`-shb` vs `-ew`) but overlapping records for 813-820 (same aetheryteId / exitInstanceId): a consumer that merges both must dedupe by those keys.
- `work/lane-world-data/out/npcs/819.json` (level-only, 3 NPCs, pending in its MERGE.md) collides in intent with 819.json here: this 819 is a superset by ENpcBase id (checked); do not apply both.
- `overlap-hw/` (399, 402, 419, 463) is NOT in the patch; those belong to `blk-npcs-hw`.

## What it unblocks
- The x-shb "territory has NPC data" blocker for 813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 836, 837, 838, 842, 844, 846, 847, 859, 863, 877, 880, 881, 884, 893, 898, 914, 916, 918, 922, 931, 933, 938 and the SB territories 612, 621. `event-npc` becomes decidable for these (placement present or absent).
- Aetheryte arrival positions and field/town zone lines (travel supplements) for the First/Norvrandt fields and towns.

## What it does not unblock
- OPEN, no file: 845, 860, 861, 862, 864, 932, 954, 977 (no Level row for the TerritoryType; instance actors of the parent bg are layer-set gated and layer sets are not interpreted).
- 68841 (QB 861), 69142 (862), 69167 (863 has EObjs only, 0 NPCs), 69155 (860) still lack their instance actors.
- `served-index.json` rows, spawn behaviour, scene dispatch and every client behaviour stay OPEN; a data file existing is not a served territory. Instance/dungeon files carry EObjs only.
