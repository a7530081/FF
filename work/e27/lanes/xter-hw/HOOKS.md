# xter-hw HOOKS (integrator only; the patch changes no existing line and is inert until these are done)

Apply first: `git apply work/e27/lanes/blk-npcs-hw/0001-e27-blk-npcs-hw.patch` (NPC tables, dependency), then `git apply work/e27/lanes/xter-hw/0001-e27-xter-hw.patch` (19 new files; `git apply --check` passes against the working tree 2026-12-13).
Verify: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/original-client/e27_xter_hw/check.py` and `.../test_check.py` (14 mutations, `failures: 0`). check.py accepts the served index both before and after H0, and in a merged tree (the "paths not tracked at HEAD" check is skipped there; set `XTERHW_SERVED=<file>` to test against another index).

## H0 data step (global, NOT switched): refresh the served index
`py -3 tools/server/build_served_index.py` rewrites data/territories/served-index.json. I ran it in scratch (repo untouched) and diffed it against HEAD for every bg. It changes 15 entries, not only Heavensward:
- Heavensward: d2f1 398 not-baked -> field; new entries d2f2 399, d2f3 400, a2f2 402 (field), d2t1 478 (town), r2e3 428, d2e3 463, l1e3 636 (indoor). 397 401 418 419 433 unchanged.
- Not Heavensward (the same stale index): s1f6 180 field, s1h1 136 town, f1ti 179 / s1ti 177 / w1ti 178 indoor become served; r1d1 1042 and w1d4 1043 get entries but stay "not served" (instances).
After H0, with OF_E27_XTER_HW unset, the host serves these maps with the existing spawns.json source (none for these bgs: "no monsters") and no NPCs for 398-400 402 478 428 463 636 until the blk-npcs-hw files are in; the rules side stays as before for every other territory. Collision packs load lazily (Territories.cs header); memory and the geometry gate for the new packs are unmeasured (tools/server/run_geometry_gate.py optional; packs absent from geometry-gate.json are served anyway with a "geometry-gate not run" note). I found no hard-coded served-map count in tests (grep of `Maps.Count`/`FieldMaps.Count`: only relative ones, tests/Reimagined.Server.Checks/TerritoryChecks.cs:229), but I did not run the suites. Other readers of the index (build_travel_index, run_geometry_gate, build_territory_demand, ...) see the 15 changes.
Expected content of the refreshed entries for this lane: data/original-client/e27-xter-hw/served-expected.json.

## H1 travel data for the rules side and the front (data step, covers C# TravelCatalog, TravelBook and the Python front)
`python -I -B -X utf8 tools/original-client/e27_xter_hw/merge_travel_data.py` (dry run) then `... --write` (or `--out <dir>` for copies). Adds, by key, to data/original-client/travel/aetherytes.json 21 rows (70-79, shards 80-87 90-92) + 13 teleportCost inputs, to zone-lines.json 26 lines, to territories.json 13 rows, and to data/territories/travel-index.json 10 aetherytes + 8 telepo. Idempotent (second run adds nothing).
Why it is needed: `TravelCatalog.Load` (src/Reimagined.Runs/ClientTravel.cs:42-80, used by OriginalFront Program.cs:235) reads exactly those three travel files (aetherytes[] arrival/name/kind/teleportListed/aethernetGroup, teleportCost.inputsPerTerritory, zoneLines[], territories[] mount/pillion/return/aetherCurrentCompFlgSet); `TravelBook.Load` (TerritoryTravel.cs:49-86) reads travel-index.json, whose HW rows tools/server/build_travel_index.py cannot produce (no data/territories/transports file for HW bgs).
MEASURED (smoke-dotnet `travel`, the real TravelCatalog.Load, scratch dir with the merge applied): HEAD files give 68 aetherytes / 87 zone lines / 369 territories / 26 telepo and 70, 71, 75, 78, 397, 400, 478 MISSING; merged copy gives 89 / 113 / 382 / 39, aetheryte 70 伊修加爾德下層 listed group 4 arrival (-60.059, 8.113, 34.881), network(70) = 88,70,80-87, network(75) = 75,90,91,92, territory 397 mount=True set 1, 400 set 4, 26 zone lines from the new bgs, fee 418->397 = 218.
If the merge is not wanted, the front-only alternative for map ids is H1b.

## H1b front only, one line (Python, inert unless OF_E27_XTER_HW=1)
`work/original-client-run/travel_flow.py`, in `load_territory_maps`, insert BEFORE `    return {t['territory']: t['map'] for t in d['territories'] if t.get('map')}` (HEAD line 58, occurs once):
```
    d['territories'] += (json.load(open(os.path.join(HERE, '..', '..', 'data', 'original-client', 'e27-xter-hw', 'travel-territories.json'), encoding='utf-8'))['territories'] if os.environ.get('OF_E27_XTER_HW') == '1' else [])   # E27 xter-hw: Heavensward open maps (inert unless OF_E27_XTER_HW=1)
```
MEASURED in a scratch copy of work/original-client-run: switch 0 -> 359 entries, no 397/400/478; switch 1 -> 372, 397 -> 211, 400 -> 214, 478 -> 257, 140 -> 20 unchanged. Redundant after H1 `--write`.

## H2 spawns (C#, one line, inert unless OF_E27_XTER_HW=1)
`src/Reimagined.OriginalFront/Program.cs`, in the `dataset` lambda, insert BEFORE the line beginning `                : territories.FieldMaps.TryGetValue(id, out var im) && im.Kind == "instance"` (HEAD line 288; occurs once):
```
                : Environment.GetEnvironmentVariable("OF_E27_XTER_HW") == "1" && File.Exists(Path.Combine(project, "data/original-client/e27-xter-hw/spawns", $"{id}.json")) ? Path.Combine(project, "data/original-client/e27-xter-hw/spawns", $"{id}.json")   // E27 xter-hw: Heavensward fields (observation_cluster tier; inert unless OF_E27_XTER_HW=1)
```
MEASURED: a scratch copy of the OriginalFront project (own artifacts path) with this line builds, 0 warnings 0 errors. Needs H0 for 398-400 and 402 (the dataset is only consulted for served field maps). Add `OF_E27_XTER_HW` to the unset list of the suite runner. Do not copy the spawn files into data/original-client/spawns/ (that would make 397/401, already served, spawn at once with no switch).
Synthetic placement ids are 2,000,000,000 + territory*100000 + n (int32-safe; real marker/Level ids stop at about 1.2e7); the host builds ids as `m<territory>.<instance>`.

## Not hooked (decisions for the integrator)
- Flight: travel-territories.json carries CompFlgSet and the aether-current rows per zone; the unlock rule stays with c5-hw-currents (its H2). `flyingAllowed` stays null.
- Weather: nothing to hook; data/original-client/weather/weather-rates.json already holds every id.
- NPC placement files: blk-npcs-hw (data/original-client/npcs/*.json); `npcFile` in territories.json is true because of that lane.
- Warp rows into these territories (44) are in travel-index-supplement.json `warpArrivals` as a lookup; the TravelBook `warps[]` records (sources with holders) are not built (OPEN).
