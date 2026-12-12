# E28 spec: combo-credit (capability order 25; v2 token, missing; quests 66091 and 66234 疾風迅雷)

Status: implementation-ready spec. Nothing was implemented, built, run or played for it. Read-only research on 2026-12-13.
Marks: **MEASURED** (file:line, local data, code or trace), **MEASURED-static** (decoded client Lua or sheet data read here), **MEASURED-live**
(an owner session log), **REFERENCE** (emulator source in the R10 folder; a clue, not truth), **INFERRED**, **OPEN**.
Writer read: work/e28/live3.md (whole), capabilities.json, work/e26/ref/protocol-map.md, specs/qty0-multi-talk.md and specs/event-abort-cleanup.md (switch style),
work/e27/lanes/class-PGL/FINAL/{READY.md, class-PGL-data.patch}, work/e27/lanes/arr-quest-status-v2.json, data/story/scenes/{66090,66091,66234,
65582,65603,66003,66069}.json, data/original-client/quests/{class-PGL-MNK.json, msq-arr.json, scenes/66091.json, scenes/66234.json},
data/original-client/npcs/130.json, data/original-client/spawns/141.json, data/jobs/generated/pgl/actions.json, docs/original-client-event-packets.md,
work/e26/ref/eobj-area.md, work/original-client-run/{bridge_front,event_flow,station_flow,event_packets,e3_exp,eobj_probe}.py,
src/Reimagined.Runs/{ClientQuests,ClassAdvance}.cs, src/Reimagined.Combat/Contracts.cs, src/Reimagined.OriginalFront/{QuestHost,Program}.cs, the trace folder work/original-client-run/logs,
Codex work/codex/expansion-handoff/job-objectives/rule.py (read-only), and the R10 Sapphire and Kawari sources (clue only, nothing run).

## 0. What the capability really is

The name is misleading. The client Lua checks **no combo state**. It checks only the quest sequence, the target's base id and the action id
(MEASURED-static, data/story/scenes/66091.json hooks `IsActionTarget` steps 0-5 and `OnPreActionResult` step 0; identical shape in 66234.json):

| Seq | Hook condition (verbatim shape) | Meaning |
|---|---|---|
| 1 | `IsActionTarget`: `GetQuestSequence == SEQ_1 and p2:GetBaseId() == EOBJECT0..4 and p3 == ACTION0` -> true | 連擊 (Action 53) may target the five 木人 EObjs |
| 3 | `IsActionTarget` and `OnPreActionResult`: `GetQuestSequence == SEQ_3 and p2:GetBaseId() == ENEMY0 and p3 == ACTION1` -> true | a 崩拳 (Action 56) result on a BNpcBase 771 enemy concerns the quest |

Defines (MEASURED-static, same files `defines`): ACTION0 = 53, ACTION1 = 56, ENEMY0 = 771. 66091: EOBJECT0..4 = 2001718..2001722.
66234: EOBJECT0..3 = 2001798..2001801 and EOBJECT10 = 2001802. Action names (MEASURED, data/jobs/generated/pgl/actions.json rows 53/54/56):
連擊, 正拳, 崩拳. The journal text 「連擊之後施以正拳，再接上崩拳」 is flavour. The 正拳 -> 崩拳 order is enforced by the class kit: Action 56
`secondaryCost {type 32, value 109}` and Action 54 `{type 32, value 108}`, i.e. the form statuses. The rules already grant them
(MEASURED-live, earlier PGL session in 141: work/original-client-run/logs/play-1797112684-front.log:1942 `E3 STATUS player [(108, 30.0)]`;
play-1797112684-rules.log:349-354 `intent ... pgl.snap_punch action=56`, `confirm ... accepted=True`, `damage ... pgl.snap_punch action=56
amount=24 ... target=m141.3746820`).

So the capability is a **type-18 (ActionResult) listener credit** with two halves:

- **Half A, seq 1 in Ul'dah (territory 130): the player's 連擊 on each of five 木人 EObjs.** One credit per object, need 5. A town, so the rules
  combat world is absent (see §3.1).
- **Half B, seq 3 in Central Thanalan (141): the player's own landed 崩拳 on any BNpcBase 771 enemy, three times.** Rules-side, from the damage
  events the host already produces.

The Quest sheet listener rows confirm both halves (MEASURED-static, data/original-client/quests/class-PGL-MNK.json `listenerParamsRaw`,
`questUInt8A` = event type per work/e26/ref/eobj-area.md:12 and :30):
- 66091: each 木人 has two rows, a Talk row (type 1, spawn seq 1) and an ActionResult row (type 18, spawn seq 1). Rows 0/1 = 2001718 and so on
  up to rows 8/9 = 2001722. Row 44 = listener 771, type 18, spawn seq 3.
- 66234: rows 0/1 .. 6/7 = 2001798..2001801 (type 1 + 18), rows 25/26 = 2001802 (type 1 + 18), row 44 = 771 type 18 seq 3.

The two quests are start-class alternatives with identical rules. 66091 has prerequisites 66090 + 66069 疾風迅雷的格鬥士. 66234 has 66090 + 66089
一擊. Either one satisfies 66094 鬥魂不再 (MEASURED, arr-quest-status-v2.json prerequisites; class-PGL READY.md:17).

## 1. Evidence summary

