# xdef-shb-3 STATUS (2026-12-13)

Lane: full definitions for 漆黑 main story slice 3 of 4 (chain positions 80-118, 69157 我在這裡沉睡 .. 69298 回家的路, 39 quests). Engineering data only; nothing was played, no game/server/listener started, no git write, nothing in the main tree touched outside this folder. Labels: MEASURED (file/sheet/command output), INFERRED (rule), OPEN (exact missing datum).

## Result
| item | value |
|---|---|
| quests defined | 39 of 39 (`<id>.json` + `scenes/<id>.json`), `register.json`, `check.py`, `test_check.py` |
| `definition.open == []` | 5: 69158 69171 69175 69210 69298 (69171 includes 5 community-pair kill names and 2 area-contained EObjs, both INFERRED, see below) |
| open items | 92 = 89 scene pins (order-dp candidates only) + 1 EObj without Level row (69185 seq 4) + 1 enemy group without listener row (69187 seq 8) + 1 area-target NPC without Level row (69214 seq 1) |
| scene-map interactions (866) | structure 78, join 367, order-exact 58, order-dp 363 interactions (order-dp = candidates only, never pins) |
| kill targets | 7 BNpcBase groups, none unresolved: 1 bound by the quest text macro (69184 泳蟹, BNpcName 10316), 6 by the community pair list (69166 10860/10861 被操控的遊末邦市民, 69171 10862/10863/10864 得到寬恕的妒忌/偷竊/情欲, 69212 11458 徘徊郊狼) |
| play gates | closed capabilities: eobj-interact 12 quests, instance-duty 4, event-enemies 5, quest-battle 3, emote 1; territories not served (19 rows); QuestBattle data missing for 191 192 5035; 18 area-trigger steps |
| patch | 81 new files, `git apply --check` OK at the working tree; applied in a scratch repo: `check.py` 0 problems and `test_check.py` 0 failures (39 cases: real data + 38 mutations) with the NPC overlay |

## Slice facts (MEASURED data/story/msq/chain.json, 157 quests, sizes 40/39/39/39)
- Slice 3 = positions 80-118 = 69157 .. 69298 (same as x-shb-3); previous slice ends 69156, next starts after 69298 (builder asserts first/last/count).
- Known slice problems: 67150 (Heavensward, chain position 35), 67181 (Heavensward, position 70) and 68498 (Stormblood) are NOT in the Shadowbringers chain (asserted by builder and checker), so none falls into slice 3; nothing to resolve here. They stay with their expansion lanes (xdef-hw-1 owns 67150; 67181 needs a row in the hw slice-2 lane; 68498 in the sb lanes).
- No quest in the slice has more than one previous quest (`register.slice.joins` = {}).

