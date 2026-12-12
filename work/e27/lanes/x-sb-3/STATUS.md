# Lane x-sb-3: 紅蓮 Stormblood main scenario, slice 3 of 4 (stations 83-123, quest ids 68052 ... 68498)

ENGINEERING DATA ONLY. Nothing here was played in the original client and nothing was run against the server. Every definition is inert (not in playable.json, nothing reads its folder).

## 1. Result

| item | count |
|---|---|
| quests in the slice | 41 (order positions 83-123 of 162) |
| DEFINED (definition + scene map in the patch, still blocked) | 9: 68053 68054 68055 68057 68059 68067 68075 68077 68081 |
| OPEN (exact blocker in register.json notRegistered and in the table of section 5) | 32 |
| registrable now (blockedBy empty) | 0 |
| territories not served | 21 of 22 used (only 129 is served) |
| patch | `work/e27/lanes/x-sb-3/x-sb-3.patch`, 22 new files only, `git apply --check` from the repo root: OK |

Why nothing is registrable: every one of the 41 quests has an issuer, receiver or target in a Stormblood territory for which `data/original-client/npcs/<T>.json` does not exist (the front loads NPCs from those files, work/original-client-run/event_flow.py:298-306), every one is Lv66-70 while the E25-D builder gates MAX_LEVEL=50 and the front refuses a quest while the character level is below the quest level, and the slice's first quest (68052) has an untyped step so no predecessor chain exists in playable.json. The 9 definitions are the quests that are otherwise complete: only the served capabilities (talk, report, cutscene; no hand-over, kill, EObj, duty or quest battle), every step typed, every step mapped by a scene dispatch better than order-only, and issuer/receiver/targets all with a Level-sheet placement.

## 2. Files (all new, all in the patch)

Folder `data/original-client/quests/e27-x-sb-3/`:
- `register.json`: scope (slice rule and ids), served sets, `quests[]` = the 9 definitions (each `enabled:false` with `blockedBy`), `notRegistered[]` = the 32 OPEN quests with exact blockers, `unservedTerritories[]` with TerritoryType rows, `merge` notes.
- `inventory.json`: the per-quest inventory of all 41 quests (id, TC name, level, issuer/receiver, territories with their use, steps with targets, cutscene ids, quest battles, duties, capabilities, scene-map readiness, verdict of the E25-D gates, Codex version clue).
- `<id>.json` (9): quest object in the definitions-e25d / playable.json schema (produced by the E25-D builder's own `plan`) plus an `e27` key. `scenes/<id>.json` (9): the scene maps of work/lane-scenes `build_one`.
- `build_x_sb_3.py` (generator; run `venv python -I -B -X utf8 build_x_sb_3.py <repo root> <out dir>`; deterministic, run twice = identical bytes) and `check_x_sb_3.py` (checker).

## 3. Switches

None. No flag, no hook, nothing to register. The files are inert until an integrator copies a quest object into playable.json, and `register.json` says not to do that while `blockedBy` is non-empty. Hooks needed after the blockers are lifted (not done here): append the quest object to playable.json `quests`, copy `scenes/<id>.json` to `quests/scenes/<id>.json` (set `sceneMapFile` to `scenes/<id>.json`), add the quest's cutscene scenes to the scene-flag table (68055 has cutscene scenes), serve the territory (npcs/<T>.json + the territory's field data), allow Lv>50.

## 4. Method and evidence labels

