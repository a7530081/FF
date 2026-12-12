# xter-dt READY (2026-12-13)

**Verdict: data-only, partial.** Nothing becomes served by merging this: the 7.0-7.3 territories have no baked collision/scene pack, so the server will still serve none of them until hook 3 (bake the 32 bgs) is done in the main tree. Engineering checks only; nothing was seen in the client.

Patch: `xter-dt.patch` (45 new files, LF, sha256 `1b8a13272aadf6458b8a495c62d0e722a2bf8782ca2303c78cb51f3d5a3eef4d`). `git apply --check --whitespace=error` passes at the repo root, and again on an empty repo with `blk-npcs-dt.patch` applied first. Checker `check_xter_dt.py`: 0 failures on that applied tree, selftest 10/10.

## Switch
`data/original-client/spawns/<1187..1192>.json` ship with `ambient: []`; the switch is `python -I -B -X utf8 tools/e27/xter_dt/promote_observed.py [--min-pair-rows 10]` (undo `--undo`). Everything else is inert data with no reader until HOOKS.md hook 1 (travel-index merge) or the bake.

## What it unblocks
- A complete per-territory record (43 ids, 32 bgs) for the server and the quest lanes: place/map/BGM/weather/flight/mount flags, served projection, zone lines with destination PopRanges (16 exits), aetherytes + aethernet (46 Aetheryte rows, 20 main), 25 Warp rows (19 with a resolved destination position, 6 whose destination bg is neither in the lane set nor baked), telepo for the teleport fee rule.
- Hook 1 alone makes `TravelBook` know the 20 Dawntrail aetherytes and 25 warps (positions only; teleport arrival still needs a served destination map).
- The Mappy-based field monster candidates (BNpcName verbatim, level, position, HP evidence) for the six fields, ready to promote once those maps are served.
- Closes the "territory entry / zone lines / aetherytes / weather / spawn" part of the x-dt-1/2/3 and blk-npcs-dt "served: None" blocker as DATA; the remaining blocker is the bake.

## Does not do
- No collision/scene pack, no served-index change, no C# change. 36 Warp rows have no holder (OPEN); 1189 and 1192 have no ExitRange; the real aggro/leash/counts of Dawntrail monsters are unknown (anchors are observation-tier candidates, passive).

## Conflicts with other lanes
None by path (compared with all other lane patches). Depends on `blk-npcs-dt.patch` only for the Warp handlers and the cross-check; both orders of application work. `c5-dt-currents` owns aether-current content (this lane only copies counts from `flight.json`). Regenerating needs the marker cache of the 32 bgs (`build_xter_dt.py --fetch` runs SceneBridge; run once into an empty folder it reproduced the shipped data byte for byte).