## Method
1. NPC tables: blk-npcs-ew patch first, then blk-npcs-shb with `--exclude` of the 7 files both carry (621 813 815 817 819 820 844; blk-npcs-shb READY.md recommends the ew versions, which are supersets), applied in scratch (93 files). The builder reads these first, then the repo. MEASURED: this removes every "territory has no NPC data" blocker of x-shb-3 except 9 instance/QB territories (822 836 838 847 863 864 881 884 893) which are listed per quest (`territories.withoutNpcTable`) and are not npc-placement problems (instance files carry EObjs only).
2. Records and scene maps: identical to xdef-hw-1 (vendored side-north pipeline `build_quest_steps.build_record` + `build_scenes.build_one`, QuestListenerParams slots, decoded client Lua, monotone alignment INFERRED) plus the xdef-hw-1 IsAcceptEvent exact-pairing rule (26 upgrades there). Pin policy: structure | join | order-exact | reference = pinned; order-dp = candidate only, written as `scene-pin-open` with the candidate scene run. Builder = copy of `work/e27/lanes/xdef-hw-1/build_xdef_hw_1.py` with the slice constants changed (xdef-shb-2 is an older copy without the eobj / emote / pairing refinements).
3. NPCs: issuer/receiver/step targets bound to Level rows (`levelRow`, position) and to the NPC table (`npcTable.status ok` = the table holds that ENpcBase at that Level instance and spawns it for the quest). issuers 39/39 `ok`, receivers 39/39 `ok`, step targets 191 `ok` + 1 open (69214 哈森貝特, below). 69213 receiver 杜麗雅・采 has no placement in the Quest sheet (TargetEnd); the Level row 8132235 (type 8, Object = actor, territory 820) comes from the quest script actors and is labelled as such in `receiver.evidence`. Names are the ENpcResident sheet text (checker re-reads the sheet).
4. Event objects (new in this lane): the ToDo Level rows are often type-51 area rows, not the EObj instance. `ok` = the table holds the EObj base at one of the ToDo Level instances (checks ALL ToDo rows, e.g. 69188 移動到一層 via the type-45 row 8051508). `ok-area-contained` (INFERRED) = the territory table holds this EObj base exactly once, that row is on the quest's own layer (table `layer` = `QST_` + Quest nativeId prefix; MEASURED: this holds for all 26 matched EObj rows, exact and contained, e.g. 69169 nativeId LucKme104_03633 = layer QST_LucKme104) and lies inside a ToDo type-51 area row's radius (e.g. 69169 物資存放處 2010088 31.2 of radius 204; the radius is used as a plain 3-D distance, its real semantics are unverified, so the layer match is the discriminating evidence). 13 EObj claims use this rule (69169 x2, 69170 x3, 69171 x2, 69183 x2, 69188 x1, 69212 x3) and 13 are exact `ok`. The checker re-derives both statuses from the NPC table + Level sheet. 69185 seq 4 EObj 2010143 has no Level row at all (macro-only todo text): open item.
5. Kill names (new source): the quest TODO text macro `Sheet(BNpcName, id)` is the strong binding (69184 泳蟹, 10316). For BNpcBase groups without a macro the lane uses `work/world-evidence-pack/v2/research_missing_rules/aggro/sources/xivstats/website/static/data/BnpcPairsSimple.json` (community Tracky/xivstats BNpcBase -> BNpcName pairs observed in game, local copy): when the base maps to exactly one BNpcName, `nameStatus = pair-unique-community`, the name is read from the installed TC BNpcName sheet. INFERRED/community-sourced: it says which name the base carries, not that this quest instance spawns it. The pair list does not say whether a base is a combat target or a present-only actor (69166 10860/10861 sit at seq 3 beside a talk step; the pipeline gives the step `event-enemies`); that is OPEN until a client run. 69187 seq 8 has a pseudo enemy group (5000000) on an area step: no listener row, enemies are quest-LGB `ENEMY#` instances, not in the local layout: open.
6. Items: quest event items (`itemsUsed`), NpcTrade scenes, rewards from the Quest sheet; `hand-over-item` open item only if a trade scene has no item (none arose).
7. Capabilities (INFERRED tokens): cutscene, hand-over, scene-zone-move, eobj-interact, event-enemies, emote, quest-battle, instance-duty. Closed = not in `FrontServedCapabilities` (ClientQuests.cs) / `SUPPORTED_CAPABILITIES` (event_flow.py); the writer lane has added a switch-gated token `quest-var-sync` to both (OF_QUEST_VARS=1); builder and checker ignore it (no quest definition uses it) and still assert the two sets agree. Rule difference to x-shb-3: x-shb-3 counted area-only steps (Level type 51, no EObj) as eobj-interact; this lane (xdef-hw-1 rule) gives eobj-interact only to EObj targets (12 quests) and records every area step separately as play gate `area-step-trigger` (18 steps in 13 quests: 69166 69168 69175 69176 69178 69181 69184 69186 69187 69190 69213 69214 69215). The gate says "no capability token covers it, served-ness not verified": `work/original-client-run/range_flow.py` (switch OF_QUEST_RANGE=1, default off, an engineering trial whose server effect is OPEN) and `data/original-client/quests/range-triggers.json` (91 rows, none for a quest of this slice, MEASURED) exist; event_flow.py itself has no area handling. Steps whose ToDo is a zone arrival (special 5020000, `scene-zone-move`) or a duty result (special 5010000, 6 steps in 69157 69179 69190 69210, mapped to kind `duty-result`, needs an instance content / QuestBattle id) are not gated.
8. Duties: instance content by id only (IC 69/70/20064/67/20066/73 in 69157, 69179, 69190, 69210); QuestBattle 191 (69167), 192 (69174), 5035 (69218). QB 5035 has no QuestBattle sheet row (MEASURED by the pipeline, x-shb-3 and data/story/msq/quest-battle-survey.json agree: `sheetRow false`); its quest territory params are 893 帝都魔導城 and 351 石之家; the territory of the battle is therefore unknown (recorded `sheetRow: false` + gate). QB 191 192 5035 have no `data/original-client/quest-battles/<id>.json` (blk-qb-enemies covers 2-101).
9. Web: not used (every datum above is local); the BNpcBase pair file is a local copy in the evidence pack.

