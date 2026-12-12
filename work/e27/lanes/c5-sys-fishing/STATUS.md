# Lane c5-sys-fishing (釣魚) - STATUS

Date 2026-12-12. Patch lane, HEAD 63e94e35. The only file written in the main tree is this lane folder. Nothing was run in the game or on a server, and no client behaviour is claimed.
Labels: MEASURED (TC sheet row or file:line), INFERRED, OPEN.

## Deliverable
- `c5-sys-fishing.patch` adds 4 NEW files only. `git apply --check` from the repo root returned OK.
  - `data/original-client/e27-sys-fishing/spots.json`: sheet-built data. It has:
    - 329 placed FishingSpot rows with territory, PlaceName id/text and candidate item ids/names;
    - an index of 11 quest fish;
    - 232 bait rows (the sheet has 244; rows with Item 0 are dropped);
    - 41 FSH player actions;
    - the OPEN list.
  - `data/original-client/e27-sys-fishing/register.json`: enabled:false, no switch, consumers [], and the Codex decision.
  - `work/original-client-run/e27_fishing_data.py`: `build` regenerates spots.json from the TC sheets, `check` checks it offline.
  - `work/original-client-run/e27_fishing_replay_test.py`: 9 unittest cases.
- No HOOKS.md, because no code hook is needed or proposed. Nothing in src/ or the front reads the data.
- Switches: none. The deliverable is data only and stays inert. No host `.cs` was added, because a new file under `src/Reimagined.OriginalFront/E27/` would be compiled into the main csproj.

## Decisions
| # | Item | Decision | Reason |
|---|---|---|---|
| 1 | Codex candidate source: FishingSpot TerritoryType + Item[0..9] | 接 (as data) | Re-read from the TC sheets and checked against the R10 header hash. Codex sample rows 2/3/4 match exactly (test_codex_sample_replay). |
| 2 | Codex `Cast` cast/reel/cancel rule (`proposals/systems/fishing.py`) | 要改 | (a) `compatible` bait and `bite_confirmed` come from the caller, and no local sheet supplies them. (b) Every Item[] is treated as catchable, but Item[] carries no per-fish condition. FishParameter IsHidden (col 8, meaning INFERRED) is true for some candidates, e.g. row 214 = item 7705 in spot 2 (MEASURED value). Codex's own row (`work/codex/systems/task25-coverage.md:20` → `map.md:18`) says not to set a bite rate without evidence. (c) The spot gate is territory-only. (d) It is in the wrong layer: rules belong in the .NET host, so there must be one rule set, and Python is limited to packets and replay. (e) Its test invents bait id 100. The rule is not adopted; only #1 is taken. |
| 3 | Host/front wiring (cast, bite, hook, quit, catch delivery) | 先留 | No `docs/original-client-*-packets.md` describes a fishing packet. The event handler-id table (event-packets.md §4) has no fishing type. The only documented pieces are item delivery 835 and chat 488 (inventory-packets.md §4.5), and those are the generic loot path, not fishing. |
| 4 | Catch selection: bite rate, hook, tug, weather/time windows, bait compatibility | 先留 (OPEN) | FishingBaitParameter has only an Item column (MEASURED). There is no bait-to-fish link and no rate in FishParameter or FishingSpot. Inventing values is not allowed, so content stays closed. |
| 5 | FishParameter.FishingSpot as a membership gate | 先留 | It is not one. Item 4870 has FishParameter spot 36 but appears in 9 placed spots (MEASURED, spots.json questFish). It is kept as information only. |

There is only one version. Running `grep -rl -i "釣|Fishing|FishingSpot|FishParameter" work/e27/lanes` with no head limit found these lanes: doh-FSH, doh-CRP/CUL/GSM/WVR, wire-gathering, c5-sys-achievements, c5-sys-beast-tribes and xrev-紅蓮-b/黃金-b. None has fishing rules or FishingSpot data. wire-gathering says FSH is not covered, and xrev-紅蓮-b only reviews spearfishing notebook rows. The opcode table has no fishing opcode name, which I checked by grepping `opcodes-tc-7.3.json` for fish with Blowfish excluded. The only gathering-family name it has is GatheringLog 936, name only, layout OPEN. `doh-FSH` (漁師 class quests) lists `fish-acquisition` as a blocker for 66644..66654. This lane's `questFish` shows where each fish is listed, but does not make the fish obtainable. `sys-gathering` owns the FSH tool/job-check hook, so it is not repeated here.

