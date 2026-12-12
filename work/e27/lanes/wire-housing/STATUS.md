# wire-housing lane STATUS (2026-12-12, base HEAD 63e94e35)

Patch lane. Nothing in the main tree was changed outside this folder. Not run in the client and not run against a live host.

## Deliverables

- `wire-housing.patch`: 4 NEW files, 571 lines. `git apply --check` from the repo root: OK (also `--stat`: only these 4 files).
  - `src/Reimagined.OriginalFront/E27/HousingHost.cs`: `HousingHost` (switch, tables, Resolve/Handle through the existing `RoomWarpPorts`) and `HousingChecks` (self check, 16 cases).
  - `work/original-client-run/e27_housing_front.py`: Talk 766 tap that sends `{"type":"housing-warp","warpRow","handler","target","targetType"}`.
  - `work/original-client-run/e27_housing_replay_check.py`: offline replay. It runs the bridge path too when the hooks are applied.
  - `work/original-client-run/e27_housing_check_data.py`: re-measures every row, name and point against the TC sheets, warps.json and markers.
- `HOOKS.md`: 3 Program.cs lines and 2 bridge_front.py lines (H3 optional), all one line each.
- `apply_hooks_to_copy.py`: applies those hook lines by anchor to a COPY (`python apply_hooks_to_copy.py <copy-root>`). It asserts that each anchor is unique.
- `harness-Program.cs.txt` / `harness-Harness.csproj.txt`: the scratch console that ran `HousingChecks` and the Python replay lines.

## Switches

- `OF_HOUSING=1` is the only switch, off by default. It is the name sys-housing proposed (systems-wiring.md pack 1); this lane does not depend on the sys-housing patch.
- Unset: the host field is null and the front returns at once. Inert until the HOOKS.md lines are added. Even with the patch applied, the new .cs file compiles into OriginalFront (SDK glob) but has no caller.
- Front on with host off: the message is ignored, because the Program.cs message switch has no default arm.

## Decision table (host, both sides on)

| Click (Warp row = Talk handler) | Where | Host answer | Moves? |
|---|---|---|---|
| 131148 enter house (要進入這間房屋嗎？) | housing area 339/340/341/641/979 | refused `house-interior-open` | no |
| 131148 | elsewhere | refused `not-in-housing-area` (the front does not send it) | no |
| 131149 exit house (要離開這間房屋嗎？) | interior (38 rows) | refused `house-exit-open` | no |
| 131160 雷雷納斯 (129) -> 339 海霧村 | 129, within 8 m, 66750 海霧村的碧海屋 done, 339 served | accepted; arrival via Bridge.ArriveTravel at PopRange 4664433 (-64.066, 2.066, 93.610) yaw -3.1416 | yes (ArriveTravel refuses: 339 is not served today) |
| 131160 | missing quest / combat / zone pending / duty / death / mounted / wrong territory / too far / 339 not served | refused with that reason | no |
| 131150 船夫 (148) -> 340, 131162 艾芙莉・斯帕羅 (131) -> 341 (66749), 131395 托梅林 (418) -> 979 (67783) | holder territory | the state checks run, then refused `destination-point-open` | no |
| any other row | - | `unknown-housing-warp` (the front does not send it) | no |

Claim, purchase, furnishing, storage and estate persistence are not wired. None of their packets is documented locally, so they stay closed. No state is kept; no gil or inventory is touched.

## Evidence

MEASURED: re-measured by e27_housing_check_data.py, 17/17. EXH hashes are printed by the checker.
- TerritoryType (EXH 374b7abf...): TerritoryIntendedUse 13 = {339 s1h1, 340 f1h1, 341 w1h1, 641 e1h1, 979 r1h1}. PlaceName (6814b0a4...) names are 海霧村 / 薰衣草苗圃 / 高腳孤丘 / 白銀鄉 / 穹頂皓天. TerritoryIntendedUse 14 = the 38 interior rows in HousingHost.Interiors; 1249..1251 (h1i1..h1i3) have PlaceName 0 and stay unnamed.
- Warp (fbbf5ecb...) / WarpLogic (b5ecb13d...):
  - 131148: WarpLogic 6 WarpHousingEnterHouse, question 要進入這間房屋嗎？
  - 131149: WarpLogic 7 WarpHousingExitHouse, question 要離開這間房屋嗎？
  - Both have TerritoryType 0 and PopRange 0.
  - The decoded scripts data/story/scenes/system/warp_warphousing{enter,exit}house.json have only IsAcceptEvent returning true, with `scenes: []`.
- Warp to ward rows (destination territory, PopRange, WarpCondition): 131160 (339, 4664433, 25), 131150 (340, 4549235, 1), 131162 (341, 4656744, 26), 131395 (979, 8901544, 51). WarpCondition (d5f730a0...) RequiredQuest1 for those conditions: 25 = 66750, 26 = 66749, 51 = 67783, 1 = none. Quest names (bda1e52b...): 66750 海霧村的碧海屋, 66749 高腳孤丘的奢華屋, 67783 絕命怒嚎.
- Ward-warp holders, from data/original-client/travel/warps.json and ENpcResident (9e6c5161...):
  - 1000868 雷雷納斯: territory 129, instance 2470161
  - 1005656 船夫: territory 148, instance 4506682
  - 1007999 艾芙莉・斯帕羅: territory 131, instance 4665779
  - 1031682 托梅林: territory 418, instance 8141157, subtype `level-row-holder`
  - Positions as in the host table. 131148/131149 have no holder in warps.json.
