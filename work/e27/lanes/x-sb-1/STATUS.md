# E27 lane x-sb-1: Stormblood (紅蓮解放者) main story, slice 1 of 4 (positions 1-41, 67982 跨越長城 .. 68016 失去鬥志的協助者)

ENGINEERING DATA AND CHECKS ONLY. Nothing was played in the original client; no game, server or listener was started; no git write. Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN. HEAD at check time: 35acaefa (earlier checks f353b0fe, 31931bf2).

## 1. Result

| item | count |
|---|---|
| quests in slice | 41 (positions 1-41 of 162; slice 2 = x-sb-2 starts at 68217, position 42, MEASURED from its STATUS.md) |
| resolved (registered in `register.json` `quests[]`) | **0** |
| open (in `notRegistered[]` with exact blockers) | **41** |
| draft definition files written (served capabilities only, no untyped/kill/battle/duty step, scratch scene map mappedForPlay), NOT registered | **13**: Lv60 67984, 67985, 67986, 67988, 67990, 67992, 67997, 68171 (blocker: territory only); Lv61-62 67998, 68003, 68006, 68007, 68013 (territory + quest-exp-table). Each has `<id>.json` (playable-entry shape) and `scenes/<id>.json` |
| blocked by an unserved territory | 40 (all except 68004) |
| closed capability tokens | eobj-interact 9, event-enemies 4, quest-battle 3, instance-duty 1 |
| untyped steps (special listener 5020000/5010000 with no QB/duty) | 11 steps in 7 quests |
| Lv61-62 quests above quest-exp.json (levels 1..60) | 19 |
| proposals (not registered) | 1: 68004 訴說多瑪的人 seq-2 speaker binding |

Why zero: every quest except 68004 touches a territory with no `data/original-client/npcs/<T>.json` (612/613/620/628/635/639 fields and towns, 659/665/670/680/1142 instances). 68004 (Lv61, 128 -> 156 -> 351, talk only, all 5 ENpcs placed in npcs/128, 156, 351) is the only territory-clean quest, but:
- its seq 2 (talk to 寶明 / 寶山 / 緋桐, qty 3) has no completing scene mapping: the repo's own mapper (work/lane-scenes/build_scenes.build_one, run in scratch) aligns 寶明->9, 寶山->10, 緋桐->11 at `order-dp`, which contradicts the speaker keys (scenes 6/7 HOMEI, 8/9 HOZAN, 10/11 HIGIRI; data/story/scenes/68004.json). HIGIRI -> 緋桐 is MEASURED elsewhere (R3 reward-scene join in 67011 and 67135). HOMEI and HOZAN have no data join in any local scene file (searched all 5270 data/story/scenes/*.json; 69417 uses the other key HOUZAN for 寶山). HOMEI->寶明 and HOZAN->寶山 are INFERRED (romanisation only), and which scene of each pair is the counting talk is OPEN.
- no scene-map file `data/original-client/quests/scenes/68004.json` exists;
- Lv61 is above `quest-exp.json` (levels 1..60); `QuestExpTable.Original` clamps the level (src/Reimagined.Runs/ClientQuests.cs:271), so its reward EXP would be the Lv60 value;
- its predecessor 68003 is territory-blocked (612), so it would need a test grant.

## 2. Order and slice (MEASURED)

- Set: Quest sheet rows with JournalGenre 6 (紅蓮解放者, 122 rows) or 7 (解放戰爭戰後, 40 rows), Expansion 2: **162**. Order: topological on PreviousQuest[0..2] (join all/any from data/story records), ties by ScenarioTree orderKey. The order key is strictly increasing along the result (asserted). Only external predecessor: 67895 命運的止境 (3.x).
- Joins inside slice 1: 67993 needs 68490+68491 (all), 67997 needs 67990+67996 (all; two branches from 67986), 68174 needs 68171+68172+68173 (all). Next join (68017 <- 68215/68217/68489) is in slice 2.
- Slice rule: 4 consecutive slices of ceil(162/4)=41 (last slice 39). Slice 1 = positions 1-41. 68016 is the boundary quest (its successors 68217/68489/68215 open slice 2).
- Codex cross-check: work/codex/sb-base/routes/main.json first 41 ids are identical in order (MEASURED). Codex names here are only clues; all names in the patch come from the generator reading the TC sheets and are re-checked by `check.py --sheets`.

