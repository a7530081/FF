# xdef-shb-2 STATUS (2026-12-13)
Slice: Shadowbringers main story (漆黑反叛者, Expansion 3) chain positions 41-79 = 68855 賽特的朋友 .. 69156 光之巫女, 39 quests, sizes [40,39,39,39]/157 (chain.json order, same as x-shb-2). Linear chain, no joins; previous slice last 68854, next slice first 69157. Engineering data only; nothing played, no server or client run, no .NET.

## Method
- MEASURED: builder build_xdef_shb_2.py (adapted from xdef-shb-1's, which adapts the side-north pipeline: Quest/ENpcResident/BNpcName/Level/QuestListenerParams sheets, data/story quest records and decoded Lua scene runs) run read-only with the blk-npcs-shb patch applied in scratch as NPC overlay.
- Output per quest: <id>.json (issuer/receiver, steps with seq, talk/eobj/kill/area targets with Level row + NPC-table presence, scene candidates per interaction with confidence, items, instances/quest battles by id, capability tokens + closedCapabilities, territories, level, prerequisites, playGates, definition.open), scenes/<id>.json, register.json, check.py, test_check.py.
- Changes to the shared builder/checker for this slice (INFERRED fixes): Expansion check 3 (shb-1's copy still says 1); a final step may end on an area trigger naming the receiver (69143 69151 69156); an IsAcceptEvent pin of an order-dp interaction counts as pinned (68873 68876); a quest battle id with no sheet row (5032, 5031) is accepted only with a quest-battle-data gate saying so.

## Results (MEASURED, run-time output)
- 39 definitions, 5 complete, 92 open items: scene-pin-open 83 (order-dp alignment: candidate scene only, not structural), kill-name-open 9 (BNpcBase kill target without BNpcName; checked: todo macros, plain text vs BNpcName, listener ConditionValue, enemy-bindings.json, QuestBattle; 4 carry a unique text candidate, e.g. 荒漠兀鷲 8450 for base 10883, not bound because todo text alone is not placement evidence).
- NPC placements: 366 issuer/target rows, all status ok in the NPC tables (813 815 816 817 819 844). Territories 845 860 862 have no NPC file (blk-npcs-shb OPEN list); 859 and 823 tables hold EObjs only.
- playGates: 54 territory-not-served (all 11 territories absent from data/territories/served-index.json), 3 quest-battle-data (QB 5032 for 68873 and QB 5031 for 69155: Quest param value has no QuestBattle sheet row, not invented; QB 186 for 69142 has no data file). 28 quests need a closed capability (eobj-interact, event-enemies, emote, quest-battle, instance-duty).
- Duties by id: 68856 instance content 20062 (CFC 657 緹坦妮雅殲滅戰), 68876 instance content 66 (CFC 651 奇坦那神影洞).
- Ran: builder (about 1 min), make_patch, git apply --check from repo root (OK), patch applied in an empty scratch dir + check.py (0 problems at build time; later 1 problem only because the writer's in-flight edit made the front and rules capability sets differ, see READY.md) + test_check.py (26 ok).
- Not run: .NET, check_enemy_names.py, any client or server. Kill names stay candidates until the nameplate/spawn evidence exists.

## Per quest
| pos | id | TC name | Lv | open | closed capabilities | territories not served |
|---|---|---|---|---|---|---|
| 41 | 68855 | 賽特的朋友 | 73 | scene-pin-open:1 | eobj-interact | 816 |
| 42 | 68856 | 美餐一頓 | 73 | scene-pin-open:1 | eobj-interact,instance-duty | 816,845 |
| 43 | 68857 | 命運再次轉動 | 73 | scene-pin-open:1 | - | 816,819 |
| 44 | 68858 | 各自前行 | 74 | - | - | 813,819,844 |
| 45 | 68859 | 光耀之影 | 74 | scene-pin-open:2 | eobj-interact | 813 |
| 46 | 68860 | 拉凱提卡大森林 | 74 | - | eobj-interact | 813,817 |
| 47 | 68861 | 蛇行枝的生活 | 74 | scene-pin-open:8 | emote | 817 |
| 48 | 68862 | 生存之糧 | 74 | scene-pin-open:6 | eobj-interact | 817 |
| 49 | 68863 | 遺失不遺忘 | 74 | scene-pin-open:4,kill-name-open:1 | eobj-interact,event-enemies | 817 |
| 50 | 68864 | 天上的無光之海 | 74 | scene-pin-open:4 | eobj-interact | 817 |
| 51 | 68865 | 潛入永暗 | 74 | kill-name-open:3,scene-pin-open:6 | eobj-interact,event-enemies | 817 |
| 52 | 68866 | 對話往日 | 74 | scene-pin-open:2 | eobj-interact | 817 |
| 53 | 68867 | 問與答 | 74 | scene-pin-open:1 | eobj-interact | 817 |
| 54 | 68868 | 蛇的飲水地 | 74 | scene-pin-open:1 | - | 817 |
| 55 | 68869 | 伊奇絲瑪雅艾禁林 | 75 | - | eobj-interact | 817 |
| 56 | 68870 | 守護者的村子 | 75 | scene-pin-open:2 | - | 817 |
| 57 | 68871 | 晨星的引導 | 75 | scene-pin-open:9 | eobj-interact | 817 |
| 58 | 68872 | 眾神之殿 | 75 | scene-pin-open:4 | eobj-interact | 817 |
| 59 | 68873 | 機關、詛咒、劇毒與…… | 75 | scene-pin-open:1 | quest-battle | 817,859 |
| 60 | 68874 | 被魔女保護之物 | 75 | - | - | 817 |
| 61 | 68875 | 搖曳的燈火 | 75 | scene-pin-open:1 | eobj-interact | 817 |
| 62 | 68876 | 奇坦那神影洞 | 75 | scene-pin-open:1 | eobj-interact,instance-duty | 817,823 |
| 63 | 68877 | 寧靜 | 75 | - | - | 817 |
| 64 | 68878 | 向著遠方祈禱 | 76 | scene-pin-open:1 | eobj-interact | 817,819 |
| 65 | 69142 | 震動雷克蘭德 | 76 | scene-pin-open:3 | eobj-interact,quest-battle | 813,819,862 |
| 66 | 69143 | 地面冷若冰霜，天空遙不可及 | 76 | scene-pin-open:2 | - | 813 |
| 67 | 69144 | 我能做到的事 | 76 | scene-pin-open:2 | emote,eobj-interact | 813,819 |
| 68 | 69145 | 決心藏於心中 | 76 | scene-pin-open:1 | eobj-interact | 813,815,819,844 |
| 69 | 69146 | 繁華的痕跡 | 76 | scene-pin-open:2 | - | 815 |
| 70 | 69147 | 重啟礦車 | 76 | scene-pin-open:1,kill-name-open:1 | eobj-interact,event-enemies | 815 |
| 71 | 69148 | 前往絡尾部落 | 76 | scene-pin-open:4,kill-name-open:2 | event-enemies | 815 |
| 72 | 69149 | 躍動於枕木之上 | 76 | scene-pin-open:1,kill-name-open:1 | eobj-interact,event-enemies | 815 |
| 73 | 69150 | 如今的塔羅斯 | 76 | scene-pin-open:1 | event-enemies | 815 |
| 74 | 69151 | 背負著家人的背影 | 76 | scene-pin-open:2 | - | 815 |
| 75 | 69152 | 暗中試運 | 77 | scene-pin-open:1 | - | 815 |
| 76 | 69153 | 請一定要找到 | 77 | scene-pin-open:3,kill-name-open:1 | eobj-interact,event-enemies | 815 |
| 77 | 69154 | 活下去的理由 | 77 | scene-pin-open:1 | - | 815 |
| 78 | 69155 | 廢都拿巴示艾蘭 | 77 | scene-pin-open:1 | quest-battle | 815,860 |
| 79 | 69156 | 光之巫女 | 77 | scene-pin-open:2 | eobj-interact | 815 |

## OPEN
1. Serve territories 813 815 816 817 819 844 845 859 860 862 (+823 for the dungeon) in the zone pipeline, NPC files for 845 860 862.
2. Scene pins: with the previous quest granted, play each listener in the client and record the scene per (actor, sequence); candidates are in definition.open.
3. Kill BNpcName bindings (9) need a spawn capture or layout NameId; QB 186/5031/5032 data.