## Per-quest table
Columns: chain position, id, TC name, level, capability tokens, pins (s structure, j join, x order-exact, d order-dp), kills bound/total, open items, play gates.

| # | id | name | Lv | capabilities | pins s/j/x/d | kills bound/total | open | play gates |
|---|---|---|---|---|---|---|---|---|
| 80 | 69157 | 我在這裡沉睡 | 77 | cutscene,eobj-interact,instance-duty,scene-zone-move | s2 j19 x0 d5 | - | scene-pin-open 1 | closed:eobj-interact,instance-duty; unserved:815,836 |
| 81 | 69158 | 痛在拯救之後 | 77 | cutscene | s2 j6 x0 d1 | - | none | unserved:815,819 |
| 82 | 69166 | 決戰珂露西亞島 | 77 | cutscene,event-enemies,scene-zone-move | s2 j4 x0 d16 | 2/2 | scene-pin-open 1 | closed:event-enemies; unserved:814,819,844; area steps |
| 83 | 69167 | 謊言的泡沫 | 77 | cutscene,quest-battle,scene-zone-move | s2 j9 x0 d10 | - | scene-pin-open 2 | closed:quest-battle; unserved:814,820,863; QB data |
| 84 | 69168 | 樂園之夢已成昨日 | 77 | cutscene | s2 j39 x0 d23 | - | scene-pin-open 9 | unserved:820; area steps |
| 85 | 69169 | 大升降機 | 78 | eobj-interact | s2 j14 x0 d23 | - | scene-pin-open 3 | closed:eobj-interact; unserved:814,820 |
| 86 | 69170 | 高處所見之景 | 78 | cutscene,eobj-interact | s2 j14 x0 d22 | - | scene-pin-open 5 | closed:eobj-interact; unserved:814 |
| 87 | 69171 | 迅速通行 | 78 | cutscene,eobj-interact,event-enemies | s2 j11 x9 d0 | 3/3 | none | closed:eobj-interact,event-enemies; unserved:814 |
| 88 | 69172 | 理想終將鑿穿難題 | 78 | cutscene | s2 j7 x0 d7 | - | scene-pin-open 2 | unserved:814 |
| 89 | 69173 | 特爾找碴大作戰 | 78 | - | s2 j9 x0 d8 | - | scene-pin-open 3 | unserved:814 |
| 90 | 69174 | 前往採礦之路 | 78 | quest-battle | s2 j2 x0 d3 | - | scene-pin-open 1 | closed:quest-battle; unserved:814,864; QB data |
| 91 | 69175 | 侏儒煙囪 | 78 | - | s2 j4 x0 d13 | - | none | unserved:814; area steps |
| 92 | 69176 | 希望萌芽 | 78 | hand-over | s2 j6 x0 d27 | - | scene-pin-open 2 | unserved:814; area steps |
| 93 | 69177 | 最後的準備 | 78 | eobj-interact | s2 j11 x0 d14 | - | scene-pin-open 2 | closed:eobj-interact; unserved:814 |
| 94 | 69178 | 覺醒時分 | 78 | cutscene | s2 j0 x0 d10 | - | scene-pin-open 2 | unserved:814; area steps |
| 95 | 69179 | 熄滅最後的光 | 79 | cutscene,instance-duty,scene-zone-move | s2 j20 x0 d13 | - | scene-pin-open 3 | closed:instance-duty; unserved:814,822,846,880 |
| 96 | 69180 | 舞臺上最悲慘的演員 | 79 | - | s2 j3 x0 d6 | - | scene-pin-open 2 | unserved:819 |
| 97 | 69181 | 在他的庭院中 | 79 | cutscene,eobj-interact | s2 j4 x0 d4 | - | scene-pin-open 2 | closed:eobj-interact; unserved:813,819; area steps |
| 98 | 69182 | 永不消失的希望之歌 | 79 | cutscene | s2 j9 x0 d6 | - | scene-pin-open 2 | unserved:813,819 |
| 99 | 69183 | 前往狂風呼嘯的大海 | 79 | cutscene,eobj-interact,scene-zone-move | s2 j24 x9 d0 | - | scene-pin-open 1 | closed:eobj-interact; unserved:813,818,819 |
| 100 | 69184 | 海底之人 | 79 | event-enemies | s2 j17 x10 d0 | 1/1 | scene-pin-open 1 | closed:event-enemies; unserved:818; area steps |
| 101 | 69185 | 他們的都城 | 79 | eobj-interact | s2 j3 x6 d0 | - | eobj-not-placed 1 | closed:eobj-interact; unserved:818 |
| 102 | 69186 | 光輝不滅 | 79 | emote | s2 j3 x0 d2 | - | scene-pin-open 2 | closed:emote; unserved:818; area steps |
| 103 | 69187 | 點燈之地 | 80 | cutscene,event-enemies,hand-over | s2 j29 x0 d20 | - | scene-pin-open 5, kill-target-open 1 | closed:event-enemies; unserved:818; area steps |
| 104 | 69188 | 一個世界的末日 | 80 | eobj-interact | s2 j9 x10 d0 | - | scene-pin-open 1 | closed:eobj-interact; unserved:818 |
| 105 | 69189 | 那個人的結局 | 80 | cutscene,eobj-interact,hand-over | s2 j4 x0 d13 | - | scene-pin-open 6 | closed:eobj-interact; unserved:818 |
| 106 | 69190 | 漆黑反叛者 | 80 | cutscene,instance-duty,scene-zone-move | s2 j14 x0 d27 | - | scene-pin-open 6 | closed:instance-duty; unserved:818,838,844,847,881; area steps |
| 107 | 69209 | 生命力的波動 | 80 | cutscene | s2 j4 x0 d4 | - | scene-pin-open 1 | unserved:844 |
| 108 | 69210 | 住在宮殿的隱者 | 80 | cutscene,instance-duty,scene-zone-move | s2 j12 x0 d2 | - | none | closed:instance-duty; unserved:813,844,884 |
| 109 | 69211 | 拜克・拉各的見解 | 80 | cutscene,scene-zone-move | s2 j17 x0 d15 | - | scene-pin-open 8 | unserved:813,815,844 |
| 110 | 69212 | 治癒靈魂 | 80 | cutscene,eobj-interact,event-enemies,hand-over | s2 j5 x0 d25 | 1/1 | scene-pin-open 4 | closed:eobj-interact,event-enemies; unserved:815 |
| 111 | 69213 | 杜麗雅夫人的請求 | 80 | cutscene | s2 j2 x3 d0 | - | scene-pin-open 1 | unserved:815,820; area steps |
| 112 | 69214 | 尋找采・努茲 | 80 | hand-over | s2 j1 x0 d11 | - | npc-not-placed 1, scene-pin-open 1 | unserved:820; area steps |
| 113 | 69215 | 為了人們 | 80 | cutscene | s2 j6 x11 d0 | - | scene-pin-open 3 | unserved:814,820; area steps |
| 114 | 69216 | 獲取塔羅斯 | 80 | cutscene,eobj-interact | s2 j7 x0 d18 | - | scene-pin-open 3 | closed:eobj-interact; unserved:814 |
| 115 | 69217 | 邁向未來 | 80 | cutscene | s2 j5 x0 d8 | - | scene-pin-open 2 | unserved:814,820 |
| 116 | 69218 | 純白誓約、漆黑密約 | 80 | cutscene,quest-battle,scene-zone-move | s2 j11 x0 d5 | - | scene-pin-open 1 | closed:quest-battle; unserved:820,844,893; QB data |
| 117 | 69297 | 新的威脅 | 80 | cutscene | s2 j3 x0 d2 | - | scene-pin-open 1 | unserved:621 |
| 118 | 69298 | 回家的路 | 80 | cutscene | s2 j0 x0 d0 | - | none | unserved:621,844 |

