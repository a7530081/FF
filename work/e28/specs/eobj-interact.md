# Spec: eobj-interact (E28, general serving of the event-object / location capability)

Date 2026-12-12. Written by a read-only spec writer. Nothing was built, run or played for this file. The only commands run were read-only Python lookups of local data and of the installed TC EventAction sheet (`tools/job_audit/local_excel.read_sheet`).

**Labels**
- **MEASURED-live** (file:line): a line in a live3 trace. `F<n>` is a line of `work/original-client-run/logs/play-1797112684-front.log` (live3 session B).
- **MEASURED-static** (file:line): code, data, a sheet or disassembly notes read now.
- **INFERRED**: best evidence, not seen in the client.
- **OPEN**: unknown.

Code base: the working tree at HEAD 740b4dbb.

## 0. What the token means and why adding it to two lists is not enough

The token `eobj-interact` is added by the playable generator to any quest with a step of type `interact-eobj`, `wait-at-location`, `investigate` or `enter-area` (MEASURED-static `work/e25d/tools/build_playable_e25d.py:26-27,81,229-230`). The status file v2 additionally gives the token to quests whose only EObj use is a scene on another step. Counts below are over the 186 quests whose v2 `closedTokens` contain it (`work/e27/lanes/arr-quest-status-v2.json`), read against `data/original-client/quests/definitions-e25d.json`. A quest can use several mechanisms.

