# E27 lane x-ew-4: Endwalker (曉月之終途) main story slice 4 of 4, positions 118-155 (6.1 tail to 6.55)

Engineering data only. Nothing was played in the original client. No game, server or listener was started, nothing was built, no .NET run, and no git write was made. Labels: MEASURED (file:line or sheet row, command output), INFERRED, OPEN.

## Result

| Item | Value |
|---|---|
| Slice | 38 quests, 70071 弗里多拉的決斷 (position 118) to 70289 邁向明日的一步 (position 155); all 38 are Lv90; previous slice ends at 70070 (position 117) |
| Registered (in register.json `quests`) | **0** |
| Draft definitions (only already-served capabilities, `registered:false enabled:false`) | **15**: 70071, 70131, 70134, 70136, 70206, 70207, 70214, 70273, 70279, 70280, 70281, 70282, 70283, 70285, 70287 |
| OPEN with exact blocker | **38 of 38** (`register.json` `notRegistered`, table in section 5) |
| Blocked by territory alone | 2 (70206, 70287; scene dispatch is determined for both, basis speaker-join) |
| `git apply --check` | passes at HEAD c8be4ac6 (last step of the lane) |

Top open item: **none of the 37 TerritoryTypes used by the slice has NPC data** (`data/original-client/npcs/<id>.json`; 0 of 37 present, MEASURED by the checker), led by 963 拉札漢 (16 quests), 958 加雷馬 (11), 962 舊薩雷安 (7), 959 嘆息海 (6), 957 薩維奈島, 1162 紅月, 819 水晶都 (5 each).

## 1. Order and slice (MEASURED)

- Order: Quest rows with Expansion=4 and JournalGenre 11 (曉月之終途) or 12 (嶄新的冒險) that have a ScenarioTree row, sorted by (ScenarioTree.Column6, row id). Quest.exh hash pinned by `tools/story/tc-layout.json`; the builder and checker re-read the sheets. Result: 155 quests. Same set as the projection `inMsq` set of Expansion 4 in `data/story/quests/quests/*.json` (asserted by the builder) and every PreviousQuest that is inside the set comes earlier in the order (asserted); the only prerequisite outside the set is 69602.
- Slice rule (INFERRED convention, same as x-ew-1/2/3, x-hw-3, x-sb-2/4): `divmod(155, 4)` gives sizes 39, 39, 39, 38; slice 4 = last 38 = positions 118-155. x-ew-3's patch ends at 70070 (grep of its patch), so my first quest 70071 (previous 70070) joins it without gap or overlap. Slice 1/2/3 builders use the same divmod.
- Version tag per quest = `ScenarioTree.Column4` image name `T_VERnnn_..` (MEASURED, stored as `scenarioImage`/`versionTag` in inventory.json): 610 x1 (70071), 620 x9, 630 x9, 640 x9, 650 x7, 655 x3. The task text says 6.0-6.55; tags 600/610 belong to slices 1-3. Sub-patch splitting is not derived (local data has no finer field).
- Clue cross-check: `work/codex/ew-base/routes/main.json` has the identical 155-id order (`orderCheck.equalsCodexMainJson=true`); its version counts 108/10/9/9/9/7/3 equal mine for 620-655. Codex is a CLUE only; every name and id below is read from the sheets.

## 2. Delivered (patch `0001-e27-x-ew-4.patch`, 18 NEW files, modifies nothing)

| File | Content |
|---|---|
| data/original-client/quests/e27-x-ew-4/register.json | inert register: slice facts, `quests` (empty), `draftsOnly` (15), `onlyTerritoryBlocked`, `onlyAreaBlocked`, `notRegistered` (38 with blocker kinds), `territories` (37 rows: bg, PlaceName, NPC-data flag, authority flag, using quests) |
| .../inventory.json | per-quest inventory: position, id, TC name, level, version tag, previous, issuer/receiver with placement and exact-instance flag, steps and kinds, targets, cutscene ids, items, rewards, duty/QB, scene-map facts, capabilities, closed capabilities, blockers |
| .../<id>.json x15 | draft definitions (steps, placements, rewards, per-scene speaker keys and cutscene ids, scene-map candidates, blockers). Not in the definitions-e25d schema; not loadable as a catalog |
| .../check_xew4.py | read-only checker, `--selftest` plants 9 mistakes |

