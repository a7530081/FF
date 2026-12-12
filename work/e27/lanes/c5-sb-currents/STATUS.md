# c5-sb-currents (紅蓮 Stormblood flight unlock: aether currents) - patch lane, main tree untouched

> 2026-12-12 FINAL pass: see FINAL/READY.md and REVIEW.md. The sentence "24 side quests: no lane defines them" below is stale: all 24 are inventoried in c5-sb-optional (68296 as an inert draft).


Labels: MEASURED (file:line / sheet row, re-read from the local TC sheets), INFERRED, OPEN. Engineering data only; nothing was run in the client, no game, no server, no .NET, no git write.

## Delivered
- `c5-sb-currents-0001.patch`: 5 NEW files, all under `data/original-client/e27-sb-currents/`: `build_sb_currents.py` (read-only builder over tools/store/exdio.py), `sb-currents.json`, `check_sb_currents.py`, `register.json`, `HOOKS.md`. Modifies nothing.
- `stage/` = the same files unpacked. Run with `REPO_ROOT=<repo>`. Inert: nothing in src/ or the front reads them. No switch exists; every hook in HOOKS.md is default-off.

## Table (MEASURED; sheets TerritoryType, AetherCurrentCompFlgSet, AetherCurrent, EObj, EObjName, Level, Quest, PlaceName, TerritoryIntendedUse; header sha256 in `sheetHeaders`)
| set | territory | quest currents | field currents (EObj 風脈泉 / Level row) |
|---|---|---|---|
| 7 | 612 基拉巴尼亞邊區 | 68069* 68175 68197 68352 68357 | 2007965/6846360, 2007967/6846363, 2007971/6846368, 2007972/6846369 |
| 8 | 613 紅玉海 | 68026* 68209 68223 68229 68168 | 2007995/6846668, 2007999/6846673, 2008002/6846676, 2008004/6846678 |
| 9 | 620 基拉巴尼亞山區 | 68082* 68191 68378 68387 68396 | 2007976/6846527, 2007978/6846531, 2007981/6846540, 2007984/6846545 |
| 10 | 614 延夏 | 68035* 68260 68264 68266 68269 | 2008007/6846695, 2008008/6846697, 2008011/6846700, 2008013/6846702 |
| 11 | 621 基拉巴尼亞湖區 | 68089* 68413 68416 68417 68419 | 2007987/6846572, 2007992/6846577, 2007993/6846578, 2007994/6846579 |
| 12 | 622 太陽神草原 | 68052* 68296 68307 68318 68327 | 2008015/6846728, 2008017/6846730, 2008019/6846732, 2008022/6846735 |

`*` = the zone's single main-scenario quest (Quest in ScenarioTree, JournalGenre 6). The other 24 are 支線任務 (JournalGenre 支線任務：<zone>). Per zone: 9 of the 15 set slots used (5 quest + 4 field), TerritoryType.Mount true, IntendedUse 1. Names are verbatim TC (PlaceName, Quest, EObjName = 風脈泉 for all 24). Level rows are Type 45, exactly one per EObj in its zone. Field positions are world XYZ in `sb-currents.json`. Bit index of a current = AetherCurrent row - 0x2B0000 (rows 2818128..2818215 here; PlayerSetup +0x99F bitmap, MEASURED-STATIC in work/lane-flight/flight_packets.py).
`notCounted`: 145 AetherCurrent rows (all expansions) are in no set; no EObj/Level row in the six zones points at a current that is not in a SB set (empty list, MEASURED). So an integrator spawning from Level data gets exactly 24 風脈泉 in these zones.

## Decision per item
| item | decision | reason |
|---|---|---|
| aether-current table (6 sets, 54 currents, bits, positions) | **接** (data, inert) | re-derived from the sheets; equal to `config/travel/flight.json` groups 7-12 (54/54), `flight-e17.json` sets 7-12 (6/6) and Codex `flight-currents/native.json` (6/6) |
| per-zone flight rule = all 9 currents done | **接** as the one reference model (`opens()` in the checker), label INFERRED | the sheets give a set per zone and a bit per current; the client behaviour is not measured. Not wired into src/ |
| Codex `CurrentFlight.cs` + its `flight-currents.patch` | **先留** | same idea, but edits existing `ClientTravel.cs`, and its README says the lenient FlightZones path bypasses it. Chosen: exactly one rule description (above); Codex's data stays as a cross-check only |
| whole-set milestone quest for sets 7-12 (E17 style) | **先留** | no sheet-linked single quest exists for these sets (only set 19 has one); picking one would be invented |
| six zones into `travel/territories.json` + npcs/spawns | **先留** | see blockers; shared list, owner/integrator step (HOOKS.md H1) |
| 風脈泉 interaction handler (24) | **先留** | `eobj-interact` capability closed; client event id for the interaction OPEN |
| quest currents' quests (30) | **先留** (not this lane) | see below |
| front PlayerSetup/ACS 164 per-current bits | **要改** (after H1/H2) | bit/set mapping documented in HOOKS.md H3; ACS 164 ScreenImage OPEN |

