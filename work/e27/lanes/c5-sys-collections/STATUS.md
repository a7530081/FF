# c5-sys-collections STATUS
Codex proposal: work/codex/systems/task25-coverage.md row 3 -> solo-round2/collection (README, rules.patch, check.py). Compared with sys-shops/wire-shops (store lane) and sys-mounts.

## Decisions
1. Orchestrion roll use (Codex `Collection.use_roll`): 先留 (do NOT adopt). Reason: the store lane already owns it with real data and wire facts (data/original-client/store/unlock-items.json: 772 rolls, e.g. 36374 -> row 502, ACS 919 {502,1,36374}; ClientStore.cs StoreRules.Use/Has/Record; store_flow.py ACS_UNLOCK 919 + PlayerSetup 0x9dd). A second rule set would be wrong. Codex's extra check `Name == "管弦樂琴樂譜：" + Orchestrion.Name` would wrongly refuse 39 of 772 real rolls (MEASURED, e.g. Item 14232 "…水晶序曲" vs Orchestrion 12 "水晶序曲 ～冒險的序章～"; also 14261, 15803). Chosen version: the store lane's.
2. Duplicate-roll "no consumption" policy: 要改/OPEN for owner. Codex's README says live measurement obtained, but no evidence file exists here (not re-verified). Check StoreRules.Use duplicate branch (LogLearned 1269) in the store lane instead.
3. Sightseeing log (探索筆記, Adventure): 接 as data + pure rules only. 340 rows; level/emote/time/place from TC sheets; 21 overnight windows; Codex covers only row 2162689. Default-off, no caller.
4. Other collections (McGuffin, minions, mounts, facewear): 先留; minions/mounts/facewear are in store/mounts lanes; McGuffin mapping OPEN (Codex also says pending).

## Evidence
- MEASURED: Item sheet 49201 rows, 772 with ItemAction 2235 each AdditionalData in Orchestrion (789 rows); Adventure 340 rows, Level/Emote/PlaceName all resolve (0 missing); row 2162689 = 阿斯塔利西亞號海盜船, Level 4876859, Emote 22 張望, 1800-459, territory 129 pos (-209.079, 24.498, 194.536) radius 0.666. Read by Codex's native.py with column type/offset check against R10 schema.
- INFERRED: window ends inclusive; position gate = distance <= Level.Radius (radius meaning unverified).
- OPEN: weather condition (not in Adventure columns; host verdict passed in as weather_ok); how the client reports/triggers a sightseeing log (packet, PlayerSetup bit offset for the log, emote ActionRequest layout); client behaviour of everything.

## Ran
- Codex check.py in scratch with ROOT patched: PASS. Lane checker e27_collections_check.py: PASS (340 rows, 21 overnight, boundaries 1759/1800/2359/0/459/500, gates, switch off, 772 rolls present in store data). git apply --check: OK. No .NET, no client.

## Shortest live measurement
Owner performs emote 張望 at 阿斯塔利西亞號海盜船 at ET 18:00-04:59 and the packet capture shows the emote request and any server reply; also check whether the client shows the entry in the sightseeing log from login data. Settles packet, bit offset and radius.

## Owner decisions (conservative defaults)
Sightseeing log stays off; roll duplicate policy follows store lane (no extra consumption rule); weather gate required until a local source is found.
