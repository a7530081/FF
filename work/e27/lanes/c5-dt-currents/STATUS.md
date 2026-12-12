# c5-dt-currents - Dawntrail (金曦, TerritoryType.ExVersion 5) aether currents / flight unlock

Deliverable: `c5-dt-currents-0001.patch` (2 new files: `data/original-client/e27-dt-currents/dt-currents.json`, `check_dt_currents.py`), `register.json` (data, enabled=false), `build_dt_currents.py` (regenerates the json; read-only on sheets; same derivation and schema as c5-shb-currents / c5-sb-currents / c5-hw-currents), `stage/` (patch content). `git apply --check` from repo root: OK (writes nothing).

## Decisions
| item | decision | reason |
|---|---|---|
| 6 zones x (5 quest + 10 field) = 90 currents, 30 quests, 60 field wells (1187 奧闊帕恰山, 1188 克扎瑪烏卡濕地, 1189 亞克特爾樹海, 1190 夏勞尼荒野, 1191 遺產之地, 1192 憶想之地) | 接 (data, inert) | MEASURED: AetherCurrentCompFlgSet rows 26-31 -> territory (TerritoryType col29 ExVersion = 5, col32 = set row); AetherCurrent.Quest; EObj.Data -> current; Level (type 45, unique per zone/EObj, XYZ). Names verbatim from PlaceName/Quest/EObjName (EObjName = 風脈泉). Side-quest names keep the sheet's leading private-use glyph (U+E0BE) verbatim. |
| Codex flight-currents.patch (CurrentFlight.cs, config/travel/flight.json edit, optional 399-zone TravelCatalog) | 先留 | edits existing source; one rule set only: this lane = data, Codex = proposal for the unlock rule. Checker confirms Codex native.json agrees for all 6 zones (current, quest, EObj, Level). |
| Existing repo data | 接 (agrees) | `data/original-client/travel/flight-e17.json` sets 26-31 already list the same 15 current rows per zone in slot order; checker compares. Not edited. |
| Server wiring (FlightSync / FlightZones / PlayerSetup 0x99F bits) | 先留 | existing flight code is milestone-based and only knows 369 ARR territories; 1187-1192 are NOT in travel/territories.json (MEASURED, `inTravelCatalog369=false`), so `travel unlock-flight 1187` has no catalog entry. Integrator step. |
| Unlock rule | 要改 (proposal only) | per-zone all-of: 5 quest currents completed AND 10 field currents attuned in that zone, plus mount gate 66060 (replayed offline: 132 cases incl. missing-one and foreign-zone progress). OPEN for the original client. |

## Switches
Default-off / inert: nothing reads the data; `register.json` enabled=false, registered=false. No source, list or config edited.

## Evidence
- MEASURED (sheet rows; hashes in json `sheetHeaders`, re-derived by checker): set->territory, slot members/indexes, bit = current - 0x2B0000 (base: docs/original-client-play.md flight section, MEASURED-STATIC), quest id/name, EObj id, Level row and XYZ, `mountAllowed` true for all six, intendedUse 1 / pillion / canReturn flags.
- MEASURED: MountFlyingCondition rows {0:65536,1:65536,2:66060,3:65536}; no sheet row names a DT milestone. data/story/msq/chain.json marks the 6 MSQ currents (70431, 70424, 70445, 70461, 70480, 70494) with `unlocks: 風脈泉`.
- INFERRED: lane ownership of quest currents (text search of other lanes; a mention is not a definition).
- OPEN: all client behaviour (nothing was run in the client).

## Quest currents (which quests grant them; other lanes)
MSQ (decoded scripts in data/story, in msq chain, none in definitions-e25c/d): 70431 封之試煉 (1187; x-dt-1, xrev-黃金-a), 70424 拯救烏克・拉瑪特 (1188; x-dt-1), 70445 通往黃金鄉的道路 (1189; x-dt-2, xrev), 70461 因為我喜歡圖萊尤拉 (1190; x-dt-2), 70480 前進永護塔頂層 (1191; x-dt-3, x-dt-1 text), 70494 踏上永遠的旅途 (1192; x-dt-3).
The 24 non-MSQ quests (1187: 70575 70587 70583 70591; 1188: 70600 70617 70610 70621; 1189: 70630 70646 70639 70650; 1190: 70666 70674 70676 70680; 1191: 70689 70692 70695 70696; 1192: 70710 70712 70714 70715) are mentioned by NO other lane and are not in the msq chain or definitions-e25c/d: no lane defines them. All 30 have decoded scripts in data/story/quests/quests. The flight gate cannot complete until a quest-definition lane covers those 24 (no shortcut, no invented definitions). Codex's shared set 19 (zone 156, quest 70058) is out of scope.

## Ran
- `build_dt_currents.py` (python -I -B -X utf8) -> stage json.
- `git apply --check` OK; patch applied in a scratch dir outside the repo: checker 132 replay cases, sheets True, fails 0 (Codex native.json and flight-e17.json compared). Mutating one Level id makes it FAIL (2 fails), so sheet and Codex comparisons bite.
Command after integration: `python -I -B -X utf8 data/original-client/e27-dt-currents/check_dt_currents.py`.

## Shortest live measurement for unresolved items
1. In 奧闊帕恰山 with 66060 done and a flying mount: finish 5 quests + attune 9 of 10 wells -> jump-to-fly? Then the 10th: does flight appear, and only after InitZone/relog? (decides rule and whether PlayerSetup bits 0x99F/0xa2 must be sent live.)
2. Dump PlayerSetup aether-current bytes after one quest current vs one well (bit = id - 0x2B0000 for DT).
3. Does the well interaction need the EObj (Level type 45) spawned in our zone data?
4. DT territories have no flight-sync milestone and are outside the 369-zone catalog; confirm that adding 1187-1192 is needed before flight-state can return them.

## Owner decisions (conservative defaults taken)
- Unlock rule: Codex per-zone all-of AND 66060 mount gate; milestone-MSQ or flag alternatives not chosen.
- Whether the 24 non-MSQ quests must exist before DT flight opens (default yes).
- Whether to add 1187-1192 to the travel catalog (Codex 399-zone option) - not done.