## Which quests grant the quest currents, and who defines them (grep of lane patches by exact id in slice/register content, then STATUS read)
- 6 MSQ currents: 68026 (613) and 68035 (614) are in lane x-sb-2 (68035 has a draft definition, OPEN; 68026 is inventoried, OPEN: territory not served + eobj-interact). 68052 (622), 68069 (612), 68082 (620), 68089 (621) are in x-sb-3 (all OPEN, none among its 9 DEFINED). None is in `playable.json`/definitions-e25 at this HEAD.
- 24 side quests: **no lane defines them** (not in any x-sb slice; MSQ lanes cover only JournalGenre 6/7). Gap; they exist only as decoded scripts `data/story/quests/quests/<id>.json`. Levels 60-69, issuer in the same zone for all 30 (MEASURED from those files).
- Hence in the current repo no quest current can be earned, and no zone can open: also 612 613 614 620 621 622 have no `travel/territories.json` row, no `npcs/<T>.json`, no `spawns/<T>.json` (printed by the checker, MEASURED at check time; volatile, not asserted).

## What our server has for flight (MEASURED reading)
`FlightUnlock` (src/Reimagined.Runs/ClientTravel.cs) opens a zone by `FlightZones` or a whole-set quest milestone; only set 19 has one (66060). Zones outside the 369-row catalog are never opened. Front `OF_FLIGHT` (docs/original-client-play.md E17, default on since E19) sends set flags + current bits for already-open zones only. HW lane c5-hw-currents mirrored the same structure; its finding that set 19's own current has Quest 70058 while the milestone is 66060 is the same shared-list question (its D1), not repeated here.

## Evidence / what I ran
`REPO_ROOT=. venv python -I -B -X utf8 data/original-client/e27-sb-currents/check_sb_currents.py --selftest` from the repo root: OK; config 54/54, e17 6/6, codex native 6/6; 7/7 mutations DETECTED (bit, quest id, name, position, EObjName, dropped current, Level row). It proves: sheet header hashes; Level columns against `tools/story/tc-layout.json`; TerritoryType col5 PlaceName likewise; TerritoryType Mount col17 / IntendedUse col9 / TerritoryIntendedUse [8,11] against all 369 rows of `travel/territories.json`; set<->territory round trip; EObj.Data unique; all 24 EObjName 風脈泉; 30 quest names equal Quest sheet and data/story; rule model (all-but-one rejects, other zones cannot open). Also: the builder re-run into scratch is byte-identical to `sb-currents.json`; patch unpacked in scratch is byte-identical to `stage/`, the checker passes there; `git apply --check` from the root OK (see the last line of the lane report). Not run: .NET, Python test suites, any client.
Column semantics not provable from sheets alone: TerritoryType col29 ExVersion and col32 AetherCurrentCompFlgSet are pinned only by the round trip and the 54/54 agreement with `config/travel/flight.json` (INFERRED naming, consistent).

## Shortest live measurement (OPEN items)
1. U-F1 (does the client honour per-current bits/set flags for 612-622): needs the six zones served (H1) first; then `flight current 2818128 7` (existing TESTAID, ACS 164) in 612 and watch for the aether-current notice and flight flag; then `flight canfly 1`. One zone, a few minutes.
2. Event id sent when a 風脈泉 (EObj 2007965 at Level 6846360) is used: log the first interaction packet with the eobj-interact probe once 612 NPC/EObj spawns exist.
3. ACS 164 ScreenImage for an SB zone completion: probe by value.

## Owner decisions (conservative defaults taken)
- D1 Serve the six SB territories in the travel catalog? Default: no (zones stay closed, ARR behaviour unchanged).
- D2 Per-current rule (INFERRED) vs a single milestone quest per zone (adaptation, e.g. the zone's MSQ quest)? Default: neither wired; data only. If the owner wants a milestone it is an adaptation (改編) and must be labelled so.
- D3 Who defines the 24 SB side quests (none of the lanes). Default: unowned gap.