| Fact | Mark | Source |
|---|---|---|
| 473 ActionRequest layout `{u8 exec, u8 type, pad2, u32 action @4, u16 seq @8, u16 @0xa, u16 @0xc, pad, u64 target @0x10, u32 arg @0x18}` | MEASURED | e3_exp.py:198-202 (send site 0xa709c0, e3_exp.py:43); live payload `0001 1140 761d0000 ...` live3.md:102 |
| A refused request ends the client cast (ACS 700) | MEASURED-live | live3.md:102 (Bloodbath 7542, `REFUSED by the rules (no-rule-ability)`) |
| Rules confirm is refused when the character is not in a field (town 130 is not) | MEASURED-static | Program.cs:1787-1788 (`!fields.Present(CharacterId)` -> `no-rule-ability`) |
| Effect 872 layout; a non-zero source seq = the client already animated | MEASURED | e3_exp.py:110-127; zero-effect echo precedent e3_exp.py:384-395 (E3.5 honour) |
| Effect +0x70 target u64 "upper half must stay 0" | MEASURED/REFERENCE (BNpc ids only) | e3_exp.py:118. A client-placed EObj id has type byte 1 at bit 32: conflict, see variant V3 |
| A client-placed quest EObj is Talk 766 `{u32 layout instance, u32 type 1, u32 handler, u32 0}`; EventStart target = same u64 | MEASURED-live | live3.md:47, :53 (66003 object 2001237, instance 0x3bf4b2) |
| 木人 are client-placed: npcs/130.json eobjs, layer QST_ClsPgl100 / QST_CLSPGL_101, instanceId = definition Level row (4148351.. / 4175151..) | MEASURED-static | data/original-client/npcs/130.json `eobjs` (evidence position `client-layout`) |
| 953 = client "ActionResult" start, 24 B `{u64 target, u32 handler, u32 arg, u8 value}`; sender sets event type 0x12 | layout MEASURED; type INFERRED-strong | docs/original-client-event-packets.md:159; event_packets.py:189-191; eobj-area.md:30, :35 (`mov r9b, 0x12` at 0xb66245) |
| 953 never seen in any local trace | MEASURED | `op=953` matches 0 logs in work/original-client-run/logs while the same pattern `op=766` matches 12 (pattern checked); `EOBJPROBE C3` 0 hits; the C2S seen list work/e26/ref/protocol-map.md:19 has no 953 |
| EventStart 721 / EventPlay 502 / EventFinish 177 layouts | MEASURED | docs/original-client-event-packets.md:94-96; event_packets.py:75-99 |
| Event type 7 bypasses the handler-not-found abort | MEASURED (static) | docs/original-client-event-packets.md:103, :146 |
| EventStart + EventFinish of a stuck handler releases the client's event lock | MEASURED-live | live3.md:86 |
| An empty object scene returns 710 `[0, 0]` | MEASURED-live | live3.md:47 (66003 scene 2 is `return` only in data/story/scenes/66003.json) |
| UpdateQuest 718 layout, nibble names `UI8xL` = low nibble; journal counters through nibbles | MEASURED / MEASURED-live | event_packets.py:247-274; ClientQuests.cs:93, :291; live3.md:29, :47-50 |
| Markers stay over credited targets when only a shared counter is sent | MEASURED-live | live3.md:69, :226 |
| Sapphire 3.3 serves an action on an EObj with `onEObjHit` -> `eventStart(player, actor, quest, EventHandler::Nest, 0, 0)` + an empty scene, credit in the scene return | REFERENCE | R10 `modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoW/ARC/ClsArc001.cpp:128-162, :209-226`; `.../src/world/Event/EventHandler.h:59` (Nest = 7), `:69` (ActionResult = 18) |
| Kawari has no client ActionResult start; its EventType lists ActionResult = 18 | REFERENCE | R10 `modules/tw_protocol/source/kawari/core/src/ipc/zone/server/event_start.rs:34`; client/mod.rs has no such variant |

## 2. Client model and state machine (per quest)

### 2.1 Per-object flags and the counter (MEASURED-static, `IsAcceptEvent`, `IsAnnounce`, `GetTodoArgs`)

`GetTodoArgs`: ToDo 0 = `(UI8AH, 5)`, ToDo 2 = `(UI8BH, 3)`; ToDo 1 and 3 = `(UI8AL, 0)`. `IsAcceptEvent` and `IsAnnounce` are true for a 木人
at SEQ_1 until its own flag nibble is >= 1. IsAnnounce is the quest marker over the object, so the marker clears per object once its flag is sent.

| Quest | Object (EOBJECT define) | Flag nibble | Talk-row scene (hint) | ActionResult-row scene (credit) |
|---|---|---|---|---|
| 66091 | 2001718 (EOBJECT0) | UI8AL | 1 | 2 |
| 66091 | 2001719 (EOBJECT1) | UI8BH | 3 | 4 |
| 66091 | 2001720 (EOBJECT2) | UI8BL | 5 | 6 |
| 66091 | 2001721 (EOBJECT3) | UI8CH | 7 | 8 |
| 66091 | 2001722 (EOBJECT4) | UI8CL | 9 | 10 |
| 66234 | 2001798 (EOBJECT0) | UI8CL | 2 | 3 |
| 66234 | 2001799 (EOBJECT1) | UI8AL | 4 | 5 |
| 66234 | 2001800 (EOBJECT2) | UI8BH | 6 | 7 |
| 66234 | 2001801 (EOBJECT3) | UI8BL | 8 | 9 |
| 66234 | 2001802 (EOBJECT10) | UI8CH | 27 | 28 |

Counter for both quests: UI8AH (need 5). Seq-3 counter: UI8BH (need 3). BH is also a seq-1 flag (66091 EOBJECT1, 66234 EOBJECT2). The reuse is
safe only because Advance clears every counter (ClientQuests.cs:423-427 -> InitCounters :485 `p.Counters.Clear()`). The tests in §8 pin this.

Scene numbers: hint scenes are `SystemTalk TEXT_..._SYSTEM_000_15` = 「木人立在這裡……」. Credit scenes are `return` only (MEASURED-static, data/story/scenes
66091.json scenes 1-10 and 66234.json scenes 2-9, 27, 28). The listener-to-scene pairing is **INFERRED (structure)**. Rule: listener row i ->
scene i + k, where k = the number of offer scenes (66091: 1; 66234: 2, offer 0 + QuestAccepted 1), and the BNpc listener row 44 has no scene.
The rule fits every row whose scene content was checked (木人 rows and Hamon rows; bystander rows 10-25 / 8-24 / 28-43 only by count):
- Talk rows land on SystemTalk scenes and ActionResult rows on empty scenes.
- Hamon's seq-1 row 26 -> scene 27 (short reminder), and his seq-2 row 27 -> scene 28 / 29 (long explanation).
- Hamon's seq-3 row 45 -> scene 45 / 46 (short reminder `HAMON_000_30`). His seq-255 rows -> 46 + 47 / 47 + 48 (秋秋拓 cutscene, then `QuestReward`).
- The rule also holds for MEASURED-live 66003: row 1 (object 2001237) -> scene 2, and receiver row 4 -> NpcTrade scene 5 (live3.md:47, :59).
- 66069 does not fit cleanly (guild-join shape). The rule is therefore not general and is applied to these two quests only.

### 2.2 Today's scene map is wrong for these quests (MEASURED-static)

data/original-client/quests/scenes/66091.json and 66234.json (order-dp):
- They give every 木人 row `trigger interact-eobj, completesStep true`. A plain click would credit.
- 66091 maps 2001719 -> 3 / 5 and 2001722 -> 11 / 21.
- 66091 maps seq 3 Hamon -> 46. That is the report cutscene played as a reminder.
- 66091 maps seq 255 -> 47 only, without the cutscene.

§6.3 replaces these interactions.

### 2.3 State machine (rules side, authoritative; front side mirrors it)

