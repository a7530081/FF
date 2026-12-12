# xdef-hw-1 STATUS (2026-12-13)

Lane: full definitions for 蒼天 main story slice 1 of 4 (chain positions 1-35, 67116 前往伊修加爾德 .. 67150 骨頜族蠻神). Engineering data only; nothing was played, no game/server/listener started, no git write, nothing in the main tree touched outside this folder. Labels: MEASURED (file/sheet/command output), INFERRED (rule), OPEN (exact missing datum).

## Result
| item | value |
|---|---|
| quests defined | 35 of 35 (`<id>.json` + `scenes/<id>.json`) |
| `definition.open == []` | 16: 67116 67117 67118 67119 67121 67122 67125 67126 67127 67129 67132 67136 67138 67144 67145 67149 ("complete" = no missing datum in the definition; not playable, not seen in the client) |
| open items | 61 = 30 scene pins, 18 kill names, 13 event-object placements |
| interaction confidence (471), pipeline values | structure 71, join 200, order-exact 56, order-dp 144; 26 order-dp interactions carry an extra `isAcceptPin` (separate field, Method 3) |
| kill targets (23 BNpcBase groups) | 5 bound to a BNpcName row (quest text macro), 18 unresolved |
| play gates | closed capabilities (quests): eobj-interact 7, event-enemies 10, quest-battle 5, emote 1; QuestBattle ids without data file 5; territories not served [398, 455, 456, 457, 460, 479] |
| patch | 73 new files, `git apply --check` OK; applied in a scratch repo: check.py 0 problems, test_check.py 0 failures (36 cases: real data + 35 mutations) |

## Slice facts (MEASURED data/story/msq/chain.json, 138 quests, sizes 35/35/34/34)
- 67150 is chain position 35 = last of this slice; defined here (x-hw-2 also lists it first: owned by this lane). 67181 豁達的尊杜族 is position 70 (slice 2 by the same sizes); not defined here, still needs an inventory row in x-hw-2/3 (WAVE4 point 7). 68498 is Stormblood (x-sb lanes).
- Join: 67133 蒼天騎士 needs 67125 AND 67132.