- MEASURED: order. Quest sheet rows (named_tables/exd, read through work/quest-data/common.py) with JournalGenre 6 紅蓮解放者 or 7 解放戰爭戰後, Expansion 2, topologically ordered on PreviousQuest[0..2], ties by the ScenarioTree order key of data/story/quests/quests/<id>.json: 162 quests, 4 slices of ceil(162/4)=41 (last 39); slice 3 = positions 83-123, first 68052, last 68498, previous slice ends 68051, next starts 68499. No quest outside the 162 is a predecessor of the slice (externalPrevious empty). Independent cross-checks (clues): data/story/msq/chain.json routes.uldah holds the 41 ids contiguously and in the same order (positions 468-508); work/codex/sb-base/routes/main.json equals the whole 162-id order and every name equals the sheet name (0 mismatches); Codex's version column (clue; the Quest sheet has no patch column) puts the whole 162 at 4.0 (122 quests), 4.1 (11), 4.2 (8), 4.3 (7), 4.4 (7), 4.5 (7), and this slice at 400-410. Whether 4.56 content beyond genre 6/7 exists is OPEN.
- MEASURED: names, levels, previous quests, placements. Quest.Name/ClassJobLevel[0]/PreviousQuest, ENpcResident.Singular (issuer, receiver, step targets), Level rows (Object = ENpc id, Territory, X/Y/Z to 3 decimals), TerritoryType Name/PlaceName: all re-read from the sheets by check_x_sb_3.py (0 failures; 9 planted mistakes caught).
- MEASURED (static): step kinds, targets, cutscenes, quest battles, instances come from the repo generator work/quest-data/build_quest_steps.py (client sheet + decoded client Lua, nothing executed). Step TYPING is INFERRED by that generator's rules.
- INFERRED: scene dispatch. work/lane-scenes scene_mapper aligns scenes to (sequence, actor). In the 9 definitions the heads are `structure` (reward/offer scene) or `join` (speaker key of the scene joined to an ENpc name across the decoded quests); no `order-dp` head. Same labelling as msq-c; a speaker join is not a client result.
- OPEN: all client behaviour (scene chain order, what the client returns after cancelled scenes, cutscene flags, whether the front can serve the territory, Lv51-70 rules).
- Capability test: the 9 definitions use only `cutscene` (68055) and no capability (the rest); served set = FrontServedCapabilities == SUPPORTED_CAPABILITIES = {guild-join, scene-zone-move, hand-over, cutscene} (MEASURED, asserted equal by the builder). hand-over is further gated by OF_QUEST_ALLOW_HANDOVER and an open answer carrier (docs of msq-c), so hand-over quests (68482, 68088) were not defined.
- Names: displayed names are verbatim TC (the checker compares them to the sheets). No BNpcName is bound anywhere in this slice: every kill step of the OPEN quests keeps "no BNpcName for BNpcBase N" as a blocker (never printed from a BNpcBase id).

Overlap with other lanes: none of the 41 ids is defined in another lane's register.json (checked all work/e27/lanes/*/register.json by grep; x-sb-1 and x-sb-2 had only builder scripts when this lane ran). Codex's work/codex/sb-base definitions.patch (data/original-client/quests/proposals/sb-definitions.json, 162 quests, all enabled:false) covers the same ids in a different folder and schema; no file collides. xrev-紅蓮-a (C6) already notes that 68498's receiver 2009050 is an EObj row, which agrees with the blocker recorded here.

## 5. Unserved territories (one list for the slice)

All rows are TerritoryType sheet rows (Bg path and intended-use number MEASURED; the meaning of the intended-use numbers and the field/instance split are not recorded by this lane: kind below is only a usage-derived label). Territory 129 (利姆薩・羅敏薩下層甲板) is served (npcs/129.json exists).

