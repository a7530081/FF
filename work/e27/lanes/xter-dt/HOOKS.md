# xter-dt HOOKS (2026-12-13)

The patch (`xter-dt.patch`, 45 new files, no existing file touched) is inert: no loader reads any new path until a hook below is applied.
Apply order: `blk-npcs-dt.patch` first (it supplies the NPC placement files and `zone-lines-dt.json` / `aetherytes-dt.json` this lane cross-checks), then this one. Disjoint paths; both `git apply --check` pass together.

## Files and what reads them
| New file | Existing 2.0 counterpart | Reader today |
|---|---|---|
| `data/original-client/territories-supplement-dt.json` | `data/original-client/territories-supplement.json` | `work/original-client-run/zone_c.py` style consumers (by territory id) |
| `data/original-client/travel/territories-dt.json` | `travel/territories.json` | none yet (data only) |
| `data/territories/served-index-dt.json` | `data/territories/served-index.json` | `TerritoryCatalog.Load` reads only the main file |
| `data/territories/travel-index-dt.json` | `data/territories/travel-index.json` | `TravelBook.Load` reads only the main file |
| `data/territories/dt-markers/<bg>.json` (32) | `state/conversion-cache/territories/<bg>/scene/markers.json` | none (subset of the full markers, same keys `ReadMap` reads) |
| `data/original-client/spawns/<1187..1192>.json` | `spawns/<id>.json` | `FieldTerritory.ReadDatasetSpawns` (only for a served field map) |

## Hooks (exact one-liners for the integrator)
1. **Merge the travel supplement into the main travel index** (no code change; rerun-safe):
   `python -I -B -X utf8 -c "import json;m='data/territories/travel-index.json';s='data/territories/travel-index-dt.json';a=json.load(open(m,encoding='utf-8'));b=json.load(open(s,encoding='utf-8'));[a[k].extend(x for x in b[k] if x not in a[k]) for k in ('aetherytes','warps','grants')];a['telepo'].update(b['telepo']);json.dump(a,open(m,'w',encoding='utf-8',newline='\n'),ensure_ascii=False,indent=1)"`
   Tried on a scratch copy: 27 -> 47 aetherytes, 129 -> 153 warps, idempotent. NOT durable: a rerun of `tools/server/build_travel_index.py` rewrites the main file and drops the merge (rerun the line). Alternative without touching the main file: one line in `TravelBook.Load` to also read `data/territories/travel-index-dt.json` and concatenate (same shape). After the merge the checker tolerates the identical overlapping aetheryte entries.
2. **Served index**: after the packs are baked (hook 3) do NOT merge `served-index-dt.json`; rerun `python tools/server/build_served_index.py`. It derives the same entries (`servedIfBaked` shows what it should print: field 1187-1192, town 962/1185/1186, indoor for evt bgs, null for dungeons/trials/`*fa`). Until then the file is the expected result for comparison.
3. **Bake the 32 bgs** (OPEN, needs the main tree, not done here): `tools/territory/build_scene.py` (+ the collision pipeline) for `k5t1 k5e1 y6t1 x6t1 y6f1 y6f2 y6f3 x6f1 x6f2 x6f3 y6e1 y6e2 y6e3 x6e1 x6e2 x6e8 x6e9 x6eb y6d1 y6d2 y6d3 x6d1 x6d2 x6d3 x6d6 x6d7 x6d8 y6fa x6fa x6fb x6fd x6fe` into `state/conversion-cache/territories/<bg>/{scene,collision}`. Without `collision/collision.rcol` the catalog logs "listed as served but collision or markers missing" and serves nothing. `dt-markers/<bg>.json` has the key set that C# `TerritoryCatalog.ReadMap` reads (exits with destination, popRanges); whether it could stand in for `scene/markers.json` is UNTESTED, and the Python travel/NPC builders also need `nativeData`/`transform`, which the subset lacks: do not use it as a replacement, bake instead.
4. **Spawn switch** (default OFF: shipped `ambient` is empty, so a served field map spawns nothing from observations):
   `python -I -B -X utf8 tools/e27/xter_dt/promote_observed.py [--min-pair-rows 10]` (undo: add `--undo`). It copies `observedAnchors[]` into `ambient[]` of 1187-1192 (the shape `ReadDatasetSpawns` reads). The promoted points are `observation_cluster` with implementation_choice respawn/wander/passive aggro, synthetic instance ids 2,000,000,000+ (below 2^31, so 32-bit safe; `FieldSpawn.InstanceId` is a C# `long`, `layout` is emitted as a JSON number); `ReadDatasetSpawns` still words the stat source "legacy_layout_candidate" (code wart: one string in `FieldWorld.OriginalSpawns.cs`). Also needs the field maps served (hook 3). Pairs that are shared actors (seen in >= 3 territories or at >= 5 levels in the whole Mappy table: 卡邦庫爾, 后型自走人偶, 英雄的掠影, 禮儀之鈴, 地星, 木人, 亞靈神/晶 trial summons ...) are NOT anchors (`separate.sharedActorPairs`, `anchorWithheld`); other quest/ally actors seen in one field only (e.g. 荒野黎明的劍手) can still be anchors (OPEN).
   Run from the repo root exactly as written: the script default `--repo` is its own repo (`parents[3]`); tried from a scratch repo with the patch applied (promote 22/23/20/30/19/23 groups, `--undo` restores `ambient: []`).
5. **Checker**: `python -I -B -X utf8 tools/e27/xter_dt/check_xter_dt.py [--markers <bg marker cache>] [--selftest]` (run at the repo root after applying both patches; about 2 s, reads sheets and the pack read-only).
6. **Unlock gates**: `aetherytes-dt.json` rows 225-229 and 237 (gate shards) carry `requiredQuest`; the attune/unlock rules are the 2.0 mechanism (`data/original-client/travel/unlock-gates.json`), not changed here.

## Inertness of the six spawn files (checked by reading the readers)
- `Reimagined.OriginalFront/Program.cs:287`: per-id `File.Exists(data/original-client/spawns/<id>.json)` when a field map of that id is served; nothing enumerates the folder in C#. `check_enemy_names.py` and `build_class_job_quests.py` read only `state/conversion-cache/territories/*/spawns/spawns.json` (and config files); `check_spawns.py` / `build_spawns.py` / `audit_client_layout.py` use fixed ARR id lists.
- One generator globs the folder: `work/original-client-run/sheets/gen_bnpc_models.py` (`spawns/[0-9]*.json`, collects every `bnpcBase` value). The new files parse with its walker (all BNpcBase ids exist in the sheet, checked). Rerunning it after the merge gives the Dawntrail bases their `bnpc-models.json` entries (a benefit, needed before any DT monster can be drawn); until it is rerun nothing changes.

## Conflicts with other lanes
None found: every path was compared with the file list of all 10,224 file entries of the other lane patches under `work/e27/lanes` (`git apply --numstat`). Sibling expansion lanes use the same naming (`zone-lines-shb.json`, ...); none touches `spawns/118x-119x.json`.
Overlap in meaning: `blk-npcs-dt` zone lines and aetherytes are independently re-derived here and compared (16/16 exits, 46/46 Aetheryte rows equal). `c5-dt-currents` owns the aether-current content; this lane only copies the per-territory counts from `flight.json`.
