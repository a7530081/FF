# x-dt-1 FINAL (2026-12-12): Dawntrail main story slice 1 of 3, positions 1-42 (70396 前往未知的冒險 .. 70437 慈父之慮)

## Verdict
ready-data-only

The patch adds only inert data plus a checker. 0 quests are registered and all 42 stay OPEN. No game, client or server was involved.

## Codex version
None. work/codex/takeover2 has no x-dt-1 folder. work/codex/dt-base served only as a clue: it gives the same 125-id order, its names agree, and it was never used as a value. ../REVIEW.md listed nits only, with no must-fix item.

## Files the patch adds (FINAL/0001-e27-x-dt-1.patch, 14 new files, 0 deletions, sha256 9c0f3759...84e8e)
- data/original-client/quests/e27-x-dt-1/register.json (a copy is in FINAL/register.json), inventory.json, and 10 drafts: 70406, 70409, 70413, 70416, 70418, 70424, 70425, 70431, 70432, 70435 (.json)
- tools/original-client/quests/e27_x_dt_1/check.py, test_check.py

Changes from ../0001-e27-x-dt-1.patch:
- The data was regenerated with ../build_xdt1.py against the current tree. The output is identical except `head` (c8be4ac6 -> 54c880c4, the build commit).
- check.py and test_check.py were converted from CRLF to LF, so `git apply --whitespace=error` passes. Their content is unchanged.

## Hooks the integrator must add
None: the lane has no switch and no hooks.
- Optional: run `python -I -B -X utf8 tools/original-client/quests/e27_x_dt_1/test_check.py <root> <lane>` in the quest suite.
- The new tools/suite/map.json already maps the `data/original-client/quests/` prefix to the quest suites. The checker itself is not registered anywhere.

## Switch name
None.

## What it makes playable
0 after integration.
- The 10 drafts are not loadable.
- All 42 quests touch 11 territories that have no `data/original-client/npcs/<id>.json`: 962, 987, 1167, 1185, 1187, 1188, 1189, 1193, 1195, 1206, 1210.

What each still needs:
- **NPC data and serving for territories 1188, 1185, 1187 and 1189** (16, 16, 15 and 5 quests). With that data, 70413 了解佩魯佩魯族 (1185, 1187), 70424 拯救烏克・拉瑪特 (1188) and 70431 封之試煉 (1187) would pass the registration rule by data alone (`onlyTerritoryBlocked`). They still have unassigned scenes, so they need a live scene-dispatch measurement before leaving draft.
- **Scene dispatch measured live:** 28 quests are complete=false and 7 are inferred-order. The measurement is to talk to each accept NPC and target and record the scene id the client plays.
- **Closed capabilities:**
  - eobj-interact: 29 quests.
  - event-enemies: 70404, 70405, 70411, 70422 and 70429. BNpcName bindings are not authored.
  - emote: 70412 and 70421.
  - quest battle: QB 5068 (70419, no QuestBattle sheet row).
  - duties: CFC 826 叢林激流生息河岸 (70415), 824 通天絕壁沃克佐莫山 (70427) and 832 艷翼蛇鳥殲滅戰 (70430).
- **70409 hand-over of two event items** (2003479 羊駝絨, 2003485 毛絨斗篷): HEAD now has TradeMulti (OF_QUEST_TRADE_MULTI) for multi-item trades, but this quest has no trade-multi.json row. OPEN.
- **Reachability:** 70396 needs 70289 (the end of Endwalker) to be done, so a test grant is required.

Patch label: all 42 are 7.0. This is MEASURED, not INFERRED as ../STATUS.md says: catalogue/msq.json gives patch 7.0 with ScenarioTree keys T_VER700_01_01 .. T_VER700_02_22, which matches x-dt-3/CORRECTION-7x.md.

## Checks run
- `git apply --check --whitespace=error FINAL/0001-e27-x-dt-1.patch` from the repo root: OK. This was re-checked at the final HEAD; see the note at the end.
- Real applies in scratch, outside the repo:
  - Into a `git archive HEAD` tree: OK.
  - Into an empty repo: the files are identical to the builder output, modulo CRLF from the global autocrlf.
- `check.py D:/Download/remake <lane>`: `0 problem(s)`, on both the staged folder and the copy in the empty repo where the FINAL patch bytes were really applied.
- `test_check.py D:/Download/remake <lane>`: `52 checks passed` on the same two copies. 28 of the checks are negative mutations.
- Inertness:
  - A grep of src, work/original-client-run and tools for `e27-x-dt-1` / `e27_x_dt` found no reader.
  - No loader enumerates subfolders of data/original-client/quests. `TradeTable.Discover` reads only the fixed trade-multi.json.
- Not run: .NET, run-suites, tools/suite, the front, the client, any server.

## Conflicts with other lanes defining the same ids (register.json scan)
- c5-dt-duties: has duty records for 70415, 70419, 70427 and 70430 (CFC 826, 824, 832; QB 5068). This is complementary. x-dt-1 only inventories those quests and has no draft for them. If both lanes are integrated, duty facts come from c5-dt-duties.
- c5-dt-currents: names 70424 and 70431 with owner "x-dt-1". This is consistent and there is no redefinition.
- x-dt-2 starts at 70438 and x-dt-3 at 70480, so there is no overlap. c5-sb-optional lists 824 and 826 only as TerritoryType ids, not as these CFC ids.

**Final re-check (part of the checks run).**
At HEAD 1e7f4146 (HEAD moved during this pass: 26eea7f6 -> 54c880c4 -> 4dbd7f33 -> 1e7f4146), `git apply --check --whitespace=error` passes for this FINAL patch from the repo root. `git diff 26eea7f6 1e7f4146` shows no change under src/Reimagined.OriginalFront, src/Reimagined.Runs, the hooked or imported front files (event_flow, bridge_front, travel_flow, travel_packets, event_packets), or the data/tools inputs (data/original-client/{travel,items,quests,npcs,duties}, data/story, data/territories, tools/story). The scratch runs above therefore hold at that HEAD.
