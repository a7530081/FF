# xdef-sb-3 STATUS (2026-12-13)

Slice: 紅蓮解放者 main story, chain positions 83-123 (68052 .. 68498), 41 quests, sizes [41,41,41,39]/162 (floor-41 chain slicing, same boundaries as x-sb-3 and xdef-sb-1/2). Engineering data only: nothing was played, no server or client run, no .NET run, `check_enemy_names.py` not run. Labels: MEASURED (sheet row / file / command output), INFERRED (rule), OPEN (exact missing datum). Measured against the WORKING TREE of 2026-12-13 01:00 (it holds the writer's uncommitted `quest-var-sync` capability; builder and checker discard that switch-gated token from the served sets), not against HEAD.

## Result
| item | value |
|---|---|
| quests with a full definition | 41 of 41 (`<id>.json` + `scenes/<id>.json`), 68052 .. 68498 |
| `definition.open == []` ("complete") | 18: 68053 68054 68055 68482 68057 68059 68061 68062 68063 68067 68070 68075 68077 68079 68081 68084 68085 68498. "complete" means no missing definition datum; play gates (unserved territory, QuestBattle data file, closed capability) are NOT open items, so 68085 counts as complete although QB 158 has no data file |
| open items | 83 = scene-pin-open 67, kill-name-open 12, eobj-not-placed 2 (68068 EObj 賈萳乙太之光 in 683 / 719: territory tables have no EObj rows), duty-boss-open 2 (CFC 243, 263 held by c5-sb-duties) |
| interaction confidence (1130) | structure 83, join 537, order-exact 93, order-dp 417. 54 of the order-dp interactions are additionally pinned by the INFERRED IsAcceptEvent pairing rule (xdef-hw-1 rule, see Method 3); xdef-sb-1/2 did not use that rule, so their pin counts are not comparable |
| kill targets (21 BNpcBase groups) | bound 9: 1 by quest TODO text macro (68056 7561 偽裝的帝國兵 5837), 8 by AkuTrack position match (reference tier); ambiguous 4; unresolved 8; 12 open items (see below) |
| EObj placement | 36 EObj claims: 13 by layout instance id = Level row, 16 by Level-row area containment (Level type 51/3/11/40/8 with Object 0, circle in XZ), 5 by a type-45 Level row (Object = that EObj) within 3 m of the table position, 2 not placed |
| patch | `0001-e28-xdef-sb-3.patch`, 85 new files (41 definitions, 41 scene maps, register.json, check.py, test_check.py), 3.97 MB, `git apply --check` OK from the repo root, deterministic (two builds, identical sha256 fa610a2a1c197e756407c57212b7717f1b62aa40be6b9c49796c4aa885e781b3) |

## Slice facts
- MEASURED data/story/msq/chain.json (162 紅蓮解放者, sizes 41/41/41/39): slice 3 = positions 83-123, first 68052 響徹草原的歡呼聲, last 68498 冒險邀請; next slice starts 68499. The register records the chain `prev` joins (`all`) of the slice.
- 68498 冒險邀請 (position 123) is defined HERE. It is also the first quest of xdef-sb-4 (divmod slicing [41,41,40,40]); that lane defines it too in folder e28-xdef-sb-4. Compared with this lane's copy: the facts are identical (steps, issuer/receiver, targets, EObj 指定地點 2009050 placement, scene pins, capabilities); only schema bookkeeping fields differ. Keep one copy (this lane's is the one with the receiver recorded as kind EObj).
- 67150 and 67181 are Heavensward quests (xdef-hw-1 owns 67150 at position 35; 67181 is Heavensward position 70). Neither is in the 紅蓮解放者 chain (checker asserts it); nothing to do for this slice.

