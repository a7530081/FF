# Lane enc-x2-d1 STATUS (2026-12-12)

Scope: encounter data for CFC 17-25 (2.1-2.3 dungeons, territories 160/349/350/362/360/363/361/373/365), built on lane duty2x-a (boss binding) and the world evidence pack. Note: `data/original-client/encounters/` did not exist; the repo's encounter files are `data/original-client/spawns/encounters/<territory>.json` (schema studied from 1041.json: `ambient[]` groups with `points[]`, `x_arr.packs`). New files follow the same field names for members (instanceId, bnpcBase, bnpcName, level, position, rotationRad) in the folder the task names.

## Patch
`enc-x2-d1.patch` (sha256 49eeee2962435e9351e6d0b0d9956dfcd7bf5cc2c40695cca53fc0d6f88f3ab3, 11 new files, `git apply --check` from repo root: OK; a fresh `git init` apply matches the scratch tree apart from autocrlf line endings): `data/original-client/encounters/e28-x2-d1/{17..25}.json`, `tools/e27/check_enc_x2_d1.py`, `tests/E28EncX2D1/test_check_enc_x2_d1.py`. Builder (needs the pack tables and duty2x-a files, not in patch): `build_enc_x2_d1.py` + `spec.py`.

## Content per file
trashPacks (legacy-layout members grouped by single linkage 12 m; 22/27/18/27/20/26/22/15/0 packs, 45/59/57/43/38/85/48/57/0 members; helper base 434 excluded), bosses (3-4 each: BNpcName verbatim, placement rows, adds incl. flagged helpers, HP, abilities, scripted events, fallback), winCondition (from duty2x-a), loot (Garland coffer rows 124-189 per duty + reward parameters), open list. Every file `registered:false, enabled:false`.

## Evidence
- MEASURED: BNpcName text of every id used (asserted equal to the layout row name_tw); BNpcBase rank/ModelChara of boss bodies; Action rows (TC name, cast, recast, CastType, EffectRange, omen) for every id listed; reward parameters (exp, tomestones, clear exp/gil).
- INFERRED: placements (legacy Sapphire 3.3 layout, not native/observed in 7.3; 0 rows for territory 365); ability ids from BossMod reborn D17 modules (CFC 17 only: 37 links) and cactbot trigger literal ids (7 dungeons, 20 ids); coffer rows (Garland cache); boss-to-layout-group mapping by group name and order.
- web-sourced, to verify: boss order, ability names/descriptions, adds, HP-threshold events from https://ffxiv.consolegameswiki.com/wiki/{Pharos_Sirius, Copperbell_Mines_(Hard), Haukke_Manor_(Hard), Brayflox's_Longstop_(Hard), Halatali_(Hard), The_Lost_City_of_Amdapor, Hullbreaker_Isle, The_Tam-Tara_Deepcroft_(Hard), The_Stone_Vigil_(Hard)} (fetched 2026-12-12; page text treated as data; no private data sent). Pages give no cast times.
- OPEN: boss HP (no observed row in monster-hp, Mappy or Kawari for these territories; fallback = level-50 ordinary 2589 x 4.2 mid / 6.5 final, anchored on the Sastasha Kawari ratios, labelled implementation_choice); all timeline times; ids of web-only abilities (no English action names exist locally to map them; ids exist for the CFC 17 bosses and about 20 abilities elsewhere); native placements; death-to-clear trigger; coffer and exit flow.
- 改編 fallback: every boss falls back to auto-attack + id-bearing abilities on cooldown; labelled in each `fallback.label`.
- Conflicts recorded: cactbot Lost City `Devour` id 1846 names source 'Chudo-Yudo' (Stone Vigil normal boss) while the web says Decaying Gourmand: attribution OPEN. Deathly Cadenza: web says donut, TC row 1487 is CastType 5 circle r50 (no omen): shape OPEN. 23 and 25 and 21 finals stay `final-held` (no single body: Kraken arms/tentacles, Halatali two-phase, 365 no layout).

## Ran
- builder (python -I -B -X utf8, read-only, scratch output), 9 files; checker: 9 files, 0 issues; tests: 9 OK (clean data + 8 negative mutations); `git apply --check`: OK.
- Not run: .NET, run-suites, check_enemy_names.py (does not read this folder), any game/server/listener. Nothing seen in the client.
