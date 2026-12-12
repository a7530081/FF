# Spec: opening-cutscenes-and-scene-flag-rows (E28 capability 7)

Read-only spec. Nothing was edited, built or run apart from short read-only Python over local data and logs.
Labels:
- **MEASURED-live** (file:line): the owner's client did it in a logged session.
- **MEASURED-static** (file:line): local data or code says so.
- **INFERRED**: the best-evidenced choice. It is not seen in the client, and a switch selects the alternative.
- **OPEN**: no evidence either way.

Log names:
- "C" = `work/original-client-run/logs/play-1797116599-front.log` (live3 session C).
- "L1" = `play-1797085638-front.log` (E26-live1, Ul'dah).
- "L2" = `play-1797094550-front.log` (E26-live2).

The capability has three independent parts. Each part has its own switch, and each part can ship without the others:
- **Part A.** The opening director answers the client's EnterTerritory (506) in 181/182/183 with the city's arrival cutscenes. Today the director is started and finished at once.
- **Part B.** A hand-in cutscene whose scene the generator put on an event object is played on the receiving NPC instead (65575 scene 4, and the same shape in 66043). This is the 65643 pattern that the owner measured live.
- **Part C.** Scene-flag rows exist for every quest that has a scene document, not only for the quests in playable.json. A switchable runtime default covers any cutscene scene that still has no row. This fixes the visible HUD in the 65643 scene-11 cutscene.

No Codex alternative exists for this capability:
- `work/codex/takeover2/` has no lane named opening, cutscene or scene-flag.
- `work/e27/lanes/INTEGRATION-MANIFEST.md:213` is the only related hook. It says one lane must "rebuild scene-flags.json" after it adds quests. Part C makes that rebuild cover lane quests.

---

## 0. Evidence summary (corrections to the task text)

| # | Fact | Label |
|---|---|---|
| E1 | Limsa. On zone-in to 181 the client sends op 506, 8 B `01001300 00000000` = handler 0x130001 (C:334-336). We answer with EventStart 24 B `02000010 00000000 01001300 0f 00 0000 b5000000` (target 0x10000002, handler 0x130001, type 15, flags 0, arg 181), then EventFinish 16 B `01001300 0f 01 0000 b5000000 00000000` (C:337-338), then Conditions 792 all zero (C:339). The note "started and finished at once" follows (C:342). | MEASURED-live |
| E2 | Gridania. In 183 the client sends 506 `02001300 00000000` = handler 0x130002 (C:2256-2257). The same answer follows. | MEASURED-live |
| E3 | Ul'dah. In 182 the client sends 506 `03001300 00000000` = handler 0x130003 (L1:265, work/e26/specs/opening-talk-diagnosis.md §"MEASURED" 3). **The task says "Ul'dah by analogy, INFERRED". That is wrong: it was measured in E26-live1.** | MEASURED-live |
| E4 | arg = territory id on the EnterTerritory EventStart/EventFinish lets the client send Talk in the opening zone. With arg 0 it sends no Talk. This is the current default `OF_OPENING_ENTER` unset = `arg` (event_flow.py:589-596). | MEASURED-live (work/e26/live/enter.md:4; live3 talk in 181/183) |
| E5 | The owner saw no opening cutscene in 181 or in 183: a loading screen, then the character stands at the start point (work/e28/live3.md:139, :154). | MEASURED-live |
| E6 | Client Lua of the three Opening scripts (data/story/opening/{limsa,gridania,uldah}.json `openingScenes`):<br>- OnScene00000 = onLogin(p1, param) + FadeOut + 4 PlayCutScene (two branches on `IsWarriorOfLight()`, both 4 cuts) + FadeIn + zone BGM.<br>- OnScene00001 = SystemTalk + SelectControlMode + HowTo(MOVE_AND_CAMERA) + 2 SystemTalk.<br>- OnScene00010 / 00020 = EndEventRollback (range pull-back).<br>- OnScene00030 = onQuestAccepted.<br>- OnScene00040 = onLogin only.<br>- onLogin enables the "before first quest" outside ranges when `p2 <= OPENING_SEQ_1`, and otherwise calls onQuestAccepted. It always enables the WITHIN_RANGES_ALWAYS ranges. | MEASURED-static |
| E7 | Cutscene ids of scene 0:<br>- Limsa 2, 200, 132, 201 (WoL branch 2, 147, 138, 201).<br>- Gridania 2, 3, 53, 226 / 2, 147, 146, 226.<br>- Ul'dah 2, 186, 139, 187 / 2, 147, 145, 187.<br>(work/e26/ref/opening.md A3; limsa.json flow n=3) | MEASURED-static |
| E8 | Retail start of the opening, from a global capture (Kawari test, clue only): EventStart type 15, arg = territory, then EventPlay scene 0 with params [0] and flags NO_DEFAULT_CAMERA, INVIS_ENPC, CONDITION_CUTSCENE, HIDE_UI, HIDE_HOTBAR, SILENT_ENTER_TERRI_ENV/BGM/SE, DISABLE_SKIP, DISABLE_STEALTH. The TC 7.3 exe bit table (tools/original-client/quests/build_scene_flags.py FLAG_BITS, from work/e26/ref/cutscene.md §3) has every one of these names. Their OR is exactly **0x4BAC05** (recomputed: 0x1+0x4+0x400+0x800+0x2000+0x8000+0x10000+0x20000+0x80000+0x400000). The bit values are MEASURED-static. That retail sends this set to TC 7.3 is INFERRED. | INFERRED (bits MEASURED-static) |
| E9 | Sapphire keeps a persisted per-character `m_openingSequence` (R10 sapphire `world/Actor/Player.cpp:1279-1286`). It sets the sequence to 2 on the first-quest accept (opening.md A11). Only Gridania replays opening scene 30 as a nested event after that accept (ManFst001.cpp:71-72). OPENING_SEQ_0/1/2 = 0/1/2 (opening.md A4; the numbers are INFERRED, L8). | INFERRED (reference) |
| E10 | The client returns a refused or interrupted scene at once with status 0x38/0x39, and EventStart + EventFinish of the stuck handler releases the event lock (live3.md:86). | MEASURED-live |
| E11 | A server-initiated type-15 EventStart on 0x130003 + EventPlay scene 30 was played and returned with op 710, then finished (L1, test aid evopen at 458.8 s; opening-talk-diagnosis.md:208). | MEASURED-live (accepted; effect unseen) |
| E12 | Every rezone or rescue rezone in an opening zone sends 506 again (docs/original-client-play.md:4499). | MEASURED-live |
| E13 | 65643 scene 11 (cutscene 202) was played on 巴德龍 1002697 with plan [11, 12]. The trial override `confidence: reference, basis override:reference-sapphire` is in data/original-client/quests/trial/scenes/65643.json, written by work/e26/tools/build_quest_trial.py:100-106. The client played cutscene 202 and returned op 710 `[0,0]` after 172 s, then scene 12 (reward) and completion (C:1210-1213, C:1436-1439, live3.md:145). | MEASURED-live |
| E14 | The owner saw the scene-11 cutscene with flags 0: HUD fully visible, where the original hides it (live3.md:146). The front log has no `sceneflags` line for scene 11 (C:1213-1214). The cause, MEASURED-static: `build_scene_flags.py:38,137` iterates **playable.json only**, and 65643 is a trial quest, so the table has no row for it. | MEASURED-live + MEASURED-static |
| E15 | A cutscene scene with 0xC02 (66130 scene 4, cutscene 188, row `ref-sapphire-3.3`) hid the HUD, returned normally and paid the reward (L2:3049; docs/original-client-play.md:4509). That is one sample. Talk scenes under mode-3 0x800 hid the HUD (live3.md:146, 65644 scenes 0/1). | MEASURED-live |
| E16 | 65575. The client Lua `IsAcceptEvent` is true at SEQ_FINISH for ACTOR1 1001140 繆恩, EOBJECT0 2001659 and EOBJECT1 2001660, but `IsAnnounce` is true for ACTOR1 only (data/story/scenes/65575.json hooks). The scene doc places scene 4 (cutscene 29) on EObj 2001659 by `order-dp` alignment (INFERRED by the generator), with `completesStep: false` (data/original-client/quests/scenes/65575.json). 2001659 exists only as a Level row, `levelOnlyEobjs` (data/original-client/npcs/183.json). The front does not place it (work/e26/plan/live-limsa-gridania.md:142). | MEASURED-static |
| E17 | Sapphire ManFst001 `onTalk(ACTOR1) -> Scene00004` (flags FADE_OUT\|HIDE_HOTBAR\|CONDITION_CUTSCENE\|HIDE_UI = 0x2C02), and `Scene00004Return -> Scene00005` (local jsonl records ManFst001:onTalk:103, :Scene00004:75, :Scene00004Return:80). This is the same shape as ManSea001 Actor2 -> 11 -> 12, which was played live (E13). The scene doc's `sapphireReferenceChain` holds `"4": [5]`. | INFERRED (reference) + MEASURED-static chain |
| E18 | Live3 result for 65575: talk to 繆恩 1001140 in 183 played plan [5] only, the reward window appeared at once, and there was no cutscene (live3.md:157). | MEASURED-live |

---

## 1. Part A: opening director (arrival cutscenes in 181/182/183)

### A1. Packets

| Dir | Opcode | Layout (payload after the 0x10 IPC header) | Values here | Label |
|---|---|---|---|---|
| C->S | 506 EnterTerritory | +0 handler u32, +4 4 B pad (8 B) | 0x130001 / 0x130002 / 0x130003 | MEASURED-live (E1-E3) |
| S->C | 721 EventStart | +0 target u64, +8 handler u32, +0xC type u8, +0xD flags u8, +0xE pad u16, +0x10 arg u32, +0x14 pad (24 B) (event_packets.py:75-79) | target = player entity (0x10000002 in C), type 15, flags 0, arg = territory id (181/182/183) | First 16 B MEASURED-live (C:337). The logged hex ends at +0x10, so the arg bytes of the EventStart are not in the log. arg = territory is INFERRED from the code (`unhandled_start_step` shares one arg, event_flow.py:603-624) and from the EventFinish arg 0xb5 (MEASURED) |
| S->C | EventPlay family (2 params: op 502, 40 B) | +0 target u64, +8 handler, +0xC scene u16, +0x10 flags u64, +0x18 count u8, +0x1C params u32[] (event_packets.py:82-92) | scene 0: flags `OF_OPENING_SCENE0_FLAGS` (default 0x4BAC05), params [seq] = [0]. scene 1: flags `OF_OPENING_SCENE1_FLAGS` (default 0), params []. scene 40: flags 0, params [seq]. scene 30: flags 0, params [2] | layout MEASURED-live (C:1213 scene 0x0b on op 502); values INFERRED |
| C->S | 710 (<=2 params, 16 B) / 486 (<=4, 24 B) EventReturn | +0 handler u32, +4 scene u16, +6 status u8, +7 count u8, +8 params u32[] | status 0 = played; 0x32 = in-scene "no" (C, live3.md:143); 0x38/0x39 = refused/interrupted (E10) | MEASURED-live |
| S->C | 177 EventFinish | +0 handler u32, +4 type u8, +5 result u8, +6 pad, +8 arg u32 (16 B) | same handler, type 15, result 1, arg = territory | MEASURED-live (C:338) |
| S->C | 792 Conditions | 16 B, byte0 0 after the last finish (existing `_conditions_release`) | unchanged | MEASURED-live (C:339) |
| C->S | 364 OutsideRange / 434 WithinRange | +0 arg u32, +4 handler u32, +8 pos 3×f32, +0x14 pad (24 B) (event_packets.py:153-154, 180-182) | expected after onLogin has run, on handler 0x13000x | layout INFERRED; never seen in a log |

Vectors for the switch-off byte-identity test:
- EventStart: compare the first 16 B against C:337, `0200001000000000 01001300 0f00 0000`. Build the full 24 B with `ep.event_start(0x10000002, 0x130001, 15, 0, 181)` and pin it as the reference value.
- EventFinish: compare the full 16 B against C:338, `01001300 0f01 0000 b5000000 00000000`.

### A2. Opening sequence state (rules host = persistence, front = decision)

The opening sequence is `seq` (0/1/2, INFERRED values from E9):
- `2` when the city's first quest (opening json `firstQuest.questId`: 65643 Limsa, 65575 Gridania, 66130 Ul'dah) is active or completed in the mirror.
- otherwise `1` when the opening row (1245185/6/7) is in the career's `openingSeen` set.
- otherwise `0`.