```
seq 0  offer (unchanged; 66091 plan [0], 66234 plan [0, 1])
seq 1  vars all 0, AH = 0
       Talk 766 on 木人 k            -> hint scene, no credit (completesStep false)
       Talk 766 on Hamon (66091 only) -> scene 27, no credit
       action-hit (53, 木人 k) not yet flagged -> Counters[flag_k] = 1; AH = number of flagged 木人
                                         AH == 5 -> Advance -> seq 2, all vars 0
       action-hit on a flagged 木人   -> refuse already-credited (no byte change)
       action-hit with another action / object -> refuse wrong-action / wrong-eobj
seq 2  Talk Hamon -> scene 28 (66091) / 29 (66234), completesStep -> seq 3, vars 0
seq 3  BH = 0
       player's own landed 56 on an enemy with BNpcBase 771 (key = cast instance + target, once per key)
                                      -> BH += 1 (UpdateQuest); BH == 3 -> Advance -> seq 255, vars 0
       a kill of a 771 enemy alone    -> nothing (no kill listener of type 5 exists; row 44 is type 18)
       Talk Hamon -> scene 45 / 46, no credit
seq 255 Talk Hamon -> [46, 47] (66091) / [47, 48] (66234) -> complete + reward (existing path)
```

Not modelled, on purpose:
- UI8AL at SEQ_3. `IsAcceptEvent(ENEMY0)` is false once AL >= 1, and nothing in the data says who sets it (OPEN). The rules never write AL in seq 3.
- AI companions. Their 崩拳 never credits: the Lua's p1 is the player, and the hook filters on `ActorId == CharacterId`.

## 3. Packets (payload after the 0x10 IPC header)

### 3.1 Half A: client -> server

1. **473 ActionRequest, 32 B (MEASURED layout).** Expected for a 連擊 on 木人 2001718 (66091), action 53 = 0x35, client seq `ss ss`:
   ```
   +00 00 01 xx xx  35 00 00 00  ss ss rr rr dd dd 00 00  7f 4c 3f 00 01 00 00 00  00 00 00 00 00 00 00 00
   ```
   - The target is the u64 GameObjectId `(1 << 32) | 4148351` (0x3f4c7f). For 66234 2001798 it is `(1 << 32) | 4175151` (0x3fb52f).
   - **INFERRED:** the request names the target exactly as the 766 does for the same object (live3.md:53). Whether the client sends any 473 at an
     EObj is unmeasured (IsActionTarget makes it plausible).
2. **953 ActionResult start, 24 B (layout MEASURED, meaning INFERRED-strong):**
   ```
   +00 u64 target (same u64)   +08 u32 handler 0x0001022B (66091) / 0x000102BA (66234)   +0C u32 arg   +10 u8 value   +11..17 0
   ```
   - Expected after the Effect, when the type-18 listener of that object is live and its flag is 0. Never seen (§1).
   - `arg` and `value` meanings are OPEN. They are echoed, never interpreted.
3. **Scene return 710, 16 B:** `+0 handler, +4 u16 scene, +6 u8 status, +7 u8 count 0..2, +8 params`. Expected `[0, 0]` for the empty credit scene
   (MEASURED-live analogue live3.md:47). Status 0x38/0x39 = interrupted (live3.md:83, :86).

### 3.2 Half A: server -> client

1. **Effect 872, 120 B**, answering the 473 (e3_exp.p_effect; MEASURED layout, values INFERRED for an EObj target):
   ```
   +00 u64 main target (variant V3)  +08 u32 53  +0C u32 global seq (front counter)  +10 f32 0.6  +14 u32 0xE0000000
   +18 u16 source seq = the request seq   +1A u16 rotation (player)   +1C u16 animation 53   +1E u8 0   +1F u8 kind 1
   +20 u8 flags 0   +21 u8 count 0   +22..+6F zero (no effect entries)   +70 u64 target (variant V3)
   ```
   No damage entry: a 木人 has no HP. An ActorControlSelf recast is not sent. The client timed its own GCD at the request (E8 client-timed rule,
   bridge_front.py:1891-1899).
2. **EventStart 721, 24 B:** `+0 u64 target (as received), +8 handler, +0xC type, +0xD flags 0, +0x10 arg`. The type is 18 (variant V2 default)
   or 7. The arg echoes the 953 arg (0 when the server starts the event).
3. **EventPlay 502, 40 B** (no params): `+0 target, +8 handler, +0xC scene (credit scene of §2.1), +0x10 u64 flags, +0x18 count 0`. The flags come
   from the existing scene-flag rule of the eobj route (scene_flag_table / OF_QUEST_SCENE_FLAGS). Sapphire uses HIDE_HOTBAR for the same scene kind
   (REFERENCE ClsArc001.cpp:201-203).
4. **UpdateQuest 718, 24 B**, after the rules answer: `+0 u8 slot, +4 entry`, entry `+0 u16 quest (2B 02 / BA 02), +2 seq, +3 flags, +4 acceptJob,
   +6/+8 markers, +0xA vars[6]`.
5. **EventFinish 177, 16 B:** `+0 handler, +4 type (same as the start), +5 result 1, +8 arg (same as the start)`. QuestTracker 820 follows as today
   (event_flow.py:967-968).

Worked vars (entry +0xA..+0xF), low nibble first (ClientQuests.cs:93):

| Quest | After | Counters | vars |
|---|---|---|---|
| 66091 | accept | AH 0 | `00 00 00 00 00 00` |
| 66091 | 2001718 | AL 1, AH 1 | `11 00 00 00 00 00` |
| 66091 | + 2001719 | BH 1, AH 2 | `21 10 00 00 00 00` |
| 66091 | + 2001720 | BL 1, AH 3 | `31 11 00 00 00 00` |
| 66091 | + 2001721 | CH 1, AH 4 | `41 11 10 00 00 00` |
| 66091 | + 2001722 | step done -> seq 2 | `00 00 00 00 00 00`, entry +2 = `02` |
| 66234 | 2001798 | CL 1, AH 1 | `10 00 01 00 00 00` |
| 66234 | + 2001799 | AL 1, AH 2 | `21 00 01 00 00 00` |
| 66234 | + 2001800 | BH 1, AH 3 | `31 10 01 00 00 00` |
| 66234 | + 2001801 | BL 1, AH 4 | `41 11 01 00 00 00` |
| 66234 | + 2001802 | seq 2 | zeros |
| both | seq 3, 1st / 2nd 崩拳 | BH 1 / 2 | `00 10 00 ..` / `00 20 00 ..` |
| both | 3rd 崩拳 | seq 255 | zeros, entry +2 = `ff` |

Example UpdateQuest for 66091 after the first hit, slot 3, accept class 2 (PGL):
`03 00 00 00 | 2b 02 01 00 02 00 00 00 00 00 | 11 00 00 00 00 00 | 00 00 00 00`.

### 3.3 Half B: both ends

- No new packet on the credit path. The 崩拳 runs through the existing request / confirm / Effect path (MEASURED-live play-1797112684-rules.log:349-354).
  The credit leaves the rules host as the existing `{"type":"quest-update","entry":{..}}` message. It goes out as UpdateQuest 718, the same way kill
  counters do (MEASURED-live live3.md:29).
