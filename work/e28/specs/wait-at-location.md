# Spec: capability `wait-at-location` (E28, implementation-ready)

Status: SPEC ONLY. Written 2026-12-13 from a static read of the tree at HEAD 667a2860, local TC sheets, the live3 logs and the
reference folder (Sapphire sources as clue only). Nothing was built, run or played for this spec. Nothing here proves client behaviour.
Labels: **MEASURED-live** (client log, file:line) / **MEASURED-static** (local data, sheet or code, file:line) / **REFERENCE**
(R10 folder, clue only, every id re-checked locally) / **INFERRED** / **OPEN**.
Paths are repo-relative. Line numbers are as read at HEAD; re-anchor by function name.

---------------------------------------------------------------------------------------------------------------------------
## 0. Verdict and scope correction (read first)

1. **The range path is not this capability's carrier.** The scout entry (work/e28/plan.md:46, work/e28/capabilities.json:61) ties
   `wait-at-location` to range_flow.py / quest-op `range`. The data says otherwise:
   - `data/original-client/quests/range-triggers.json` `counts.stepsByType` = enter-area 10, interact-eobj 1, kill 47, talk 10,
     use-action-at-location 2: **no wait-at-location step has a range row** (MEASURED-static).
   - The wait-at-location listeners of 65591 / 65592 are EObj listener rows with `questUInt8A` = 1 (= event type Talk, carrier 766), and there is no
     listener 5000000 (range) in either quest (MEASURED-static, `data/original-client/quests/class-LNC-DRG.json` `listenerParamsRaw`:
     65591 index 9 = 2000920 seq 4 type 1; 65592 index 0 = 2000977 seq 1 type 1, index 4 = 2000978 seq 5 type 1, index 5 = 2002613 seq 5 type 1).
     Event-type meaning: work/e26/ref/eobj-area.md section 1 table (type 1 = Talk 766; 10/11 = range 434/364).
   - So the step is: **click the 指定地點 event object -> EventAction 等待 cast bar -> scene -> (credit | quest-battle prompt)**.
     range_flow.py and `RunService.QuestRange` stay as they are; a position check survives only as an alternative trigger variant (section 4.2).
2. **EventAction 等待 is in the local sheet and in every one of the 27 quests.** EventAction rows 10/11/12/13 are all named 等待
   (Column0), with Column5 = 2 / 2 / 5 / 10 (MEASURED-static, TC sheet `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd/EventAction`
   via `tools/job_audit/local_excel.read_sheet`; Column5 = cast seconds is INFERRED from SHOR<MIDDLE<LONG and docs/claude/research/05-eobj-range-enpc.md
   "Time 欄"). Each quest's client Lua defines one or two `EVENT_ACTION_WAITING*` constants (MEASURED-static, client-lua-static, e.g.
   `data/original-client/quests/class-LNC-DRG.json:7545` `"EVENT_ACTION_WAITING3_LONG": 13` for 65591). The pure preflight
   `src/Reimagined.Runs/ClassAdvance.cs` already carries exactly these rows as the wait goal's `Action` (65591 13, 65797 10, 65824 12, 66094 11,
   65604 12, 65886 11, 65994 12) - MEASURED-static agreement; ClassAdvance has no caller in `src/`, `tests/` or `work/original-client-run/` (grep `ClassAdvance\.`; disabled preflight, `Find(...,enabled=false)`).
3. **Rules trap.** `QuestRules.Interact` already advances a wait-at-location step (`src/Reimagined.Runs/ClientQuests.cs:378-404`, check
   `src/Reimagined.OriginalFront/Program.cs:4140-4148`). For a wait step that **owns** a quest battle (65591 seq 4 -> 255, 65592 seq 1 -> 2, ...)
   an `interact` would skip the battle, and `BattleResult` (`ClientQuests.cs:446-456`, requires step type `quest-battle`) and
   `StationTrial.BattleEnter` (`src/Reimagined.OriginalFront/StationTrial.cs:69-106`, requires the current or next step to be `quest-battle`)
   both refuse such a step. Section 6 fixes this.
4. **Honest unblock count: wait-at-location alone makes none of the 27 quests playable.** The two token quests also need eobj-interact
   (object placement), quest-battle (the CT 9003 prompt hang, work/e28/live3.md:77-87) and, for 65591, event-enemies; 65592 is `missing-data`
   (QB 55 has no entry, 2002613 has no name / Level row). The other 25 quests count their wait steps under `eobj-interact` (definitions-e25d
   has no `wait-at-location` capability string; only the class-LNC lane emitted it). Section 9 lists all of them with their lanes.

---------------------------------------------------------------------------------------------------------------------------
## 1. Evidence

### 1.1 MEASURED-live (work/original-client-run/logs/play-1797112684-front.log = live3 session B)

| Fact | Evidence |
| --- | --- |
| Clicking a client-placed quest EObj = CT 3 select, then Talk 766 0.36-0.66 s later. CT 3 payload `03000000 <u32 layout id> 01000000 ...` (24 B shown). | front.log:23187 (`03000000b2f43b0001000000...` -> 2001237 instance 3929266), :54681-54682 (`0300000094453e00 01000000` -> 2001582 instance 4081044); work/e28/live3.md:46-53, :80 |
| Talk 766, 16 B: `+0 u32 object (layout instance id), +4 u32 type (1), +8 u32 handler (quest 0x10000+row), +0xc u32 0`. The stele 2001582 had `+0xc = 0xc3180000` (not 0; meaning OPEN). | front.log:23203 `raw=b2f43b0001000000d301010000000000`; live3.md:80 `raw=94453e00010000001f020100000018c3` |
| Our answer to that click (accepted by the client): EventStart 721 payload `b2f43b00 01000000 | d3010100 | 01 00 0000` (target u64 = 0x1_003bf4b2, handler, type 1, flags 0; the logged hex line ends there, so the arg bytes +0x10..+0x17 are not in the log: arg 0 is what event_packets.event_start packs, the client-side value is unlogged); EventPlay 502 `b2f43b0001000000 d3010100 0200 ...` (scene 2); client return 710 `d3010100 0200 00 02 00000000 00000000` (handler, scene 2, status 0, count 2 = quest tail only); UpdateQuest 718 `01000000 d301 02 00 02000000 00001000` (slot 1, quest 0x1d3, seq 2, counter nibble 1). | front.log:23206, :23207, :23222-23223, :23225 |
| Talk 766 was sent and credited while COMBAT was True. | live3.md:52 |
| A quest-battle prompt played on an EObj hangs: the client sends ClientTrigger 9003 (`2b230000 00000000 0a000000 23000000 01000000`) and waits; scene status 0x38 on travel. EventStart+EventFinish for the stuck handler releases the event lock. | live3.md:80-87 |
| C2S 434 (within range) exists and decodes as `arg u32 (= Level row), handler u32, pos 3xf32, pad` (24 B): `4fbe7f00 0d0f0100 6076fe42 d628e541 9efc97c1 00000000` = arg 8371791, handler 0x10f0d, (127.23, 28.64, -19.00). Our reply EventStart target = player entity, type 10; EventFinish `0d0f0100 0a 01 0000 4fbe7f00 00000000`. **The range_flow.py docstring ("never seen in a log") is stale.** | front.log:65135-65143; live3.md:92 |

