# Lane class-PGL (Lv5-30 PGL class quests) - STATUS

Result: **no Lv5-30 PGL class quest can be registered on the currently served capabilities** (event_flow.py:370 `SUPPORTED_CAPABILITIES = guild-join, scene-zone-move, hand-over, cutscene`). `register.json` therefore has `register: []`. I did not relax any quest to get one through. What the patch adds is inert blocker definitions + a checker that fails if a quest is ever registered while a capability is missing.

## Patches (against HEAD c48625f, both pass `git apply --check` from the repo root; only new files)
- `class-pgl-data.patch`: `data/original-client/quests/e27-class-PGL/{66090,66091,66094,66098,66102,66103,66234}.json` + `register.json`.
- `class-pgl-tools.patch`: `tools/e27-class-pgl/{build_class_pgl.py,check_class_pgl.py,test_class_pgl.py}`.
Switches: none. Nothing is loaded by QuestCatalog / the front (files are outside playable.json; `registrable:false`, register `enabled:false`).
Definition shape: playable.json-style quest records (steps/targets/todos/kills) plus `capabilitiesNeeded/Missing`, `blockers`, `open`. 66094 is already in playable.json (tier D); its file is a blocker record only (`inPlayableJson:true`, checked against playable.json).

## Per quest (Lv5-30 chain: 66090 -> 66091|66234 -> 66094 -> 66098 -> 66102 -> 66103)
| quest | missing capability | exact blocker rows (MEASURED = class-PGL-MNK.json client-sheet / spawns files) |
|---|---|---|
| 66090 堅若磐石 Lv5 | eobj-interact, event-enemies | seq1 古舊金幣 EObj 2001280-83, 2001285: no Level placement (area circles r203 type 51 only). seq3 base 131 enemies from 試煉之岩 EObj 2001541-44 (no placement). Listener Level rows 4068746/4068756/4068761/4068766 == instanceIds of spawns/140.json `140.quest.QST_CLSPGL_050.113.131` (MEASURED set equality) -> 土元精 (BNpcName 113, Lv4-5; name via legacy export = INFERRED for 7.3). ToDo qty 5 vs counter max 4 vs 4 rows: OPEN. |
| 66091 疾風迅雷 Lv10 | eobj-interact, combo-credit | seq1 木人: Level rows only EObj 2001718-22 (terr 130, type 45); 2001514-18 and ENpc 1004382-92 unplaced; ToDo qty 8 vs Lua max 5 vs journal 5: OPEN. seq3 listener base 771 ConditionType 0 (no BNpcName): journal says 盧恩族護甲手, only ambient 771 group in terr 141 is BNpcName 266 (Lv9, 23 pts) but base 771 is also 盧恩族拍岸手 (terr 135) / 盧恩族搗亂者 (terr 148) -> name INFERRED, so the checker refuses to bind it (`nameCandidates` x3). Credit rule for "崩拳 x3 as combo finisher" has no data. |
| 66234 疾風迅雷 Lv10 | eobj-interact, combo-credit | same as 66091; placed EObj 2001798-2001802 only; ToDo qty 0 vs counter max 5. |
| 66094 鬥魂不再 Lv15 | eobj-interact, quest-battle | seq5 wait-at-location EObj 2001349 指定地點 (EVENT_ACTION_WAITING_SHOR=11, terr 141 (-241.4,8.10,-32.2)); quest battle 30 (terr 258, entry scene 14, bases 690-694 unnamed, no schedule/win/timer). seq1 毒蟾蜍 (BNpcName 216, base 26, ConditionType 1) is servable: spawns/141.json 8 pts Lv14, legacy candidate. 15 scenes shared, 6 and 7 unassigned. |
| 66098 點燃鬥魂 Lv20 | eobj-interact, event-enemies, quest-battle | seq2 拳擊的痕跡 EObj 2001389-91 unplaced, 連擊 (Action 53). 7 listener Level rows (3996145/50/230/232 base 57; 4023653/54 base 136; 4172347 base 139) == instanceIds of spawns/145.json `QST_CLSPGL_200`: 黃蜂雲 (696) x6, 毒水蜥 (950) x1 (name of 139 appears in no ToDo/journal text: weakest binding). seq3 hand-over 黃蜂的毒針 x15 (served only with OF_QUEST_ALLOW_HANDOVER=1). Quest battle 31 (terr 259, entry scene 14, bases 695-697). |
| 66102 烈火光明星，馳騁奔流星 Lv25 | eobj-interact, quest-battle | seq3 place 木人 (item 2000409) at 4 指定地點 EObj 2001522-25 (terr 146; Level rows exist). seq2/4 talk 秋秋拓 ENpc 1003829 (terr 146). Quest battle 32 (terr 260, entry scene 12, bases 698-702, 716; 呼喚 983 owner/schedule UNKNOWN). Scenes 1,2,11 shared. |
| 66103 拳聖 Lv30 | quest-battle only | quest battles 33 (terr 261, scene 5) and 34 (terr 251, scene 8), bases unnamed; scenes 3 and 17 unassigned. Everything else is servable by name: 哈蒙 ENpc 1003830 (terr 146), seq2 沙蠕蟲 (BNpcName 290, base 357, ConditionType 1; spawns/146.json 21 pts Lv31-32, legacy candidate), 維格法爾 1003890 (terr 130). Kill qty ToDo 1 vs Lua max 5 vs journal 5: OPEN. Nearest to registrable once a quest-battle capability exists. |