- **953 on the enemy (INFERRED: row 44 is a type-18 listener; OnPreActionResult returns true for this exact case).** Its target is the enemy's
  entity id (type 0) and its handler is the quest.
  - V4 default `damage`: the front answers with the safety-net pair, EventStart(type 18, arg echo) + EventFinish (event_flow.py:607-631), and gives
    no credit.
  - V4 `953`: the credit comes from the 953 instead.

## 4. Rules host (src/Reimagined.Runs, src/Reimagined.OriginalFront)

### 4.1 Side table `data/original-client/quests/action-result.json` (new, generated)

Same loading pattern as trade-multi.json / the proposed multi-talk.json: `Discover(playableJsonPath)`; a missing or bad file is an empty table with
one log line. Field names follow specs/qty0-multi-talk.md §3.1 (`need`, `total`, `targets[].flag`) so both tables read alike. The mode name differs.

```json
{ "schema": "action-result/1",
  "evidence": "client-lua-static data/story/scenes/<id>.json IsActionTarget/OnPreActionResult/IsAcceptEvent/GetTodoArgs; client-sheet Quest listener rows questUInt8A 18; client-layout npcs/130.json",
  "quests": [
    { "questId": 66091, "name": "疾風迅雷",
      "steps": [
        { "seq": 1, "kind": "eobj", "actionIds": [53], "need": 5, "total": "UI8AH",
          "targets": [ { "eobj": 2001718, "name": "木人", "levelRow": 4148351, "flag": "UI8AL", "hintScene": 1, "creditScene": 2 },
                       { "eobj": 2001719, "name": "木人", "levelRow": 4148352, "flag": "UI8BH", "hintScene": 3, "creditScene": 4 },
                       { "eobj": 2001720, "name": "木人", "levelRow": 4148353, "flag": "UI8BL", "hintScene": 5, "creditScene": 6 },
                       { "eobj": 2001721, "name": "木人", "levelRow": 4148354, "flag": "UI8CH", "hintScene": 7, "creditScene": 8 },
                       { "eobj": 2001722, "name": "木人", "levelRow": 4148355, "flag": "UI8CL", "hintScene": 9, "creditScene": 10 } ] },
        { "seq": 3, "kind": "enemy", "actionIds": [56], "need": 3, "total": "UI8BH", "enemyBases": [771],
          "displayName": { "bnpcNameId": 266, "name": "盧恩族護甲手", "evidence": "INFERRED: only ambient BNpcBase 771 group in 141 (spawns/141.json 141.ambient.266.771); credit uses the base only" } } ] },
    { "questId": 66234, "name": "疾風迅雷",
      "steps": [
        { "seq": 1, "kind": "eobj", "actionIds": [53], "need": 5, "total": "UI8AH",
          "targets": [ { "eobj": 2001798, "name": "木人", "levelRow": 4175151, "flag": "UI8CL", "hintScene": 2, "creditScene": 3 },
                       { "eobj": 2001799, "name": "木人", "levelRow": 4175152, "flag": "UI8AL", "hintScene": 4, "creditScene": 5 },
                       { "eobj": 2001800, "name": "木人", "levelRow": 4175153, "flag": "UI8BH", "hintScene": 6, "creditScene": 7 },
                       { "eobj": 2001801, "name": "木人", "levelRow": 4175154, "flag": "UI8BL", "hintScene": 8, "creditScene": 9 },
                       { "eobj": 2001802, "name": "木人", "levelRow": 4175155, "flag": "UI8CH", "hintScene": 27, "creditScene": 28 } ] },
        { "seq": 3, "kind": "enemy", "actionIds": [56], "need": 3, "total": "UI8BH", "enemyBases": [771],
          "displayName": { "bnpcNameId": 266, "name": "盧恩族護甲手", "evidence": "as 66091" } } ] } ],
  "open": [] }
```

- `need`: the GetTodoArgs max (MEASURED-static 5 and 3), **not** the Quest sheet ToDo qty. The sheet qty is 8 and 1 for 66091 and 0 and 0 for
  66234 (class-PGL patch 66091 todos `qty 8`, `counterMax 5`; 66234 `qty 0`). With the sheet qty, `Interact` needs 8 distinct keys over 5 objects
  and never finishes (ClientQuests.cs:216-227, :390-398). With qty 0 the step ends after the first object (:408, :419). Both are wrong.
- Generator `tools/quest_actionresult/build_action_result.py`, with `check_action_result.py` and unit tests.
  - Inputs: data/story/scenes/<id>.json (defines, hooks), class-PGL-MNK.json `listenerParamsRaw`, npcs/130.json (levelRow = instanceId), and the TC
    sheets for names (EObj 木人, BNpcName 266 盧恩族護甲手, verbatim; E27_TC_EXD or --tables as tools/e27-class-pgl).
  - Asserts:
    - every target has a type-18 listener row at the step's seq;
    - the flag comes from the `1 <= GetQuestUI8xx` term of IsAcceptEvent for that object;
    - `need` = the GetTodoArgs max of the ToDo whose expr is `total`;
    - `need == len(targets)` for kind eobj;
    - hint and credit scenes follow §2.1.
  - Any failure moves the quest to `open[]` with the reason.
  - Python `-I -B -X utf8`.
- The other 12 quests with type-18 listeners (§9.2) are **not** emitted as rows by this capability. The generator lists them in `open[]` with
  reason `other-capability` so the table documents the scope.

### 4.2 Model (ClientQuests.cs)

- `QuestStepDef.ActionResult`: a record `ActionResultStep(string Kind, int Need, string Total, IReadOnlyList<int> ActionIds,
  IReadOnlyList<ActionResultTarget> Targets, IReadOnlyList<int> EnemyBases)`, with `ActionResultTarget(int Eobj, int LevelRow, string Flag)`.
  It is attached at load, or null.
- New step types in the definition (§6.1): `use-action-on-eobj` and `use-action-on-enemy`.
  - Today's Interact refuses them (`not-an-interact-step`, :382) and no other op accepts them.
  - **With the switch off the two quests stay closed and cannot be completed by a click.** That is the intended difference from today's
    `interact-eobj` typing, which a click would credit.
- `InitCounters` (:483-490): for a step with an ActionResult row set `Counters[Total] = 0`, so the to-do shows 0/5 and 0/3.
- Switch `ActionResultRule.On` = env `OF_QUEST_ACTION_RESULT == "1"`, read on every call like TradeMulti.On (QuestTradeMulti.cs:100).

### 4.3 State machine code

