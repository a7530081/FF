# c5-shb-currents - Shadowbringers (ExVersion 3) aether currents / flight unlock

Deliverable: `c5-shb-currents-0001.patch` (2 new files: `data/original-client/e27-shb-currents/shb-currents.json`, `check_shb_currents.py`), `register.json` (data, enabled=false), `build_shb_currents.py` (regenerates the json, read-only on sheets), `stage/` (the patch content). `git apply --check` from repo root: OK (writes nothing).

## Decisions
| item | decision | reason |
|---|---|---|
| 6 zones x (5 quest + 4 field) = 54 currents, 30 quests, 24 field wells | 接 (data, inert) | MEASURED: AetherCurrentCompFlgSet sets 13-18 -> territory 813,815,816,814,817,818; AetherCurrent.Quest; EObj.Data -> current; Level (type 45, unique per zone). Names verbatim from PlaceName/Quest/EObjName (EObjName = 風脈泉). Quest names carry the sheet's leading blank, kept verbatim. |
| Codex flight-currents.patch (CurrentFlight.cs, config/travel/flight.json edit, optional 399-zone TravelCatalog) | 先留 | edits existing source; one rule set only: this lane gives data, Codex rule text is the proposal for the unlock rule. Checker confirms Codex native.json agrees for all 6 zones (current, quest, EObj, Level, XYZ). |
| Server wiring (FlightSync / FlightZones / PlayerSetup 0x99F bits) | 先留 | existing code is milestone-based and only knows 369 ARR territories; 813-818 are NOT in travel/territories.json (MEASURED, `inTravelCatalog369=false`), so `travel unlock-flight 813` has no catalog entry. Integrator step, see below. |
| Unlock rule | 要改 (proposal only) | proposed: zone opens when all 5 quest currents completed AND all 4 field currents attuned in that zone (Codex rule; replayed offline 96 cases incl. missing-one and foreign-zone progress). OPEN for the original client (see below). |

## Switches
Default-off / inert: nothing reads the data, `register.json` enabled=false, registered=false. No source, list or config edited.

## Evidence
- MEASURED (sheet rows, hashes in json `sheetHeaders`, re-derived by checker): set->territory (`TerritoryType` col32 == set row, ExVersion col29 == 3), slot members and slot indexes, bit = current - 0x2B0000 (0x2B0000 base: docs/original-client-play.md flight section / flight_packets, MEASURED-STATIC), quest id/name, EObj id, Level row and XYZ, `mountAllowed` true for all six.
- MEASURED: MountFlyingCondition rows {0:65536,1:65536,2:66060,3:65536}; only ARR set 19 has a sheet-linked milestone (66060). No sheet row names a ShB milestone.
- INFERRED: lane ownership of quest currents (text mention search over other lanes in `laneMentions`; mention is not definition).
- OPEN: everything about client behaviour.

## Quest currents (which quests grant them; other lanes)
MSQ (decoded script in data/story, in msq chain, none in definitions-e25c/d): 68840 通過束帶路！(雷克蘭德; no lane mentions it), 69157 我在這裡沉睡 (x-shb-3 patch, x-shb-2 text), 68856 美餐一頓 (x-shb-2), 69179 熄滅最後的光 (x-shb-3, also c5-sys-achievements), 68876 奇坦那神影洞 (x-shb-2), 69189 那個人的結局 (x-shb-3). The 24 non-MSQ quests (e.g. 68916, 68920-22, 68911, 69039/47/61, 68931/34/40/63, 68896/907, 69073/92, 68980, 69192, 69003/14, 69124/28-30) are mentioned only by c5-sys-beast-tribes (68980) and are NOT defined by any other lane: the flight gate cannot complete from them until a quest-definition lane (gap-data / sidequest) covers them. All 30 have decoded scripts in data/story/quests/quests.

## Ran
- `build_shb_currents.py` (python -I -B -X utf8, repo root-relative) -> stage json.
- `git apply --check` OK. Checker in a scratch copy (tools/store + patch files + native.json): 96 replay cases, sheets True, fails 0; mutating one Level id makes it FAIL (2 fails) so the sheet and Codex comparisons bite. Without Codex file/sheets they skip (printed).
Command after integration: `python -I -B -X utf8 data/original-client/e27-shb-currents/check_shb_currents.py`.

## Shortest live measurement for the open items
1. In 雷克蘭德 with 66060 done and a flying mount, attune 3 of 4 wells + finish 5 quests: does jump-to-fly work? Then the 4th: does flight appear, and is the change visible only after InitZone/relog? (decides rule and whether PlayerSetup bits 0x99F/0xa2 must be sent live.)
2. Dump PlayerSetup aether-current bytes (0x99C/0x99F) after completing one quest current vs. one well (checks bit = id - 0x2B0000 for ShB).
3. Does the well interaction need the EObj in the zone data we spawn (Level type 45 positions here are the placements)?

## Owner decisions (conservative defaults taken)
- Unlock rule: default is Codex's per-zone all-of AND 66060 mount gate; alternatives (milestone MSQ, flag) not chosen.
- Whether non-MSQ side quests (24) must be implemented before flight can open (default yes: no shortcut, no invented definitions).
- Whether to add 813-818 to the travel catalog (399-zone option in Codex) - not done.
