# range-packets-rooms

switch: OF_QUEST_RANGE (Part A; sub-switch OF_QUEST_RANGE_FALLBACK) and OF_ROOM_WARP (Part B; sub-switches OF_ROOM_WARP_COND, OF_ROOM_WARP_NPC)

# Spec: (A) range events 434/364 and (B) indoor room entry/exit

Read-only investigation of the working tree (Codex layers applied, uncommitted). Nothing was built, run or edited. Labels: MEASURED-static (file:line or local data), INFERRED, OPEN (needs the client).

Two things change the task's premises:
- **(A) A range event does not complete a step.** For 20 of 91 range rows the client's own accept test stops accepting the range once a UI8 counter is ≥ 1. The other 54 rows with an accept branch have no counter and are mostly kill steps. So the proposed effect is "set a counter", and no quest becomes completable from (A) alone.
- **(B) The rooms are already served by the rules host.** What is missing is the trigger (door click → move), the inner doors, and the entry to 198 and 205.

---

## Part A — range events

### Evidence

**Decoding and dispatch today (MEASURED-static)**
- `event_packets.py:153-154` lists 434/364 as `'WithinRange?'`/`'OutsideRange?'`, 24 bytes. `event_packets.py:181-183` decodes `arg u32, handler u32, pos 3×f32`.
- Dispatch path: `bridge_front.py:642 on_client_ipc` → `:650 _events_client` → `event_flow.py:1164 on_client`.
- Every non-Talk start lands in the E14 safety net (`event_flow.py:1177-1182`, `unhandled_start_step` at `:560-573`): EventStart type 10/11 + EventFinish, no rules op.
- With no flow for the territory, the same net runs at `bridge_front.py:877-887`.
- 434/364 have never appeared in any of the 308 logs (`work/e26/ref/protocol-map.md` §1).
- The type constants 10/11 are confirmed from the exe (`work/e26/ref/eobj-area.md` §1).

**How range steps are represented (MEASURED-static, my scripts over the data)**
- Raw listener rows exist only in `msq-arr.json` and `class-*.json` (`listenerParamsRaw`), covering 481 quests. The other 37 of the 518 definitions are unknown, not zero.
- Listener 5000000, conditionType 3: 90 rows of type 10 and 1 row of type 11 (66002). That is 91 rows, 70 distinct (quest, seq) steps, 55 quests.
- Step type at the listener's seq in `definitions-e25d.json`:

| Step type | Steps | Quests |
|---|---:|---:|
| kill | 47 | 36 |
| enter-area | 10 | 10 |
| talk | 10 | 8 |
| use-action-at-location | 2 | 2 |
| interact-eobj | 1 | 1 |

- Only one of the 55 quests is in `playable.json`: 66608, tier D, capabilities `eobj-interact` + `quest-battle`, neither served. So no quest offered today has a range.
- `areaRows` in the definitions (200 steps, 142 quests) are Level type 51/45 map markers, not trigger ranges. Example: 66728 seq 2 has 4502966, radius 202. The real range is in `defines.EVENTRANGE0` = 4502916.
- The 35 `wait-at-location` steps are a separate mechanism (Level type 45, radius ~1).
- All 91 Level rows read locally: type 49, Object 5000000, EventId = quest id, radius 1.4–37.5.
- 83 of 91 are also layout `EventRange` instances in the baked `state/conversion-cache/territories/<bg>/scene/markers.json` (`eventRanges`, `InstanceId` = Level row). 73 are cylinders, 10 are boxes, with a matrix and `Enabled: 0`.
  - 4502916: layer `QST_GaiUse118`, scale [5, 1.6, 5]; scale.x equals the Level radius 5.0.
  - 8 rows were not found in the baked markers (65983, 66335, 65628, 65571×2, 65679×2, 66588 row 4295779). That says nothing about the client's layout.
- Client script (`luaBindings.isAcceptEvent`):
  - 66728: `seq == SEQ_2 and p4 == EVENTRANGE0 and 1 <= GetQuestUI8AL` → returns False.
  - 20 of 91 rows are counter-gated this way (UI8AL 13, UI8BH 6, UI8BL 1), including 9 of the 10 enter-area steps. 69421 seq 4 is the exception.
  - 54 rows have an accept branch with no counter (mostly kill steps). 17 have no accept branch.

**INFERRED from the above**
- The client sends 434 itself for ranges in its own layout, once its quest script enables them.
- `p4` (and so the packet `arg`) is the range Level row.
- The server's effect for a counter-gated range is "counter = 1", after which the step's NPC or EObj interaction becomes available.
- For kill-step ranges, the range is a spawn trigger for event enemies.

**Crediting in the rules host today (MEASURED-static)**
- `QuestRules.Interact` (`ClientQuests.cs:330-352`) accepts enter-area but refuses any id not in `TargetEobjs`. 66726, 66728, 66883 and 69421 have `targetEobj: []`.
- `QuestRules.Talk` (`:485-495`) refuses anything but talk / attune-aetheryte.
- `Advance`, `Credit` and `InitCounters` are private.
- `QuestProgress.Counters` is public and settable (`:243`); `QuestRules.View` is public static (`:293`).
- `QuestHost.cs:96` has the `interact` arm; no front code sends it.
- `RequireOutsideRunOrField` (`RunService.cs:883-886`) allows quest ops during a field visit.
- The front applies a `quest-result` with an unknown ctx as a 718 and a note (`event_flow.py:824-830`), so no change to `event_flow.py` is needed.