Not covered by any blocker above: emote (none of these quests has one), BNpcName for quest-battle enemy bases (OPEN, kept unbound; checker enforces).

## Codex round2-fixes/jobs verification (PGL only; Codex's advance set stops at Lv15, so Lv20/25/30 have no Codex entry at all)
- starter 66069: confirmed vs playable.json/sheets: guild 65714, join 66068, follow 66089, issuer 1001286 伽伽魯納, mentor/receiver 1003817 哈蒙, hunts 262/351 (terr 140,141), 632/385 (141), 318/205 (141), each 3, counters UI8AL/UI8BH/UI8BL. Note (not an error): scenes [0,3,4] - the talk step lists scenes 2 and 3 in playable.json; 3 matches the live "join" plan scene in docs/original-client-play.md E26-live2; first-listed would be 2.
- advance 66090: Codex refuses because of one placement ("open-event" target 4068746 only). Correction/extension: the listener has FOUR Level rows (4068746/56/61/66) and all four are the legacyQuest instanceIds of QST_CLSPGL_050 (土元精 113), so the enemy side is better bound than Codex records; the true blockers are the unplaced 試煉之岩 spawners and the qty 5-vs-4 conflict. Seq1 counts 5 coins: ok.
- advance 66091/66234: Prior/Any/Sibling match the class file. Codex lists the unplaced EObj 2001514-18 / 2001790-95 as interact targets; only 2001718-22 and 2001798-2001802 have Level rows. Target 266 for the 崩拳 step is INFERRED (listener is base 771, ConditionType 0). 66091 sheet qty 8 vs Count 5.
- advance 66094: `Skill 25761` only; local jobQuest.unlockActions also lists 鐵山鬥氣 (36940, Lv15). Seq5 `Action 11` is EVENT_ACTION_WAITING_SHOR (an event action, not a combat Action). Targets 1003822/1004149/1003827/1001445/1001578/1004148 and battle 30 / entry scene 14 confirmed.

## What I ran
- `py -I -B -X utf8 tools/e27-class-pgl/test_class_pgl.py --repo <HEAD tree> --defs <scratch copy>`: 15 tests OK (1 clean run incl. TC-sheet names, generator==files, 11 negative mutations: wrong BNpcName string/id, wrong Level row, name picked from base only, moved/renamed NPC, wrong spawn tier, hidden capability, registrable flag, registering a blocked quest, playable.json flag).
- `check_class_pgl.py --repo . --defs <scratch copy>`: 0 issues, 7 definitions. It reads TC sheets (BNpcName, ENpcResident, EObjName) read-only via tools/job_audit/local_excel.py; `--no-sheets` skips and says so. It also re-reads event_flow.py SUPPORTED_CAPABILITIES at run time and reports drift.
- `git apply --check` for each patch and both together: pass. Everything was built in a scratch dir outside the repo.
Not run: dotnet (no .NET change), the game, any server, the client; the patch was not applied to the repo; the tests were run against a scratch copy of the defs, not an applied tree.

## Evidence labels
- MEASURED: names/IDs/positions/rows above (client-sheet + sheets); spawn files contents and the exact instanceId set matches.
- INFERRED: every BNpcName for ConditionType 3/0 steps (legacy Sapphire export, `legacy_layout_candidate`, runtime_ready=false; client LGB has 0 BattleNPC); ConditionType 1 = BNpcName reading; journal-to-seq mapping.
- OPEN: all quest-battle enemy names, skills, schedules; qty conflicts (66090 5/4, 66091 8/5, 66103 1/5); how 試煉之岩/拳擊的痕跡/木人 produce enemies or credit hits; scene dispatch for the shared/unassigned scenes.

## Questions only a live session can answer
1. Does 對試煉之岩施以連擊 spawn one 土元精 per rock (4) or does the quest need a 5th? 2. What does the client send for 木人 hits and is "連擊" a requirement of the EObj event? 3. How is 崩拳-after-正拳 x3 reported (counter UI8BH)? 4. Entry sequence/actor for each YesNoQuestBattle scene (14/14/12/5/8).