```
Interact(log, q, eobj, instance, action):                 // existing op "interact" (QuestHost.cs:110), new branch first
  st.Type == "use-action-on-eobj" and On and st.ActionResult is {Kind:"eobj"} ar:
    action not in ar.ActionIds            -> refuse wrong-action      (action 0 = no-action-data)
    t = ar.Targets.Find(eobj)             -> none: refuse wrong-eobj
    instance > 0 and instance != t.LevelRow -> refuse wrong-eobj-instance
    Counters[t.Flag] >= 1                 -> refuse already-credited
    Counters[t.Flag] = 1; n = count(ar.Targets where Counters[flag] >= 1); Counters[ar.Total] = min(15, n)
    n >= ar.Need -> Advance(q, p)
    accept, entry = View
  st.Type == "use-action-on-eobj" and not On -> refuse action-result-off
ActionHitEnemy(log, actionId, bnpcBase, key):              // new; returns every quest entry that changed
  for each active (qid, p) with step st.Type == "use-action-on-enemy", On, row ar:
    actionId in ar.ActionIds and bnpcBase in ar.EnemyBases and p.Credited.Add(key)
      Counters[ar.Total] = min(15, Counters[ar.Total] + 1); >= ar.Need -> Advance
      yield View
```

- **Idempotence.** The flag itself is the guard for objects; it survives a front restart because it is part of the persisted Counters. For
  enemies the guard is `Credited`, which is `SortedSet<long>?` (MEASURED ClientQuests.cs:288): the key is the long `CombatEvent.Sequence` of the
  damage event (Contracts.cs:93), one event per landed hit. A string key is not possible without a model change.
- The block above is pseudo-code; names to confirm at implementation: the existing step-type gates that must learn the two new types are
  `Interact` (ClientQuests.cs:382), `IsObjectiveType` (:492, so InitCounters shows 0/5 and 0/3), and `QuestBattleInstanceHost.cs:219` /
  `StationTrial.cs:94` (only if a prompt/station step ever uses them; none does today). Each op stays receipted by `store.Mutate`
  (RunService.Quests.cs:78-86).
- `QuestKill` is not touched. These steps have `kills: []`. The class-PGL definition's seq-3 kill (`bnpcNameId null`, no counter) must **not** be
  carried over: it fails `StationIssue` (ClientQuests.cs:155) and LoadCore throws `kill without counter` (:197).

### 4.4 Host protocol (QuestHost.cs, Program.cs)

- Half A: the existing `{type:"quest-op", ctx, op:"interact", questId, seq, eobj, instance, action}` (QuestHost.cs:110). Only the `action` field
  becomes mandatory for this step type. The answer is the existing `quest-result`.
- Half B: a new `QuestHost.OnActionHit(int actionId, int bnpcBase, string key)` returns `List<object>` of `{type:"quest-update", entry}`, the same
  shape as OnEnemyDefeated (QuestHost.cs:221-242), and calls RefreshSpawns when something changed.
  - The call site is Program.cs Diff, in the events loop just **before** the kill-credit loop (Program.cs:2767-2770), so a killing 崩拳 still counts:
    ```
    foreach e in events where e.Kind == "damage" && e.ActorId == CharacterId && e.SourceActionId > 0 && e.TargetId is { } tid && questHost is not null
      base = (the view monster with Id == tid)?.BNpcBaseId ?? (kill record of tid)?.BNpcBaseId      // pseudo-code
      base > 0 -> foreach u in questHost.OnActionHit(e.SourceActionId, base, e.Sequence) Emit(u)
    ```
  - MEASURED: `CombatEvent(long Sequence, long Tick, string Kind, string ActorId, string? TargetId, string? AbilityId, int Amount,
    int SourceActionId, string? InstanceId, ...)` (Contracts.cs:93-94); the view monster carries `BNpcBaseId` (Program.cs:2761). The kill-record
    helper `Defeated` returns only `(BNpcNameId, Generation)` (Program.cs:2713), so it must also return `BNpcBaseId` for a killing 崩拳. The key
    type is `long` (see §4.3).
  - `bnpcBase` is already in the view (Program.cs:2761 `bnpcBase = m.BNpcBaseId`). If the kill record that `Defeated` returns lacks the base id,
    add it there.
  - **OPEN:** whether a damage event with amount 0 occurs. Any damage event counts.
- Variant V4 = `953`: a new op `{type:"quest-op", op:"action-hit-enemy", questId, actionId, bnpcBase, target}` runs the same ActionHitEnemy with key
  = a negative long built from the front's own 953 counter (no collision with event sequences), and the Diff hook is skipped. V4 = `off` skips both.
- Startup log line `ACTION-RESULT on: rows 66091 s1,s3; 66234 s1,s3; enemy=<damage|953|off>` or `ACTION-RESULT off`.
- Served capability: the two quests carry `capabilities: ["combo-credit"]`. `combo-credit` joins `ClientQuests.FrontServedCapabilities` and
  `event_flow.SUPPORTED_CAPABILITIES` only while `OF_QUEST_ACTION_RESULT=1` on that process. The hint scenes need OF_QUEST_EOBJ, but they are not
  required for completion, so `eobj-interact` is **not** listed for these two quests.

## 5. Front (work/original-client-run, new module `action_result.py`, stdlib only, env read on every call)

### 5.1 Hooks (one line each, guarded by `ar.on()`)

1. `bridge_front.on_action` (bridge_front.py:1848-1856), after `_item_action` and before `e3.decode_action`: `if ar.on_action(self, op, p): return`.
2. `EventFlow.on_client` (event_flow.py:1272), before the station C3/C4 line: `r = ar.on_start(self, d); if r is not None: return r`.
3. `station_flow.pick_interaction(docs, qid, seq, base)` (station_flow.py:354-362) gains `trigger=None`:
   - a Talk route passes `exclude=('action-result',)`;
   - ar passes `only=('action-result',)`.
   With no action-result interactions in a doc (every other quest) the result is unchanged.
4. `station_flow.rewrite_rules` (station_flow.py:524-536): when `s.ctx.get('action')` is set, the `interact` op carries `action`.

### 5.2 `on_action(front, op, p)` (Half A, 473)

```
on() off, op != 473, decode kind != 'target' or type != 1  -> False (old path)
flow = front.evflow; got = flow.table.resolve_target(target) or stn.resolve_eobj(flow, target); not ('eobj', entry) -> False
row  = an active quest q whose current seq has a kind-eobj row with action in actionIds and entry.eobjBaseId in targets -> else False
q.credited_local has the object (front copy from quest-result vars) -> False (old path: the rules refuse in town; ACS 700, MEASURED-live live3.md:102)
send Effect (§3.2.1, target per V3); pending[(q, target)] = {base, instance=levelRow, seq, t}
V1 carrier '473'  -> server_start(q, target) now
V1 carrier 'both' -> timer OF_QUEST_ACTION_WAIT s (default 1.0): still pending -> server_start
V1 carrier '953'  -> nothing (pending expires after 10 s with a log line)
return True   (never forwarded to the rules; Program.cs:1787 would refuse it in town)
```