Rules host additions (.NET):
1. `src/Reimagined.Runs/ClientQuests.cs`, `ClientQuestLog`: add a new property `SortedSet<int>? OpeningSeen` with `[JsonIgnore(WhenWritingNull)]`. Old saves load unchanged, and saves without the bit keep their bytes.
2. `RunService` (next to Attune in RunService.Travel.cs:17): add `MarkOpeningSeen(Operation op, int openingRow)`. It is idempotent and accepts only 1245185..1245187. It returns `(accepted, reason)`.
3. `QuestHost.cs` contract comment, and a dispatch next to `aetheryte-op`:
   - front -> rules `{"type":"opening-op","ctx":n,"op":"seen","opening":1245185}`
   - rules -> front `{"type":"opening-result","ctx":n,"op":"seen","opening":1245185,"accepted":true}`
   - A refusal is `accepted:false` with `reason` `unknown-opening` or `no-character`. It is never an exception.
4. `quest-state` (QuestHost.cs:54): add `openingSeen = s.OpeningSeen` only when it is non-null and non-empty (WhenWritingNull). Every existing quest-state byte stays the same for careers without the bit.
5. Switch on the rules side: none. The op is harmless when the front never sends it.
6. Nothing changes in OpeningData.cs, `OpeningSelect` or `OpeningExitOnAccept`.