### Switch: `OF_QUEST_RANGE=1` (front and rules, default off)

Sub-switch `OF_QUEST_RANGE_FALLBACK` (default 1 when the main switch is on; 0 = client packets only).

### Changes

1. **NEW `tools/original-client/quests/build_range_triggers.py` → NEW `data/original-client/quests/range-triggers.json`.**
   - Inputs, project files only: `listenerParamsRaw`, `defines`, `luaBindings.isAcceptEvent`, the Level sheet through `tools/job_audit/local_excel.py`, and markers `eventRanges`.
   - One record per row: questId, seq (= actorSpawnSeq), despawnSeq, eventType 10/11, levelRow, territory, centre, levelRadius, shape (cylinder/box/level-only), matrix, counter and threshold (or null), stepType, source labels.
   - Do not touch the `definitions-e25d.json` / `playable.json` generators.

2. **NEW `work/original-client-run/range_flow.py`** (pure, no sockets).
   - `RangeTable.load(path)`.
   - `match(table, mirror, territory, pos, arg)` returns the armed record. Armed means: quest active, mirror seq == record seq, same territory.
   - Match by position inside the shape, using the `TerritoryExit.Contains` convention (`Territories.cs:14-19`: unit volume in local space). Use the Level radius with |dy| ≤ 3 for level-only rows.
   - `arg == levelRow` is logged as a measurement, never required.
   - `Tracker` dedupes on (quest, seq, levelRow), re-arms when the mirror seq changes, and tracks inside/outside state for the fallback.

3. **Hook 1, `bridge_front.py _events_client`** (about 4 lines at the top of the function, so it also covers the `evflow is None` branch at `:877`).
   - If the switch is on and op is 434 or 364: call `range_flow.on_client(self, op, p)`. It only logs and, for a matched type-10 record, sends `quest-op` `op='range'` with questId, levelRow, source='client', arg, ctx=0.
   - Control then falls through to the existing code, which builds the same EventStart + EventFinish as today.
   - The client-visible reply is byte-identical with the switch on or off; only a rules op is added.
   - Do not rename the `'WithinRange?'` kinds or touch `event_packets.py`.

4. **Hook 2, `bridge_front.py _forward_pos`** (one line after `self._duty_exit_proximity(...)` at `:640`).
   - `range_flow.on_pos(self, pos['pos'], now)`. Skip when the switch or the fallback is off, or when `self.zoning`.
   - When the player has been inside an armed record's shape for ≥ 1.0 s and no 434 for it was seen, send the same `quest-op range` with source='server-pos'. No event packets.
   - The 1.0 s grace is an implementation_choice so a client packet wins.
   - Reset the tracker in the existing zone-change path by constructing it lazily per territory. No extra hook.

5. **NEW `src/Reimagined.Runs/RunService.QuestRange.cs`** (partial `RunService`, which is already partial at `RunService.Quests.cs:15`), plus a `QuestRangeTable` loader in the same file.
   - `QuestRange(Operation, questId, levelRow)` inside `store.Mutate` like `QuestInteract` (`RunService.Quests.cs:88`).
   - Refuse: `unknown-range`, `not-active`, `wrong-seq`.
   - `already-credited` when the counter is at or above the threshold.
   - `no-server-effect` for records without a counter. These are accepted=false and only logged; kill-step ranges are left for the event-enemies work.
   - Otherwise set `p.Counters[counter] = threshold` and return `QuestRules.View`.
   - No edit to `ClientQuests.cs`.

6. **Hook 3, `QuestHost.cs`** quest-op switch (`:91-105`): one arm, `"range" when OF_QUEST_RANGE == "1" => runs.QuestRange(op("quest-range"), q, I("levelRow"))`. Without the switch the op falls to the existing `unknown-op` arm, as today.

7. **Hook 4, `Program.cs:148-151`** (next to `QuestCatalog.Load(questData)`): when the switch is on, load `range-triggers.json` and hand it to `RunService`. A missing file means the op answers `unknown-range`.

### What Part A does not do
- It does not advance any sequence. After the counter is set, what advances the step is OPEN. Example: 66728 seq 2 is probably Talk to 1007750, scene 4, mapped by order only.
- `Talk` refuses enter-area steps, and those steps have empty `targetEnpc`. Making them completable later needs a one-line hunk in `ClientQuests.cs` plus step data. That is deferred until the live observation.

### New checks
- **`work/original-client-run/test_range_flow.py`**
  - Switch off: `_events_client` and `_forward_pos` emit the same packets and rules messages for 434, 364 and position reports.
  - Switch on: the 434 reply bytes equal the safety-net bytes.
  - One op per (quest, seq, row); no op at the wrong seq or in the wrong territory.
  - Cylinder, box and level-only containment, including 65983 (radius 28, level-only).
  - The fallback fires after the grace period and not after a client 434.
  - Table integrity: 91 rows, 70 steps, 55 quests, 20 counter-gated; 4502916 is a cylinder of radius 5 in 140.