## Method
1. NPC tables: the blk-npcs-hw patch applied in a scratch dir; the builder reads tables there first, then the repo (397 401 419 433 from the patch; 418 etc. from HEAD).
2. Records and scene maps: the vendored side-north pipeline (work/e27/lanes/side-north/FINAL/tools/pipeline: build_quest_steps.build_record, build_scenes.build_one = scene_mapper slot/unit alignment) driven for exactly the 35 ids, E27SN_REPO=repo, E27SN_OUT=scratch. Slots come from the Quest sheet QuestListenerParams (MEASURED), scene runs from the decoded client Lua (data/story/scenes), alignment is the lane-scenes monotone DP (INFERRED; work/lane-scenes/PATCH.md validation: structure 0.953, join 0.871, order-exact 1.0, order-dp 0.554 vs Sapphire 3.3, in-sample).
3. Extra pin `isAcceptPin` (this lane, INFERRED, NOT covered by the lane-scenes validation): when the count of IsAcceptEvent true-branch listeners equals the count of OnScene units (offer+accepted merged; x-hw-1 rule), listener i <-> unit i. An order-dp interaction whose head scene equals that pairing gets `isAcceptPin` (definitions) / `e28IsAcceptPin` + `isAcceptPin: true` (scene maps). `confidence` is NEVER changed (stays order-dp), so the existing front gate does not admit it. Not pinned when the quest's listener order is inconsistent with the head-scene order (67124) or when a named speaker of a target Talk line contradicts the mapped actor. 26 pins; 1 disagreement recorded (67138 seq2 ACTOR5: pairing scene 15 vs pipeline 14, no pin).
4. Pin policy: structure | join | order-exact | reference | isAcceptPin = pinned; plain order-dp is a candidate only, written as scene-pin-open (with candidate scenes) when it belongs to the step's target actor; present-only actors go to unpinnedAmbient. Step-level rule: a talk/EObj step with no pinned interaction of its target actor(s) gets an open item.
5. Area-target ENpcs (the ToDo row is a type-51 area, e.g. 67119 羅德里克 和陸行鳥欄管理員對話) are kept as the step's talk target; placement = the quest script actor's Level row (Object = actor) in the area's territory, checked against the NPC table (levelRowCandidates).
6. Kill names: quest TODO text rawHex carries Sheet(BNpcName, id) macros (F2 two-byte integer), id resolved through the BNpcName sheet. Kill listener rows are taken per sequence (ActorSpawnSeq == step seq; Level rows from ConditionType 3 rows; the checker re-reads the Quest sheet row per listener). Bound = one BNpcName macro in the todo and one BNpcBase group for that todo, or listener ConditionValue (type 1) equal to the macro id (67121 3471 深瞳, 67144 3479 多毛犛牛). 67120 冰柱元精 3893: one base, 7 Level rows. 67148/67150 清水南加 base 4467: ConditionValue 0, single-source. Several bases on one todo with one macro would be todo-name-only (none occurred). No macro / generic text (討伐出現的敵人): unresolved with the exact datum (BNpcBase + Level rows); checked: todo text, BNpcName text match, listener ConditionValue, data/story/quests/enemy-bindings.json (unresolved: no spawn capture), QuestBattle none. Placement (type 9 Level rows) is kept apart from the name evidence.
7. Event objects: ToDo EObj targets with Level rows; table claim = an eobjs instance in the territory table at that Level row. For 張望 / 指定地點 EObjs the ToDo Level row is a type-51 area, so no instance matches: eobj-not-placed open item. EObj names are re-read from EObjName by the checker.
8. Emote (67129): the ToDo text names 「激勵」; Emote sheet rows with exactly this text = [30] (bound); the Quest listener rows carry no emote id.
9. Items: quest event items (itemsUsed), NpcTrade scenes, GetEventItems variables, rewards from the Quest sheet.
10. Capabilities (INFERRED tokens): cutscene, hand-over, scene-zone-move, eobj-interact, event-enemies, emote, quest-battle; closed = not in SUPPORTED_CAPABILITIES (event_flow.py) / FrontServedCapabilities (ClientQuests.cs), which agree (MEASURED).
11. Web: not used (every datum is local).

## Per-quest table
Columns: chain position, id, TC name, level, capability tokens, pins (s structure, j join, x order-exact, d order-dp, +n isAcceptPin), kill names bound/total, open items, play gates.

