# x-ew-4 FINAL (2026-12-12, HEAD 26eea7f6)

## Verdict
ready-data-only. Review verdict "integrate"; the only nit (a D: sheet path in build_xew4.py) is in a lane-folder script that is not in the patch. Inventory plus 15 inert drafts; nothing is registered.

## Version chosen
- Codex alternative (work/codex/takeover2/x-ew-4): none exists. Ours, unchanged in content; FINAL patch regenerated from the applied tree (identical result to the reviewed patch).

## Files the patch adds (FINAL/x-ew-4.patch, LF, 18 new files, modifies nothing; all under data/original-client/quests/e27-x-ew-4/)
- Drafts (registered:false, enabled:false): 70071, 70131, 70134, 70136, 70206, 70207, 70214, 70273, 70279, 70280, 70281, 70282, 70283, 70285, 70287 (.json)
- inventory.json, register.json (copy in FINAL/), check_xew4.py

## Hooks the integrator must add
None. No HOOKS.md. Inert: register.json `quests` is empty.

## Switch
None.

## Playable after integration: 0
Slice 4 of the Endwalker main story = 38 quests, positions 118-155, 70071 弗里多拉的決斷 ... 70289 邁向明日的一步, all Lv90. All 38 OPEN with exact blockers:
- None of the 37 territories used has `data/original-client/npcs/<id>.json` (963 拉札漢 16 quests, 958 加雷馬 11, 962 舊薩雷安 7, 959 嘆息海 6, 957, 1162, 819 five each); this is the gate for every quest.
- 70206 and 70287 are blocked by territory alone (scene dispatch determined, basis speaker-join).
- Level: the characters are capped at 50 in the playable.json builder filter and quests are Lv90, so even after NPC data exists a Lv90 character is needed (the front checks mirror.level only).
- 15 quests are drafts using only already-served capabilities; each still needs the NPC data and one live scene-dispatch check.

## Checks run (patch really applied into a fresh scratch git dir outside the repo)
- `git apply --check FINAL/x-ew-4.patch` from the repo root: OK.
- `check_xew4.py` (env XEW4_ROOT=D:/Download/remake when run from scratch; in the repo it needs no env): 0 failures; `--selftest`: 9 planted mistakes caught.
- Names: the checker re-derives name/level/previous/order from the Quest sheet (hash-pinned in tools/story/tc-layout.json); independent compare of all 38 inventory names with data/story/quests projections: 0 mismatches.
- Not run: game, server, .NET, run-suites.sh.

## Conflicts with other lanes
- No other lane defines these 15 draft ids. Other lanes mention some ids only as references: c5-ew-duties (70071 and 70283 as previous-quest links of 70128 and 70284), c5-ew-optional (70136, 70214 as prerequisites), c5-sys-achievements (70136, 70214, 70279 as achievement/unlock data), c5-dt-jobs (70287 as a completion gate, questId). All are references, none redefines a quest; compatible.
- Boundary with x-ew-3: x-ew-3 ends at 70070 (position 117), x-ew-4 starts at 70071 (position 118). Slices 39/39/39/38 tile 155 with x-ew-1/2.
