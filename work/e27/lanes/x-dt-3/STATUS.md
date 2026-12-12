# x-dt-3: Dawntrail (金曦/黃金遺產) main story, slice 3 of 3

Lane folder: work/e27/lanes/x-dt-3/. Patch: `x-dt-3-e27-definitions.patch` (18 NEW files, all under `data/original-client/quests/e27-x-dt-3/`; no existing file touched). `git apply --check` from the repo root at HEAD c8be4ac6: OK (MEASURED, wrote nothing).

## Result

| item | count |
|---|---|
| Quests in slice 3 (positions 85-125 of 125) | 41 (70480 前進永護塔頂層 ... 70909 迎向明日的路標) |
| Registered playable (register.json `quests`) | 0 |
| Inert drafts (served capabilities only: talk / cutscene / hand-over; no QB/duty) | 12: 70480, 70483, 70489, 70492, 70494, 70781, 70784, 70786, 70839, 70900, 70906, 70909 |
| OPEN with exact blocker (all 41 carry >=1 blocker) | 41 |

Why 0 registered: every one of the 41 quests uses at least one TerritoryType with no NPC data file in `data/original-client/npcs/` (highest served file is 1053.json; none of the 28 Dawntrail territories below exist there). That alone closes all 41. The 12 drafts are otherwise capability-clean but 8 of them also lack a complete scene dispatch (scene-map.json complete=false or inferred-order), and 4 (70480, 70483, 70839, 70909) are blocked only by the territory.

Blocker histogram: territory only 4; territory + scene dispatch inferred 1; territory + scene dispatch open 7; territory + closed capability 2; territory + scene inferred + closed capability 5; territory + scene open + closed capability 22. Closed capabilities (not in FrontServedCapabilities {guild-join, scene-zone-move, hand-over, cutscene}, ClientQuests.cs): eobj-interact 28 quests (4 of them area/PopRange-only: 70484, 70490, 70903, 70908), instance-duty 5, event-enemies 4, quest-battle 1, emote 1.

Duties / solo instances (instance-duty, all closed): 70481 (IC 93, IC 20096), 70495 (IC 95, IC 20095), 70782 (IC 100), 70840 (IC 101, IC 20100), 70907 (IC 102, IC 20104). Quest battle: 70785 QB 5081. Event enemies: 70486, 70487, 70842, 70902.