## Method
1. Builder `build_xdef_sb_3.py` = merge of the xdef-sb-2 builder (AkuTrack-free reference binding) and the newer xdef-hw-1 builder (listener-row kill pairing, isAcceptPin, emote/EObj handling), driven for the 41 ids through the vendored side-north pipeline (work/e27/lanes/side-north/FINAL/tools/pipeline: `build_quest_steps.build_record` + `build_scenes.build_one`; Quest sheet QuestListenerParams, decoded client Lua in data/story/scenes). Nothing is written into the repo; usage `build_xdef_sb_3.py <repo> <stage outside repo> <overlay root>`, overlay = blk-npcs-sb.patch applied in scratch (blk-qb-enemies and others optional).
2. NPC placements: every issuer/receiver/target NPC and EObj is looked up in `data/original-client/npcs/<T>.json` of the blk-npcs-sb patch by ENpc base + Level row (instanceId) and quest gating (`npcTable.status ok`); names are verbatim ENpcResident / EObjName rows (checker re-reads them from the TC sheets).
3. Scene pins: `structure | join | order-exact | reference` are pins; an order-dp interaction becomes pinned only through the INFERRED IsAcceptEvent pairing (listener i of the decoded Lua true-branch order <-> OnScene unit i, equal counts, no speaker contradiction, listener order consistent with the pipeline head scenes). Everything else is `scene-pin-open` with the candidate scene run. Present-only actors are listed as `unpinnedAmbient`.
4. EObj placement (INFERRED where not by instance id): see counts above; containment/proximity rules are re-derived independently by the checker from the Level sheet and the NPC table.
5. Kill names: quest TODO text BNpcName macro (+ listener ConditionValue where present); else `data/story/quests/enemy-bindings.json` (all unresolved here); else AkuTrack `battle_npc_observations.jsonl.gz` BattleNpc rows of that BNpcBase within 5 m (XZ) of the step's Level row (REF-observation tier, international client, `nameplateCheck` OPEN, status `bound-reference-observation`; checker re-derives it); a name seen in the territory but not near the Level row is only an `ambiguous` candidate. world_evidence.sqlite was consulted: no row of these bases carries a BNpcName. Every `kill-name-open` datum lists the sources actually consulted and the AkuTrack counts.
6. Duties: instances (CFC) are referenced by id and cross-referenced to work/e27/lanes/c5-sb-duties/FINAL/register.json (`dutyRef`: state, boss, file path under data/original-client/duties/e27-sb/): 241 242 247 239 registered-inert; 243 263 held -> `duty-boss-open`. Quest battles are referenced by id; territory for QB 158 160 167 5017 (QuestBattle sheet row absent for 5017) comes from the c5-sb-duties `soloBattlesOpen` list (671, 686, 687, 684; `territorySource` says so); the QB data files do not exist (gate `quest-battle-data`; NPC table of 684 is empty: planevent is a 46-byte stub).
7. Capability tokens: cutscene, hand-over, scene-zone-move, eobj-interact, event-enemies, emote, quest-battle, instance-duty; `closedCapabilities` = tokens not in event_flow.SUPPORTED_CAPABILITIES (== ClientQuests.FrontServedCapabilities minus the switch-gated `quest-var-sync`). Closed in this slice: eobj-interact 12 quests, event-enemies 7, instance-duty 4, quest-battle 4, emote 1.
8. Web: not used (every datum is from local sheets/files).

## What the slice still lacks (exact data, per quest in `definition.open`)
- 67 scene pins (quest/seq/actor + candidate scenes) in 22 quests: need a client scene measurement.
- 12 kill names: 68065 BNpcBase 8050; 68072 8045 (candidate 5578 帝國繩鬥士 seen in the territory, not at the Level row) and 8033; 68076 7534; 68078 8045 8032 (candidates 5578, 5845); 68080 7553 7554 8045 8033 8040 7568. Level rows listed in each datum.
- 68068 EObj 2008200 賈萳乙太之光 at seq 3 (territory 683, area 7008347) and seq 5 (719, area 6854485): no EObj layout row in the 683/719 tables.
- duty boss bodies CFC 243, 263 (c5-sb-duties holds them).
- Play gates (not definition data): none of the territories 612 614 620 621 622 628 635 639 682 683 684 ... is in data/territories/served-index.json (only 129 is); the QB data files for 158 160 167 5017; closed capabilities above. The zone conversion (g3*/e3* terrain) is outside this lane.

## Per-quest table
Columns: chain position, id, TC name, level, capability tokens, pins (s structure, j join, x order-exact, d order-dp; acc = order-dp pinned by the isAccept rule), kills bound/total, open items, territories not served.