## 3. Patch

`x-sb-1.patch` (sha256 3f07221877d54f720abd865b574341b2f9db5569d5a495f15afe7a135b70b033): 30 NEW files, all under `data/original-client/quests/e27-x-sb-1/`; modifies nothing.

| file | content |
|---|---|
| `register.json` | `scope` (rule, 162 total, 41 ids, boundary), `served` (territories = npcs files, capabilities), `quests: []`, `notRegistered[41]` (blockerKinds + blockers; the 13 drafts also carry `definitionFile` and `sceneMapFile`), `unservedTerritories[11]` with TerritoryType rows, `servedTerritoriesUsed[5]`, `proposals[1]` (68004), `merge` |
| `inventory.json` | per quest: station, id, TC name, nativeId, level, genre, previous/join, issuer/receiver (ENpc id, name, territory, Level row), steps (seq, type, alsoTypes, ToDo texts and qty, targets with kind/id/name/territory/Level row, present-actor count, kill rows with BNpcBase/Level ids and displayName OPEN, raw listeners for untyped steps), territories with their use, cutscene ids, quest battles, instances (CFC), capability tokens, scene-map readiness from the scratch mapper run |
| `<id>.json` x13 | draft definitions in the playable.json entry shape: a port of `plan()` from work/e25d/tools/build_playable_e25d.py. `sceneDispatch`, `clientEvidenceComplete` and `routeOrder` are null because their sources (index-quests.json, chain.json) cover ARR only. `groups` is `msq:stormblood`. `e27` = {registered false, gatesAtSource (the blockers), needsTestGrant (previous quests), station} |
| `scenes/<id>.json` x13 | the scene map of each draft from the repo's own mapper (work/lane-scenes/build_scenes.build_one, alignment INFERRED, all `mappedForPlay`) |
| `check.py` | read-only checker: `check.py [--root R] [--lane DIR] [--sheets]`, exit 0/1/2 |
| `test_check.py` | 12 plain-assert cases (11 negative mutations), plus 3 more with `--sheets` (2 negative) |

**Switches / inertness:** no switch is added and the folder is inert.
- MEASURED by check.py: nothing under src/ or work/original-client-run names `e27-x-sb-1`.
- MEASURED by grep: there is no recursive enumeration in src/Reimagined.{Runs,Server,OriginalFront} or work/original-client-run/*.py (`AllDirectories`, `rglob`, `os.walk`, `**` glob: no hits).
- CITED from msq2x-21-23: QuestCatalog/QuestPlans read playable.json and SceneDocs reads `quests/scenes/<id>.json`.

**Drafts are not registered.** To open one later:
1. Serve its territory: add `npcs/<T>.json` for 635/612/620/628/613.
2. Add quest-exp rows for Lv61-62 where needed.
3. Append the draft to playable.json, copy its scene map to `quests/scenes/`, and set `order`.
4. Grant or open its predecessors.
5. Rerun check.py.

**Overlaps (MEASURED, grep of every work/e27/lanes/*/*.patch and register.json for the 41 ids):**
- Only 68016 appears in x-sb-2, as the previous quest of its slice-2 quests. It has no definition there.
- 68005 and 68012 appear in c5-sys-achievements, and 68016 in c5-sys-emotes, as unlock links. These are not quest definitions.
- Codex work/codex/sb-base/definitions covers the same ids. It is a clue only and is not reused.

**Lane-folder extras (not in the patch):** `build_x_sb_1.py <repo root> <out dir>` regenerates every patch data file read-only.
- It imports work/quest-data/build_quest_steps and work/lane-scenes/build_scenes. Their import-time `mkdir(exist_ok=True)` targets already exist, and `git status` of those folders was unchanged after the run.
- Note: commit f353b0fe (writer) swept an early draft of build_x_sb_1.py into HEAD. That version still emits an obsolete `level` blocker. The working-tree file is the one that produced this patch.