| TerritoryType | PlaceName | Bg (Name col) | intended use | kind | used by (quest ids) | served |
|---|---|---|---|---|---|---|
| 612 | 基拉巴尼亞邊區 | ex2/01_gyr_g3/fld/g3f1/level/g3f1 | 1 | field/town | 68063 68064 68065 68066 68067 68068 68069 68070 | no (no npcs/612.json) |
| 614 | 延夏 | ex2/02_est_e3/fld/e3f2/level/e3f2 | 1 | field/town | 68054 68055 68056 68057 68058 68059 68060 68061 68482 68483 | no (no npcs/614.json) |
| 620 | 基拉巴尼亞山區 | ex2/01_gyr_g3/fld/g3f2/level/g3f2 | 1 | field/town | 68070 68071 68072 68073 68074 68075 68076 68077 68078 68079 68080 68081 68082 68083 68084 | no (no npcs/620.json) |
| 621 | 基拉巴尼亞湖區 | ex2/01_gyr_g3/fld/g3f3/level/g3f3 | 1 | field/town | 68084 68085 68086 68087 68088 68089 | no (no npcs/621.json) |
| 622 | 太陽神草原 | ex2/02_est_e3/fld/e3f3/level/e3f3 | 1 | field/town | 68052 68053 68054 | no (no npcs/622.json) |
| 628 | 黃金港 | ex2/02_est_e3/twn/e3t1/level/e3t1 | 0 | field/town | 68061 68062 68482 | no (no npcs/628.json) |
| 635 | 神拳痕 | ex2/01_gyr_g3/twn/g3t1/level/g3t1 | 0 | field/town | 68064 68083 68084 68089 68498 | no (no npcs/635.json) |
| 639 | 烏爾達哈商會館接待室 | ex2/02_est_e3/evt/e3e1/level/e3e1 | 15 | field/town | 68055 68062 68482 | no (no npcs/639.json) |
| 671 | 基拉巴尼亞邊區 | ex2/01_gyr_g3/fld/g3f1/level/g3f1 | 9 | instance | 68064 | no (no npcs/671.json) |
| 674 | 寶物殿 | ex2/02_est_e3/fld/e3fa/level/e3fa | 10 | instance | 68068 | no (no npcs/674.json) |
| 679 | 阿拉米格王立飛空艇著陸場 | ex2/01_gyr_g3/fld/g3fb/level/g3fb | 10 | instance | 68089 | no (no npcs/679.json) |
| 682 | 多瑪飛地 | ex2/02_est_e3/evt/e3ea/level/e3ea | 15 | field/town | 68061 | no (no npcs/682.json) |
| 683 | 賈萳寢宮地下祭壇 | ex2/01_gyr_g3/evt/g3e1/level/g3e1 | 7 | field/town | 68068 | no (no npcs/683.json) |
| 684 | 基拉巴尼亞湖區 | ex2/01_gyr_g3/evt/g3e3/level/g3e3 | 29 | territory-param | 68086 | no (no npcs/684.json) |
| 686 | 基拉巴尼亞湖區 | ex2/01_gyr_g3/fld/g3f3/level/g3f3 | 9 | instance | 68085 | no (no npcs/686.json) |
| 687 | 基拉巴尼亞湖區 | ex2/01_gyr_g3/fld/g3f3/level/g3f3 | 9 | instance | 68088 | no (no npcs/687.json) |
| 719 | 美神地下神殿 | ex2/01_gyr_g3/fld/g3fa/level/g3fa | 10 | instance | 68068 | no (no npcs/719.json) |
| 727 | 阿拉米格王宮屋頂庭園 | ex2/01_gyr_g3/evt/g3e4/level/g3e4 | 7 | field/town | 68089 | no (no npcs/727.json) |
| 1144 | 多瑪王城 | ex2/02_est_e3/dun/e3d3/level/e3d3 | 3 | instance | 68060 | no (no npcs/1144.json) |
| 1145 | 帝國白山堡 | ex2/01_gyr_g3/dun/g3d1/level/g3d1 | 3 | instance | 68080 68089 | no (no npcs/1145.json) |
| 1146 | 阿拉米格 | ex2/01_gyr_g3/dun/g3d2/level/g3d2 | 3 | instance | 68089 | no (no npcs/1146.json) |

served territories used by the slice: [(129, '利姆薩・羅敏薩下層甲板')]

## 6. What was run

- Python only, `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`, repo read-only, outputs in a scratch directory outside the repo; the patch was built in a scratch git repo (`git add`, `git diff --cached --binary`), never in the main tree.
- `build_x_sb_3.py <repo> <scratch>/data/original-client/quests/e27-x-sb-3`: 41 quests, 9 defined, 32 open, 21 unserved territories (25 s). Second run into another directory: register.json, inventory.json and sampled quest and scene files byte-identical.
- `check_x_sb_3.py --selftest` with `E27_ROOT=<repo>`: 0 failures on the generated tree and on the tree produced by `git apply` into an empty scratch repo; the 9 planted mistakes (quest name, ENpc name, Level position, unserved capability, definition without register entry, enabled=true, missing territory blocker, reversed order, wrong previous) are each reported.
- `git apply --check x-sb-3.patch` from the repo root: OK (rc 0); no whitespace warnings (LF files).
- Not run: the .NET host, any suite, the game, any server or listener; no client behaviour is claimed. ClientQuests.LoadCore was not exercised (INFERRED that the host accepts the objects: same schema as definitions-e25d plus the unread `e27` key and `gates`).
- Checker environment note: outside the repo set `E27_ROOT` (repo root, for the sheets and data/story) and, if the folder was moved, `E27_DIR`.

## 7. Shortest live measurements for what is unresolved

