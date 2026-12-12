# xdef-hw-3 STATUS (2026-12-13)

Engineering data only. Nothing was played in the original client; no game, server or listener was started; no .NET build; no git write; the main tree is untouched except this folder. Labels: MEASURED (file, sheet row, command output), INFERRED (a stated rule, never client-checked), OPEN (exact missing datum).

## Result
- 34 quest definitions for slice 3 of 4 of the 138-quest Heavensward main story (positions 71-104, 67182 白鯨的傳說 .. 67768 星海的呼喚; re-derived from the Quest/ScenarioTree sheets, the builder asserts 34 / first 67182 / last 67768 / next 67769) as NEW files `data/original-client/quests/e28-xdef-hw-3/<id>.json` + `register.json`, schema `e28-xdef-quest/1`. Patch `0001-e28-xdef-hw-3.patch`: 37 new files, `git apply --check` OK on the live tree (HEAD f9c044d8) and after blk-npcs-hw.
- **Definition status (MEASURED, register.json):** `complete` = 1 (67204 振翅高飛: no open datum, dispatch determined). The other 33 list exact open data; none is marked complete on inferred dispatch. Dispatch: determined 1, inferred 13, open 20 (a target step without any scene). `dispatchOnlyOpen` = 0: every other quest also has at least one non-dispatch gap.
- **Placement (MEASURED):** 142 ENpc step targets/issuers and 8 EObj step targets (role target) match NPC table rows as (base, instanceId = Level row); the 7 EObj area markers have a type 51 Level row and list the table rows of their base (`tableRows`). Checker: 102 ENpc against the blk-npcs-hw tables + 40 against main-tree tables = 142. ENpc names equal the ENpcResident sheet; kill names equal BNpcName.
- **Slice problems:** 67150 (position 35, x-hw-1), 68498 (Red Lotus, x-sb-4) are not in this slice. 67181 (position 70) is slice 2 by the x-hw-2 FINAL slice fix (previous quest of 67182); a lane folder xdef-hw-2 exists but its definitions were not read, so whether 67181 is defined there is unverified here.

## Contents per quest file
requirements (previous, join, category), issuer/receiver placement (Level row, table instance, position, spawn policy, quest-gated ids), `steps[]` (seq, type, ToDo texts, ENpc/EObj targets with placement, type 51 area rows, kill slots, standingBy, duty/QB link, `scenes[]` with basis and confidence, `interactions[]` = sheet listeners of the sequence with CANDIDATE scenes by speaker, `sayEvents`, `tradeItems`), `turnIn` (QuestReward scene + a later QuestCompleted scene), `questBattleEntryScenes`, `scenes` (every script scene: speakers with joined names, kinds, cutscene ids, text numbers, prompts, trade calls), `unassignedScenes` (each with the exact datum and candidate sequences as a hint), `cutscenes`, `items` (event items, rewards), `instanceContent`, `questBattles`, `capabilities`/`closedCapabilities` (token vocabulary of the e25d builder plus `say-phrase`; served set read from HEAD at build time: cutscene, guild-join, hand-over, quest-var-sync, scene-zone-move), `open` (blocking), `openMinor` (repeat/idle-talk and log-message scenes), `sceneDispatch`. The checker enforces that every scene of the decoded script is in exactly one place and that no quest with a non-determined dispatch is complete.

## Scene dispatch (the weak part)
The script does not say which scene the server plays when. 877 scenes: 451 assigned, 426 unassigned (153 of them repeat/idle-talk or log-message scenes, listed in `openMinor`). Step scene assignments by basis: speaker-join 207, structure 68 (QuestOffer/Accepted/Reward/Completed calls, YesNoQuestBattle), scene-map inferred-order 34 (the existing scene-map rule, kept labelled INFERRED), elimination 4 (67187 PIPPIN: one unjoined speaker key, one ENpc target without a scene).
- Rules tried and dropped: text-number order (`TEXT_..._nnn`) and scene-number adjacency. MEASURED: dialogue text numbers fall as the sequence advances in 113 pairs of structure/speaker-join scenes across 14 quests (`sceneDispatch.textOrderViolationsBetweenFirmScenes`), so they cannot place scenes; they survive only as `candidateSeqs` hints. A "play order inside one interaction" is not claimed.
- Hook data read this round (MEASURED): `IsAcceptEvent`/listeners give which NPC is clickable per sequence; `getNpcTradeItemInfo` gives hand-over items per (sequence, actor); `IsAcceptSayEvent` gives a say-phrase step; `GetBattleNpcNameId` names enemies (67696 only).
- Shortest live measurement: play each non-determined quest on the local server with test grants and record the scene id the client opens per (actor, sequence).

