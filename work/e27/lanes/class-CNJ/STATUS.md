# E27 lane class-CNJ (幻術士 class quests Lv5-30) - STATUS

Labels: MEASURED = read from a local file or sheet row (file:line / row given); INFERRED = reasoning from those; OPEN = needs a live session.
Nothing was run in the client, no server or listener was started, no .NET was built (this lane is Python + JSON only; no C# is touched).

## Result in one line
No CNJ class quest of Lv5-30 needs only front-served capabilities, so `register` is EMPTY. All 8 records are closed ("held") records with their exact blockers.
Served set (MEASURED, work/original-client-run/event_flow.py:370 and src/Reimagined.Runs/ClientQuests.cs:105, identical): guild-join, scene-zone-move, hand-over, cutscene.
Missing per quest (after correcting the e25d capability lists, see Corrections):
65584 土之試煉 Lv5: eobj-interact, event-enemies | 65627 風之試煉 Lv10 and 65683 (join variant): eobj-interact, event-enemies, quest-battle |
65628 水之試煉 Lv15: eobj-interact, event-enemies, quest-battle, use-action (+ event item 2000121 use) | 65629 希爾菲的試煉 Lv20: eobj-interact, event-enemies |
65976 心為森所惑 Lv25: quest-battle (+ eobj-interact, conservative) | 65977 領悟自然 Lv30: eobj-interact, event-enemies, quest-battle | 66615 偉人的後繼者 Lv30: quest-battle (+ eobj-interact, conservative; prerequisite 66049 is outside the chain).

## Patch (1) work/e27/lanes/class-CNJ/class-CNJ.patch  (new files only, LF)
`git apply --check work/e27/lanes/class-CNJ/class-CNJ.patch` from the repo root: PASSES against current HEAD + working tree (writes nothing). Also applied for real into a scratch copy outside the repo and re-tested there.
Files (all new, none shared is edited):
- data/original-client/quests/e27-class-CNJ/{65584,65627,65683,65628,65629,65976,65977,66615}.json - closed records in the definitions-e25d shape (+ `status: held`, `registrable: false`, corrected `capabilities`, `missingCapabilities`, `e27.blockers`). Event-enemy kills carry `eventEnemy.levelRow` + Level placement (no counter), EObj targets carry the Level row, 65628 carries `eventItems` and `actionIds`.
- data/original-client/quests/e27-class-CNJ/register.json - schema `e27-class-CNJ-register/1`, `register: []`, `held: [8 entries with missingCapabilities, gates, blockers]`.
- data/original-client/quests/e27-class-CNJ/sheet-snapshot.json - the sheet rows used (Quest, ENpcResident, BNpcName, EventItem, Action names; Level rows) so the checker runs without the TC install.
- tools/e27-class-CNJ/build_defs.py - regenerates the records from definitions-e25d.json + class-CNJ-WHM.json + the installed sheets (needs the TC install, read only).
- tools/e27-class-CNJ/check_defs.py - the checker (below). tests/e27-class-CNJ/test_check_defs.py - 13 unittest cases.
Switches: none. Inert by construction: the playable.json loader reads only that file; I grepped for recursive enumeration of data/original-client/quests (src, tools, work/original-client-run, work/e25*, work/e26/tools, tests) - the only matches are tools/story/build_quest_scenes.py:260 (rglob over the story pack's tables, not this folder), the msq/duty loaders and tests/Reimagined.Quests.Checks/Program.cs:773 (`Directory.GetFiles(dir, "*.json")`, non-recursive, dir = a quest data folder: OPEN whether `dir` can be the parent of e27-class-CNJ; non-recursive, so the subfolder is not read). Nothing registers a record.

## Checker (what it validates)
`python -I -B -X utf8 tools/e27-class-CNJ/check_defs.py [--repo R] [--live-tables <exd> --tools-dir <job_audit>] [--report f]`
Per record: quest/NPC names verbatim vs sheet; NPC and EObj Level rows (object id, territory, position); kill names vs BNpcName sheet; event-enemy Level row + BNpcBase vs the Lua listener rows (ConditionType 3, actorSpawnSeq == step seq); kill-to-EObj proximity <= 5 m and same territory; spawn availability in data/original-client/spawns/<territory>.json (levelSheet row present, BNpcBase equal, legacy twin name equal, legacyQuest point present); capability list covers what the steps need; missingCapabilities == capabilities minus served; no open record with an unserved capability; register entries; served-literal drift between event_flow.py and ClientQuests.cs.
Availability verdict for every kill is `event-spawn-required` (never counted as ambient; ambient groups of the same name are printed as information only).
Ran (scratch, outside the repo): tests 13/13 OK (also in a freshly patched scratch copy); checker static 10 event-enemy kills, 0 issues; checker `--live-tables` (snapshot Level rows and names vs the installed TC sheets) 0 issues.
Negative cases covered: wrong kill name, wrong NPC name, moved kill placement, moved NPC placement, 65977 reuse of the first Level row (caught by listener sequence and by distance), missing spawn row, legacy twin name mismatch, open record with unserved capability (file and register), dropped capability, wrong EObj row, served-literal drift.

## Corrections to Codex work/codex/arr-base/round2-fixes/jobs (verified against local rows)
Starter (CNJ 65558; verified.json plans[]): CONFIRMED consistent: issuer 1000323 瑪代勒 and mentor/receiver 1000692 艾・斯密・雅恩 (ENpcResident sheet), BNpcName 37 松鼠 / 49 花甲蟲 / 47 叢林魔菇 verbatim (BNpcName sheet), BaseId == NameId in spawns 148/154 (ambient, tier legacy_layout_candidate), 叢林魔菇 only in 148, scenes 0/1/2 = accept/talk/report (class-CNJ-WHM.json). Notes (INFERRED, no change needed): the class file has bnpcNameId null for 37 and 49, so the name binding is the spawn-dataset legacy tier, not client layout; Zones for 花甲蟲 list 134/135/140 (Limsa/Ul'dah-side territories, harmless, not on a Gridania start route).
Advance (advance/verified.json rules 20-23) - corrections, all MEASURED from class-CNJ-WHM.json listenerParamsRaw / defines:
1. 65584 seq 2 is `kill-UI8AL [134]` and has no EObj goal. The Lua rows are listener 294 ConditionType 3 value 2320919 (an event enemy, no counter) spawned at seq 2 after EObj 2000883 (土之濁, Level row 3766545) - same shape as 65627's `event-death`. It needs interact-eobj 2000883 then an event kill on Level row 2320919.
2. 65627/65683 seq 2 lacks the interact on EObj 2000885 / 2001229 (listener spawnSeq 2, Level 3768182 / 3896297) that precedes the 蜜蜂群 spawn (row 3768148, despawn seq 255 = stays).
3. 65628 seq 1 is `kill-UI8AL [136]`: the Lua row is ConditionType 3 value 3799227 (event enemy), preceded by EObj 2000889 水之濁 (Level 3799225) and EventItem 2000121 無濁的清水 (Lua ITEM0, held in sequences 0..255). Seq 4 is `talk` with Action 0 but the Lua define ACTION0 = 120 and Action 120 = 療傷 (sheet); ToDo text is 對身受重傷的鬼哭隊隊員施放療傷 on NPC 1003001. Listener rows carry questUInt8A 8 (EObj 2000889) and 18 (NPC 1003001): meaning not decoded (OPEN). The README's "QB16 missing in definitions-e25d" is right (e25d questBattles is empty for 65628; class file has QB 16).
4. definitions-e25d capability lists omit eobj-interact for 65584, 65628, 65629, 65977 and use-action for 65628. Opening event-enemies alone would make 65584 and 65629 look servable and stall at the interact.
5. definitions-e25d EObj placements are `unknown` (territory/levelRow null) where the Level sheet has exactly one type-45 row per EObj id: 65584 2000883 -> 3766545 (t154); 65629 2000891/2000893/2000895 -> 3878294 / 3771393 / 3769497 (t148); 65977 2000899/2000901/2000906/2001839 -> 3796483 / 3796487 / 3796492 / 4189822 (t153); 65628 2001838 -> 4189813 (t152); 65976 2002551/2002552/2002553 -> 4326366 / 4326393 / 4326375 (t153); 66615 2002391 -> 4306511 (t148). Filled in the records.
6. 65977 (class file and e25d) binds all three kill steps to Level row 3876178. The Lua listener rows are 3876178 (spawnSeq 1), 3876179 (3), 3876180 (5) and the three EObj rows lie within 0.5 m of those rows, so steps 1/3/5 = 3876178 / 3876179 / 3876180. Fixed in the record; the checker rejects the old binding. (65977 is Lv30, so it is not in the advance set.)
7. QuestBattle 54: class file linkedQuest 852182 (for 65627) vs quest-battles/54.json `quest.id` 65683. The QuestBattle sheet row 54 holds only layout param names and Level rows (no decoded linked-quest column); 852182 is unexplained (OPEN). QB 16/56/17/75 linked quests agree with their quests.
8. Kill name bindings stay INFERRED: BNpcName 134/135/136/553 match the ToDo text and the sheet verbatim (MEASURED), but the Level row -> BNpcName link is the Sapphire 3.3 legacy twin (QST_CLSCNJ001_001 etc.); the TC Level rows have no BNpcName. The AGENTS.md displayed-name rule is therefore only candidate-level; tools/job_audit/check_enemy_names.py was NOT run (it reads the playable catalogue; these records are not in it).
9. Scene dispatch differs between the class file (65584 step 2 -> scene 3 'inferred-order', step 3 shares scene 1) and e25d (order-exact 1/2/3/4). The records follow e25d; no client evidence for either.

## Exact blockers per quest (rows in each record's `e27.blockers` and register.json `held[].blockers`)
65584: eobj-interact 2000883 (Level 3766545 t154 (325.327,-4.885,390.474)) -> event enemy Level 2320919 BNpcBase 294 (BNpcName 134 污濁的土元精, name INFERRED) -> cutscene 4 (scene 3) -> talk 諾拉內爾 -> report. No front 'interact' sender and no spawn-on-interact.
65627/65683: eobj 2000885/2001229 + 2000887/2001230 (t152), event enemy 3768148 (BNpcBase 295, 蜜蜂群 553), QuestBattle 54 (t289, entry scene 8 order-dp, enemy script/waves/win-lose have no source = adaptation), order-dp scenes.
65628: eobj+item 2000889/2000121, event enemy 3799227 (297, 污濁的水元精 136), cast 療傷 (Action 120) on NPC 1003001, QuestBattle 16 (t234, entry actor 1006158 has an empty name, scenes 17/34 order-dp), steps 2-6 unmapped scenes, NPC 1003000 has an empty name.
65629: three eobj + event enemy pairs (t148; Level 3878392 / 3796339 / 3876177; bases 294/299/297; names 134/135/136), 希爾菲 changes ENpcResident id per step (1002961-1002963), scenes 2,3,5,6,8,9 shared by three talk steps.
65976: QuestBattle 56 (t291, entry actor 1008150, scene 11 shared by 4 steps), 12 content scenes unassigned, EObj role OPEN.
65977: three eobj + event enemy pairs (t153), QuestBattle 17 (t235, boss base 301, entry scene 26 inferred), shared scenes.
66615: QuestBattle 75 (t319, scene 2 order-dp), prerequisite 66049 青葉的思考 (outside the chain), receiver in t153 vs issuer t133.
Emote / wait-at-location: none of the 8 quests needs an emote or a wait-at-location step (MEASURED from step types).

## Not run / questions only a live session can answer
Not run: .NET (nothing in this lane is C#), the client, any server; no live evidence exists for any of these quests (liveVerified null in coverage-arr-e25d.json).
Live questions: (a) does interacting with 土之濁 / 水之濁 / 風之濁 spawn the Level-row enemy on the server side or does the client; what do questUInt8A 8 and 18 mean; (b) which scene the client plays for each interact/talk (65584 scenes 2/3, 65629 shared scenes); (c) what credits a 療傷 cast on NPC 1003001 (action-use event or the UI8AL counter threshold seen in isAcceptEvent); (d) QuestBattle entry prompts and win/lose of QB 54/16/56/17/75; (e) the 65977 per-step Level row binding in the client.