## 4. What was run (all from D:/Download/remake, venv python -I -B -X utf8)

1. `build_x_sb_1.py D:/Download/remake <scratch>/stage2/data/original-client/quests/e27-x-sb-1` -> `slice 41 of 162 registered 0, open 41 unserved territories 11` and 13 draft pairs.
2. The patch was generated from the staged files (LF, new-file diffs). `git apply --check work/e27/lanes/x-sb-1/x-sb-1.patch` from the repo root: **OK** at HEAD 35acaefa (dirty writer tree; earlier versions were also checked at f353b0fe and 31931bf2).
3. Plain `git apply` in an empty non-repo scratch folder, then on the applied copy:
   - `check.py --root D:/Download/remake --lane <applied> --sheets` -> `PASS (sheets)`. This re-reads Quest, ENpcResident, EObjName, TerritoryType, PlaceName, QuestBattle, Level and ContentFinderCondition.
   - `test_check.py --root D:/Download/remake --sheets` -> `15/15`.
4. Not run:
   - any .NET build or suite (there is no code);
   - run-suites.sh;
   - tools/job_audit/check_enemy_names.py (no enemy name is written; every kill display name is OPEN);
   - the game or any server.

## 5. Served definitions (MEASURED)

- Territory served = `data/original-client/npcs/<T>.json` exists; the front loads NPC placements per territory from that file (work/original-client-run/event_flow.py:298-306 `NpcTable`). Served now: 128-135, 137-141, 145-148, 152-156, 180-183, 198, 204, 205, 210, 212, 331, 335, 351, 395, 418, 1053. Corroboration: data/territories/served-index.json (tools/server/build_served_index.py) has no entry for any slice territory; data/original-client/travel/territories.json has none of 612/613/620/628/635/639.
- Capabilities served: cutscene, guild-join, hand-over, scene-zone-move (src/Reimagined.Runs/ClientQuests.cs:105 == work/original-client-run/event_flow.py:376). Talk/accept/report need no token. hand-over still needs OF_QUEST_ALLOW_HANDOVER=1.
- Capability tokens were derived with the same mapping as work/e25d/tools/build_playable_e25d.py `evaluate()` (EObj/area types -> eobj-interact, instance -> instance-duty, deliver-item -> hand-over, quest battle -> quest-battle, ToDo-255 kills -> event-enemies, completing scenes with cutscene/fade -> cutscene/scene-zone-move), from the scratch scene-map run.

## 6. Unserved territories of this slice (TerritoryType rows, client-sheet; listed once)

| TerritoryType | Name | Bg | PlaceName | IntendedUse | kind | quests |
|---|---|---|---|---|---|---|
| 612 | g3f1 | ex2/01_gyr_g3/fld/g3f1/level/g3f1 | 2406 基拉巴尼亞邊區 | 1 | field/town | 67982, 67983, 67987, 67988, 67989, 67990, 67998, 67999, 68002, 68003 |
| 613 | e3f1 | ex2/02_est_e3/fld/e3f1/level/e3f1 | 2409 紅玉海 | 1 | field/town | 68012, 68013, 68014, 68015, 68016 |
| 620 | g3f2 | ex2/01_gyr_g3/fld/g3f2/level/g3f2 | 2407 基拉巴尼亞山區 | 1 | field/town | 67991, 67992, 67993, 67994, 67995, 67996, 68490, 68491 |
| 628 | e3t1 | ex2/02_est_e3/twn/e3t1/level/e3t1 | 2404 黃金港 | 0 | field/town | 68005, 68006, 68007, 68008, 68009, 68010, 68011, 68012 |
| 635 | g3t1 | ex2/01_gyr_g3/twn/g3t1/level/g3t1 | 2403 神拳痕 | 0 | field/town | 67983, 67984, 67985, 67986, 67987, 67990, 67991, 67996, 67997, 67998, 67999, 68000, 68001, 68002, 68171, 68172, 68173, 68174 |
| 639 | e3e1 | ex2/02_est_e3/evt/e3e1/level/e3e1 | 2927 烏爾達哈商會館接待室 | 15 | field/town | 68008, 68009, 68010, 68011, 68012 |
| 659 | e0189 | ex2/01_gyr_g3/twn/g3t1/level/g3t1 | 2403 神拳痕 | 9 | instance | 67999 |
| 665 | ec005 | ex2/02_est_e3/twn/e3t1/level/e3t1 | 2404 黃金港 | 29 | territory-param | 68010 |
| 670 | e0188 | ex2/01_gyr_g3/fld/g3f1/level/g3f1 | 2406 基拉巴尼亞邊區 | 9 | instance | 67989 |
| 680 | o3e1 | ex2/03_ocn_o3/evt/o3e1/level/o3e1 | 1960 慘境號 | 7 | field/town | 68005 |
| 1142 | o3d1_re | ex2/03_ocn_o3/dun/o3d1/level/o3d1 | 2297 賽蓮海 | 3 | instance | 68005 |