- **`tests/Reimagined.QuestRange.Checks`** (new project)
  - Counter is set once; wrong seq is refused; `no-server-effect` works; the op is allowed in a field visit; the seq does not change.
  - Quest snapshot equality when the op is never sent.

---

## Part B — indoor rooms

### Evidence

**Rooms are served (MEASURED-static)**
- `data/territories/served-index.json` marks 198, 205, 210, 212, 351 and 395 as `served: "indoor"` with collision and markers. `collision.rcol` exists for all five packs.
- `TerritoryCatalog.Load` puts every non-field kind into `maps` (`Territories.cs:134-145`).
- `ArriveTravel` (`Program.cs:1941-1968`) accepts any `territories.Maps` key, saves the town location, and emits the normal `zone` message.
- The front's zone handler is generic (`bridge_front.py:4250-4293`).
- `npcs/212, 351, 198, 205, 395.json` exist, as do the `territories.json` rows and weather rates for all five.
- `zone_c.TERRITORY_MAP` (`zone_c.py:79-81`) lacks them. It is used only for the 479 LocationDiscovered reply (`:420-423`), which then logs "none".
- All five room packs have `exits: 0` markers, so there are no walk-out zone lines.
- `Indoors` is the constant `false` at `Program.cs:192`, so teleport and return still work as a way out.
- No log or doc shows an arrival in an indoor map. ArriveTravel into an indoor map is INFERRED to work.

**Doors and warps (MEASURED-static: local EObj / ArrayEventHandler / Warp / WarpCondition sheets, markers `popRanges`, `warps.json`)**

| Door | Where | EObj Column0 → Warp | Destination |
|---|---|---|---|
| 2001711 進入砂之家 | 140, inst 4148333 | Array 852117 = [1703937, 131088]; condition 7, no required quest | 212, pop 4107477 (-11.656, 0.013, 0), yaw 1.57 |
| 2001716 離開砂之家 | 212, inst 4148346 | 131089 | 140, pop 4132388 (-482.908, 17.075, -386.857) |
| 2001715 進入拂曉之間 | 212, inst 4146647 | Array 852119 (members not read; 131090 linked by name only) | 131090 → pop 4148347 (31.421, 1.017, 0), same territory; condition 21 = quests 66045 + 65879 |
| 2001717 離開拂曉之間 | 212 | 131091 | pop 4148350 (20.391, 1.023, 0) |
| 2002881 進入石之家 | 156, inst 4498853 | Array 852392 = [1703951, 1703938, 131144] | 351, pop 4498659 (0, 2, 22.5) |
| 2002879 離開石之家 | 351 | 131145 | 156, pop 4498857 (22.512, 21.253, -634.919) |
| 2002878 / 2002880 拂曉之間 | 351 | 131142 / 131143 | pops 4498658 (0, -2, -36) / 4498656 (0, -2, -23), same territory |
| ENpc 1009973 | 155 | Warp handler 131166 on the NPC | 395, pop 5036036 (-4, 0, 7.5) |
| 2004781 離開接待室 | 395 | 131167 | 155, pop 5036025 |
| 2001216 離開芙蓉圓桌 | 205 | 131076 | 133, pop 3878860: not in f1t2 markers, Level row gives (-157.534, 4.0, -7.022) |
| 2001835 離開提督室 | 198 | 131123 | 129, pop 4169071: Level row absent, s1t2 markers give (9.848, 20.999, -11.898) |

- `warps.json` has `holders: []` for 131088, 131090, 131122, 131123 and 131144.
- **Entry to 198 and 205 is OPEN.** Warps 131122 (→198, quest 66081) and 131121 (→205, quest 65985) hang off ENpc 1001029 and 1000460. Neither NPC has a Warp handler (only Quest and SwitchTalk). The scene maps of 66725, 66727, 66984, 66892 and 66896 have no interaction with those actors and no fade-out scene.

**Who needs the rooms (MEASURED-static, current `playable.json`, 187 quests)**
- 41 quests have an issuer, receiver or target in a room: 212: 20, 351: 19, 205: 4, 198: 2, 395: 2.
- The task's "21" is the E26 count among the 23 quests added then (`docs/original-client-play.md:3654`).
- 15 of the 212 quests have a target behind the inner door (x > 24.4). Its condition names 65879, which is not in `playable.json`.
- All 19 of the 351 quests have a target at z < -28, behind door 2002878.

**Front today (MEASURED-static)**
- `on_talk` (`event_flow.py:734-755`) finishes any handler kind without a route at once. Warp 0x02 has no route; 0x0D and 0x1A are not in `HANDLER_TYPE` (`event_packets.py:13-17`).
- `resolve_target` (`event_flow.py:319-330`) knows NPCs only.
- `scene-zone-move` is emitted by `scene_flow.py:256-258` and sent as a travel-op (`bridge_front.py:853-856`). It lands in TravelHost's `unknown-op` arm (`TravelHost.cs:125`). Only 3 room quests carry it: 66056, 69418, 66989 (66989 seq 255, scene 14).

