# Lane xter-sb STATUS (2026-12-13, HEAD 5ed553d0 at check time)

Territories of 紅蓮 4.0-4.56: serving data as NEW files. Engineering data only; nothing was started, no game, no server, no listener, no .NET, no git write, nothing scanned or extracted (completed nj4h96 index + TC sheets + world evidence pack only). Scratch: `<scratchpad>/xtersb-7f3a` (outside the repo; the shared scratchpad is used by other lanes, a first scratch folder was overwritten by one of them).

Scope set (47, MEASURED): the 50 territories of blk-npcs-sb minus 144 292 399 (ARR/HW bgs): fields 612 613 614 620 621 622, towns 628 635 759, indoor/event rows, instances and quest-battle copies. All 47 have ExVersion 2 (TerritoryType Column22). The travel-flag rows cover all 170 ExVersion-2 rows (including EX2 instances, Eureka Anemos 732 etc.).

## Files (patch `xter-sb.patch`, 22 new files, sha256 in READY.md)
| file | content | evidence |
|---|---|---|
| `data/original-client/travel/territories-sb.json` | 170 travel-flag rows, same schema as travel/territories.json | MEASURED: row function reproduces all 369 committed rows (`--arr-test`: 0 differ); mount bit + comp-flag set column 25 from TerritoryType; flyingAllowed/divingAllowed stay null (no sheet column: same UNKNOWN as ARR) |
| `data/original-client/territories-supplement-sb.json` | 47 entries (placeName, map, aetheryteRow, intendedUse, exVersion, music, weather, contentFinderCondition, fixedTime, served, popPoints, exits, entry) | built by `work/lane-world-data/tools/build_territories.py::build` (same function as the 2.0 entries) with markers from the raw plan LGBs and exits from blk-npcs-sb zone-lines-sb; `served.servedKind` null + reason "no baked pack"; `expectedKindWhenBaked` per row |
| `data/territories/served-expected-sb.json` | per bg: canonical id, siblings, expected kind once baked | build_served_index.py rule re-implemented; fields 612 613 614 620 621 622, towns 628 635 759 (checked) |
| `data/territories/travel-index-sb.json` | 16 aetherytes in TravelBook shape (pops from the 4 Level slots, marker from the LGB crystal), `telepo` for the territories with a TerritoryTypeTelepo row, `aethernet` groups 7 (Kugane 628 + shards 613 628), 8 (Rhalgr's Reach 635 + shards 612 620), 9 (Doma Enclave 759 + shard 614) | from aetherytes-sb.json (blk-npcs-sb) and TerritoryTypeTelepo; every group has exactly one teleport-listed member (checked) |
| `data/original-client/travel/inbound-sb.json` | 50 Warp-sheet rows with destination in the set, each with arrival position/facing resolved | 50 of 50 from raw PopRange (client-layout) or Level row; 0 gaps; MEASURED: existing zone-lines.json has 0 lines into SB; 1 row (131253) has a holder |
| `data/original-client/travel/flight-sb.json` | per ExVersion-2 row: comp-flag set row, current rows (6 fields: 9 each, equal to flight.json 54/54), `milestone` null | no local sheet links a milestone for sets 7-12 (flight-e17.json only has set 19): recorded as a gap, not asserted |
| `data/original-client/spawns-sb/{612,613,614,620,621,622}.json` | ARR-shaped dataset: `ambient: []`, `candidateClusters` (observation clusters), `separate.levelSheet`, `observedHuntMarks`, `clientLayoutFinding` | see below |
| `data/original-client/spawns-sb/<T>.ambient.json` | loader-shaped `ambient[]` proposal (one point per cluster) | tier `observation_cluster` for name/base/level/position, `implementation_choice` for respawn 60 s, wander 6 m, passive aggro, one point per cluster, synthetic instance ids 2000000000+T*10000+n (< 2^31) |
| `data/original-client/xter-sb-summary.json` | counts | - |
| `tools/e27/xter_sb/{build,check}_xter_sb.py`, `sblayout.py` | builder, checker, raw LGB reader (copy of blk-npcs-sb's) | - |

## Spawn evidence (MEASURED)
- `clientLayoutFinding`: the raw bg / planevent / planmap / planlive LGBs of g3f1 e3f1 e3f2 g3f2 g3f3 e3f3 hold **0 BattleNPC** (type 9) instances; planner.lgb is not in the completed index. So `client_layout` tier is empty, as for ARR.
- Sapphire export (the ARR ambient source) has **no** Stormblood zone: `tw_territory_candidate_ids` empty above 399 over the 12683 rows. So there is no `legacy_layout_candidate` source either.
- Level type-9 rows exist per field (612 119, 613 131, 614 45, 620 98, 621 24, 622 75; 492 total) with BNpcBase and no name; their bases join the Mappy bases only for 3/7/1/0/0/5 bases, so the join is recorded per row as `sameBaseObservedAs`, not used for placement.
- Mappy (the only source pairing name, base, level and position): 668/606/375/272/392/394 rows for the six fields; flags dropped as in build_spawns.py (level_nonpositive, bnpc_name_zero, not in TC catalog, duplicate; fate rows separate); 15 m greedy clusters. Candidate groups/clusters 612 38/359, 613 58/504, 614 27/350, 620 23/250, 621 24/316, 622 25/343. Hunt marks (rank A/B/S names) are separate (2 2 2 2 3 2) and never inside groups.
- Names: every `tcName` is the installed TC BNpcName column 0 (checker compares each id with the sheet; 0 Mappy rows differ from the sheet text). Parity: the cluster generator reproduces the committed `candidateClusters`/hunt/level sections of ARR 140 (28 groups), 141, 148 exactly (`--arr-test`).
- Sightings are where actors were seen, not spawn anchors; non-hostile or underwater/instance sightings are not filtered (no source says which). Max HP above Lv60 follows blk-level-cap (monster-hp-v3 for 51-100 OPEN); levels observed 60-70.

## Why the dataset is in spawns-sb/ and not spawns/
The loader picks `spawns/{id}.json` (OriginalFront Program.cs:287), gen_bnpc_models.py globs `spawns/[0-9]*.json` (:28), PacingChecks.cs:418 tests it. tools/original-client/check_spawns.py takes a fixed list of 16 ARR maps and needs `collisionBounds`, `state/conversion-cache/.../spawns.json` and ambient points on LVD_BNPC layers: it cannot validate SB files (read, not run). So the files are kept out of `spawns/`; the empty legacy `separate` keys, the tier whitelist and `counts.separate` of check_spawns.py are mirrored in the shape and in the lane checker.

## 621 overlap
xter-ew also ships `ew-territories/spawns-ew/621.json` (TerritoryType 621 is 基拉巴尼亞湖區, bg g3f3, ExVersion 2: SB, MEASURED; that lane attributes it to EW). Same source (Mappy, 392 rows); theirs has 11 ambient groups/38 points, mine 24 candidate groups (their 11 name ids are all among mine). Keep one, never both; for territory identity this lane's attribution is the measured one.

## AGENTS.md enemy-name rule
`tools/job_audit/check_enemy_names.py` was NOT run (it reads conversion-cache spawns). Names are TC BNpcName column 0, checked id by id by the lane checker; BNpcName placement evidence (Mappy sightings) is recorded separately from BNpcBase, ModelChara and material variant (not resolved here). Displayed name in the client: not checked.

## Checker
`check_xter_sb.py`: file hygiene (LF, no BOM, no absolute local path), 47-row coverage, field/town sets, every supplement weather entry equals weather-rates.json (cumulative-rate form, checked 47/47) and sums to 100, exits with destinations, aethernet groups, inbound arrivals, flight currents equal flight.json, no asserted milestone, empty `ambient[]`, tier whitelist and no "official", every BNpcName id with the TC sheet text, no hunt mark in groups, loader keys per ambient point, synthetic ids unique/in range. Selftest: 19/19 planted mistakes caught. Run result: 0 errors on the lane stage and on a real `git apply` into an empty scratch repo (autocrlf=false).

## OPEN / INFERRED
- OPEN: terrain/collision/scene packs for g3*/e3*/o3* bgs (not in the conversion cache): blocks serving everything above.
- OPEN: departures of the 49 inbound Warp rows without holder (ENpc/EObj placements) and the Warp rows leaving SB territories (the sheet's `TerritoryType` is the destination).
- OPEN: popType of PopRanges (sblayout does not parse the PopRange payload; `popType` absent in the supplement marker list); `entry` positions are the same layer-name heuristic as 2.0 (INFERRED); 684/719/778/1145 have no entry candidate.
- OPEN: ExitType-2 water ranges of 613 (26 same-territory lines, destTerritory 0): meaning INFERRED by blk-npcs-sb.
- OPEN: flight milestone (see flight-sb.json); diving; real aggro/respawn/wander of SB field monsters (implementation_choice in the proposal only).
- INFERRED: expected kind per bg follows the build_served_index rule as read; not run.
- Not seen in the client: nothing here claims a zone loads, a monster appears or a teleport works.
- Web: not used (every value is from local sheets, the world evidence pack or the raw layouts).