Instance notes: 659 = QB 155 (67999), 670 = QB 159 (67989), 1142 = CFC 238 漂流海域賽蓮海 (68005, InstanceContent 52). 665 is only TERRITORYTYPE0 of 68010, whose QUESTBATTLE0 value 5005 is **not** a QuestBattle row (MEASURED: row absent); linking 665 to it is INFERRED. 680 慘境號 is a step/area territory of 68005 (IntendedUse 7). Served territories used by the slice: 128 (68003, 68004), 129 (68005), 152 (67982), 156 (68004, 68005), 351 (67982, 68004).

## 7. Per-quest inventory (generated from inventory.json; names verbatim from the TC sheets)

Steps come from the repo generator (client-sheet listeners + client-lua-static scenes; the type is INFERRED where the generator says so). `unknown` = the step has only a special listener 5020000/5010000 and no quest battle or duty (raw listeners in inventory.json). Kill targets are BNpcBase/Level-object ids; their displayed names are OPEN (review C8).

| st | id | TC name | Lv | issuer -> receiver | other step NPCs / EObjs | territories (unserved **bold**) | steps (seq:type) | caps | duty / QB | blockers |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 67982 | 跨越長城 | 60 | 1018330 阿爾菲諾 (351) -> 1020304 勞班 (612) | 1020284 阿爾菲諾; 1020300 阿爾菲諾; 1020303 雙蛇黨軍官 | 152, 351, **612** | 0:accept 1:talk 2:talk 3:talk 4:unknown+talk 255:report | cutscene | - | scene-map, scene-map-file, territory, untyped-step |
| 2 | 67983 | 跟隨莉瑟 | 60 | 1020527 莉瑟 (612) -> 1020329 康拉德 (635) | 1020311 莉瑟; 1020316 莉瑟; 1020321 莉瑟 | **612**, **635** | 0:accept 1:talk 2:talk 3:talk 4:unknown 255:report | - | - | scene-map-file, territory, untyped-step |
| 3 | 67984 | 艾奧傑亞同盟軍的提議 | 60 | 1020329 康拉德 (635) -> 1019466 康拉德 (635) | - | **635** | 0:accept 255:report | - | - | territory |
| 4 | 67985 | 神拳之痕 | 60 | 1020332 阿爾菲諾 (635) -> 1020347 莉瑟 (635) | 1020339 莉瑟; 1020345 莉瑟; 1020346 莉瑟; 1020344 莉瑟 | **635** | 0:accept 1:talk 2:talk 3:talk 4:talk 255:report | - | - | territory |
| 5 | 67986 | 康拉德的決定 | 60 | 1020341 阿莉塞 (635) -> 1020333 阿莉塞 (635) | 1019466 康拉德 | **635** | 0:accept 1:talk 255:report | cutscene | - | territory |
| 6 | 67987 | 梅・娜格的任務 | 60 | 1020337 梅・娜格 (635) -> 1020351 梅・娜格 (612) | 1020395 梅・娜格; 1020498 梅・娜格; 2008157 指定地點 | **612**, **635** | 0:accept 1:talk 2:talk 3:kill+interact-eobj 255:report | event-enemies | - | capability, scene-map-file, territory |
| 7 | 67988 | 派送親筆信 | 60 | 1020351 梅・娜格 (612) -> 1020304 勞班 (612) | 1020353 梅・娜格 | **612** | 0:accept 1:talk 255:report | - | - | territory |
| 8 | 67989 | 擊破新型魔導兵器 | 60 | 1020304 勞班 (612) -> 1020361 梅・娜格 (612) | 2007955 指定地點; 1020503 勞班; 2007956 (unnamed) | **612**, **670** | 0:accept 1:kill+interact-eobj 2:talk 3:quest-battle 255:report | cutscene, event-enemies, quest-battle | QB 159 | capability, quest-battle-data, scene-map, scene-map-file, territory |
| 9 | 67990 | 傳令兵的使命 | 60 | 1020361 梅・娜格 (612) -> 1020337 梅・娜格 (635) | - | **612**, **635** | 0:accept 255:report | - | - | territory |
| 10 | 67991 | 梅弗里德的任務 | 60 | 1020338 梅弗里德 (635) -> 1020372 梅弗里德 (620) | 1020366 梅弗里德; 1020368 梅弗里德; 1020370 梅弗里德 | **620**, **635** | 0:accept 1:talk 2:unknown 3:talk 4:talk 255:report | - | - | scene-map-file, territory, untyped-step |
| 11 | 67992 | 歸鄉 | 60 | 1020372 梅弗里德 (620) -> 1020374 梅弗里德 (620) | 1020841 拉加恩弗里德 | **620** | 0:accept 1:talk 255:report | - | - | territory |
| 12 | 68490 | 孤立無援 | 60 | 1020842 格里賽爾蒂絲 (620) -> 1020842 格里賽爾蒂絲 (620) | - | **620** | 0:accept 1:kill 255:report | - | - | kill-binding, scene-map-file, territory |
| 13 | 68491 | 神秘的碎渣 | 60 | 1020848 安古里・庫艾爾 (620) -> 1020848 安古里・庫艾爾 (620) | 1020857 福瑞騰德・庫艾爾; 2008679 (unnamed); 2008680 沉甸甸的麻袋 | **620** | 0:accept 1:talk 2:interact-eobj 255:report | eobj-interact | - | capability, scene-map, scene-map-file, territory |
| 14 | 67993 | 阿拉加納的生活 | 60 | 1020376 梅弗里德 (620) -> 1020379 梅弗里德 (620) | 1020375 莉瑟; 1020374 梅弗里德 | **620** | 0:accept 1:talk 2:talk 255:report | - | - | scene-map, scene-map-file, territory |
| 15 | 67994 | 赤紅神塔 | 60 | 1020379 梅弗里德 (620) -> 1020382 莉瑟 (620) | 2008681 指定地點; 2008065 (unnamed); 2008317 (unnamed); 1020380 瓦克拉塔 | **620** | 0:accept 1:interact-eobj 2:kill 3:kill 4:talk 255:report | eobj-interact, event-enemies | - | capability, scene-map, scene-map-file, territory |
| 16 | 67995 | 其名骷髏連隊 | 60 | 1020382 莉瑟 (620) -> 1020387 梅弗里德 (620) | 2008684 陸行鳥的羽毛; 2008067 骯髒的袋子; 2008068 枯萎的花; 2008069 乾巴巴的蔬菜; 2008066 (unnamed); 1020385 梅弗里德 | **620** | 0:accept 1:interact-eobj 2:talk 255:report | eobj-interact | - | capability, scene-map, scene-map-file, territory |
| 17 | 67996 | 跨越對立 | 60 | 1020387 梅弗里德 (620) -> 1020338 梅弗里德 (635) | 1020841 拉加恩弗里德; 1020511 梅弗里德; 1020512 莉瑟 | **620**, **635** | 0:accept 1:talk 2:talk 3:talk 255:report | - | - | scene-map, scene-map-file, territory |
| 18 | 67997 | 眾志成城 | 60 | 1019466 康拉德 (635) -> 1020390 梅・娜格 (635) | - | **635** | 0:accept 255:report | - | - | territory |
| 19 | 68171 | 為了將來 | 60 | 1019470 貝夫斯 (635) -> 1019470 貝夫斯 (635) | 1019473 赫羅特馬爾; 1019490 修格霍; 1019476 阿海里莎; 1019486 奧蕾拉 | **635** | 0:accept 1:talk 255:report | - | - | territory |
| 20 | 68172 | 給菜餚調味 | 60 | 1019476 阿海里莎 (635) -> 1019476 阿海里莎 (635) | 1019471 特布; 2007951 藥用香草; 2007952 藥用香草; 2007953 藥用香草; 2007954 藥用香草 | **635** | 0:accept 1:talk 2:interact-eobj 255:report | eobj-interact | - | capability, scene-map, scene-map-file, territory |
| 21 | 68173 | 新兵召集令 | 60 | 1021167 阿難陀族鬥士 (635) -> 1021167 阿難陀族鬥士 (635) | 1021168 祈禱的新兵; 1021169 士氣高漲的新兵; 1021170 理性的新兵; 1021171 深思熟慮的新兵; 1021172 膽小的新兵 | **635** | 0:accept 1:talk 255:report | - | - | scene-map, scene-map-file, territory |
| 22 | 68174 | 信仰之證 | 60 | 1023298 魯加族戰士 (635) -> 1023638 魯加族戰士 (635) | 2008813 拉爾戈護身符 | **635** | 0:accept 1:interact-eobj 255:report | eobj-interact | - | capability, scene-map, scene-map-file, territory |
| 23 | 67998 | 勞班的決定 | 61 | 1020332 阿爾菲諾 (635) -> 1020526 阿莉塞 (612) | 1020342 雅・修朵拉; 1020324 阿爾菲諾; 1020304 勞班 | **612**, **635** | 0:accept 1:talk 2:talk 3:talk 255:report | - | - | quest-exp-table, territory |
| 24 | 67999 | 紅蓮之炎 | 61 | 1020354 皮平 (612) -> 1020400 勞班 (635) | 1020399 皮平; 2008179 (unnamed) | **612**, **635**, **659** | 0:accept 1:talk 2:quest-battle 255:report | cutscene, quest-battle, scene-zone-move | QB 155 | capability, quest-battle-data, quest-exp-table, scene-map, scene-map-file, territory |
| 25 | 68000 | 生者和亡者 | 61 | 1020400 勞班 (635) -> 1020416 康拉德 (635) | 1020411 梅弗里德 | **635** | 0:accept 1:talk 255:report | - | - | quest-exp-table, scene-map, scene-map-file, territory |
| 26 | 68001 | 運送傷患 | 61 | 1020420 皮平 (635) -> 1020422 不滅隊運輸兵 (635) | 1019486 奧蕾拉; 2008158 應急用的鍊金藥; 2008159 應急用的鍊金藥; 2008160 應急用的鍊金藥 | **635** | 0:accept 1:talk 2:interact-eobj 255:report | eobj-interact | - | capability, quest-exp-table, scene-map, scene-map-file, territory |
| 27 | 68002 | 分而治之 | 61 | 1020431 康拉德 (635) -> 1020525 阿爾菲諾 (612) | 1020400 勞班; 1020432 莉瑟 | **612**, **635** | 0:accept 1:talk 2:talk 255:report | - | - | quest-exp-table, scene-map, scene-map-file, territory |
| 28 | 68003 | 有故事的海盜 | 61 | 1020526 阿莉塞 (612) -> 1020434 阿爾菲諾 (128) | - | 128, **612** | 0:accept 1:talk 255:report | - | - | quest-exp-table, territory |
| 29 | 68004 | 訴說多瑪的人 | 61 | 1020434 阿爾菲諾 (128) -> 1020436 莉瑟 (156) | 1020499 寶明; 1020528 寶山; 1020529 緋桐 | 128, 156, 351 | 0:accept 1:talk 2:talk 255:report | - | - | quest-exp-table, scene-map, scene-map-file |
| 30 | 68005 | 乘風破浪 | 61 | 1020436 莉瑟 (156) -> 1020454 卡爾瓦蘭 (628) | 1020439 阿爾菲諾; 1020442 百鬼夜行的甲板員; 1020447 卡爾瓦蘭; 1023076 百鬼夜行的甲板員 | 129, 156, **628**, **680**, **1142** | 0:accept 1:talk 2:instance-entry+talk 3:talk 4:instance-entry+talk 5:instance-entry+talk 255:report | instance-duty | CFC 238 漂流海域賽蓮海 (terr 1142) | capability, duty-data, quest-exp-table, scene-map, scene-map-file, territory |
| 31 | 68006 | 黃金港的烏爾達哈商人 | 61 | 1020450 阿爾菲諾 (628) -> 1020460 漢考克 (628) | 1020455 漢考克 | **628** | 0:accept 1:talk 255:report | cutscene | - | quest-exp-table, territory |
| 32 | 68007 | 孕育黃金的港口 | 61 | 1020460 漢考克 (628) -> 1020462 漢考克 (628) | 1020461 漢考克; 1022359 漢考克 | **628** | 0:accept 1:talk 2:talk 255:report | - | - | quest-exp-table, territory |
| 33 | 68008 | 烏爾達哈商會館 | 61 | 1020462 漢考克 (628) -> 1020465 阿爾菲諾 (639) | 1020480 漢考克; 1020463 東阿爾迪納德商會的員工 | **628**, **639** | 0:accept 1:talk 2:unknown+talk 255:report | - | - | quest-exp-table, scene-map-file, territory, untyped-step |
| 34 | 68009 | 二人的足跡 | 61 | 1020465 阿爾菲諾 (639) -> 1020472 莉瑟 (628) | 1022086 莉瑟; 1018982 可樂; 1019002 琴風; 1020469 渡船船夫; 1020470 商船船長; 1020471 近東風範的商人 | **628**, **639** | 0:accept 1:talk 2:unknown 3:unknown+deliver-item 4:unknown+deliver-item 5:unknown+deliver-item 255:report | hand-over | - | quest-exp-table, scene-map-file, territory, untyped-step |
| 35 | 68010 | 魚道現身！ | 61 | 1020472 莉瑟 (628) -> 1020476 莉瑟 (628) | 1020473 魚道; 1020465 阿爾菲諾; 1020468 阿莉塞; 1020475 阿莉塞; 2008135 (unnamed) | **628**, **639**, **665** | 0:accept 1:talk 2:talk 3:talk 4:talk 5:quest-battle 255:report | cutscene, quest-battle | QB 5005 (no QuestBattle row) | capability, data-open, quest-battle-data, quest-exp-table, scene-map, scene-map-file, territory |
| 36 | 68011 | 鯰魚的告白 | 61 | 1020476 莉瑟 (628) -> 1020483 莉瑟 (628) | 1020464 漢考克; 1020481 漢考克; 2007910 指定地點; 2008333 指定地點 | **628**, **639** | 0:accept 1:unknown 2:talk 3:talk 4:wait-at-location 5:wait-at-location 255:report | cutscene, eobj-interact | - | capability, quest-exp-table, scene-map, scene-map-file, territory, untyped-step |
| 37 | 68012 | 重逢和啟程 | 62 | 1020484 豪雪 (628) -> 1019891 算盤 (613) | 1020485 算盤; 2008177 (unnamed) | **613**, **628**, **639** | 0:accept 1:unknown 2:talk 3:unknown 255:report | - | - | quest-exp-table, scene-map-file, territory, untyped-step |
| 38 | 68013 | 破浪前行 | 62 | 1019891 算盤 (613) -> 1019898 湛水 (613) | 2007845 (unnamed); 1019893 莉瑟; 1019896 算盤 | **613** | 0:accept 1:talk 2:talk 255:report | - | - | quest-exp-table, territory |
| 39 | 68014 | 海盜眾的苦境 | 62 | 1019898 湛水 (613) -> 1023650 算盤 (None) | 2007848 指定地點; 2007849 (unnamed); 1019912 豪雪 | **613** | 0:accept 1:interact-eobj 2:talk 255:report | eobj-interact | - | capability, quest-exp-table, scene-map, scene-map-file, territory |
| 40 | 68015 | 奧薩德次大陸 | 62 | 1023650 算盤 (613) -> 1019930 莉瑟 (613) | 1023683 海盜眾的雜兵; 1019915 算盤; 1019919 算盤; 2007851 (unnamed); 1019923 阿莉塞; 1019925 阿莉塞; 2008753 (unnamed); 2008754 (unnamed); 2008765 (unnamed); 2008207 (unnamed); 1019928 莉瑟 | **613** | 0:accept 1:talk 2:talk 3:talk 4:talk 5:talk 6:kill 7:talk 255:report | event-enemies | - | capability, quest-exp-table, scene-map, scene-map-file, territory |
| 41 | 68016 | 失去鬥志的協助者 | 62 | 1019929 阿莉塞 (613) -> 1019939 阿莉塞 (613) | 1019931 湛水; 1021505 羅生; 1019938 莉瑟; 2007852 保管的武具; 2007854 堆積的貨箱; 1021508 苗代 | **613** | 0:accept 1:talk 2:talk 3:talk 4:interact-eobj+talk 255:report | eobj-interact, scene-zone-move | - | capability, quest-exp-table, scene-map, scene-map-file, territory |

