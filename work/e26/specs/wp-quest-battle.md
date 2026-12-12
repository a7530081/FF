# wp-quest-battle

switch: OF_QUEST_BATTLE=instance (new third value; default unset = byte-identical)

# Quest battles (QuestBattle sheet) as a solo instanced battle: QB37 (66086), QB18 (65856), QB15 (65665), QB29 (66005)

Spec only. Nothing was built, run or edited; no game, server or listener was started. Written against the working tree of 2026-12-12 (another agent is editing event_flow.py, bridge_front.py, scene_flow.py; quote functions, not only line numbers).
Labels: MEASURED-local = read from the installed TC sheets in this session (venv python, `work/quest-data/common.py` reader, read-only) or a project data file; MEASURED-static = exe reading recorded in docs/work files (not re-read here); MEASURED-live = owner's client run in the logs/docs; INFERRED = reasoning or reference-tier source (Sapphire/Kawari/R10 are clues, not evidence); OPEN = needs the client.
Words "file:line" are given with the function name because bridge_front.py has shifted since work/e26/specs/duty-packets.md was written.

## 0. Decision in one paragraph

The original serves a quest battle as its own territory (TerritoryType rows 270/248/225/272, each with its own ContentFinderCondition row and a QuestBattle director 0x8006). The player says Yes at a quest prompt, is zoned into that territory alone, fights, and is zoned back. The project has today only (a) the prompt half (`StationTrial.cs` modes `prompt` / `aid-win`), (b) a rules model that adapts the fight inside the host field (`FieldWorld.QuestBattle.cs`, story server) and (c) a working instanced-duty entry/return path for Sastasha (OF_DUTY=1, MEASURED-live). This spec adds a third mode, `OF_QUEST_BATTLE=instance`, that reuses (c) for the zone-in and the return, replaces its director class for 0x8006, and gives the rules a small host (`QuestBattleInstanceHost`) over (b)'s world machinery. Stage 1 serves entry and exit with no enemies; enemies stay behind name binding (section 5), which is open for every placement.

## 1. What the sheets say (MEASURED-local, this session)

| | QB37 | QB18 | QB15 | QB29 |
|---|---|---|---|---|
| quest | 66086 大霸王樹下 (Lv 4) | 65856 成功的兩面 (Lv 9) | 65665 牢獄之影 (Lv 9) | 66005 背叛的代價 (Lv 9) |
| TerritoryType (Name) | 270 (e0041) | 248 (e0017) | 225 (e0002) | 272 (e0039) |
| TerritoryType.Bg | same string as field 141 (`ffxiv/wil_w1/fld/w1f2/level/w1f2`) | same as 141 | same as 148 (`.../f1f1/level/f1f1`) | same as 134 (`.../s1f1/level/s1f1`) |
| TerritoryType.ContentFinderCondition | 335 | 312 | 297 | 333 |
| TerritoryType.QuestBattle | 37 | 18 | 15 | 29 |
| other TerritoryType columns | TerritoryIntendedUse 9, ExclusiveType 3, BGM 37, PlaceName 43, WeatherRate 10, ArrayEventHandler 0, Aetheryte 0, Mount false, Stealth false | same except PlaceName 43 | PlaceName 54, WeatherRate 3 | PlaceName 30, WeatherRate 16 |
| CFC row | ShortCode e0041, Content 37, ContentLinkType 5, ContentMemberType 1 (solo), AcceptClassJobCategory 142, ClassJobLevelSync 8, Name empty | ... 13 | ... 13 | ... 13 |
| QuestBattle sheet | TimeLimit 30, LevelSync 8, QuestBattleScene 1 | 30 / 13 / 1 | 30 / 13 / 1 | 30 / 13 / 1 |
| PopRange rows of the territory (Level Type 40) | 4077155 (198.1, 14.2, 538.1) yaw -1.24 | 3873365 (-226.1, -31.8, 111.9) yaw -0.5; 4083828 (-224.9, -31.8, 111.3) | 3869510 (255.6, 24.0, 191.2) yaw -1.56; 3986548 (255.7, 24.0, 191.2) | 4082416 (-25.7, 10.9, -439.9) yaw 2.49 |
| prompt NPC position in the host field (quest definition) | 1003996 穿袍子的少女 (202.7, 14.1, 536.9) | 1002955 維斯坦 (-228.5, -30.8, 117.3) | 1000740 負傷的魔道士 (260.2, 24.0, 192.2) | 1002647 索扎伊・拉扎伊 (-34.8, 10.9, -432.1) |