## Method (MEASURED)
- Order: Quest sheet rows with Expansion=5 (Dawntrail) and JournalGenre 13 (黃金遺產) or 14 (黃金遺產終章) that have a ScenarioTree row, sorted by (ScenarioTree Column6, row id) = 125 quests (100 + 25 by genre). Split 42/42/41; slice 3 = last 41. Same method and code path as x-dt-2 (build script is a copy with SLICE_NO=3). Asserted while building: no quest precedes one of its own PreviousQuests; the set equals the inMsq set of data/story/quests/quests (Expansion 5); only external prerequisite is 70289; order equals Codex `work/codex/dt-base/routes/main.json` (equalsCodexMainJson=true). Codex used as clue only; every name/level/previous/NPC name is re-read from the TC sheets (Quest, ENpcResident, TerritoryType, PlaceName) and asserted.
- Per-quest inventory (id, TC name, level, issuer/receiver and step-target NPCs with Level-row placement, territories, step kinds, capabilities, closed capabilities, duties/QB, scene-map status, blockers): `data/original-client/quests/e27-x-dt-3/inventory.json`, human table in `inventory.md` (same folder, also in the patch). Territory table: `territories.md`.
- Territory list (each: TerritoryType, bg, PlaceName; all NPC data NO, authority serves None): 1170 y6e1 金凰大堂; 1171 x6e1 地中天道秘密基地; 1185 y6t1 圖萊尤拉; 1186 x6t1 九號解決方案; 1189 y6f3 亞克特爾樹海; 1190 x6f1 夏勞尼荒野; 1191 x6f2 遺產之地; 1192 x6f3 憶想之地; 1199 x6d3 亞歷山德里亞; 1200 x6fa 永護塔頂層; 1202 x6fb 次元黃道; 1207 x6e2 後室; 1208 x6d2 創生設施; 1220 x6fa_event 永護塔頂層; 1221 x6fb_event 次元黃道; 1222 y6e2 深空天坑最深處; 1242 x6d6 玉韋亞瓦塔; 1244 ec063 夏勞尼荒野; 1254 x6d6_event 玉韋亞瓦塔; 1266 x6d7 永護塔底; 1268 x6e8 休息室; 1270 x6fd 王座大殿; 1274 x6e9 王座大殿; 1275 x6fd_event 王座大殿; 1292 x6d8 中央終端; 1295 x6fe 死亡滿溢之地; 1299 x6eb 倉庫棟10-29; 1312 x6fe_event 死亡滿溢之地. (28 rows; 1170/1171/1185/1186/1189-1191/1207/1222 etc. overlap with x-dt-2's list; the shared blocker is the same, record once at integration.)
- Overlap with other lanes: slices are disjoint (x-dt-2 = positions 43-84, 70438-70479). No duplicated quest ids.

## Switches
Everything is inert: register.json has `registered:false, enabled:false, live:false`; drafts have `enabled:false`; nothing in src/ or work/ reads `data/original-client/quests/e27-x-dt-3`. Not added to playable.json / definitions (shared lists untouched). No HOOKS.md needed (data lane).

## Checker
`data/original-client/quests/e27-x-dt-3/check_xdt3.py [--selftest]` (also runnable from the lane folder; env XDT3_ROOT overrides the repo root). Re-derives the slice from the TC sheets and checks names, levels, previous chains, NPC names, closed-capability consistency, territory claims against the npcs folder, inertness, no overlap with playable.json. Ran: `python -I -B -X utf8 check_xdt3.py --selftest` with XDT3_ROOT=D:/Download/remake: **0 failures, 8 planted mistakes caught**. Build: `build_xdt3.py <repo root> <out dir>` (read-only on the repo; output was written to a scratch dir outside the repo, then turned into the patch). Nothing else run: no game, server, dotnet, or run-suites.

## Labels
- MEASURED: names, levels, previous chains, NPC/Level placement, territory rows, step kinds (from data/story quest projections of the sheets), absence of npcs/<territory>.json, served-capability set (ClientQuests.cs FrontServedCapabilities).
- INFERRED: step kind -> capability mapping (eobj-interact for EObj/area targets, event-enemies for BNpcBase kill targets, emote from ToDo text, hand-over from trade script steps); scene dispatch where scene-map.json basis is inferred-order.
- OPEN (client needed): none of this was played; no row is a client result.

## OPEN items
1. All 28 Dawntrail territories lack NPC data (data/original-client/npcs/<id>.json). Shortest measurement: run the existing NPC-placement builder for one territory (e.g. 1186) and confirm the file; then recheck the 4 territory-only quests 70480, 70483, 70839, 70909 with the checker (they would become the first registrable ones, if scene dispatch is also accepted: all four are complete/speaker-join in scene-map.json).
2. CLOSED (corrected 2026-12-12, see CORRECTION-7x.md): the earlier claim that 7.1-7.3 main quests are missing from the installed TC data was wrong. 70909 is the 7.3 finale; the 125 quests are 100 (7.0) + 7 (7.1: 70780-70786) + 8 (7.2: 70835-70842) + 10 (7.3: 70900-70909). Slice 3 (70480-70909) covers the 7.0 tail and all of 7.1/7.2/7.3. No 7.4+ quest exists in the sheets.
3. Kill steps (70486, 70487, 70842, 70902) have BNpcBase only; no BNpcName binding; keep closed (AGENTS.md enemy-name rule).
4. 5 duties / solo instances and QB 5081 have no duty/QB data files in the project; closed.
5. Scene dispatch (which scene plays for which actor at which sequence) is not determined for 29 quests (scene-map.json complete=false) and only inferred-order for 6.