| id | Mechanism | Quests | Evidence |
|---|---|---|---|
| C1 | `interact-eobj` step with a completing EObj interaction: click = Talk 766 on the object | 106 (100 without ACT) | **MEASURED-live** on 66003 (live3.md:43-53, F23187-F27049) |
| ACT | an interact-eobj step whose ClassAdvance goal has a non-zero action id (ClassAdvance.cs:17-41 `Goal(Seq, Kind, Targets, Count, Action, …)`: 97 on 65582/65603/65604/65670, 53 on 66091/66234). INFERRED: the player uses that action on the object (reference ClsArc001 agrees). This is not a click. It stays closed with carrier OPEN | 6 (counted inside C1's 106) | MEASURED-static field; meaning INFERRED |
| C1n | `interact-eobj` step with no completing interaction | 1 | static only |
| L45 | `wait-at-location` whose area row is an EObj Level row (levelType 45). The EObj interaction exists but is non-completing in all 33 rows | 25 | INFERRED (§4.3) |
| L8 | `investigate` (or `enter-area`) whose area row is an ENpc (levelType 8). 20 of 22 rows have a completing `talk` interaction with the ENpc in `targetEnpc` | 15 | MEASURED-static scene map; the rules refuse it today (§1.3) |
| L51 | location step whose area row is a range (levelType 51, object 0) | 16 | MEASURED-static: **none** of the 22 L51 rows of these quests (10 enter-area, 10 investigate, 2 wait-at-location) has a Quest range listener in range-triggers.json. So whether the client sends 434 for them is OPEN. The only path is the server position credit (`pos`, implementation_choice). The 434 packet itself is MEASURED-live for a kill-step range (F65136-F65142) |
| S | EObj scene on a non-location step (kill / talk / report); plays a scene and sends no rules op | 117 | static only; the route exists (station_flow.py:481-521) |

The code already works for C1, but only for the allow-list. The reasons:
1. The route needs `OF_QUEST_EOBJ=1` (event_flow.py:815,827) and the allow-list (station_flow.py:383 `quest_for_object`, :513 `battle_quest`, :549 `cast_plan` reads `eventActions` from station-trial.json only).
2. Once `eobj-interact` is in `SUPPORTED_CAPABILITIES`, `station_flow.waived` (station_flow.py:191-196) returns None. `apply` then no longer clears the `scenesBlocked` mark of eobj steps (station_flow.py:233-241). 66003 needed exactly that clearing (front log line 200 `steps unblocked [2]`). After the change the general path must clear the mark itself (§3.2 F4).
3. `_available` looks up step interactions only through `targetEnpc` (event_flow.py:353-373, 398). An `interact-eobj` step has no `targetEnpc`.
4. The C# list is static (ClientQuests.cs:105). It also feeds:
   - `Reachable` (:116);
   - the interim skill lock (RunService.cs:927-934, `InterimSatisfied` = "not playable");
   - the generator's FRONT_SERVED (build_playable_e25d.py:85);
   - `QuestHost.EventEnemiesEnabled` (QuestHost.cs:26).

   Editing the literal therefore changes Play-Original too.
5. Location steps L8, L45 and L51 have no credit path. `Interact` requires `eobj ∈ TargetEobjs` (ClientQuests.cs:383). `Talk` requires the step type `talk` or `attune-aetheryte` (ClientQuests.cs:542). The `range` op only sets a counter and never changes the sequence (RunService.QuestRange.cs, the `QuestRange` doc comment).
6. Quests reach the catalogue only through playable.json or `OF_QUEST_TRIAL` (QuestTrial.cs:6-12; quest_trial.py:1-60). The e27 lane folders are read by nothing (gap-cap-1/FINAL/READY.md "Hooks: none"; register.json `[]`).

## 1. Evidence

### 1.1 Live (session B, owner clicking)

- **MEASURED-live: select comes first.** F23187: ClientTrigger op 119, CT 3, raw `03000000 b2f43b00 01000000 00…` = {u32 3, u32 object 0x3bf4b2 = layout instance 3929266, u32 type 1}. The select carries no event.
- **MEASURED-live: Talk 766 follows 0.36-0.66 s later.** F23203, raw `b2f43b00 01000000 d3010100 00000000` = {u64 target = instance | 1<<32, u32 handler 0x101d3 = quest 66003, u32 0} (live3.md:47).
  - 66079 stele: the 4th dword was `000018c3` (F54707/F54708, live3.md:80). The decoder must ignore it. Its meaning is OPEN.
- **MEASURED-live: our answer.** EventStart, EventPlay scene 2. The client returned op 710 with `[0,0]` (F23223). UpdateQuest `01000000 d3010200 02000000 00001000`: UI8AH = 1, the ToDo counter of seq 2 (F23225).
- **MEASURED-live: three distinct objects counted 1/2/3, then seq 255** (F27049, live3.md:48-50).
- **MEASURED-live: a repeat click on a credited object.** Scene 3 was played again, then the rules refused `already-credited` (F23605-F23636). That is defect #5 (live3.md:228).
- **MEASURED-live: rendering.** The objects were drawn by the client itself, as the usual glowing quest marker, and were selectable. No cast bar; the item came at once (live3.md:51). The objects were in the npcs table layer QST_SubSea055_001 (station-trial.json).
- **MEASURED-live: clicks in combat** at t=076/081/082/148 were sent by the client and credited (live3.md:52). Whether the original refuses in combat is OPEN.
- **MEASURED-live: C2S 434 WithinRange.** F65136 `4fbe7f00 0d0f0100 6076fe42 d628e541 9efc97c1 00000000` = {u32 arg 8371791 = Level row, u32 handler 0x10f0d, f32 x,y,z, pad}. The arg equals the range-triggers.json row (F65140). The range_flow.py docstring ("never seen in a log", :4-6) is stale.
- **MEASURED-live: an aetheryte click uses the same carrier.** CT 3, then Talk 766 with a non-quest handler 0x50009 (live3.md:178).

### 1.2 Static

- **EventReturn layout:** `<IHBB` handler, scene, status (+6), count (+7), then params (event_packets.py decode_client, `handler, scene, b6, count = struct.unpack_from('<IHBB', payload, 0)`).
  - live3 calls +7 a "flag". It is the param count: `…0500 00 02` (cancel, 2 params) and `…0300 38 02` (status 0x38).
- **Server packets** (event_packets.py:75-99, 126-134, 247-274):
  - EventStart 721 (24 B): `<QIBBxxI` = target, handler, type, flags, arg.
  - EventPlay 502/221/… : target u64, handler, scene u16, flags u64 at +0x10, count u8 at +0x18, params u32[] from +0x1c.
  - EventFinish 177 (16 B): `<IBBxxI` = handler, type, result, arg.
  - UpdateQuest 718 (24 B): slot u8, then a 16 B entry: quest u16, seq, flags, accept classjob, pad, marker_a u16, marker_b u16, 6 var bytes at +0xa.
  - ObjectSpawn 786 (64 B).
- **Placement identity.** `targetEobj.levelRow` equals the npcs-table `instanceId`: 65913 Level row 3800559 = npcs/148 instance 3800559 (definitions-e25d vs station-trial.json). This is the value the client sends as the target low dword (66003: 0x3bf4b2 = 3929266). MEASURED-static plus MEASURED-live.
- **Event-action cast** (disassembly, MEASURED-static, `work/lane-wf/attune-raise/verified.md:26-33`):
  - ActorControl case 3 (AC 921 / ACS 522 / ACT 791 all reach it) reads only p1, p2, the target and the flag byte.
  - p1 ≠ 0 starts an EventAction cast (type 4) of row p2 for the local player. The duration is the sheet byte at +0xc.
  - Completion is client-local and needs no packet.
  - p1 = 0 returns at once for the local player (no-op).
  - AC 15 {logmsg, 4, row, showInterrupted} cancels the cast.
- **EventAction sheet** (installed TC sheet, read now): row 1 實行 CastTime 2; row 2 2; row 3 5; row 6 2; row 7 5; row 10 等待 2; row 11 2; row 12 5; row 13 10; row 15 2; row 16 5; row 19 共鳴 5; rows 23-25 實行 1/2/5; row 32 5.
- **Per-quest EventAction defines** (`defines` in data/original-client/quests/msq-arr.json and class-*.json): 155 of the 186 quests have one. The most common are EVENT_ACTION_SEARCH=1 (117 quests), WAITING2_MIDDLE=12 (17) and PROCESS_MIDDLE=16 (15). Which scene uses which define is not in our data: OPEN per quest.
- **Reference clue** (Sapphire master EventAction.cpp via docs/claude/research/05-eobj-range-enpc.md:22-28; not used as truth):
  - The cast start parameter is {1, row, 0x4000004E}.
  - Some quests play scene, cast, scene (65981). Others cast, then scene (66054). Others play no cast (65584).
  - A multi-object step sets bit n of a UI8 flag per object (SubFst014, 65577).

### 1.3 Code facts the implementation depends on (MEASURED-static)

- **Front, event_flow.py:**
  - `on_talk` (event_flow.py:807-839) resolves the target; on a miss it calls `stn.resolve_eobj` (:815).
  - `stn.eobj_route` (:827) routes only kind `Quest` handlers to `route_quest_eobj`.
  - `_scene_apply` (:714) rewrites the completing `talk` op into `interact {questId, seq, eobj, instance}` (station_flow.py:524-536).
- **Rules, ClientQuests.cs:**
  - `Interact` (:378-401) checks: active; step type in the five location types; `eobj ∈ TargetEobjs`; and the placement when `instance` names a known Level row.
  - Distinct instances are needed when `TargetEobjs.Count < Qty` (:390-398).
  - `Credit` (:406-421) keeps `QuestProgress.Credited` (SortedSet<long>, :288). It refuses `already-credited` and advances at Qty.
  - `CompleteBlock` (:594-602) requires `st.TargetNpcs.Contains(npc)`, ENpc ids only. 65768 and 66751 complete on an EObj (2004932, 2003023).
- **Rules host:** `QuestHost.Handle` "interact" (QuestHost.cs:110). The rules have no capability check on accept; offers are gated by the front `_available` (event_flow.py:404).

## 2. Packets (payload after the 0x10 IPC header)

C→S (all MEASURED-live except where noted):

| Op | Size | Layout | Use here |
|---|---|---|---|
| 119 ClientTrigger | 32 | +0 u32 cmd = 3, +4 u32 object id, +8 u32 type (1 = layout), rest 0 | log only (select). Not a start (C7 stays TEST AID) |
| 766 Talk | 16 | +0 u64 target (low = layout instance id or entity id, byte 4 = type 1 or 0), +8 u32 handler, +0xc u32 ignored (0 or non-zero, OPEN) | the C1 start; also the L8 talk |
| 434 WithinRange | 24 | +0 u32 arg (= Level row), +4 u32 handler (quest id), +8 f32 x, y, z, +0x14 pad | L51 start (F65136) |
| 364 OutsideRange | 24 | same layout (MEASURED-static layout, never seen live) | not used |
| 710 / 486 / 702 Return | 16/24/40 | +0 handler, +4 scene u16, +6 status u8 (≠0 = aborted), +7 count u8, +8 params u32[] (quest handlers append a 2-dword tail, stripped at event_flow.py:861-863) | scene end |

S→C:

| Op | Size | Layout | When |
|---|---|---|---|
| 721 EventStart | 24 | target (echo of 766 target), handler, type 1, flags 0, arg 0 (434: type 10, arg = Level row, target = player) | at once (existing) |
| 921 ActorControl cat 3 | 24 | `<HxxIIIII` cat 3, p1 1, p2 EventAction row, p3 0x4000004E (ignored by the client), p4 0 | cast start, variant `ac` (INFERRED carrier, MEASURED-static handler) |
| 791 ActorControlTarget cat 3 | (e3.p_act) | same params, target = the EObj game object id | cast start, variant `act` |
| 921 ActorControl cat 15 | 24 | p1 0, p2 4, p3 row, p4 1 | cast cancel (INFERRED from verified.md:33) |
| EventPlay family | per count | scene of the interaction's `playPlan` | after the cast or at once |
| 718 UpdateQuest | 24 | the rules entry | after an accepted `interact` / `talk` / `arrive` |
| 177 EventFinish | 16 | handler, type (echo), result 1 (0 on refusal), arg (echo) | last |
| 792 Conditions | 16 | byte0 release | existing, after EventFinish |

No packet changes on the C1 path itself. What is new is the cast (switch), the repeat guard and the location credits.

## 3. Front design

### 3.1 Switches (all read from the environment on every call; unset means today's behaviour, byte for byte)

| Switch | Values | Default in Play-Trial.cmd | Meaning |
|---|---|---|---|
| `OF_QUEST_EOBJ_SERVE` | `1` / unset | `1` (C1 is MEASURED-live) | `eobj-interact` joins the effective served set on both ends. It implies the C1 route (as `OF_QUEST_EOBJ=1`) for every listed quest, not only the allow-list |
| `OF_QUEST_EOBJ` | `1` | `1` (unchanged meaning) | the trial route; stays for the allow-list and the carrier probes |
| `OF_QUEST_LOCATION` | comma list of `click`, `talk`, `range`, `pos`; `all`; `none` | `click,talk,pos` (INFERRED) | which location credits run (§4.3). `pos` is the server position credit, the only path for L51 (no listener rows). `range` credits a client 434 whose arg is an L51 row; it is kept for measurement and today matches no row |
| `OF_QUEST_EOBJ_CAST` | existing `<s>[:<row>]`, new `sheet`, `0` | `sheet` (INFERRED) | `sheet` = row from the quest's defines, seconds from the EventAction CastTime table |
| `OF_QUEST_EOBJ_CAST_CARRIER` | `ac` / `act` | `ac` (INFERRED) | ActorControl 921 or ActorControlTarget 791 with target = the object |
| `OF_QUEST_EOBJ_CAST_ORDER` | `before` / `after` | `before` (INFERRED) | cast before the object's scene (66054 type) or after its first scene (65981 type) |
| `OF_QUEST_EOBJ_REPEAT` | `finish` / `replay` | `finish` (INFERRED) | a click on an object the rules already credited: EventFinish with no scene (`finish`), or today's replay-then-refuse (`replay`) |
| `OF_QUEST_EOBJ_COMBAT` | `allow` / `refuse` | `allow` (MEASURED-live client behaviour) | `refuse` = in combat (front COMBAT True), finish at once with result 0 and LogMessage OPEN (no row chosen) |

Play-Original.cmd sets none of these.

Exceptions to "unset = identical": none. Every rules-side change in §4 is also gated on `OF_QUEST_EOBJ_SERVE=1`:
- the `stale-seq` check;
- the `credited` field in entries (absent when off, so the quest-state goldens are unchanged);
- the `AreaRows` parse (skipped when off; parsing is harmless, but the field is read only under SERVE).

### 3.2 Changes by hook point

**F1. Effective served set.** Implement in event_flow.py:
- Keep the literal at :376 unchanged, so the `check_capabilities.py` regex stays valid.
- Add `SWITCHED_CAPABILITIES = {'eobj-interact': 'OF_QUEST_EOBJ_SERVE'}` and `def served_capabilities(env=None)` = literal ∪ {c | env[sw] == '1'}.
- Use it in `unsupported_capabilities` (:379-380), `tm.install(self, …)` (:668) and `stn.apply(…, supported)`.
- Switch off means the same set object contents as today.

**F2. Route gate.** Add `stn.eobj_on()` = `on('eobj') or os.environ.get('OF_QUEST_EOBJ_SERVE') == '1'`. Use it for the two gates at event_flow.py:815 and :827, and in `carriers()` (:117) only if the carrier probes should run under SERVE. Recommendation: they should not.

**F3. `route_quest_eobj` (station_flow.py:481-521) for served quests.**
- No allow-list lookup.
- The quest-battle prompt check (:513) stays as it is: it still needs the battle switch.
- `cast_plan` (:540-551) takes the row from a new general table `data/original-client/quests/event-actions.json`, falling back to the allow-list entry (§5).

**F4. `_available` and scene lookup (event_flow.py:353-413).**
- When eobj-interact is served, a `scenesBlocked` step counts as playable when one of these holds:
  - (a) type `interact-eobj` and the step has an interaction with `trigger == 'interact-eobj'` and `completesStep` (the rule of station_flow.py:237-238, moved here);
  - (b) a location step whose §4.3 credit mechanism is switched on and has data.
- `scene_interaction` gains a `bases` fallback from `targetEobj[].eobjId` when `targetEnpc` is empty.
- `stn.apply` keeps working for the allow-list of the other closed tokens. It must receive the effective set from F1.

**F5. Repeat guard.** In `route_quest_eobj`, before `_scene_begin`: if `OF_QUEST_EOBJ_REPEAT=finish` and the mirror entry's `credited` (§4.4) contains the object's key (`base`, or `base<<32 | instance` when the step needs instances), call `stop('already credited (OF_QUEST_EOBJ_REPEAT=finish)')`. Result stays 1; no scene, no rules op.

**F6. Cast.**
- `OF_QUEST_EOBJ_CAST=sheet`: seconds = `event-actions.json` CastTime of the row. The timer is the front's, as today (`cast_start`/`cast_finish`, station_flow.py:559-605). The end packet {0,row} is kept; it is a client no-op.
- Movement cancel: if the player moves more than 1.0 m during the cast, send AC 15 {0,4,row,1}, then EventFinish result 0. No rules op. The 1.0 m is an implementation_choice. It is the front's own threshold for the return cast (F8658 cancelled at 1.48 m), not a measured client constant.
- `before` / `after` per `OF_QUEST_EOBJ_CAST_ORDER`.
- The prompt scene of a quest battle never casts (:518, kept).

**F7. Location credits** (§4.3).
- `click` (L45): the EObj route plays the EObj interaction even though it is non-completing. When its scene returns status 0, emit `interact {questId, seq, eobj, instance}`. Gate: the step type is `wait-at-location` and the object is the step's area-row object with levelType 45. Add this in `route_quest_eobj` / `rewrite_rules` by appending the op when the run produced none.
- `talk` (L8): no front change; the existing NPC route sends `talk`, and the rules accept it (R3).
- `range` (L51): in range_flow.py `on_client`, a 434 whose `arg` equals a levelType 51 `levelId` of the current step's `areaRows` (mirror seq) sends `{"type":"quest-op","op":"arrive","questId","levelRow","source":"client"}`. The EventStart/EventFinish type 10 safety net stays byte-identical.
  - No overlap with the existing `range` op (OF_QUEST_RANGE). The L51 rows are not in range-triggers.json, and range-triggers rows are not area rows of location steps (checked by levelRow join). So one 434 never fires both.
  - Implementation guard: if a levelRow is in both tables, prefer `arrive` and do not send `range`.
- `pos` (L51, default on): a new evaluator next to range_flow's position fallback (on_pos/recheck; same tracker, timers, GRACE_S).
  - Armed rows: the levelType 51 area rows of the current step of every active quest in this territory.
  - Inside means horizontal distance ≤ the row radius and |dy| ≤ 2.0. The 2.0 is an implementation_choice: the Level sheet gives no height.
  - Once inside, it sends `arrive` with `source: server-pos`, once per (quest, seq, row).
  - It must not depend on `OF_QUEST_RANGE`.

**F8. Combat** (`OF_QUEST_EOBJ_COMBAT=refuse` only): in `route_quest_eobj`, before the cast or scene, check the front's combat flag (the one behind the `COMBAT True` log line) and call `stop('in combat')` with result 0.

**F9. `check_capabilities.py`.** Also parse `SWITCHED_CAPABILITIES = {…}` (Python) and `SwitchedCapabilities = new Dictionary<string,string>{ ["…"]="…" }` (C#). Compare the name→switch maps. Exit 1 on any difference.

### 3.3 State machine (one click; the existing Session is the record)

```
IDLE --CT3 select--> IDLE (log only)
IDLE --Talk766(target,handler)--> RESOLVE
RESOLVE: npc table -> eobj (placement table / targetEobj levelRow / allow-list level row)
   not eobj ............................................ existing NPC/aetheryte routes
   eobj, handler kind != Quest ......................... old route (safety net start+finish)
   eobj, Quest handler -> EventStart sent -> CHECK
CHECK (any failure = EventFinish, result 1, no scene; reason logged, as stop()):
   served or allow-listed / plan installed / quest active / interaction at mirror seq /
   hand-over / fade / battle filters (unchanged) / combat (F8) / credited (F5)
   ok -> CAST if a cast plan exists (and not a battle prompt) else SCENE
CAST (waiting='cast'): AC cat 3 {1,row}; timer secs
   moved > 1 m -> AC 15 + EventFinish(0) -> IDLE
   timer -> AC cat 3 {0,row} -> SCENE
   session replaced / zone change -> dropped (event-abort-cleanup spec owns the client release)
SCENE (waiting='return'): EventPlay plan[0]; return status != 0 -> EventFinish(0) -> IDLE
   return ok, run emits completing talk (C1) or appended interact (L45 click) -> RULES
   return ok, no rules op (non-completing / S) -> next plan scene or EventFinish(1) -> IDLE
RULES (waiting='rules', RULES_WAIT_S timeout -> EventFinish(0)):
   accepted -> UpdateQuest(entry incl. credited) + deferred packets (EventFinish 1) -> IDLE
   refused  -> EventFinish(0) -> IDLE
```

L51 has no session of its own: the 434 safety net answers, and the `arrive` op is sent alongside (as range_flow does today).

## 4. Rules-host protocol additions

### 4.1 Effective served set (C#)

In `src/Reimagined.Runs/ClientQuests.cs`:
- Keep the literal at :105.
- Add `public static readonly IReadOnlyDictionary<string,string> SwitchedCapabilities = new Dictionary<string,string>{ ["eobj-interact"] = "OF_QUEST_EOBJ_SERVE" };`.
- Add `public static bool Served(string c) => FrontServedCapabilities.Contains(c) || (SwitchedCapabilities.TryGetValue(c, out var sw) && Environment.GetEnvironmentVariable(sw) == "1");`.
- `Reachable` (:116) uses `Served`.
- `QuestHost.EventEnemiesEnabled` (QuestHost.cs:26) uses `QuestCatalog.Served`. For event-enemies nothing changes, because it is not in the map.

Side effect, by design and only under the switch: quests that become Reachable lock their class actions until completion (RunService.cs:927-934). The implementer must run the skill-lock checks with the switch on and off.

### 4.2 Ops (QuestHost.Handle, QuestHost.cs:94-125)

| Op | Message | Rules | Refusals (quest unchanged) |
|---|---|---|---|
| `interact` (existing) | `{questId, seq?, eobj, instance?, action?}` | as today. New: when `seq` is present and ≠ the current seq, refuse `stale-seq` | existing + `stale-seq` |
| `arrive` (new; only with SERVE and `OF_QUEST_LOCATION` containing `range` or `pos`, else `unknown-op` as now) | `{questId, levelRow, source}` | `QuestRules.Arrive`: current step type ∈ {wait-at-location, investigate, enter-area}, `AreaRows` contains `levelRow` with levelType 51; then `Credit(q, p, st, levelRow, st.Qty)` | not-active, not-a-location-step, wrong-area, already-credited |
| `talk` (extended; only when `OF_QUEST_LOCATION` contains `talk`) | unchanged | `Talk` (ClientQuests.cs:542) also accepts `investigate` / `enter-area` steps when `npc ∈ TargetNpcs` and an area row of that step has levelType 8 with object = npc | unchanged |
| `complete` / `accept` on an EObj (only with SERVE) | the front sends `npc` = EObj base and `eobj` = the same base from an eobj session (`rewrite_rules` extended to `complete` and `accept`) | `CompleteBlock` also passes when `eobj > 0` and the report step's `TargetEobjs` contains it | unchanged |

### 4.3 Location rule per area-row type (QuestStepDef gains `AreaRows`)

- `QuestStepDef.AreaRows : IReadOnlyList<QuestAreaRow(int TodoIndex, int LevelId, int LevelType, int ObjectId, int Territory, double X, double Y, double Z, double Radius)>`.
- It is parsed from playable.json `steps[].areaRows[].rows[]` (keys `levelId`, `levelType`, `object`, `territoryId`, `position`, `radius`; `todoIndex` from the parent). The key is optional, so older lists load unchanged.
- L45 credits through `interact` (eobj = object, instance = levelId). The existing `wrong-eobj-instance` check works because levelId = instance (§1.2).

### 4.4 Credited keys in every entry

- `QuestHost.Entry` (QuestHost.cs:50) adds `credited = p.Credited` for the current step, as a `long[]` that may be empty. Same for `QuestRules.View`.
- The front mirror stores `entry['credited']`. It arrives in quest-state (zone change, relog) and in quest-result / quest-update.
- Persistence: `QuestProgress.Credited` is a property of the saved progress (ClientQuests.cs:288). A test must prove that it survives a save/load round trip (OPEN until tested).

## 5. Quest-definition fields and data files

**Per step (playable.json / lane files):**
- `type`; `targetEobj[] {eobjId, levelRow, territoryId, position}`; `todos[] {qty, counter}`; `interactions[]` (scene map); and `areaRows[] {todoIndex, rows[] {levelId, levelType, object, territoryId, position, radius}}`.
- All already exist in definitions-e25d.json. The rules must start reading `areaRows`.

**New `data/original-client/quests/event-actions.json`** (generator `tools/original-client/quests/build_event_actions.py`):
- `rows: {id: {name, castTime, start, loop, end}}` from the installed EventAction sheet (MEASURED-static).
- `quests: {questId: {define: row}}` from msq-arr.json and class-*.json `defines` whose key starts with `EVENT_ACTION` (client-lua-static).
- Pick rule (same as station_flow.py:540-551): EVENT_ACTION_SEARCH, else the only define, else no cast. Record the pick as INFERRED.

**Registration (choose one; recommendation I2):**
- **I1**: rerun build_playable_e25d.py with `--served-extra eobj-interact`. The quests are written into playable.json and are inert without the switch, because F1 and §4.1 gate them. Costs:
  - playable.json bytes change (187 rows today), so existing count assertions break;
  - every order-dp step needs a generator policy change.
- **I2 (recommended)**: a serve set `data/original-client/quests/serve/eobj-interact.json` = `{quests: [<definition record>…], source: {questId: "<lane>/FINAL/… or definitions-e25d.json"}}`. Build it from the lane FINAL files (definition source per §10) or from definitions-e25d.json for the 40 quests without a lane.
  - Load it exactly like the trial merge (QuestTrial.Resolve writes a merged playable copy under the state folder; quest_trial.apply merges on the front) when `OF_QUEST_EOBJ_SERVE=1`, on both sides.
  - Scene maps come from `serve/scenes/<id>.json` (the lane's `e27-<lane>/scenes/<id>.json` if present, else data/original-client/quests/scenes/<id>.json).
  - Why I2: playable.json and Play-Original stay byte-identical; one line turns it off; it reuses a mechanism with tests.
- **Lane files.** A lane's FINAL is a patch. `data/original-client/quests/e27-<lane>/<id>.json` exists only after the integrator applies it (`git apply --check` first). The serve-set builder must run after integration and must fail loudly on a missing lane file.
- **Version choice where several exist:**
  - 66003: trial/66003.json is the version played live (live3.md:43-53). gap-order-6 pins the same order-dp rows statically. Use trial/66003.json for its steps and scenes; keep gap-order-6's evidence block as a cross-check.
  - 65913: trial/65913.json is the only record. It is not the live-played one: live3 blocked it on the level (live3.md:36-41).
  - 65915: the gap-cap-1 record wins. It is the full definitions-e25d record plus evidence; trial/65915.json is a trial-shaped copy. Register it once.
  - Codex takeover2 has proposals for gap-order-4 and gap-order-6. They were compared and not used (work/e28/plan.md table, rows 14-19); use the lane FINAL.
- **Admission into the serve set:**
  - Every completing target of every interact-eobj step must resolve to a placement in the quest's territory: npcs/<territory>.json `eobjs` by base, or `targetEobj.levelRow`.
  - The §10 "gates" column lists targets with no placement row in any npcs table. That is a lower bound; the builder must recheck by (territory, instance).
  - Quests with an unresolvable target, and the ACT quests, stay closed with the gap written into the serve file's `closed[]`.
  - Run `tools/job_audit/check_enemy_names.py` if the set includes kill or event-enemy steps (spawn sources change).

## 6. Offline tests (no client; ephemeral loopback ports or fake connections; temp save dirs)

**Front** (extend `work/original-client-run/test_station_flow.py`; new `test_eobj_serve.py`):
1. **Switch-off identity.** With no switch, `served_capabilities()` == literal. `_available`, `on_talk` and the packets for 66003/65913 trial fixtures are byte-identical to a golden recorded before the change.
2. **SERVE route without allow-list.** A synthetic quest with a seq-2 interact-eobj step of three objects (66003 shape) and an empty allow-list:
   - a Talk 766 `b2f43b00 01000000 d3010100 00000000` produces EventStart + EventPlay scene 2;
   - return 710 `[0,0]` produces exactly one `interact {questId 66003, seq 2, eobj 2001237, instance 3929266}`;
   - the accepted answer produces UpdateQuest then EventFinish result 1.
3. **4th dword.** The same Talk with `000018c3` behaves identically.
4. **Repeat guard.** The mirror entry `credited:[2001238]` with REPEAT=finish produces EventStart + EventFinish(1), no EventPlay and no rules message. REPEAT=replay produces today's packets.
5. **`scenesBlocked` clearing.** A served quest whose interact-eobj step has `scenesBlocked` and a completing EObj interaction is available; without the interaction it is not.
6. **Cast `sheet`.** Row 1 gives AC cat 3 {1,1,0x4000004E} and a 2.0 s timer; row 16 gives 5.0 s.
   - Movement > 1 m gives AC 15 {0,4,row,1} + EventFinish(0), no rules op.
   - CARRIER=act gives op 791 with target = the object.
   - ORDER=after gives EventPlay, then the cast after the first return.
7. **L45 click.** 65618 seq 1 (EObj 2004661, Level 5035253, terr 156): the click plays scene 3, and the return produces `interact {eobj 2004661, instance 5035253}`. With LOCATION=none it produces no rules op.
8. **L51.**
   - `pos`: standing inside a levelType 51 row of 66883 seq 2 for GRACE_S sends `arrive` once; leaving and re-entering sends nothing more.
   - `range`: a synthetic 434 whose `arg` is that row sends `arrive` once, and the type-10 EventStart/EventFinish bytes are unchanged.
   - A row present in both range-triggers.json and the area rows sends `arrive`, not `range`.
9. **Combat=refuse.** With the combat flag set, a click finishes with result 0 and no scene.
10. **Zone change.** The cast or scene session is dropped and no stale timer fires (`cast_finish` returns None).

**Rules** (`src/Reimagined.Server.Checks` or the existing ClientQuests tests):
11. `Served("eobj-interact")` follows the environment. `Reachable` of a served quest flips with the switch. The skill-lock list differs only by those quests.
12. `interact` with `seq` stale gives `stale-seq`. Three distinct objects give 1/2/3, then seq 255. A repeat gives `already-credited`.
13. `QuestProgress.Credited` survives a save → load in a temp dir, and the entry JSON carries `credited`.
14. `arrive`: right row advances; wrong row gives `wrong-area`; non-location step gives `not-a-location-step`; switch off gives `unknown-op`.
15. Extended `talk` on an investigate L8 step (66336 seq 1, npc 1000100) advances only with LOCATION containing `talk`.
16. `complete` on an EObj receiver (66751 seq 255, 2003023) passes only with SERVE.
17. `tools/claude/check_capabilities.py` exits 0 with matching maps, 1 when one map differs.

**Fast tier:** `sh work/e14/run-suites.sh work/e28/w-eobj fast` after the rules rebuild (`sh work/original-front-build.sh`).

## 7. Live-checklist lines (for work/e28/live-checklist.md, one per INFERRED piece)

- EObj general serve (SERVE=1): a non-allow-list quest, e.g. 65913 蒼月茸 in 148. Look for four clicks counted 1-4, then the report offered. Off: `OF_QUEST_EOBJ_SERVE=` (unset).
- Cast bar `OF_QUEST_EOBJ_CAST=sheet`: look for a 2 s bar 實行 (row 1) before the scene, and whether walking cancels it. Alternatives: `OF_QUEST_EOBJ_CAST_CARRIER=act`; `OF_QUEST_EOBJ_CAST_ORDER=after`; `OF_QUEST_EOBJ_CAST=0` turns it off.
- Credited object (`OF_QUEST_EOBJ_REPEAT=finish`): a second click on the same soil plays nothing and does not lock the player. Does the glow stay (it is OPEN whether it should)? Alternative `replay`.
- L45 wait-at-location click (`OF_QUEST_LOCATION` contains `click`): 65618 at EObj 2004661 (156, 83.2/31.2/-741.2). Look for scene 3, then the ToDo ticks and seq 2 talk is offered. Alternative: `OF_QUEST_LOCATION=talk,range,pos` (position credit).
- L51 area (`pos`, implementation_choice): an enter-area quest, e.g. 66883 seq 2. Look for the ToDo ticking when the character stands in the area, and whether the client itself sends a 434 there (SCENEPROBE). Alternative: `OF_QUEST_LOCATION=click,talk,range` (client 434 only).
- L8 investigate (`talk`): 66336 seq 1 at 1000100 in 132. Look for scenes 2/3 played, then seq 2. Off: drop `talk` from `OF_QUEST_LOCATION`.
- In-combat click: with `allow`, note whether the original client shows an "in combat" message. Alternative `OF_QUEST_EOBJ_COMBAT=refuse`.
- EObj report (66751 / 65768): the reward window appears from the object. Off: unset SERVE.

Play-Trial.cmd lines to add (each line can be deleted on its own):

```
set OF_QUEST_EOBJ=1
set OF_QUEST_EOBJ_SERVE=1
set OF_QUEST_LOCATION=click,talk,pos
set OF_QUEST_EOBJ_CAST=sheet
set OF_QUEST_EOBJ_REPEAT=finish
```

## 8. Variants where evidence is ambiguous (summary)

| Question | Chosen (why) | Alternatives (switch value) |
|---|---|---|
| Capability gate shape | effective set = literal ∪ switched map (keeps Play-Original identical; check tool stays regex-valid) | edit the literals once live confirms (final step, deletes the map entry) |
| Registration | I2 serve set (no playable.json change) | I1 generator `--served-extra` |
| Cast carrier | AC 921 cat 3 (existing code and test; case 3 is shared, verified.md:26) | `act` |
| Cast time | sheet CastTime (MEASURED-static) | `<s>[:row]` explicit |
| Cast order | before scene | `after` |
| Repeat click | finish, no scene (the original has no replay: live3 defect #5) | `replay` |
| L45 credit | click on the EObj (it is the step's only target) | `pos` |
| L51 credit | server position (`pos`): no client listener rows exist for these areas | `range` (client 434 only) |
| Combat | allow (client sends it) | `refuse` |

## 9. OPEN

- The meaning of Talk 766 +0xc (`000018c3` on the stele).
- Whether the original hides or dims a credited object. This belongs to quest-var-sync (per-object flag bit, Sapphire SubFst014). The `credited` keys of §4.4 are the input that spec needs.
- Which define each quest scene uses for its cast. Interrupt rules of the cast (movement, damage).
- Why the L45 interactions are non-completing in the scene map. Whether a 434 also exists for them.
- The ACT steps are action hits on objects, not clicks:
  - ARC: 65582, 65603, 65604, 65670 (action 97);
  - PGL: 66091, 66234 (action 53; their v2 token is combo-credit).

  Evidence: ClassAdvance.cs:17-41 Goal.Action, MEASURED-static; the reference ClsArc001 is a clue. The carrier (an ActionRequest 473 with the object as target?) is OPEN. Their targets also have no placement row. They stay closed with "action-on-object carrier OPEN; placement missing".
- Order-dp scenes. 122 of the 186 carry the gate "mapped by order alone". Served quests play the best-ranked interaction (`pick_interaction`); each is INFERRED and needs a checklist entry when the quest is first played.

## 10. Quests

Counts:
- Mechanism counts are in §0.
- Placement gap: 13 quests have an interact-eobj target (base id) with no row in any npcs/<territory>.json and no `levelRow`; listed in the "gates" column. This is a lower bound, because the check matched by base in any territory, not by (territory, instance).
- Lanes: every v2 `definitionLane` below has a `FINAL/READY.md` (checked by glob). 40 quests have no lane; their source is definitions-e25d.json (plus trial/ for 65913 and 66003).
- Q1 lists the 38 quests for which eobj-interact is the only closed token. After serving, each still needs the gates in its last column. "order-dp" means it plays with INFERRED scenes plus a checklist line.
- **Natural reachability.** Serving eobj-interact alone makes **0 of the 38** naturally reachable today.
  - 37 have a prerequisite that is not playable (v2 `upstreamNotPlayable`, prerequisites column). Example: 66003 needs 66002, which station-trial.json `notListed` holds for K2 + emote + eobj + hand-over.
  - The 38th, 65582 (upstream playable), is an ACT quest and stays closed.
  - They open only together with the chains before them: event-enemies, quest-battle, instance-duty and the lanes in work/e28/plan.md (c). Until then each needs questgrant to test, which is not normal play.
- Q2 lists the other 148 with their remaining tokens.

### Q1. Sole capability (38)

Mechanism `ACT<n>` = ClassAdvance.cs Goal.Action n on an interact-eobj step (an action used on the object, carrier OPEN; stays closed).

| quest | name | Lv | kind | mechanisms | definition source | prerequisites (v2) | other gates (playable-blocked-e25d / placement) |
|---|---|---|---|---|---|---|---|
| 65711 | 尋找測量器材 | 4 | main | C1 | definitions-e25d.json | all [69390]; not playable: [65981] | steps [1] are mapped by order alone (order-dp); target EObj with no placement row: 2000141,2000147,2000148,2000149 |
| 65582 | 雙眼與單弓 | 5 | class | ACT97 | definitions-e25d.json | any [65557, 65755] (all playable) | steps [1] are mapped by order alone (order-dp); target EObj with no placement row: 2000925,2000926,2000927,2000928,2000929,2000930,2000931,2000934 |
| 66003 | 芳香的陸上勇者 | 5 | main | C1 | gap-order-6 FINAL patch -> e27-gap-order-6/66003.json; trial/66003.json | all [66002]; not playable: [66002] | steps [1, 2] are mapped by order alone (order-dp) |
| 65603 | 蕾伊・阿里亞珀的弓術訓練 | 10 | class | ACT97 | gap-order-4 FINAL patch -> e27-gap-order-4/65603.json | all [65582, 65557]; not playable: [65582] | steps [2] are mapped by order alone (order-dp); target EObj with no placement row: 2000936,2000937,2000938,2000939,2000940,2001171,2001173,2001174 |
| 65670 | 蕾伊・阿里亞珀的弓術訓練 | 10 | class | ACT97 | definitions-e25d.json | all [65582, 65667]; not playable: [65582] | steps [2] are mapped by order alone (order-dp); target EObj with no placement row: 2000955,2000956,2000957,2000958,2000959,2001175,2001177,2001178 |
| 65913 | 蒼月茸的威脅 | 10 | main | C1 | trial/65913.json | all [65912]; not playable: [65665] | - |
| 65915 | 潛入牧場的黑影 | 10 | main | C1 scene-only | gap-cap-1 FINAL patch -> e27-gap-cap-1/65915.json; trial/65915.json | all [65913]; not playable: [65913] | - |
| 66043 | 海都與沙都 | 14 | main | L45 L8 scene-only | definitions-e25d.json | all [65985]; not playable: [65985] | steps [1, 2, 4, 5, 6, 8] are mapped by order alone (order-dp) |
| 66064 | 海都與森都 | 14 | main | L45 L8 scene-only | gap-order-5 FINAL patch -> e27-gap-order-5/66064.json | all [66088]; not playable: [66088] | steps [2, 4, 5, 6, 8] are mapped by order alone (order-dp) |
| 66082 | 森都與沙都 | 14 | main | L45 L8 scene-only | definitions-e25d.json | all [66081]; not playable: [66081] | steps [1, 2, 4, 5, 6, 8] are mapped by order alone (order-dp) |
| 66156 | 救濟之光 | 18 | main | C1 scene-only | definitions-e25d.json | all [66155]; not playable: [66154] | steps [1, 2, 3, 4, 5] are mapped by order alone (order-dp) |
| 66158 | 空虛的財富 | 19 | main | C1 | definitions-e25d.json | all [66157]; not playable: [66157] | steps [2] are mapped by order alone (order-dp) |
| 66047 | 英雄之卵 | 20 | main | C1 | gap-data-4 FINAL patch -> e27-gap-data-4/66047.json | all [65879]; not playable: [65879] | steps [2] have no scene mapping |
| 66323 | 怨念之岩 | 28 | main | C1 | definitions-e25d.json | all [69400]; not playable: [69399] | steps [1, 2] are mapped by order alone (order-dp) |
| 66336 | 白百合的秘密 | 28 | main | L8 | gap-cap-1 FINAL patch -> e27-gap-cap-1/66336.json | all [66335]; not playable: [66335] | - |
| 66621 | 詩與弓交織的旋律 | 30 | job | C1 L8 | job-BRD FINAL patch -> e27-job-BRD/66621.json | all [65612, 66049]; not playable: [65612, 66216, 66217, 66218] | steps [2, 3, 4] are mapped by order alone (order-dp); target EObj with no placement row: 2002364 |
| 67096 | 培育陸行鳥的秘訣 | 30 | other | C1 L8 | gap-order-6 FINAL patch -> e27-gap-order-6/67096.json | all [66698]; not playable: [66698] | not an MSQ or class/job quest (groups ['unlock:mounts']); steps [1] are mapped by order alone (order-dp) |
| 66384 | 友情之果 | 33 | main | C1 | gap-order-6 FINAL patch -> e27-gap-order-6/66384.json | all [66382]; not playable: [66368] | steps [1] are mapped by order alone (order-dp) |
| 66392 | 口哨隨風 | 33 | main | C1 | definitions-e25d.json | all [66391]; not playable: [66391] | steps [1] are mapped by order alone (order-dp) |
| 66634 | 找回失去的記憶 | 35 | job | C1 | job-SCH FINAL patch -> e27-job-SCH/66634.json | all [66633]; not playable: [66633] | steps [1, 2] are mapped by order alone (order-dp) |
| 66447 | 線索 | 38 | main | C1 L8 scene-only | definitions-e25d.json | all [66446]; not playable: [66446] | steps [1, 2, 3, 4] are mapped by order alone (order-dp) |
| 66492 | 翻越火牆 | 41 | main | C1 L8 | definitions-e25d.json | all [66491]; not playable: [66488] | steps [1, 2, 3] are mapped by order alone (order-dp) |
| 66517 | 雪中的腳印 | 44 | main | C1 scene-only | definitions-e25d.json | all [66516]; not playable: [66055] | steps [1, 2, 3, 4, 5, 6] are mapped by order alone (order-dp) |
| 66618 | 偉人的足跡 | 45 | job | C1 scene-only | job-WHM FINAL patch -> e27-job-WHM/66618.json | all [66617]; not playable: [66617] | steps [1, 3, 5] are mapped by order alone (order-dp) |
| 66625 | 渴求淨罪之地 | 45 | job | C1 | job-BRD FINAL patch -> e27-job-BRD/66625.json | all [66624]; not playable: [66624] | steps [1] are mapped by order alone (order-dp) |
| 69407 | 另一類軍裝 | 45 | main | L8 | gap-data-1 FINAL patch -> e27-gap-data-1/69407.json | all [66538]; not playable: [66538] | kill target BNpcBase 55 has no BNpcName |
| 65605 | 追蹤內鬼 | 50 | main | C1 L45 | gap-order-6 FINAL patch -> e27-gap-order-6/65605.json | all [65598]; not playable: [65589] | steps [4] are mapped by order alone (order-dp) |
| 65618 | 賢人穆恩布瑞達 | 50 | main | L45 | gap-cap-1 FINAL patch -> e27-gap-cap-1/65618.json | all [69423]; not playable: [65614] | - |
| 65771 | 主與僕 | 50 | job | C1 | gap-order-5 FINAL patch -> e27-gap-order-5/65771.json | all [65770, 65964]; not playable: [65770, 65963] | steps [3, 4, 5] are mapped by order alone (order-dp) |
| 65901 | 收繳來的武器 | 50 | main | C1 scene-only | gap-order-6 FINAL patch -> e27-gap-order-6/65901.json | all [65900]; not playable: [65900] | steps [1] are mapped by order alone (order-dp) |
| 65956 | 塔塔露的憂鬱 | 50 | main | C1 | gap-cap-2 FINAL patch -> e27-gap-cap-2/65956.json | all [70127]; not playable: [70127] | - |
| 65957 | 進擊的塔塔露 | 50 | main | C1 scene-only | definitions-e25d.json | all [65956]; not playable: [65956] | steps [3] are mapped by order alone (order-dp) |
| 65960 | 乙太學者的再次調查 | 50 | main | C1 | gap-order-5 FINAL patch -> e27-gap-order-5/65960.json | all [65959]; not playable: [65959] | steps [1, 2] are mapped by order alone (order-dp) |
| 65962 | 廢棄月臺的偶遇 | 50 | main | C1 L45 | definitions-e25d.json | all [65961]; not playable: [65958, 65960] | steps [4] are mapped by order alone (order-dp) |
| 65965 | 犧牲與誓言 | 50 | main | C1 | gap-order-1 FINAL patch -> e27-gap-order-1/65965.json | all [65905]; not playable: [65905] | steps [1] are mapped by order alone (order-dp) |
| 66121 | 傳說中的戰技 | 50 | job | C1 L51 | job-WAR FINAL patch -> e27-job-WAR/66121.json | all [66590, 65964]; not playable: [65963, 66590] | steps [2, 3] are mapped by order alone (order-dp) |
| 66751 | 食人莊園 | 50 | other | scene-only | gap-data-2 FINAL patch -> e27-gap-data-2/66751.json | all [70058]; not playable: [70058] | not an MSQ or class/job quest (groups ['unlock:dungeon-unlock']); receiver ENpc 2003023 (莊園大門) is not in the placement files (territory 148); report on EObj [2003023] |
| 66883 | 異邦的來訪者 | 50 | main | L51 | definitions-e25d.json | all [66882]; not playable: [66882] | steps [3] are mapped by order alone (order-dp) |

### Q2. With other closed capabilities (148)

| quest | name | Lv | kind | other tokens | mechanisms | definition source |
|---|---|---|---|---|---|---|
| 65583 | 無懼的尖槍 | 5 | class | event-enemies | scene-only | class-LNC FINAL patch -> e27-class-LNC/65583.json |
| 65584 | 土之試煉 | 5 | class | event-enemies | scene-only | class-CNJ FINAL patch -> e27-class-CNJ/65584.json |
| 65646 | 擊滅粉碎團 | 5 | class | event-enemies | L8 | gap-cap-2 FINAL patch -> e27-gap-cap-2/65646.json |
| 65849 | 豪傑的試練與責任 | 5 | class | quest-battle | C1 L51 scene-only | class-MRD FINAL patch -> e27-class-MRD/65849.json |
| 65883 | 迫近之危 | 5 | class | event-enemies,event-npc | C1 scene-only | definitions-e25d.json |
| 65981 | 追蹤可疑者 | 5 | main | quest-battle | C1 | definitions-e25d.json |
| 65991 | 創造現實的魔紋 | 5 | class | event-enemies | C1 scene-only | gap-data-4 FINAL patch -> e27-gap-data-4/65991.json |
| 66002 | 倒賣的疑惑 | 5 | main | emote,event-enemies | C1 scene-only | definitions-e25d.json |
| 66079 | 海詞石窟的潛伏者 | 5 | main | quest-battle | C1 scene-only | definitions-e25d.json |
| 66090 | 堅若磐石 | 5 | class | event-enemies | C1 scene-only | class-PGL FINAL patch -> e27-class-PGL/66090.json |
| 65571 | 勇氣之卵石 | 10 | class | event-enemies | scene-only | class-LNC FINAL patch -> e27-class-LNC/65571.json |
| 65627 | 風之試煉 | 10 | class | event-enemies,quest-battle | C1 scene-only | class-CNJ FINAL patch -> e27-class-CNJ/65627.json |
| 65679 | 勇氣之卵石 | 10 | class | event-enemies | scene-only | class-LNC FINAL patch -> e27-class-LNC/65679.json |
| 65683 | 風之試煉 | 10 | class | event-enemies,quest-battle | C1 scene-only | class-CNJ FINAL patch -> e27-class-CNJ/65683.json |
| 65797 | 折斷長槍的劍光 | 10 | class | event-enemies,quest-battle | L45 | definitions-e25d.json |
| 65824 | 折斷長槍的劍光 | 10 | class | event-enemies,quest-battle | L45 | gap-order-4 FINAL patch -> e27-gap-order-4/65824.json |
| 65884 | 凋零之危 | 10 | class | event-enemies | C1 scene-only | gap-data-6 FINAL patch -> e27-gap-data-6/65884.json |
| 65885 | 凋零之危 | 10 | class | event-enemies | C1 scene-only | gap-data-1 FINAL patch -> e27-gap-data-1/65885.json |
| 65917 | 調查飛行的魔物 | 10 | main | event-enemies | scene-only | gap-cap-2 FINAL patch -> e27-gap-cap-2/65917.json |
| 65923 | 取回遺留的貨物 | 10 | main | event-enemies | scene-only | gap-cap-3 FINAL patch -> e27-gap-cap-3/65923.json |
| 65939 | 燈塔異狀 | 10 | main | event-enemies | C1-noncompleting scene-only | definitions-e25d.json |
| 65993 | 策劃戰術的關鍵 | 10 | class | quest-battle | scene-only | gap-data-6 FINAL patch -> e27-gap-data-6/65993.json |
| 66091 | 疾風迅雷 | 10 | class | combo-credit | ACT53 scene-only | class-PGL FINAL patch -> e27-class-PGL/66091.json |
| 66234 | 疾風迅雷 | 10 | class | combo-credit | ACT53 scene-only | class-PGL FINAL patch -> e27-class-PGL/66234.json |
| 69389 | 其名為屈伊伯龍男爵 | 10 | main | event-enemies | scene-only | gap-cap-3 FINAL patch -> e27-gap-cap-3/69389.json; trial/69389.json |
| 65950 | 烈火中的勝利號 | 14 | main | quest-battle | L51 scene-only | gap-data-1 FINAL patch -> e27-gap-data-1/65950.json |
| 65983 | 大樹之蔭下蠢動的黑暗 | 14 | main | quest-battle | L51 L8 | gap-cap-2 FINAL patch -> e27-gap-cap-2/65983.json |
| 66087 | 至寶的暗影 | 14 | main | quest-battle | L45 | gap-cap-3 FINAL patch -> e27-gap-cap-3/66087.json |
| 65591 | 實力的證明 | 15 | class | event-enemies,quest-battle,wait-at-location | L45 scene-only | class-LNC FINAL patch -> e27-class-LNC/65591.json |
| 65604 | 西爾瓦爾的弓術訓練 | 15 | class | quest-battle | ACT97 L45 | definitions-e25d.json |
| 65628 | 水之試煉 | 15 | class | event-enemies,quest-battle,use-action | scene-only | class-CNJ FINAL patch -> e27-class-CNJ/65628.json |
| 65680 | 沉默的悲鳴 | 15 | class | quest-battle | L45 scene-only | gap-data-4 FINAL patch -> e27-gap-data-4/65680.json |
| 65681 | 以命換金 | 15 | class | quest-battle | scene-only | gap-cap-2 FINAL patch -> e27-gap-cap-2/65681.json |
| 65798 | 箭雨中的勝機 | 15 | class | event-enemies,quest-battle | scene-only | gap-data-6 FINAL patch -> e27-gap-data-6/65798.json |
| 65852 | 斧刃之聲 | 15 | class | event-enemies | C1 scene-only | class-MRD FINAL patch -> e27-class-MRD/65852.json |
| 65886 | 狂猛之危 | 15 | class | quest-battle | L45 | definitions-e25d.json |
| 65994 | 淒慘的臨檢戰術 | 15 | class | event-enemies,quest-battle | L45 scene-only | gap-data-1 FINAL patch -> e27-gap-data-1/65994.json |
| 66094 | 鬥魂不再 | 15 | class | quest-battle | L45 | class-PGL FINAL patch -> e27-class-PGL/66094.json |
| 66154 | 背後的同謀 | 17 | main | event-enemies | scene-only | gap-cap-4 FINAL patch -> e27-gap-cap-4/66154.json |
| 65592 | 命運的長槍 | 20 | class | quest-battle,wait-at-location | C1 L45 | class-LNC FINAL patch -> e27-class-LNC/65592.json |
| 65606 | 射向黑暗之箭 | 20 | class | quest-battle | C1 L45 | job-BRD FINAL patch -> e27-job-BRD/65606.json |
| 65629 | 希爾菲的試煉 | 20 | class | event-enemies | scene-only | class-CNJ FINAL patch -> e27-class-CNJ/65629.json |
| 65682 | 消逝之星 | 20 | class | event-enemies,quest-battle,use-action | scene-only | gap-data-5 FINAL patch -> e27-gap-data-5/65682.json |
| 65799 | 蠢動的黑暗 | 20 | class | quest-battle | C1 scene-only | job-PLD FINAL patch -> e27-job-PLD/65799.json |
| 65879 | 凶猛火神伊弗利特 | 20 | main | instance-duty,quest-battle | L45 | gap-cap-1 FINAL patch -> e27-gap-cap-1/65879.json |
| 65887 | 圍困之危 | 20 | class | quest-battle | C1 L45 L8 | gap-order-3 FINAL patch -> e27-gap-order-3/65887.json |
| 65995 | 固執的夾擊戰術 | 20 | class | quest-battle | L45 scene-only | job-SCH FINAL patch -> e27-job-SCH/65995.json |
| 66098 | 點燃鬥魂 | 20 | class | event-enemies,quest-battle | scene-only | job-MNK FINAL patch -> e27-job-MNK/66098.json |
| 66255 | 陌生人 | 21 | main | event-enemies | scene-only | gap-cap-1 FINAL patch -> e27-gap-cap-1/66255.json |
| 66274 | 穿針引線 | 23 | main | event-enemies | scene-only | gap-cap-2 FINAL patch -> e27-gap-cap-2/66274.json |
| 69398 | 浮出水面的犯人 | 23 | main | event-enemies,quest-battle | scene-only | gap-data-6 FINAL patch -> e27-gap-data-6/69398.json |
| 65607 | 霧中的歧路 | 25 | class | quest-battle | L45 scene-only | job-BRD FINAL patch -> e27-job-BRD/65607.json |
| 65974 | 功勳卓越之人 | 25 | class | event-enemies | C1 scene-only | class-LNC FINAL patch -> e27-class-LNC/65974.json |
| 65976 | 心為森所惑 | 25 | class | quest-battle | scene-only | class-CNJ FINAL patch -> e27-class-CNJ/65976.json |
| 65996 | 灑脫的佯攻戰術 | 25 | class | emote,event-enemies | C1 scene-only | job-SCH FINAL patch -> e27-job-SCH/65996.json |
| 66102 | 烈火光明星，馳騁奔流星 | 25 | class | quest-battle | C1 scene-only | job-MNK FINAL patch -> e27-job-MNK/66102.json |
| 66292 | 佯動的狼煙 | 25 | main | event-enemies | scene-only | gap-cap-3 FINAL patch -> e27-gap-cap-3/66292.json |
| 66318 | 小阿拉米格的大麻煩 | 27 | main | quest-battle | L51 scene-only | definitions-e25d.json |
| 66322 | 眼中的災禍之光 | 28 | main | event-enemies | scene-only | gap-cap-4 FINAL patch -> e27-gap-cap-4/66322.json |
| 66337 | 達爾坦庫爾家的悲劇 | 28 | main | instance-duty | C1 scene-only | definitions-e25d.json |
| 65612 | 毫無迷惘的眼瞳 | 30 | class | quest-battle | C1 scene-only | job-BRD FINAL patch -> e27-job-BRD/65612.json |
| 65690 | 黑市商人之死 | 30 | class | event-enemies | C1 scene-only | gap-data-1 FINAL patch -> e27-gap-data-1/65690.json |
| 65691 | 觸手可及的勝利 | 30 | class | quest-battle | C1 | gap-cap-3 FINAL patch -> e27-gap-cap-3/65691.json |
| 65749 | 刃與心 | 30 | job | quest-battle | C1 scene-only | gap-cap-4 FINAL patch -> e27-gap-cap-4/65749.json |
| 65855 | 斬斷宿怨之日 | 30 | class | event-enemies,quest-battle | C1 scene-only | job-WAR FINAL patch -> e27-job-WAR/65855.json |
| 65975 | 勇氣的證明 | 30 | class | quest-battle | C1 scene-only | job-DRG FINAL patch -> e27-job-DRG/65975.json |
| 65977 | 領悟自然 | 30 | class | event-enemies,quest-battle | scene-only | job-WHM FINAL patch -> e27-job-WHM/65977.json |
| 66345 | 泰蛋討伐勇武傳 | 30 | main | event-enemies | scene-only | gap-cap-2 FINAL patch -> e27-gap-cap-2/66345.json |
| 66346 | 泰蛋討伐勇武後傳 | 30 | main | event-enemies | scene-only | gap-cap-3 FINAL patch -> e27-gap-cap-3/66346.json |
| 66348 | 維斯凱特的考驗 | 30 | main | event-enemies | C1 scene-only | definitions-e25d.json |
| 66585 | 責任與使命 | 30 | job | quest-battle | L51 | job-WAR FINAL patch -> e27-job-WAR/66585.json |
| 66591 | 自由騎士的誓約 | 30 | job | event-enemies | C1 scene-only | job-PLD FINAL patch -> e27-job-PLD/66591.json |
| 66597 | 亡國的雷鳴 | 30 | job | quest-battle | C1 | job-MNK FINAL patch -> e27-job-MNK/66597.json |
| 66609 | 罪人的低語，命運的神諭 | 30 | job | event-enemies | C1 scene-only | job-BLM FINAL patch -> e27-job-BLM/66609.json |
| 66615 | 偉人的後繼者 | 30 | job | quest-battle | scene-only | job-WHM FINAL patch -> e27-job-WHM/66615.json |
| 69401 | 堅鋼龜的巨蛋 | 30 | main | event-enemies | C1 scene-only | gap-order-6 FINAL patch -> e27-gap-order-6/69401.json |
| 66357 | 烏氏的試煉 | 31 | main | event-enemies | C1 scene-only | definitions-e25d.json |
| 66358 | 蟲肉很美味 | 31 | main | event-enemies | C1 scene-only | definitions-e25d.json |
| 66386 | 人的命運，酒的命運 | 33 | main | event-enemies | scene-only | gap-cap-2 FINAL patch -> e27-gap-cap-2/66386.json |
| 66391 | 永遠的海雄旅團 | 33 | main | event-npc | C1 scene-only | gap-data-3 FINAL patch -> e27-gap-data-3/66391.json |
| 66393 | 憤怒土神泰坦 | 34 | main | instance-duty | C1 | definitions-e25d.json |
| 65751 | 朧與鴉 | 35 | job | quest-battle | C1 scene-only | gap-data-4 FINAL patch -> e27-gap-data-4/65751.json |
| 66457 | 獻給親愛的戰友 | 35 | other | instance-duty | C1 scene-only | gap-unlock-1 FINAL patch -> e27-gap-unlock-1/66457.json |
| 66598 | 藍色的戰場 | 35 | job | event-enemies | C1 scene-only | job-MNK FINAL patch -> e27-job-MNK/66598.json |
| 66610 | 預言的時刻，獻祭的鮮血 | 35 | job | event-enemies | C1 scene-only | job-BLM FINAL patch -> e27-job-BLM/66610.json |
| 66422 | 冰雪大地 | 36 | main | event-enemies | scene-only | gap-cap-4 FINAL patch -> e27-gap-cap-4/66422.json |
| 66425 | 回收遺失的貨物 | 36 | main | event-enemies | scene-only | gap-cap-3 FINAL patch -> e27-gap-cap-3/66425.json |
| 65753 | 靜與動 | 40 | job | quest-battle | L45 | definitions-e25d.json |
| 66475 | 埋藏在雪中的真相 | 40 | main | event-enemies | C1 scene-only | definitions-e25d.json |
| 66476 | 雪夜的回憶 | 40 | main | emote | C1 L8 | definitions-e25d.json |
| 66477 | 對抗巨龍的歷史 | 40 | main | quest-battle | scene-only | gap-cap-4 FINAL patch -> e27-gap-cap-4/66477.json |
| 66599 | 不和的旋律 | 40 | job | event-enemies | C1 scene-only | job-MNK FINAL patch -> e27-job-MNK/66599.json |
| 66611 | 他鄉的知己，異族的友人 | 40 | job | event-enemies | C1 scene-only | job-BLM FINAL patch -> e27-job-BLM/66611.json |
| 66503 | 瘋狂的歌聲 | 42 | main | quest-battle | L45 scene-only | definitions-e25d.json |
| 69406 | 最後的偏屬性水晶 | 43 | main | event-enemies | scene-only | gap-cap-1 FINAL patch -> e27-gap-cap-1/69406.json |
| 66522 | 變裝潛入作戰 | 44 | main | event-enemies | C1 scene-only | gap-order-6 FINAL patch -> e27-gap-order-6/66522.json |
| 65768 | 攻與守 | 45 | job | event-enemies | C1 scene-only | gap-data-5 FINAL patch -> e27-gap-data-5/65768.json |
| 65769 | 心與行 | 45 | job | quest-battle | scene-only | gap-cap-4 FINAL patch -> e27-gap-cap-4/65769.json |
| 66537 | 帝國頻道阻塞干擾 | 45 | main | event-enemies | scene-only | gap-cap-1 FINAL patch -> e27-gap-cap-1/66537.json |
| 66538 | 另一類軍禮 | 45 | main | event-enemies | scene-only | gap-cap-2 FINAL patch -> e27-gap-cap-2/66538.json |
| 66595 | 各懷異心 | 45 | job | quest-battle | L45 scene-only | job-PLD FINAL patch -> e27-job-PLD/66595.json |
| 66600 | 脈輪的波紋 | 45 | job | event-enemies | C1 scene-only | job-MNK FINAL patch -> e27-job-MNK/66600.json |
| 66601 | 無明的內地 | 45 | job | event-enemies | C1 scene-only | job-MNK FINAL patch -> e27-job-MNK/66601.json |
| 66606 | 雙龍邂逅 | 45 | job | event-enemies | L51 scene-only | job-DRG FINAL patch -> e27-job-DRG/66606.json |
| 66612 | 勸誘的迷霧，陰沉的門扉 | 45 | job | quest-battle | C1 | job-BLM FINAL patch -> e27-job-BLM/66612.json |
| 66613 | 求索的旅途，綢繆的出路 | 45 | job | event-enemies | C1 scene-only | job-BLM FINAL patch -> e27-job-BLM/66613.json |
| 66624 | 罪孽深重的愚者 | 45 | job | quest-battle | C1 scene-only | job-BRD FINAL patch -> e27-job-BRD/66624.json |
| 66630 | 亞拉戈裝束 | 45 | job | event-enemies | L8 | job-SMN FINAL patch -> e27-job-SMN/66630.json |
| 66636 | 還原古代設計 | 45 | job | event-enemies | C1 scene-only | job-SCH FINAL patch -> e27-job-SCH/66636.json |
| 66057 | 逃離中央堡 | 46 | main | emote,quest-battle | C1 scene-only | gap-data-5 FINAL patch -> e27-gap-data-5/66057.json |
| 66540 | 奪取魔導裝甲 | 46 | main | emote,quest-battle | C1 | gap-cap-4 FINAL patch -> e27-gap-cap-4/66540.json |
| 66572 | 賢者行軍行動 | 49 | other | instance-duty | C1 scene-only | gap-data-1 FINAL patch -> e27-gap-data-1/66572.json |
| 70057 | 賢者行軍行動 | 49 | main | quest-battle | C1 | definitions-e25d.json |
| 65589 | 第四分隊的危機 | 50 | main | event-enemies | scene-only | gap-data-3 FINAL patch -> e27-gap-data-3/65589.json |
| 65610 | 剿滅特別行動隊 | 50 | main | event-enemies | C1 scene-only | definitions-e25d.json |
| 65613 | 雪原追擊 | 50 | main | event-enemies | C1 scene-only | gap-data-5 FINAL patch -> e27-gap-data-5/65613.json |
| 65770 | 師與徒 | 50 | job | quest-battle | L45 | gap-cap-1 FINAL patch -> e27-gap-cap-1/65770.json |
| 65900 | 黑市交易 | 50 | main | event-enemies | L51 scene-only | gap-data-5 FINAL patch -> e27-gap-data-5/65900.json |
| 65954 | 交錯的思緒 | 50 | main | event-enemies | scene-only | gap-cap-1 FINAL patch -> e27-gap-cap-1/65954.json |
| 65958 | 大家都愛塔塔露 | 50 | main | event-enemies | scene-only | gap-cap-3 FINAL patch -> e27-gap-cap-3/65958.json |
| 66060 | 超越幻想，究極武器 | 50 | other | instance-duty | scene-only | gap-data-6 FINAL patch -> e27-gap-data-6/66060.json |
| 66596 | 高舉騎士的聖劍 | 50 | job | quest-battle | L51 | job-PLD FINAL patch -> e27-job-PLD/66596.json |
| 66602 | 廢王的回歸 | 50 | job | quest-battle | L51 | job-MNK FINAL patch -> e27-job-MNK/66602.json |
| 66608 | 蒼天之龍騎士 | 50 | job | quest-battle | L51 | job-DRG FINAL patch -> e27-job-DRG/66608.json |
| 66614 | 黑魔的引導，法師的真實 | 50 | job | quest-battle | L51 | job-BLM FINAL patch -> e27-job-BLM/66614.json |
| 66620 | 鎮撫的儀式 | 50 | job | quest-battle | C1 | job-WHM FINAL patch -> e27-job-WHM/66620.json |
| 66626 | 生命的讚歌 | 50 | job | quest-battle | C1 scene-only | job-BRD FINAL patch -> e27-job-BRD/66626.json |
| 66632 | 邪道與正道 | 50 | job | quest-battle | C1 L8 | job-SMN FINAL patch -> e27-job-SMN/66632.json |
| 66655 | 復甦的上古武器（勇悍斧） | 50 | job | instance-duty | C1 | job-WAR FINAL patch -> e27-job-WAR/66655.json |
| 66656 | 復甦的上古武器（無鋒劍柯塔納） | 50 | job | instance-duty | C1 | job-PLD FINAL patch -> e27-job-PLD/66656.json |
| 66657 | 復甦的上古武器（釋法來） | 50 | job | instance-duty | C1 | job-MNK FINAL patch -> e27-job-MNK/66657.json |
| 66658 | 復甦的上古武器（穿心槍蓋博爾格） | 50 | job | instance-duty | C1 | job-DRG FINAL patch -> e27-job-DRG/66658.json |
| 66659 | 復甦的上古武器（星塵杖） | 50 | job | instance-duty | C1 | job-BLM FINAL patch -> e27-job-BLM/66659.json |
| 66660 | 復甦的上古武器（酒神杖） | 50 | job | instance-duty | C1 | definitions-e25d.json |
| 66661 | 復甦的上古武器（月神之弓） | 50 | job | instance-duty | C1 | job-BRD FINAL patch -> e27-job-BRD/66661.json |
| 66662 | 復甦的上古武器（綠瞳列傳） | 50 | job | instance-duty | C1 | job-SMN FINAL patch -> e27-job-SMN/66662.json |
| 66663 | 復甦的上古武器（萬辭全書） | 50 | job | instance-duty | C1 | job-SCH FINAL patch -> e27-job-SCH/66663.json |
| 66726 | 大逆不道 | 50 | main | event-enemies,instance-duty | C1 L51 scene-only | gap-data-1 FINAL patch -> e27-gap-data-1/66726.json |
| 66728 | 白與黑 | 50 | main | event-enemies | L51 scene-only | definitions-e25d.json |
| 66895 | 超越之力與不滅之人 | 50 | main | event-enemies | scene-only | gap-cap-1 FINAL patch -> e27-gap-cap-1/66895.json |
| 67060 | 靈殿昏暗的深處 | 50 | other | instance-duty | C1 | gap-unlock-1 FINAL patch -> e27-gap-unlock-1/67060.json |
| 67062 | 霧過天晴破艦島 | 50 | other | instance-duty | scene-only | gap-unlock-1 FINAL patch -> e27-gap-unlock-1/67062.json |
| 67115 | 復甦的上古武器（吉光） | 50 | job | instance-duty | C1 | definitions-e25d.json |
| 67207 | 再會石綠湖 | 50 | job | event-enemies | C1 scene-only | job-SCH FINAL patch -> e27-job-SCH/67207.json |
| 67255 | 不淨之物 | 50 | job | event-enemies | scene-only | gap-order-3 FINAL patch -> e27-gap-order-3/67255.json |
| 69410 | 追星 | 50 | main | event-enemies | scene-only | gap-cap-3 FINAL patch -> e27-gap-cap-3/69410.json |
| 69421 | 制裁之雷 | 50 | main | instance-duty | L51 | definitions-e25d.json |
| 70127 | 皇都伊修加爾德保衛戰 | 50 | main | instance-duty,quest-battle | scene-only | gap-data-3 FINAL patch -> e27-gap-data-3/70127.json |
