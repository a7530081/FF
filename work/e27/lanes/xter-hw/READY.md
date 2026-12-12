# xter-hw READY (2026-12-13)

## Verdict
ready-data-only, partial. 13 Heavensward open-map territories (fields 397-402, towns 418 419 478, indoor 428 433 463 636) get a territory entry, travel flags, aetheryte/aethernet rows with arrivals, 26 zone lines, warp arrivals, a served-index expectation, and for the six fields spawn files, as 19 NEW files: `0001-e27-xter-hw.patch`, sha256 `86a2e4b90290362d3c23c9f2bc8dd4e116d3bce903af542837b08c6b71831860`, LF, `git apply --check` OK at the working tree, applies together with the blk-npcs-hw patch. Nothing was seen in the original client; all spawn positions are Mappy observation clusters, not layout placements.

## Switch
- `OF_E27_XTER_HW=1` gates the spawn dataset (H2) and the front-only travel rows (H1b). The patch files themselves are inert.
- NOT switched: H0 (rerun build_served_index.py) changes 15 served entries including 5 non-Heavensward maps (180 136 179 177 178), and H1 `--write` changes four existing data files by adding rows. Both are data steps the integrator owns; without H0 nothing here acts.

## What it unblocks
- 398 399 400 402 478 428 463 636 become served maps after H0 (their packs are baked, the index is stale); 397 401 418 419 433 are already served.
- Field monsters in 397-402 (after H0 + H2): 179 BNpcName/BNpcBase groups, 3307 placements; the real ReadDatasetSpawns over the real baked collision spawned all, 0 skipped for "no standable floor" (MEASURED; spawn and grounding only).
- Rules-side travel: with H1 the real TravelCatalog.Load goes from 68 to 89 aetherytes, 87 to 113 zone lines, 369 to 382 territories (MEASURED); Ishgard and Idyllshire aethernets and mount flags exist for these ids.
- c5-hw-currents (it needs served territory data for 397-402), x-hw-1..4 (blocker "territory not served"), blk-npcs-hw (its zone-line/aetheryte supplement gets a loading path).

## Conflicts / dependencies
- Depends on blk-npcs-hw for NPC tables (`npcFile` is true only with it). Its 26 zone lines and 21 aetheryte ids equal mine (cross-check inside check.py); load one source, rows are keyed by exit/aetheryte id.
- No overlap with c5-sys-weather-time (duty weather) or c5-hw-currents (flight rule; its CompFlgSet rows are reused read-only). The H0 rerun is shared with every sibling xter-* lane that needs a new served bg.
- No existing file touched; HEAD tracks none of the new paths.

## Open (details in STATUS)
400 and 402 have no ExitRange; 7 listed ids have no baked pack; spawn aggro/respawn/wander are implementation choices; quest/FATE actors seen 3+ times may remain in ambient; no flight rule; whether the host, front and client accept any of it is unmeasured.