- Mist arrival point: state/conversion-cache/territories/s1h1/scene/markers.json (read only, sha256 89f958be...), PopRange 4664433 at (-64.06637, 2.066447, 93.60965), yaw atan2(m8, m10) = -3.1416. The yaw uses the same rule as build_room_warps.py. The point is not in the Level sheet.
- Packets: C2S Talk 766 (16 B, u64 target, u32 handler, u32 0) is from docs/original-client-event-packets.md section 3. The front decodes it as event_packets.decode_client does (checked). That section also says an unrouted Warp handler is answered with 721 + 177 by the existing flow; the bridge replay confirms the switch does not change those bytes.
- No housing opcode is decoded locally (inventory-packets.md:246, travel-packets.md:72).

INFERRED:
- A house door or ward NPC click arrives as Talk 766 naming the Warp row as handler. This is measured for room doors and ENpcs only (room_warp.py text).
- Moving the character is the whole effect of a ward warp.
- The 8 m range and state guards copy RoomWarpHost (implementation_choice).
- HousingIndoorTerritory.Unknown0 0/1/2 = plot size is noted only and not used.

OPEN (closed in code):
- house -> plot/ward/size mapping, interior zone-in and entry point, exit point
- ward instance number on a housing-area zone-in, and whether the client accepts a plain zone into 339
- 340/341/979 PopRange points: those scenes are not baked; only s1h1 markers exist
- HousingLandSet row -> area mapping (5 rows x 60 plots, PlotSize 0/1/2, InitialPrice measured, unused)
- claim/purchase/furnish/storage packets, the question window (Warp.Question) and estate persistence

## Exactly what I ran (scratch only: C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/wh)

1. `git archive HEAD src tools/job_audit data/original-client work/original-client-run tools/original-client` was extracted into scratch `tree/` (a git repo). The 4 files were written there, then copied to `hooked/`, and the HOOKS lines were applied with apply_hooks_to_copy.py.
2. .NET (work/engine_route/dotnet, DOTNET_CLI_HOME/NUGET_PACKAGES as required, MSBuildEnableWorkloadResolver=false, -m:1, private --artifacts-path):
   - The harness was built against the unhooked tree and against the hooked tree (Program.cs with H1-H3). Both builds: 0 warnings, 0 errors (TreatWarningsAsErrors).
   - Each harness ran HousingChecks plus the 6 replay lines the Python front produced: 24 pass, 0 fail on each.
3. Python (venv, -I -B -X utf8):
   - e27_housing_replay_check.py: 20/20 unhooked (bridge path SKIP), 22/22 hooked. The bridge path covers 6 client packets, byte-identical off and on, and one housing-warp per click.
   - e27_housing_check_data.py: 17/17, with MARKERS pointed at the real read-only markers file. Without the file, that check is a SKIP.
   - test_room_warp.py in the hooked and unhooked trees: the same 40 pass / 1 fail. The 1 fail is the `--check` builder step, which needs state/ files absent in scratch, so it comes from the environment, not from the hooks.
   - test_event_flow.py could not run in scratch: it needs docs/MASTER-SPEC-V3.1.md.
4. `git apply --check` (and `--stat`) of wire-housing.patch from the repo root: OK. A round-trip apply into an empty repo matches the authored files (line endings aside).

Not run: the whole OriginalFront self-test with H3 (it needs the full data tree), work/e14/run-suites.sh, the client, any server.

## Shortest live measurements for the OPEN items

1. Run with OF_HOUSING=1 OF_EVENTS on and the hooks applied, standing at 雷雷納斯 (129) with 66750 done. Talk once and record the bridge log: the 766 handler (expected 131160), the HOUSING line and the host reason. This settles the click form. Then serve 339 (territory data) and repeat to see whether the client accepts the zone-in and where it puts the character.
2. Inside 339, click any house entrance. Log the 766 target/handler (expected 131148) and the target type. This settles whether the door sends 766 and which object id it names. The interior zone-in needs packet evidence that only an original server session would show, so it stays OPEN.
3. For 340/341/979: bake the f1h1 / w1h1 / r1h1 scene markers with the existing conversion tool (not a rescan), then fill the three points and rerun e27_housing_check_data.py.

## Overlaps

- sys-housing (tools/systems_pack/housing, not in HEAD): its rules for claim/place/retrieve are not reproduced and not required here. The switch name is shared, so both can be integrated together.
- room_warp / RoomWarpHost (OF_ROOM_WARP): room-warps.json has none of the 6 housing rows (MEASURED by grep), so no click is handled twice. This lane reuses its RoomWarpPorts/RoomWarpState types unchanged.
- No other lane's register.json or patch names 131148/131149/131150/131160/131162/131395 (grep).
