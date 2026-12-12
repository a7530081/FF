# c5-hw-currents (蒼天 Heavensward flight unlock: aether currents) - patch lane, main tree untouched

Labels: MEASURED (file:line / sheet row, re-read from local TC sheets), INFERRED, OPEN. Engineering data only; nothing was run in the client, no server, no game, no .NET.

## Delivered
- `c5-hw-currents-0001.patch` (git apply --check OK at current HEAD): 5 NEW files under `data/original-client/e27-hw-currents/`: `build_hw_currents.py` (read-only builder over tools/store/exdio.py), `hw-currents.json`, `check_hw_currents.py` (106 checks incl. offline replay), `register.json`, `HOOKS.md`.
- `stage/` = the same files unpacked (run with `REPO_ROOT=<repo>`). Inert: nothing in src/ or the front reads them. No switch is needed; every hook in HOOKS.md is default-off.

## Table content (MEASURED, sheets AetherCurrentCompFlgSet / AetherCurrent / EObj+EObjName / Level / Quest / TerritoryType / PlaceName; header hashes in hw-currents.json `source`)
| set | territory | quest currents | field currents |
|---|---|---|---|
| 1 | 397 庫爾札斯西部高地 | 67144 千年的背叛(MSQ), 67280, 67295, 67296, 67647 | 4 (2818053/55/57/58) |
| 2 | 398 德拉瓦尼亞山麓地 | 67153(MSQ), 67307, 67328, 67334, 67338 | 4 |
| 3 | 399 德拉瓦尼亞河谷地 | 67196(MSQ), 67472, 67481, 67499, 67502 | 4 |
| 4 | 400 德拉瓦尼亞雲海 | 67170(MSQ), 67355, 67359, 67365, 67371 | 4 |
| 5 | 401 阿巴拉提亞雲海 | 67183(MSQ), 67284, 67437, 67445, 67446 | 4 |
| 6 | 402 魔大陸阿濟茲拉 | 67204, 67200, 67201, 67202, 67203 (all MSQ) | 0 |
Totals 30 quest + 20 field. Every field current: exactly one EObj (name 風脈泉, verbatim EObjName), exactly one Level row in the whole sheet (type 45) inside its own territory, world XYZ in the json. TerritoryType.ExVersion 1 for all six; Quest.Expansion 1 for all 30.

## Decisions
| item | decision | reason |
|---|---|---|
| 1 HW current table (sets 1-6) | 接 (data) | re-derived from local sheets, equals travel/flight.json sets 1-6 and flight-e17.json sets 1-6 (checked), and equals Codex native.json coordinates (clue, compared only) |
| 2 ARR set 19 (17 ARR fields, 1 current) | 要改 (hook H1, not applied) | MEASURED: AetherCurrent 2818308 Quest=70058 (in data/story/msq/chain.json, shared branch, playable.json); MountFlyingCondition row 2 Quest=66060 (NOT in chain.json). Existing e17 milestone is 66060 so zone flight can never complete from project MSQ data. Same displayed name 超越幻想，究極武器 for both ids. Chosen version: Codex arr-flight finding (zone gate 70058, mount gate stays 66060) because both ids are re-read from the sheets here; Codex code/patch itself is NOT adopted (different base, its own config/travel/flight.json that this repo lacks). One rule set only |
| 3 per-zone "all slots done" unlock for sets 1-6 | 先留 (replay model only) | territories 397-402 are not in travel/territories.json and have no npcs/spawns (MEASURED: no files 397-402.json), so nothing can exercise it; no attuned-current persistence, no 風脈泉 interaction in the front |
| 4 Codex flight-currents patch (CurrentFlight.cs, 30 zones, 5 expansions) | 先留 | HW slice covered by data above; other expansions belong to their own lanes; its host hooks (attuned set, interaction, movement entry) do not exist here; its "R10 303 rows" were not needed and not read |
| 5 quest currents' quests | info | 10 are MSQ (x-hw-1: 67144; x-hw-2: 67153, 67170; x-hw-3: 67196, 67183, 67204, 67200-67203), found by text search in those lanes, all still unregistered/OPEN there. The other 20 (genres 113-120 side quests) are defined by NO lane and appear in no playable/definitions file; only decoded scripts data/story/quests/quests/<id>.json exist (all 30 present). Need a side-quest definition lane |
| 6 PlayerSetup aether-current bitmask / InitZone flag for sets 1-6 | 先留 | bit index for set rows is OPEN (docs/original-client-play.md U-F1) |

## What the server already has (MEASURED, docs/original-client-play.md E17 section + src/Reimagined.Runs/ClientTravel.cs)
OF_FLIGHT front + FlightUnlock: whole-set milestones only; flight-e17.json milestones has only set 19 -> 66060; other sets open via `travel unlock-flight` (ClientTravelState.FlightZones) or OF_FLIGHT_TEST_ZONES; never in duty; E14 travel data = 369 ARR maps, so HW zones are never open. Mount.FlyingCondition: the only quest in MountFlyingCondition is row 2 = 66060 (sheet), so INFERRED: every flying mount (351 per exe read) also needs 66060 in HW, in addition to the zone gate; e17 adaptation (b) makes the 503 packet claim 66060 complete once flight is open anywhere.

## Evidence labels
- MEASURED: all table values, set 19 facts, 66060/70058 chain membership, absence of 397-402 npcs/spawns/territories.
- INFERRED: that real HW flight needs every current of the zone (quest + field) attuned (community rule, not read from a local sheet); that Level type 45 is the EObj placement type (used the same way as Codex; unverified meaning); 66060 also gating HW mounts.
- OPEN: how the client attunes a 風脈泉 (interaction packet, event script of EObj cols 8/10/11 = 3/7/9524, unread), whether quest currents are auto-attuned on quest completion, PlayerSetup bit index per current/set, client flight gate in HW with only InitZone flag 0x10.

## Shortest live measurement
Needs a served HW zone first (a 397 territory + npcs). Then one login in 397 with OF_FLIGHT=1: (a) set the 503 bit for 66060 and InitZone flag 0x10, mount a flying mount and press jump: records whether the client flies without any PlayerSetup aether-current bits (answers the zone gate + mount gate in one step); (b) interact with the 風脈泉 at 402.0, 191.5, 561.4 and capture the event/ACS packets.

## Owner decisions (conservative default taken)
- D1: set 19 milestone 66060 -> 70058 (H1). Default: NOT applied; hook documented.
- D2: HW rule per zone = every quest + field current of that zone's set (faithful, default) vs. milestone adaptation (e.g. MSQ quest of the zone). Default: faithful, unwired.
- D3: keep the 20 field 風脈泉 interactions (no auto-attune). Default: keep.
- D4: who defines the 20 side quests (needed for faithful unlock). Default: nobody yet, HW flight stays closed.

## Ran
Builder (read-only on TC sheets), checker `OK 106 checks`, 2 mutation edits in a scratch copy (both FAIL as expected), `git apply --check` from repo root OK. Not run: .NET, Codex verify.py, game, any server, live client.
