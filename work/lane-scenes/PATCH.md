# lane-scenes PATCH

Engineering data and code only. Nothing here was played in the client. Evidence tiers: client-sheet / client-lua-static = verified local; Sapphire 3.3 scripts, Questionable, AkuTrack = reference only; INFERRED = this lane; 改編 = adapted proposal.

## 1. Files (all under D:\Download\remake\work\lane-scenes\)

| File | Purpose |
|---|---|
| scene_mapper.py, build_scenes.py | mapper and generator (521 quests) |
| changed/data/original-client/quests/scenes/<questId>.json + index.json | sequence -> actor -> scenes |
| build_playable_scenes.py | rebuilds playable.json / playable-blocked.json (venv python -I -B) |
| changed/data/original-client/quests/playable.json, playable-blocked.json | new lists (schema /2) |
| build_quest_battles.py | quest battle files |
| changed/data/original-client/quest-battles/<qbId>.json + index.json | 103 battles |
| changed/data/original-client/opening/uldah-chain.json | Ul'dah opening chain |
| changed/work/original-client-run/scene_flow.py, test_scene_flow.py | scene play and quest battle runner |
| test_scenes.py, results/validation.json, results/playable-before-after.json | checks |

Copy the three `changed/` subtrees over the live tree (data/original-client/{quests,quest-battles,opening}, work/original-client-run/scene_flow*.py). `playable.json` replaces the old one; `QuestPlans` reads the same `steps[].scenes[]` shape only when a step has a single interaction, otherwise read `steps[].interactions[]`.

## 2. Method (summary)

The client Lua never says which scene the server plays. Mapper: quest-sheet listener rows give slots (actor, sequence, kind); Lua scenes give units (speakers, choices, trade, battle prompt, cutscene, offer/accepted/decline pattern); forced structural pairs (issuer offer chain, receiver reward, battle prompt after briefing, trade then result talk); the rest by monotone-alignment DP over scene number order. Every interaction carries a confidence: structure, join, reference (one hand override, 66130), order-exact, order-dp.

Validation (engineering, against Sapphire 3.3 as reference key, in-sample, NOT TC truth): heads recall 0.752, precision 0.792 (860/1144 keys, 210 quests). By confidence: structure 0.953, join 0.871, order-exact 1.0 (67/67), order-dp 0.554. Against the previous build's 112 complete quests: recall 0.906, precision 0.705. Interactions: structure 1095, join 1048, order-dp 2490, order-exact 239, reference 1. Quests: mapped for play 240, mapped but unconfirmed 157, still unmapped 124 (of 521). The previous build's 13 playable quests all remain mapped to at least their former scenes (test_scenes.py ok 21345, fail 0).

order-dp is never counted as playable.

Playable list: before 13 playable / 98 blocked of the 112 step-list-complete quests. After 18 playable (tier A 15, B 1, C 2, D 0); the new gate scans every typed quest (not only the 112), so blocked is 499 there and is not comparable with 98. All 13 old quests stay playable; new: 65839, 65866, 66155, 69392, 66245. Quest-battle quests reach 0 playable because their entry or other steps are only order-dp or unmapped.

## 3. JSON contract

scenes/<questId>.json: `interactions[]` {sequence, actor{id,define,name,listenerKind}, trigger, stepType, headScene, scenes[]{scene, role, returns, isCutscene, cutscenes, fadeOutWithoutFadeIn, handsOverItems, startsQuestBattle, suggestedSceneFlags}, playPlan (each scene: playAfter, when{returnIndex, op, value}), confidence, basis, completesStep, nextSequenceOnComplete, hasCutscene, needsFadeOrZoneMove, handsOverItems, tradeItems (INFERRED fallback to event items), startsQuestBattle}; per quest: noScene, unusedScenes, readiness{stepsWithoutMapping, stepsWithOrderDpOnly, mappedForPlay, mappedButUnconfirmed}, previousBuildDisagreements, override, eventItemVars, sapphireReferenceChain, questBattleIds.

quest-battles/<id>.json: sheet (timeLimit, levelSync, scene), territory, entry (confidence, scenes), dutyListenerRows, objective, allies, enemies (layout, reference-tier nameCandidate), cutscenes, yellKeys, winLose (adapted 改編), enemyActions (candidates; videoObservedCasts), adaptedProposal (start, waves), tiers. Index: 103 files, 99 quests with a battle, entry placed 96 (structure 13, join 24, order-exact 6, order-dp 53, none 7), 43 at order-exact or better; 1342 enemy placements, 1070 with a reference name candidate (displayed names must still be checked against BNpcName per AGENTS.md).

