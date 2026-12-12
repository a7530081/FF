# doh-CUL READY (2026-12-12)

**Verdict: ready-data-only** (13 quest definitions, all `enabled:false registered:false live:false`; `register.json` `registered: []`; inert; not claimed playable).

## Version chosen
Ours (unchanged bytes of the lane patch, reviewed). Codex version: none (no work/codex/takeover2/doh-CUL). Review (REVIEW.md "integrate" re-checked and extended):
- `git apply --check` OK at HEAD 147766fd; 16 new files, LF, no edits to shared files.
- inert: nothing reads `data/original-client/quests/e27-doh-CUL`; no switch.
- paths: `--root/--exd/--schema/--out` arguments; the install-folder defaults are the documented read-only locations (no user home path) - override already exists, so no change was needed.
- names verbatim: 13 of 13 quest names (data/story) and 249 (item, name) pairs in the quest files equal `items.json`; 10 random (seed 27) of the 119 (id, name) pairs read straight from the Item sheet: 10 of 10 verbatim (岩鹽, 血紅奇異果塔, 沙漠番紅花, 亞拉戈錫幣, ...); 7 dish names the lane REVIEW had not spot-checked (盜龍燻肉, 魚糕, ...) are inside those 249 pairs.
- tests assert: 207 checks incl. re-reading C# and sheets, 14 tests with 7 negatives that must fail on a copy of the data.

## Files the patch adds (16) - `FINAL/doh-CUL.patch`
- `data/original-client/quests/e27-doh-CUL/{65727,65807,65790,65791,65793,65794,65795,65796,65802,65803,65804,65805,65806}.json`, `register.json`
- `tools/e27-doh-cul/{doh_cul.py,test_doh_cul.py}`

## Hooks / switch
- Hooks the integrator must add: none in the patch. To register: gate `cul-class-not-modelled` (ClassJobIds CUL=15 + CategoryJobs 烹調師 = adapt-crafting-gathering HOOKS A1/A2), `guild-join-admits-no-class` (65727: Quest.ClassJobUnlock is 0, `guild-join-results.json` has no CUL), `hand-over-ignores-items` (HandOver removes nothing; needs adapt-crafting-gathering B2, inventory hand-over), `hq-dish-required` (65802-65806).
- Switch: none. Rule from the lane: move a quest into `registered` only when its file has `gateFree:true` and `doh_cul.py check` passes.
- TRIPWIRE: `doh_cul.py check` fails on purpose when ClassJobIds gains CUL (line "ClassJobIds now has a CUL entry: re-evaluate gate") or CategoryJobs lists 烹調師, i.e. after adapt-crafting-gathering A1/A2. Run it before those hooks.

## Quests it would make playable, and what each still needs
Playable after integration: **0**. 12 of 13 need only served capabilities ({guild-join, scene-zone-move, hand-over, cutscene}; 65806 additionally has cutscene scene 11, still in the set) but none is gate-free: all 13 `cul-class-not-modelled`; 65790-65806 additionally need a crafted dish held in the bag (crafting wire + Codex rules are default-off; 6 quests need a recipe 1-2 levels above the quest level: 65793, 65794, 65795, 65796, 65802, 65803 = OPEN lines of `check`); 65802-65806 want HQ dishes; 65794, 65802, 65806 have inferred scene order. Live measurements needed: NpcTrade window/answer for dishes and HQ, the 65727 acceptance gate and class grant, scene numbers for 65794/65802/65806, drop sources of 山羊肩肉 4766, 盜龍腿肉 4767, 水蜥尾肉 4769, 水牛里肌 4768, 碧企鵝蛋 4775.

## Checks run (scratch outside the repo; patch really applied in a fresh git repo; sources via `--root <repo>` read-only)
- `doh_cul.py check`: 207 passed, 0 failed, 6 open. `test_doh_cul.py`: 14 passed (46 s).
- `git apply --check` from repo root OK; all 11 doh-* FINAL patches applied in sequence in an empty scratch repo: no path collision.
- Not run: .NET, client, server, check_enemy_names (no enemy).

## Conflicts with other lanes
- Path collision: none.
- id overlap (data only): `adapt-crafting-gathering` stage1.json lists 65727/65807/65790/65791/65793 (65790: 楓糖漿 4849 x1 NQ_OR_HQ equal in both); its A-reg says to register the guild-join/talk pair 65727/65807 from the doh-CUL definitions: take them from here, register each id once. `side-lanoscea` lists 65727 in its register as a reference only (no definition file); loose register.json files of other lanes: none besides that
- Hook overlap: same A1/A2 as the other doh lanes.
- Housekeeping disclosure in STATUS.md (shared scratchpad) concerns scratch only, not the repo.
