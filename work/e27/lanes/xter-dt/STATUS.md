# xter-dt STATUS (2026-12-13) - server data for the Dawntrail 7.0-7.3 territories

Tags: MEASURED = read from a local sheet/file and re-checked by `check_xter_dt.py`; INFERRED = rule chosen here; OPEN = not determined. Nothing was run in a client, no game/server/listener/run-suites was started,
nothing was written outside this lane folder and the session scratch directory (generator outputs, marker cache copy, applied trees). No archive was scanned or extracted.

## What was run
- `build_xter_dt.py` (2 s, deterministic: a second run is byte-identical) over the 43 TerritoryType ids of lanes blk-npcs-dt / x-dt-1..3 (UNION equals `blk-npcs-dt/territories.py`; the three x-dt tables re-read, no Dawntrail id missing).
- `check_xter_dt.py` on the lane files alone and on a scratch repo with `blk-npcs-dt.patch` + `xter-dt.patch` applied: 0 failures; selftest 10/10 planted mistakes caught.
- `git apply --check --whitespace=error xter-dt.patch` from the repo root: OK; applies on top of `blk-npcs-dt.patch` in an empty repo (LF, autocrlf off). 45 new files, 4,732,091 bytes, sha256 `1b8a13272aadf6458b8a495c62d0e722a2bf8782ca2303c78cb51f3d5a3eef4d`.
- Hook 1 (travel-index merge) one-liner tried on a scratch copy of the main `travel-index.json`: 27 -> 47 aetherytes, warps +24 (the previous 24-warp build; now 25), idempotent on a second run. Hook 4 (`promote_observed.py`, `--undo`) run from a scratch repo with the patch applied, with the default `--repo`.
- `--fetch` (SceneBridge, 64 lgb files) run once into an empty scratch folder: the generated data tree is byte-identical to the one built from the cached markers (the cache was lane blk-npcs-dt's stage-1 output; lgb sha256 in each `dt-markers/<bg>.json` `lgbSources`). .NET build, C# readers, client: not run.

## Deliverables (MEASURED unless stated)
1. `data/original-client/territories-supplement-dt.json`: 43 entries in the key set of `territories-supplement.json` (placeName, region, map, aetheryteRow, intendedUse, exVersion, music, weather, contentFinderCondition, fixedTime, served, bounds, popPoints, exits, entry) plus `aetherytes`, `flight`, `npcFile`; `aethernet` block (groups 12, 14, 15). Values re-read from TerritoryType Column0/1/5/6/7/9/10/11/12/18/19/20/22/25/33 (same column reading as `build_travel_data.py`).
2. `data/original-client/travel/territories-dt.json`: 43 rows in the `travel/territories.json` row shape (the main file has no Dawntrail id). Mount allowed: 1187-1192 only.
3. `data/territories/served-index-dt.json`: 32 bg entries in the 2.0 key set. `served: null` (no baked pack); `servedIfBaked` = INFERRED projection with the `build_served_index.py` rule: town 962/1185/1186 bgs, field y6f1-3 x6f1-3, indoor for evt bgs, null with reason for dungeons (use 3), trials/solo fields (use 10) and `*fa`.
4. `data/territories/travel-index-dt.json` (TravelBook.Load shape): 20 aetheryte rows (Level0-3 PopRange ids resolved in the LGB markers, crystal marker position), 25 warps, one per (Warp row, source base id): the Warp handlers of the blk-npcs-dt NPC files (131577 has two source bases); destination position resolved for 19 (PopRange in the lane markers or in an already baked pack of `state/conversion-cache`; the checker fails on any in-lane miss), unresolved for 6 whose destination bg is neither in the lane set nor baked (990, 129, 956, 957, 1224, 1205: Warp rows 131401 131405 131407 131448 131567 131576), telepo X/Y of 24 territories (TerritoryTypeTelepo), `grants: []`, `unheldWarps` 36 (OPEN).
5. Zone lines: 16 ExitRange rows (MEASURED: 10 of exitType 1 to another territory, 6 of exitType 2 inside 1187), each paired to a destination PopRange; identical to `blk-npcs-dt` `zone-lines-dt.json` (checked 16/16 on instance, destination, position). Aetherytes + aethernet: 46 Aetheryte sheet rows (20 main, 26 shards) = `aetherytes-dt.json` (46/46).
6. Weather: every entry equals the `WeatherRate` sheet and `data/original-client/weather/weather-rates.json` (not re-emitted as a file; the cumulative form is checked). Flight: `flight` block per territory from `flight.json` comp sets (15 currents each in 1187-1192); `flyingPossible` is INFERRED (comp set names the territory AND the TerritoryType mount bit is set) = true for 1187-1192 only. What the client really checks for flight stays UNKNOWN (flight.json U-F1); diving: GAP.
7. `data/territories/dt-markers/<bg>.json` x32: exits (with paired destination PopRange), PopRanges, aetherytes in the key shape `TerritoryCatalog.ReadMap` reads; 626 PopRanges, 16 exits; LGB sha256 per bg. Subset of a real markers.json.
8. `data/original-client/spawns/1187..1192.json` (2.0 key set + `observedAnchors`): see below.

## Spawns for 1187-1192 (the weak part)
- MEASURED: no BattleNPC marker in `planevent.lgb`/`planmap.lgb` of y6f1-3 / x6f1-3 (SceneBridge `--full-markers`), and the pack has 0 Sapphire legacy rows for these ids. So there is no client-layout or legacy-layout placement of ambient monsters. The only position source is Mappy (`teamcraft_mappy_live`, 26,658 rows for the six fields; 25,351 non-FATE).
- Built with the `build_spawns.py` rules: drop flags, FATE rows (counted in `separate.observedFateRows`), hunt marks (`separate.observedHuntMarks`, 36 name/base groups), 15 m greedy clusters (`candidateClusters`), names from BNpcName Column0 (checked verbatim), BNpcBase row exists, Level type 9 rows from the sheet (`separate.levelSheet`: 24/48/25/29/26/5).
- `ambient[]` is EMPTY in the shipped files. `observedAnchors[]` (per field 22/23/20/30/19/23 groups, 215/209/257/396/263/360 points) holds one point per cluster of >= 3 members at the centroid: level = mode of the cluster after dropping levels seen in < 2 rows or < 5% of the pair (noise 50/60/72...), HP evidence from `stats_monster_hp_context_groups_community`, respawn 30 s / wander = cluster radius clamped 6-15 m / passive aggro are `implementation_choice`, instance ids synthetic (2,000,000,000+, < 2^31). Promotion is the `promote_observed.py` switch (HOOKS.md).
- Shared actors are withheld (`separate.sharedActorPairs` 9/14/12/12/7/7 per field, `anchorWithheld` on the cluster group): a (BNpcName, BNpcBase) pair seen in >= 3 territories or at >= 5 levels of >= 2 rows in the whole Mappy table (summons and trial adds such as 卡邦庫爾, 后型自走人偶, 英雄的掠影, 禮儀之鈴, 亞靈神 ...). The checker re-derives the rule and a selftest mutation plants one.
- OPEN: aggro and leash of Dawntrail monsters (not in any local source; monsterdex_behavior covers dungeon families only); true spawn anchors and counts (Mappy cluster centroid != anchor; one anchor per cluster under-counts packs); which observed pairs are quest/duty/ally actors rather than field monsters (single-field oddities such as 荒野黎明的劍手 remain anchors; `--min-pair-rows` only filters rarely seen pairs); EN/TC level ranges not cross-checked with a guide (web not used).
- Dungeon/trial/instance placements are the duty lanes' (c5-dt-duties, blk-duty-bosses), not here.

## Entry audit (MEASURED, `check_xter_dt.py` notes)
| territory | zone lines out / in | aetherytes + shards | Warp rows in (held + unheld) |
|---|---|---|---|
| 1185 圖萊尤拉 | 1 / 3 | 1 + 7 | 3 + 4 |
| 1186 九號解決方案 | 1 / 1 | 1 + 7 | 0 + 7 |
| 1187 奧闊帕恰山 | 8 / 1 | 2 + 1 | 0 + 1 |
| 1188 克扎瑪烏卡濕地 | 2 / 2 | 4 + 2 | 1 + 0 |
| 1189 亞克特爾樹海 | 0 / 0 | 2 + 1 | 1 + 3 |
| 1190 夏勞尼荒野 | 2 / 1 | 3 + 1 | 1 + 1 |
| 1191 遺產之地 | 2 / 2 | 3 + 1 | 1 + 4 |
| 1192 憶想之地 | 0 / 0 | 3 + 0 | 8 + 3 |
1189 and 1192 have NO ExitRange in planmap/planevent (MEASURED, 0 exits in both bgs). 1189 is entered by Warp 131549 (NPC 起降所的員工 in 1185, held), its own aetherytes 205/206 and the unheld Warp rows 131554 / 131583 / 131601; 1192 by its aetherytes 213-215, Warp 131561 (no holder: OPEN) and the 131568-131575 pairs inside it. 962 舊薩雷安: 0 zone lines, entered by Warp/airship rows. How a player first reaches 1192 (quest-script Warp 131561) is OPEN.

## OPEN / INFERRED (not claimed)
- Nothing here is served: no collision/scene pack exists for these bgs (`state/conversion-cache` has none for y6*/x6*/k5*); `bounds.collision` is null, `served: null`. Baking is hook 3 (main tree).
- 36 `unheldWarps` (quest-script / event / festival Warp rows with no ENpc/EObj holder in the blk-npcs-dt files, e.g. 131546 -> 奧闊帕恰山 with ConditionSuccessEvent 2033378). EObj warps: none held in the blk files.
- Copy territories (1210-1213, 1219-1221, 1244, 1254, 1275, 1312) share a bg with a primary row; their entries carry the shared PopRanges and `viaSibling`, exits only under the primary id. 7 of them have no NPC file (blk-npcs-dt withheld them): `npcFile: false`.
- `questBattles` empty (OPEN: duty/qb lanes); `popPoints.levelRows` = Level Type 5 rows of the sheet (can be empty); teleport fee for these territories uses the project rule `teleport-fee-v1` on the telepo X/Y (no sheet fee).
- `flyingPossible` and `servedIfBaked` are INFERRED rules; the Mappy-derived anchors are observation tier.
- `dt-markers` is untested as a `scene/markers.json` stand-in (HOOKS hook 3). Hook 1 is not durable against a rerun of `build_travel_index.py`.
- Web: not used (every value is from local sheets / the pack).