## OPEN (exact missing data; full text in each `definition.open`)
- Scene pins (89): the order-dp candidates (e.g. 69172 seq 1 采・努茲 ACTOR8 candidate scene 10, seq 2 杜麗雅・采 ACTOR7 scene 15; 69173 seq 1 水晶公 scene 5, seq 3/4 負責見證的矮人 scenes 13/18). The datum that closes each: the real EventStart scene id of that interaction in the client (never measured here).
- 69185 seq 4: EObj 2010143 指定地點 named by the todo text macro only; the Quest sheet gives no Level row for it, so area and interaction point are unknown.
- 69187 seq 8 (前往卡利班古巢的出口): the enemy group (pseudo listener 5000000) has no BNpcBase listener row; ENEMY# layout instances of the quest LGB are not in the local layout. Area Level row 7952488 is known.
- 69214 seq 1 (area-target 哈森貝特, ENpcResident 1027602): no Level row candidate for the actor in any quest territory (script actors have no placement candidate).
- QuestBattle 191 192 5035 data (enemies, waves, actions); QB 5035's territory (no sheet row).
- Never measured in the client: spawn of any NPC row, quest gating of layer rows (layerSets raw), whether entering a Level area row triggers a scene, the scene of any order-dp interaction, zone-line behaviour. Nothing here was run in the client.

