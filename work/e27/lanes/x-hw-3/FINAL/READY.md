# x-hw-3 FINAL (2026-12-12, HEAD 26eea7f6)

## Verdict
ready-data-only. Review verdict "integrate", no fixes required. Inventory plus 3 inert drafts; nothing is registered.

## Version chosen
- Codex alternative (work/codex/takeover2/x-hw-3): none exists. Codex `hw-base` files were clues only (route order identical; `eleven-talks` dispatch note not adopted, as the lane STATUS says).
- Ours, unchanged in content. The FINAL patch is regenerated from the applied tree; the applied result is identical to the reviewed patch's (same 7 files, same bytes after applying).

## Files the patch adds (FINAL/x-hw-3.patch, LF, 7 new files, modifies nothing)
- data/original-client/quests/e27-x-hw-3/: 67187.json, 67188.json, 67189.json (drafts, `registered:false`, `enabled:false`, not loadable as a catalog), inventory.json, register.json (copy in FINAL/)
- tools/original-client/quests/e27_x_hw_3/: check.py, test_check.py

## Hooks the integrator must add
None. No HOOKS.md. The folder is inert (the checker asserts nothing under src/, work/original-client-run/ or tools/ names `e27-x-hw-3`).

## Switch
None.

## Playable after integration: 0
Slice 3 = 34 quests, positions 71-104 (67182 白鯨的傳說 ... 67768 星海的呼喚). What each group still needs:
- 67187 追尋乙太, 67188 迷失在地脈, 67189 雅・修朵拉: served capabilities and territories only; blocked by scene dispatch (scene-map complete=false; cutscene scenes unassigned). Need one live measurement each: accept NPC and every target, log which scene id the client plays per (actor, sequence), with 67186 granted as test grant. 67189 also has two hand-over items to one NPC while ClientQuests advances on the first trade.
- 67184, 67185, 67186, 67190: pass the lane rule once NPC data exists for 401, 419, 428 and 398 (`onlyTerritoryBlocked`).
- The rest: 18 territories without NPC data (31 quests), closed capabilities (eobj-interact, event-enemies, quest-battle, instance-duty, emote) for 20, scene dispatch open for 26.

## Checks run (patch really applied into a fresh scratch git dir outside the repo; repo root D:/Download/remake as data source)
- `git apply --check FINAL/x-hw-3.patch` from the repo root: OK.
- `check.py <repo> <lane folder>`: 0 problems. `test_check.py`: 33 checks passed (21 negative mutations).
- Names: the checker re-reads Quest, ENpcResident, TerritoryType, PlaceName from the TC sheets; independent compare of all 34 inventory names with data/story/quests projections: 0 mismatches.
- Not run: game, server, .NET (no code added), run-suites.sh.

## Conflicts with other lanes
- No other lane defines 67187-67189 or any slice quest. c5-hw-duties/register.json lists 67183, 67196, 67205 and 67768 only as duty clear-sequence references (quest credit for duties 37/31/38/90 etc.), not as quest definitions; compatible.
- Boundaries: x-hw-2 FINAL now ends at 67181 (position 70), x-hw-3 starts at 67182 (position 71); x-hw-4 starts at 67769.