`server_start(q, target)`:
- EventStart 721 (target as received, handler q, type per V2, arg 0), then EventPlay 502 of the credit scene.
- On the return: rules `interact {questId, seq, eobj, instance, action}` through SceneRun / rewrite_rules, then UpdateQuest from the answer.
- Then EventFinish (same type and arg).
- A rules refusal ends with result 0 (the existing behaviour, event_flow.py:737-744).
- V2 = `none`: no event at all. The rules op is sent at once and only UpdateQuest goes out.

### 5.3 `on_start(flow, d)` (953 and the Talk safety)

- `d.kind == 'ActionResult?'`, the target resolves to a 木人 of a row and the handler is that quest:
  - a session of ours for (q, target) is open -> return an empty Step (log `late 953`). This prevents the safety net at event_flow.py:1278-1280
    from finishing our open session with result 0.
  - pending exists or V1 allows 953 -> cancel the timer and start a session of type 18 with arg = d.arg (EventStart echo). Play the credit scene,
    and handle the return as in server_start.
  - object already credited -> None (safety-net pair; the client is released, no credit).
- `d.kind == 'ActionResult?'`, the target is a front-spawned enemy whose `bnpcBase` is in a kind-enemy row of an active quest at its seq:
  - V4 `953`: send `action-hit-enemy`, then answer with the safety-net pair;
  - otherwise return None (safety-net pair).
- Everything else -> None (unchanged).

Precedence and switch-off behaviour:
- `ar.on_start` runs **before** `stn.on_other` (the E27-eobj C3 carrier, station_flow.py:415-445). With OF_QUEST_ACTION_RESULT on, a 953 on a row
  object never reaches the C3 route.
- With OF_QUEST_ACTION_RESULT off and OF_QUEST_EOBJ_CARRIER=953, the C3 route may pick the `action-result` interaction of the corrected doc and send
  `interact`. The rules refuse it (`action-result-off`, step type use-action-on-eobj), so the event ends with result 0 and nothing is credited.
  With the switch off the quests stay closed, as intended.
- `stn.resolve_eobj` is a plain function and does not read OF_QUEST_EOBJ (MEASURED station_flow.py:250-271), so §5.2 works with OF_QUEST_EOBJ
  unset. Only the hint scenes on Talk need OF_QUEST_EOBJ=1.

Talk 766 on a 木人 keeps the existing OF_QUEST_EOBJ route. With the corrected scene doc (§6.3) it plays the hint scene with `completesStep false`
and sends no rules op (station_flow.py:481-485 "A non-completing interaction plays and sends no rules op").

### 5.4 Probe lines (always logged while `on()`)

- `ACTIONRESULT 473 action=<a> target=<u64> -> quest q object b row r: effect=<V3> carrier=<V1>`
- `ACTIONRESULT 953 target=<u64> handler=<h> arg=<a> value=<v> -> <session|late|credited|enemy-safety|enemy-credit>`
- `ACTIONRESULT fallback server start type <t> after <w> s (no 953)`
- `ACTIONRESULT enemy hit quest q action 56 base 771 -> BH n` (rules log: `quests: action-hit ...`)

These lines decide V1 / V2 / V3 at the first live session.

## 6. Quest-definition fields (definition source: lane class-PGL)

Source: work/e27/lanes/class-PGL/FINAL (READY.md exists; verdict ready-data-only, `registrable:false`, inert). The files are
data/original-client/quests/e27-class-PGL/66091.json and 66234.json. There is no work/codex/takeover2/class-PGL, so there is no Codex alternative
(READY.md:5). The Codex job-objectives proposal (work/codex/expansion-handoff/job-objectives/rule.py) covers later jobs (MCH/DRK/AST/BLU/SGE) with
GetQuestBitFlag8 bits.
- **Adopted:** its gate, i.e. credit only after a host-confirmed effect and only for an unflagged target (rule.py:6-7, :14-15).
- **Not adopted:** its `bit` field and the `CheckAction` branch. The ARR PGL Lua uses UI8 nibbles and a direct action-id compare.
- Also compared: src/Reimagined.Runs/ClassAdvance.cs:18 / :20, a disabled pure preflight table (`Find(id, enabled=false)` returns null; no caller
  outside the file). It has 66091 seq 1 `interact-eobj` over **ten** objects (the five 木人 plus the bystanders 2001514..2001518, or 2001790..2001795
  for 66234), count 5, action 53, and seq 3 `skill-hit-UI8BH` on target **266** (BNpcName), count 3, action 56. **Not adopted:**
  - the Lua accepts the action only on EOBJECT0..4 / EOBJECT10, so a bystander must not credit;
  - OnPreActionResult compares the base id 771, not the name.
  Its counts 5 / 3 and actions 53 / 56 agree with this spec.

### 6.1 Install entry (playable format, read by ClientQuests.LoadCore; trial/<id>.json via OF_QUEST_TRIAL or playable.json)

- Copy from the class-PGL definition: questId, name, level, requirements, issuer and receiver 1003817 哈蒙 (territory 130), and rewards.
- `capabilities: ["combo-credit"]`.
- Steps:

| seq | type | targetEnpc | targetEobj | todos | kills | actionIds |
|---|---|---|---|---|---|---|
| 0 | accept | 1003817 | - | - | [] | - |
| 1 | `use-action-on-eobj` | [] | the five `{eobjId, levelRow}` of §4.1 | `[{qty 5, counter UI8AH, qtySource "client-lua-static GetTodoArgs"}]` | [] | [53] |
| 2 | talk | 1003817 | - | - | [] | - |
| 3 | `use-action-on-enemy` | [] | - | `[{qty 3, counter UI8BH, qtySource "client-lua-static GetTodoArgs"}]` | **[]** | [56] |
| 255 | report | 1003817 | - | - | [] | - |

- Record `sheetQty` (8 / 0, and 1 / 0) next to `qty` so the conflict stays visible.

### 6.2 Front plan

The same steps go into `flow.plans` (trial install). `targetEobj` with levelRow lets `station_flow.resolve_eobj` path 2 find the objects even
without the placement table. They are also in npcs/130.json (path 1).

### 6.3 Scene doc correction (data/original-client/quests/scenes/66091.json, 66234.json)

Replace `interactions`. Basis `listener-index` (INFERRED structure, §2.1); keep `listenerRow`.