| # | id | name | Lv | capabilities | pins | kills bound | open | play gates |
|---|---|---|---|---|---|---|---|---|
| 1 | 67116 | 前往伊修加爾德 | 50 | cutscene,scene-zone-move | s2 j11 x5 d0 (+0) | - | none | none |
| 2 | 67117 | 壯麗的皇都 | 50 | cutscene | s2 j21 x7 d0 (+0) | - | none | none |
| 3 | 67118 | 雲霧繚繞 | 50 | cutscene | s2 j13 x7 d0 (+0) | - | none | none |
| 4 | 67119 | 隼巢 | 50 | cutscene,scene-zone-move | s2 j3 x3 d0 (+0) | - | none | none |
| 5 | 67120 | 澤梅爾家的木匠 | 50 | eobj-interact,event-enemies | s2 j3 x0 d10 (+0) | 1/1 | eobj-not-placed 3, scene-pin-open 1 | closed:eobj-interact,event-enemies |
| 6 | 67121 | 征龍將軍的雕像 | 50 | event-enemies,hand-over | s2 j2 x1 d0 (+0) | 1/1 | none | closed:event-enemies |
| 7 | 67122 | 無法傳達的心意 | 50 | hand-over | s2 j0 x3 d0 (+0) | - | none | none |
| 8 | 67123 | 搜索巡邏部隊！ | 50 | event-enemies | s2 j6 x0 d2 (+0) | 0/3 | kill-name-open 3 | closed:event-enemies |
| 9 | 67124 | 尋蹤再會 | 50 | cutscene,eobj-interact,quest-battle,scene-zone-move | s2 j1 x0 d6 (+0) | - | eobj-not-placed 1, scene-pin-open 1 | closed:eobj-interact,quest-battle; unserved:479; QB data |
| 10 | 67125 | 敞開心扉 | 50 | - | s2 j1 x0 d3 (+3) | - | none | none |
| 11 | 67126 | 雲上的騎兵團 | 50 | cutscene,scene-zone-move | s2 j3 x7 d0 (+0) | - | none | none |
| 12 | 67127 | 問題兒童應對法 | 50 | - | s2 j4 x3 d0 (+0) | - | none | none |
| 13 | 67128 | 瓦努族鄰居 | 50 | eobj-interact,event-enemies | s2 j3 x7 d0 (+0) | 0/3 | eobj-not-placed 2, kill-name-open 3 | closed:eobj-interact,event-enemies |
| 14 | 67129 | 瑪麗艾勒的憂鬱 | 50 | emote | s2 j3 x0 d5 (+0) | - | none | closed:emote |
| 15 | 67130 | 泉水之晶 | 50 | eobj-interact,hand-over | s2 j12 x7 d0 (+0) | - | eobj-not-placed 1 | closed:eobj-interact |
| 16 | 67131 | 自雲中來 | 50 | cutscene,eobj-interact,quest-battle,scene-zone-move | s3 j2 x0 d5 (+0) | - | eobj-not-placed 2, scene-pin-open 2 | closed:eobj-interact,quest-battle; unserved:455; QB data |
| 17 | 67132 | 問題兒童表揚法 | 50 | - | s2 j5 x0 d4 (+4) | - | none | none |
| 18 | 67133 | 蒼天騎士 | 50 | cutscene,quest-battle | s2 j4 x0 d8 (+0) | - | scene-pin-open 3 | closed:quest-battle; unserved:456; QB data |
| 19 | 67134 | 教皇托爾丹七世 | 50 | cutscene | s2 j5 x0 d7 (+0) | - | scene-pin-open 2 | none |
| 20 | 67135 | 烏爾達哈的現狀 | 51 | cutscene,scene-zone-move | s2 j6 x0 d3 (+0) | - | scene-pin-open 1 | none |
| 21 | 67136 | 尋找勞班 | 51 | - | s2 j4 x0 d3 (+3) | - | none | none |
| 22 | 67137 | 永恆的光輝 | 51 | cutscene,quest-battle,scene-zone-move | s2 j8 x0 d7 (+0) | - | scene-pin-open 2 | closed:quest-battle; unserved:460; QB data |
| 23 | 67138 | 冒險者的決意 | 51 | scene-zone-move | s2 j15 x0 d5 (+4) | - | none | none |
| 24 | 67139 | 阿爾菲諾的計策 | 51 | cutscene | s2 j8 x0 d2 (+0) | - | scene-pin-open 2 | none |
| 25 | 67140 | 搜尋伊塞勒 | 51 | event-enemies,scene-zone-move | s2 j9 x0 d6 (+0) | 0/2 | scene-pin-open 3, kill-name-open 2 | closed:event-enemies |
| 26 | 67141 | 異端者的信 | 51 | eobj-interact,hand-over | s2 j7 x0 d3 (+0) | - | eobj-not-placed 3, scene-pin-open 1 | closed:eobj-interact |
| 27 | 67142 | 無盡輪迴劇場的激鬥 | 51 | quest-battle | s2 j3 x0 d12 (+12) | - | scene-pin-open 1 | closed:quest-battle; unserved:457; QB data |
| 28 | 67143 | 聖菲內雅連隊 | 51 | - | s2 j5 x0 d10 (+0) | - | scene-pin-open 3 | none |
| 29 | 67144 | 千年的背叛 | 51 | cutscene,event-enemies,hand-over | s2 j2 x0 d4 (+0) | 1/1 | none | closed:event-enemies |
| 30 | 67145 | 融冰之旅 | 52 | cutscene,scene-zone-move | s2 j4 x2 d0 (+0) | - | none | unserved:398 |
| 31 | 67146 | 骨頜族來襲 | 52 | eobj-interact,event-enemies | s2 j4 x0 d7 (+0) | 0/4 | scene-pin-open 1, kill-name-open 4, eobj-not-placed 1 | closed:eobj-interact,event-enemies; unserved:398 |
| 32 | 67147 | 臥龍之塔 | 52 | cutscene,event-enemies | s2 j6 x0 d5 (+0) | 0/6 | scene-pin-open 1, kill-name-open 6 | closed:event-enemies; unserved:398 |
| 33 | 67148 | 準備見面禮 | 52 | event-enemies,hand-over | s2 j3 x0 d3 (+0) | 1/1 | scene-pin-open 1 | closed:event-enemies; unserved:398 |
| 34 | 67149 | 離群一族 | 52 | - | s2 j3 x4 d0 (+0) | - | none | unserved:398 |
| 35 | 67150 | 骨頜族蠻神 | 53 | event-enemies,hand-over | s2 j11 x0 d24 (+0) | 1/1 | scene-pin-open 5 | closed:event-enemies; unserved:398 |

