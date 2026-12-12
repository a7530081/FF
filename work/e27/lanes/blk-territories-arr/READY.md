# blk-territories-arr READY

**Verdict: partial, data-only.** With `blk-territories-arr.patch` no 2.0 quest (1469 quests of the sections main, class/job, side, tribal, chronicle and the sectionless ones; 210 territories) names an NPC or EObj placement, an aetheryte arrival or an entry zone line that no data file holds. "Placed" is not "usable": five of the six new placement files and 93 EObj placements are Level-sheet stubs (no appearance, no handlers, no layout instance id). Engineering checks only; nothing was run in a client.

Version: ours. work/codex/takeover2 has no blk-territories-arr folder; Codex material was not used.

Deviations to accept or reject (details at the top of STATUS.md): a small marker bake script (SceneBridge, single LGBs of 5 unbaked bgs, scratch output) behind the three `travel/` files; a copy of the build_levelonly record shape; the `npcs-additions` schema id reused with extra keys.

Patches (against HEAD a5afbc6e, new files only, LF, `git apply --check` passes, both apply alone and together):
- `blk-territories-arr.patch`, sha256 `d0e48245942956a977995cf651fcc4d3a500da9224f1d9e8ac7a7bec9cff431a`, 26 files: `npcs/{144,250,339,340,341,388}.json`, 14 `npcs-additions/*.json`, 3 `travel/blk-territories-arr/*.json`, 3 scripts under `tools/e27/blk_territories_arr/`.
- `blk-territories-arr-siblings.patch`, sha256 `2bc787bcafec49dc04fd99a89dfcd8373ec6ce1daa22b12130dbd86e286704da`, 40 files: optional, see below.
Checker: lane copy `check_blk_territories.py SCRATCH stage --siblings stage-siblings` 14 PASS; the shipped copy applied into an empty scratch repo and run with `BLK_ROOT=<repo>` 12 PASS. After merging into the repo, run it with `--applied` (not yet exercised) or from the pre-merge tree.

## What it unblocks
- Six territories where a quest NPC had no placement file at all: 144 金碟遊樂園 (8 side quests 65971 65973 66024 66025 68617 68737 69566 69617), 250 狼獄停船場 (67929 68543 70121), 339 海霧村 (66750), 340 薰衣草苗圃 (66748), 341 高腳孤丘 (66749), 388 陸行鳥廣場 (65972 66101 66112). 339 is a full file (27 NPCs, appearance, handlers); the rest are stubs.
- 14 existing placement files that lacked NPC and EObj placements the quests name (128 130 131 132 133 134 137 138 140 146 148 152 153 154), among them main quest 65983 (NPC 1000719 in 148) and class quest 65886 (NPC 1002304 in 130). Together with the six new territories: 54 NPC and 93 EObj pairs in 20 territories.
- All 10 aetherytes without arrival (Wolves' Den Pier 55, Gold Saucer 62-68, Chocobo Square 69 89) get one; 12 Warp rows into 144/250/340/341/388 get arrival positions; Goblet's two exit lines are added.

## Integrator steps and decisions
1. `git apply` the main patch. The six new `npcs/<id>.json` work as they are (key `eobjs` present, as `event_flow.py:518` indexes it).
2. `npcs-additions/<id>.json` are not loadable alone: append `npcs[]` to `data/original-client/npcs/<id>.json`, skipping an `instanceId` already present. The host reads `npcs` and `eobjs` only: the 93 EObjs are in `levelOnlyEobjs[]` and need a decision (whether the client addresses a Level-only EObj by its Level row id is INFERRED, not measured).
3. `travel/blk-territories-arr/*`: merge `zoneLines[]` into `zone-lines.json`; replace the 10 rows of `aetherytes-arrival.json` by `aetheryteId` in `aetherytes.json`; `warp-arrivals.json` is a lookup (Warp.PopRange -> arrival) for the teleport code. Alternatively bake the five bgs into `state/conversion-cache` and rerun `build_travel_data.py` (checked: the unmodified rerun equals the main files byte for byte).
4. Siblings patch (optional, your call): 40 `npcs/<id>.json` for phase/sibling territories (225-227 232 233 236 248 249 252 270-275 277-280 301-309 328 330) and duty territories (1036 1037 1039-1044 1046 1047). No quest need depends on them. Main merged only 12 of lane-world-data's files; a file for a territory id makes the host build an event flow where today it logs "no NPC placement file", which changes behaviour inside duties and quest-battle instances.
5. Needs the main tree (not done): rerun `tools/server/build_served_index.py` so the .NET catalog sees s1f6 (180) and s1h1 (339) (packs exist, the index is stale); bake packs and gate reports for w1eb/s1p1/f1h1/w1h1/w1ed if the catalog should serve 144/250/340/341/388 or the fuller NPC route should run for them.

## Not covered / still open
- 93 Level-only EObjs and the five stub territories (no appearance, inferred quest-gated policy); `planner.lgb` never read.
- 17 territory rows reach duty CFCs with no duty data anywhere (cfc 5 7 9 10 12 13 14 92 97 101 102 110 111 635, and 45 50 of retired quests): duty lanes.
- 313 seasonal quests (festival NPCs) are out of scope and uncovered by design.
- The way out of 340 f1h1 (no ExitRange in its layers).
- Whether any of this loads, spawns or plays in the original client: unmeasured.