| Quest | seq | actor (row) | trigger | playPlan | completesStep |
|---|---|---|---|---|---|
| 66091 | 1 | 木人 rows 0,2,4,6,8 | interact-eobj | [1],[3],[5],[7],[9] | false |
| 66091 | 1 | 木人 rows 1,3,5,7,9 | **action-result** | [2],[4],[6],[8],[10] | true (per target, need 5) |
| 66091 | 1 | 1004382..1004391 rows 10-19, 2001514..2001518 rows 20-24, 1004392 row 25 | as today | [11..20], [21..25], [26] | false |
| 66091 | 1 | 1003817 row 26 | talk | [27] | false |
| 66091 | 2 | 1003817 row 27 | talk | [28] | true |
| 66091 | 2 | rows 28-43 | as today | [29..44] | false |
| 66091 | 3 | 1003817 row 45 | talk | [45] | false |
| 66091 | 255 | 1003817 row 46 | talk | [46, 47] | true |
| 66234 | 0 | issuer | talk-issuer | [0, 1] | true |
| 66234 | 1 | 木人 rows 0,2,4,6 / 25 | interact-eobj | [2],[4],[6],[8] / [27] | false |
| 66234 | 1 | 木人 rows 1,3,5,7 / 26 | **action-result** | [3],[5],[7],[9] / [28] | true (need 5) |
| 66234 | 1 | rows 8-24 | as today | [10..26] | false |
| 66234 | 2 | 1003817 row 27 | talk | [29] | true |
| 66234 | 2 | rows 28-43 | as today | [30..45] | false |
| 66234 | 3 | 1003817 row 45 | talk | [46] | false |
| 66234 | 255 | 1003817 rows 46/47 | talk | [47, 48] | true |

- work/lane-scenes/build_scenes.py must not regenerate these two from order-dp. Add both ids to a `listenerIndexQuests` list there, or make
  check_action_result.py fail when the doc differs from the table.
- Scenes 46/47 (66091) and 47/48 (66234) are a camera cutscene with a CreateCharacter of 秋秋拓. Their HUD flags need scene-flags.json rows. That is
  capability `opening-cutscenes-and-scene-flag-rows`, not this one; without the rows the HUD shows (MEASURED-live analogue live3.md:146).

## 7. Switches and variants (Play-Trial.cmd only; Play-Original.cmd unchanged)

| Switch | Values (default first) | Default in Play-Trial | Evidence for the default |
|---|---|---|---|
| `OF_QUEST_ACTION_RESULT` (front + rules) | `1` / unset-`0` = off (today) | `1` | - |
| `OF_QUEST_ACTION_EOBJ_CARRIER` V1 | `both` / `953` / `473` | `both` | 953 type 18 INFERRED-strong (eobj-area.md:30); server start REFERENCE Sapphire; neither measured, so accept either with flag idempotence |
| `OF_QUEST_ACTION_WAIT` | seconds, `1.0` | `1.0` | INFERRED (an Effect lands in < 0.1 s on loopback; the timer only matters when the client sends no 953) |
| `OF_QUEST_ACTION_EOBJ_EVENT` V2 | `18` / `7` / `none` | `18` | 18 = the listener type (MEASURED-static rows) and the 953 type; 7 = Sapphire Nest (REFERENCE); `none` = UpdateQuest only (the credit scene is empty anyway) |
| `OF_QUEST_ACTION_EFFECT_TARGET` V3 | `echo` / `low` / `none` | `echo` | INFERRED: the client named the object with this u64; `low` = low dword only (the e3_exp.py:118 rule for BNpcs); `none` = no Effect (measurement only; expect the ACS-700-like cast end) |
| `OF_QUEST_ACTION_ENEMY` V4 (front + rules) | `damage` / `953` / `off` | `damage` | MEASURED-live: rules damage events for action 56 exist (play-1797112684-rules.log:354); 953 on a BNpc INFERRED |

Play-Trial.cmd lines (implementer), each with a `rem` naming the off value:
```
set OF_QUEST_ACTION_RESULT=1
if not defined OF_QUEST_ACTION_EOBJ_CARRIER set OF_QUEST_ACTION_EOBJ_CARRIER=both
if not defined OF_QUEST_ACTION_EOBJ_EVENT set OF_QUEST_ACTION_EOBJ_EVENT=18
if not defined OF_QUEST_ACTION_EFFECT_TARGET set OF_QUEST_ACTION_EFFECT_TARGET=echo
if not defined OF_QUEST_ACTION_ENEMY set OF_QUEST_ACTION_ENEMY=damage
```
- The two quests must be installed: OF_QUEST_TRIAL with 66091,66234 and their trial files, or playable.json entries.
- OF_SCENES_NEW=1 is already set (Play-Trial.cmd:5). OF_QUEST_EOBJ=1 is optional (hint scenes only; §5.3).
- Everything here is INFERRED and nothing is MEASURED-live, so all defaults carry the INFERRED label in the launcher comment.

## 8. Offline tests (ephemeral loopback ports, temp save dirs; never state/original-client or careers.json)

Python, new `work/original-client-run/test_action_result.py`, `-I -B`, fake link and clock:

1. Off: a 473 at 0x1003f4c7f with action 53 takes the old path (a `request`/`confirm` link message). No Effect comes from the module.
2. On, `both`, 66091 at seq 1:
   - 473 (seq 7) -> one Effect 872. Byte-check target u64 at +0 and +0x70, action 53, source seq 7, count 0, and 120 bytes.
   - 953 `{0x1003f4c7f, 0x1022B, arg 5, 1}` -> EventStart 721 `type 0x12, arg 5`, then EventPlay 502 scene 2.
   - The return 710 scene 2 `[0, 0]` -> link `quest-op interact {66091, seq 1, eobj 2001718, instance 4148351, action 53}`.
   - The fake answer entry vars `11 00 00 00 00 00` -> UpdateQuest 718 bytes as in §3.2, then EventFinish 177 `type 0x12, result 1, arg 5`.
3. `both` with no 953: the fake clock passes 1.0 s -> server start (EventStart type 18, arg 0, same target) and the same scene and op. A 953 that
   arrives later while the session is open -> empty Step, no second op, the open session is untouched.
4. 953 for an object whose flag is set (fake mirror) -> safety-net pair, no rules op.
5. A 473 with action 54 on a 木人, or with 53 on a non-row object (2001514) -> old path.
6. Talk 766 on 2001718 with OF_QUEST_EOBJ=1 and the corrected doc -> scene 1, no rules op. pick_interaction with `exclude` never returns the
   action-result interaction.
7. V2 `7` -> EventStart type 7. V2 `none` -> no 721/502/177, the op goes out at once, UpdateQuest on the answer.
8. V3 `low` -> +0 / +0x70 = 0x003f4c7f. V3 `none` -> no Effect.
9. 66234 rows: 2001802 -> credit scene 28. The flag-order table §2.1 matches action-result.json.
10. 953 on an enemy entity (base 771 in the spawn table) at seq 3: V4 `damage` -> safety-net pair and no op; V4 `953` -> `action-hit-enemy` op
    plus the pair.