1. Territory service (blocks all 41): serve one Stormblood field, e.g. 620 基拉巴尼亞山區 (15 quests) or 614 延夏 (10), with its ENpcs from the Level sheet; then test-grant 68074 and walk 68075 -> 68077 (talk-only, defined here). Measure: the scene (EventPlay) number the client opens per (sequence, actor) against the plan in `<id>.json`, and the client's reply after a cancelled scene.
2. Lv>50: one run of a defined quest at Lv66+ to see whether the rules side accepts it (rules-side gate for Lv51+ is unmeasured).
3. Scene dispatch for the 25 quests blocked only by `order-dp` / no mapping (e.g. 68063, 68066, 68069, 68071, 68074, 68079, 68087): play each once and log scene per (sequence, actor); then bind with the msq-c method (speaker-key join + reference chain).
4. Untyped steps (68052 step 3, 68061 step 2, 68062 step 1, 68070 step 2, 68084 step 3): special listeners 5010000/5020000 (duty/battle entry, content result); needs the duty/QB director of each quest to be measured. 
5. Kill steps (68056, 68065, 68072, 68076, 68078, 68080, 68082): BNpcBase to BNpcName binding and spawn rows (event-enemies capability is closed); see work/e26/ref/quest-battle-enemies.md for the join method.
6. Duties 241 (68060), 263 and 243 (68068), 242 (68080, 68089), 247 and 239 (68089) and quest battles 160 (68064), 158 (68085), 167 (68088): no duty / quest-battle data file in the repo; QuestBattle value 5017 of 68086 is not a QuestBattle sheet row (what it names is OPEN). Duty bosses need BNpcName plus separate placement evidence.
7. 68498 冒險邀請: its receiver 指定地點 (2009050) is an EObj row, not an ENpcResident (needs the eobj-interact path).

## 8. Per-quest inventory (generated from inventory.json / register.json)

Columns: st = station 83-123 in the 162-quest order; NPCs = issuer, receiver and step targets by TC name; steps = seq:type (255 = report); EObj n = number of EObj targets (not listed individually, see inventory.json); caps = capabilities the quest needs; duty / QB = Quest.InstanceContent and QuestBattle links (sheet values); exact blocker = what keeps it from being finished through the normal front (every row also has: Lv66-70 over the 50 gate, territory unserved, no scene map file under quests/scenes unless it is DEFINED here).