Rules messages emitted by scene_flow (rules host side): quest-op accept / hand-over / complete / talk / battle-enter / battle-result; quest-battle start. Travel ops: scene-zone-move, enter-quest-battle, leave-quest-battle. One EventFinish per EventStart (EventFinish echoes handler/type/arg). Test: test_scene_flow.py ok 34 fail 0, including a walk of 4873 interactions.

## 4. Hook points

- `EventFlow._route_Quest`: look up `SceneDocs.interaction(quest, seq, actor)` (min_rank order-exact), create `SceneRun(...).start()`, send `SceneStep.packets`.
- `EventFlow._on_return` / yield: route to `SceneRun.on_return(scene, values)`; forward `step.rules` to the rules host, `step.travel` to the travel layer.
- `QuestPlans`: load playable.json schema 2; use `capabilities` and `tier` to gate offers.
- Quest battle: on `battle-enter` create `QuestBattleRun(doc, quest, return_to)`; `enter()`, then `on_result('win'|'lose')`.
- `build_playable`: replace its scene gate by build_playable_scenes.py (same other gates).

## 5. Measurement list (nothing guessed)

- M1 cutscene EventPlay flags (candidate 0xC01, REFERENCE; default 0).
- M2 hand-over (NpcTrade) answer carrier: return 4 values vs yield.
- M3 zone-move target/mechanism for FadeOut-only scenes.
- M4 solo-duty zone-in, director start, result packets and TimeLimit unit (minutes INFERRED).
- OPENING_EVENT_HANDLER role in 66130; which interaction triggers scene 3 (howto announce).
- Event item grant via 718 UI8 vars.
- ENpc 766 client-local question.
- Meaning of the EventFinish result byte.
- Quest battle win/lose, waves, enemy AI: no source, 改編 only.
- Opening handler start type 15.

## 6. Quest battle summary

103 files; 99 quests carry a battle. Entry placement confidence listed in section 3. 37 (大霸王樹下, territory type 270, EObj 2001853, seq 1, structure) and 18 (成功的兩面, type 248, 銅刃團衛兵 1002952, seq 4, structure) each have 3 allies and 4 enemy placements in the layout. THM/BLM evidence-pack observations are attached tier-labelled in the files.

## 7. Known gaps

order-dp precision about 0.55; Sapphire key is in-sample and not TC truth; 66130 receiver run is a reference override; 65856 seq 3 unmapped and seq 1/4/6 order-dp; 66086 seq 1 unmapped; 66207 seq 1 order-dp; many quests blocked by unsupported step types (interact-eobj, instance, attune), missing BNpcName, level over 20.

## 8. 負責人檢查清單（烏爾達哈開場鏈）

順序（資料來源為任務表前置關係）：

1. 建立角色（咒術士）。需確認開場事件 handler 0x130003、啟動類型 15。（待測量）
2. 領域 182 開場：場景 0、1，過場 186/139/187。需要過場旗標（M1）與淡出換區（M3）。
3. 66130 歡迎來到沙漠之都：維蒙德 場景 0-2；莫莫蒂 過場 4、獎勵 5。後者為參考伺服器覆寫，需實機確認；場景 3 觸發者未知。
4. 66106 冒險者入門：需要以太之光登錄步驟；seq 1 的兩個對話僅依序推定，暫不納入可玩清單。
5. 66131 前往烏爾達哈調車庫：僅對話與獎勵，可玩（等級 4）。
6. 66207 美味的慰勞品：三名衛兵交付道具（M2），seq 1 為依序推定，需實機確認；獎勵治療劑。
7. 66086 大霸王樹下：任務戰鬥 37（M4），seq 1 的對話場景未對應，需補。
8. 65839 預約的禮品：兩次交付道具（M2），已對應，獎勵栗鼠肉排。
9. 69388 備戰：僅對話，可玩。
10. 65843 礦石狂：擊殺計數（UI8 變數）。
11. 65856 成功的兩面：四名小孩交付、任務戰鬥 18（M4）；seq 3 未對應。
12. 咒術士行會 65719 / 65881 / 65882：首個野外任務，擊殺計數，已對應。

不使用測試授與的最小能力：過場播放、交付道具視窗與道具授與、任務戰鬥進出、淡出換區、以太之光登錄。以上皆為工程資料，尚無實機證據。
