# xter-sb READY

**Verdict: ready-data-only (inert).** 22 new files; `git apply --check` passes on the repo (HEAD 5ed553d0), a real apply into an empty scratch repo plus the shipped checker gives 0 errors (selftest 19/19 planted mistakes caught). Nothing was run in a client or server.
Patch `xter-sb.patch`, sha256 `34fc20aa9ad3db8407870fc0eff73858f3839e5ab29e5937b833a508dc8269a2`, LF only (this repo has autocrlf=true: a plain apply checks out CRLF, the checker only warns). Two builder runs give an identical tree. Version: ours; no Codex material used.

**Switch:** none needed for the data (nothing reads the new files). The only behavioural switch is S1 in HOOKS.md (`OF_SB_SPAWNS=1`, default off).

## What it unblocks
- Territory entries (supplement schema), travel-flag rows, aetheryte/aethernet records in TravelBook shape, inbound Warp arrivals, flight reference and field-monster spawn evidence for the 47 Stormblood territories, so a baked pack can be served with data on the day it exists.
- Weather needed nothing: weather-rates.json already covers all 47 (checked).

## What it does NOT unblock (read this)
- **Serving any SB zone is blocked by the missing packs**: state/conversion-cache/territories has no g3*/e3*/o3* folder, so TerritoryCatalog.Load will not serve a single one of these rows until they are baked and build_served_index.py is rerun.
- Field monsters: the spawn dataset files (`spawns-sb/`, a folder no code reads) carry NO ambient placements on purpose (no client layout, no Sapphire export for Stormblood); the ambient proposal is sightings-based and switch-gated (S1), and the loader's hard-coded `legacy_layout_candidate` stat-source text would mislabel it (S2).
- Departures of 49 of the 50 inbound Warp rows and every row leaving SB are not placed (OPEN); flight milestone is a recorded gap; entry/popType heuristics as 2.0.

## Conflicts with other lanes
None by path. Apply after blk-npcs-sb (data copied from its aetherytes/zone lines). c5-sb-currents H1 wants the same six rows in travel/territories.json (identical rows, skip duplicates). xter-ew carries a 621 spawn file under its own folder (TerritoryType 621 is the SB 基拉巴尼亞湖區, ExVersion 2, MEASURED; same Mappy source: keep one of the two, never both); blk-npcs-ew/shb also have npcs/621 and 612.