Front (Python):
1. `event_flow.QuestMirror.apply_sync` (event_flow.py:262-269): add `self.opening_seen = {int(x) for x in m.get('openingSeen', [])}` (default an empty set).
2. A new value `auto` in `OPENING_ENTER_MODES` (event_flow.py:585). `opening_enter_mode()` already returns unknown values as `off`, so `auto` is added to the tuple. The route at event_flow.py:1270 becomes `mode in ('scene40', 'scene0', 'auto')`.
3. `_opening_enter(d, 'auto', terr)` builds the plan with the new helper `opening_plan(seq)`:
   - seq 0: `[{scene 0, flags OF_OPENING_SCENE0_FLAGS (0x4BAC05), params [0]}, {scene 1, flags OF_OPENING_SCENE1_FLAGS (0), params []}]`
   - seq 1: `[{scene 40, flags 0, params [1]}]`
   - seq 2: `[{scene 40, flags 0, params [2]}]`
   The existing `scene40` / `scene0` modes are unchanged, so tests pin them.
4. Session-local guard: `EventFlow` does not survive a zone change (bridge `_events_reset`), so the bridge object keeps `self.opening_played = set()` of opening rows for this connection. Within one login a rescue rezone in the opening zone therefore plays scene 40 [1], even when the rules host did not persist (E12).