Facts that follow:
- The battle territories are separate TerritoryType rows (MEASURED-local) but their map data is the host field's own bg. The arena is the same place as the prompt NPC (distance 1-12 m between the NPC and the PopRange row). INFERRED consequence: the server's collision, walk graph and navmesh for the arena can be the host field's (this is what `FieldWorlds.BattleField` in `FieldWorld.QuestBattle.cs` already does).
- Every battle territory has a CFC row of its own (335/312/297/333, Name empty). InitZone has a CFC field (@6, `duty_flow.instance_init_zone`), so the instanced InitZone can carry a real row. MEASURED-static: the 0x8006 director takes its QuestBattle row from the current TerritoryType (play.md E24 section 4, "任務戰鬥的導演流程", line 3022), so the territory must be the right one.
- No `data/original-client/duties/cfc-335|312|297|333.json` exists (MEASURED: `ls`). `DirectorState`/`load_duty_info` returns `{}` for them, so territory, time limit and level sync must be given explicitly.
- QuestBattle params (client-sheet, raw): QB37 `INIT_POP_BOSS=4077147 INIT_POP_01_01=4077151 INIT_POP_01_02=4077152 INIT_POP_02_01..04=4077427..4077430 INIT_P_POP_01=4077150 CUT_SCENE_01=140 HOW_TO_QIB=79 FACE_GRAPHIC_THANCRED_VER20=73165`. QB18 `INIT_POP_01=3872242 ACTOR0..17 (scene actors) LOC_POS_ENPC1..5 BNPC_NAME_01=750 DEF_ACTION_SAND_BREATH=445 DEF_BLIND=15 CUT_SCENE_01=189 LOC_ACTOR0=1003064 LOC_TALKSHAPE1=8`. QB15 `INIT_POP_01=3869528 LOC_POS_ACTOR0=3884691 LOC_POS_ACTOR1=3884694 LOC_ACTOR0=1003064 BNPC_NAME_01=750 DEF_ACTION_SAND_BREATH=445 DEF_BLIND=15 CUT_SCENE_01=69 LOC_TALKSHAPE1=8`. QB29 `INIT_POP_01=4082418 BNPC_NAME_01=750 DEF_ACTION_SAND_BREATH=445 LOC_ACTOR1=1003064 LOC_POS_ACTOR0=4126749 LOC_POS_ACTOR1=4126755 DEF_BLIND=15 CUT_SCENE_01=203 LOC_TALKSHAPE1=8`.
- CUT_SCENE_01 rows (Cutscene sheet, MEASURED-local): 140 `ffxiv/manwil/manwil00510/manwil00510`, 189 `ffxiv/subwil/subwil03510/subwil03510`, 69 `ffxiv/subfst/subfst03510/subfst03510`, 203 `ffxiv/subsea/subsea03510/subsea03510`. When it plays (start, end, after return) is OPEN. HowTo row 79 = 特殊戰鬥區域 (MEASURED-local; QB37 only: HOW_TO_QIB). Whether the client opens it by itself is OPEN.
- Quest steps (definitions-e25d.json; none of the four is in playable.json, and `data/original-client/quests/trial/` has no file for any of them: MEASURED, `ls`):

| quest | prompt step (current before the battle) | quest-battle step (empty target list, ToDo text) | after |
|---|---|---|---|
| 66086 | seq 1 talk, NPC 1003996 | seq 2, "和帕帕夏恩對話" | seq 255 report, NPC 帕帕夏恩 |
| 65856 | seq 4 talk, NPC 1002955 | seq 5, "接著和維斯坦對話" | seq 6 talk 1002947, 255 report 莫莫蒂 |
| 65665 | seq 3 talk, NPC 1000740 | seq 4, "向阿萊斯坦報告" | seq 5 talk 阿萊斯坦, 255 report 繆恩 |
| 66005 | seq 4 talk, NPC 1002647 (see 3.3) | seq 5, "和修太爾威爾恩對話" | seq 6, 7 talk, 255 report 巴德龍 |

## 2. What exists, and what "reuse the duty path" can and cannot reuse

Exists (MEASURED-static unless marked):
- Prompt: `scene_flow.SceneRun` role `quest-battle-prompt` (function `SceneRun.on_return`, branch `role == 'quest-battle-prompt'`) sends quest-op `battle-enter {questId, seq, questBattleId, npc}` on Yes (`params[0] == 1`, INFERRED return shape) and then `stop = True`. `station_flow.rewrite_rules` adds `eobj`/`instance` for an object-started session. Host: `QuestHost.cs` op "battle-enter" -> `StationTrial.BattleEnter` (modes `prompt`, `aid-win` only; `Parse` ignores any other value). Wired only `if (station.BattleMode is not null)` at Program.cs:187.
- Rules world for an adapted fight: `FieldWorld.QuestBattle.cs` (`StartQuestBattle`, `BattleField`, `SpawnWave`, `UpdateBattle`, `Finish`, `TakeFinishedQuestBattles`, `DropStaleQuestBattle`), fed by `StoryQuestBattle` (Runs/StoryBattles.cs, data from the story pipeline), not by `Runs.QuestBattleDef`. `Runs/QuestBattles.cs` (`QuestBattleDef`, `QuestBattleRun`) loads the original-client file data/original-client/quest-battles/<id>.json but nothing in OriginalFront references it. Note: there is no `OriginalFront/QuestBattles.cs`; the file is `src/Reimagined.Runs/QuestBattles.cs`.
- Result op: `QuestRules.BattleResult` (ClientQuests.cs:397) requires the current step to be type `quest-battle` and the battle to be the step's; a win calls `Advance`; a loss returns `battle-lost`.
- Instanced duty entry (Sastasha, MEASURED-live by the E24/E25 runs): rules `duty-result action:'enter'` -> front `r_duty_result` -> `duty_enter_zone` (instanced InitZone: flags 0x80, instance @4, CFC @6) -> Timer -> `_duty_zone_in` -> `zone_change`, then `ddr.DirectorState(...)`, `st.init()` (ACS 100). Client CT 801 -> `_duty_client_trigger` -> `st.on_init_return` (834). FinishZoning -> BoundByDuty bits, `_duty_spawn_eobjs`, `_duty_level_sync`, intro or commence. Return: rules `duty-result action:'return'` -> `ArriveTravel`; front `_director_on_result` branch `op in ('leave','abandon') and act == 'return'` sends TerminateDirector (ACS 101) after the return zone (OF_DUTY_TERMINATE=after default; sending it before the zone change froze the loading screen in every logged return: MEASURED-live per the comments in `_director_on_result`).
- Director EnterTerritory (client op 506): MEASURED-live sample for a 0x8003 duty director is payload `0400038000000000` (play.md:3101 table). The answer in `_duty_event` is EventStart type 15 + EventPlay scene 1 (REF Kawari) with arg 0.
- MEASURED-live (scope!): the EnterTerritory EventStart/EventFinish `arg` must be the territory id was measured only for the OPENING handler 0x13xxxx in territory 182 (play.md "E26-live2", item 2; fix "E26-live2-fix"). For the duty director the answer still defaults to arg 0, and `OF_DUTY_ENTER_ARG=1` (bridge_front `_duty_enter_arg` / event_flow `duty_enter_arg_on`) is unmeasured. For a 0x8006 director it is INFERRED that the same applies with arg = the battle territory (270/248/225/272) if the director sends 506 at all (OPEN).