| st | id | TC name | Lv | NPCs | territories | steps | caps | duty / QB | exact blocker (all rows also: Lv>50, no scene map file in data/original-client/quests/scenes) |
|---|---|---|---|---|---|---|---|---|---|
| 83 | 68052 | 響徹草原的歡呼聲 | 66 | 飛燕、其日娜、鐵木侖、勤奮的模兒族戰士 | 622 | 1:talk 2:talk 3:unknown 255:report (EObj 1) | - | - | untyped step 3; territory 622; steps [1, 2] mapped by order alone; gate: step types ['unknown'] need systems not available (interact/instance/a; gate: steps [1, 2] are mapped by order alone (order-dp): measure in the clie |
| 84 | 68053 | 紅色的祈願 | 66 | 飛燕、其日娜、瑪格奈、紗都 | 622 | 1:talk 2:talk 255:report | - | - | DEFINED (inert); blockedBy: territory 622, level, previous |
| 85 | 68054 | 重返動亂之地 | 66 | 飛燕、阿爾菲諾、豪雪 | 614,622 | 1:talk 2:talk 255:report | - | - | DEFINED (inert); blockedBy: territory 614, territory 622, level, previous |
| 86 | 68055 | 解放之路 | 67 | 阿爾菲諾、塔塔露、飛燕 | 614,639 | 1:talk 2:talk 255:report | cutscene | - | DEFINED (inert); blockedBy: territory 614, territory 639, level, previous |
| 87 | 68482 | 滴水不漏塔塔露 | 67 | 塔塔露、阿爾菲諾、忙碌的男子、閒暇的男子、猶豫的男子 | 614,628,639 | 1:deliver-item 2:deliver-item 255:report | hand-over | - | territory 614; territory 628; territory 639; steps [1] have no completing scene mapping; gate: steps [1] have no scene mapping; gate: step 1 target 1020222 忙碌的男子 has no Level-row placement; gate: step 1 target 1020221 閒暇的男子 has no Level-row placement; gate: step 1 target 1020223 猶豫的男子 has no Level-row placement |
| 88 | 68056 | 少女的目光 | 67 | 阿爾菲諾、阿莉塞、目光敏銳的老人 | 614 | 1:talk 2:interact-eobj 3:interact-eobj 4:talk 5:talk 6:kill 7:talk 255:report (EObj 3) | eobj-interact,event-enemies | - | cap eobj-interact; cap event-enemies; territory 614; steps [2, 3, 5, 7] have no completing scene mapping; gate: steps [2, 3, 5, 7] have no scene mapping; gate: kill target BNpcBase 7561 has no BNpcName; gate: kill target BNpcBase 7561 has no BNpcName; gate: step 5 target 1020230 目光敏銳的老人 has no Level-row placement; gate: step 7 target 1020273 阿莉塞 has no Level-row placement |
| 89 | 68057 | 多瑪起義 | 67 | 阿莉塞、貫、莉瑟、一畝 | 614 | 1:talk 2:talk 255:report | - | - | DEFINED (inert); blockedBy: territory 614, level, previous |
| 90 | 68483 | 破銅爛鐵的決意 | 67 | 貫 | 614 | 1:interact-eobj 2:interact-eobj 3:interact-eobj 4:interact-eobj 255:report (EObj 13) | eobj-interact | - | cap eobj-interact; territory 614; steps [1, 2, 3, 4] have no completing scene mapping; gate: steps [1, 2, 3, 4] have no scene mapping |
| 91 | 68058 | 武士今不在 | 67 | 莉瑟、飛燕、花芽、垣楯、本白 | 614 | 1:talk 2:talk 3:talk 4:talk 5:interact-eobj 255:report (EObj 1) | eobj-interact | - | cap eobj-interact; territory 614; steps [5] have no completing scene mapping; steps [1] mapped by order alone; gate: steps [5] have no scene mapping; gate: steps [1] are mapped by order alone (order-dp): measure in the client  |
| 92 | 68059 | 決戰前夜 | 67 | 飛燕、阿爾菲諾、夕霧、莉瑟、豪雪 | 614 | 1:talk 2:talk 255:report | - | - | DEFINED (inert); blockedBy: territory 614, level, previous |
| 93 | 68060 | 決戰多瑪王城 | 67 | 飛燕、阿爾菲諾、碧甲船夫 | 614,1144 | 1:wait-at-location 2:talk 3:talk 4:instance-entry 5:instance-entry 255:report (EObj 3) | eobj-interact,instance-duty | 解放決戰多瑪王城 (CFC 241, t1144, Lv67, 迷宮挑戰, duty file N) | duty-data: duties/cfc-241.json; cap eobj-interact; cap instance-duty; territory 614; territory 1144; steps [4, 5] have no completing scene mapping; steps [3] mapped by order alone; gate: steps [4, 5] have no scene mapping; gate: steps [3] are mapped by order alone (order-dp): measure in the client  |
| 94 | 68061 | 多瑪 | 67 | 阿爾菲諾、羅生、湛水 | 614,628,682 | 1:talk 2:unknown 3:talk 4:talk 255:report (EObj 3) | - | - | untyped step 2; territory 614; territory 628; territory 682; steps [1, 3] mapped by order alone; gate: step types ['unknown'] need systems not available (interact/instance/a; gate: steps [1, 3] are mapped by order alone (order-dp): measure in the clie; gate: step 2 target 1020255 湛水 has no Level-row placement |
| 95 | 68062 | 離別和歸來 | 67 | 阿爾菲諾、莉瑟、塔塔露 | 129,628,639 | 1:unknown 2:talk 255:report | - | - | untyped step 1; territory 628; territory 639; gate: step types ['unknown'] need systems not available (interact/instance/a |
| 96 | 68063 | 你已不在 | 67 | 阿爾菲諾、皮平、桑克瑞德、康拉德 | 129,612 | 1:talk 2:talk 255:report | - | - | territory 612; steps [1, 2] mapped by order alone; gate: steps [1, 2] are mapped by order alone (order-dp): measure in the clie |
| 97 | 68064 | 雷天軍星 | 67 | 勞班、莉瑟、康拉德、魯加族戰士、阿拉米格人部隊士官、大汗淋漓的年輕人 | 612,635,671 | 1:talk 2:talk 3:talk 4:talk 5:quest-battle 255:report (EObj 1) | cutscene,quest-battle,scene-zone-move | QB 160 (sheet row Y, file N) | quest-battle-data: quest-battles/160.json; cap quest-battle; territory 612; territory 635; territory 671; steps [1, 2, 4] mapped by order alone; gate: steps [1, 2, 4] are mapped by order alone (order-dp): measure in the c |
| 98 | 68065 | 擊潰殘敵 | 67 | 康拉德、勞班 | 612 | 1:kill 2:talk 255:report (EObj 2) | event-enemies | - | cap event-enemies; territory 612; steps [2] mapped by order alone; gate: steps [2] are mapped by order alone (order-dp): measure in the client ; gate: kill target BNpcBase 8036 has no BNpcName; gate: kill target BNpcBase 8050 has no BNpcName; gate: kill target BNpcBase 8044 has no BNpcName |
| 99 | 68066 | 梅氏村落 | 67 | 康拉德、梅・娜格、阿拉米格解放軍衛兵、莉瑟 | 612 | 1:talk 2:talk 255:report | cutscene,scene-zone-move | - | territory 612; steps [1] mapped by order alone; gate: steps [1] are mapped by order alone (order-dp): measure in the client  |
| 100 | 68067 | 毗羅派之神、伽黎亞派之神 | 67 | 阿爾菲諾、伐折羅、薩利夏 | 612 | 1:talk 255:report | - | - | DEFINED (inert); blockedBy: territory 612, level, previous |
| 101 | 68068 | 美神吉祥天女 | 67 | 伐折羅、莉瑟、阿莉塞 | 612,674,683,719 | 1:talk 2:interact-eobj 3:instance-entry 4:talk 5:instance-entry 6:instance-entry 255:report (EObj 4) | eobj-interact,instance-duty | 吉祥天女殲滅戰 (CFC 263, t719, Lv67, 討伐殲滅戰, duty file N); 須佐之男殲滅戰 (CFC 243, t674, Lv63, 討伐殲滅戰, duty file N) | duty-data: duties/cfc-263.json; duty-data: duties/cfc-243.json; cap eobj-interact; cap instance-duty; territory 612; territory 674; territory 683; territory 719; steps [1, 2, 3, 5, 6] mapped by order alone; gate: steps [1, 2, 3, 5, 6] are mapped by order alone (order-dp): measure in |
| 102 | 68069 | 溫暖的款待 | 67 | 伐折羅、阿爾菲諾、薩利夏、梅・娜格 | 612 | 1:talk 2:talk 3:talk 255:report | - | - | territory 612; steps [1, 2] mapped by order alone; gate: steps [1, 2] are mapped by order alone (order-dp): measure in the clie |
| 103 | 68070 | 前往山岳地帶 | 68 | 阿爾菲諾、梅・娜格、同盟軍士兵 | 612,620 | 1:talk 2:unknown 3:talk 255:report | - | - | untyped step 2; territory 612; territory 620; gate: step types ['unknown'] need systems not available (interact/instance/a |
| 104 | 68071 | 阿拉基利的軍事會議 | 68 | 梅・娜格、阿莉塞、勞班 | 620 | 1:talk 255:report | cutscene | - | territory 620; steps [1] mapped by order alone; gate: steps [1] are mapped by order alone (order-dp): measure in the client  |
| 105 | 68072 | 支援任務 | 68 | 阿莉塞 | 620 | 1:kill 255:report (EObj 2) | cutscene,event-enemies | - | cap event-enemies; territory 620; gate: kill target BNpcBase 8045 has no BNpcName; gate: kill target BNpcBase 8033 has no BNpcName; gate: kill target BNpcBase 8032 has no BNpcName; gate: kill target BNpcBase 8031 has no BNpcName |
| 106 | 68073 | 混亂的監望塔 | 68 | 阿莉塞、阿爾菲諾、勞班、神殿騎士團傷兵、莉瑟 | 620 | 1:talk 2:interact-eobj 3:interact-eobj 4:interact-eobj 5:interact-eobj 255:report (EObj 5) | cutscene,eobj-interact | - | cap eobj-interact; territory 620; steps [2, 3, 4, 5] mapped by order alone; gate: steps [2, 3, 4, 5] are mapped by order alone (order-dp): measure in th |
| 107 | 68074 | 悲傷的歸途 | 68 | 阿爾菲諾、阿莉塞、阿拉米格解放軍傷兵、帝國軍傷兵 | 620 | 1:talk 2:talk 255:report | - | - | territory 620; steps [2] have no completing scene mapping; gate: steps [2] have no scene mapping; gate: step 2 target 1020623 阿拉米格解放軍傷兵 has no Level-row placement; gate: step 2 target 1023834 阿拉米格解放軍傷兵 has no Level-row placement; gate: step 2 target 1023835 帝國軍傷兵 has no Level-row placement |
| 108 | 68075 | 為了生和死 | 68 | 阿爾菲諾、莉瑟、勞班 | 620 | 1:talk 255:report | - | - | DEFINED (inert); blockedBy: territory 620, level, previous |
| 109 | 68076 | 方舟之上 | 68 | 莉瑟 | 620 | 1:kill 2:wait-at-location 255:report (EObj 2) | eobj-interact,event-enemies | - | cap eobj-interact; cap event-enemies; territory 620; gate: kill target BNpcBase 7534 has no BNpcName |
| 110 | 68077 | 開闢突破口 | 68 | 莉瑟、阿爾菲諾、勞班 | 620 | 1:talk 255:report | - | - | DEFINED (inert); blockedBy: territory 620, level, previous |
| 111 | 68078 | 出賣靈魂的村落 | 68 | 阿爾菲諾、莉瑟 | 620 | 1:interact-eobj 2:kill 3:talk 4:kill 255:report (EObj 3) | eobj-interact,event-enemies | - | cap eobj-interact; cap event-enemies; territory 620; steps [1] mapped by order alone; gate: steps [1] are mapped by order alone (order-dp): measure in the client ; gate: kill target BNpcBase 8045 has no BNpcName; gate: kill target BNpcBase 8032 has no BNpcName; gate: kill target BNpcBase 7569 has no BNpcName |
| 112 | 68079 | 注勇氣於心中 | 68 | 莉瑟、女性紅焰之民 | 620 | 1:talk 255:report | - | - | territory 620; steps [1] have no completing scene mapping; gate: steps [1] have no scene mapping; gate: step 1 target 1020642 女性紅焰之民 has no Level-row placement |
| 113 | 68080 | 潛入帝國白山堡 | 69 | 阿爾菲諾、莉瑟、絲塔克・沃德 | 620,1145 | 1:kill 2:kill 3:talk 4:kill 5:interact-eobj 6:instance-entry 7:instance-entry 255:report (EObj 4) | cutscene,eobj-interact,event-enemies,instance-duty | 巨砲要塞帝國白山堡 (CFC 242, t1145, Lv69, 迷宮挑戰, duty file N) | duty-data: duties/cfc-242.json; cap eobj-interact; cap event-enemies; cap instance-duty; territory 620; territory 1145; steps [6, 7] have no completing scene mapping; steps [3, 5] mapped by order alone; gate: steps [6, 7] have no scene mapping; gate: steps [3, 5] are mapped by order alone (order-dp): measure in the clie; gate: kill target BNpcBase 7553 has no BNpcName; gate: kill target BNpcBase 7554 has no BNpcName; gate: kill target BNpcBase 8045 has no BNpcName; gate: kill target BNpcBase 8033 has no BNpcName; gate: kill target BNpcBase 8040 has no BNpcName; gate: kill target BNpcBase 7568 has no BNpcName |
| 114 | 68081 | 勞班的一計 | 69 | 勞班 | 620 | 255:report | - | - | DEFINED (inert); blockedBy: territory 620, level, previous |
| 115 | 68082 | 自由或是死亡 | 69 | 勞班、梅・娜格、莉瑟、可疑的年輕人 | 620 | 1:talk 2:talk 3:talk 4:kill 5:talk 255:report | cutscene,event-enemies,scene-zone-move | - | cap event-enemies; territory 620; steps [1] mapped by order alone; gate: steps [1] are mapped by order alone (order-dp): measure in the client ; gate: kill target BNpcBase 7565 has no BNpcName; gate: kill target BNpcBase 7494 has no BNpcName; gate: kill target BNpcBase 7536 has no BNpcName; gate: kill: event enemies + talk target (K2): kill requirement OPEN; gate: step 4 target 1020657 可疑的年輕人 has no Level-row placement |
| 116 | 68083 | 紅衣女子 | 69 | 莉瑟、奧蕾拉 | 620,635 | 1:talk 2:wait-at-location 255:report (EObj 1) | eobj-interact | - | cap eobj-interact; territory 620; territory 635; steps [1] mapped by order alone; gate: steps [1] are mapped by order alone (order-dp): measure in the client  |
| 117 | 68084 | 基拉巴尼亞湖區 | 69 | 莉瑟、阿爾菲諾、皮平 | 620,621,635 | 1:talk 2:talk 3:unknown 255:report | - | - | untyped step 3; territory 620; territory 621; territory 635; gate: step types ['unknown'] need systems not available (interact/instance/a |
| 118 | 68085 | 勝利之鑰 | 69 | 阿爾菲諾、莉瑟 | 621,686 | 1:talk 2:quest-battle 255:report (EObj 1) | quest-battle,scene-zone-move | QB 158 (sheet row Y, file N) | quest-battle-data: quest-battles/158.json; cap quest-battle; territory 621; territory 686 |
| 119 | 68086 | 尤里安傑的秘策 | 69 | 莉瑟、阿爾菲諾 | 621,684 | 1:talk 2:talk 3:talk 4:talk 5:quest-battle 255:report (EObj 1) | quest-battle | QB 5017 (sheet row N, file N) | QuestBattle row absent; quest-battle-data: quest-battles/5017.json; cap quest-battle; territory 621; territory 684; steps [4] have no completing scene mapping; steps [1, 3, 5] mapped by order alone; gate: quest battle 5017: no entry interaction aligned; gate: steps [4] have no scene mapping; gate: steps [1, 3, 5] are mapped by order alone (order-dp): measure in the c |
| 120 | 68087 | 向自由進軍 | 69 | 阿爾菲諾、勞班、阿雷恩瓦爾德、嘉恩・艾・神納、梅爾維布、艾默里克・德・博雷爾 | 621 | 1:talk 2:talk 3:talk 4:talk 255:report | cutscene | - | territory 621; steps [1, 2, 3] mapped by order alone; gate: steps [1, 2, 3] are mapped by order alone (order-dp): measure in the c |
| 121 | 68088 | 阿拉米格正門攻防 | 70 | 勞班、皮平、阿爾菲諾、白狼 | 621,687 | 1:deliver-item 2:talk 3:talk 255:report (EObj 1) | cutscene,hand-over,quest-battle,scene-zone-move | QB 167 (sheet row Y, file N) | quest-battle-data: quest-battles/167.json; cap quest-battle; territory 621; territory 687; steps [1, 3] mapped by order alone; gate: steps [1, 3] are mapped by order alone (order-dp): measure in the clie |
| 122 | 68089 | 紅蓮解放者 | 70 | 皮平、莉瑟、不滅隊兵卒、阿爾菲諾、梅・娜格、勞班、夕霧 | 621,635,679,727,1145,1146 | 1:instance-entry 2:instance-entry 3:instance-entry 4:instance-entry 5:talk 6:talk 7:talk 255:report | instance-duty,scene-zone-move | 紅蓮決戰阿拉米格 (CFC 247, t1146, Lv70, 迷宮挑戰, duty file N); 巨砲要塞帝國白山堡 (CFC 242, t1145, Lv69, 迷宮挑戰, duty file N); 神龍殲滅戰 (CFC 239, t679, Lv70, 討伐殲滅戰, duty file N) | duty-data: duties/cfc-247.json; duty-data: duties/cfc-242.json; duty-data: duties/cfc-239.json; cap instance-duty; territory 621; territory 635; territory 679; territory 727; territory 1145; territory 1146; steps [1, 2, 3, 4] mapped by order alone; gate: steps [1, 2, 3, 4] are mapped by order alone (order-dp): measure in th; gate: step 2 target 1023616 不滅隊兵卒 has no Level-row placement; gate: step 3 target 1023616 不滅隊兵卒 has no Level-row placement |
| 123 | 68498 | 冒險邀請 | 70 | 莉瑟、指定地點、阿雷恩瓦爾德 | 635 | 1:talk 255:report (EObj 1) | cutscene | - | territory 635; gate: receiver 指定地點 has no ENpcResident Level-row placement (kind EObj) |