.NET (a section in Reimagined.Quests.Checks or a new `tests/Reimagined.ActionResult.Checks`, fast tier):

1. Off: `use-action-on-eobj` refuses (`action-result-off`). LoadCore still loads both definitions (empty kills, so no StationIssue).
2. 66091 Interact(53) on the five objects in order -> vars of §3.2 after each. The fifth -> seq 2 and zeros. A repeat -> `already-credited` with
   identical bytes. Action 54 -> `wrong-action`. Instance 4148352 with object 2001718 -> `wrong-eobj-instance`.
3. 66234 same with flag order CL, AL, BH, BL, CH.
4. Seq 3 BH starts at 0 although BH was 1 in seq 1 (the Advance clear).
5. ActionHitEnemy(56, 771, k1), (56, 771, k2), (56, 771, k3) -> BH 1, 2, then seq 255. Each of these leaves the bytes unchanged:
   - (54, 771) and (56, 350);
   - a repeat of k1;
   - a quest not at seq 3;
   - QuestKill of BNpcName 266.
6. Program-level (existing host harness): a damage event `{ActorId = CharacterId, SourceActionId 56}` on a monster with BNpcBaseId 771 -> one
   `quest-update`. The same event from a companion actor -> none. A killing 崩拳 (target in the kill record only) -> counted.
7. A table check: the generator output equals the shipped action-result.json (CR ignored), and names are verbatim from the TC sheets.

No test needs the client, the game or the reserved ports. Spawn sources do not change (the 141 ambient 771 group already exists), so
check_enemy_names.py is not required. Run it anyway if the integrator touches spawns.

## 9. Quests unblocked

### 9.1 By this capability (definition source lane class-PGL, FINAL)

| Quest | Name | Lv | Class | Prerequisites | Still needs |
|---|---|---|---|---|---|
| 66091 | 疾風迅雷 | 10 | 格鬥士 | 66090 堅若磐石 + 66069 疾風迅雷的格鬥士 | install (§6.1); scene-flag rows for 46/47 (cosmetic) |
| 66234 | 疾風迅雷 | 10 | 格鬥士 | 66090 堅若磐石 + 66089 一擊 | same; 47/48 |

**Neither is naturally reachable until 66090 is playable** (arr-quest-status-v2.json `upstreamNotPlayable: [66090]`). 66090 seq 3 uses the same
carrier on four other EObjs: rows 7, 10, 13, 16 are type 18 on 2001541..2001544, `IsActionTarget` SEQ_3 with ACTION0 53. Each hit spawns event
enemies, BNpcBase 131 listeners type 5 (MEASURED-static, class-PGL-MNK.json; data/story/scenes/66090.json). Its counter is UI8AH, max 4.
That needs a third row kind (`eobj-trigger`: a hit starts the K1 event-enemy spawn instead of a flag), plus `event-enemies`. It belongs to
capability `eobj-interact` / `event-enemies` and is not specified here. Until it lands, testing 66091/66234 needs the TEST AID `questgrant` and is
"not normally playable" (plan.md §0 trap). Downstream, 66094 鬥魂不再 (either 66091 or 66234) still needs eobj-interact and quest battle 30.

### 9.2 Sharing the carrier, not unblocked here (type-18 listener rows, MEASURED-static)

- ARC: 65582, 65603, 65604, 65670 (Action 97 on EObjs).
- CNJ: 65628 (on ENpc 1003001).
- ROG/NIN: 65749, 65751.
- MRD/WAR: 65849, 65852.
- PGL: 66090, 66098.
- ACN line: 66637 (Action 7568 on ENpcs).

Each also needs other closed capabilities (arr-quest-status-v2.json states). The front path in §5 is written for any `kind: eobj` row, so their
rows are data work once their other capabilities exist.

## 10. Live checklist lines (implementer appends to work/e28/live-checklist.md)

- combo-credit 1 (66091/66234 seq 1): use 連擊 on a 木人 in 烏爾達哈現世回廊 and watch for an `ACTIONRESULT 473` line, then whether `ACTIONRESULT 953`
  follows or the fallback server start fires. On screen: the 連擊 animation plays on the dummy, the to-do reads 1/5, and the marker over that dummy
  goes away. If no 473 is sent at all, the client refused the target (OPEN). Alternatives: `OF_QUEST_ACTION_EOBJ_CARRIER=953|473`.
- combo-credit 2 (Effect target): if the hit animation stalls or the hotbar locks after the 473, try `OF_QUEST_ACTION_EFFECT_TARGET=low` (then
  `none` to measure).
- combo-credit 3 (event type): if the credit scene leaves the character "occupied in event", or the event shows an error, try
  `OF_QUEST_ACTION_EOBJ_EVENT=7`, then `none` (UpdateQuest only).
- combo-credit 4 (hint): clicking a 木人 (with OF_QUEST_EOBJ=1) shows 「木人立在這裡……」 and does **not** advance the to-do. A click that credits
  means the scene doc correction was not applied.
- combo-credit 5 (seq 3, 中央薩納蘭): three own 崩拳 hits on 盧恩族護甲手 give 1/3, 2/3, then the report step. Check that the name shown is 盧恩族護甲手.
  Watch for `ACTIONRESULT 953` on the enemy: if it appears, `OF_QUEST_ACTION_ENEMY=953` is the alternative credit source. Kills without 崩拳
  must not count.
- combo-credit 6 (report): Hamon plays the 秋秋拓 cutscene and then the reward (66091 scenes 46 -> 47; 66234 47 -> 48). If only the reward window
  appears, the scene doc correction is missing.

## 11. OPEN / out of scope

- Whether the TC client sends 473 at a client-placed EObj, what u64 it uses, and whether it then sends 953 (V1, V3). Never traced.
- The meaning of the 953 `arg` / `value`; UI8AL at SEQ_3 (`IsAcceptEvent(ENEMY0)` false when AL >= 1).
- Whether the hint scene really belongs to the Talk row and the empty scene to the ActionResult row: the listener-index pairing is INFERRED.
  Wrong pairing still plays the same text for every object, and the credit scene is empty.
- No rules-side GCD, combo or form state for a 連擊 on a 木人: the rules never see that hit. The client timed the GCD itself. Raptor form after a
  dummy hit is not granted (town). Harmless for this quest, because seq 3 is in another zone.
- No dummy hit with auto-battle: auto-rotation never targets EObjs; the player presses 連擊 by hand (MEASURED-live: manual 473 works, live3.md:102).
  In seq 3 the auto-rotation casts 崩拳 by itself (MEASURED-live rules log :349). Targeting 盧恩族護甲手 first is capability `quest-aware-auto`.
- 66090's `eobj-trigger` kind (§9.1) and the 12 sharing quests (§9.2).