### 1.2 MEASURED-static (decides the design)

| Fact | Evidence |
| --- | --- |
| 35 wait-at-location steps in 27 quests (scene maps). | `data/original-client/quests/scenes/*.json` interactions with `stepType == "wait-at-location"` (table in section 9) |
| Every trigger object of these steps is an EObj; most are named 指定地點 (also 飛空艇跳板, 沾滿血的豬牙, 篝火, unnamed). | same + EObjName sheet (verbatim) |
| The 指定地點 EObj rows (2000920, 2000977, 2000962, 2001105, 2000951, 2001426, 2001756, 2001349, 2001470, 2004652) have the same value in every EObj column except Data (= quest id) and SgbPath-like Column1 (1626 or 2075) as the two EObjs whose click was MEASURED-live (2001237, 2001582). Sorted Column16 (Target per work/e26/ref/eobj-area.md 3a) is true for all. Unnamed 2002613 differs only in sorted Column14 (false; meaning OPEN). | TC sheet EObj via local_excel (sorted column names Column0..19) |
| 11 primary trigger objects are in **no** placement table but have a definition Level row (placement `level-row`): 2000920 (148), 2000977 (133), 2000978 (152), 2000962 (154), 2001105 (153), 2000951 (153) and the airship landings 2001666 (132), 2001669 (128), 2001670 (128), 2001668 (128), 2001671 (132). 2005112 (65900) is in npcs/145.json (instance 5581446) and 2002423 (66606) in npcs/155.json (instance 4307760); both have no territory/Level row in definitions-e25d, so the builder needs the null-territory rule (section 3). The Shroud class-quest objects 2000919, 2000089, 2000941, 2000947 are missing too: a scan coverage gap of the Black Shroud quest layers, not a wait-specific gap. markers.json of f1f1 has no 3792999. | `data/original-client/npcs/<T>.json` `eobjs[].eobjBaseId`; `state/conversion-cache/territories/f1f1/scene/markers.json` (grep count 0) |
| The other 21 trigger objects are client-placed and their layout instance id equals the definition Level row (e.g. 2001426 instance 3976856 = Level row 3976856). | npcs/141.json etc.; `definitions-e25d.json` targetEobj |
| The 65591 quest-battle prompt (QB 7, scene 98, after scene 10) sits on ACTOR3 = ENpc 1000493, a nameless actor with Talk listeners at seq 3 and 4 that is placed in **no** npcs table. | scenes/65591.json seq 4 interactions; class-LNC-DRG.json defines `ACTOR3: 1000493`, `listenerParamsRaw` index 8, 11 |
| In 10 quests the wait step's object has an empty-handler scene and the quest's prompt was aligned (order-dp/join) to the previous step's NPC; under today's rules that NPC prompt can never enter (BattleEnter needs the next step to be `quest-battle`). | section 9 column "prev-step prompt"; StationTrial.cs:76-78 |
| SceneRun emits `talk` only for a completing interaction; route_quest_eobj rewrites it to `interact`; a quest-battle prompt Yes emits `battle-enter` and stops. Wait objects' interactions are all `completesStep: false` in the scene maps, so today nothing ever credits a wait step. | `work/original-client-run/scene_flow.py:238-247, :277-279`; `station_flow.py:481-536` |
| Front capability sets: `SUPPORTED_CAPABILITIES` (event_flow.py:376) must equal `QuestCatalog.FrontServedCapabilities` (ClientQuests.cs:105). Trial capabilities are waived per session in memory (station_flow.apply :199-246, `CAP_TOKEN` :66). | code |

### 1.3 REFERENCE (Sapphire, R10 `modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoW/ARC/`; ids re-checked locally)

| Script (= local quest) | What it does with the 指定地點 object | Local agreement |
| --- | --- | --- |
| ClsArc003.cpp (65604, Eobject8 = 2000962) | `onTalk` at Seq4 -> Scene27 -> Scene28 (Yes/No quest battle) -> setSeq(Seq5) | local `sapphireReferenceChain {"27": [28]}`; local map instead binds the object to scene 29 and 28 to NPC 1000204 at seq 3 (order-dp) - **conflict, variant** |
| ClsArc004.cpp (65606, Eobject3 = 2001105) | `onTalk` -> `eventActionStart(0x0A)` -> Scene13 (flags SET_EOBJ_BASE\|HIDE_HOTBAR\|INVIS_EOBJ) -> setSeq(Seq4); the quest battle comes later from Scene16 | local define `EVENT_ACTION_WAITING: 10`; local map puts prompt 16 inside the object's seq-3 plan (order-dp) - **conflict, variant** |
| ClsArc005.cpp (65607, Eobject0 = 2000951) | `onTalk` -> `eventActionStart(0x0A)` -> Scene4 -> Scene5 (SET_EOBJ_BASE\|HIDE_HOTBAR\|INVIS_EOBJ) -> notice -> setSeq(Seq4) | local define `EVENT_ACTION_WAITING: 10`, local object head scene 4 - agrees |
| world/Event/EventDefs.h | INVIS_EOBJ 0x8, HIDE_HOTBAR 0x2000, SET_EOBJ_BASE 0xF8400EF3 | flag values clue only |
| EventAction cast packets (via docs/claude/research/05-eobj-range-enpc.md "讀條") | start ActorControl cat 3 {1, row, 0x4000004E}; finish cat 3 {0, row}; interrupt cat 0x0F {0x219, 4, row} then cat 0x8A {event id} then EventFinish | already coded as INFERRED in station_flow.py:69-72, :554-556 |

---------------------------------------------------------------------------------------------------------------------------
## 2. Packets

All opcodes and layouts below are the ones already in `work/original-client-run/event_packets.py` / `e3_exp.py`; nothing new is invented.

### 2.1 Client -> server

| Packet | Layout | Status |
| --- | --- | --- |
| ClientTrigger 119, cmd 3 (select) | `+0 u32 3, +4 u32 object id, +8 u32 type (1 = layout), ...` | MEASURED-live (front.log:23187). Never used to route (select-only carrier stays a TEST AID). |
| Talk 766 (16 B) | `+0 u64 target (low u32 = layout instance id or entity id, byte 4 = type), +8 u32 handler, +0xc u32 (0; 0xc3180000 once)` | MEASURED-live for client-placed EObjs. For a server-spawned EObj the target form (entity id, type 0?) is **OPEN** (never clicked live: work/e26/specs/wp-handover-eobj.md 0.1 last row). |
| EventReturn 710 / 486 / 702 (16/24/40 B) | `+0 u32 handler, +4 u16 scene, +6 u8 status, +7 u8 count, +8 u32 params[]`, last two params = quest tail | MEASURED-live (front.log:23222). Prompt Yes = `[1, ...]` INFERRED from scene_flow (live: hang, never answered). |
| ClientTrigger 9003 | `2b230000 00000000 0a000000 23000000 01000000` during a quest-battle prompt | MEASURED-live (live3.md:82). Owned by the quest-battle capability, not here. |
| 434 within range (24 B) | `+0 arg u32, +4 handler u32, +8 pos 3xf32` | MEASURED-live (front.log:65135-65137). Not expected for these steps (no range listener); if one arrives for a wait quest it is only logged. |
| UpdatePosition 911 | position used by the `near` trigger variant | existing |