### A3. State machine (handler 0x13000x, mode `auto`)

```
506(handler H, territory T)        [T in 181/182/183 and H>>16 == 0x13]
  mirror not synced yet ------------------> today's `arg` answer (EventStart+EventFinish, arg T), note "opening: no quest-state yet"
  H already open ------------------------> finish old session (result 0) first (existing code, event_flow.py:1295-1297)
  seq = f(mirror, opening_played)
  EventStart(type 15, arg T) + EventPlay(first planned scene)          -> state PLAYING(scene)
PLAYING(0):
  return status 0 -> rules opening-op seen; add H to opening_played; EventPlay scene 1   -> PLAYING(1)
  return status 0x38/0x39 (refused) -> EventFinish(result 1, arg T); NOT marked seen      -> DONE   (E10)
  no return for OF_OPENING_TIMEOUT_S (default 1800) -> EventFinish result 0, note         -> DONE
PLAYING(1) / PLAYING(40) / PLAYING(30):
  any return -> EventFinish(type 15, result 1, arg T) + 792 release                        -> DONE
first-quest accept quest-result accepted (only OF_OPENING_ACCEPT30=type15):
  in the opening zone, after the quest event's EventFinish: EventStart(type 15, arg T) + EventPlay scene 30 [2]; return -> EventFinish
OutsideRange/WithinRange start on H (364/434):
  default: existing safety net (EventStart type 11/10 + EventFinish), plus the note "opening range <arg>"
  OF_OPENING_RANGES=scene: 364 -> scene 20 []; 434 -> scene 10 [arg]; return -> EventFinish     (INFERRED, opening.md A6)
```

Hooks:
- **World hold and watchdog.** A plain `Session('Opening')` has no `run`, so it gets no hold and no hard limit. Two predicates must be extended, because they are separate code:
  - `using_cutscene_hold` (event_flow.py:769-776) iterates `run` only. The bridge (bridge_front.py:915-928) uses it for `scene on` / `scene off`.
  - `_cur_is_cutscene` (event_flow.py:782-784) is used by `waiting_scene_return` and by `expire()` (:786-797) for the 150 s note and the 1800 s hard limit.
  - Add the same clause to both: `or (s.kind == 'Opening' and s.waiting == 'return' and s.cur and s.cur.get('scene') == 0)`.
  - No monsters exist in the opening zones, so the hold matters only for the rules tick.
- **Status handling.** A non-zero return status already finishes any session in `on_scene_return` (event_flow.py:851-856, E21 rule). For the opening this covers 0x38/0x39 (E10): nothing more is needed, and "not marked seen" follows because the mark is only added on the zero-status path below.
- **Rules op.**
  - Where: in the plain-session return path `_on_return` (event_flow.py:1063). When `s.kind == 'Opening'`, `s.cur['scene'] == 0` and the status was 0, it appends `{'type':'opening-op','op':'seen','opening':H}` to `step.rules`.
  - No wait: the message is not sent via `_rules`. It goes straight into `step.rules` with a ctx from `self._ctx`, so the session does not enter `waiting='rules'` and the next EventPlay is not held.
  - Answer: a new `r_opening_result` in bridge_front.py (next to `r_travel_result`, :1502) only logs. A refusal only logs.
- **Host dispatch.** Add `"opening-op"` to the `case "quest-op" or "shop-op" or "aetheryte-op":` dispatch at Program.cs:776, with the QuestHost handler beside the attune handler.
- **Save bytes.** Do not add a positional parameter to `QuestSnapshot` (ClientQuests.cs). Follow the `TradeDone` pattern (ClientQuests.cs, QuestOutcome): an optional `init` property with `JsonIgnore(WhenWritingNull)`. In the anonymous quest-state object (QuestHost.cs:54), write `openingSeen` only when non-empty. One way is to build a second anonymous shape when the set is non-empty, so existing receipts and answers keep their bytes.
- **Escape.** `travel evfinish` stays as before.

### A4. Variants (each one value)

| Switch | Default in Play-Trial | Values | Evidence |
|---|---|---|---|
| `OF_OPENING_ENTER` | `auto` (INFERRED) | `arg` = today's MEASURED-live bytes (**the one-line off switch**); `off` = arg 0; `scene0` / `scene40` = the old fixed test modes | E1-E5, E8 |
| `OF_OPENING_SCENE0_FLAGS` | 0x4BAC05 | any int, for example 0xC02 (the cutscene class value MEASURED once, E15) or 0 | E8 |
| `OF_OPENING_SCENE1_FLAGS` (exists) | 0 | 0x2001 (Sapphire, opening.md §5) | INFERRED |
| `OF_OPENING_SCENE1` | `1` | `0` = scene 0 only, then finish | OPEN whether the client needs scene 1 from the server or runs it itself |
| `OF_OPENING_ACCEPT30` | `off` | `type15` = play scene 30 after the first-quest accept (E11 shows the client accepts it) | E9 (Sapphire does it for Gridania only) |
| `OF_OPENING_RANGES` | `off` (safety net) | `scene` = serve scene 20 / 10 | E6; 364/434 never seen live |
| `OF_OPENING_TIMEOUT_S` | 1800 | 0 = no hard limit | implementation choice |

