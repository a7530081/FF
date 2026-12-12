# blk-npcs-sb READY

**Verdict: ready-data-only.** NPC tables, zone lines and aetherytes exist for all 50 unserved territories of the x-sb-1..4 lanes. Nothing was run in the client.
Patch: `blk-npcs-sb.patch`, sha256 eef1c932c6adc0e8a9812cb63c331bfd5948de58fdc0facb95f6ea6f6a8e8a31 (56 new files, against HEAD 9e230bfa, LF only). Check: `tools/original-client/npcs_sb/check_blk_npcs_sb.py --root <tree> [--selftest]` (0 errors; 10/10 planted mistakes caught). Version: ours; no `blk-npcs-sb` folder in work/codex/takeover2.

## What it unblocks
`NpcTable.load` accepts every file (checked through event_flow.NpcTable). This removes the "territory has no `npcs/<T>.json`" blocker of x-sb-1 (40 quests), x-sb-2, x-sb-3 (41) and x-sb-4 (40) for the placement part. Quests are still blocked by scene dispatch, Lv>50 gate, capabilities (hand-over, kill, EObj, duty, quest battle) and the zone itself (terrain/collision conversion of g3*/e3* is not in the cache).

## Integrator hooks
1. Apply the patch (new files only). `data/territories/served-index.json` is built by `tools/server/build_served_index.py` from the conversion cache; it will not list these zones until their scenes are converted.
2. Zone lines and aetherytes are separate files (`travel/zone-lines-sb.json`, `aetherytes-sb.json`); merge into `zone-lines.json` / `aetherytes.json` (append the `zoneLines` / `aetherytes` arrays, add counts) or load both in `build_travel_data` consumers. `data/original-client/travel/territories.json` has no row for any of these territories (the 369 rows are the existing ones; not touched).
3. Overlap with sibling lanes (same file path, different content, apply only one): blk-npcs-hw -> 399; blk-npcs-shb -> 612, 621; blk-npcs-ew -> 621, 635, 737. Decide per file; this lane's build is bg-derived with the owner/level rule above.
4. Known data defect in existing files: `layerSets` there equals the instance count (see STATUS); fix `tools/scene_bridge/Program.cs:158` before any consumer interprets layerSets.

## Still needed
Live check that a loaded SB zone shows the NPCs; scene/terrain conversion for g3f1/g3f2/g3f3/g3t1/e3f1/e3f2/e3f3/e3t1 etc.; planevent of g3e3 (684) and e3e9 (769) is not in the index (46-byte stubs).