**ObjectSpawn byte 2 (MEASURED-static)**
- `event_packets.py:126-130` defaults `targetable=1` at +2.
- `event_flow.py:494-495` (aetheryte) and `:511-512` (quest EObj) do not pass it, so they send 1. `duty_flow.py:130` is the same.
- Only the duty path sets it (`bridge_front.py:2508-2514`, `OF_DUTY_EOBJ_BYTE2`).
- The doors are layout objects that the client is INFERRED to place itself, as it does aetherytes. So this spec spawns nothing and leaves that default alone.

### Switch: `OF_ROOM_WARP=1` (front and rules, default off)

Sub-switches:
- `OF_ROOM_WARP_COND` (default 1): enforce RequiredQuest ids that are in `playable.json`.
- `OF_ROOM_WARP_NPC` (default 0): adapted entry for 198 and 205.

### Changes

1. **NEW `tools/original-client/travel/build_room_warps.py` → NEW `data/original-client/travel/room-warps.json`.** Do not regenerate `warps.json`.
   - One record per door: holder kind, base id, territory, layout instanceId, position, every handler id the client may send (the EObj Column0 value, each ArrayEventHandler member, the Warp row), warpRow, destTerritory, destination position and yaw, sameTerritory, requiredQuests, question text.
   - Destination position: markers `popRanges` first, then the Level row. Record which source was used.
   - Sources: the local sheets through `local_excel.py`, `npcs/<id>.json`, markers. The generator must read ArrayEventHandler 852119 and 854255 and fail loudly if 131090 is not a member.

2. **NEW `work/original-client-run/room_warp.py`** (pure).
   - `lookup(table, territory, target_u64, handler)`: match target type 1 and instance id against the record, and the handler numerically against the record's handler list.
   - Do the instance lookup here, not in `resolve_target`.

3. **Hook, `bridge_front.py _events_client`** (same place as Part A hook 1, about 4 lines).
   - If the switch is on, op is 766 and `room_warp.lookup` matches: log it, send `{type:'room-warp', warpRow, instance, handler}`, and fall through.
   - The existing code answers EventStart + EventFinish as today, so client bytes are unchanged.
   - v1 has no confirmation window. That is an implementation_choice, labelled as adapted; the Warp question scene is OPEN.

4. **NEW `src/Reimagined.OriginalFront/RoomWarpHost.cs`.**
   - Loads `room-warps.json`.
   - `Resolve(territory, feet, warpRow, instance, completedQuests)` checks, in order: record exists; holder territory is the current territory; player within 8 m of the holder (implementation_choice); required quests under `OF_ROOM_WARP_COND`; destination in `Maps`.
   - Returns the destination or a refusal reason.

