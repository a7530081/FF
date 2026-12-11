# Client quest scene scripts (WP02)

Status 2026-12-05: decoded and exported; engineering check only. Nothing here has been played in the client yet.

The installed game ships one Lua 5.1 bytecode script per quest under `game_script/quest/<nnn>/<nativeId>.luab` (header `1B 4C 75 61 51`, little-endian, 4-byte int and size_t, 8-byte double, stripped of local names but with line info). They are **client** scene scripts: they stage what the player sees and answers (dialogue order, yes/no, camera, NPC walk-in/out, fades, BGM, cutscene calls, tutorial pop-ups). They do **not** carry the server step logic (which sequence follows which, spawn triggers, failure, rewards). Earlier text calling them server-side (main-scenario.md section 4) was wrong; gap-ledger Q01 is the row that flagged the contradiction.

## Tools and outputs

| Path | Role |
|---|---|
| `tools/story/luab_decode.py` | Own Lua 5.1 reader (header, prototypes, constants, instructions, nested protos, line info) and a static analyser: symbolic register tracking, structured if/else/while/for, short-circuit conditions, call listing with resolved arguments. Pure Python standard library; it never executes bytecode. No third-party decompiler is used, so there is no upstream licence to carry. |
| `tools/story/build_quest_scenes.py` | Meaning layer: joins text keys to the TC text sheets, defines to the quest's own script params, names, and writes the scene files and vocabulary. |
| `tools/story/check_luab_decode.py` | Proof run over every named `game_script/**/*.luab` (6,464 scripts); writes `evidence/story/quest-scenes-check.json`. |
| `data/story/scenes/<questId>.json` | 1,035 main-scenario quests (every id in `data/story/msq/quests`). Local, about 82 MB; derived text, regenerate with the build tool. |
| `data/story/scenes/system/<dir>_<name>.json` | 38 scripts: opening (4), warp (17), transport (9), system (6), story (1) and the shared quest base `game_script/quest/quest.luab` (the hooks every quest script falls back on). |
| `data/story/scenes/scene-hints.json`, `custom/`, `data/story/opening/` | Round 2: scene hints per quest, custom-talk exports, opening-flow data. `tools/story/build_custom_talk.py`, `build_opening_flow.py`, `survey_cutb.py` build them (`evidence/story/cutb-survey.json` for the survey). |
| `data/story/scenes/vocabulary.json`, `index.json` | Method vocabulary with counts and readings; manifest. |
| `evidence/story/quest-scenes-build.json`, `quest-scenes-check.json` | Build and proof numbers. |

Rebuild: `python tools/story/build_quest_scenes.py` (17 s), proof: `python tools/story/check_luab_decode.py` (about 55 s). Inputs read-only: `D:/Download/nj4h96/index/assets.sqlite` (kind `luac`, `raw` column), `tables/Quest.json` (the 50 ScriptInstruction/ScriptArg pairs), `tables/quest/<nnn>/<NativeId>.json` (TC text), `tables/<dir>/<Name>.json` for non-quest scripts, ENpcResident, EObjName, Cutscene, QuestSystemDefine.

## Script shape

Each script has a main chunk that runs two closures. The first registers the scene handlers on a global table named after the quest (`ManWil001.OnScene00000 = function ...`); the second registers hooks. Handlers take `(quest, player, target)` as parameters 0, 1, 2 (`quest` carries every define as a field, e.g. `quest.ACTOR1`, and the call methods `quest:Wait`, `quest:FadeIn`; `target` is the actor the scene is staged around, `player` the player). Hooks seen: `OnInitialize`, `IsAcceptEvent`, `IsAnnounce`, `GetTodoArgs`, `IsTodoChecked`, `GetGimmickState`, `GetBalloonTalkArgs`, `GetConditionId`, `GetEventItems`, `GetNpcTradeItems`. Function names come from the `SETTABLE <global> "<name>" <closure>` pattern in the main chunk.

Constants such as `ACTOR1`, `EOBJECT0`, `CUT_EVENT`, `HOWTO_TODO`, `SEQ_FINISH`, `TEXT_<ID>_<KEY>` are **not** in the script. They are read as fields of the quest object and resolve against (1) the quest's own ScriptInstruction/ScriptArg pairs in `Quest.json` (the same list as `questParams` in `data/story/msq/quests/<id>.json`), (2) QuestSystemDefine (74 rows: `SEQ_OFFER`, `SEQ_1`..`SEQ_23`, `SEQ_FINISH` = 255, `TODO_n`, a few LOG_MSG ids), (3) the text sheet for `TEXT_*`. Everything else (`SPEAK_NORMAL_MIDDLE`, `ACTION_TIMELINE_EVENT_*`, `ARRANGE_TYPE_*`, `MOVE_WALK`, `FADE_DEFAULT`, `VISIBLE_HIDE`, `BGM_MUSIC_*`) is an engine constant defined by the client's script runtime; its name is kept and its value is not available locally.

## Decoded format

`data/story/scenes/<questId>.json`: `questId`, `nativeId`, `name`, `source` (game path, raw path, text sheet), `defines` (every define with value, ENpc/EObj name or cutscene path when the data gives one), `scenes` (ordered by number; one per `OnSceneNNNNN`), `hooks`, `helperFunctions` (count of unnamed nested closures; their calls are not exported).

A scene step: `i` (order), `kind` (see vocabulary), `method` (the raw call name, always kept), `actor` (`quest`, `player`, `target`, a define with its resolved name, or `$<n>` for the handle returned by the call with id n, usually `CreateCharacter`), `args` (literals, `{define}`, `{param}`, `{result}`, `{expr}`, `{unresolved}`), `condition` (the enclosing conditions as a text expression such as `ret#3` = the result of call id 3, or `not (...)`; absent at top level), `id` (when the result is used later). Dialogue steps add `textKey`, `text` (TC sheet text verbatim, including placeholders such as `<29>` for the player name), `speakerKey` (the token in the key, e.g. `WYMOND`), `speaker` (a TC display name only when the receiver is a define such as ACTOR0 whose ENpcResident name is known, otherwise inferred from another line of the same token and marked `speakerBasis`, otherwise absent), `textKeys`/`texts` for choice prompts (question first, answers after). Anything unmapped keeps `raw`.

Branches are recorded, not flattened away: each step carries the conjunction of its enclosing conditions, and the else side is `not (cond)`. A quest offer, for example, is `QuestOffer` (id 3) followed by returns conditioned on `ret#3` and `not (ret#3)`. Conditions that combine several tests are decompiled from the short-circuit jumps (1,132 of 479,040 conditionals were multi-test chains).

## Vocabulary