Lane folder extras (not in the patch): `build_xew4.py <repo> <out>` regenerates everything (adapted from x-ew-2's builder; slice number, version tag, scenarioImage added), `make_patch.py <scratch> <patch>`, `check_xew4.py` (same file as in the patch).

**Switches / inertness:** none, no HOOKS.md. The folder is inert until an integrator reads it. Nothing in `src/`, `tools/` or `work/original-client-run/` names `e27-x-ew-4` (grep MEASURED).

**Register rule:** a quest goes into `quests` only if every territory has NPC data, every capability is in `FrontServedCapabilities` (guild-join, scene-zone-move, hand-over, cutscene; `src/Reimagined.Runs/ClientQuests.cs`, asserted by the builder), no QB/duty and scene-map.json says complete with a non-inferred basis. Result 0. Drafts are written whenever there is no closed capability, QB or duty, even if territory or scene dispatch still blocks.

## 3. Checker

Run (read-only): `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-x-ew-4/check_xew4.py --selftest` from the repo root after the patch is applied (or `check_xew4.py` in this folder; env `XEW4_ROOT`, `XEW4_DIR` override). It re-derives the slice from the TC sheets and checks: slice ids/sizes/previousSliceLast, names, levels, previous lists, issuer/receiver/target names against ENpcResident, ScenarioTree image, position, territory-served claims against `data/original-client/npcs/`, closed-capability consistency, registered quests have none, drafts inert and free of closed capability/QB/duty, none of the slice already in playable.json, bg/PlaceName per territory. MEASURED run: `check_xew4: 0 failures, 9 selftests caught` (on the scratch build, identical bytes to the patch contents).

## 4. Duties, trials and solo instances in the slice (names verbatim from the sheets)

| quest | kind | id | instance / territory | data in project |
|---|---|---|---|---|
| 70128 追尋阿珠達雅的蹤跡 | duty (迷宮挑戰) | IC 88 (INSTANCEDUNGEON0), CFC 869 | 異界孤城特羅亞宮廷, t1070 特羅亞宮廷, Lv90 | none: data/original-client/duties/cfc-869.json absent; boss BNpcBase 0 in the quest column -> boss BNpcName/placement OPEN |
| 70130 失傳的力量 | quest battle (solo instance) | QB 5062 (QUESTBATTLE0) | no QuestBattle sheet row with this id -> territory unknown | none: data/original-client/quest-battles/5062.json absent |
| 70133 風的領域 | duty (討伐殲滅戰) | IC 20084 (INSTANCEDUNGEON0), CFC 870 | 巴爾巴莉希亞殲滅戰, t1071 咒髮風塔, Lv90 | none: data/original-client/duties/cfc-870.json absent; boss BNpcBase 0 in the quest column -> boss BNpcName/placement OPEN |
| 70209 一塊麵包的交易 | quest battle (solo instance) | QB 5065 (QUESTBATTLE0) | no QuestBattle sheet row with this id -> territory unknown | none: data/original-client/quest-battles/5065.json absent |
| 70210 氣息的真相 | duty (迷宮挑戰) | IC 89 (INSTANCEDUNGEON0), CFC 896 | 雪山奧窟冥魂石洞, t1097 冥魂石洞, Lv90 | none: data/original-client/duties/cfc-896.json absent; boss BNpcBase 0 in the quest column -> boss BNpcName/placement OPEN |
| 70213 高貝扎的打算 | duty (討伐殲滅戰) | IC 20086 (INSTANCEDUNGEON0), CFC 886 | 盧比坎特殲滅戰, t1095 試煉之山, Lv90 | none: data/original-client/duties/cfc-886.json absent; boss BNpcBase 0 in the quest column -> boss BNpcName/placement OPEN |
| 70272 打開昏暗之門前的準備 | duty (迷宮挑戰) | IC 90 (INSTANCEDUNGEON0), CFC 822 | 間歇靈泉哈姆島, t1126 哈姆島, Lv90 | none: data/original-client/duties/cfc-822.json absent; boss BNpcBase 0 in the quest column -> boss BNpcName/placement OPEN |
| 70278 墮入黑暗 | duty (討伐殲滅戰) | IC 20089 (INSTANCEDUNGEON0), CFC 949 | 高貝扎殲滅戰, t1140 立方魔法陣, Lv90 | none: data/original-client/duties/cfc-949.json absent; boss BNpcBase 0 in the quest column -> boss BNpcName/placement OPEN |
| 70284 虛無界的英雄 | duty (迷宮挑戰) | IC 91 (INSTANCEDUNGEON0), CFC 823 | 異界深淵月面地下溪谷, t1164 月面地下溪谷, Lv90 | none: data/original-client/duties/cfc-823.json absent; boss BNpcBase 0 in the quest column -> boss BNpcName/placement OPEN |
| 70284 虛無界的英雄 | duty (討伐殲滅戰) | IC 20091 (INSTANCEDUNGEON1), CFC 964 | 澤羅姆斯殲滅戰, t1168 紅月深處, Lv90 | none: data/original-client/duties/cfc-964.json absent; boss BNpcBase 0 in the quest column -> boss BNpcName/placement OPEN |
| 70288 那雙眼中映出的是 | quest battle (solo instance) | QB 5067 (QUESTBATTLE0) | no QuestBattle sheet row with this id -> territory unknown | none: data/original-client/quest-battles/5067.json absent |

All 8 duties and 3 quest battles stay closed blockers. QB 5062/5065/5067 have no row in the QuestBattle sheet (builder note); `work/codex` also lists them as placementCandidate null (xrev-曉月-a C9, clue).

## 5. Territories used by the slice (TerritoryType rows; NPC data = `data/original-client/npcs/<id>.json`)

37 territories, 0 with NPC data, 0 in the authority index. This is a blocker for all 38 quests; each needs the NPC/EObj/popRange data of the territory before any quest there can be served. Shortest live/data work: generate the territory NPC data for the top rows (963, 958, 962, 957, 959, 819) with the existing territory tooling; no new scan.

| TerritoryType | bg | place name (TerritoryType Column5 -> PlaceName) | NPC data | authority serves | used by |
|---|---|---|---|---|---|
| 635 | g3t1 | 神拳痕 | NO | None | 70071 |
| 815 | n4f3 | 安穆・艾蘭 | NO | None | 70282 |
| 817 | n4f5 | 拉凱提卡大森林 | NO | None | 70282 |
| 819 | n4t1 | 水晶都 | NO | None | 70280,70281,70282,70283,70286 |
| 820 | n4t2 | 遊末邦 | NO | None | 70281,70282 |
| 844 | n4e1 | 觀星室 | NO | None | 70283,70286 |
| 956 | k5f1 | 迷津 | NO | None | 70272 |
| 957 | m5f1 | 薩維奈島 | NO | None | 70071,70128,70212,70213,70214 |
| 958 | m5f2 | 加雷馬 | NO | None | 70207,70208,70209,70210,70211,70212,70273,70274,70275,70276,70285 |
| 959 | u5f1 | 嘆息海 | NO | None | 70276,70277,70278,70279,70283,70285 |
| 962 | k5t1 | 舊薩雷安 | NO | None | 70272,70273,70285,70286,70287,70288,70289 |
| 963 | m5t1 | 拉札漢 | NO | None | 70071,70128,70134,70135,70136,70206,70207,70212,70214,70271,70272,70279,70280,70283,70286,70287 |
| 987 | k5e1 | 正廳 | NO | None | 70289 |
| 1056 | m5d4_event | 阿爾扎達爾海底遺跡群 | NO | None | 70071,70128 |
| 1070 | z5d1 | 特羅亞宮廷 | NO | None | 70128 |
| 1071 | z5fa | 咒髮風塔 | NO | None | 70133 |
| 1077 | z5e4 | 零的領域 | NO | None | 70131,70132,70133,70134 |
| 1078 | m5e4 | 雲使宮客房 | NO | None | 70134,70135,70136 |
| 1089 | z5d1_event | 特羅亞宮廷 | NO | None | 70128,70129,70130,70131 |
| 1091 | ec046 | 特羅亞宮廷 | NO | None | 70130 |
| 1092 | z5fa_event | 咒髮風塔 | NO | None | 70133 |
| 1095 | m5fa | 試煉之山 | NO | None | 70213 |
| 1097 | m5d5 | 冥魂石洞 | NO | None | 70210 |
| 1119 | m5d5_event | 冥魂石洞 | NO | None | 70210,70211 |
| 1120 | ec048 | 加雷馬 | NO | None | 70209 |
| 1125 | m5e6 | 劍岩 | NO | None | 70213 |
| 1126 | k5d2 | 哈姆島 | NO | None | 70272 |
| 1140 | z5fb | 立方魔法陣 | NO | None | 70278 |
| 1159 | z5fb_event | 立方魔法陣 | NO | None | 70278 |
| 1160 | m5e7 | 元老院站 | NO | None | 70274 |
| 1161 | m5e5 | 艾斯蒂尼安的房間 | NO | None | 70271,70272 |
| 1162 | z5e5 | 紅月 | NO | None | 70277,70278,70283,70284,70285 |
| 1164 | z5d2 | 月面地下溪谷 | NO | None | 70284 |
| 1168 | z5fc | 紅月深處 | NO | None | 70284 |
| 1177 | ec049 | 哈姆島 | NO | None | 70288 |
| 1181 | z5fc_event | 紅月深處 | NO | None | 70284 |
| 1184 | z5d2_event | 月面地下溪谷 | NO | None | 70284 |


## 6. Capability and scene summary (MEASURED from the builder)

- Closed capabilities: eobj-interact 23 quests (counts PopRange/area steps too; 3 quests, 70132 70135 70286, are `area-only` = arrival-type steps with no EObj, listed in `onlyAreaBlocked`; whether the server's arrival route serves these is OPEN), instance-duty 7 quests (8 duties), quest-battle 3 (70130, 70209, 70288), event-enemies 2 (70208, 70275), emote 1 (70276).
- hand-over: no quest in the slice has a trade step (0).
- Scene dispatch (scene-map.json): 11 complete (3 speaker-join: 70206, 70209, 70287; 8 inferred-order), 27 incomplete. Blocker kinds: territory-not-served 38, scene-dispatch-open 27, unserved-capability 23, scene-dispatch-inferred 8.
- Quests that need only served capabilities (cutscene + talk) and therefore have a draft: the 15 listed above. Their remaining blockers: all 15 territory; 9 also scene dispatch open (70071 70134 70136 70214 70273 70279 70281 70283 70285), 4 inferred-order (70131 70207 70280 70282); 70206 and 70287 territory only.
- Overlaps with other lanes (grep of the 38 ids over `work/e27/lanes/*/register.json`): none. x-ew-3 ends at 70070. Mentions without definitions: xrev-曉月-a review (70128/70133/70210/70278/70284 Codex service proposals, C6 overlapping Codex proposals), clue only.

## 7. Per-quest inventory (id, TC name, Lv, NPCs, territories, steps, capabilities, duties, scene map, blocker kinds)

Steps column: seq:kinds (255 = turn-in). Territories marked * have no NPC data.

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 118 | 70071 | 弗里多拉的決斷 | 90 | 70070 | 雅・修朵拉 -> 瓦爾桑; 年輕的加隆德煉鐵廠員工 / 尼答娜 / 雅・修朵拉 / 瓦爾桑 | 635*,957*,963*,1056* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 119 | 70128 | 追尋阿珠達雅的蹤跡 | 90 | 70071 | 瓦爾桑 -> 雅・修朵拉; 雅・修朵拉 / 壯年星戰士 / 瓦爾桑 / 雅・修朵拉 | 957*,963*,1056*,1070*,1089* | 1:talk 2:talk 3:standby+talk 4:area 5:area 255:standby+talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 88 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 120 | 70129 | 黑暗的殘渣 | 90 | 70128 | 瓦爾桑 -> 雅・修朵拉; 正在低吼的妖異 / 窺探情況的妖異 / 陷入陶醉的妖異 / 害怕的妖異 / 指定地點(EObj) / 雅・修朵拉 | 1089* | 1:talk 2:interact-eobj 3:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 121 | 70130 | 失傳的力量 | 90 | 70129 | 黑衣妖異 -> 雅・修朵拉; 黑衣妖異 / 瓦爾桑 / 零 / 雅・修朵拉 | 1089*,1091* | 1:talk 2:talk 3:talk 4:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5062 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 122 | 70131 | 在黑暗中摸索 | 90 | 70130 | 艾斯蒂尼安 -> 零; 窺探情況的妖異 / 陷入陶醉的妖異 / 害怕的妖異 / 瓦爾桑 / 零 / 零 | 1077*,1089* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 123 | 70132 | 逃避的盡頭 | 90 | 70131 | 零 -> 艾斯蒂尼安; 零 / 眼神虛無的妖異 / 平易近人的妖異 / 飢餓的妖異 / 零 / 零 / 零 / 零 / 西里阿多 / 零 / 西里阿多 / 零 / 西里阿多 / 零 / 艾斯蒂尼安 | 1077* | 1:talk 2:talk 3:area+talk 4:area+talk 5:area+standby+talk 6:talk 7:talk 8:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 124 | 70133 | 風的領域 | 90 | 70132 | 零 -> 雅・修朵拉; 乘上尼斯洛(EObj) / 雅・修朵拉 | 1071*,1077*,1092* | 1:interact-eobj 2:area 3:area 4:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 20084 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 125 | 70134 | 從虛無界歸來 | 90 | 70133 | 瓦爾桑 -> 雲使宮的官員; 逃亡的妖異 / 瓦爾桑 / 雲使宮的官員 | 963*,1077*,1078* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 126 | 70135 | 光明的世界 | 90 | 70134 | 雅・修朵拉 -> 零; 梅麗德 / 雲使宮的官員 / 零 / 彌利爾 / 零 / 瓦爾桑 / 零 / 瓦爾桑 / 伊娑 / 零 / 瓦爾桑 / 零 / 瓦爾桑 / 零 | 963*,1078* | 1:talk 2:talk 3:talk 4:talk 5:area+talk 6:talk 7:area+talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 127 | 70136 | 禁斷的記憶 | 90 | 70135 | 瓦爾桑 -> 瓦爾桑; 雲使宮的官員 / 瓦爾桑 | 963*,1078* | 1:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 128 | 70206 | 再次前往虛無界 | 90 | 70136 | 瓦爾桑 -> 瓦爾桑; 零 / 瓦爾桑 | 963* | 1:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 129 | 70207 | 北地的重逢 | 90 | 70206 | 艾斯蒂尼安 -> 阿爾菲諾; 艾斯蒂尼安 / 尤盧斯 / 阿莉塞 / 阿莉塞 / 開朗的技師 / 阿爾菲諾 | 958*,963* | 1:talk 2:talk 3:talk 4:talk 5:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 130 | 70208 | 溫暖的家 | 90 | 70207 | 阿爾菲諾 -> 阿莉塞; 阿莉塞 / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) | 958* | 1:talk 2:area+kill 255:area | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 131 | 70209 | 一塊麵包的交易 | 90 | 70208 | 第一軍團士兵 -> 阿莉塞; 阿爾菲諾 / 阿莉塞 | 958*,1120* | 1:talk 2:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5065 | complete/speaker-join | territory-not-served,unserved-capability |
| 132 | 70210 | 氣息的真相 | 90 | 70209 | 阿爾菲諾 -> 雅・修朵拉; 指定地點(EObj) / 開朗的技師 / 雅・修朵拉 | 958*,1097*,1119* | 1:interact-eobj 2:talk 3:area 4:area 255:standby+talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 89 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 133 | 70211 | 弗里多拉的想法 | 90 | 70210 | 瓦爾桑 -> 阿爾菲諾; 阿爾菲諾 / 指定地點(EObj) / 指定地點(EObj) / 指定地點(EObj) / 阿爾菲諾 | 958*,1119* | 1:standby+talk 2:area 3:interact-eobj+standby 4:interact-eobj+standby 5:interact-eobj+standby 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 134 | 70212 | 阻斷之光 | 90 | 70211 | 零 -> 納卜狄恩; 指定地點(EObj) / 零 / 納卜狄恩 | 957*,958*,963* | 1:interact-eobj 2:talk 3:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 135 | 70213 | 高貝扎的打算 | 90 | 70212 | 納卜狄恩 -> 零; 凱塔奴爾 / 斯剌馬爾 / 零 | 957*,1095*,1125* | 1:talk 2:talk 3:area 4:area 5:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 20086 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 136 | 70214 | 天之祝祭，地之鳴動 | 90 | 70213 | 零 -> 瓦爾桑; 態度溫和的官吏 / 瓦爾桑 | 957*,963* | 1:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 137 | 70271 | 尋味拉札漢 | 90 | 70214 | 瓦爾桑 -> 雲使宮的官員; 零 / 裝滿香辛料的袋子(EObj) / 零 / 雲使宮的官員 | 963*,1161* | 1:talk 2:interact-eobj 3:area 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 138 | 70272 | 打開昏暗之門前的準備 | 90 | 70271 | 尤里安傑 -> 尤里安傑; 尤里安傑 / 尤里安傑 / 歐吉卡・岑吉卡 / 瑪格拉特 / 開朗的船夫 / 尤里安傑 | 956*,962*,963*,1126*,1161* | 1:talk 2:talk 3:talk 4:talk 5:area 6:talk 7:area 8:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 90 | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 139 | 70273 | 乙太供給計畫 | 90 | 70272 | 尤里安傑 -> 零; 露琪亞 / 阿爾菲諾 / 安靜的男性 / 認真的少年 / 懦弱的老年女性 / 馬利烏斯 / 波培亞 / 零 | 958*,962* | 1:talk 2:talk 3:talk 255:talk | - (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 140 | 70274 | 加雷馬的現狀 | 90 | 70273 | 尤盧斯 -> 梅提烏斯; 瓦爾桑 / 瓦爾桑 / 裝有青磷水的桶(EObj) / 堆積的物資(EObj) / 馬庫斯 / 佩拉加 / 瓦爾桑 / 馬克西馬 / 梅提烏斯 | 958*,1160* | 1:talk 2:talk 3:interact-eobj+talk 4:talk 5:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 141 | 70275 | 和解之後…… | 90 | 70274 | 尤盧斯 -> 零; (BNpcBase) / 梅提烏斯 / 零 | 958* | 1:area+kill 2:talk 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 142 | 70276 | 月球上的「劍」 | 90 | 70275 | 尤里安傑 -> 生命威; 尤里安傑 / 雅・修朵拉 / 生命威 / 指定地點(EObj) / 地形威 / 愛睏威 / 歌鳴威 / 成長威 / 生命威 | 958*,959* | 1:talk 2:talk 3:talk 4:interact-eobj 5:talk 255:talk | cutscene,emote,eobj-interact (emote,eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 143 | 70277 | 虛無界的月球 | 90 | 70276 | 尤里安傑 -> 零; 雅・修朵拉 / 探索地點(EObj) / 探索地點(EObj) / 探索地點(EObj) / 零 | 959*,1162* | 1:talk 2:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 144 | 70278 | 墮入黑暗 | 90 | 70277 | 零 -> 零; 零 | 959*,1140*,1159*,1162* | 1:area 2:area 3:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 20089 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 145 | 70279 | 負罪的王座 | 90 | 70278 | 雅・修朵拉 -> 瓦爾桑; 尤里安傑 / 態度溫和的官吏 / 瓦爾桑 | 959*,963* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 146 | 70280 | 驅除黑暗之光 | 90 | 70279 | 瓦爾桑 -> 零; 瓦爾桑 / 拜克・拉各 / 琳 / 零 | 819*,963* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 147 | 70281 | 奔走的英雄 | 90 | 70280 | 琳 -> 零; 采・努茲 / 零 / 投身重建的市民 / 認真的士兵 / 不安的醉客 / 零 / 琳 / 采・努茲 / 零 / 琳 / 零 | 819*,820* | 1:talk 2:talk 3:talk 4:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 148 | 70282 | 命運的反叛者 | 90 | 70281 | 零 -> 零; 魯納爾 / 魯納爾 / 達維斯 / 零 / 卡薩德 / 零 | 815*,817*,819*,820* | 1:talk 2:talk 3:talk 4:talk 5:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 149 | 70283 | 超越時空的思念 | 90 | 70282 | 琳 -> 零; 拜克・拉各 / 瓦爾桑 / 生命威 / 零 | 819*,844*,959*,963*,1162* | 1:talk 2:talk 3:talk 255:standby+talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 150 | 70284 | 虛無界的英雄 | 90 | 70283 | 瓦爾桑 -> 零; 零 / 零 | 1162*,1164*,1168*,1181*,1184* | 1:area 2:area 3:standby+talk 4:area 5:area 6:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 91; IC 20091 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 151 | 70285 | 月龍歸來 | 90 | 70284 | 弗里多拉 -> 阿泰莉絲; 生命威 / 尤盧斯 / 阿泰莉絲 | 958*,959*,962*,1162* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 152 | 70286 | 光明的起點 | 90 | 70285 | 雅・修朵拉 -> 瓦爾桑; 衛兵團的守衛 / 萊楠 / 態度溫和的官吏 / 雅・修朵拉 / 瓦爾桑 | 819*,844*,962*,963* | 1:talk 2:area 3:standby+talk 4:talk 5:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 153 | 70287 | 冒險的徵兆總是猝然而至 | 90 | 70286 | 瓦爾桑 -> 可露兒; 歐吉卡・岑吉卡 / 可露兒 | 962*,963* | 1:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 154 | 70288 | 那雙眼中映出的是 | 90 | 70287 | 古・拉哈・提亞 -> 艾倫維爾; 烏克・拉瑪特 / 艾倫維爾 / 迪康 / 艾倫維爾 | 962*,1177* | 1:talk 2:area 3:talk 4:talk 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5067 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 155 | 70289 | 邁向明日的一步 | 90 | 70288 | 古・拉哈・提亞 -> 歐吉卡・岑吉卡; 色彩鮮艷的書(EObj) / 半新不舊的書籍(EObj) / 厚重皮革包裹的典籍(EObj) / 藍色封面的書(EObj) / 古・拉哈・提亞 / 古・拉哈・提亞 / 歐吉卡・岑吉卡 / 指定地點(EObj) / 歐吉卡・岑吉卡 | 962*,987* | 1:interact-eobj 2:talk 3:talk 4:talk 5:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |


## 8. Exact blockers per quest (from register.json `notRegistered`)

| id | name | blockers |
|---|---|---|
| 70071 | 弗里多拉的決斷 | territory without NPC data in data/original-client/npcs: 635 神拳痕, 957 薩維奈島, 963 拉札漢, 1056 阿爾扎達爾海底遺跡群; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('年輕的加隆德煉鐵廠員工', 0)]; 6 unassigned scenes) |
| 70128 | 追尋阿珠達雅的蹤跡 | territory without NPC data in data/original-client/npcs: 957 薩維奈島, 963 拉札漢, 1056 阿爾扎達爾海底遺跡群, 1070 特羅亞宮廷, 1089 特羅亞宮廷; closed capability: eobj-interact, instance-duty; instance content {"instruction": "INSTANCEDUNGEON0", "instanceContentId": 88, "cfcId": 869, "name": "異界孤城特羅亞宮廷", "territoryId": 1070, "territoryName": "特羅亞宮廷", "contentType": "迷宮挑戰", "levelRequired": 90, "bossBNpcBase": 0}; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('壯年星戰士', 1), ('瓦爾桑', 2), ('壯年星戰士', 3), ('壯年星戰士', 4)]; 15 unassigned scenes) |
| 70129 | 黑暗的殘渣 | territory without NPC data in data/original-client/npcs: 1089 特羅亞宮廷; closed capability: eobj-interact; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('正在低吼的妖異', 0), ('窺探情況的妖異', 0), ('陷入陶醉的妖異', 0), ('害怕的妖異', 0), ('指定地點', 1), ('黑衣妖異', 2)]; 29 unassigned scenes) |
| 70130 | 失傳的力量 | territory without NPC data in data/original-client/npcs: 1089 特羅亞宮廷, 1091 特羅亞宮廷; closed capability: eobj-interact, quest-battle; quest battle {"instruction": "QUESTBATTLE0", "questBattleId": 5062, "territoryIds": [], "territoryNames": [], "note": "no QuestBattle sheet row with this id"}; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('黑衣妖異', 0), ('零', 2)]; 9 unassigned scenes) |
| 70131 | 在黑暗中摸索 | territory without NPC data in data/original-client/npcs: 1077 零的領域, 1089 特羅亞宮廷; scene dispatch only inferred-order in scene-map.json |
| 70132 | 逃避的盡頭 | territory without NPC data in data/original-client/npcs: 1077 零的領域; closed capability: eobj-interact; scene dispatch only inferred-order in scene-map.json |
| 70133 | 風的領域 | territory without NPC data in data/original-client/npcs: 1071 咒髮風塔, 1077 零的領域, 1092 咒髮風塔; closed capability: eobj-interact, instance-duty; instance content {"instruction": "INSTANCEDUNGEON0", "instanceContentId": 20084, "cfcId": 870, "name": "巴爾巴莉希亞殲滅戰", "territoryId": 1071, "territoryName": "咒髮風塔", "contentType": "討伐殲滅戰", "levelRequired": 90, "bossBNpcBase": 0}; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('乘上尼斯洛', 0), ('乘上尼斯洛', 1), ('乘上尼斯洛', 2)]; 15 unassigned scenes) |
| 70134 | 從虛無界歸來 | territory without NPC data in data/original-client/npcs: 963 拉札漢, 1077 零的領域, 1078 雲使宮客房; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('逃亡的妖異', 0)]; 12 unassigned scenes) |
| 70135 | 光明的世界 | territory without NPC data in data/original-client/npcs: 963 拉札漢, 1078 雲使宮客房; closed capability: eobj-interact; scene dispatch only inferred-order in scene-map.json |
| 70136 | 禁斷的記憶 | territory without NPC data in data/original-client/npcs: 963 拉札漢, 1078 雲使宮客房; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('雲使宮的官員', 0)]; 7 unassigned scenes) |
| 70206 | 再次前往虛無界 | territory without NPC data in data/original-client/npcs: 963 拉札漢 |
| 70207 | 北地的重逢 | territory without NPC data in data/original-client/npcs: 958 加雷馬, 963 拉札漢; scene dispatch only inferred-order in scene-map.json |
| 70208 | 溫暖的家 | territory without NPC data in data/original-client/npcs: 958 加雷馬; closed capability: eobj-interact, event-enemies; scene dispatch only inferred-order in scene-map.json |
| 70209 | 一塊麵包的交易 | territory without NPC data in data/original-client/npcs: 958 加雷馬, 1120 加雷馬; closed capability: eobj-interact, quest-battle; quest battle {"instruction": "QUESTBATTLE0", "questBattleId": 5065, "territoryIds": [], "territoryNames": [], "note": "no QuestBattle sheet row with this id"} |
| 70210 | 氣息的真相 | territory without NPC data in data/original-client/npcs: 958 加雷馬, 1097 冥魂石洞, 1119 冥魂石洞; closed capability: eobj-interact, instance-duty; instance content {"instruction": "INSTANCEDUNGEON0", "instanceContentId": 89, "cfcId": 896, "name": "雪山奧窟冥魂石洞", "territoryId": 1097, "territoryName": "冥魂石洞", "contentType": "迷宮挑戰", "levelRequired": 90, "bossBNpcBase": 0}; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('開朗的技師', 1), ('開朗的技師', 3)]; 27 unassigned scenes) |
| 70211 | 弗里多拉的想法 | territory without NPC data in data/original-client/npcs: 958 加雷馬, 1119 冥魂石洞; closed capability: eobj-interact; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('結實的桶', 1), ('沒有底的桶', 1), ('腐朽的桶', 1), ('開了洞的桶', 1), ('開朗的技師', 1), ('指定地點', 2), ('指定地點', 3), ('指定地點', 4)]; 26 unassigned scenes) |
| 70212 | 阻斷之光 | territory without NPC data in data/original-client/npcs: 957 薩維奈島, 958 加雷馬, 963 拉札漢; closed capability: eobj-interact; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('庫提尤', 2), ('伊穆胡狄', 2)]; 10 unassigned scenes) |
| 70213 | 高貝扎的打算 | territory without NPC data in data/original-client/npcs: 957 薩維奈島, 1095 試煉之山, 1125 劍岩; closed capability: eobj-interact, instance-duty; instance content {"instruction": "INSTANCEDUNGEON0", "instanceContentId": 20086, "cfcId": 886, "name": "盧比坎特殲滅戰", "territoryId": 1095, "territoryName": "試煉之山", "contentType": "討伐殲滅戰", "levelRequired": 90, "bossBNpcBase": 0}; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('凱塔奴爾', 0), ('斯剌馬爾', 1), ('斯剌馬爾', 2), ('斯剌馬爾', 3)]; 13 unassigned scenes) |
| 70214 | 天之祝祭，地之鳴動 | territory without NPC data in data/original-client/npcs: 957 薩維奈島, 963 拉札漢; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('態度溫和的官吏', 0)]; 4 unassigned scenes) |
| 70271 | 尋味拉札漢 | territory without NPC data in data/original-client/npcs: 963 拉札漢, 1161 艾斯蒂尼安的房間; closed capability: eobj-interact; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('裝滿香辛料的袋子', 1)]; 19 unassigned scenes) |
| 70272 | 打開昏暗之門前的準備 | territory without NPC data in data/original-client/npcs: 956 迷津, 962 舊薩雷安, 963 拉札漢, 1126 哈姆島, 1161 艾斯蒂尼安的房間; closed capability: eobj-interact, instance-duty; instance content {"instruction": "INSTANCEDUNGEON0", "instanceContentId": 90, "cfcId": 822, "name": "間歇靈泉哈姆島", "territoryId": 1126, "territoryName": "哈姆島", "contentType": "迷宮挑戰", "levelRequired": 90, "bossBNpcBase": 0}; scene dispatch only inferred-order in scene-map.json |
| 70273 | 乙太供給計畫 | territory without NPC data in data/original-client/npcs: 958 加雷馬, 962 舊薩雷安; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('安靜的男性', 2), ('認真的少年', 2), ('懦弱的老年女性', 2), ('馬利烏斯', 2), ('波培亞', 2)]; 13 unassigned scenes) |
| 70274 | 加雷馬的現狀 | territory without NPC data in data/original-client/npcs: 958 加雷馬, 1160 元老院站; closed capability: eobj-interact; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('瓦爾桑', 0), ('瓦爾桑', 1), ('裝有青磷水的桶', 2), ('堆積的物資', 2), ('馬庫斯', 3), ('佩拉加', 3), ('瓦爾桑', 4), ('馬克西馬', 5)]; 48 unassigned scenes) |
| 70275 | 和解之後…… | territory without NPC data in data/original-client/npcs: 958 加雷馬; closed capability: eobj-interact, event-enemies; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('梅提烏斯', 1)]; 11 unassigned scenes) |
| 70276 | 月球上的「劍」 | territory without NPC data in data/original-client/npcs: 958 加雷馬, 959 嘆息海; closed capability: emote, eobj-interact; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('指定地點', 3), ('地形威', 4), ('愛睏威', 4), ('歌鳴威', 4), ('成長威', 4)]; 43 unassigned scenes) |
| 70277 | 虛無界的月球 | territory without NPC data in data/original-client/npcs: 959 嘆息海, 1162 紅月; closed capability: eobj-interact; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('探索地點', 1), ('探索地點', 1), ('探索地點', 1)]; 16 unassigned scenes) |
| 70278 | 墮入黑暗 | territory without NPC data in data/original-client/npcs: 959 嘆息海, 1140 立方魔法陣, 1159 立方魔法陣, 1162 紅月; closed capability: eobj-interact, instance-duty; instance content {"instruction": "INSTANCEDUNGEON0", "instanceContentId": 20089, "cfcId": 949, "name": "高貝扎殲滅戰", "territoryId": 1140, "territoryName": "立方魔法陣", "contentType": "討伐殲滅戰", "levelRequired": 90, "bossBNpcBase": 0}; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('探索地點', 0), ('移動到立方魔法陣', 1), ('高貝扎', 2), ('移動到立方魔法陣', 2), ('移動到紅月', 2)]; 14 unassigned scenes) |
| 70279 | 負罪的王座 | territory without NPC data in data/original-client/npcs: 959 嘆息海, 963 拉札漢; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('態度溫和的官吏', 1)]; 10 unassigned scenes) |
| 70280 | 驅除黑暗之光 | territory without NPC data in data/original-client/npcs: 819 水晶都, 963 拉札漢; scene dispatch only inferred-order in scene-map.json |
| 70281 | 奔走的英雄 | territory without NPC data in data/original-client/npcs: 819 水晶都, 820 遊末邦; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('采・努茲', 0), ('投身重建的市民', 2), ('認真的士兵', 2), ('不安的醉客', 2), ('琳', 2), ('采・努茲', 3), ('琳', 3)]; 9 unassigned scenes) |
| 70282 | 命運的反叛者 | territory without NPC data in data/original-client/npcs: 815 安穆・艾蘭, 817 拉凱提卡大森林, 819 水晶都, 820 遊末邦; scene dispatch only inferred-order in scene-map.json |
| 70283 | 超越時空的思念 | territory without NPC data in data/original-client/npcs: 819 水晶都, 844 觀星室, 959 嘆息海, 963 拉札漢, 1162 紅月; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('拜克・拉各', 0)]; 12 unassigned scenes) |
| 70284 | 虛無界的英雄 | territory without NPC data in data/original-client/npcs: 1162 紅月, 1164 月面地下溪谷, 1168 紅月深處, 1181 紅月深處, 1184 月面地下溪谷; closed capability: eobj-interact, instance-duty; instance content {"instruction": "INSTANCEDUNGEON0", "instanceContentId": 91, "cfcId": 823, "name": "異界深淵月面地下溪谷", "territoryId": 1164, "territoryName": "月面地下溪谷", "contentType": "迷宮挑戰", "levelRequired": 90, "bossBNpcBase": 0}; instance content {"instruction": "INSTANCEDUNGEON1", "instanceContentId": 20091, "cfcId": 964, "name": "澤羅姆斯殲滅戰", "territoryId": 1168, "territoryName": "紅月深處", "contentType": "討伐殲滅戰", "levelRequired": 90, "bossBNpcBase": 0}; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('移動到紅月', 0), ('移動到紅月', 1), ('移動到溪谷深處', 1), ('移動到紅月', 3), ('移動到溪谷深處', 3), ('移動到紅月', 4), ('移動到溪谷深處', 4), ('移動到紅月深處', 4), ('移動到紅月深處', 5), ('返回紅月', 5), ('移動到紅月', 5)]; 35 unassigned scenes) |
| 70285 | 月龍歸來 | territory without NPC data in data/original-client/npcs: 958 加雷馬, 959 嘆息海, 962 舊薩雷安, 1162 紅月; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('尤盧斯', 1)]; 11 unassigned scenes) |
| 70286 | 光明的起點 | territory without NPC data in data/original-client/npcs: 819 水晶都, 844 觀星室, 962 舊薩雷安, 963 拉札漢; closed capability: eobj-interact; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('衛兵團的守衛', 0), ('衛兵團的守衛', 1), ('態度溫和的官吏', 3)]; 18 unassigned scenes) |
| 70287 | 冒險的徵兆總是猝然而至 | territory without NPC data in data/original-client/npcs: 962 舊薩雷安, 963 拉札漢 |
| 70288 | 那雙眼中映出的是 | territory without NPC data in data/original-client/npcs: 962 舊薩雷安, 1177 哈姆島; closed capability: eobj-interact, quest-battle; quest battle {"instruction": "QUESTBATTLE0", "questBattleId": 5067, "territoryIds": [], "territoryNames": [], "note": "no QuestBattle sheet row with this id"}; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('迪康', 3)]; 9 unassigned scenes) |
| 70289 | 邁向明日的一步 | territory without NPC data in data/original-client/npcs: 962 舊薩雷安, 987 正廳; closed capability: eobj-interact; scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: [('色彩鮮艷的書', 0), ('半新不舊的書籍', 0), ('厚重皮革包裹的典籍', 0), ('藍色封面的書', 0), ('指定地點', 4)]; 7 unassigned scenes) |

## 9. OPEN and shortest measurements

1. Territory NPC data for 37 territories (section 5). Shortest: produce `data/original-client/npcs/<t>.json` for 963/958/962 first (they appear in 27 of the 38 quests), then re-run the builder: `build_xew4.py` flips the territory blocker per quest.
2. Scene dispatch: 27 quests lack a complete scene map; 8 are inferred-order only (never live checked).
3. Closed capabilities: eobj-interact (23), instance-duty (7), quest-battle (3), event-enemies (2), emote (1); none served by the front.
4. Duty/QB data: no cfc/QB file for the 11 entries; boss BNpcName/placement unknown.
5. Nothing here was run in the client; level ramp Lv90 (all 38 are Lv90) to quest offering is not measured; quest EXP amounts are not recovered (expFactor only).