## Ran
- Alternative overlay (MEASURED): `blk-npcs-shb.patch` applied ALONE in a scratch repo (what the xdef-shb-2 builder docstring names) gives `check.py --npcs` = 0 problems too; the ew-first overlay (superset files for 621 813 815 817 819 820 844) also 0. Either merge order satisfies the checker; the ew-first order is the one blk-npcs-shb READY.md recommends.
- Builder (not in the patch, ~10 s): `work/e27/lanes/xdef-shb-3/build_xdef_shb_3.py <repo> <stage outside repo> <overlay root>`; `make_patch.py <stage> <patch>`.
- `check.py` on the staged and the scratch-applied folder (`<repo root> --npcs <overlay>`): 39 definitions, 5 complete, 92 open items, 0 problems; `test_check.py`: 0 failures. Without `--npcs` and without the two NPC patches merged `check.py` reports 743 npcTable mismatches (expected; HOOKS.md step 1).
- `git apply --check` at the repo root: OK. The ew -> shb (7 excludes) -> this patch sequence applied cleanly in an empty scratch repo (93 npc files).
- Python = work/original-client-study/venv/Scripts/python.exe -I -B -X utf8. No dotnet, no game, no run-suites, no web.

## Notes for sibling lanes
- Shared scratchpad collision: early in this run I created `<scratchpad>/ov` and `rm -rf`-ed it once; another lane may have used the same folder name for its own tables (mine vanished a moment later, so someone else removes it too). Lanes that keep an NPC overlay in the shared scratchpad under a generic name (`ov`, `stage`) should recheck that their tables are intact. This lane now works only in `<scratchpad>/xdef-shb-3-work`.
- `check.py` needs `work/world-evidence-pack/v2/research_missing_rules/aggro/sources/xivstats/website/static/data/BnpcPairsSimple.json` (it re-verifies the community pair names; it stops with a file error if the file is absent). Source: xivstats / Tracky community data, MIT licence (copyright 2023 Infi), the licence file is `.../sources/xivstats/LICENSE`; recorded here, no redistribution of the data in the patch (names come from the TC BNpcName sheet, only the base -> name-id pairing is used).