## Open data by kind (MEASURED from the quest files)
- Kill slots: 25 in 5 quests (67195, 67202, 67203, 67205, 67696). 2 `bound-script`: 67696 ENEMY0 BNpcName 3574 骨頜鋼兵 and ENEMY1 3573 骨頜火兵 from the script hook GetBattleNpcNameId (the nearest AkuTrack observations say 3900/3902, so observations at a Level row do NOT prove an event enemy's name). 17 `candidate` (AkuTrack observation <= 5 m or one NameId per territory; `candidateNameId` only, `nameplateCheck: OPEN`), 6 `unbound` (67202 ENEMY6 base 4623; 67203 ENEMY2/3 base 4393; 67205 ENEMY3/4 base 4397, ENEMY5 base 4398: no observation in TerritoryType 402, BNpcBase has no NameId column, no script hook). The ambiguous text candidates (e.g. 陷阱 for 67195) stay in `textCandidates`.
- Quest battles QB 112 (67193), 110 (67203), 150 (67699): no INIT_POP placement, waves or win condition in local data, no `data/original-client/quest-battles/<id>.json`; QB 150's territory pack 513 is not baked.
- Duties: cfc 31 (67196), 38 and 90 (67205) have data in the c5-hw-duties patch (`data/original-client/duties/e27-hw/cfc-<id>.json`, not merged); cfc 88 真 俾斯麥殲滅戰 (67183, IC 20033) and cfc 141 星海空間顛倒塔 (67768, IC 43) have no file in the main tree or any lane patch (grep of work/e27/lanes/*/*.patch). Territories 436, 437, 459, 485, 1109-1111 have no NPC table; no quest target stands there.
- Emote (67182): the script holds no emote id (IsAcceptEvent has no emote branch); Emote sheet row 5 行禮 is the only name match of the ToDo text (candidate only).
- Hand-over (hook-derived, steps typed `deliver-item`): 67189 seq 255 to 塔塔露 two items 2001798 皮革師行會的皮袋 + 2001799 幻術士行會的布袋 (HEAD advances a deliver-item step on the first trade: multi-item not served), 67196 seq 255 乙太收束器的論文 2001575, 67695 seq 3 桑克瑞德的肖像畫 2001899 to 馬塞尚 / 盧帕爾 / 格里莫爾德.
- Say-phrase (67192 seq 2): the player must say 真理已死 near 被遺棄的魔像 (1012413 / 1014413); capability `say-phrase` is new and not served.
- Zone-move: scenes with a WARP define (67186 scene 8, 67188 scene 5, 67205 scene 15, 67692 scene 2) give capability `scene-zone-move` (served) but the warp target is not in the script.
- Closed capabilities (not served at HEAD), quests: eobj-interact 12, event-enemies 5, instance-duty 4, quest-battle 3, emote 1, say-phrase 1 (20 quests have at least one).
- Web: not used. The rotation/combat rules are not touched by this lane.

## Per-quest table (pos | id | name | Lv | steps after accept | capabilities | dispatch | open/openMinor)
| pos | id | name | Lv | steps | capabilities | dispatch | open/minor |
|---|---|---|---|---|---|---|---|
| 71 | 67182 | 白鯨的傳說 | 57 | talk,use-emote,report | emote | open | 14/6 |
| 72 | 67183 | 魔大陸的鑰匙 | 57 | talk,talk,talk,instance-entry,instance-result,report | cutscene,instance-duty | open | 9/3 |
| 73 | 67184 | 來自北方之人 | 57 | talk,report | - | inferred | 10/3 |
| 74 | 67185 | 集信念於胸中 | 57 | report | - | inferred | 10/0 |
| 75 | 67186 | 機工師的見解 | 57 | talk,report | cutscene,scene-zone-move | inferred | 13/5 |
| 76 | 67187 | 追尋乙太 | 57 | talk,talk,report | cutscene | inferred | 5/0 |
| 77 | 67188 | 迷失在地脈 | 57 | talk,talk,talk,report | cutscene,scene-zone-move | open | 10/1 |
| 78 | 67189 | 雅・修朵拉 | 57 | talk,deliver-item | cutscene,hand-over | open | 12/5 |
| 79 | 67190 | 前往薩雷安 | 57 | talk,report | - | inferred | 2/0 |
| 80 | 67191 | 田園郡 | 58 | enter-area,enter-area,report | cutscene,eobj-interact | inferred | 9/0 |
| 81 | 67192 | 真理已死 | 58 | talk,talk,report | eobj-interact,say-phrase | inferred | 5/0 |
| 82 | 67193 | 不戰自勝的熟人 | 58 | talk,talk,report | eobj-interact,quest-battle | inferred | 3/0 |
| 83 | 67194 | 瑪托雅的洞穴 | 58 | talk,report | cutscene | inferred | 4/0 |
| 84 | 67195 | 賢者瑪托雅 | 59 | talk,kill,report | cutscene,event-enemies | inferred | 6/6 |
| 85 | 67196 | 沉睡在禁書庫的論文 | 59 | talk,talk,talk,instance-entry,instance-result,deliver-item | cutscene,hand-over,instance-duty | open | 16/9 |
| 86 | 67197 | 製造乙太撞角 | 59 | talk,talk,report | cutscene | open | 7/1 |
| 87 | 67198 | 燃燒的希望 | 59 | talk,talk,talk,report | cutscene | open | 14/22 |
| 88 | 67199 | 飛翔吧，企業精進號 | 59 | talk,talk,talk,talk,report | cutscene,eobj-interact | open | 14/8 |
| 89 | 67200 | 亞拉戈的遺產 | 59 | interact-eobj,talk,enter-area,report | cutscene,eobj-interact | open | 22/8 |
| 90 | 67201 | 信賴導航 | 59 | talk,talk,investigate,report | cutscene,eobj-interact | open | 18/6 |
| 91 | 67202 | 合成獸之島 | 59 | talk,kill,talk,investigate | cutscene,eobj-interact,event-enemies | open | 21/10 |
| 92 | 67203 | 藍色鎧甲的猛將 | 59 | talk,kill,talk,report | cutscene,event-enemies,quest-battle | open | 13/7 |
| 93 | 67204 | 振翅高飛 | 59 | interact-eobj | cutscene,eobj-interact | determined | 0/0 |
| 94 | 67205 | 蒼天伊修加爾德 | 60 | kill,talk,instance-entry,instance-result,instance-entry,instance-result,report | cutscene,event-enemies,instance-duty,scene-zone-move | open | 29/7 |
| 95 | 67692 | 蒼天之未來 | 60 | talk,talk,talk,report | cutscene,scene-zone-move | open | 9/8 |
| 96 | 67693 | 人與龍的再次對話 | 60 | talk,talk,report | - | open | 2/0 |
| 97 | 67694 | 厲害的幫手 | 60 | talk,wait-at-location,report | cutscene,eobj-interact | inferred | 3/2 |
| 98 | 67695 | 水晶之眼 | 60 | enter-area,talk,deliver-item,talk,wait-at-location | cutscene,eobj-interact,hand-over | inferred | 3/0 |
| 99 | 67696 | 不期而遇 | 60 | talk,kill,wait-at-location,report | cutscene,eobj-interact,event-enemies | open | 12/1 |
| 100 | 67697 | 迫近的黑暗 | 60 | talk,talk,report | cutscene | open | 9/4 |
| 101 | 67698 | 動盪的皇都 | 60 | talk,talk,talk,talk,report | eobj-interact | open | 15/7 |
| 102 | 67699 | 光與暗的分界 | 60 | talk,quest-battle-result,talk,report | cutscene,quest-battle | inferred | 19/8 |
| 103 | 67767 | 彼岸的捷報 | 60 | talk,talk,talk,report | cutscene | open | 34/16 |
| 104 | 67768 | 星海的呼喚 | 60 | talk,talk,instance-entry,instance-result,report | cutscene,instance-duty | open | 4/0 |

## What was run
- Builder `build_xdef_hw3.py D:/Download/remake <scratch tree with blk-npcs-hw applied> <scratch out>` (venv python `-I -B -X utf8`, read-only on the repo; reads the TC sheets, data/story, data/story/msq, npc tables, AkuTrack observations, the c5-hw-duties patch header list).
- Checker: real repo root + output folder 0 problems (40 table placements, sheet name checks); tree without npc tables 0 problems (cross-check reported as skipped); patch applied to a scratch repo with blk-npcs-hw 0 problems (102 placements). `test_check.py`: 19 checks passed (baseline + 18 mutations) on the applied patch.
- `git apply --check` of the patch on the live tree: OK. Nothing else was run (no .NET, no ports).