### 2.2 Server -> client (in order for one wait interaction)

| # | Packet | Payload for 65591 seq 4 (example) | Status |
| --- | --- | --- | --- |
| 0 | ObjectSpawn 786 (64 B), only for an object in no placement table | `+0 u8 index, +1 u8 kind 7 (EventObj), +2 u8 targetable-byte 0, +3 u8 hidden 0, +4 u32 base 2000920, +8 u32 entity id, +0xc u32 layout id 3792999, +0x10 u32 event id 65591 (0x10037), +0x14 u32 owner 0xE0000000, +0x18 u32 gimmick 0, +0x1c f32 radius 1.0, +0x22 u16 rotation 0, +0x2c u32 arg1 0, arg2 0, +0x34 3xf32 (267.584, -0.583, -253.827)` | layout MEASURED-static (event_packets.py:126-134); byte 2 = 0 and event id = quest id INFERRED (station_flow.py:303-351 doc) |
| 1 | EventStart 721 (24 B) | `+0 u64 target (the Talk target echoed), +8 u32 handler 0x10037, +0xc u8 type 1, +0xd u8 flags 0, +0x10 u32 arg 0` | MEASURED-live shape for +0..+0xf (front.log:23206); +0x10 arg not in the logged line |
| 2 | ActorControl 921 (24 B) cast start | `+0 u16 cat 3, +4 p1 1, +8 p2 13 (EventAction row), +0xc p3 0x4000004E, +0x10 p4 0, +0x14 0` | INFERRED (REFERENCE Sapphire); never sent live (OF_QUEST_EOBJ_CAST untried, live3.md:203) |
| 3 | after Column5 seconds (10 s): ActorControl 921 cast end | `cat 3, p1 0, p2 13` | INFERRED |
| 4 | EventPlay 502.. (40 B with 0 params) | `+0 u64 target, +8 handler, +0xc u16 scene 8, +0x10 u64 flags, +0x18 u8 count 0` | MEASURED-live shape |
| 5 | (per plan) EventPlay scene 10, then scene 98 (prompt) after each return | same | scene numbers client-lua-static; chaining INFERRED |
| 6a | credit variant: after the last return, UpdateQuest 718 from the rules result | `+0 u8 slot, +4 quest_entry(quest, seq, flags, ..., vars[6])` (event_packets.py:247-274) | MEASURED-live shape |
| 6b | battle variant: prompt Yes -> the quest-battle capability takes over (EventFinish now, then its own entry packets) | - | owned by quest-battle |
| 7 | EventFinish 177 (16 B) | `+0 u32 handler, +4 u8 type 1, +5 u8 result (1 ok / 0 abort), +8 u32 arg 0` | MEASURED-live shape |
| 8 | Conditions 792 byte0 as today after EventFinish | existing | MEASURED-live |
| I | interrupt (move / combat / zone change during the cast): ActorControl cat 3 {0, row} then EventFinish result 0 (default); variant `sapphire` adds cat 0x0F {0x219, 4, row} and cat 0x8A {handler} before EventFinish | | INFERRED |

---------------------------------------------------------------------------------------------------------------------------
## 3. Data: `data/original-client/quests/wait-at-location.json` (new, generated)

Builder: `tools/original-client/quests/build_wait_steps.py` (new; inputs only local files, read-only):
`data/original-client/quests/scenes/*.json`, `definitions-e25d.json`, `class-*.json` + `msq-arr.json` (`defines`, `listenerParamsRaw`),
`data/original-client/npcs/<T>.json`, TC sheets EObj / EObjName / EventAction (local_excel). Lane definition files override
definitions-e25d for the quests they define (section 9 column "lane").

```json
{"schema": "original-client-wait-at-location/1", "generatedBy": "tools/original-client/quests/build_wait_steps.py",
 "counts": {"steps": 35, "quests": 27},
 "rows": [{
   "questId": 65591, "seq": 4, "nextSeq": 255, "todoCounter": "UI8AL", "qty": 1,
   "objects": [{"eobjId": 2000920, "name": "指定地點", "territory": 148, "levelRow": 3792999, "position": [267.584, -0.583, -253.827],
                "radius": 1.0, "placement": "level-row", "instanceId": 3792999, "listenerType": 1, "headScene": 8, "role": "empty-handler",
                "label": "MEASURED-static (Level row, EObjName, listenerParamsRaw index 9)"}],
   "eventAction": {"row": 13, "define": "EVENT_ACTION_WAITING3_LONG", "seconds": 10, "name": "等待",
                   "label": "define client-lua-static; seconds = EventAction Column5 (meaning INFERRED)"},
   "battle": {"step": {"questBattleId": 7, "actor": 1000493, "actorPlaced": false, "scenes": [10, 98], "label": "scene map seq 4 (order-exact)"},
              "chain": null, "ref": null},
   "plan": {"step": [8, 10, 98], "chain": [8, 10, 98], "ref": [8, 10, 98], "none": [8]},
   "effect": {"step": "battle", "chain": "battle", "ref": "battle", "none": "credit"},
   "stripPrevPrompt": null,
   "lane": "class-LNC", "gaps": []}]}
```

Field rules (builder):
- `objects`: every EObj interaction of the step (scene map), with name verbatim from EObjName (empty name -> `name: null`, never invented).
  `placement` = `client-layout` when npcs/<T>.json has the base in that territory (take its `instanceId`), `level-row` when only the
  definition Level row has it (instanceId = Level row, position from the Level row), `none` when neither (no spawn, no near-trigger; listed in `gaps`).
  An object whose sorted EObj Column14 is false (2002613-type) gets `"clickable": "OPEN"`.
- `eventAction`: the quest's `EVENT_ACTION_WAITING*` define. One define -> it. Several (65592: 11, 12; 65962: 12, 13): assign rows in ascending
  order to the quest's wait steps in ascending sequence (65592 seq 1 -> 11, seq 5 -> 12; 65962 seq 2 -> 12, seq 3 -> 13). INFERRED, labelled.
  No define -> `null` (no cast; never guessed).