Counts are calls inside scene handlers of the 1,035 main-scenario scripts (373,692 calls, 192 distinct method names; 48 names with 824 calls are still unmapped, mostly `unpack`/`getNpcTradeItemInfo` trade helpers, `PLANDEF_*` plan callbacks and Lua library calls). Basis **V** = the argument meaning is proven by a data join in this run (text key resolves to a TC row, `CUT_*` to a Cutscene row, `HOWTO_*` to the quest's unlock params). **I** = the reading is inferred from the method and argument names and from call order; no engine source exists locally, so durations (for example the unit of `Wait`) and exact camera maths are unknown. The full table is in `data/story/scenes/vocabulary.json`.

| # | Method | Calls | Kind | Basis | Reading | Example |
|---|---|---|---|---|---|---|
| 1 | `Wait` | 56254 | wait | I | pause the scene; one numeric argument (unit not proven; values 10/30/60/120 read as 1/3 s ... in frames of 30 Hz) | 65575 OnScene00001 |
| 2 | `PlayActionTimeline` | 49236 | animation | I | play an action timeline (ACTION_TIMELINE_* define) on the receiver | 65564 OnScene00000 |
| 3 | `Talk` | 44286 | talk | V | NPC line (receiver speaks); args: listener, quest, text key, last-page flag, nil x3, SPEAK_* style | 65564 OnScene00000 |
| 4 | `LookAt` | 43593 | turn | I | face a target (args: actor) or an angle/time pair; no args = release | 65575 OnScene00001 |
| 5 | `TurnTo` | 25225 | turn | I | turn to face an actor; args: actor, wait flag | 65564 OnScene00000 |
| 6 | `WaitForTurn` | 23474 | wait | I | wait until the turn finishes | 65564 OnScene00000 |
| 7 | `PlayTargetRelationCamera` | 9970 | camera | I | camera relative to a target; 8 numeric parameters | 65644 OnScene00001 |
| 8 | `Position` | 9768 | position | I | place the receiver relative to an actor (ARRANGE_TYPE_*, distance) or to a marker | 65575 OnScene00001 |
| 9 | `Direction` | 9151 | turn | I | set facing to an actor or a rotation value | 65588 OnScene00001 |
| 10 | `CancelActionTimeline` | 7132 | animation | I | stop one action timeline | 65588 OnScene00001 |
| 11 | `WaitForActionTimeline` | 6697 | wait | I | wait for an action timeline to end | 65589 OnScene00002 |
| 12 | `Visible` | 6599 | visibility | I | show/hide the receiver (VISIBLE_SHOW / VISIBLE_HIDE) | 65589 OnScene00002 |
| 13 | `WalkOut` | 4562 | walk_out | I | NPC walks out of the scene; args: angle, distance, MOVE_* | 65589 OnScene00004 |
| 14 | `BindCharacter` | 3943 | bind | I | bind a scene actor slot (BIND_ACTOR_n) | 65589 OnScene00004 |
| 15 | `UpdownDolly` | 3579 | camera | I | vertical dolly | 65575 OnScene00001 |
| 16 | `WaitForFade` | 3520 | wait | I | wait until the fade ends | 65575 OnScene00001 |
| 17 | `AutoShake` | 3501 | camera | I | automatic camera shake on/off | 65665 OnScene00001 |
| 18 | `CancelActionTimelineAll` | 3262 | animation | I | stop all action timelines | 66391 OnScene00027 |
| 19 | `Idle` | 3030 | animation | I | set the idle timeline | 65575 OnScene00001 |
| 20 | `CreateCharacter` | 2896 | spawn | I | create a scene-only character (LOC_ACTOR_*), result is the actor handle used later as receiver | 65589 OnScene00002 |
| 21 | `Zoom` | 2780 | camera | I | camera zoom | 65575 OnScene00001 |
| 22 | `ChangeBGMVolume` | 2704 | bgm | I | change BGM volume (0..1, optional time) | 65588 OnScene00001 |
| 23 | `PlayCamera` | 2498 | camera | I | run a numbered camera preset (id, target) | 65588 OnScene00001 |
| 24 | `Transparency` | 2393 | visibility | I | fade the receiver in/out (TRANS_TYPE_*, time) | 65589 OnScene00004 |
| 25 | `PlayBGM` | 2223 | bgm | I | start event BGM (BGM_MUSIC_* define) | 65589 OnScene00002 |
| 26 | `FadeOut` | 2185 | fade | I | fade the screen out (FADE_*, FADE_LAYER_*) | 65575 OnScene00001 |
| 27 | `WaitForTransparency` | 2047 | wait | I | wait for the transparency fade | 65589 OnScene00004 |
| 28 | `UpdownPan` | 2037 | camera | I | vertical pan | 65588 OnScene00001 |
| 29 | `FadeIn` | 1777 | fade | I | fade the screen in (FADE_*) | 65575 OnScene00001 |
| 30 | `DisableSceneSkip` | 1742 | skip_control | I | forbid skipping the scene | 65621 OnScene00001 |
| 31 | `WaitForMove` | 1675 | wait | I | wait until the walk/move ends | 65589 OnScene00002 |
| 32 | `Orbit` | 1519 | camera | I | orbit around the target | 65907 OnScene00013 |
| 33 | `SystemTalk` | 1507 | system_talk | V | system narration line; args: text key, last-page flag | 65575 OnScene00002 |
| 34 | `SideDolly` | 1500 | camera | I | side dolly | 65589 OnScene00012 |
| 35 | `PlayCutScene` | 1428 | cutscene | V | play a CUTB cutscene; arg: CUT_* define joined to the Cutscene sheet row | 65575 OnScene00004 |
| 36 | `EnableSceneSkip` | 1314 | skip_control | I | allow skipping the scene | 65621 OnScene00001 |
| 37 | `Skip` | 1241 | skip_control | I | skip checkpoint (SKIP_*) | 65588 OnScene00001 |
| 38 | `WalkIn` | 1174 | walk_in | I | NPC walks into the scene; args: angle, distance, MOVE_* | 65589 OnScene00002 |
| 39 | `QuestOffer` | 1035 | quest_offer | I | show the accept prompt; result true = accepted | 65564 OnScene00000 |
| 40 | `QuestAccepted` | 1035 | quest_accepted | I | mark the quest accepted | 65564 OnScene00000 |
| 41 | `QuestReward` | 1035 | quest_reward | I | show the reward prompt; result true = taken | 65564 OnScene00001 |
| 42 | `QuestCompleted` | 1035 | quest_completed | I | mark the quest completed | 65564 OnScene00001 |
| 43 | `BeginCutScene` | 1009 | cutscene_begin | I | begin a cutscene block | 65575 OnScene00004 |
| 44 | `EndCutScene` | 1009 | cutscene_end | I | end the cutscene block | 65575 OnScene00004 |
| 45 | `SidePan` | 987 | camera | I | horizontal pan | 65575 OnScene00001 |
| 46 | `PathWalkOut` | 843 | walk_out | I | path-following walk out | 65879 OnScene00040 |
| 47 | `CancelEventScene` | 779 | scene_end | I | end the event scene | 65590 OnScene00007 |
| 48 | `PlayTwoShotCamera` | 707 | camera | I | two-shot camera (TWOSHOT_TYPE_*, actor A, actor B, flag) | 65575 OnScene00001 |
| 49 | `Menu` | 647 | menu | V | multiple-choice menu; args: question key, answer keys; result is the index | 66001 OnScene00002 |
| 50 | `YesNo` | 579 | yes_no | V | yes/no prompt; args: text key, optional answer arguments; result is the choice | 65590 OnScene00007 |
| 51 | `PlaySE` | 551 | sound | I | play a sound effect (SE_* define) | 65901 OnScene00010 |
| 52 | `PlayBGMWithVolume` | 511 | bgm | I | start event BGM with volume type (BGMVOLUME_TYPE_*) | 70396 OnScene00003 |
| 53 | `LogMessage` | 510 | log_message | I | chat-log message; args: LOG_MSG_* define (some in QuestSystemDefine), slot; no LogMessage text join done | 65589 OnScene00010 |
| 54 | `WaitForPan` | 360 | wait | I | wait for camera pan | 65605 OnScene00022 |
| 55 | `NpcTrade` | 308 | trade | I | NPC item hand-in window (NPC_TRADE_INVENTORY_MODE_*) | 65610 OnScene00021 |
| 56 | `unpack` | 298 | other | I | unmapped | 65610 OnScene00021 |
| 57 | `SetNpcTradeItem` | 286 | trade | I | set a hand-in item | 65610 OnScene00021 |
| 58 | `InvisibleStandCharacter` | 282 | visibility | I | hide a stand-in character (INVIS_ACTORn) | 65621 OnScene00001 |
| 59 | `WaitForPathMove` | 249 | wait | I | wait for a path move of a result actor | 66156 OnScene00016 |
| 60 | `FootStep` | 226 | animation | I | FOOTSTEP_ON/OFF switch | 66319 OnScene00001 |

## Coverage (check run 2026-12-05)

| Measure | Result |
|---|---|
| Named scripts parsed | 6,464 of 6,464 (quest 5,416 distinct native ids plus the shared quest.luab, custom 955, leve 22, warp 17, raid 12, content 9, shop 10, transport 9, system 6, opening 4, guild_order 2, story 1); 0 failures |
| Instructions visited by the structured walk | 10,065,263 of 10,065,263 (100%); unknown opcodes 0 |
| Calls decoded | 1,831,719, equal to the number of CALL and TAILCALL instructions (1:1) |
| Call arguments resolved statically | 3,314,345 of 3,323,590 (99.72%): literals 1,659,403; engine constants 596,685; script parameters 630,293; text keys 201,493; defines with a data value 59,543; call results 147,330; expressions 19,598; unresolved 9,245 (loop variables of the NPC-trade loops, a few values from branches that are not simple selections) |
| Text keys resolved to a TC sheet row | 201,477 of 201,493 (99.992%). The 16 misses are keys the script references but the sheet does not hold (for example `TALK_SCENE00001_000` in ManFst000_00083, `POP_MESSAGE` in SubSea120_00417); listed in the check evidence |
| Main-scenario scenes | 1,035 of 1,035 chain quests have a script (the ledger's 1,034 missed LucKma101_03279, whose index row lists a guessed cut_scene path first); 47,281 of 47,281 dialogue keys carry text; 403,725 scene steps |
| Token scan agreement (quest scripts) | YesNoQuestBattle 273 and QUESTBATTLE0 273 and ENEMY0 1,254 equal the ledger; PlayCutScene 1,326 (+21 in other directories = ledger 1,347); YesNo 634 (ledger 633, one of the four rows the ledger missed); PlayCamera 2,469 (ledger 2,467). Decoded call counts: YesNo 1,609 calls, YesNoQuestBattle 287 |
| Opening, warp, transport, system, story, shared quest base | 38 of 38 decoded to `data/story/scenes/system/`; 205 of 207 dialogue keys carry text (the two misses are in transport/aetherytebestwaysburrow and transport/aetheryteishgard) |

Reference comparison (first 20 Ul'dah quests against the reference-derived `uldah-opening-steps.json`): cutscene calls equal the reference cutscene count in 20 of 20. Distinct decoded dialogue keys equal the reference `dialogueLines` in 12 of 20 and differ by 1 to 3 in six more (66104, 66105, 66106, 66086, 69388, 69389; the reference is hand-counted, so the small gaps are not explained); the two large differences are explained by the inverse check below: 66130 reference 46 versus decoded 10 (the registration scene is inside the CUTB cutscene, whose lines are not in any script) and 65856 reference 108 versus 61 (the missing lines are duty-side text, inferred from the key names).

Further checks added after review:

- **Inverse text check** (sheet rows no decoded call references, over all 5,416 quest scripts): 218,442 non-journal sheet rows, 35,531 (16.3%) in 2,225 scripts are referenced by no call. They are lines used elsewhere, mainly cutscene and duty text. For 66130 the 41 unreferenced rows are Momodi 32, Shabbyman 2, Bill-collector 2 and five `TALK_SCENE0000n_000` placeholder rows: these are the registration cutscene's lines (CUT_EVENT), whose text sits in the quest sheet while their order is in the CUTB. For 65856 the 60 unreferenced rows are Thancred 30, Wystan 6, Brass sentry 6, masked magus 3+3 and `INSTANCE_BATTLE_YESNO_*`: duty-side text (inferred from the key names; not played).
- **Branch-selected text**: when a value is chosen by a branch (for example which text key a handler speaks depending on the event range), the argument is exported as `{"select": {"if", "then", "else"}}` and every text key inside is collected into `textKeys`. Example: opening/openinguldah OnScene00010 selects among three keys by range.
- **Speaker coverage** (round 2, rule below): `speakerKey` (the sheet token) is present on every dialogue step. A TC display `speaker` is present on 10,149 of 44,374 talk steps (22.9%) by R1-R3 (62 / 563 / 9,524); 34,225 stay null with the token kept (`no data join`); 0 ambiguous. Round 3 adds the `global-consistent` pass (+20,138, 30,287 = 68.3% in total).
- **Structure flags**: the walk visits every instruction, but a few control-flow shapes are only partly structured. Scenes carrying a residual forward `jmp` step: 152 of 25,407; a repeat-until style backward conditional (`until_jump_back`): 13; an `if` whose body ends in a backward jump, exported as a `while` step: 18. Each such scene has `structureFlags`, and `data/story/scenes/index.json` lists per-quest counts, so a client can refuse or hand-check them.

## Speaker names (round 2)

The text key carries only a romanised sheet token (`WYMOND`, `MOMODI`, `A1`, `SYSTEM`); no local table maps tokens to TC names, so a name is attached only when a data join exists. A token is normalised by stripping a leading `<n>_` and trailing `_<n>`, and is resolved per quest by these rules, in this order:

- **R1** the dialogue receiver is an `ACTORn` define, or a handle created by `CreateCharacter(ACTORn, ...)`: the ENpcResident name of that define (the quest's ENpc id list). 62 steps.
- **R2** the scene contains `QuestOffer` and its `target`-receiver lines carry exactly one speaker token: that token is the quest issuer (ENpcResident name of the issuer in `data/story/msq/quests`). 563 steps.
- **R3** the scene contains `QuestReward` and its `target`-receiver lines carry exactly one token: the quest's final target NPC. 9,524 steps.
- If one token gets two different names from these rules, it is marked ambiguous and stays null. Measured: 0 ambiguous. Tokens such as `SYSTEM`, numbered extras (`A1`), and any token not matched stay null with the token kept; they are never guessed from order or elimination (those rules were tried against the hand comparison and rejected as unvalidated).

Each step gets `speakerBasis` (the rule), and each quest file carries a `speakers` map (token to name, basis, candidates). The scene order inside a quest does not change. Measured result: 10,149 of 44,374 talk steps have a TC display name; 34,225 (77.1%) do not. The next gain needs a token-to-ENpc table, for example from the CUTB actor sections (see the survey below) or the server's scene-to-actor dispatch.

## Scene hints for the server (round 2)

`data/story/scenes/scene-hints.json` (about 6.4 MB, local): per main-scenario quest, per scene: step count, kinds (offer, accepted, reward, completed, cutscene, yes/no, battle prompt, and others), speaker tokens, `ret#` return values, and structure flags; plus per quest the sequence-to-listener table from `data/story/msq` (`sequences[].listeners` with actor, role, ToDo index) and the hook facts (`IsAcceptEvent` sequence/actor pairs). It is evidence per scene, not a sequence table: the server still owns the scene call. Structural patterns measured over the 1,035 quests:

| Pattern | Quests |
|---|---|
| `QuestOffer` only in `OnScene00000` | 1,035 |
| exactly one `QuestReward` scene | 1,035 |
| `QuestReward` and `QuestCompleted` in the same scene | 1,018 |
| scenes 2..R-1 contiguous between the accept scene and the reward scene (empty scenes included) | 1,021 |
| `IsAcceptEvent` hook gives (sequence, actor) pairs | 953 |
| `QuestAccepted` only in `OnScene00001` | 932 |
| full frame: offer 0, accepted 1, one reward scene | 932 |
| the reward scene is the last non-empty scene | 268 |
| `QuestAccepted` in another single scene | 103 |
| has a `PlayCutScene` scene | 625 |
| has a yes/no or menu scene | 423 |
| has a quest-battle prompt scene | 85 |

So a rule-built table is defensible for the 932-quest full frame (scene 0 offers, scene 1 accepts, scenes 2..R-1 follow the sequences in order, R rewards); the remaining 103 accepted-elsewhere quests and the non-contiguous ones need per-quest hints. Unproven: whether scene N belongs to sequence N-1; the hooks only prove which actor accepts at which sequence.

## Custom-talk scripts (round 2)

`tools/story/build_custom_talk.py` writes `data/story/scenes/custom/<label>.json` (956 files, about 41 MB, local) and `custom/index.json`. A script is the same bytecode shape; its hooks and scenes are exported like quest scenes, joined to the `CustomTalk` sheet row (id, label, 30 define names and values; quest and ENpc defines carry TC names) and to the ENpcs that carry it in `data/territories/npcs/*.json` (territories w1t1, w1t2, w1f1, w1f2 = 130, 131, 140, 141). Numbers: 956 scripts (955 named plus the shared base), 907 with a sheet row, 149 reachable from the four territories, 205 NPC bindings; 14,969 text keys of which 14,898 resolve. Not found for the other 49 scripts: no row, so no define names (they keep numeric params).

## Opening and character creation (round 2)

See `docs/opening-flow.md` and `data/story/opening/*.json`.

## Cutscene bodies: CUTB survey (round 2, no parser)

`tools/story/survey_cutb.py` reads the directory and strings of the CUTB files of the PlayCutScene calls in the first 60 chain quests of the Ul'dah route (`chain.json` `routes.uldah[:60]`) and writes `evidence/story/cutb-survey.json`. The calls come from the decoded scenes (`CUT_*`, `NCUT*` defines resolved to Cutscene sheet rows, then to the CUTB game path `cut/<path>.cutb`).

- **Coverage:** 16 of 60 quests have cutscenes, 58 PlayCutScene calls, 49 distinct CUTB files (all found in the local index), 7,457,449 bytes in total; size min 3,273, median 127,193, max 448,221 bytes.
- **Container:** a 12-byte header (`CUTB`, a 2-byte tag, version 3, size) then a 16-byte directory of `CTRL`, `CTIS`, `CTDS`, `CTAL`, `CTCB`, `CTPA` and many `CTTL` (one per timeline) sections with offset and size; every one of the 49 files has all seven section kinds. Section bodies were not decoded.
- **What strings show:** per file the referenced level (`ffxiv/<area>/.../level/...`), the quest text sheet (`quest/<nnn>/<NativeId>`), asset lists (bg models, effects, `chara/.../*.pap` animation clips, textures: preload lists), `Camera_*` names, animation tags (`cbfm_*` body, `cbem_*` emote, `cfxf_*` face, `cbfa_*`), timeline tags (`TMLB`, `TMDH`, `TMAL`, `TMAC`, `TMTR`, `TMFC` present in all 49), a sound file `cut/ffxiv/sound/<area>/<cut>/SE_NC_<cut>.scd` in 31 of 49 files (one whole-scene sound file, not per-line voice ids), and the dialogue text keys.
- **Dialogue keys are identifiable.** 45 of 49 files contain `TEXT_<QUEST>_<TOKEN>_000_<n>` strings in plain ASCII, one run per camera cut or line group (the first Ul'dah quest's cutscene `manwil00110`: 36 keys, all keys MOMODI/SHABBYMAN/BILLCOLLECTOR of the sheet, in play order). 919 keys in total. The 16.3% rows no script references are exactly this text: in these 60 quests, 1,299 non-journal sheet rows are referenced by no decoded call (journal means keys with `_SEQ_`, `_TODO_`, `TALK_SCENE<n>` removed) and 832 of them (64%) occur in a CUTB of the same quest; for 66130, 36 of 36. The rest (467, e.g. instance or battle talk of 66086, 66087, 66196, 65879, or keys with a different shape such as `..._000010_LILILA`) are in cutscenes or events not reached by a decoded `PlayCutScene` define; unexplained. 123 keys in the CUTBs are not in that quest's own sheet (probably shared or neighbouring quest sheets, for example the three 6622x variants share 72349-byte cutscenes): not traced.
- **Implication for a cutscene player.** The text and order of lines can be had from the keys in the file (a string-scan reader is enough for subtitles and order). Staging needs the timeline sections (`CTTL` with `TM*` tags: actor, camera, animation, face, trigger lists), which have not been decoded; the voice is one SE per cutscene file. A player that shows ordered lines over a fixed camera and the zone bgm is cheap and uses data already identified; the real staging (camera, actors, pap clips, sound) needs the section parser (about the size of the Lua decoder) and the animation/effect side from the model pipeline.
- **Not verified:** which key belongs to which speaker/actor inside a timeline (the token in the key is the only link), the unit of the timeline time, and anything about playback.

## Round 3: cutscene subtitle export, global speakers, CUTB sections

Run order: `build_quest_scenes.py`, then `tools/story/build_cutscenes.py` (an idempotent post-pass that rewrites the scene files in place; evidence `evidence/story/cutscene-export.json`).

### Cutscene subtitle export (`data/story/cutscenes/<cutsceneId>.json`, 42 MB, local, gitignored; `index.json`)
- Sources: every PlayCutScene in the 1,035 quest scene files and the 4 `system/opening_*` scripts (1,452 steps). A first argument is resolved through the quest define (`CUT_*`), the Opening sheet (`NCUT_*` of the three opening cities), or, for 16 steps whose define is only a name, the Cutscene sheet row whose path stem equals the stem inside the name (for example `p0.Ncut_heavna20110`; unique matches only, recorded as "name-embedded path stem"). 33 steps stay unresolved (values missing: `QIC_CUTSCENE_*`, `PLANDEF_*`, some `LOC_NCUT_*`, `NCUT_EVENT_KINGM*`, one `CUT_SCENE_*` set of 70481). 1,363 distinct cutscenes exported; 2 ids have no CUTB in the index (1697 `ex2/stmbdd/stmbdd10330`, 1271 `ex1/heavne/heavne11040`); 51 exported files have no dialogue keys.
- File content: cutb path, bytes, raw path, quests that play it, system scripts that play it, defines, level path, quest-sheet reference string, SE file, ordered `lines` {key, token, text, section, speaker + basis when known, inPlayingQuestSheet}, `unresolvedKeys`, `chunks` (per CTTL entry: cameras, animation tags, key count), `preload` {models, pap, vfx lists exactly as found, other counts by extension}, `duplicateKeys`.
- Totals: 29,998 lines; text joined for 29,989; 7 unresolved (key missing from its own sheet, for example `TEXT_MANFST009_00449_700750_GAIUS`); 1,145 files carry a sound file; 41 files repeat a key (113 repeats; all kept).
- Where the text lives: the key prefix (`TEXT_<SHEET>_<n>_...`) names the sheet. 5,606 lines are in quest sheets (4,956 in the sheet of a quest that plays the cutscene, 650 in another quest's sheet) and 24,210 lines are in the `cut_scene` text sheets (`VoiceMan_*`, MSQ cutscenes with no quest sheet). The "123 untraced keys" of the first-60 survey are this class: counted per playing quest they were 125 key occurrences, 118 belong to a neighbouring quest's sheet (for example `TEXT_MANFST005_00445_*` HYDAELYN lines inside cutscene 56 played by 66086) and now resolve by prefix; 7 are the missing-key rows above.
- **Order (round 4): use `playOrder`/`playFrame`.** These come from the CTCB play graph and the timeline frames; see "CUTB timeline". Byte order differs for 18,245 lines. Round 3 text kept for the record follows.
- **Order confidence (round 3).** The order is the byte order of the strings in the file. Lines are grouped per CTTL entry (one entry per camera cut or line group), and each line carries that entry's index. Single string table order is certain; whether playback follows file order, and whether CTTL entries ever run in parallel, is unknown (timeline order is not decoded). For a subtitle player the file order is the best available; it was not compared against played footage.
- Scene export marking: each PlayCutScene step now has `cutsceneIds`, `cutsceneFiles` (relative paths) and `cutsceneLines` (line counts, null when no file). 1,419 of 1,452 steps are marked with at least one id (a few select between ids).

### Global token table (speakers, `global-consistent`)
- Source: the R1-R3 names of all 1,035 quests. 282 tokens resolve somewhere; 279 resolve to one name in every quest where they resolve; 3 conflict and are left null everywhere: RAUBAHN (勞班 in 10 quests, 塔塔露 in 1), RYNE (敏菲利亞 4, 琳 4), ALMET (奧梅 4, 持弓的守護者 1). The conflicts also show that R3 (final target NPC) is sometimes the wrong person for a token, so a token resolved in a single quest could be wrong.
- Rule applied: a consistent token resolved in at least 2 quests is applied to the quests where it did not resolve, with `speakerBasis` "global-consistent (n quests)". 131 tokens qualify. The 148 consistent single-quest tokens are not applied (2,924 more steps would be covered; list in the evidence).
- Result: talk steps with a TC display name 10,149 -> 30,287 of 44,374 (22.9% -> 68.3%); +20,138 by `global-consistent`; the 3 conflicting tokens and everything unresolved stay null.
- Top 30 unresolved tokens by line count (lines/quests; `*` = conflicting): RYNE 459/75*, CHAINUZZ 225/18, RAUBAHN 210/36*, METEION 175/10, GEODE 142/9, GROWINGWAY 139/9, MOREN 115/7, ARENVALD 113/21, MAXIMA 111/15, ICEHEART 109/18, RUNAR 109/12, PAPALYMO 105/25, WATCHEROFMOON 104/9, FOURCHENAULT 104/9, BEQLUGG 96/14, MAGNUS 90/11, DULIACHAI 84/18, SYSTEM 82/5, THAFFE 75/12, ALIANNE 74/14, WISCAR 71/11, WUKEVU 71/7, SERPENTOFFICER 70/23, VARSHAHNBIG 66/9, ISSE 61/11, BIGGS 60/18, EDMONT 60/14, JERYK 60/10, FONJEANTAINE 60/6, HUNMURRUK 59/6 (3,359 lines). Most are late-game names that no quest resolved by R1-R3; the per-quest candidate names are in the evidence file with a sample line for a human to settle.
- Cutscene lines: 17,630 of 29,998 carry a speaker (quest R1-R3 name when the playing quests agree, else the global table); the `cut_scene` sheet lines have no quest, so only the global table applies.
- Not done: the actor models in the preload lists were not used to name speakers (no model-to-NPC join was verified).

### CUTB section survey for a parser (`tools/story/survey_cutb_sections.py`, `evidence/story/cutb-sections.json`)
Three smallest cutscenes of the survey: manfst20006 (3,273 bytes, 9 directory entries), manwil00745 (38,937; 17), manwil20030 (44,413; 20); directory, the 100-byte block after it and one block in hex are in the evidence.
- Header: `CUTB`, u32 file size (equals the file length in all checked files), u32 directory entry count; then 16-byte entries `tag, u32 16, u32 offset, u32 size`. Tags: CTRL (resource path table, the bulk of the file), CTIS, CTDS, CTAL, CTPA, CTCB (3 to 17 bytes, last in the file), and one CTTL per timeline chunk (6 to 26 per file).
- **Superseded (round 4, see "CUTB timeline"):** the rule below holds only for directory entry 6. The correct rule is absolute start = (12 + 16·i + 8) + offset, and the TMLB size then equals the directory size in 17,140 of 17,140 timelines. The "100-byte block" is the CTRL header. CTCB's size field is a node count.
- Offsets (round 3 reading): absolute start = offset + 116, i.e. a fixed 100-byte block follows the directory (it starts `00000000 18000000 0b000000`, then a list of `ff`-tagged increasing offsets, not decoded). Sections are 16-aligned. The size field exceeds the span to the next offset by 2 to 17 bytes, so sections must be bounded by the next offset, not by size. These offsets were checked on the three files above and the TMLB position of one 26-entry file; not proven for all.
- CTTL content: a nested chunk list. Example (manfst20006, 194 bytes): `TMLB` (size, child count 7), `TMDH` (16), `TMAL` (16: action byte length, count), `TMAC` (28, one per action; index, an `ff`-tagged object id, length), `TMTR` (24, one per track), then payload records tagged `C` plus three digits (`C071` 32 bytes) and a u16 index list. Other CTTL entries start with a 16- or 32-byte table header and hold resource-name strings (cameras, `cb*/cf*` clip names, `TEXT_` keys) before their TM chunks.
- Fixed record sizes make parsing cheap: over the 49 survey cutscenes a tag+size scan found 60 distinct tags and every common tag has one size (TMTR 24 x12,551; TMAC 28 x5,398; TMFC 32 x2,006; TMDH and TMAL 16 x1,064; C018 56; C010 40; C039 48; C114 40; C004 104; C048 64; C019 24; C090 32; C040 36 with one exception; TMLB varies). Only two tags show a second size.
- Judgement: a container and chunk-tree reader (directory, TM chunks, `C###` record headers) is a small job, comparable to the Lua reader's header and constant parts. The meaning of each of the 60 record types (camera keys, actor moves, animation, face, sound, fade) is unknown and is the real cost; it can be learned type by type against the strings in the same section (camera names, clip names). No parser written.

## CUTB timeline (round 4, 2026-12-05, `tools/story/cutb_parse.py`)

Run after `build_cutscenes.py` with `py -B tools/story/cutb_parse.py`. It needs the standard library only and takes about 25 s for all files. It reads the 1,363 CUTB files that the subtitle export names. Each file is copied once into `work/cutb/<id>.cutb` (607 MB, local) from the read-only pack. Outputs:
- `data/story/cutscenes/<id>.timeline.json` (local, git-ignored) holds the section directory, the actor table, the play graph, the timelines with start frames, the ordered `lines`, the `cameras` and every record as an `event`. An event carries the local frame, absolute frame and seconds, the owner actor and track, the tag, a confidence label, and the decoded fields or the raw hex.
- `<id>.json` is patched in place, and the patch is idempotent. Each line gains `playOrder`, `playFrame`, `playSeconds`, `timeline`, `playPath` and `cutbSpeaker`. A line with no speaker gains `speaker` with basis `cutb owner actor -> ENpcResident`. Existing speakers are never overwritten. The array order stays the byte order.
- `evidence/story/cutb-timeline.json` holds coverage, the checks below and the pap join rows.
- `build_cutscenes.py` had a section-start bug: `section` was shifted by the old +116 rule. It now uses the corrected rule, and `section` equals the CTTL ordinal.

**Container (verified on all 1,363 files).**
- Directory entry i has its section at (12 + 16·i + 8) + offset.
- CTTL is a TMB timeline. It uses the same chunk family and offset rule as the action TMB parser in `tools/asset_formats/native_vfx.py`: id lists and strings are relative to entry + 8. The chunks are:
  - TMDH: the timeline length in frames is the short at +12.
  - TMAC: the actor id 0xff0000nn is at +16, and the track list is at +20/+24.
  - TMTR: the entry list is at +12/+16.
  - `C###` records: the id is at +8, the local frame at +10 and usually the duration at +12.
  - TMFC: a curve block.
- Every C record is reachable from exactly one TMAC → TMTR chain, except 1.3% that are unlinked.
- CTAL holds the actor records. CTIS holds the quest text-sheet reference. CTPA has one entry per CTTL, each a list of 12-byte items whose first word is that timeline's TMAC actor ids (consistent, not used). CTDS starts with `LM` followed by a list of level instance ids; it probably controls layout objects (guess, not used). CTRL is the resource preload table: u32 header size, u32 count, then {offset, flag} pairs.

**Play graph (CTCB, verified by order and timing).**
- CTCB holds n nodes of 24 bytes each: {name offset, kind, timeline ordinal, u16 0xffff, u16 in-degree, payload offset, edge count}. Kinds are 0 start, 1 end, 2 timeline and 3 join. The edge payload is {condition offset and count, successor offset and count}, with offsets relative to the edge.
- A condition is a list of 12-byte RPN-like tokens. 20 means always. 19 is a variable 0x100000nn, 17 a constant, and 13, 1 and 2 are operators (meanings are guesses).
- Several successors run in parallel. A join waits for its inputs.
- The schedule rule is that a successor starts at its predecessor's start plus the predecessor's TMDH length. Evidence:
  1. 1,239 of 1,372 joins receive inputs that end on the same frame.
  2. On the default branch, line order is monotone in text-sheet row order in 1,215 of 1,289 comparable cutscenes. Byte order is monotone in only 260.
- The default branch at a conditional node is the always edge, or the last edge if there is none. Lines reachable only through the other edges are scheduled with every branch taken and carry `playPath: branch`. 167 cutscenes have branches.
- In 188 the branch is a variable check. Momodi's `_32/_33` ("have we met before?") is the branch and `_31` is the default; the reading of the variable as a legacy-character flag is a guess.

**Frame rate: 30 frames per second (verified).**
- C010 with time control off has duration equal to end − start in 28,358 of 28,358 records. With time control on (52,148 records) the two differ in 35%, because the duration sets the playback speed.
- The Havok clip duration inside the preloaded `.pap` equals frameEnd/30 s for 38 of 40 sampled clips that start at 0 with an integer end. The controls frameEnd/60 and /24 match 4 and 2 times by coincidence (rows in the evidence file).
- The action TMB clock is the same (docs/skill-vfx-reference.md).

**Actors (CTAL, consistent; ENpc join verified).**
- Records are {type 15 or 3, id, name offset (empty in all files), position, rotation (radians), scale, a, kind, flags (0x10000 = layout bound), layout instance id, ENpc id, ...}.
- Kind 4 is an ENpc (16,382 records, ids 1000100-1054254, name from ENpcResident).
- Kind 2 is the player stand-in (ENpc 1001040, empty name).
- (a=1, kind 0) is the camera/director object. It owns 98% of C004 and C128, and most C071, C016 and C070.
- (0, 0) is the scene root, which owns all C114. (0, 8) is a bg model object. Kinds 10 and 9 and type 3 are unidentified.
- In 188: Momodi 0xff000019 = 1001353 莫莫蒂, SHABBYMAN 0xff000017 = 1004731 衣衫襤褸的男人, BILLCOLLECTOR 0xff000014 = 1004733 討債人一樣的男人, and the player is 0xff000018.

**Record table.** Field offsets are from the record start. Counts cover all 1,363 files.

| Tag | Size | Count | Meaning and fields | Confidence |
|---|---|---|---|---|
| C048 | 64 | 28,917 | Text line: key string at +44, +20 style, +24 variant, +28 flag bytes, +32 actor field (often ffffffff, not the speaker). **Speaker = owning TMAC actor** | verified: keys join the sheets; owner → ENpcResident name agrees with the existing token speakers in 17,228 of 17,385 lines (99.1%) |
| C098 | 36 | 383 | Choice prompt: question key at +20, option-key list at +24/+28 (offsets relative to the list) | consistent (Q/A keys) |
| C045 | 24 | 7 | Unowned text line, older format (prologue 154): key at +20, duration at +12 | consistent |
| C064 / C065 | 24 | 11,532 / 3,142 | Close or advance of the preceding line. It follows a C048 on the same track in 10,334 of 11,532 and 3,003 of 3,142 | guess |
| C002 | 28 | 1,789 | Lip-sync: `chara/action/speak/normal_{short,middle,long}` timeline at +24, duration at +12 | consistent |
| C010 | 40 | 80,506 | Body animation: clip at +32 (cbfm/cbem/cbfa, `b_*` for objects), time-control byte at +20, frame range floats at +24/+28 | verified (pap join and duration identity; VFXEditor C010 layout) |
| C040 | 36/64 | 22,727 | Base or idle loop clip at +20 (`cbnm_id0`, ...), blend at +24 | consistent |
| C090 | 32 | 47,603 | Facial expression clip `cfxf_*` at +20, blend at +24 | consistent |
| C039 | 48 | 83,216 | Look-at or turn: target actor at +24, angles at +32/+36 (±π/2, ±π), duration at +12 | guess |
| C018 | 56 | 94,953 | Placement: position at +20, rotation at +32 (radians), scale at +44 (always 1) | consistent |
| C019 | 24 | 44,800 | Visibility or presence flag bytes at +20 | guess |
| C049 | 52 | 15,316 | Effect `vfx/cut/.../*.avfx` at +24, bind actor at +28 | consistent |
| C063 | 32 | 8,379 | Sound: `.scd` at +20 (mostly the cutscene's `SE_NC_*`), sound index at +24 | verified (native_vfx C063 layout and .scd strings) |
| C070 | 40 | 4,561 | BGM: BGM sheet row at +28 (4,561 of 4,561 join a BGM path; `BGM_*_Null` = silence), +32 a fade value (ms?), +24 flags | verified row join; fade unit guessed |
| C004 | 104/144 | 78,434 | Camera cut: name at +24 (`Camera_2` ...), TMFC curve id at +20, near 0.1 at +28, far 1000 at +32, bind actor at +36, duration at +12 | consistent (curve values not decoded) |
| C016 | 32 | 5,776 | Screen fade on the camera track (duration, mode at +20, flags at +24). Cutscene 154 opens with a 60-frame C016 and ends with a 10-frame one | guess |
| C071 | 32 | 8,408 | Camera or post-effect parameter (u16 id, u16 value, float) | guess |
| C013 / C026 | 28 | 9,888 / 1,462 | Curve-driven property (TMFC id at +20) | guess |
| C114 | 40 | 60,972 | Sampled key list on the scene-root actors | guess |
| TMFC | 32 | 118,000 | Curve block: channel table of 16-byte entries {channel byte, type, sub, group, value offset, count}, then 8-byte values and 16-byte parameters | structure only |
| other 70 tags | – | 99,495 | Kept as `{tag, size, hex}` | undecoded |

**Coverage (run 2026-12-05).**
- Files and records: 1,363 files and 712,266 C records, all with an absolute frame.
- Records by confidence: verified 17.2%, consistent 36.7%, guess 32.2%, undecoded 14.0%.
- Total scheduled length: 5,466,631 frames, about 50.6 h.
- Lines in timelines: 30,237. Of these, 29,300 are C048, C045 or C098 lines, and the rest are choice options.
- Lines in the export: 29,998, of which 29,484 now have a play position. The other 514 are answer keys that no record references, 419 of them `A*_NONE_VOICE` variants. 18,245 lines in 1,052 cutscenes change position against byte order.
- Order check: 1,215 of 1,289 comparable cutscenes (one sheet, at least 2 default lines) are monotone in sheet rows. In 16 of the 74 others every inversion is between lines on the same frame. The rest are not explained: parallel timelines, sheet order or a wrong default branch.
- Speakers:
  - 10,374 lines gained one through the owner actor, 8,563 of them in `cut_scene` sheets.
  - Lines with a speaker went from 17,630 to 28,004 of 29,998.
  - Owner is the player: 259. Owner without a name: 1,066 (camera/director narration or unnamed ENpc). No owner: 400.
  - 157 lines disagree with the existing speaker. Most are display-name variants, for example 愛因扎爾 against 愛因扎爾・斯拉菲爾辛, or 敏菲利亞 against 行星的代言人. The existing value is kept and the cutb value is stored in `cutbSpeaker`.

**Validation cutscenes.**
- 188 manwil00110: 36 lines; 34 on the default path in exactly key order `_30, _31, _34 … _65`, plus the branch lines `_32/_33`. The 105 s cutscene has SE_NC sound indices 0 and 1. All speakers are as listed above, with 32 of 32 agreeing with the token speakers. The byte order was wrong in 35 of 36 positions (for example `_57, _60, _58, _59`).
- 154 manfst20006 (3 KB): 7 Gaius narration lines as C045, BGM 76 `BGM_Event_Teikoku` at frame 450, fade in and out, 100 s.
- 2482 luckmk10510 (397 KB): Tiamat, the Amalj'aa chieftain, a choice prompt, G'raha, Thancred. BGM changes 314 → 709 → 98.
- 2653 aktkmc11020 (3.5 MB): the "whose voice?" choice with 6 options branches into 6 visitor scenes. The default branch is Estinien; the others are `branch`.
- 3692 kingmi11030 (634 KB): 28 lines. The speakers Koana, Sphene, Bakool Ja Ja and Mablu all match the tokens.

**What a client cutscene player can stage now:**
- Ordered subtitles with speaker names and display times, including choices.
- The cut sequence, with camera names and their bind actors.
- Actors: ENpc ids with layout positions, placement transforms per cut, and body, idle and face clip names with frame ranges and speed.
- Effect paths with bind actors, SE_NC sound indices, BGM changes (BGM sheet rows), lip-sync cues and the player stand-in.

**What it cannot stage yet:**
- Camera position, target and FOV. These live in the TMFC curve values, and only the channel structure is read.
- The exact meaning of fades, C071, C019, C039 and C114, and the 70 undecoded tags.
- Which condition variable selects a branch.
- Line hold time: C064 is a guess, and some lines may wait for player input.
- Voice: no ids were found.
- Player appearance. Kind 2 is a stand-in, so the player's own model has to be substituted.

## Hand comparison (script order against the journal text)

1. **66130 歡迎來到沙漠之都 (ManWil001_00594).** Journal: SEQ_00 "Wymond seems to have something to tell you", SEQ_01 "register at the Adventurers' Guild window in the Quicksand, talk to Momodi", SEQ_02 city briefing from Momodi. Script: scene 0 accept prompt (`HowTo HOWTO_QUEST_ACCEPT`, `QuestOffer`); scene 1 Wymond's five pages ("are you all right... first go to the Quicksand... go up the steps and greet the proprietress Momodi") with a two-shot camera, fade in and out; scene 2 "任務開始！" system lines and the ToDo how-to; scene 4 `BeginCutScene`, `PlayCutScene CUT_EVENT` (define 188, `ffxiv/manwil/manwil00110/manwil00110`), `EndCutScene`; scene 5 `QuestReward` then the three closing system lines ("the tutorial ends here... go enjoy your adventure in Eorzea") and two how-to pop-ups. The order and content match SEQ_00 to SEQ_01 and the registration cutscene. SEQ_02's briefing is not here: it is the opening scene 50 of 66104.
2. **66104 冒險者入門 (ManWil002_00568; the Gladiator variant of the 66104/66105/66106 start-class group).** Journal: Momodi introduces 3 facilities (aetheryte, guild, market), the player visits them and returns. Script: scene 50 Momodi's briefing (aetheryte plaza, the 劍術士行會, the 藍玉大街國際市場, a warning about swindlers, the introduction letter for Seseroga), then `QuestAccepted` and the map how-to; scene 2 Nenebaru explains the aetheryte (aetheryte how-to at the end); scene 3 Lulutsu at the guild; scenes 4 and 5 Seseroga's refusal and, after the letter, the market tour with several camera cuts and two fades; scene 8 Momodi's thanks, `QuestReward`, `QuestCompleted`. Matches TODO_00 to TODO_03 in order. The mapping of scene numbers to the three ToDo targets is not in the script (it is the server's choice per sequence), but the ToDo targets and the speakers of scenes 2, 3, 4 fit one to one.
3. **66131 前往烏爾達哈調車庫 (SubWil027_00595).** Journal: Momodi wants to introduce the player to Papashan at 烏爾達哈調車庫; leave by the Nald gate and go east. Script: scene 0 `QuestOffer` and, only if accepted, five Momodi lines (are you used to the city, leave town, Papashan is an old friend, the Nald gate is east, equipment warning), `QuestAccepted`; scene 1 Papashan's introduction (Seventh Umbral Calamity, recovery, no job yet), then `QuestReward`/`QuestCompleted`. Matches SEQ_01 and SEQ_02 exactly.

## What the scripts do not contain

- Which scene runs when: the server calls `OnSceneNNNNN` with an actor; the sequence-to-scene and actor-to-scene mapping is server logic (QuestListenerParams give actors per sequence only).
- Sequence transitions, spawn triggers, failure handling, rewards, EXP.
- Cutscene content: `PlayCutScene CUT_*` only names a CUTB; the dialogue and animation inside it are in the CUTB files.
- Values of engine constants, the unit of `Wait`, camera mathematics, the animation each `ACTION_TIMELINE_EVENT_*` plays.
- Voice lines and the exact speaker of a `target` line: only the speaker token is in the key; the display name is only derived where a define receiver gives it.
- Battle content: `YesNoQuestBattle` and `ENEMY#`/`QUESTBATTLE#` are references; waves are not here.

## What a client or server needs next

- Server: a table sequence (and actor) to scene number per quest to trigger `OnScene`; the decoded hooks (`IsAcceptEvent`, `IsAnnounce`, `IsTodoChecked`, `GetTodoArgs`) already give the actor/sequence acceptance conditions per quest and can drive that mapping.
- Client: a scene interpreter for the common kinds (talk, system_talk, yes_no, wait, turn, position, walk_in/walk_out, fade, bgm, camera presets, cutscene, quest_offer/reward) with the engine constants given values from play evidence, then the CUTB player (WP for cutscenes).
- Custom-talk hooks are exported (see above); the server still needs the NPC-to-custom-talk event binding it already has in `data/territories/npcs/*.json`. The other script directories parse with the same tool but are not exported beyond `system/`.

## Server scene mapping (2026-12-05, engineering evidence)

The scripts do not say which scene the server plays when, so the server uses a derived map, `data/story/msq/scene-map.json`, built by `tools/story/build_scene_map.py` (about 20 s, standard library only) from the decoded scene files and the per-quest ToDo listeners (`data/story/msq/quests/<id>.json`, the same source the step runtime compiles). Each entry records the rule that produced it:

| Part | Rule | Basis label |
|---|---|---|
| accept | the scene that calls `QuestOffer`, then the scene that calls `QuestAccepted` when it is another one | `structure` |
| turn-in | the scene that calls `QuestReward` (the report step, sequence 255, plays it) | `structure` |
| step | a content scene whose receiver is a define (`ACTORn`/`EOBJECTn`) whose value is the ToDo target id, or whose speaker token the decoder joined to the target's name through a define receiver (R1) | `structure` |
| step | the target name equals the name the decoder joined to a speaker token through the offer or reward scene (speakers basis R2/R3) | `speaker-join` |
| step | the speaker token has exactly one name candidate and it equals the target name | `inferred-name` |
| step | remaining content scenes grouped by speaker token (first appearance; issuer/turn-in tokens excluded; a speakerless scene is its own unit), assigned to the remaining distinct targets in ToDo order only when the counts are equal (all kinds together, else ENpc targets against speaker units and EObj/Aetheryte targets against speakerless units); distinct targets by id first, then by name (one character placed as several ENpc rows) | `inferred-order` |

A matched speaker's other unclaimed content scenes (follow-up and repeat talk) are listed with the same interaction. Content scene = any scene other than the accept/turn-in scenes with a dialogue, cutscene, prompt or trade call. Kill steps have no interaction scene. Speaker tokens drop a numeric suffix (`PAPASHAN_000`), and prompt keys (`Q1`) and placeholder rows (`TALK_SCENE00002`) are not speakers. A quest's mapping is **complete** when it has an accept scene, a turn-in scene and a scene for every interaction target; the quest basis is the weakest rule used.

Counts (build of 2026-12-05, against the round-2 scene files with R1-R3 speaker names):

| Set | Complete | structure | speaker-join | inferred-name | inferred-order | Incomplete | Complete and no content scene left unassigned |
|---|---|---|---|---|---|---|---|
| all 1,035 chain quests | 450 | 91 | 138 | 13 | 208 | 585 | 136 |
| first 60 of the Ul'dah route | 37 | 17 | 3 | 4 | 13 | 23 | 22 |

Read these numbers carefully: the 17 "structure" quests in the first 60 have **no interaction steps at all** (accept and turn-in only), so no step scene was confirmed by structure in that range. "Complete" also allows content scenes no rule assigned, for example 66130 scenes 1 (Wymond's accept dialogue) and 4 (the registration cutscene before the reward), or the hand-in scene before QuestReward in 65864/65868/66164; the last column counts quests with none left over. Cross-check with the decoded `IsAcceptEvent` hook (`scene-hints.json`): 58 of the 74 mapped step targets in the first 60 are actors the script accepts events from; this confirms the target is interactable, not which scene plays.

The 23 incomplete in the first 60: 65843, 66039, 65872, 66087, 66177, 66088, 66064, 65781, 66213, 66196, 66154, 66156, 66158, 66110, 65879, 66047, 66216, 66217, 66218, 66246, 69394, 66255, 69395. Typical causes: an EObj/area target with no speakerless scene (65843 岩盤的裂痕, 66039 礦石所在地, 66154 悽慘的遺體), more speaker units than targets because bystanders and repeat-talk NPCs have their own scenes (65781, 66213, 66110), and multi-visit speakers whose scene per visit cannot be told apart (66158 桑克瑞德 ×3). These keep their accept and turn-in scenes; the unmapped steps have no scene in state. Inferred entries are guesses about server dispatch; a hand check against footage would be needed to confirm them.

State contract (`state.quests`, `StoryBook.View`): every active quest and offered quest carries `scenes` = `{script: "data/story/scenes/<id>.json", accept: {scenes, basis}, turnIn: {scenes, basis}, complete, basis}`; every objective carries `scene` = `{scenes, basis, play}` (`play`: `in-order` for accept, `primary-then-alternates` for a step: the first scene is the interaction, the rest are follow-up, repeat or branch scenes of the same speaker whose use is not proven; the accept scenes on an offer/issuer objective, the step scenes on a step, the turn-in scene on the report step); each `recent` event (`accept`, `step`, `turn-in`) carries `scene` for the client to play. The scene is computed for the view and never saved. The hooks `IsAcceptEvent`/`IsAnnounce` give the per-sequence actor conditions (for example 66104 accepts AETHERYTE0, ACTOR1, ACTOR2 in SEQ_1 until the matching UI8 counter is set). They are kept in the scene files and are not interpreted by the server yet. The server's own reach and order rules decide when an event fires.

Check: `story_dialogue_and_state_contract_expose_local_text_keys` (66130 accept [0, 2], turn-in [5], complete; 66104 aetheryte step scene [2] inferred-order, turn-in [8]); the chain walk asserts that every accept and turn-in event in state names a scene and that none is saved.


## All-quests export (2026-12-05)
build_msq / build_quest_scenes / build_cutscenes / build_scene_map / build_enemy_bindings take `--all-quests` / `--all-nonmsq` / `--all`; defaults are unchanged. 5,262 quests, all with scripts (0 script-less); 4,227 non-main quests decoded into 67,603 scenes, 133,166 talk steps, speaker by R1-R3 41.3%, 61.2% after the global-consistent pass (support >= 2 quests). 1,017 new cutscene files. Scene map: 2,798 of 5,262 complete (structure 887, speakerJoin 441, inferredName 358, inferredOrder 1,112). Details and job chains: docs/job-quests.md.