| # | id | name | Lv | capabilities | pins | kills | open | not served |
|---|---|---|---|---|---|---|---|---|
| 83 | 68052 | 響徹草原的歡呼聲 | 66 | emote | s2 j17 x0 d38 (acc 0) | - | scene-pin-open 3 | 622 |
| 84 | 68053 | 紅色的祈願 | 66 | - | s2 j15 x11 d0 (acc 0) | - | none | 622 |
| 85 | 68054 | 重返動亂之地 | 66 | cutscene | s2 j12 x0 d2 (acc 0) | - | none | 614,622 |
| 86 | 68055 | 解放之路 | 67 | cutscene | s2 j22 x0 d0 (acc 0) | - | none | 614,639 |
| 87 | 68482 | 滴水不漏塔塔露 | 67 | hand-over | s2 j10 x8 d0 (acc 0) | - | none | 614,628,639 |
| 88 | 68056 | 少女的目光 | 67 | cutscene,eobj-interact,event-enemies | s2 j25 x0 d7 (acc 0) | 1/1 | scene-pin-open 4 | 614 |
| 89 | 68057 | 多瑪起義 | 67 | - | s2 j12 x2 d0 (acc 0) | - | none | 614 |
| 90 | 68483 | 破銅爛鐵的決意 | 67 | eobj-interact,hand-over | s2 j18 x0 d15 (acc 0) | - | scene-pin-open 4 | 614 |
| 91 | 68058 | 武士今不在 | 67 | eobj-interact,hand-over | s2 j20 x0 d21 (acc 0) | - | scene-pin-open 4 | 614 |
| 92 | 68059 | 決戰前夜 | 67 | cutscene | s2 j17 x0 d8 (acc 0) | - | none | 614 |
| 93 | 68060 | 決戰多瑪王城 | 67 | cutscene,eobj-interact,instance-duty,scene-zone-move | s2 j19 x0 d5 (acc 1) | - | scene-pin-open 4 | 614,1144 |
| 94 | 68061 | 多瑪 | 67 | cutscene,scene-zone-move | s2 j33 x0 d20 (acc 19) | - | none | 614,628,682 |
| 95 | 68062 | 離別和歸來 | 67 | cutscene,scene-zone-move | s2 j9 x0 d5 (acc 0) | - | none | 628,639 |
| 96 | 68063 | 你已不在 | 67 | - | s2 j14 x0 d14 (acc 14) | - | none | 612 |
| 97 | 68064 | 雷天軍星 | 67 | cutscene,quest-battle,scene-zone-move | s2 j12 x0 d15 (acc 0) | - | scene-pin-open 5 | 612,635,671 |
| 98 | 68065 | 擊潰殘敵 | 67 | event-enemies | s2 j13 x0 d12 (acc 0) | 2/3 | kill-name-open 1, scene-pin-open 1 | 612 |
| 99 | 68066 | 梅氏村落 | 67 | cutscene | s2 j14 x0 d11 (acc 0) | - | scene-pin-open 3 | 612 |
| 100 | 68067 | 毗羅派之神、伽黎亞派之神 | 67 | - | s2 j7 x3 d0 (acc 0) | - | none | 612 |
| 101 | 68068 | 美神吉祥天女 | 67 | cutscene,eobj-interact,instance-duty,scene-zone-move | s2 j14 x0 d11 (acc 4) | - | scene-pin-open 2, eobj-not-placed 2, duty-boss-open 2 | 612,674,683,719 |
| 102 | 68069 | 溫暖的款待 | 67 | - | s2 j15 x0 d11 (acc 0) | - | scene-pin-open 2 | 612 |
| 103 | 68070 | 前往山岳地帶 | 68 | cutscene,scene-zone-move | s2 j14 x8 d0 (acc 0) | - | none | 612,620 |
| 104 | 68071 | 阿拉基利的軍事會議 | 68 | cutscene | s2 j7 x0 d6 (acc 0) | - | scene-pin-open 1 | 620 |
| 105 | 68072 | 支援任務 | 68 | cutscene,eobj-interact,event-enemies | s2 j0 x0 d8 (acc 0) | 2/4 | kill-name-open 2, scene-pin-open 1 | 620 |
| 106 | 68073 | 混亂的監望塔 | 68 | cutscene,eobj-interact | s2 j9 x0 d28 (acc 0) | - | scene-pin-open 8 | 620 |
| 107 | 68074 | 悲傷的歸途 | 68 | - | s2 j10 x0 d13 (acc 0) | - | scene-pin-open 1 | 620 |
| 108 | 68075 | 為了生和死 | 68 | - | s2 j9 x9 d0 (acc 0) | - | none | 620 |
| 109 | 68076 | 方舟之上 | 68 | cutscene,eobj-interact,event-enemies | s2 j16 x27 d0 (acc 0) | 0/1 | kill-name-open 1 | 620 |
| 110 | 68077 | 開闢突破口 | 68 | - | s2 j12 x18 d0 (acc 0) | - | none | 620 |
| 111 | 68078 | 出賣靈魂的村落 | 68 | eobj-interact,event-enemies | s2 j17 x0 d30 (acc 0) | 1/3 | scene-pin-open 3, kill-name-open 2 | 620 |
| 112 | 68079 | 注勇氣於心中 | 68 | - | s2 j9 x0 d9 (acc 0) | - | none | 620 |
| 113 | 68080 | 潛入帝國白山堡 | 69 | cutscene,eobj-interact,event-enemies,instance-duty,scene-zone-move | s2 j15 x0 d22 (acc 0) | 0/6 | kill-name-open 6, scene-pin-open 7 | 620,1145 |
| 114 | 68081 | 勞班的一計 | 69 | - | s2 j2 x0 d2 (acc 2) | - | none | 620 |
| 115 | 68082 | 自由或是死亡 | 69 | cutscene,event-enemies | s2 j4 x0 d18 (acc 0) | 3/3 | scene-pin-open 2 | 620 |
| 116 | 68083 | 紅衣女子 | 69 | cutscene,eobj-interact | s2 j7 x0 d9 (acc 0) | - | scene-pin-open 2 | 620,635 |
| 117 | 68084 | 基拉巴尼亞湖區 | 69 | cutscene,scene-zone-move | s2 j7 x6 d0 (acc 0) | - | none | 620,621,635 |
| 118 | 68085 | 勝利之鑰 | 69 | quest-battle,scene-zone-move | s3 j7 x0 d10 (acc 8) | - | none | 621,686 |
| 119 | 68086 | 尤里安傑的秘策 | 69 | cutscene,quest-battle,scene-zone-move | s2 j9 x0 d8 (acc 6) | - | scene-pin-open 1 | 621,684 |
| 120 | 68087 | 向自由進軍 | 69 | cutscene | s2 j21 x0 d25 (acc 0) | - | scene-pin-open 4 | 621 |
| 121 | 68088 | 阿拉米格正門攻防 | 70 | cutscene,hand-over,quest-battle | s2 j9 x0 d7 (acc 0) | - | scene-pin-open 2 | 621,687 |
| 122 | 68089 | 紅蓮解放者 | 70 | cutscene,instance-duty,scene-zone-move | s2 j34 x0 d27 (acc 0) | - | scene-pin-open 3 | 621,635,679,727,1145,1146 |
| 123 | 68498 | 冒險邀請 | 70 | cutscene,eobj-interact | s2 j1 x1 d0 (acc 0) | - | none | 635 |

## Ran
- Builder (10 s, venv python -I -B -X utf8), `make_patch.py`, `git apply --check` (OK), patch applied into an empty scratch git repo, there `check.py <repo> --npcs <overlay>`: 41 definitions, 18 complete, 83 open items, 0 problems; `test_check.py`: real data passes + 40 planted mistakes all reported (names, level, previous, NPC/EObj claims, Level rows, scene pins, kill name macro / AkuTrack binding, capabilities, territories, open-item bookkeeping, duty references, QuestBattle territory, slice membership of 67150/68498).
- Builder run twice: identical patch sha256.
- Checker dependencies: the installed TC sheets (named_tables/exd), `tools/story/_msq_schema.py`, `state/test-work/story-schemas/<hash>.Quest.yml`, `tools/engine_route/town_schemas/{ENpcResident,Level}.yml`, data/story/**, the AkuTrack gz, and (optional) the c5-sb-duties register.
- NOT run: check_enemy_names.py, .NET, any suite, the game or client, any listener. Nothing here was seen in the client.