- `battle.step`: a quest-battle-prompt scene inside this step's interactions (any actor). `battle.chain`: none in the step, but the immediately
  previous step has an interaction whose plan contains a prompt scene, and the step after the wait is not a `quest-battle` step -> the prompt moves
  to the wait object (`stripPrevPrompt: {seq, actor, scene}` tells the front to drop it from the previous NPC's plan). `battle.ref`: the Sapphire chain
  where a local `sapphireReferenceChain` or REFERENCE script exists (65604: object plays [27, 28]; 65606: no prompt in the wait step, prompt 16 belongs
  to step 4; 65607: no prompt).
- `plan.<variant>`: the scene list the object session plays for that variant: object head scene(s) (an object's own playPlan), then the actor's
  scenes when the prompt actor is not placed (65591 ACTOR3), or the moved prompt scene.
- `effect.<variant>`: `battle` when the plan ends in a prompt, `credit` otherwise; `credit` for 66087 too (its next step is `quest-battle`; see section 9 and OPEN 9).

Battle ownership is **not** written into the step (a static `questBattleId` would contradict the non-default variants: with
`OF_QUEST_WAIT_BATTLE=step|ref|none` the front would send `interact` for a step the rules consider battle-owned and get refused forever).
Both ends read the same file and the same switch: the rules host loads wait-at-location.json once per host instance (like
`QuestRangeTable.Load` / `SwitchOn`, RunService.QuestRange.cs) and a step is battle-owned iff `effect[OF_QUEST_WAIT_BATTLE or "chain"] == "battle"`;
the owned battle id is that variant's `battle.<variant>.questBattleId`. Note: `QuestCatalog.Load` reads a step `questBattleId` on any step type
(ClientQuests.cs:229, MEASURED-static) - the builder must therefore leave the wait steps' `questBattleId` unset.
Step fields the builder adds to trial definitions / playable.json (additive): `"targetEobj": [...]` (existing key, always filled for wait steps),
`"waitAt": {"eventActionRow", "seconds"}` (front log only).
Builder null-territory rule: when a definition object has `territoryId` / `levelRow` null (2005112 -> npcs/145.json instance 5581446, 2002423 -> npcs/155.json instance 4307760, and the unnamed secondaries), look the
base up across all `npcs/*.json` tables; one hit -> `client-layout` with that territory and instance; several hits -> the one in the step's territory
(from the other objects / NPCs of the step), else `none` + gap line.

Install path (without it OF_QUEST_WAIT=1 waives nothing): `station_flow.apply()` and `battle_quest()` only act on quests in
`data/original-client/quests/station-trial.json` (or `instance-bindings.json` in instance mode). The implementer extends
`work/e26/tools/build_station_trials.py` (owner of that file, wp-handover-eobj.md section 1) to add an entry per wait quest whose other closed
capabilities have a switch (`closed`, `switches` gain `wait-at-location` / `OF_QUEST_WAIT`; `eventActions` gets the WAITING define; `eventObjects`
gets the Level-row placements) and writes `data/original-client/quests/trial/<id>.json` from the lane definition (class-LNC for 65591/65592)
or definitions-e25d; the quest is then installed with `OF_QUEST_TRIAL=<ids>` on both sides as today. A quest with any closed capability lacking a
switch (e.g. missing-data 65592, 65886, 65887) is not listed (station_flow.waived() waives all-or-nothing).
Capability token: quests whose definitions list `wait-at-location` (class-LNC lane) keep it; station_flow waives it per session (section 4.6).

---------------------------------------------------------------------------------------------------------------------------
## 4. Front (Python, `work/original-client-run/`)

### 4.1 New module `wait_flow.py` (switch `OF_QUEST_WAIT=1`, default off; no import-time side effects; switches read on every call)

| Function | Called from | Does |
| --- | --- | --- |
| `table()` | lazy | loads wait-at-location.json (cached per path+mtime; unreadable -> empty table + one log line) |
| `row_for(qid, seq)` | route, spawn, near | the row or None |
| `compose(flow, qid, seq, base, it)` | `station_flow.route_quest_eobj` before `_scene_begin` | returns an interaction dict copied from `it` with `playPlan` = `plan[variant]` (each scene after the previous one's return, `when: any`), `scenes` = union of the referenced scene records (taken from the scene map of the same quest, any actor), `completesStep` = (`effect == credit`), `stepType` kept. Never mutates the scene doc. |
| `cast_for(qid, seq)` | route (replaces `cast_plan` for wait steps) | `(seconds, row)` from the row per `OF_QUEST_WAIT_CAST`, or None |
| `strip_prev_prompt(flow, qid, st, it)` | `event_flow.scene_interaction` (one hook line, before the prompt filter at event_flow.py:370) | for the previous-step NPC of a `chain` row: a copy of `it` without the moved prompt scene (and its `playAfter` edge), so that talk becomes a plain completing talk |
| `spawn(front)` | bridge `_events_spawn` next to `station_flow.spawn_objects` | ObjectSpawn for `placement == level-row` objects of the current wait step of every active quest in this territory, once per zone visit (registered in `table.spawned` / `entity_of` exactly like station_flow.py:336-342) |
| `on_pos(bridge, pos, now)` / `recheck` | bridge `_forward_pos`, a 1 s timer (copy of range_flow.py:258-329 pattern) | `near` trigger (4.2) |
| `on_cast_tick(front, flow, s, pos, combat)` | `_forward_pos` and the combat-state change | interrupt (4.3) |
| `describe()` | flow build | one log line `WAIT on: trigger=..., cast=..., battle=..., spawn=..., N rows` |

Routing (no new client packet kind): a Talk 766 on a wait object already reaches `station_flow.route_quest_eobj` through `EventFlow.on_talk`
-> `stn.resolve_eobj` (placement table, or targetEobj Level row = layout id, or the spawned entity) -> `stn.eobj_route` (kind Quest). Hook there:

```
st = flow.plans.step(qid, seq)
if st and st['type'] == 'wait-at-location' and wait_flow.on():
    it = wait_flow.compose(flow, qid, seq, base, it)          # may be None -> stop('no wait row ...')
    cast = wait_flow.cast_for(qid, seq)                      # instead of cast_plan(); also for prompt plans
```

and keep every existing filter (hand-over switch, fade-out, `prompt and not (on('battle') and battle_quest(qid))`). With OF_QUEST_BATTLE off,
a `battle` plan is cut to the object scenes only and the session finishes without any rules op (log `WAIT quest q seq s: battle needs OF_QUEST_BATTLE`).
`rewrite_rules` (station_flow.py:524-536) already turns the completing `talk` into `interact {questId, seq, eobj, instance}` and adds eobj/instance to
`battle-enter`; add `"kind": "wait", "waitRow": row` to both (log only on the host).

### 4.2 Trigger variants (`OF_QUEST_WAIT_TRIGGER`)

| Value | Behaviour | Evidence |
| --- | --- | --- |
| `click` (default) | only the client's Talk 766 starts the wait interaction | listener type 1 = Talk (MEASURED-static); Sapphire `onTalk` (REFERENCE); click carrier MEASURED-live for placed EObjs |
| `near` | the server starts it: player inside the object's radius for `GRACE` (1.0 s) with no Talk -> `station_flow._server_start(flow, step, qid, target, entry, 'wait-near')` (EventStart type 1, target = the object's entity id for a spawned object, `(1<<32)|layout id` for a placed one) | INFERRED (Codex takeover2 gap-cap-4 "click or stand at"; work/e25b/for-A.md R2 IC-QAREA-1) |
| `both` | click wins inside the grace; `near` after | |

Near geometry: horizontal distance <= `OF_QUEST_WAIT_NEAR_M` (default 2.5 = Level radius 1.0 + 1.5 margin, INFERRED), |dy| <= 3.0. Once per
(quest, seq, object) per zone visit; re-armed when the step changes; never while an event of that quest is open, while zoning, or in combat.

### 4.3 Cast variants (`OF_QUEST_WAIT_CAST`) and interrupt (`OF_QUEST_WAIT_INTERRUPT`)

| Value | Behaviour |
| --- | --- |
| `sheet` (default) | station_flow.cast_start with (Column5 seconds, row) before the first scene; `cast_finish` then `_scene_begin` (station_flow.py:559-605) |
| `off` | no cast packet, the scene plays at once (today's eobj behaviour) |
| `<seconds>` | sheet row, owner-given seconds (0 < s <= 30) |

Interrupt while `s.waiting == 'cast'`: player moved > 0.5 m from the cast start position, entered combat, or a zone change started ->
cast end packet + EventFinish result 0, no rules op, the object stays clickable. `OF_QUEST_WAIT_INTERRUPT=finish` (default) | `sapphire`
(adds AC cat 0x0F {0x219, 4, row} and AC cat 0x8A {handler} first, REFERENCE) | `none` (cast is not interruptible).
In-combat click: refused before EventStart with EventStart+EventFinish result 0 when `OF_QUEST_WAIT_COMBAT=block` (default `allow`, because live3.md:52
showed the client sends and accepts clicks in combat; whether the original blocks is OPEN, owned by the castbar/combat-block spec, plan.md:25).

### 4.4 Battle variants (`OF_QUEST_WAIT_BATTLE`)

| Value | Meaning |
| --- | --- |
| `chain` (default) | `plan.chain` / `effect.chain`: same-step prompts stay; a previous-step NPC prompt moves to the wait object (Sapphire ClsArc003 pattern, and the only form today's rules can enter) |
| `step` | only same-step prompts; previous-step prompts stay where the scene map put them (they stay unenterable) |
| `ref` | the Sapphire reference chain where one exists (65604 [27, 28], 65606 credit + prompt at step 4, 65607 credit), else `chain` |
| `none` | always credit, never a prompt from a wait object (test/escape: a battle-owning step then advances without its battle) |

Scene flags (`OF_QUEST_WAIT_FLAGS`): `map` (default: scene-flags.json / OF_QUEST_SCENE_FLAGS, as every other scene) | `sapphire` (0x2000 on every
wait scene, plus INVIS_EOBJ 0x8 on the object's last non-prompt scene, REFERENCE flag values).

### 4.5 Spawn variants (`OF_QUEST_WAIT_SPAWN`)

`missing` (default): spawn only `placement == level-row` objects (11 objects, marked R in section 9). Risk: the 5 airship landings sit in city
territories whose own layout may draw them (scan gap); the implementer may exclude them with `OF_QUEST_WAIT_SPAWN=missing-noairship` (same as
`missing` minus EObjName 飛空艇跳板) if a live check shows duplicates. `off`: never spawn (if the client draws
its own object from an unscanned quest layer, a click still resolves through the Level-row branch of resolve_eobj, station_flow.py:262-267).
`all`: also spawn client-placed ones (debug only; risks duplicates). No despawn packet exists in the tree (gap, as in station_flow.spawn_objects).

### 4.6 Hooks needed in existing files (one line each, all behind `wait_flow.on()`)

- `station_flow.route_quest_eobj` (above); `station_flow.CAP_TOKEN['wait-at-location'] = 'wait'`, `SWITCH['wait'] = 'OF_QUEST_WAIT'`; `apply()` clears
  `scenesBlocked` of `wait-at-location` steps when the token is waived (same rule as interact-eobj, station_flow.py:237-241).
- `event_flow.scene_interaction`: `it = wait_flow.strip_prev_prompt(...)` before the prompt filter.
- bridge `_events_spawn`: `wait_flow.spawn(self)`; `_forward_pos`: `wait_flow.on_pos(...)`; flow build: `wait_flow.describe()`.
- Do not touch `SUPPORTED_CAPABILITIES` / `FrontServedCapabilities` (static sets must stay equal; the session waiver is the station pattern).

---------------------------------------------------------------------------------------------------------------------------
## 5. State machine (per object session; one wait step = one (questId, seq))

```
IDLE (step active, object armed)
  --Talk 766 on object | near-dwell (variant)-->                         [EventStart type 1]
STARTED
  --combat & OF_QUEST_WAIT_COMBAT=block-->                               [EventFinish 0] -> IDLE
  --eventAction row present & cast != off-->                             [AC 3 {1,row,0x4000004E}] -> CASTING
  --else-->                                                              -> SCENE(first)
CASTING (s.waiting='cast', timer = seconds)
  --move>0.5 m | combat | zoning (interrupt != none)-->                  [AC 3 {0,row}] [EventFinish 0] -> IDLE
  --timer-->                                                             [AC 3 {0,row}] -> SCENE(first)
SCENE(n)                                                                 [EventPlay n]
  --return status != 0 (0x35/0x38/0x39...)-->                            [EventFinish 0] -> IDLE   (scene_flow rule R3)
  --return, next scene in plan-->                                        -> SCENE(next)
  --return of last non-prompt scene, effect credit-->                    rules interact{kind:wait} -> CREDITED
  --prompt scene return [1,...]-->                                       rules battle-enter -> BATTLE (quest-battle owns it)
  --prompt scene return not [1]-->                                       [EventFinish 1] -> IDLE (re-clickable)
CREDITED  --accepted-->  [UpdateQuest] [EventFinish 1] -> step advanced (object disarmed)
          --refused (already-credited / wrong-eobj / battle-owned-step)--> [EventFinish 1], log only -> IDLE
BATTLE    (handed off: prompt mode = not served, quest unchanged; aid-win = won; instance = QuestBattleRun) -> on won: step advanced
Any state --zone change / bridge _events_reset--> session dropped; if the client may still be inside the event, EventStart+EventFinish for
            the handler first (live3.md:86-87 lesson; generic event-abort cleanup is defect #4 of live3, shared fix)
```

---------------------------------------------------------------------------------------------------------------------------
## 6. Rules host (.NET) additions

All in existing files; no new quest-op name.

0. New `src/Reimagined.Runs/QuestWait.cs`: `QuestWaitTable.Load(projectRoot, issues)` (data/original-client/quests/wait-at-location.json; missing or
   unreadable -> empty table + issue, like QuestRangeTable.Load) and `int OwnedBattle(int questId, int seq, string variant)` (0 = not owned).
   Variant = `OF_QUEST_WAIT_BATTLE` (default `chain`), read once per host instance; attached only when `OF_QUEST_WAIT=1`
   (`RunService.AttachQuestWait(table, variant)`, mirror of AttachQuestRange). Detached = every rule below behaves exactly as today.
1. `ClientQuests.Interact` (ClientQuests.cs:378): for a `wait-at-location` step with `OwnedBattle(q.Id, p.Seq) != 0` return
   `(false, "battle-owned-step", View(q.Id, p))` (the battle, not the wait, advances such a step). Other wait steps unchanged (Credit with Qty <= 1 ->
   Advance, ClientQuests.cs:406-421). Because ownership follows the same switch as the front, `step|ref|none` never deadlock.
2. `ClientQuests.BattleResult` (ClientQuests.cs:446-456): accept `st.Type == "quest-battle"` **or** a `wait-at-location` step whose
   `OwnedBattle(...) == questBattleId` (else `wrong-battle`).
3. `StationTrial.BattleEnter` (StationTrial.cs:76-97): `atBattle = step.Type == "quest-battle" || OwnedBattle(questId, entry.Seq) != 0`, `known = [owned id]`
   in that case; the prompt-step pass switch gains `"wait-at-location" or "investigate" or "enter-area" when eobj > 0 => runs.QuestInteract(...)` for the
   case "wait step, next step is quest-battle" (none of the 35 needs it under `chain`, see 66087 in section 9; kept for completeness).
   Instance mode: `QuestBattleInstanceHost.Enter(q, entry, step, atBattle, ...)` (QuestBattleInstanceHost.cs:119-138) requires `entry.Seq == def.BattleSeq`
   when atBattle and an allow-listed binding in `data/original-client/quest-battles/instance-bindings.json` (`promptSeq`/`battleSeq` per quest). For a
   battle-owned wait step the binding must use `battleSeq` = the wait seq (and `promptActors` gains the wait object); none of the 27 quests is in that
   file today (OPEN for the quest-battle lane; not read further here).
4. `QuestHost` (QuestHost.cs:110): `interact` passes; extra keys `kind`, `waitRow`, `source` are read only for the log line
   `quests: wait q seq s object e row r source click|near -> accepted|<reason>`.
5. Optional ToDo display (`OF_QUEST_WAIT_COUNTER=1`, default 0): on an accepted `battle-enter` for a battle-owned wait step, set the step's ToDo counter
   to 1 before the battle (journal shows the wait done). INFERRED; whether the original shows 1/1 before the duty is OPEN.
6. QuestCatalog.Load must not throw on any of the 35 steps (targetEobj with `levelRow: null` objects are kept as base-only targets).

Protocol summary (front -> rules, JSON lines on the existing link):
`{"type":"quest-op","op":"interact","questId":65605,"seq":1,"eobj":2004652,"instance":5033626,"kind":"wait","waitRow":12,"source":"click","ctx":n}`
`{"type":"quest-op","op":"battle-enter","questId":65591,"seq":4,"questBattleId":7,"npc":null,"eobj":2000920,"instance":3792999,"kind":"wait","waitRow":13,"ctx":n}`
Answers: the existing `quest-result {accepted, reason, entry}`; new refusal string `battle-owned-step`.

---------------------------------------------------------------------------------------------------------------------------
## 7. Switches (each one line; Play-Trial.cmd turns the defaults on, Play-Original.cmd unchanged)

```
set OF_QUEST_WAIT=1
rem alternatives: OF_QUEST_WAIT_TRIGGER=click|near|both  OF_QUEST_WAIT_CAST=sheet|off|<s>  OF_QUEST_WAIT_INTERRUPT=finish|sapphire|none
rem               OF_QUEST_WAIT_BATTLE=chain|step|ref|none  OF_QUEST_WAIT_SPAWN=missing|off|all  OF_QUEST_WAIT_FLAGS=map|sapphire
rem               OF_QUEST_WAIT_COMBAT=allow|block  OF_QUEST_WAIT_COUNTER=0|1  OF_QUEST_WAIT_NEAR_M=2.5
```
Dependencies for anything to happen in game: `OF_SCENES_NEW=1` (already in Play-Trial), `OF_QUEST_EOBJ=1` (route), the quest installed
(OF_QUEST_TRIAL / playable.json), and for battle rows `OF_QUEST_BATTLE=prompt|aid-win|instance`. The wait module never answers anything by
itself when OF_QUEST_EOBJ is off (log one line and stay inert). Nothing about wait-at-location is MEASURED-live, so none of it is "default on
without an INFERRED label".

Live-checklist lines for the implementer to add to `work/e28/live-checklist.md`:
- INFERRED wait cast: click a 指定地點 at a wait step (65605 seq 1 in 155 is the easiest placed one); look for a 等待 cast bar of ~5 s, then the scene; alternative `OF_QUEST_WAIT_CAST=off`.
- INFERRED wait cast packet: if the client shows no bar or locks, try `OF_QUEST_WAIT_CAST=off`; record whether the client sent anything during the bar.
- INFERRED interrupt: move during the bar; the bar must vanish and the object stay clickable; alternative `OF_QUEST_WAIT_INTERRUPT=sapphire`.
- OPEN spawned object: 65591 seq 4 in 148 (267.6, -0.6, -253.8): is a 指定地點 drawn once (not twice), is it clickable, which target form does Talk 766 carry; alternative `OF_QUEST_WAIT_SPAWN=off`.
- INFERRED chain: 65604 / 65797 / 66094: the Yes/No prompt should follow the wait at the object, and the previous NPC should only talk; alternatives `OF_QUEST_WAIT_BATTLE=step` or `=ref` (65604 plays [27, 28]).
- INFERRED unplaced prompt actor: 65591 after the 10 s wait, scenes 10 then 98 should play on the object; if the client refuses scene 10 (status != 0), try `OF_QUEST_WAIT_BATTLE=none` and record the status byte.
- INFERRED trigger: if standing on a 指定地點 starts something by itself in the original (owner memory), set `OF_QUEST_WAIT_TRIGGER=both`.
- INFERRED row choice for 65592 / 65962 (two WAITING defines): note the bar length at each step.

---------------------------------------------------------------------------------------------------------------------------
## 8. Offline tests to write

Python, new `work/original-client-run/test_wait_flow.py` (fake bridge / flow like test_range_flow.py and test_station_flow.py; temp dirs; no sockets):
1. Builder: 35 rows / 27 quests; 65591 seq 4 row 13 = 10 s; 65605 seq 1 row 12 = 5 s; 65797 row 10 = 2 s; names verbatim from EObjName
   (2000920 指定地點, 2000978 沾滿血的豬牙, 2002189 篝火, 2002613 null); placements: 11 primary `level-row` objects, 2001426 `client-layout`
   instance 3976856, 2005112 `client-layout` (145, instance 5581446, by the null-territory rule).
2. Credit path 65605 seq 1: Talk on (1<<32)|5033626 -> EventStart type 1, AC 3 {1,12,0x4000004E}; `cast_finish` -> AC 3 {0,12}, EventPlay 4;
   return 710 [] -> rules `interact {65605, seq 1, eobj 2004652, instance 5033626, kind wait, waitRow 12}`; accepted result -> UpdateQuest seq 2 + EventFinish.
3. Battle path 65591 seq 4 (OF_QUEST_BATTLE=prompt): plan [8, 10, 98]; return [1] on 98 -> `battle-enter {questBattleId 7, eobj 2000920}`, no `interact`;
   return [0] -> EventFinish result 1, no op; OF_QUEST_BATTLE unset -> plays [8] only, no op.
4. Variants on 65604: `chain` -> NPC 1000204 seq 3 plays [26] and sends `talk`; object seq 4 plays [29, 28]; `ref` -> [27, 28]; `step` -> [29] + interact;
   `none` -> [29] + interact.
5. Cast interrupt: move 1 m during the cast -> AC end + EventFinish result 0, no op; second click works; zone change during the cast drops the session.
6. Near trigger: inside 2.5 m for 1.1 s without Talk -> server-started session; a Talk inside the grace wins; once per (quest, seq, object); not in combat / zoning.
7. Spawn: 65591 in 148 -> one ObjectSpawn (base 2000920, layout 3792999, event id 65591, byte 2 = 0); none for 2001426 under `missing`; none for 2002613 (no Level row).
8. Switch off: every existing event test passes byte-identical (run the fast tier), and `OF_QUEST_WAIT=1` with `OF_QUEST_EOBJ` off changes nothing.

.NET (Program.cs check block next to :4140, or a `tests/Reimagined.QuestWait.Checks` project modelled on tests/Reimagined.QuestRange.Checks):
1. Interact on a battle-owned wait step -> `battle-owned-step`, quest unchanged; on a plain wait step -> advance (existing check kept).
2. BattleResult won on 65591-like def (wait seq 4 questBattleId 7 -> 255) -> seq 255; wrong battle -> `wrong-battle`; lost -> `battle-lost`, seq 4.
3. StationTrial.BattleEnter aid-win: battle-owned wait step -> won -> seq 255; 66087-like (wait seq 2, next quest-battle) -> interact pass, then won.
4. Prompt mode -> `quest-battle-entry-not-served`, quest unchanged.
5. QuestCatalog.Load over the generated trial definitions of the 27 quests does not throw.
6. One check per battle variant (`chain`, `step`, `ref`, `none`) on 65604-like and 65591-like defs: the step the front credits with `interact` is accepted
   under that variant, and the step it hands to a battle is refused for `interact` and advanced by `battle-result` (no deadlock in any variant).
7. Table detached (OF_QUEST_WAIT unset): Interact / BattleResult / BattleEnter answers identical to today on the existing checks.
Then `sh work/e14/run-suites.sh work/e28/w-wait fast`. `tools/job_audit/check_enemy_names.py` is not required (no enemy spawn source changes; EObjs only).

---------------------------------------------------------------------------------------------------------------------------
## 9. The 35 steps (default variant `chain`) and what else each quest needs

Columns: object = trigger EObj (placement: L = client layout, R = Level-row spawn, - = none); row = EventAction WAITING row / seconds;
effect under `chain`; QB = battle id; other blockers from work/e27/lanes/arr-quest-status-v2.json `state`; lane = definition source
(`-` = definitions-e25d.json only).

| Quest | Lv | Seq -> next | Object (placement) | Row/s | Effect (chain) | QB | Other state | Lane |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 65591 實力的證明 (LNC) | 15 | 4 -> 255 | 2000920 指定地點 (R, 148) | 13/10 | battle: [8] + ACTOR3 1000493 [10, 98] | 7 | eobj-interact, event-enemies (seq 2), quest-battle; prev 65571/65679 not playable | class-LNC (inert, register enabled:false) |
| 65592 命運的長槍 (LNC) | 20 | 1 -> 2 | 2000977 指定地點 (R, 133) | 11/2 (INFERRED order) | battle: [3] | 8 | missing-data; QB 8 entry order-dp | class-LNC |
| 65592 | 20 | 5 -> 255 | 2000978 沾滿血的豬牙 (R, 152) + 2002613 (no name, no Level row in e25d; clickable OPEN) | 12/5 | credit [8] (QB 55 has no aligned entry: OPEN; candidate: prompt scene 10 of seq 4) | (55) | as above | class-LNC |
| 65604 西爾瓦爾的弓術訓練 (ARC) | 15 | 4 -> 5 | 2000962 指定地點 (R, 154) | 12/5 | battle: [29, 28] = map object scene 29 + moved prompt 28 (a construct of the chain rule, supported by neither source alone; `ref` plays the Sapphire chain [27, 28], `step` plays the map [29] + credit). Default kept on `chain` so all 10 moved steps follow one rule | 6 | eobj-interact, quest-battle | - |
| 65605 追蹤內鬼 (MSQ) | 50 | 1 -> 2 | 2004652 指定地點 (L, 155) | 12/5 | credit [4] | - | eobj-interact | gap-order-6 |
| 65605 | 50 | 2 -> 3 | 2004653 指定地點 (L) | 12/5 | credit [12] | - | | gap-order-6 |
| 65605 | 50 | 3 -> 4 | 2004654 指定地點 (L) | 12/5 | credit [17] | - | | gap-order-6 |
| 65606 射向黑暗之箭 (BRD) | 20 | 3 -> 4 | 2001105 指定地點 (R, 153) | 10/2 | battle: [13, 16] (ref: credit [13], prompt 16 at step 4) | 5 | eobj-interact, quest-battle | job-BRD |
| 65607 霧中的歧路 (BRD) | 25 | 3 -> 4 | 2000951 指定地點 (R, 153) | 10/2 | credit [4] (ref agrees) | (4) | eobj-interact, quest-battle | job-BRD |
| 65618 賢人穆恩布瑞達 (MSQ) | 50 | 1 -> 2 | 2004661 指定地點 (L, 156) | 12/5 | credit [3] (cutscene) | - | eobj-interact | gap-cap-1 |
| 65680 沉默的悲鳴 (ROG) | 15 | 3 -> 4 | 2004861 指定地點 (L, 135) + 2004860 (L, unnamed) | 11/2 | credit [12] | (91) | eobj-interact, quest-battle | gap-data-4 |
| 65753 靜與動 (NIN) | 40 | 1 -> 2 | 2004930 指定地點 (L, 139) | 12/5 | credit [4] | - | eobj-interact, quest-battle | - |
| 65753 | 40 | 5 -> 255 | 2004931 指定地點 (L, 138) | 12/5 | battle: [20, 21] (prompt from 1010769 seq 4) | 98 | | - |
| 65770 師與徒 (NIN) | 50 | 5 -> 255 | 2004935 指定地點 (L, 135) | 12/5 | battle: [10, 9] (prompt from 1002515 seq 4) | 100 | eobj-interact, quest-battle | gap-cap-1 |
| 65797 折斷長槍的劍光 (GLA) | 10 | 4 -> 5 | 2001426 指定地點 (L, 141) | 10/2 | battle: [6, 5] (prompt from 1001739 seq 3) | 19 | eobj-interact, event-enemies, quest-battle | - |
| 65824 折斷長槍的劍光 (GLA) | 10 | 4 -> 5 | 2001756 指定地點 (L, 141) | 12/5 | battle: [6, 7] (prompt from 1001739 seq 3) | 19 | same + counter policy OPEN | gap-order-4 |
| 65879 凶猛火神伊弗利特 (MSQ) | 20 | 2 -> 3 | 2001592 指定地點 (L, 145) | 11/2 | battle: [3, 8] (prompt from 1004584/1005161 seq 1) - check: QB 45 vs instance-duty | 45 | eobj-interact, instance-duty, quest-battle | gap-cap-1 |
| 65886 狂猛之危 (THM) | 15 | 4 -> 255 | 2001470 指定地點 (L, 145) | 11/2 | credit [10] (QB 40 has no aligned entry: OPEN) | (40) | missing-data | - (class-THM analysed, OPEN) |
| 65887 圍困之危 (THM) | 20 | 5 -> 6 | 2001472 指定地點 (L, 140) | 11/2 | battle: [18, 20] | 41 | missing-data | gap-order-3 |
| 65900 黑市交易 (MSQ) | 50 | 3 -> 255 | 2005112 指定地點 (L, 145, instance 5581446; definition has no territory/Level row) | 12/5 | credit [8] | - | eobj-interact, event-enemies | gap-data-5 |
| 65962 廢棄月臺的偶遇 (MSQ) | 50 | 2 -> 3 | 2005069 指定地點 (L, 141) + 2005071 (L, 141, unnamed) | 12/5 (INFERRED order) | credit [8] | - | eobj-interact | - |
| 65962 | 50 | 3 -> 4 | 2005070 指定地點 (L) + 2005071 (L, unnamed) | 13/10 | credit [12] | - | | - |
| 65994 淒慘的臨檢戰術 (ACN) | 15 | 4 -> 255 | 2002009 指定地點 (L, 138) + 2001896 (L) | 12/5 | battle: [17, 19] (prompt from 1005210 seq 3) | 51 | eobj-interact, event-enemies, quest-battle | gap-data-1 |
| 65995 固執的夾擊戰術 (SCH) | 20 | 6 -> 255 | 2002010 指定地點 (L, 135) | 12/5 | battle: [10, 11] (prompt from 1005215 seq 5) | 52 | eobj-interact, quest-battle | job-SCH |
| 66043 海都與沙都 (MSQ) | 14 | 3 -> 4 | 2001666 飛空艇跳板 (R, 132) + 2001674 (unnamed, -) | 11/2 | credit [9] | - | eobj-interact | - |
| 66043 | 14 | 7 -> 8 | 2001669 飛空艇跳板 (R, 128) + 2001677 (unnamed, -) | 11/2 | credit [31] | - | | - |
| 66064 海都與森都 (MSQ) | 14 | 3 -> 4 | 2001667 飛空艇跳板 (L, 130) + 2001673 (unnamed, -) | 11/2 | credit [8] (cutscene) | - | eobj-interact | gap-order-5 |
| 66064 | 14 | 7 -> 8 | 2001670 飛空艇跳板 (R, 128) + 2001676 (unnamed, -) | 11/2 | credit [29] | - | | gap-order-5 |
| 66082 森都與沙都 (MSQ) | 14 | 3 -> 4 | 2001668 飛空艇跳板 (R, 128) + 2001675 (unnamed, -) | 11/2 | credit [9] | - | eobj-interact | - |
| 66082 | 14 | 7 -> 8 | 2001671 飛空艇跳板 (R, 132) + 2001678 (unnamed, -) | 11/2 | credit [31] | - | | - |
| 66087 至寶的暗影 (MSQ) | 14 | 2 -> 3 (quest-battle) | 2001427 指定地點 (L, 141) | 13/10 | credit [9] -> seq 3 (quest-battle). Its prompt (scene 8, QB 38) is on 歐文 1004002 at seq 1, BEFORE the wait, so neither `chain` nor rule 6.3 makes QB 38 enterable: OPEN 9 | 38 | eobj-interact, quest-battle | gap-cap-3 |
| 66094 鬥魂不再 (PGL) | 15 | 5 -> 6 | 2001349 指定地點 (L, 141) | 11/2 | battle: [15, 14] (prompt from 1004148 seq 4) | 30 | eobj-interact, quest-battle | class-PGL |
| 66503 瘋狂的歌聲 (MSQ) | 42 | 3 -> 4 | 2002189 篝火 (L, 138) + 2002299, 2002328 | 12/5 | battle: [11, 9] (prompt from 1007716 seq 2) | 86 | eobj-interact, quest-battle | - |
| 66595 各懷異心 (PLD) | 45 | 1 -> 255 | 2002356 指定地點 (L, 146) | 12/5 | battle: [3] | 68 | eobj-interact, quest-battle | job-PLD |
| 66606 雙龍邂逅 (DRG) | 45 | 1 -> 2 | 2002423 指定地點 (L in 155 table, no Level row in e25d) | 12/5 | credit [3] (cutscene) | - | eobj-interact, event-enemies | job-DRG |

Counts under `chain`: battle 15 steps (5 same-step: 65591/4, 65592/1, 65606/3, 65887/5, 66595/1; 10 moved from the previous NPC), credit 20 (incl. 66087).
Under `step`: battle 5, credit 30. The airship-landing rows (66043/66064/66082) are ordinary wait steps by type but
their scenes lead to a zone move (scene-zone-move capability) - the wait module only credits; the move stays with the existing route.
"(QB)" in parentheses = the quest has that battle but no prompt aligned to or before this wait step.

---------------------------------------------------------------------------------------------------------------------------
## 10. OPEN list (exact gaps)

1. Whether the client draws the 6 Level-row-only objects itself (unscanned Black Shroud / Gridania quest layers) - spawn variant `missing` vs `off`.
2. Target form of Talk 766 on a server-spawned EObj; the 0xc3180000 trailing dword seen once on the stele.
3. Cast packet (AC 3 {1,row,0x4000004E}) and EventAction Column5 = seconds: never sent / measured on TC 7.3.
4. Prompt placement for the 10 `chain` steps and 65606 (scene map order-dp vs Sapphire); QB 55 (65592) and QB 40 (65886) entries.
5. ENpc 1000493 (65591 ACTOR3) is placed nowhere; whether its scenes 10 / 98 play inside the object's session is INFERRED.
6. 2002613, 2005071, 2004860, 2001674..2001678, 2001896, 2002299, 2002328: secondary objects of wait steps, mostly unnamed / without Level rows;
   ignored by default (logged). Whether they matter (e.g. the lord's appearance anchor in 65592 seq 5) is OPEN.
7. Whether the original shows the ToDo 1/1 before a battle-owned wait's duty (OF_QUEST_WAIT_COUNTER).
8. Quest-battle entry (CT 9003 answer, live3.md:84) is owned by the quest-battle capability; every `battle` row depends on it.
9. 66087 seq 2 -> 3 (quest-battle): its only prompt (scene 8, QB 38) is aligned to 歐文 1004002 at seq 1, before the wait; today's BattleEnter
   accepts a prompt only at the battle step or the step right before it. Where the client really offers QB 38 (seq 1 NPC, the seq 2 object, or a
   seq 3 actor) is OPEN; the wait step itself is only credited.
10. Instance mode for battle-owned wait steps needs bindings (`battleSeq` = wait seq) in instance-bindings.json; not written by this capability.
11. Variant consistency: front and rules must read the same `OF_QUEST_WAIT_BATTLE`; the rules host logs its value at attach
    (`QUEST WAIT attached: N rows, battle variant X`) and the front logs it in `describe()`; a mismatch is a setup error to check in the first log lines.