Cannot be reused as is (each needs the new modules of section 4):
1. `DirectorState` is an InstanceContent director: `handler_id(row, kind=0x8003)`; `load_duty_info(cfc)` needs cfc-<n>.json. For 0x8006: kind 0x8006, low bits = QuestBattle id (REF Kawari HandlerId; the low bits are INFERRED, the client reads the row from TerritoryType per MEASURED-static), explicit territory, time limit and level sync.
2. ACS 100 contentId: `p_init_director` docstring says Kawari uses InstanceContent row for a content director and 0xFFFF otherwise (REF). A quest-battle director is not a content director (MEASURED-static, `HANDLER_QUEST_BATTLE` comment in duty_director.py). Default p2 = 0xFFFF; alternative p2 = QB id behind a token.
3. `commence()` (ACS 109 0x40000001), `complete()` (0x40000002/3, ACS 130/131) and `wipe()` have NO effect on a quest battle (play.md:3022: "DirectorUpdate 0x4000000x 對 QB 無作用"). The timer comes from a Notice (id 0, count 2: start, length), a failure from DirectorVars sequence 0xFE, and the intro/result from GameProgress (type 13) scenes 60000 / 60001 (then scene 6, EventFinish 177: `work/lane-instance-wire/findings.md` section B, REF/static). The Notice packet's opcode and layout are OPEN (not in `duty_director.py` or `opcodes-tc-7.3.json` notes I read; the exe reading says only "Notice id 0 count 2").
4. Intro conflict: duty director = EnterTerritory (type 15) scene 1 (REF Kawari, Sapphire says the same for the quest-battle script: "onEnterTerritory plays scene 1 with flags ..." in work/e26/ref/quest-battle-enemies.md section 6) versus GameProgress type 13 scene 60000 (static reading). `event_packets.EVENT_TYPE` has no GameProgress; the new module passes the raw int 13 to `ep.event_start`. Which one the 0x8006 director really needs is OPEN: it is the first live A/B (section 11).
5. Leave: client "退出任務" for a 0x8006 director sends CT 808 with p2 = 0x80000000, not CT 819 (MEASURED-static, work/e26/ref/duty.md section 1). `ddr.CT_DIRECTOR_TRIGGER = 808` is already in `CT_LOGGED`, so a live log line will exist; no handler acts on it. `_duty_client_trigger` handles only 801, FinishZoning and 819.
6. Rules: `DutyHost` is keyed on the CFC catalogue (`catalog.Duties`), party plan and boss list; 335/312/297/333 are not in it. `DutyWorldEnter` requires `fields.IsField(territory)`; 270/248/225/272 are not in data/original-client/spawns or territories-supplement.json (MEASURED: the key strings are absent), so `IsField` is false. `FieldWorlds.InInstance` tests `Map.Kind == "instance"`; the quest-battle map kind is `"quest-battle"`.
7. `FinishZoning` branch of `_duty_client_trigger` (BoundByDuty bits, EObj spawn, level sync, intro watchdog and fallback, commence) is written for the duty director; `st.info.get('coffers')` etc. are assumed. It must not run for a quest battle without the QB-specific intro/timer.

## 3. Data conflicts that must not be decided silently

### 3.1 Prompt actor (who/what the player clicks)
| QB | data/original-client/quest-battles/<id>.json `entry.actor` | Codex STATUS / R10 route (work/codex/live-support/battles/STATUS.md; R10 = clue only) | live plan item |
|---|---|---|---|
| 37 | EObj 2001853 (EOBJECT0, scene 2) | NPC 1003996 (Level 3970361, slot 0, PC 8 checks UI8AL+flag); 2001853 is another entity of layer 85063 whose targeting check (IsTargetingPossible PC 10) returns false; R10 row 551 -> 1003996 | L-1 |
| 18 | NPC 1002952 銅刃團衛兵 (scenes 16, 17) | 1002955 維斯坦 accepts and announces (PC 100), 1002952 accepts but announce is false; scene 17 PC 0 asks QB18; R10 row 321 -> 1002955 | L-1 |
| 15 | NPC 1000740 負傷的魔道士 (scenes 18, 19) | agrees; scene 19 PC 0 asks QB15; seq 2 needs five talks (1000512-516, UI8AL 5) first | L-1 |
| 29 | NPC 1002648 (seq 3, scenes 17, 19, confidence order-dp) | 1002647 at seq 4 accepts/announces (PC 120); scenes 17 and 19 text key SOZAIRARZAI, scene 19 PC 6 asks QB29; R10 row 470 -> 1002647; 1002648 answers false for announce in seq 3 and 4 | L-1 |

The first live item on each quest records which entity actually opens the prompt. The spec makes no choice: instance mode follows whatever `station_flow`'s allow-list entry says (field `promptNpc` or `promptEobj`, new keys) and refuses (`prompt-actor-unconfirmed`) when neither is set.

