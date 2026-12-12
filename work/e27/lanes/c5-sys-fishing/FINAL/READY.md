# READY: c5-sys-fishing (2026-12-12)

**Verdict: ready-data-only** (TC-sheet fishing-spot data + checker; no rule, no switch, no consumer).

**Version chosen:** ours. No work/codex/takeover2 version exists. Codex `proposals/systems/fishing.py` Cast rule: 要改, not adopted (bait compatibility and bite come from the caller, every Item[] treated as catchable although FishParameter IsHidden is set for some candidates, territory-only spot gate, wrong layer, test invents bait 100). Only its candidate source (FishingSpot territory + Item[0..9]) is taken, rebuilt from the sheets; Codex sample rows 2/3/4 match.
Scope note (WAVE5-SUMMARY): the lane STATUS default "fishing out of scope" is superseded by the owner decision "crafting/gathering/fishing as in the original, manual, server judges": fishing is in scope, waiting for packets. Data is accepted either way.

## Files in FINAL
- `c5-sys-fishing.patch` (regenerated against HEAD f61df076, 4 new files, `git apply --check` OK). No HOOKS.md (no hook exists).
- Change vs the lane's first patch (REVIEW nit fixed): `e27_fishing_data.py check` now reports an error when items.json has no usable rows instead of silently skipping the quest-fish name cross-check. CRLF kept. The duplicate `sys.path.insert` is harmless and left.

## Files the patch adds
- `data/original-client/e27-sys-fishing/spots.json` (329 placed FishingSpot rows, 11 quest fish, 232 baits, 41 FSH actions, OPEN list), `data/original-client/e27-sys-fishing/register.json` (enabled:false, switch null, consumers [])
- `work/original-client-run/e27_fishing_data.py` (build/check), `work/original-client-run/e27_fishing_replay_test.py` (9 tests)

## Hooks the integrator must add
None.

## Switch
None (data only). Optional: add `e27_fishing_replay_test.py` and `e27_fishing_data.py check` (env `E27_REPO` = repo root, reads the TC sheet folder) to the offline Python list.

## Playable after integration
0. Fishing needs the wire (cast/bite/hook/quit/catch), catch selection (bait-to-fish link, rates, weather/time windows: no local sheet has them), and 漁師 class switching (doh-FSH live question). Quest fish for doh-FSH 66644..66654 are listed (`questFish`) but not made obtainable. Shortest live measurement: TC client on loopback, 漁師 at territory 148 with 沙蠶 2585, press 拋竿 289 and log every client-to-server packet; the reply side needs exe static analysis of the fishing event handler.

## Checks run (scratch only)
- `git apply --check` OK; real apply in fresh scratch repo OK.
- `e27_fishing_data.py check` (E27_REPO = repo): `E27 FISHING DATA OK` (includes byte-identical regeneration from the TC sheets); `e27_fishing_replay_test.py`: 9 tests OK.
- Independent spot-check vs TC sheets (local_excel.py): 10 random spots' PlaceName text, 145 candidate item names (20 random spots), 5 bait names (Item col 9): 0 mismatches.
- Not run: client, host, .NET (no C#).

## Conflicts with other lanes
No path/id collision. Topic neighbours: doh-FSH (class quests; its `fish-acquisition` blocker is only informed by `questFish`), sys-gathering/wire-gathering (own the FSH tool/job-check hook; FSH not covered), adapt-crafting-gathering DESIGN section 6 lists fishing rules/packets as OPEN - consistent. No other register.json holds FishingSpot data.
