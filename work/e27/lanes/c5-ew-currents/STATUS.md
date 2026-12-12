# c5-ew-currents - Endwalker (曉月之終途, ExVersion 4) aether currents / flight unlock

Deliverable: `c5-ew-currents-0001.patch` (2 new files: `data/original-client/e27-ew-currents/ew-currents.json`, `check_ew_currents.py`), `register.json` (data, enabled=false), `build_ew_currents.py` (regenerates the json, read-only on sheets), `stage/` (patch content). `git apply --check` from repo root: OK (writes nothing). Same schema and method as sibling lanes c5-hw/sb/shb-currents (ONE rule set; the same checker shape).

Note: TerritoryType.ExVersion 4 = Endwalker (sets 20-25); ExVersion 5 sets 26-31 (1187-1192) are Dawntrail and are NOT in this lane (not covered by this data).

## Decisions
| item | decision | reason |
|---|---|---|
| 6 zones x (5 quest + 4 field) = 54 currents (30 quest, 24 field wells) | 接 (data, inert) | MEASURED: AetherCurrentCompFlgSet 20-25 -> territory 956 迷津, 957 薩維奈島, 958 加雷馬, 959 嘆息海, 961 厄爾庇斯, 960 天外天垓 (set 24 -> 961, set 25 -> 960, order verified); AetherCurrent.Quest; EObj.Data -> current; Level type 45, one per well. Names verbatim from PlaceName/Quest/EObjName (EObjName = 風脈泉). Quest names keep the sheet's leading blank. Slots have gaps in 958 and 961 (slots 7-9 empty), kept as sheet slot indexes. |
| Codex flight-currents.patch (CurrentFlight.cs, config/travel/flight.json edit) | 先留 | edits existing source; one rule set only: this lane = data, Codex = clue for the unlock rule. Checker confirms Codex native.json agrees for all 6 zones (current, quest, EObj, Level). |
| Server wiring (FlightSync/FlightZones/PlayerSetup 0x99F bits) | 先留 | existing flight code is milestone-based and only knows 369 ARR territories; 956-961 are NOT in travel/territories.json (MEASURED `inTravelCatalog369=false`), so `travel unlock-flight 956` has no entry. Integrator step. |
| Unlock rule | 要改 (proposal only) | proposed per-zone all-of (all 5 quest currents completed AND all 4 field wells attuned in that zone), replayed offline (96 cases: missing one, foreign-zone progress). OPEN for the client. |

## Switches
Default-off / inert: nothing reads the data; register.json enabled=false. No source, list or config edited.

## Evidence
- MEASURED (sheet rows; header sha256 in json `sheetHeaders`, re-derived by checker): set->territory (TerritoryType ExVersion col29 == 4, col32 == set), slot members/indexes, bit = current - 0x2B0000 (base from docs/original-client-play.md flight section, MEASURED-STATIC), quest id/name, EObj id, Level row + XYZ, mountAllowed true for all six. MountFlyingCondition rows {0:65536,1:65536,2:66060,3:65536}: only ARR set 19 has a sheet-linked milestone (66060); no sheet row names an EW milestone.
- MEASURED (data/story/msq/chain.json): the 6 MSQ quest currents have `unlocks: ['風脈泉']` (e.g. 69931 神之門, 69984 刻印的足跡) - consistent with the data.
- INFERRED: quest-lane ownership (text mention search over other lanes; mention is not definition).
- OPEN: all client behaviour (nothing ran live).

## Quest currents (which quests grant them; defined by another lane?)
- MSQ (in msq chain, decoded script present, none in definitions-e25c/d): 69984 刻印的足跡 (迷津; x-ew-3), 69952 微小的日常 (薩維奈島; x-ew-2), 69931 神之門 (加雷馬; x-ew-1, x-ew-2, xrev-曉月-a), 69943 尤里安傑的決心 (嘆息海; x-ew-2), 69973 帶來幸福的鳥 (厄爾庇斯; x-ew-3), 69999 你不是孤獨一人 (天外天垓; x-ew-3). Their x-ew patches mention the ids; ownership INFERRED, confirm in those lanes.
- 24 non-MSQ side quests (all have decoded scripts in data/story/quests/quests, none in msq chain or definitions-e25): 70016, 70020 (迷津), 70025, 70030 (薩維奈島), 70034, 70038 (加雷馬), 70043, 70047 (厄爾庇斯) are mentioned only as hunting-log records by open-hunting-log (mention, not a definition of the quest); 69856, 69865 (迷津), 69739, 69795 (薩維奈島), 69752, 69768 (加雷馬), 69776, 69777, 69789, 70052 (嘆息海), 69824, 69849 (厄爾庇斯), 69878, 69882, 69891, 69890 (天外天垓) no lane mentions. (Counts: 8 mentioned, 16 not; the zone column in ew-currents.json is authoritative.) None is defined by another lane: flight gate cannot complete until a quest-definition lane covers them.

## Ran
- `build_ew_currents.py` (python -I -B -X utf8) -> stage json (6 zones, 5+4 each).
- `git apply --check` OK. Checker in a scratch copy (tools/store + patch files + Codex native.json): 96 replay cases, sheets True, fails 0; mutating one Level id -> 2 fails (sheet + Codex compare), so both bite. Without sheets/Codex file they skip with a printed note.
- After integration: `python -I -B -X utf8 data/original-client/e27-ew-currents/check_ew_currents.py`.

## Shortest live measurement for open items
1. In 迷津 with 66060 done and a flying mount: attune 3 of 4 wells + finish 5 quest currents, test jump-to-fly; then the last one: does flight appear, immediately or only after InitZone/relog (decides whether PlayerSetup bits 0x99F/0xa2 must be re-sent live)?
2. Dump PlayerSetup aether bytes (0x99C/0x99F) after one quest current vs one well (bit = id - 0x2B0000 for EW).
3. Does a well interaction need the EObj spawned from our zone data (Level type 45 are the placements)?

## Owner decisions (conservative defaults taken)
- Unlock rule: per-zone all-of + 66060 mount gate (alternatives: milestone MSQ, flag) not chosen.
- Whether the 24 side quests must exist before flight opens (default yes; no shortcut, no invented definitions).
- Adding 956-961 to the travel catalog: not done.