Risk to watch: onLogin(p2 <= 1) enables the "closed" outside ranges. With the safety net only, the client gets Start+Finish on a 364. Whether it then still lets the player leave the circle is OPEN. It cannot lock the player: E10 shows Start+Finish releases.

---

## 2. Part B: hand-in cutscene chained before the receiver's reward scene

### B1. Rule (data-driven, no per-quest code)

The front adds a predecessor scene P in front of the head scene H of a SceneRun interaction I when all of these hold:
- I is completing (`completesStep`) on an NPC (`listenerKind` npc).
- The scene doc's `sapphireReferenceChain[P]` contains H.
- P `isCutscene`.
- P sits in a different interaction J whose `listenerKind` is `eobj` and whose `completesStep` is false.
- P is not already in I.

The augmented interaction gets:
- `playPlan` `[{scene P, playAfter None}, {scene H, playAfter P, when any}, ...rest]`
- `scenes` = [P's scene dict] + I.scenes
- `hasCutscene` true

The source scene doc on disk is not edited.

The augment is done at runtime rather than through `work/lane-scenes/build_scenes.py` OVERRIDES (:146-150) for two reasons:
- It keeps a one-line switch back to the MEASURED-live [5] behaviour.
- build_scenes.py is a lane and Codex builder.

The same shape exists as a build-time override for 66130: ManWil001 Actor1 -> [4, 5] on 莫莫蒂. It played live with 0xC02 on the cutscene scene (E15). That is the second measured case of "cutscene then reward on the receiver".

Quests that match today (scan of data/original-client/quests/scenes/*.json over the 521 quests in work/e27/lanes/arr-quest-status-v2.json, MEASURED-static):

| quest | P (seq, actor) | H (seq, actor) | status v2 | definition source |
|---|---|---|---|---|
| 65575 歡迎來到森林之都 | 4, cutscene 29 (255, EObj 2001659) | 5 reward (255, 繆恩 1001140) | playable-untested (in playable.json) | data/original-client/quests/playable.json |
| 65643 歡迎來到海洋之都 | 11, cutscene 202 (1, EObj 2001680) | 12 reward (255, 巴德龍 1002697) | needs-live-measurement; trial file already does this (E13) | data/original-client/quests/trial/65643.json |
| 66043 海都與沙都 | 44, cutscenes 75/158 (255, EObj 2001687) | 45 reward (255, 1001821) | waiting-capability:eobj-interact | not in playable.json; definitions-e25d.json |

66058 (5 -> 6) matched the chain but P is on an NPC in another sequence, so it is excluded.

### B2. Front change

- NEW `work/original-client-run/scene_chain.py`:
  - `on()` reads `OF_QUEST_SCENE_CHAIN` on every call: `1` = rule B1, unset or `0` = off.
  - `augment(quest_id, interaction, docs)` returns a copy or the same object.
  - `augment` reads the chain from the SceneDocs entry, so no EventFlow attribute is touched.
- HOOK, one line in `EventFlow._scene_begin` before `table_flags` (event_flow.py:690):
  `it = scnc.augment(s.ctx['quest'], it, getattr(self, 'scene_docs', None)) if (scnc is not None and scnc.on()) else it`
  - Use a guarded import, as with `sft`.
  - The `getattr` keeps `test_codex_cutscene.py`, which builds the flow with `__new__`, working. See the critique in work/e26/specs/cutscene-flags-arrival.md:205.
- The rules host is untouched:
  - The completion op is still sent by scene_flow on the reward scene H (the same path that was MEASURED-live for 65643 [11, 12], C:1439-1515).
  - The cutscene P sends no rules op, because its role is `cutscene`.
  - World hold and watchdog follow from `isCutscene` on P (C:1211, :1399).
- Flags: P's row (65575/4 = 0x2C02 `ref-sapphire-3.3`) is applied once Part C lets rows apply regardless of `reachable`.

### B3. Variants

| `OF_QUEST_SCENE_CHAIN` | effect | label |
|---|---|---|
| `1` (Play-Trial default) | rule B1 | INFERRED (reference chain + the measured 65643 analogue) |
| `0` / unset | today: 65575 plays [5] only (MEASURED-live E18) | MEASURED-live |
| `eobj` | do not chain. Leave scene 4 to the event-object route (`OF_QUEST_EOBJ=1` + `OF_QUEST_EOBJ_SPAWN=1`, station_flow). This needs 2001659 to be spawned from `levelOnlyEobjs`, which station_flow does not read today (live-limsa-gridania.md:142). | OPEN |

---

## 3. Part C: scene-flag rows for every scene doc, and a runtime default for cutscenes

### C1. Gap (MEASURED-static, computed in this session)

The method:
- For each of the 521 quests in arr-quest-status-v2.json, take the scene doc in this order: the lane `sceneMapFile` if the file exists, otherwise `scenes/<id>.json`, otherwise `trial/scenes/<id>.json`. This lookup order differs from the front's (trial first). The count is unaffected, because only 65643 has a trial doc.
- None of the 29 lane `sceneMapFile` paths exist on disk yet, so every quest fell back to `scenes/`. Seq and actor columns are therefore pre-override; 65643/11 shows EObj 2001680, for example.
- Count the `isCutscene` scenes that have no (quest, scene) row.

The result:
- **74 quests / 144 cutscene scenes have no row.** The plan's estimate was 68. 71 quests remain after removing out-of-scope 66060, 66572 and 66672.
- **0 of them are in playable.json.**
- The 84 existing rows cover 30 quests, all from playable.json (`build_scene_flags.py:38,137`).

Data noise the builder must tolerate:
- 65584 scene 3 has a `cutscenes` entry that is a define dict (`NQ_POINT_001`), not an id.
- 65748/15 and 66047/7, /9, /11 contain `null` ids.

### C2. Builder change (`tools/original-client/quests/build_scene_flags.py`)

1. Quest set = playable.json ∪ trial/*.json ∪ every quest with a scene doc in `scenes/`. Rows of quests outside playable.json carry `questNotPlayable: true`.
2. **`reachable` / `reachableBy` keep their current meaning**: the default route over playable.json with default switches. Modes 1-3 read only `reachable`, so they stay byte-identical, and every existing check in test_scene_flag_table.py keeps passing. Those checks include :161-164 (65575/4 not applied under mode 1, play flags 0), :239 (falls back to 0xC01), and :216-217 (each reachable row is in a `scene_interaction` plan).
3. New optional field `reachableVia`, a list of tokens:
   - `trial`: played by the trial scene map (trial/scenes first for trial ids).
   - `chain`: played after the Part B augment.
   - `lane`: the lane `sceneMapFile`, once it exists.
   - Only mode 4 reads it.
4. 65643/11 gets value 0xC02 from `ManSea001:Scene00011` (FADE_OUT\|CONDITION_CUTSCENE\|HIDE_UI), source `ref-sapphire-3.3`, `reachable: false`, `reachableVia: ['trial']`. 65575/4 keeps `reachable: false` and gains `reachableVia: ['chain']`.
5. Test edits. In test_scene_flag_table.py:203-213, restrict `cut_rows` and the counts comparison to rows without `questNotPlayable`, so `len(cut_rows) == len(CUT_KEYS)` (CUT_KEYS = playable.json cutscene scenes) still holds. Also add `counts.cutsceneRowsAll` for the full set.
4. Unscripted cutscenes keep 0xC02 `ref-majority-default`. Non-int cutscene ids are written as given, and never crash.
5. `--check` adds two checks:
   - Every `isCutscene` scene of every loaded doc has a row.
   - The counts block is recomputed.
6. Update `test_scene_flag_table.py:214` SPEC (rows=36, quests=30, reachable=29). That line is INFO only, but the `counts` agreement check (:207-213) must still pass after the rebuild.

### C3. Runtime (`work/original-client-run/scene_flag_table.py`)

`OF_QUEST_SCENE_FLAGS=4` is a new mode, a superset of mode 3. Modes 0-3 are byte-identical to today.

Every mode-3 site must also accept 4. Grep these over the front (non-test) files; these are all of them:
- `mode()` mapping `{'1','2','3'}` at scene_flag_table.py:~59: add `'4': 4`.
- `elif m == 3 and talk_scene(sd)` at scene_flag_table.py:109: becomes `m >= 3`.
- `if mode() != 3 or role not in INTRO_TALK_ROLES` in `talk_flag_intro`, scene_flag_table.py:133: becomes `mode() < 3`. This is the intro path that hid the HUD on 65644 (E15). Losing it would silently undo a measured result.
- `if m == 3:` in `describe()`, scene_flag_table.py:151: becomes `m >= 3`.
- bridge_front.py:837 tests `sft.mode()` for truth only, so it needs no change.

Mode 4 adds:
- Everything mode 3 does: cutscene rows + the talk rule (MEASURED-live HUD hide, E15).
- In `applies(row, 4)`, class `cutscene` rows apply when `reachable` **or** `reachableVia` is non-empty. They also apply when the scene is in the interaction actually being played, which covers lane quests whose doc is not built yet. The row is still never applied for sources `ref-literal-or-composite` / `ref-conflict`, or for a null value.
- **Runtime default.** An `isCutscene` scene in the interaction actually played that has no applied row gets `OF_QUEST_CUTSCENE_DEFAULT`. The default value is 0xC02, and the only accepted values are 0, 0xC01, 0xC02 and 0x2C02; anything else becomes 0xC02 with a note. The log line is `sceneflags: quest Q scene S runtime cutscene default 0xc02 (no table row)`.
- `describe()` reports mode 4.

### C4. Variants

| Switch | Play-Trial | Alternative | Label |
|---|---|---|---|
| `OF_QUEST_SCENE_FLAGS` | `4` | `3` = previous trial stage; `1` = cutscene rows only (old Play-Trial); `0` = flags 0 | Mode 4 rests on MEASURED-live single samples (0xC02 cutscene, 0x800 talk); its use on every other scene is INFERRED |
| `OF_QUEST_CUTSCENE_DEFAULT` | 0xC02 | 0x2C02 (also hides the hotbar), 0 | INFERRED |

---

## 4. Quest-definition fields

- Nothing new in playable.json, trial/*.json or definitions:
  - Part B reads the existing `sapphireReferenceChain`, `listenerKind`, `completesStep` and `isCutscene`.
  - Part A reads the existing `data/story/opening/<city>.json` `openingRow`, `firstQuest.questId` and `firstQuest.territory`.
- scene-flags.json rows gain one optional field, `questNotPlayable: bool`.

## 5. Play-Trial.cmd lines (proposed)

Each line is an `if not defined` default, so setting the variable in PowerShell before the launch turns it off:

```
if not defined OF_OPENING_ENTER set OF_OPENING_ENTER=auto
if not defined OF_QUEST_SCENE_CHAIN set OF_QUEST_SCENE_CHAIN=1
if not defined OF_TRIAL_SCENE_FLAGS set OF_TRIAL_SCENE_FLAGS=4
```

The last line works through the existing `if defined OF_TRIAL_SCENE_FLAGS set OF_QUEST_SCENE_FLAGS=%OF_TRIAL_SCENE_FLAGS%` (Play-Trial.cmd:10). Put it before that line.

Play-Original.cmd is unchanged: `OF_OPENING_ENTER` unset still means `arg`, the chain is off and the flag mode is 0.

The rules host needs no switch. The `opening-op` it answers is sent only in mode `auto`.

## 6. Proposed lines for work/e28/live-checklist.md

- INFERRED opening (OF_OPENING_ENTER=auto): new character in 181/182/183. Do 4 arrival cutscenes play, then the tutorial text and control-mode window, then can you move? Relog in the zone: is there no replay? Alternative: `$env:OF_OPENING_ENTER='arg'` (today's), or `$env:OF_OPENING_SCENE0_FLAGS='0xC02'`, or `$env:OF_OPENING_SCENE1='0'`. Recovery: if stuck in an event, `travel evfinish` from the control file.
- INFERRED opening ranges: after the opening, walk out of the start circle before accepting the first quest. Are you pulled back or let through? The log should show op 364 on 0x13000x. Alternative: `$env:OF_OPENING_RANGES='scene'`.
- INFERRED 65575 hand-in (OF_QUEST_SCENE_CHAIN=1): talk to 繆恩. Does cutscene 29 play with the HUD and hotbar hidden (0x2C02), then the reward window? Alternative: `$env:OF_QUEST_SCENE_CHAIN='0'` (reward only, MEASURED) or `eobj`.
- INFERRED cutscene default (OF_QUEST_SCENE_FLAGS=4): 65643 report at 巴德龍. Does scene 11 hide the HUD, and does the screen come back after FADE_OUT? Alternative: `$env:OF_TRIAL_SCENE_FLAGS='3'` or `$env:OF_QUEST_CUTSCENE_DEFAULT='0'`.

## 7. Offline tests to write (temp save dirs, ephemeral loopback ports only)

Python:
- `work/original-client-run/test_opening_director.py`:
  1. Mode `arg` and unset: the 506 answer is byte-identical to the C:337-338 vectors (arg 0xb5) for 0x130001 / 181, and to the same vectors with 0x130002 / 183 and 0x130003 / 182.
  2. `auto` + seq 0: EventStart type 15 arg T, then EventPlay scene 0 with flags 0x4BAC05 and params [0], and no EventFinish. A return with status 0 gives one `opening-op seen` rules message and EventPlay scene 1 (flags from the env). Its return gives EventFinish (type 15, result 1, arg T), the 792 release and nothing else open.
  3. Status 0x39 on scene 0: EventFinish, no rules message, the row is not in `opening_played`.
  4. seq 1 (`openingSeen` in quest-state) and seq 2 (first quest active, and separately completed): EventPlay scene 40 params [1] / [2], and EventFinish after the return.
  5. A second 506 in the same connection after scene 0 completed: scene 40 [1] even with no `openingSeen` from the rules (session guard).
  6. Mirror not synced: today's `arg` answer and a note.
  7. Hold and watchdog: `using_cutscene_hold()` is true during scene 0 and false during scene 1/40. `expire()` past `OF_OPENING_TIMEOUT_S` finishes with result 0.
  8. `OF_OPENING_SCENE1=0`: finish after scene 0. `OF_OPENING_ACCEPT30=type15`: after a first-quest accept result, EventStart type 15 + scene 30 [2]. `OF_OPENING_RANGES=scene`: 364 gives scene 20 and 434 gives scene 10 [arg]. Default: the safety-net bytes.
  9. Unknown `OF_OPENING_ENTER` value: `off` (existing rule).
- `work/original-client-run/test_scene_chain.py`:
  1. Off: `augment` returns the same object, and the 65575 Talk on 1001140 plays [5] (byte-identical).
  2. On: 65575 plays [4, 5]. Scene 4 carries the table flags (0x2C02 under mode 4). Hold is on during 4. Return [0, 0] of 4 gives EventPlay 5. The completion rule fires only after the scene-5 return. There is exactly one EventFinish.
  3. 66043 on 1001821 gives [44, 45]. 66058 is unchanged.
  4. `test_codex_cutscene.py` still passes (flow built with `__new__`).
- `test_scene_flag_table.py` additions:
  - Mode 4: 65643/11 sends 0xC02 through the trial interaction. 65575/4 (row reachable false) sends 0x2C02 when played. An un-rowed cutscene scene in a synthetic doc sends `OF_QUEST_CUTSCENE_DEFAULT`.
  - Modes 0-3 are unchanged for every row.
  - A bad default value gives 0xC02 and a note.
- `tools/original-client/quests/build_scene_flags.py --check` passes after the rebuild. The row count rises from 84 to about 84 + 144 + 65643 rows, and coverage has no gap.

.NET:
- Add `src/Reimagined.OriginalFront/OpeningSeenChecks.cs`, called with one line from the self-test after the E26-opening block. It uses Bridge Load/Handle/Drain only. It checks:
  - `opening-op seen 1245185` is accepted, and the next quest-state contains `openingSeen:[1245185]`.
  - Repeating it is idempotent.
  - `1245200` is refused `unknown-opening`.
  - A career without the bit has a byte-identical quest-state (no `openingSeen` key) and a byte-identical save.
  - Reload from a temp save dir keeps the bit.
- Rebuild with `sh work/original-front-build.sh`. Fast tier: `sh work/e14/run-suites.sh work/e28/w-opening fast`.
- No spawn sources change, so `check_enemy_names.py` is not required.

## 8. Quests unblocked or improved, with definition source

The task text says "blocks 4". Measured against completion, none of these quests is blocked: 65643 and 65575 were completed live (live3.md:145, :157), and 66130 was completed in live2. The capability restores presentation the original has:

| quest / scene | improvement | definition source lane |
|---|---|---|
| Limsa opening (0x130001, 181), before 65643 | arrival cutscenes 2/200/132/201 + tutorial | data/story/opening/limsa.json (no lane) |
| Gridania opening (0x130002, 183), before 65575 | cutscenes 2/3/53/226 + tutorial | data/story/opening/gridania.json |
| Ul'dah opening (0x130003, 182), before 66130 | cutscenes 2/186/139/187 + tutorial | data/story/opening/uldah.json |
| 65575 seq 255 | cutscene 29 at 繆恩 | playable.json |
| 65643 seq 255 | scene 11 with the HUD hidden | trial/65643.json (needs-live-measurement) |
| 66043 seq 255 | cutscene 44 before the reward | `definitionLane` null in arr-quest-status-v2.json (state waiting-capability:eobj-interact) |
| the other quests with an un-rowed cutscene (§C1: 74 total, minus 65643, 66043 and the 3 out-of-scope) | a flag row, and a correct HUD state once the quest becomes playable | arr-quest-status-v2.json `definitionLane`, counted over the 69 listed ones: null 20, gap-cap-2 7, gap-data-5 5, gap-cap-1 4, gap-data-3 4, gap-order-3 3, msq-c / gap-order-5 / gap-cap-3 / gap-data-4 2 each, single quests in class-LNC/CNJ/PGL, job-SCH/WAR/PLD/MNK/DRG/BLM/WHM/BRD, msq2x-24-25, msq2x-255, gap-data-6/2/1, gap-order-4, gap-unlock-1 |

## 9. Open items

- Whether the TC client accepts 0x4BAC05 on opening scene 0 and plays 4 cuts (E8 is a global capture).
- What scene 0 returns, and whether scene 1 must come from the server.
- OPENING_SEQ numeric values (opening.md L8; an exe static check is possible without the client).
- 364/434 on the opening handler: whether they are sent, their arg meaning, and the effect of the safety net.
- Whether Ul'dah and Limsa need scene 30 after the accept (Sapphire: Gridania only).
- 65575 scene 4 really on 繆恩, or on EObj 2001659 (client `IsAcceptEvent` allows both). 0x2C02 versus 0xC02 for that scene.
- Lane `sceneMapFile` docs are not on disk yet. Rebuild scene-flags.json when they land (INTEGRATION-MANIFEST:213).