## 8. OPEN items (with the shortest measurement)

1. **Territories (40 quests).** Serving 612/635/620/628/613/639 needs per-territory NPC tables `data/original-client/npcs/<T>.json` (built the same way as the ARR ones) and the zone itself. Shortest live measurement after a table exists: grant 67895, log in at 351 石之家, accept 67982 from 阿爾菲諾 1018330 and walk the client into 612 基拉巴尼亞邊區; record whether the zone loads and whether 勞班 1020304 spawns at Level 6829367.
2. **68004 seq 2 scenes.** With a scene map that plays 6 for 寶明, 8 for 寶山, 10 for 緋桐 (INFERRED), grant 68003 + Lv61 on a save copy, accept 68004 at 128, report 莉瑟 at 156 (seq 1), then talk to the three in 351 and record the speaker names shown in each talk window and whether the counter reaches 3. One session settles HOMEI/HOZAN and the 6/7 pairing.
3. **Scene maps.** The 13 drafts ship a mapper-generated `scenes/<id>.json` (alignment INFERRED, never played). For the other 28 there is no file (`scene-map-file` blocker): 7 more are mappedForPlay in the scratch run but carry closed capabilities or untyped steps, and 21 are order-dp or unmapped (per-quest `sceneMapReadiness`). Shortest live check for a draft once 635 is served: grant 67983 on a save copy, accept 67984 at 康拉德 1020329 (635) and report to 康拉德 1019466; record the scene numbers the client plays.
4. **Untyped steps (7 quests: 67982/4, 67983/4, 67991/2, 68008/2, 68009/2-5, 68011/1, 68012/1+3).** Special listener 5020000 or 5010000 with no QB/instance link; for 68009 the 5010000 rows carry ConditionType 2 value 628. What completes these steps is OPEN (likely a zone arrival or an event; nothing measured).
5. **Quest battles 155, 159, 5005 and CFC 238.** No `quest-battles/<id>.json` or `duties/cfc-238.json`; 5005 has no QuestBattle row. Bosses and enemy names unbound (review C4/C8).
6. **Level 61-62 (19 quests).** quest-exp.json stops at Lv60 (MEASURED); the ParamGrow rows for 61-62 must be added before these rewards are correct.
7. **Event enemies / kills.** 67987 seq 3 (BNpcBase 7553 at Level 7021907), 67989 seq 1 (8049 at Level 7021908), 68490 seq 1 (ConditionType 1 value 5700: the generator reads it as BNpcName 5700, label INFERRED); no names written.
