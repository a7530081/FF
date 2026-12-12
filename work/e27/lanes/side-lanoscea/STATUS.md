# E27 patch lane side-lanoscea: 2.0 side quests of Lanoscea and Limsa Lominsa (outside the playable list)

Engineering data only. Nothing here was observed in the client. No game, server or listener was started. Git was used read-only. The only file system writes were inside this lane folder and the scratch directory outside the repo.

Labels: **MEASURED** = sheet row, decoded client script, or file:line. **INFERRED** = derived by a written rule. **OPEN** = not determined.

## Deliverables (this folder)
- `side-lanoscea.patch`: new files only (375), applies with plain `git apply`; `git apply --check` from the repo root = OK. Folder created: `data/original-client/quests/e27-side-lanoscea/`.
  - `<questId>.json` x 302: one definition per inventory quest (plan record + `e27SideLanoscea` block: kind, hub, status, blockers with codes and labels, previous chain with where, sheet rewards, non-zero sheet columns).
  - `register.json`: inventory partition (register / conditional / closed / crossLane), hubs, kinds, blocker-code counts.
  - `scenes/<id>.json` x 70: scene maps for every non-closed quest (the main tree has none for these ids).
  - `check_side_lanoscea.py` (checker) and `test_side_lanoscea.py` (26 negative mutations, all detected).
- `HOOKS.md`: merge steps for the integrator (nothing is applied).
- `build_side_lanoscea.py`, `assemble_side_lanoscea.py`, `make_patch.py`: lane-local builders; `stage/` is the staged tree.

## Selection (MEASURED, data/story/quests-index.json, which derives from the Quest sheet)
Inventory = issuer territory in {128 利姆薩・羅敏薩上層甲板, 129 利姆薩・羅敏薩下層甲板, 181 利姆薩・羅敏薩, 134 中拉諾西亞, 135 拉諾西亞低地, 137 東拉諾西亞, 138 西拉諾西亞, 139 拉諾西亞高地, 180 拉諾西亞外地}, level <= 50, not inMsq, section != 職業任務, not in definitions-e25d.json, not in playable.json. Result: **320** quests (0 were in playable.json; the playable list was the exclusion, so "outside the playable list" holds for all).

| Hub (issuer territory) | Quests | register | conditional | closed |
|---|---|---|---|---|
| 利姆薩・羅敏薩上層甲板 128 | 81 | 4 | 4 | 65 |
| 利姆薩・羅敏薩下層甲板 129 | 40 | 5 | 9 | 22 |
| 中拉諾西亞 134 | 10 | 1 | 0 | 9 |
| 拉諾西亞低地 135 | 25 | 4 | 0 | 20 |
| 東拉諾西亞 137 | 44 | 5 | 0 | 36 |
| 西拉諾西亞 138 | 67 | 15 | 10 | 40 |
| 拉諾西亞高地 139 | 6 | 2 | 2 | 2 |
| 拉諾西亞外地 180 | 46 | 3 | 6 | 37 |
| 利姆薩・羅敏薩 181 | 1 | 0 | 0 | 1 |
(Hub counts include the 18 crossLane ids, which have no file: register 39 + conditional 31 + closed 232 + crossLane 18 = 320.)

Kinds (genre-based, INFERRED mapping): side 121, seasonal-event 86 (紅蓮祭, 降神祭 and others; all have Quest.Festival), beast-tribe-daily 60, moogle-delivery 24 (郵差莫古利), beast-tribe-story 13, side-feature 7 (非著名調查員, 來訪者任務, 第七靈災回憶錄), guild-join 4, grand-company 3, other 2.

## Result
| Result | Count | Meaning |
|---|---|---|
| register | 39 | every pipeline gate passes, capabilities within the served set, no sheet blocker, kind side. All 39 are `side`. |
| conditional | 31 | gates pass but a sheet or capability blocker remains (beast-tribe dailies 14, moogle 4, side with an unserved capability 6 + 1, hand-over shape 4, reward column without consumer 1, beast-tribe story 1) |
| closed | 232 | a pipeline gate or a kind/sheet blocker holds |
| crossLane | 18 | owned by another lane (no file here): 65550 65595 65648 65702 65721 65722 65727 66229 66230 66231 66232 66640 66670 66689 66969 67064 67100 67926 (open-levequest, open-guildhest, open-retainer, doh-BSM/ARM/CUL/FSH, open-grand-company, side-thanalan for 65702 and 66689) |

Only 19 of the 39 register entries are reachable once registered: the others have a previous quest that is not playable (MSQ or side quests defined in e25d but blocked, e.g. 66002, 66005, 66368, 66393) or is another closed quest of this lane. Each entry carries `previous[].where`.