## Evidence
- MEASURED, TC sheets read through tools/job_audit/local_excel.py:
  - Header hashes equal the R10 schema `header_sha256`: FishingSpot 548f9319…, FishParameter de72a054…, FishingBaitParameter f899a382…, Action 94c1bd09…. Hashes are stored in spots.json.
  - Each used column index matches the R10 field name, and the builder fails otherwise.
- MEASURED row counts:
  - FishingSpot has 493 rows. 329 are placed, meaning TerritoryType ≠ 0 with at least one Item. 164 are unplaced or empty: 0, 1, 147-154, 334-336 and 10000+.
  - Codex reports 492 because its reader drops key 0.
  - Row 1 has TerritoryType 0 and PlaceName 0 but still lists 4776 etc. It is excluded.
- MEASURED: spot 2 is territory 148 葉脈水系 with candidates 4925 小龍蝦 … 7705 外科醫生. Names are verbatim from the Item and PlaceName sheets.
- MEASURED: the quest-to-fish ids for 66644..66654 occur in `data/story/quests/quests/<id>.json` (grep, and the checker re-verifies). Names match `data/original-client/items/items.json`.
- MEASURED: FSH player actions come from Action rows with ClassJob=18 and IsPlayerAction, for example 289 拋竿, 296 提鉤, 288 選餌 and 299 中斷. ClassJob 18 = 漁師.
- INFERRED: the meanings of column names come from the community schema (R10 `schema_semantics_are_community_inferences: true`). Item, TerritoryType and PlaceName were resolved against real values. GatheringLevel, FishingSpotCategory and X/Z/Radius were not, and are stored raw (`xzRadiusRaw`). No distance rule uses them.
- OPEN: all fishing wire, catch selection and conditions (see #3 and #4, and the `open` list in spots.json).

## What I ran
- In a scratch mirror outside the repo: `e27_fishing_data.py build` and `check` with venv python `-I -B -X utf8` and E27_REPO=repo. Result: OK, and spots.json is byte-identical to a fresh build.
- `git apply --check work/e27/lanes/c5-sys-fishing/c5-sys-fishing.patch` from the repo root: OK.
- `git apply` into an empty scratch dir, then `e27_fishing_replay_test.py`: 9 tests OK. `check`: OK.
- Not run: .NET (no C# was touched), run-suites.sh, the game, any server.

## Shortest live measurement for the open items
With the TC client connected to the loopback server, use a 漁師 character at territory 148 near 葉脈水系 holding 沙蠶 2585 (the doh-FSH 66643 reward). Press 拋竿 289 and log every client-to-server packet: the ActionRequest form and any EventStart/ClientTrigger. The server replies with nothing.
- Prerequisite: switching to 漁師 is itself OPEN (doh-FSH live question 2), so this capture depends on it.
- That capture gives the request side and the handler-id type the client expects.
- The capture alone cannot give the reply side (EventStart/EventPlay scene for the fishing handler, and the bite/hook ACS). That needs exe static analysis of the fishing event handler, the same method as event-packets.md §1, before any reply is sent.
- Catch tables (bait compatibility, rates, windows) cannot be measured offline. They would need a sourced reference, such as a web database with the source recorded, or they remain closed.

## Owner decisions (conservative default taken: closed)
1. Whether fishing or FSH is in scope at all. `docs/original-client-features.md:193` says it is out of scope for V3.1 priority, and the 2.0 class-quest coverage has no FSH file. Default: out of scope, data only.
2. If it is opened, should catches be automatic (in line with the automatic-combat rule) or manual through hook timing? Default: undecided, nothing wired.
3. Whether an external catch database (bait/rate/window) may be used as a recorded reference, since no local sheet has these values. Default: no values invented, content closed.