5. **Hook, `Program.cs` message switch** (near `case "quest-op"` at `:721`): `case "room-warp" when roomWarps is not null:` calling a small method of about 12 lines.
   - `Bridge` is not partial and `ArriveTravel` is private, so this hook is unavoidable.
   - Cross-territory: `ArriveTravel(dest, x, y, z, rot, "room warp <row>")`.
   - Same territory: `Emit {type:"warp", ...}` (the front's ActorSetPos path, `bridge_front.py:4152-4155`) plus the `townFeet` / `townFacing` update and `SaveTownLocation`.
   - Refusal: `Say(...)` only.
   - Construct the host at `Program.cs:98-134`, beside the `OF_OPENING` block, only when the switch is on.

6. **198 and 205 entry**, `OF_ROOM_WARP_NPC=1` only: records for ENpc 1001029 → 131122 and 1000460 → 131121. A Talk to that NPC while an active quest's current step has a target in the room sends `room-warp`. Labelled adapted until the original trigger is measured.

7. **Optional one-liner:** add 198:75, 205:69, 212:80, 351:136, 395:179 to `TERRITORY_MAP`, only under the switch.

### New checks
- **`work/original-client-run/test_room_warp.py`**
  - Switch off: a 766 on a door instance yields the same packets and rules messages.
  - Switch on: same client packets plus one `room-warp`.
  - Lookup by each handler form (Warp row, Array row, Story member).
  - No match in the wrong territory.
  - Table: every room has an entry record or is listed OPEN, and an exit record with a resolved destination. 131090 and 131142 are sameTerritory.
- **`tests/Reimagined.RoomWarp.Checks`** (new project)
  - Each destination stands on collision in its map.
  - Entry-then-exit round trips for 140↔212, 156↔351, 155↔395.
  - Exits for 205→133 and 198→129 resolve despite the pop being missing from one source.
  - Distance, territory and condition refusals.
  - Host with the switch off ignores `room-warp`.

---

## Risks
- **Part A effect is inferred.** Only the client's accept gate is measured. Setting the counter may be wrong or incomplete (a scene may be expected), and with the fallback on it could set a counter the client never asked for. Mitigation: default off, one quest at a time, log the source of every op.
- **No quest benefits from Part A today.** 66608 is tier D, and the other 54 quests are not in the playable list.
- **The inner door condition names an unplayable quest.** Warp 131090 requires 65879. Enforcing only playable ids is a labelled adaptation; all/any semantics are OPEN.
- **A save inside a room is inferred to work.** If the client cannot load an indoor InitZone, the way back is the labelled `travel to` test aid or turning the switch off. Check what a save in 212 does on a host where the map fails to load.
- **Additive hooks.** The reply still comes from the safety net (EventFinish result 0, flags 0). A cross-territory move starts right after EventFinish; whether the client tolerates that ordering is OPEN. The opening exit uses the same order and is also unverified live.
- **`Program.cs` and `QuestHost.cs` are edited** by this spec and are already modified in the working tree. They are not on the protected list. Hunks are 1–12 lines.

## files_to_touch
- D:/Download/remake/work/original-client-run/bridge_front.py (_events_client: ~4 lines for 434/364 and ~4 lines for door Talk 766; _forward_pos: 1 line after _duty_exit_proximity)
- D:/Download/remake/src/Reimagined.OriginalFront/QuestHost.cs (quest-op switch at :91-105: one "range" arm gated on OF_QUEST_RANGE)
- D:/Download/remake/src/Reimagined.OriginalFront/Program.cs (:148-151 load range-triggers.json; :98-134 construct RoomWarpHost under OF_ROOM_WARP; message switch near :721 add case "room-warp" calling ArriveTravel or emitting warp)
- D:/Download/remake/work/original-client-run/zone_c.py (optional: TERRITORY_MAP entries for 198/205/212/351/395, under the switch only)

## new_files
- D:/Download/remake/tools/original-client/quests/build_range_triggers.py
- D:/Download/remake/data/original-client/quests/range-triggers.json
- D:/Download/remake/work/original-client-run/range_flow.py
- D:/Download/remake/work/original-client-run/test_range_flow.py
- D:/Download/remake/src/Reimagined.Runs/RunService.QuestRange.cs
- D:/Download/remake/tests/Reimagined.QuestRange.Checks/Program.cs (+ .csproj)
- D:/Download/remake/tools/original-client/travel/build_room_warps.py
- D:/Download/remake/data/original-client/travel/room-warps.json
- D:/Download/remake/work/original-client-run/room_warp.py
- D:/Download/remake/work/original-client-run/test_room_warp.py
- D:/Download/remake/src/Reimagined.OriginalFront/RoomWarpHost.cs
- D:/Download/remake/tests/Reimagined.RoomWarp.Checks/Program.cs (+ .csproj)

## live_observations
- Range, switch off first: with 66728 at seq 2 (or 66002 at seq 2, which has both type 10 and 11 on one range), walk into the range in 140 near (-459.2, 24.4, -371.4). Does the log show C2S 434? Record arg (expected 4502916), handler (expected 0x104a8 = quest 66728) and the position. Walk out: does 364 appear?
- Range: after the current EventStart type 10 + EventFinish reply, is the player free to move, and does the client send 434 again on re-entry while the counter is still 0?
- Range, OF_QUEST_RANGE=1: after the 718 with UI8AL=1, does the to-do line change, does the client stop sending 434, and does 白袍無影 (1007750) become talkable? Which scene number does that Talk start, and what does the client show when seq becomes 3?
- Range fallback: with OF_QUEST_RANGE_FALLBACK=1, does the server-pos op ever fire before a client 434 (grace too short), and does the client show the same to-do change without having sent the event?
- Range on a kill step (e.g. 66728 seq 3, range 4502918): is 434 sent there too, i.e. is it the event-enemy spawn trigger?
- Door, switch off first: click 進入砂之家 (2001711, 140). Is the object visible and selectable, and for which quest state? Does the log show Talk 766 with target = (4148333, type 1)? Which handler id: 0xD0095, 0x1A0001 or 0x20010? Same for 離開砂之家 (expected 0x20011) and 進入石之家 in 156.
- Door, OF_ROOM_WARP=1: does the client load territory 212 / 351 / 395 from our InitZone, show the room's NPCs itself, and place the player at the pop point facing inward? Is the zone change right after EventFinish accepted without a stuck state?
- Inner doors (2001715 / 2001717 in 212, 2002878 / 2002880 in 351): which handler does the click send, and is the ActorSetPos move enough, or does the original fade?
- Does the original show the Warp question (要進入砂之家嗎？) by itself before sending 766, or only after a server EventPlay? Note what the screen shows between click and move.
- 198 / 205: with 66892 at seq 1 or 66725 at seq 1, talk to 贊特海爾 (1001029, 129) / 寂靜的魔道士 (1000460, 133). Which handler does the 766 carry and what window does the client expect?
- Leave each room by its exit object, by Teleport and by Return; relog while inside 212 and 351. Does the character come back at the saved point?

## open_items
- OPEN: what a range event must do server-side. Only the client's accept gate is measured (20 of 91 rows counter-gated); counter=1, no scene, and arg = Level row are all inferred.
- OPEN: what advances an enter-area step after the counter is set. QuestRules.Talk refuses enter-area and four such steps have no targets (66726, 66728, 66883, 69421). Making them completable needs a one-line hunk in the protected ClientQuests.cs plus step data; deferred until the live observation.
- OPEN: 69421 seq 4 has a range with no counter gate; its effect is unknown.
- OPEN: kill-step ranges (47 steps, 36 quests) are probably event-enemy spawn triggers. Part A only logs them; wiring belongs with the event-enemies capability, which is off.
- OPEN: 8 range rows are not in the baked markers (65983, 66335, 65628, 65571 x2, 65679 x2, 66588 row 4295779). The fallback uses the Level radius for them; the true shape is unknown.
- OPEN: the 37 definitions without raw listener rows (518 minus 481) were not checked for ranges.
- OPEN: entry to 198 and 205. No Warp handler on ENpc 1001029 / 1000460 and nothing in the scene maps of 66725, 66727, 66984, 66892, 66896. The proposed NPC entry is a labelled adaptation behind OF_ROOM_WARP_NPC.
- OPEN: ArrayEventHandler 852119 (door 2001715) and 854255 (2011104) members were not read; the 131090 link is by name only. The generator must verify it.
- OPEN: WarpCondition 21 requires 65879, which is not in playable.json. 15 playable quests sit behind that door. Decide whether to enforce only playable ids (proposed) or all; all/any semantics unknown.
- OPEN: handler types 0x0D (ArrayEventHandler) and 0x1A (labelled Story in npcs data) are not in event_packets.HANDLER_TYPE. Which id the client sends for an array-backed door is unmeasured.
- OPEN: the Warp confirmation scene and the Story handlers 1703937 / 1703951 / 1703938 (first-visit scenes) are not played in v1.
- OPEN: scene-zone-move still lands in TravelHost's unknown-op arm. This spec does not serve it; only 3 room quests carry it (66056, 69418, 66989).
- Decision needed: the task said 21 playable quests need rooms; the current tree has 41 of 187. 21 is the E26 count among the 23 quests added then.
- Not changed on purpose: ObjectSpawn byte 2 still defaults to 1 at event_flow.py:494 and :511 and duty_flow.py:130. Fix it separately when OF_NPC_EOBJ is turned on; no server spawn is needed for the doors if the client places them.
- Not verified: that the rules host starts and saves correctly with a saved location in an indoor map when the map fails to load; no log shows an indoor arrival.

# CRITIQUE

verdict: Mostly sound, usable after corrections. Nothing was built, run or edited; I opened the cited files and re-derived the counts with short read-only scripts.

CONFIRMED (MEASURED-static, re-checked):
- Decode and dispatch: event_packets.py:153-154 and :181-183; bridge_front.py:642 on_client_ipc -> :650 -> :875 _events_client; event_flow.py:1177-1182 safety net and unhandled_start_step at :558-573; the no-flow branch at bridge_front.py:876-887.
- Range counts: 91 rows (90 type 10, 1 type 11), 70 steps, 55 quests, all on listener 5000000 conditionType 3. Step-type table (kill 47/36, enter-area 10/10, talk 10/8, use-action-at-location 2/2, interact-eobj 1/1) matches exactly. 66608 is the only one in playable.json (187 quests).
- Rules side: RunService is partial (RunService.cs:7, RunService.Quests.cs:15); QuestInteract at RunService.Quests.cs:88; QuestProgress.Counters public (ClientQuests.cs:243); QuestRules.View public static (:293); Interact refuses ids not in TargetEobjs (:335); Talk refuses non-talk steps (:492); QuestHost quest-op switch at :91-105 with the unknown-op default arm.
- ctx 0 is safe at the front: session ctx values start at 1 (event_flow.py:603, :693), and a quest-result matching no session still applies its 718 (:824-829).
- Rooms: served-index.json marks 198/205/210/212/351/395 as indoor with collision and markers; non-field kinds go to maps (Territories.cs:145); ArriveTravel accepts any Maps key (Program.cs:1953-1958); npcs/<id>.json exist for all six; TERRITORY_MAP lacks them (zone_c.py:79-81).
- Door instance ids and positions in npcs/140, 156, 212, 351, 395, 205, 198 match the spec's table. warps.json rows 131076/131088/131089/131090/131091/131121/131122 match on destination, pop and condition; holders are [] for 131088, 131090, 131122. 65879 is not in playable.json; 66045 is.
- ObjectSpawn byte 2 defaults to 1 (event_packets.py:126-130) and event_flow.py:494 / :511 do not pass it.

NOT RE-VERIFIED: the 54/17 split of non-gated rows; the 83-of-91 markers match and shapes; ArrayEventHandler members; pop coordinates; warps 131123 and 131142-131167; the "15 behind the inner door" and "19 behind 2002878" counts; the proposed TERRITORY_MAP values; the Program.cs:192 Indoors constant.

No collision with the Codex-protected files: the spec leaves ClientQuests.cs, scene_flow.py and the three test files alone. No hook breaks the two live-verified flows while the switches are off. The errors are listed below; the main ones are the counter-gate count (21, not 20, and 69421 is not an exception), the scene-zone-move path, and the unsupported "spawn nothing for doors" assumption.

## wrong_or_unsupported
- WRONG count: '20 of 91 rows counter-gated' and '69421 seq 4 is the exception'. I get 21 (UI8AL 14, UI8BH 6, UI8BL 1). 69421 seq 4 has the gate: its first isAcceptEvent row for EVENTRANGE0 (8361398) has counterVar UI8AL and returns False; the spec's parser most likely missed it because the condition starts with 'not (seq == SEQ_1) and ...'. So all 10 enter-area steps are gated, and the open item 'OPEN: 69421 seq 4 has a range with no counter gate' should be dropped. Caveat: my match is a substring test on 'p4 == <define>' in luaBindings.isAcceptEvent.
- WRONG count: '37 of the 518 definitions have no raw listener rows'. Measured: 40 of the 518 definitions in definitions-e25d.json have no listenerParamsRaw (three of the 481 quests with raw rows are not in the definitions).
- WRONG: 'scene-zone-move ... is sent as a travel-op (bridge_front.py:853-856) and lands in TravelHost's unknown-op arm (TravelHost.cs:125)'. event_flow.py:645-646 (_scene_apply) drops every scene travel request with the note 'scene travel request not sent'; nothing reaches the rules host. bridge_front.py:853-856 serves only step.travel from the aetheryte menu. The open item should read 'scene-zone-move is dropped at the front'.
- UNSUPPORTED headline: 'A range event does not complete a step' and 'the effect is set a counter' are stated as premises but are INFERRED. Only the client's accept gate is measured. For 66728 seq 2 the gate counter UI8AL is also the step's only to-do counter (definitions-e25d.json todos[0]: '追蹤白袍無影', counter UI8AL, qty 0), which fits 'range marks the to-do done' and does not rule out 'range plays a scene and/or advances the sequence'. Label it OPEN.
- UNSUPPORTED: 'after which the step's NPC or EObj interaction becomes available'. Measured against it: in 66728 the Talk branches for ACTOR2/ACTOR0/ACTOR1/ACTOR3 at seq 2 are accepted with no counter condition ('seq == SEQ_2 and not (p4 == EVENTRANGE0) and p3 == ACTOR2' returns True). The counter only stops the range from re-firing; it does not gate the talk.
- UNSUPPORTED and load-bearing for Part B: 'the doors are layout objects the client places itself, as it does aetherytes, so this spec spawns nothing'. Client placement is measured for aetherytes only (spawn_batch docstring, event_flow.py:459-460). The doors are layerClass 'base' EObjs with questUses [] in npcs/140/156/212/351.json, the same class the project server-spawns for quest EObjs under OF_NPC_EOBJ (bridge_front.py:792, event_flow.py:503-514). No log or doc shows a field or room EObj appearing or being clicked without a 786. If the client does not place them, the spec has no way to make a door clickable.
- Byte 2 was sidestepped. work/e26/ref/eobj-area.md:84 records that sending 1 made the duty exit circle unclickable (docs/original-client-play.md:3170), and its lines 91-93 recommend passing 0 explicitly for selectable objects. A door spawn, if needed, must send 0.
- Hook 1 'also covers the evflow is None branch' is hollow. With no EventFlow there is no quest mirror, so no record can be armed; and _events_rules returns early when evflow is None (bridge_front.py:903-905), so a quest-result 718 would be dropped while the rules counter had changed. The range hook should do nothing when evflow is None.
- room_warp.lookup must not require target type 1. Type 1 = layout instance id is measured for ENpcs only (event_flow.py:319-330 docstring, 雅雅凱). For a client-placed EObj the target form is unmeasured; for a server-spawned door the target is the entity id we assigned. Match on instance id or on our spawned entity id, and log the type.
- 'Byte-identical with the switch off' holds for packets but not for state after use: a counter set while OF_QUEST_RANGE=1 persists in the save and is re-sent in later 718/quest-sync with the switch off (until the step advances and InitCounters clears it, ClientQuests.cs:433-439). Also, if the front has the switch and the rules host does not, each range op is answered unknown-op with a 'refused' log line (QuestHost.cs:104-106). Front-side messages stay in the log (bridge_front.py:2224-2225), not client chat.
- Minor: 'no-server-effect' as accepted=false makes QuestHost log 'refused' (QuestHost.cs:106) for every kill-step range (47 steps). Log only; better filtered at the front so the op is not sent for records without a counter.
- Minor: the room count omits 210 (銀胄團總長室, served indoor). My rough scan finds 42 playable quests referencing a room territory (212: 20, 351: 19, 205: 4, 198: 2, 395: 2, 210: 1) against the spec's 41; the per-room numbers for the five listed rooms match.

## missing
- Counter collision check. The gate counter is not always the step's to-do counter: 66608 seq 1 has to-do counter UI8AH but gate UI8AL. QuestRange must refuse (or the generator must flag) any record whose gate counter equals the step's TodoCounter with Qty > 1 or a kill counter on that step, because Credit and K1Done read those (ClientQuests.cs:360-370, :445, :455). None of the 21 gated steps is a kill step in today's data, but the generator should assert it and the new checks should cover it.
- Door spawn path, in case the client does not place doors: under OF_ROOM_WARP, the new module would send 786 for door records in the current territory with ep.object_spawn(..., targetable=0, layout_id=instanceId, event_id=0 or the EObj Data value), using the existing index allocator. Live observation 6 ('is the object visible and selectable with the switch off') decides whether this is needed; the spec should say so and have the path ready behind a sub-switch.
- Refusal conditions for room-warp at the host: in combat, in a duty (InDuty), during death return, mounted, or while a zone change is pending. TravelHost already receives these states (Program.cs:149-151); RoomWarpHost.Resolve lists only record, territory, distance, quests and destination.
- Exit into a field needs standable floor: 212 -> 140 and 351 -> 156 go through fields.ArriveByClient, which throws field-arrival-unavailable when the pop has no floor nearby (FieldWorld.cs:570). ArriveTravel catches it and only logs (Program.cs:1961-1964), so the player would stay in the room with no walk-out exit. The spec's collision check covers this only if it uses the same FieldTerritory.Stand call; state that explicitly.
- Entry from a field ends the field run: ArriveTravel into a Maps territory calls fields.ArriveByClient, which leaves the field session (FieldWorld.cs:567), and LeaveParty runs on any territory change (Program.cs:1946). Recruited party members leave at the door. Say whether that is acceptable.
- Same-territory inner doors: after Emit warp the host must also re-evaluate townArmed (Program.cs:569) and the front's saved position; the spec mentions townFeet/townFacing and SaveTownLocation only.
- 198/205 entry clue not used: warps.json records warp 131121 with holder ENpc 1000460, subtype 'quest-script-entry', requiredQuests [65985]. That points to the quest script starting the warp (a scene), not a Warp handler on the NPC. It supports keeping the entry OPEN and suggests looking in the 65985 / 66081 scene data rather than at the NPC's handler list.
- The front's zone_change builds InitZone from the territory id alone (bridge_front.py ~4268-4278) and the weather lookup; I found no per-territory table that would reject indoor ids, but served-index.json has unbuiltSheetRow: true for 198, 205, 210 and 212. What that flag implies for the client loading those TerritoryType rows was not checked by the spec or by me: OPEN, add to the live list.
- Unknown handler types on a door click are safe today (handler_kind returns 'type0xd', on_talk finishes at once, event_packets.py:24-29, event_flow.py:751-754) — worth stating, since the room hook relies on that fall-through.
- A check that the range hook is skipped while a session for the same quest handler is open: the safety net finishes an open session whose handler equals the packet's handler (event_flow.py:1179-1181), and a 434 carries the quest handler. Existing behaviour, but the new op should not be sent in that case.

## corrected_points
- Counter-gated range rows: 21 of 91 (UI8AL 14, UI8BH 6, UI8BL 1), on 19 steps; all 10 enter-area steps are gated, including 69421 seq 4. Table-integrity check in test_range_flow.py should assert 21, not 20.
- Definitions without raw listener rows: 40 of 518 (not 37).
- scene-zone-move is dropped at the front (event_flow.py:645-646); it never reaches TravelHost.
- What a range event does server-side is OPEN, not 'set a counter and nothing else'. Keep the counter-only effect as the first trial behind OF_QUEST_RANGE, but word it as a trial. For 66728 seq 2 the gate counter is the step's single to-do counter, so 'step ends on range' is a live possibility; the live observation should record whether the sequence must change.
- The counter does not unlock the NPC talk: 66728 seq 2 accepts Talk to 1007750 regardless of the counter (MEASURED-static, luaBindings.isAcceptEvent).
- Range hook: act only when self.evflow is not None and in_world and not zoning; do not claim coverage of the no-flow branch. Do not send the op for records without a counter (log at the front instead).
- QuestRange: add a refusal when the gate counter equals the step's TodoCounter (Qty > 1) or any kill counter of that step.
- Door lookup: match by layout instance id (or by the entity id of a door we spawned), any target type; log the type and handler as measurements.
- Doors: whether the client shows and lets the player click 進入砂之家 without a server 786 is OPEN and decides the design. Prepare a spawn path with byte 2 = 0 under a sub-switch (suggest OF_ROOM_WARP_SPAWN, default 0) in the new module; no edit to event_flow.py is needed.
- RoomWarpHost.Resolve: add refusals for combat, duty, death return, mounted and pending zone change.
- Rooms: include 210 in the inventory (one playable quest references it); total is about 41-42 of 187 depending on method.
- 198/205 entry: warps.json marks 131121's holder 1000460 as 'quest-script-entry' (requiredQuests [65985]); treat entry as a quest-script warp to be traced in scene data, and keep OF_ROOM_WARP_NPC as a labelled adaptation.
- Switch-off statement should read: packets and rules messages are identical while the switch has never been on; a counter written under OF_QUEST_RANGE=1 stays in the save until that step advances.
- File and hook list stands: bridge_front.py (_events_client, _forward_pos after :640), QuestHost.cs (one arm), Program.cs (load table, construct host, one case), optional zone_c.py. None is on the Codex-protected list; Program.cs and QuestHost.cs are already modified in the working tree, so hunks must be applied to the working tree, not HEAD.