Blocker codes (quests may carry several): KIND-SYSTEM 184, CAP-UNSERVED 154, SCENE-ORDER-DP 105, NAME 91, REWARD-UNSERVED 87, FESTIVAL 87, PLACEMENT 81, SCENE-MAP 73, BEAST-TRIBE 68, EVENT-ENEMY 17, DELIVERY-QUEST 17, STEPS-NOT-TYPED 16, COUNTER 10, QUEST-LOCK 6, HAND-OVER-SHAPE 4, SPAWN 2, LEVEL-MAX 1.

## Rewards (MEASURED from the Quest sheet; checked by the checker against the sheet row)
Each definition carries `rewardsSheet`: gil (GilReward), expFactor (ExpFactor; values seen 50/75/100), items (Reward[n] x ItemCountReward[n], names from the Item sheet), optionalItems (OptionalItemReward[n]), itemRewardType, and `sheetColumnsNonZero` (every other non-zero reward or lock column: ItemCatalyst, SystemReward, EmoteReward, GeneralActionReward, TomestoneReward, ReputationReward and so on). The EXP amount `expOriginal` is **INFERRED**: floor(ExpFactor x ScaledQuestXP(Lq) x QuestExpModifier(Lq) / 100), tables from data/original-client/quests/quest-exp.json, Lq = ClassJobLevel[0]. The rules convert it to the player's career EXP at run time (ClientQuests.cs:265).

## Method (all reused code, run in scratch)
1. Records: work/quest-data/build_quest_steps.build_record on the 320 ids (same code that wrote records.json for the 521 MSQ/class quests). 0 errors.
2. Scene maps: work/lane-scenes/build_scenes.build_one (the mapper that made data/original-client/quests/scenes). It was validated on MSQ/class only, so every mapping here is INFERRED.
3. Gates / plan: work/e25d/tools/build_playable_e25d.py run from source, truncated before its R0 list merge, with two patches only: the "MSQ or class/job only" membership gate is off, and the counter-hold policy (which validates MSQ/class quests) is skipped. Everything else (placement, BNpcName, spawn dataset, UI8 counter, scene confidence, step types) is the shipped rule set. 304 typed, 72 gate-clean, 232 blocked; 16 steps-not-typed.
4. Extra blockers the MSQ gates do not test, from Quest sheet columns (MEASURED): BeastTribe, Festival, DeliveryQuest, GrandCompany, QuestLock (no reader exists in src: grep), unserved reward columns, hand-over of anything but one event item per trade step (the shape of QuestTradeMulti.cs:10 comment, INFERRED rule), kind not side.
5. Prerequisites recomputed against playable.json plus this lane's register.

## What I ran
- `build_side_lanoscea.py <scratch>`; `assemble_side_lanoscea.py <scratch>`; `make_patch.py`.
- `check_side_lanoscea.py --defs <folder> --repo-root .` on the stage folder and on a scratch copy made by `git apply` of the patch: 0 errors, 0 notes (65702 and 66689 are defined by lane side-thanalan and were moved to crossLane after the second run; stale files are removed by the assembler).
- `test_side_lanoscea.py`: clean copy passes; 26 of 26 mutations detected.
- `git apply --check work/e27/lanes/side-lanoscea/side-lanoscea.patch` from the repo root: OK.
Not run: the client, the front, any server, `dotnet`, work/e14/run-suites.sh.

## Overlaps with other lanes
18 ids listed above are crossLane (no file here). The checker re-scans work/e27/lanes at run time and errors if a register id is claimed elsewhere.

## OPEN items and the shortest live measurement
1. **91 quests have a kill target without BNpcName** (NAME). Shortest: for each, kill the target in the client and read the nameplate against Quest.ToDo layout rows; or bind BNpcBase to BNpcName through the Level sheet Object + territory spawn data as e25d did for MSQ.
2. **149 quests have a step mapped only by order alone or without any scene** (SCENE-ORDER-DP 106, SCENE-MAP 73, overlapping). Shortest: play the first interaction of one such quest and record which scene the client opens.
3. **81 PLACEMENT blocker entries** (issuer, receiver or target ENpc not in data/original-client/npcs). Shortest: add the Level-row placement for the listed territories (荷爾瑪伽, 瑪雅爾・莫雅爾, 莉賽特・德・瓦倫提昂 and others, listed in the gates).
4. **39 register entries were never run**: the shortest live check is one hand-over-free one-step quest, for example 66010 以拳交心 (after 66002 is granted by test grant), then one hand-over quest 65649 正當手續.
5. Reward columns with no consumer (ItemCatalyst, SystemReward, EmoteReward, GeneralActionReward, ItemRewardType 3) are recorded, not applied; their meaning for the rules is OPEN.
6. Seasonal (Festival, 86 + others), beast-tribe (68) and moogle (24) quests need their systems; not attempted.