## OPEN (exact missing data; full text in each definition.open)
- Scene pins (30): order-dp candidates, e.g. 67133 seq1 艾德蒙・德・福爾唐伯爵 (ACTOR1) scene 3, seq2 艾默里克 (ACTOR2) scene 5, seq3 奧爾什方 (ACTOR5) scene 11; 67150 seq1 講故事/跑得快/西布勒魯瓦, seq2/4 啥都吃; EObj steps without a pinned interaction (67120 seq2, 67124 seq1, 67131 seq1/2, 67141 seq1); 67135 seq1 贊特海爾 (scene 5, order-dp); 67137 seq3 and 67142 seq1 (no candidate). The datum that closes each: the EventStart scene id in the client (never measured).
- Kill names (18 BNpcBase groups): 67123 (4377-4379), 67128 (4380-4382), 67140 (4383, 4384), 67146 (4364 4365 4367 4368), 67147 (4364 4366 4369 per sequence). Missing: the BNpcName row of each quest BNpc layout instance (quest LGB BattleNPC layer not in the local layout; enemy-bindings.json has no capture for 397 398 401).
- Event objects (13): the interaction point (EObj layout instance) of the 指定地點 / 新的腳印 / 異端者的信 targets; the ToDo gives only the area row.
- QuestBattle 104 105 106 108 111: by id only; enemies/waves/actions need data/original-client/quest-battles/<id>.json (blk-qb-enemies covers QB 2-101).
- Unnamed present-only scene actors (sceneActors with name null, 9 quests) are not in the NPC tables (the table builder skips unnamed ENpc); staging only.
- Never measured in the client: spawn of the 397/401/419/433 NPC rows, quest gating of layer rows (layerSets raw), zone lines, every scene id.

## Ran
- Builder (not in the patch): work/e27/lanes/xdef-hw-1/build_xdef_hw_1.py <repo> <stage outside repo> <npc overlay root> (about 2 minutes); make_patch.py <stage> <patch>.
- check.py on the staged and on the scratch-applied folder (repo root + --npcs): 35 definitions, 16 complete, 61 open items, 0 problems; test_check.py: 0 failures. Without the blk-npcs-hw tables check.py reports about 400 mismatches (expected).
- git apply --check from the repo root: OK. git status before/after: only new untracked folders of parallel lanes appeared, no tracked file changed; nothing written outside work/e27/lanes/xdef-hw-1 and the scratch dir.