### 3.2 Which sequence the quest holds during the battle (retry trap)
The quest-battle step (seq 2/5/4/5) has an empty target and no interaction, so nothing in the player's reach can re-offer the prompt once the log is on that step. `StationTrial.BattleEnter` in `aid-win` passes the prompt step first and then the battle step. With a real battle that is wrong: a loss would leave the quest on the battle step with no way to retry.
Decision for instance mode (`seq=late`, default): Yes at the prompt changes NOTHING in the quest log. The host remembers the prompt (questId, questBattleId, npc/eobj/instance, nonce). Only a WIN applies, in one receipted sequence, exactly the aid-win code path (prompt step via `QuestTalk` or `QuestInteract`, then `QuestBattleResult(won: true)`). Loss, timeout, CT 808 abandon, disconnect, rules restart: nothing is applied and the prompt NPC offers the battle again. Alternative `seq=early` (aid-win order) exists only as an A/B token. What the real game shows in UpdateQuest during the battle is OPEN (L-3: log the slot's sequence at prompt, entry, win, after return). Sapphire/R10 say "setSeq on complete" (clue only).
The post-battle scene on listener 5020000 (a content-result ToDo, "completes when the duty ends": quest-battles/<id>.json `dutyListenerRows`) and the meaning of CUT_SCENE_01 are OPEN; stage 1-3 do not play them.

### 3.3 Name conflict for QB15, QB18, QB29 (see section 5)

## 4. Design

### 4.1 Message contract (new, all behind the switch)
front -> rules (exists): `quest-op battle-enter {questId, seq, questBattleId, npc, eobj?, instance?}`.
rules -> front (new answer when mode `instance`): `quest-result {op:'battle-enter', accepted:true, questId, questBattleId, action:'enter-instance', territory, cfc, instance, x, y, z, rot, timeLimitS, levelSync, handlerKind:0x8006, launch:{territory,x,y,z,rot}, enemies:'none'|'bound'}`. Refusals use the existing envelope with reasons: `quest-battle-entry-not-served` (switch off), `not-in-allow-list`, `prompt-actor-unconfirmed`, `quest-battle-data-incomplete`, `quest-battle-busy` (another battle or `DutyHost.Active`), `opening-territory` (same rule as DutyHost.InOpening), `not-a-battle-prompt-step`, `wrong-battle`.
End: rules -> front uses the DUTY envelope so the front's return handling is reused unchanged: `duty-result {op:'leave'|'abandon', action:'return', accepted:true, kind:'quest-battle', outcome:'won'|'lost'|'timeout'|'abandoned'|'stalemate', returnTerritory, x, y, z, rot}`; `_director_on_result` already turns that into the delayed TerminateDirector and `DutyAnswer` into `ArriveTravel`. The win and fail director packets are sent by the new module on a separate `quest-battle-state {phase, outcome, wave, secondsLeft}` message (new type, front handler in the new module via a one-line `r_unknown`-style hook).

### 4.2 Front: how the client is taken in (reuses the duty entry path)
1. Prompt returns Yes -> `battle-enter` -> accepted answer. The event of the prompt must be closed first (existing `_scene_release`, EventFinish for the quest handler); only then does the new `qb_front.on_quest_result` start a daemon Timer(0) that builds the same `z` as `duty_enter_zone` (territory = the battle territory, position = the PopRange row of section 1, `_duty` = the CFC row 335/312/297/333, `_qb` = questBattleId, `_timeLimitMin` = TimeLimit) and calls `_duty_zone_in(z)`.
2. `_duty_zone_in` is shared: new hook line `st = qbf.state_for(z) or <existing ddr.DirectorState(...)>` returns a `QuestBattleDirector` (new class, section 4.3) when `z.get('_qb')`. `dwr.pre_zone` (duty_wire.py) assigns `z['_director']` only when `director_handler(cfc)` is truthy (MEASURED-static, the `if h:` branch), so the qb module presets `z['_director'] = (0x8006 << 16) | qbId` BEFORE calling `pre_zone`/`zone_change` and `zone_chara` copies it into PlayerSpawn +0x40 (INFERRED field mapping, see duty-packets.md section 2). Required order from play.md:3022: InitZone -> PlayerSpawn(+0x40) -> ACS 100: therefore the owner starts the front with `OF_DUTY=1 OF_DUTY_WIRE=spawnid,acs-late OF_QUEST_BATTLE=instance` (documented requirement; the duty_wire tokens are reused as they are).
3. ACS 100 {handler, 0xFFFF (default; token `cid=qb` sends the QB id), flags 0}. Client CT 801 -> 834 DirectorVars (existing `on_init_return`, `p_director_vars`).
4. FinishZoning: new hook `qbf.on_finish_zoning(b, st)` at the top of that branch consumes it for a QB director: level sync (`_duty_level_sync(st)` is reusable when `st.info['level_sync']` is set), then the intro (4.4). BoundByDuty bits: `COND_BOUND_BY_DUTY` is REF Kawari for duties; for 0x8006 unmeasured, so default is NOT held (token `bound` holds them). OPEN.
5. EnterTerritory 506 (if it arrives with handler 0x8006xxxx): hook `qbf.on_event(b, op, p)` in `_duty_event` ahead of the duty branch; answer per token `intro`: `scene1` (EventStart type 15 + EventPlay scene 1, the duty code), `progress` (EventStart type 13 + EventPlay scene 60000 params {0x40000}, sequence 2) or `none` (just EventFinish). The EventStart/EventFinish arg = the battle territory when `OF_DUTY_ENTER_ARG=1` or token `arg` (the opening measurement transferred by analogy: INFERRED).
6. Level sync: rules `fields.LevelSync[territory] = LevelSync` (exactly `DutyWorldEnter`), client `_duty_level_sync`. Values 8 / 13 / 13 / 13 (QuestBattle sheet = CFC ClassJobLevelSync: both MEASURED-local). Synced only when the player's level is above it (existing rule in `_duty_level_sync`). Lifted at the next FinishZoning (`lift_sync_pending`, existing).

### 4.3 New front modules (no edits except hook lines)
- `work/original-client-run/qb_director.py`: `QuestBattleDirector(ddr.DirectorState)` with `kind=0x8006`, `handler = 0x8006<<16 | qb`, `row = qb`, `territory`, `time_limit_s = TimeLimit*60` (unit INFERRED), `info = {'level_sync': N, 'coffers': [], 'source': 'QuestBattle sheet'}`. Overrides: `init()` (p2 per token), `commence()` -> returns the Notice (see 4.4) instead of ACS 109, `complete()` -> win packets, `fail()` -> `vars(seq=0xFE)`, `wipe()/restart()` -> `[]`, `terminate()` (inherited ACS 101). Constants `GAME_PROGRESS = 13`, `SCENE_START = 60000`, `SCENE_WIN = 60001`, `SCENE_RESULT = 6`.
- `work/original-client-run/qb_front.py`: `state_for(z)`, `on_quest_result(b, m)`, `on_finish_zoning(b, st)`, `on_event(b, op, p)`, `on_trigger(b, p)` (CT 808 with p2 == 0x80000000 -> rules `quest-battle-op {op:'leave', mode:'abandon'}`), `on_state(b, m)` (quest-battle-state -> win/fail packets), `tokens()` for `OF_QB_WIRE` (comma list, read on every call): `intro=scene1|progress|none` (default `scene1`), `arg`, `cid=qb`, `bound`, `seq=early`, `names=candidate`, `noenemies`. Unknown words are logged and ignored.
- Hook lines in existing files (single-line each; apply after the other agent's changes are committed): bridge_front `_duty_zone_in` (state_for), `_duty_client_trigger` (qbf.on_finish_zoning / qbf.on_trigger first), `_duty_event` (qbf.on_event first), `_director_on_result` (kind == 'quest-battle' passes to the shared branch), `r_unknown` or a new `r_quest_battle_state`; event_flow `on_rules` (accepted `quest-result` with `action == 'enter-instance'` after the event finished -> qbf.on_quest_result); station_flow `battle_mode()` and `SWITCH` accept `instance`; `rewrite_rules` also forwards `promptNpc`.

### 4.4 Win, fail, timeout, abandon (director packets are INFERRED / static; every one is an A/B item)
- Start (after FinishZoning/intro): Notice id 0, count 2 {start, length}. OPEN: opcode and layout. Until measured the front sends nothing for the timer (the rules still enforce the limit) and logs `QB timer: Notice not sent (opcode OPEN)`.
- Win: rules `quest-battle-state {phase:'won'}` -> front sends GameProgress type 13 scene 60001 then scene 6, then EventFinish; ACS 109/130/131 are NOT sent (no effect on 0x8006). After the client's EventReturn of the last scene (or a fallback timer of 20 s, implementation choice), the front sends `quest-battle-op leave` and the rules answer with the `duty-result ... action:'return'` of 4.1. Quest effect = section 3.2 (apply at win).
- Lose (KO of the player, time limit, stalemate): rules phase `lost`; the front sends DirectorVars sequence 0xFE (static: the failure signal), waits `QuestBattleReturnSeconds` (3 s, existing adaptation), then the same return. HP is restored on return, no 衰弱 (existing adaptation `FieldWorld.QuestBattle.cs` doc comment; INFERRED for the original). The in-field KO flow (AC 14, AC 39, CT 200 return to the aetheryte) must not run inside the battle territory; the rules treat the battle map kind `quest-battle` as "return to launch" (hook in the KO handler, new file). The client's failure UI and a retry Yes/No (0x8006 unverified, findings.md B5) are OPEN.
- Retreat (client leave button): CT 808 p2 0x80000000 -> `quest-battle-op {op:'leave', mode:'abandon'}` -> outcome `abandoned`, no quest change, return. Whether the button exists inside the territory and what p1/p3/p4 carry is OPEN (L-4). Test aid `qb leave` (control file) does the same without the client, labelled TEST AID.
- Disconnect or rules restart inside the battle: the rules treat the battle as ended (`DropStaleQuestBattle` semantics); the character resumes at the launch point; the front `on_close` already forgets the spawn data; quest unchanged.
- Return: shared path of section 2 (ArriveTravel to `launch`, TerminateDirector 3 s after the return zone, `OF_DUTY_TERMINATE=after`). `launch` = the position at the prompt, captured by `QuestBattleInstanceHost` at `battle-enter` (same pattern as `DutySession(d, instance, plan, w.Here)`).

### 4.5 Rules side (.NET)
- New `src/Reimagined.OriginalFront/QuestBattleInstanceHost.cs`: owns the `QuestBattleDef` (loaded with `QuestBattleDef.Load(path, GatingNames(dir))` from data/original-client/quest-battles/<id>.json), the prompt record, the launch location, phase, nonce. Exposes `Enter(questId, qbId, npc, eobj, instance)` (called by `StationTrial.BattleEnter` when `BattleMode == "instance"`), `Leave(mode)`, `OnTick(tick)`; produces the messages of 4.1.
- `StationTrial.cs`: `Parse` accepts `instance` (new constant `BattleInstance`); `BattleEnter` delegates to the host for that mode and keeps `prompt`/`aid-win` byte-identical. `Program.cs:187` wiring is unchanged (`station.BattleMode is not null`).
- World: new partial `FieldWorld.QuestBattleInstance.cs` that maps `QuestBattleDef` -> the existing battle machinery (adapter to `StoryQuestBattle`, or a second `Start` overload that takes the def), registers the battle map with `Kind = "quest-battle"` and `TerritoryId = 270|248|225|272` using `BattleField`'s host-bg collision, leaves the launch field (`fields.Leave(..., launch)`), and arrives at the PopRange position with `ArriveByClient`-like placement (no 'zone' message: the front zones the client, exactly as `DutyWorldEnter` does). `FieldWorlds.InInstance` stays false for this kind; `QuestBattle` gets its own predicate `InQuestBattle`.
- Stage 1 enemies: none (`noenemies` default until section 5 is resolved). `UpdateBattle` must therefore not declare an empty battle won: with zero enemies the phase stays `running` until the abandon, time limit or the test aid `qb win`.
- Mutual exclusion: refused when `dutyHost.Active` is set or `fields.InQuestBattle`; `DutyAnswer` is not used for the entry.
- Companions: the original battle is solo (CFC ContentMemberType 1, MEASURED-local). `qb-companions-v1` (FieldWorlds.QuestBattleCompanionRule, regular AI companions join when the duty has no script ally) contradicts "solo" and the owner's rule that companions are recruited only when content needs a party. COORDINATOR DECISION; default for instance mode: no companions (token `companions` re-enables the existing rule for A/B). Only QB37 has a scripted ally (`INIT_P_POP_01`, Level 4077150 at (188.4, 10.7, 540.8), base 883, reference name 1377 帥氣的男子; the client-sheet param FACE_GRAPHIC_THANCRED_VER20 suggests Thancred, a clue, not a binding). QB18's ACTOR0..17 entries are scene actors for cutscenes, not allies; QB15/QB29 have no ally. The ally uses the existing `AddBattleAlly` rules (same legal skills, auto-casting) only for QB37 and only after its name is bound.
- Start position: the PopRange row of section 1 (INFERRED as the player start; two rows for QB15 and QB18 are within 0.1 and 1.2 m of each other, probably two layer sets: which one the client uses is OPEN, take the first and log both). This also fills the null start of QB15 and QB29 in the adapted proposal.

## 5. Enemies: BNpcName binding per battle (AGENTS.md naming rule)

Source tiers: layout positions, Level ids and BNpcBase = client-sheet + pack-reference (quest-battles/<id>.json `enemies.layout`); name candidates = REFERENCE (SapphireServer legacy layout matched by base id; "not bound as placement evidence" in the file itself). No independent placement-name evidence exists for any enemy below: `data/original-client/spawns/{134,141,148}.json` do not contain these instance ids (Codex STATUS B1), and my grep of state/conversion-cache/territories/f1f1/scene/layers/*.json for 3869528 found nothing (the cached layers do not hold the BNPC instance; that proves only that this export lacks it). `QuestBattleDef.Complete` is true on candidate names, so it is NOT a binding gate; instance mode adds its own gate (below).

| QB | enemy param (Level row) | BNpcBase | candidate BNpcName (TC sheet text, MEASURED-local) | other name source | status |
|---|---|---|---|---|---|
| 37 | INIT_POP_BOSS (4077147) | 933 | 945 布蘭伽 (Sapphire Lv 12) | none | OPEN, candidate only |
| 37 | INIT_POP_01_01, _02 (4077151, 4077152) | 885 | 942 布蘭伽的隨從 (Lv 4) | none | OPEN, candidate only |
| 37 | INIT_POP_02_01..04 (4077427..4077430) | 885 | 942 布蘭伽的隨從 | none | OPEN, candidate only |
| 18 | INIT_POP_01 (3872242) | 549 | 30 泥土魔像 (Sapphire Lv 10) | script param BNPC_NAME_01 = 750 `？？？？` (client-sheet, text read this session) | OPEN, CONFLICT (30 vs 750) |
| 15 | INIT_POP_01 (3869528) | 549 | 30 泥土魔像 | BNPC_NAME_01 = 750 `？？？？` | OPEN, CONFLICT |
| 29 | INIT_POP_01 (4082418) | 549 | 30 泥土魔像 | BNPC_NAME_01 = 750 `？？？？` | OPEN, CONFLICT |

- For QB15/18/29 the sheet param BNPC_NAME_01 being 750 is a MEASURED-local fact; that it names INIT_POP_01 is INFERRED (the three are the only battles with this param and a single enemy). The meaning of 30 (Sapphire) versus 750 cannot be decided from local data. Neither name is used by default. Nothing is invented: the player-facing name stays unset.
- Levels: no source (Sapphire values 12 / 4 / 10 are reference; the quest levels are 4 / 9 / 9 / 9; LevelSync 8 / 13). OPEN. The adapted rule `FieldMonsterRules.Health(def.Level)` uses the quest level and is labelled adapted.
- Waves: original order is OPEN. R10/Sapphire (clue) says boss first with adds by HP threshold (QB37: boss at the start, waves at 70% and 40%; QB15: flags at 65/60/30/15%). The project's `adaptedProposal` is waves-then-boss (QB37: 2 adds, 4 adds, boss; the other three: one wave of one). Both are labelled 改編; instance mode uses the project's proposal and says so in the battle label.
- Actions: only candidates `DEF_ACTION_SAND_BREATH=445` (沙塵噴射, Action row exists) and `DEF_BLIND=15` (a status id? unverified); owner, timing, probability UNKNOWN in every local source.
- Gate (new): `QuestBattleInstanceHost` spawns an enemy only when its binding file says `status: bound` (new file data/original-client/quest-battles/instance-bindings.json, generator `work/e26/tools/build_qb_bindings.py`, to be written; schema `{questBattleId, param, levelRow, bnpcBaseId, bnpcNameId|null, evidenceTier, evidencePaths[], status: bound|candidate|open}`). With the token `names=candidate` (TEST AID, logged `QB NAME UNBOUND (candidate)` per enemy and shown in the chat line) `candidate` rows spawn with the candidate name so the fight itself can be measured. A bound row needs placement evidence separate from BNpcBase/ModelChara (AGENTS.md): the LGB BNPC instance object of the battle's layer set, or a client observation. Run `tools/job_audit/check_enemy_names.py` after the generator, and check the displayed name in the client (L-5).
- Search still owed (not done here): the LGB instance lookup for the 30 Level ids in the levels of w1f2/f1f1/s1f1 using the completed index; record the index and paths checked in the binding file if nothing is found.

## 6. Switches

| name | side | values | note |
|---|---|---|---|
| OF_QUEST_BATTLE | front (`station_flow.battle_mode`) AND rules (`StationTrial.Parse`) | unset/other = off, `prompt`, `aid-win`, `instance` | both sides must carry the same value; `1` stays off. Default off = today's bytes. |
| OF_DUTY | front + rules | 1 | required: all director code is guarded by `_duty_on()` |
| OF_DUTY_WIRE | front | `spawnid,acs-late` required in instance mode (play.md:3022 order), existing tokens | not changed |
| OF_QB_WIRE | front, new module | tokens of 4.3 | read on every call, never cached |
| OF_QUEST_TRIAL=<ids> | front + rules | the four quest ids | quests must be installed (trial overlay, stations spec section 4A); none of the four is today |
| station-trial.json allow-list | data | add `{questId, questBattleId, promptNpc|promptEobj}` for the four | generator `work/e26/tools/build_station_trials.py`; `station_flow.allow_list` |

Prerequisites per quest (not part of this package, listed so nobody expects the battle to be reachable): 66086 needs `cutscene`, the click on the prompt actor (EObj click path `OF_QUEST_EOBJ=1` if the actor is EObj 2001853; stations spec 4B) and the flat `scenes [2]` removal; 65856 needs hand-over (`OF_QUEST_ALLOW_HANDOVER=1`, four NPCs) and the allow-list entry; 65665 needs five talks (1000512-516); 66005 needs the data repair of 1002649/1002650 (stations spec row Limsa 10). The preceding chain is reachable only through the labelled test aid `OF_QUEST_TEST_AID=1` + `questgrant`. `QuestCatalog.FrontServedCapabilities` and `event_flow.SUPPORTED_CAPABILITIES` are NOT changed by this package (they must stay identical, work/e25b/for-A.md section 0); the `quest-battle` capability is waived in memory for allow-listed quests only, as `station_flow` does for `prompt`.

## 7. Files

files_to_touch (hook lines only; wait for the other agent's changes to be committed):
- work/original-client-run/bridge_front.py (`_duty_zone_in`, `_duty_client_trigger`, `_duty_event`, `_director_on_result`, `r_unknown`)
- work/original-client-run/event_flow.py (`on_rules` hook)
- work/original-client-run/station_flow.py (`battle_mode`, `SWITCH`, `rewrite_rules`)
- src/Reimagined.OriginalFront/StationTrial.cs (`Parse`, `BattleEnter` delegate)
- src/Reimagined.OriginalFront/Program.cs (wiring of the host and tick, one self-test call line)

new_files:
- work/original-client-run/qb_director.py, qb_front.py, test_qb_instance.py
- src/Reimagined.OriginalFront/QuestBattleInstanceHost.cs, QuestBattleInstanceChecks.cs (self-test pattern of `DutyOpeningChecks.cs`)
- src/Reimagined.Server/FieldWorld.QuestBattleInstance.cs
- data/original-client/quest-battles/instance-bindings.json (+ generator work/e26/tools/build_qb_bindings.py)

## 8. Tests (engineering checks only; none proves client behaviour)

Python `test_qb_instance.py` (uses `duty_test_kit` fake connection like test_duty_director/test_duty_wire):
- switch off / unset / `1` / `prompt` / `aid-win`: every new hook is inert; bytes of `_duty_zone_in`, `_duty_client_trigger`, `_duty_event` equal the current ones (compare with `git show HEAD:` copies, the pattern of test_opening_enter.py).
- `QuestBattleDirector`: handler `0x8006<<16|qb` for 37/18/15/29; ACS 100 p2 0xFFFF (and QB id with `cid=qb`); `commence()` returns no ACS 109; `fail()` is 834 with sequence 0xFE; `terminate()` is ACS 101; no cfc file needed.
- `z['_director']` preset survives `dwr.pre_zone` (no cfc json); PlayerSpawn +0x40 carries the handler with `spawnid`; key gone after a non-duty `zone_change`.
- intro tokens: `scene1` = EventStart type 15 + EventPlay 1; `progress` = EventStart type 13 + EventPlay 60000 params {0x40000}; `none`; `arg` puts the territory in EventStart/EventFinish; default arg 0.
- CT 808 with p2 0x80000000 sends exactly one `quest-battle-op leave`; CT 808 with another p2 and CT 819 do not; ignored without a QB director.
- Return: `duty-result kind:'quest-battle' action:'return'` reuses `_director_on_result` (TerminateDirector scheduled once, skipped when a new director is active).
- Prompt flow: Yes ([1]) -> `battle-enter`; accepted `enter-instance` answer -> zone-in only after the EventFinish of the prompt event; No ([0] or other) -> no op, event closes; refused answers close the event and do not zone.
.NET `QuestBattleInstanceChecks.cs` (+ Duty.Checks style helpers):
- `Parse("1","instance")` = instance; other values still off; `prompt`/`aid-win` answers unchanged.
- Enter refusals: not allow-listed, unknown quest, not active, not a prompt step, wrong battle, `prompt-actor-unconfirmed`, busy, opening territory, dutyHost.Active set. The quest log is byte-identical after each refusal.
- `seq=late`: Yes changes nothing; loss, timeout, abandon, stale drop leave the log unchanged and the prompt re-offerable; win applies prompt step + `QuestBattleResult` in order (the aid-win result) for QB37 (seq 1 -> 2 -> 255) and for 65856 (4 -> 5 -> 6).
- Level sync: `fields.LevelSync[270] == 8`, 13 for the others; `LevelSync` from the QuestBattle sheet equals the CFC row (data check).
- No empty win: zero enemies stays `running`.
- Gate: unbound/candidate enemies do not spawn without `names=candidate`; with it each spawn logs the unbound marker.
- Data checks (new, read-only on the TC sheets via the project reader): for the four ids TerritoryType.QuestBattle/CFC cross-references hold (270->335->37 etc.), PopRange rows exist, params match section 1. Re-run `tools/job_audit/check_enemy_names.py` after the bindings generator.
Existing suites to rerun by the implementer (not run here): test_duty_director, test_duty_wire, test_duty_flow, test_duty_front, test_event_flow, test_scene_flow, test_quest_battle_result, test_station_flow, Duty.Checks, the OriginalFront self-test.

## 9. Live measurement plan (owner runs; every line is recorded, nothing is assumed)

Setup: experiment save, `OF_QUEST_TEST_AID=1` to grant the quest chain, `OF_DUTY=1`, `OF_QUEST_BATTLE=prompt` first. One quest per run, 65665 (QB15, one enemy, the shortest) first, then 66086, then 65856 and 66005.
- L-1 (mode `prompt`, no battle): click candidate prompt actors. Record: which entity opens the window (NPC id or EObj id, the Talk 766 target), scene numbers played, window text, the raw EventReturn for Yes and for No (expected `[1,...]` for Yes is INFERRED; log the exact params and the status word), UpdateQuest sequence before and after. Answers section 3.1 and the Yes shape.
- L-2 (`instance`, `noenemies`, `intro=none`): Yes -> zoning. Record: PrepareZoning/InitZone accepted, loading completes in 270/248/225/272 (map name, weather, BGM 37, the PopRange arrival point and facing), the PlayerSpawn director field (spawnid), CT 801 p1, whether CT 830/832 and op 506 arrive and with which handler, the chat line/duty name in the HUD, whether the 特殊戰鬥區域 HowTo (row 79) appears by itself, conditions held or free (can the player move). Repeat with `intro=scene1`, then `intro=progress`, then `arg`; each in a fresh run. Success = a movable character in the territory with no frozen screen.
- L-3 (quest log): UpdateQuest slot sequence at prompt, at entry, in the battle, after abandon, after the return. Confirms `seq=late` is invisible to the client and shows what the original does if a variant (`seq=early`) is tried.
- L-4 (exit): open the 任務情報 / leave control inside the territory; press leave. Record CT 808 (p1..p4 raw, expected p2 0x80000000), the confirm window, the return zone change, the HUD after return (director HUD gone? the TerminateDirector-after rule), the prompt NPC offering the battle again (retry works). Also: walk away, nothing; wait out `OF_QB_TIME_LIMIT_S=60` test limit -> time-out return.
- L-5 (enemies, QB15 with `names=candidate`): displayed enemy name and level in the target bar, model, whether it is hostile and engages, KO of the player -> failure signal (DirectorVars 0xFE) and what the client shows, return and no stuck HUD. Compare the displayed name with 30 and 750 (the client prints what we send; the point is whether our choice reads sensibly, not whether the client confirms it).
- L-6 (win): defeat the enemy (test aid `qb win` only for the packet path; the fight itself for the real run). Record scene 60001 / 6 playback, the exit, any reward or EXP line, the quest advance after return and the first talk after it (objective text of the sequence). Then QB37 for waves and the ally, then 65856 and 66005.
- L-7 (level sync): player above the sync (8 / 13): LogMessage 618, sync icon, HP/skill set; after return 619.
- L-8 (disconnect): close the client during the battle, relog: the character at the launch point, the quest unchanged, no stale director HUD.
Evidence to record per run: the front log lines `DIRECTOR`, `QB`, `DUTY`, the rules log, the owner's screen description. Engineering success is not recorded as client success.

## 10. Risks and open items (top three first)

1. Every 0x8006 packet is unmeasured: whether the client accepts our territory + director (handler low bits, ACS 100 p2), whether it sends 506, which intro (scene 1 versus GameProgress 60000), the Notice, scene 60001/6 and DirectorVars 0xFE. A wrong combination can hang on the loading screen (the Sastasha return froze for ACS 101 before the zone change: MEASURED-live) or leave a stale HUD. Mitigation: stage L-2 first with `intro` tokens, abandon path always available through the test aid, no enemies.
2. Enemy identity: no placement-bound BNpcName for any enemy (30 vs 750 conflict for three battles), no level source, original wave order unknown. The battle cannot honestly be called a reproduction until section 5 is resolved; the first stages are entry/exit only.
3. Quest wiring is not in place: none of the four quests is installed, the prompt actor is disputed (3.1), the sequence rule (3.2) is a design choice, the post-battle scene on listener 5020000 and CUT_SCENE_01 are unplaced, and hooks must land in files another agent is editing right now.

Other OPEN: GameProgress type 13 EventStart handler/arg; whether the client needs the HowTo pushed; whether BoundByDuty applies; time limit unit (minutes, INFERRED); `DEF_BLIND` meaning; which PopRange layer set the client uses (QB15, QB18); `qb-companions-v1` versus solo (coordinator decision); persistent state across a rules restart (none: a restart ends the battle).
