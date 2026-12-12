# Spec: capability `use-action` (E28, read-only spec writer, 2026-12-12)

v2 token `use-action`, status missing, blocks 3: 65628 水之試煉 (CNJ Lv15), 65662 中飽私腹 (ROG Lv10), 65682 消逝之星 (ROG Lv20).
Source: work/e28/capabilities.json:59, work/e28/plan.md:44 (evidence "none").

Marks: MEASURED-live = a live trace line. MEASURED-static = local data or code read for this spec. INFERRED = reasoned from those. OPEN = needs a live session.
REF = the reference folder D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10, clue only (Sapphire 3.3 copy, nothing executed).
`data/story/scenes/<id>.json` files are single-line JSON. They are cited as `hooks.<Hook>[i]` or `scene N step k`, not by line.

## 0. Summary: two mechanisms share one token

The local quest Lua shows that "use-action" covers two client mechanisms. They need different packets and rules.

| Part | Quest / seq | What the Lua checks | Evidence |
| --- | --- | --- | --- |
| **A. action on a target** | 65628 seq 4 「對身受重傷的鬼哭隊隊員施放療傷」 | `IsActionTarget`: seq == SEQ_4 and `p2:GetBaseId() == ACTOR3` (1003001 身受重傷的鬼哭隊隊員) and `p3 == ACTION0` (120 療傷) | MEASURED-static `data/story/scenes/65628.json hooks.IsActionTarget[0]`, defines ACTION0=120, ACTOR3=1003001 |
| **B. status-gated range (eavesdrop)** | 65682 seq 2 「在拉撒格蘭關使用「隱遁」收集情報」; 65662 seq 4 (three ToDos: 俾斯麥餐廳 / 利姆薩・羅敏薩碼頭 / 東國際商店街) | `IsQualified`: at that seq, range `EVENTRANGEn` is unqualified when `not p1:IsStatus(STATUS0)`, STATUS0 = 614 隱遁. The eavesdrop scenes branch on `IsStatus(STATUS0)` themselves. No hook reads an action id. | MEASURED-static `data/story/scenes/65682.json hooks.IsQualified[0]`, `65662.json hooks.IsQualified[0..2]`, defines STATUS0=614 in both |

So for Part B the gate is the **status 614**, not an action id. Action 2245 隱遁 matters only because it grants that status:
- MEASURED-static: TC Action 2245 Column11 = 614 (local_excel read of named_tables/exd Action).
- MEASURED-static: data/original-client/progression/ROG.json:206 (2245 隱遁, Lv10, classJob 29, recast100ms 200, cast 0, range 0, `rulesImplemented: false`).

The other definition action ids [2253, 3234, 6251, 16903] are same-name Action rows. 2253 grants status 615, and 3234, 6251 and 16903 grant none (MEASURED-static, Action Column11). They are not used.

**Neither part alone opens a quest.** See §9.

## 1. Evidence inventory

### 1.1 Client -> server

| Packet | Layout | Mark |
| --- | --- | --- |
| 473 ActionRequest, 32 B | +0 u8 exec, +1 u8 type (1 = action), +4 u32 action id, +8 u16 seq, +0xa u16 rot, +0xc u16 dir, +0x10 u64 target, +0x18 u32 arg | Layout MEASURED-static work/original-client-run/e3_exp.py:199-204. Live sample (Bloodbath, self target) play-1797112684-front.log:78705-78706 `00011140761d0000 9800b730b7300000 0300001000000000 0000000070020000` |
| 473 with an ENpc target | u64 target = layout instance id \| (1 << 32) | INFERRED. Same form as the Talk 766 target (MEASURED-live live3.md:32, raw `d63a3c0001000000...` = instance 0x3c3ad6, type 1) and the CT 500 emote target (MEASURED-live live3.md:109, `0x100117e90` -> ENpcBase 1000576). Never seen for 473 |
| 953 "ActionResult?", 24 B | +0 u64 target, +8 u32 handler, +0xc u32 arg, +0x10 u8 value | Layout MEASURED-static docs/original-client-event-packets.md:159 (send site 0xb65fa5). Meaning INFERRED: an event start of type 18 ActionResult (REF Kawari EventType, docs/original-client-event-packets.md:146). By analogy with emote: CT 500 is followed by op 994, the emote event start (MEASURED-live live3.md:109, first emote only). Never seen live; arg = action id is INFERRED |
| 434 WithinRange, 24 B | +0 u32 arg = range Level row, +4 u32 handler (quest id), +8 f32 x, y, z, +0x14 u32 0 | MEASURED-live play-1797112684-front.log:65136-65141 (arg 8371791 = Level row of 69389, handler 0x10f0d, packet pos inside the row). Whether the client sends 434 for a range whose `IsQualified` is false is OPEN |
| EventReturn 710 / 486 | handler, u16 scene, u8 status, u8 count, params | MEASURED-live live3.md:47, 59, 83 (status 0x38 = interrupted by travel, 0x39 = refused/released). Status after the Lua's `CancelEventScene` is OPEN |
| CT 104 status off | p1 & 0xFFFF = status id | MEASURED-static bridge_front.py:2033-2050 (gate `status_removable`, bridge_front.py:203) |
| CT 105 cast cancel | p1 = action id | MEASURED-static bridge_front.py:2053-2062 (answered with ACS 15 {538, 1, action, 1}, REF Sapphire) |

### 1.2 Server -> client

| Packet | Use here | Mark |
| --- | --- | --- |
| Effect 120 B `e3.p_effect(main_target, action, global_seq, effects, rot, src_seq, anim_lock)` | Cast result of Cure on the NPC, and the Hide effect | Layout MEASURED/REF e3_exp.py:117-126. Note there: "u64 target at +0x70 (upper half must stay 0)". So a type-1 ENpc id cannot be written whole, which is why §5.3 has variants |
| GainEffect entry `struct.pack('<BBBHBH', 14, 0, 48, param, 0, statusId)` | Hide grants 614 | Precedent bridge_front.py:1981-1982 (Sprint 50, REF Kawari, comment bridge_front.py:1902-1906). The Sprint path runs live (E18) |
| StatusEffectList 851 (30 × {u16 id, u16 param, f32 seconds, u32 source}) | Shows 614 so the client's `IsStatus(614)` is true | MEASURED bridge_front.py:3487-3524 (`_status_entries`, `_player_status`). Front-held statuses (sprint, food) are appended there |
| ACS 700 `e3.p_acs(700, 0, 1, actionId, 0, 0, seq)` | Refused request (Hide in combat) | MEASURED-live live3.md:102 (Bloodbath refusal ends the client cast) |
| EventStart 721 `event_start(target, handler, ev_type, flags, arg)` | Range type 10 with arg = Level row; ActionResult type 18 | event_packets.py:73-77. Live type-10 sample play-1797112684-front.log:65141 (target 0x10000003 = player, handler 0x10f0d, type 0x0a) |
| EventPlay family `event_play(target, handler, scene, params, flags)` | Eavesdrop / hint scenes | event_packets.py:80-91 |
| EventFinish 177 `event_finish(handler, ev_type, result, arg)` | Echoes type and arg | event_packets.py:94-98. Live sample play-1797112684-front.log:65142 `0d0f0100 0a 01 0000 4fbe7f00` (arg 8371791 echoed) |
| UpdateQuest 718 | Counter / sequence change after a credit | MEASURED-live live3.md:29, 47-50 (ToDo nibbles, seq 255) |
| EventNotice (Sapphire `sendEventNotice`) | Not used | OPEN. No local opcode: Notice ×5 are slots 375-379 (docs/original-client-protocol.md:67), with no id or layout. live3 showed ToDo counts updating from 718 alone (live3.md:29, 110). Leave it out |

### 1.3 Quest data read for this spec

- 65628: Sapphire `ClsCnj003.cpp:241-248` (REF, the copy contains no caller of `onEObjHit`): `onEObjHit(actor == Actor3 && actionId == Action0)` -> `sendEventNotice(3)` + `setSeq(Seq5)`, with no scene. Talk scenes: Actor3 seq 4 -> 9, seq 5 -> 10; Actor5 seq 4 -> 13, seq 5 -> 14, seq 6 -> 21 (`ClsCnj003.cpp:131-150`, REF).
- 65628 text (MEASURED-static D:/Download/nj4h96/tables/quest/000/ClsCnj003_00092.json rows 74-76):
  - scene 13 = 老練的幻術士 「……請你去使用「療傷」治療那邊的衛兵。」
  - scene 9 = 「呃……」
  - scene 10 = 「哈……可以……呼吸了……」
  - This matches the Sapphire scene numbers (INFERRED alignment).
- 65682 scene 9 (MEASURED-static `65682.json` scene 9): BindCharacter EAVESDROP1 5107890 / EAVESDROP2 5107903.
  - Branch `not IsStatus(614)`: guard 「停下！這裡禁止外人進入…」, then SYSTEM_000_071 「…與他們拉開距離使用「隱遁」後再接近吧。」, then `CancelEventScene`.
  - Else: SYSTEM_000_060 「檢查中的警備兵好像在說著什麼……」 and the cargo dialogue (seq 2 journal: gather information from the guards inspecting the cargo).
- 65682 scene 16 = SYSTEM_000_072 「…使用「隱遁」後接近，看看情況……」 (hint).
- 65662 scenes 6/7/8 bind EAVESDROP1/2/3 with the same two-branch shape. Scenes 9/10/11 are single hint SystemTalks naming 黛文・達芙 / 雷雷納斯 / 蓋爾夫. Scene 6's hidden branch is 黛文・達芙's complaint (Bismarck).
- Ranges (MEASURED-static data/original-client/quests/range-triggers.json):

| quest | define | Level row | terr | centre (radius) | gate | line |
| --- | --- | --- | --- | --- | --- | --- |
| 65682 | EVENTRANGE0 | 5107907 | 134 | (181.13, 70.17, 332.19) box 6.4×8 | UI8AL ≥ 1 | :72 |
| 65682 | EVENTRANGE1 | 5411165 | 134 | (178.47, 70.60, 336.20) box 12 | file: no-accept-branch | :73 |
| 65662 | EVENTRANGE0 | 5102250 | 128 | (-53.53, 45.50, -159.70) r 4.5 | UI8BL ≥ 1 | :66 |
| 65662 | EVENTRANGE1 | 5098053 | 129 | (-191.92, 6.62, 211.65) r 3.9 | UI8AL ≥ 1 | :64 |
| 65662 | EVENTRANGE2 | 5098095 | 129 | (-150.20, 22.31, 36.76) r 5.0 | UI8BH ≥ 1 | :65 |
| 65662 | EVENTRANGE3 | 5403407 | 128 | concentric with EVENTRANGE0, r 10.1 | accept-no-counter | :67 |
| 65662 | EVENTRANGE4 | 5404406 | 129 | concentric with EVENTRANGE1, r 8.3 | accept-no-counter | :68 |
| 65662 | EVENTRANGE5 | 5404407 | 129 | concentric with EVENTRANGE2, r 10.3 | file: no-accept-branch | :69 |

- Data conflict: range-triggers.json marks 5411165 (65682 EVENTRANGE1) and 5404407 (65662 EVENTRANGE5) as `no-accept-branch`. The Lua has accept branches for both: `65682.json hooks.IsAcceptEvent[13]` (`p4 == EVENTRANGE1` -> true) and `65662.json hooks.IsAcceptEvent[11]` (`p4 == EVENTRANGE5` -> true). Trust the Lua. Record the generator miss (same class as the parser miss noted in work/e26/specs/range-packets-rooms.md:308).
- 65662 ToDo counters (MEASURED-static, two sources agree):
  - `65662.json hooks.GetTodoArgs[4..6]`: todo 3 = UI8BL, 4 = UI8AL, 5 = UI8BH.
  - definitions-e25d.json 65662 seq 4 todos give the same counters.
- Range -> scene table (INFERRED, from content: EAVESDROP binding, named NPC, the range gate counter equal to the ToDo counter, and hint ranges concentric with their eavesdrop range):

| quest | range | scene | role | ToDo |
| --- | --- | --- | --- | --- |
| 65682 | 5107907 | 9 | eavesdrop | index 1, UI8AL |
| 65682 | 5411165 | 16 | hint | — |
| 65662 | 5102250 | 6 | eavesdrop 黛文・達芙, 俾斯麥餐廳 | 3, UI8BL |
| 65662 | 5098053 | 7 | eavesdrop 雷雷納斯 (name from hint scene 10), 碼頭 | 4, UI8AL |
| 65662 | 5098095 | 8 | eavesdrop 蓋爾夫 (name from hint scene 11), 東國際商店街 | 5, UI8BH |
| 65662 | 5403407 | 9 | hint | — |
| 65662 | 5404406 | 10 | hint | — |
| 65662 | 5404407 | 11 | hint | — |

- This CONTRADICTS the order-dp scene maps:
  - data/original-client/quests/scenes/65682.json and the gap-data-5 FINAL copy put scene 9 on seq 1 ACTOR4 女性警備兵 and scene 16 on seq 3 EOBJECT0.
  - data/original-client/quests/scenes/65662.json puts scene 7 on seq 5 ACTOR4 and scene 8 on seq 6 ACTOR4. By content, seq 5 ACTOR4 is scene 12 (「使用「隱遁」收集到情報了嗎？」), seq 6 ACTOR4 is scene 13 (YesNoQuestBattle QUESTBATTLE0 = 90), seq 7 ACTOR4 is scene 16, and seq 255 ACTOR0 is scene 18 (QuestReward).
  - The integrator must not play scene 9 at seq 1 for 65682 or scenes 7/8 at 維・凱碧 for 65662.

### 1.4 Hide rules (MEASURED-static, TC ActionTransient 2245 text)

- Duration permanent.
- Using any action other than 衝刺 (Sprint, action 3), or using 隱遁 again, removes it.
- Usable only out of combat.
- Movement speed −50% (applied by the client from the status: INFERRED).

### 1.5 Current code paths that would break these quests today (MEASURED-static)

- `bridge_front.on_action` (bridge_front.py:1848-1900): `rules_id(target)` is None for a client-placed ENpc, and the request is still sent as `confirm`. The rules refuse it, so the client gets ACS 700, the cast ends, and nothing happens.
- 2245 has `rulesImplemented: false`, so it is refused `no-rule-ability` like Bloodbath (live3.md:102). Status 614 never reaches the client, so `IsStatus(614)` is false and the eavesdrop range stays unqualified.
- `range_flow` (OF_QUEST_RANGE) sets a counter and the safety net answers start+finish with no scene. `RunService.QuestRange` (src/Reimagined.Runs/RunService.QuestRange.cs:74-104) never advances the sequence.
- `QuestRules.Interact` (src/Reimagined.Runs/ClientQuests.cs:378-401) accepts `use-action-at-location` only with an EObj target. 65662 seq 4 has none, so it refuses `wrong-eobj`.
- `QuestStepDef` (ClientQuests.cs:22-39) carries a single `TodoCounter`. 65662 seq 4 needs three.
- class-CNJ types 65628 seq 4 as `talk` on 1003001. The plain talk op would advance the step by talking (scene 9), which is wrong.
- `station_flow.on_other` (station_flow.py:416-445) routes 953 only when the target resolves to an EObj; an ENpc target falls to the safety net.

## 2. Switches (all default off; Play-Original.cmd unchanged)

| Switch | Values | Effect |
| --- | --- | --- |
| `OF_QUEST_USE_ACTION` | unset/0 = off (every path byte-identical to today); `1` = `both` (default trial); `473`; `953` | Master switch, read by the front and the rules host. Part A carrier: `473` credits when the front completes the cast; `953` credits only on a client 953; `both` credits on whichever comes first (the second is answered but not re-credited). Part B (Hide + ranges) is on for every non-zero value |
| `OF_QUEST_USE_ACTION_EFFECT` | `self` (default) / `npc` / `none` | Part A cast-end Effect: `self` = main_target the player, 0 entries; `npc` = main_target = low dword of the NPC target (upper half 0, per the e3_exp.py:118 rule); `none` = no Effect (client cast ends on its own) |
| `OF_QUEST_USE_ACTION_CREDIT` | `both` (default) / `return` / `status` | Part B credit rule: `both` = the return status is 0 and the front held 614 at the 434; `return` = return status 0 only; `status` = 614 held only (credit at the 434, scene still played) |
| `OF_QUEST_USE_ACTION_HINT` | `1` (default) / `0` | Part B hint ranges: `1` = play the hint scene; `0` = the old safety-net start+finish |
| `OF_QUEST_USE_ACTION_HIDE_ZONE` | `drop` (default) / `keep` | Whether a zone change removes 614. The original is OPEN |

Play-Trial.cmd gets one line: `set OF_QUEST_USE_ACTION=1`. The variant switches stay unset, so the defaults above apply.

Capability waiver: add the token to station_flow.py `SWITCH['use-action'] = 'OF_QUEST_USE_ACTION'` and `CAP_TOKEN['use-action'] = 'use-action'` (station_flow.py:56, 66). This uses the existing per-switch waiver pattern. Do not edit `event_flow.SUPPORTED_CAPABILITIES` (event_flow.py:376) or `ClientQuests.cs:105 FrontServedCapabilities`: they must stay equal (asserted, work/e27/lanes/c5-sb-jobs/STATUS.md:42) and stay off by default.

## 3. Quest-definition fields (new, optional; old files without them load unchanged)

Step-level block `useAction`, plus the new step type `use-action` for Part A. The rules accept type `use-action` and `use-action-at-location` when the block is present.

```json
"useAction": {
  "mode": "target-npc",                 // Part A
  "actionIds": [120],                   // Lua ACTION0 (MEASURED-static)
  "targets": [1003001],                 // ENpcBase, Lua ACTOR3 in IsActionTarget
  "counter": "UI8AL", "threshold": 1,   // the step ToDo counter; advance at threshold
  "evidence": "65628.json hooks.IsActionTarget[0]; Sapphire ClsCnj003.cpp:241 onEObjHit -> Seq5 (REF)"
}
```

```json
"useAction": {
  "mode": "status-range",               // Part B
  "requiredStatus": 614,                // Lua STATUS0 (MEASURED-static)
  "grantingActions": [2245],            // informational: Action 2245 Column11 = 614
  "ranges": [ {"levelRow": 5107907, "define": "EVENTRANGE0", "territory": 134, "counter": "UI8AL", "threshold": 1, "scene": 9, "todoIndex": 1} ],
  "hintRanges": [ {"levelRow": 5411165, "define": "EVENTRANGE1", "territory": 134, "scene": 16} ],
  "advance": "all-ranges",              // seq advances when every range counter >= threshold (INFERRED)
  "evidence": "65682.json hooks.IsQualified[0], IsAcceptEvent[6..7,13]; scene 9 / 16 content; range-triggers.json:72-73"
}
```

Per-quest values:

- **65628 seq 4** (class-CNJ FINAL 65628.json):
  - Set type `use-action` and add the target-npc block above. Replace `actionIds`/`actionEvidence` with the block, or keep them as informational.
  - Add talk interactions that do not complete the step (INFERRED from REF Sapphire plus MEASURED text):
    - 1003001 seq 4 -> scene 9, seq 5 -> scene 10;
    - 1003057 seq 4 -> scene 13, seq 5 -> scene 14.
  - With these talks the player is not left without a response. They are not needed for the credit.
- **65682 seq 2** (gap-data-5 FINAL 65682.json):
  - Add the status-range block above. Drop `actionIds` (2253/3234/6251/16903 are wrong).
  - Correct its scene map: remove scene 9 from seq 1 ACTOR4 and scene 16 from seq 3 EOBJECT0.
  - Keep the EOBJECT0 2004903 interaction as non-completing (scene 10 is an empty handler).
- **65662 seq 4** (no lane owns it; definitions-e25d.json is the only definition source):
  - `ranges` = 5102250/UI8BL/scene 6/todo 3, 5098053/UI8AL/scene 7/todo 4, 5098095/UI8BH/scene 8/todo 5.
  - `hintRanges` = 5403407/9, 5404406/10, 5404407/11.
  - It also needs a corrected scene map (§1.3). Until a definition file exists, the quest stays closed with the gap "no definition file (definitions-e25d.json only); scene map 65662 order-dp contradicted for seq 5/6/7".

## 4. Rules-host protocol additions (src/Reimagined.OriginalFront + src/Reimagined.Runs)

### 4.1 Message

Front -> rules (new quest-op arm):

```json
{"type":"quest-op","ctx":n,"op":"use-action","questId":q,"action":a,"npc":<ENpcBase or 0>,"levelRow":<row or 0>,"hidden":true|false,"source":"473"|"953"|"range-scene"|"range-434"}
```

Rules -> front: the existing `quest-result` (QuestHost.QuestResult), whose entry carries seq/counters/vars. The front turns it into UpdateQuest 718 on the existing path.

### 4.2 Code changes

- `QuestHost.cs` quest-op switch (QuestHost.cs:96-121): add `"use-action" when UseActionOn => runs.QuestUseAction(op("quest-use-action"), q, I("action"), npc, I("levelRow"), (bool?)m["hidden"] ?? false)`.
  - `UseActionOn` = `Environment.GetEnvironmentVariable("OF_QUEST_USE_ACTION")` is non-empty and not "0". Read it once per host instance, like `QuestRangeTable.SwitchOn` (Program.cs:111).
  - Off: the op falls to `unknown-op` as today.
- `RunService.Quests.cs`: `QuestUseAction(...)` is one receipted `store.Mutate` with kind `quest-use-action`, modelled on QuestEmote (RunService.Quests.cs:123-131).
- `ClientQuests.cs`:
  - Parse the `useAction` block into `QuestStepDef.UseAction`, a record with Mode, ActionIds, Targets, Counter, Threshold, RequiredStatus, Ranges (LevelRow, Counter, Threshold, Scene, TodoIndex) and HintRanges (LevelRow, Scene).
  - Validate counters against `CounterNames`, as QuestRange does (RunService.QuestRange.cs:43-44).
  - `InitCounters`: on entering a step with status-range ranges, zero each range counter.
- `QuestRules.UseAction(log, q, action, npc, levelRow, hidden)`: refusals and effects in order.
  1. `not-active` (no progress for q).
  2. `not-a-use-action-step` (st is null or st.UseAction is null).
  3. **target-npc** mode:
     - `wrong-action` if `action ∉ ActionIds`;
     - `wrong-npc` if `npc ∉ Targets`;
     - `already-credited` if the counter ≥ threshold;
     - else set the counter to threshold and `Advance(q, p)`. Sapphire goes straight to Seq5 (REF), and `NextSeq` gives 5 here.
  4. **status-range** mode:
     - `unknown-range` if `levelRow` is in neither Ranges nor HintRanges;
     - `hint-only` if it is a hint row (accepted false, log only; the front should not send these);
     - `not-hidden` if `!hidden` and `OF_QUEST_USE_ACTION_CREDIT` ≠ `return`;
     - `already-credited` if that range's counter ≥ threshold;
     - else set the counter, then `Advance` when every range counter ≥ its threshold;
     - return the entry either way.
- QuestRange interplay: when `OF_QUEST_RANGE=1` is also on, `RunService.QuestRange` must refuse `owned-by-use-action` for a Level row listed in any `useAction.ranges/hintRanges`. Otherwise both ops could set the counter.

Hide is not modelled in the rules (front-held, like Sprint/food; see §5.2). The rules see it only through `hidden`. Recorded adaptation: the rules' auto-rotation never casts 2245.

## 5. Front (work/original-client-run)

New module `use_action.py` (pure decisions, no sockets), plus hooks in bridge_front.py. Every hook tests `use_action.on()` first.

### 5.1 Part A: action on a target (state machine)

States per connection: `IDLE` → `CASTING{seq, action, quest, npc, target_u64, t0, cast_s}` → `CREDIT_WAIT{quest, npc, action, deadline}` → `IDLE`.

1. **Hook** `bridge_front.on_action`, before `_travel_action` (bridge_front.py:1848). For op 473, type 1:
   - resolve the target with `flow.table.resolve_target(t)`, falling back to `(t & 0xFFFFFFFF) | 1 << 32`, as `station_flow.emote_target` does (station_flow.py:614-633);
   - match an **active** quest in `evflow.mirror` whose current step's `useAction.mode == target-npc`, with `action ∈ actionIds` and the resolved ENpcBase ∈ targets.
   - No match: return False and the old path runs unchanged.
2. **Match → CASTING.**
   - Do not send `confirm`/`request` to the rules, and send no ACS 700.
   - The client runs its own cast bar from its own request (client-timed, bridge_front.py:3589). `cast_s` = Action Cast100ms / 10 from data/original-client/progression/<class>.json (120: 1.5 s, CNJ.json:163-166).
   - Start a timer for `cast_s`. Log `USEACTION cast start quest q npc n action a seq s (INFERRED target form)`.
3. **CASTING, CT 105 for this action** (bridge_front.py:2053): the existing ACS 15 answer, then IDLE with no credit. A death or zone change in CASTING also goes to IDLE.
4. **Timer fires:** send Effect per `OF_QUEST_USE_ACTION_EFFECT`: `e3.p_effect(main, 120, ++global_seq, [], rot, src_seq=seq, anim_lock=0.6)`.
   - `self`: main = player id. `npc`: main = target & 0xFFFFFFFF. `none`: nothing.
   - Then, for `473`/`both`: send `quest-op use-action {source:'473'}` and go to CREDIT_WAIT (deadline 5 s). For `953`: go to CREDIT_WAIT and wait for a 953 (deadline 3 s; on expiry log `USEACTION no 953 seen (variant 953)` and go to IDLE).
   - MP and recast: the client shows its own recast. MP is not spent (recorded adaptation, OPEN against the original). Alternative: route the cost through the rules' cast path later.
5. **953 while CASTING or CREDIT_WAIT** (hook in `EventFlow.on_client` before `station_flow.on_other`): when handler == quest and the target resolves to the same NPC:
   - answer `event_start(player_or_target, handler, 18, 0, arg)` + `event_finish(handler, 18, 1, arg)` (no scene, as Sapphire plays none, REF);
   - for `953`/`both`: send `quest-op use-action {source:'953'}` unless already sent.
   - A 953 with no matching state falls to the existing paths.
6. **quest-result accepted:** the existing quest-result path sends UpdateQuest 718, and the step advances 4→5. A refusal is logged; the client stays at seq 4.

### 5.2 Part B: Hide (status 614, front-held)

- **Hook** next to `_sprint_action` (bridge_front.py:1908): 473 type 1, action 2245, switch on.
  - If combat is on (front `r_combat` state, bridge_front.py:4204): ACS 700 refusal, log `HIDE refused: in combat`.
  - If 614 is already held: remove it (toggle; ActionTransient 2245) and resend the status list.
  - Else: `self.hide = dict(status=614, since=now)`, send Effect with the GainEffect entry `pack('<BBBHBH', 14, 0, 48, 0, 0, 614)` and `anim_lock=0.6`, then `_player_status(force=True)`.
- `_status_entries` appends `(614, 0, 0.0, player)` while `self.hide` is held. Seconds 0 = permanent (INFERRED: no timer).
- **Removed by:**
  - any other 473 except action 3 (Sprint): hook at the top of `on_action` (and of `_item_action`, since an item use is an action: INFERRED);
  - combat on;
  - CT 104 for 614: bypass `status_removable` for 614 only, logged. Whether the original allows a right-click removal is OPEN; the ActionTransient text names only re-use and other actions;
  - zone change per `OF_QUEST_USE_ACTION_HIDE_ZONE`;
  - death.
- Each removal: `_player_status(force=True)`, log `HIDE off (<why>)`.
- **Auto/roam:** while 614 is held, `auto`/roam must not start a pull. The front ignores rules `cast-start`/`engage` intents for the player and logs them. Otherwise the first auto action drops the status (bridge_front roam control, plan.md a1 #5).

### 5.3 Part B: range scenes (state machine)

- **Hook** in `EventFlow.on_client` for 434, before `range_flow.on_client` (bridge_front.py:995) and the safety net:
  - an active quest q == handler;
  - its current step has `useAction.mode == status-range`;
  - arg ∈ ranges ∪ hintRanges of that step;
  - the record territory equals the current territory.
  - Otherwise do nothing; `range_flow` and the safety net answer as today.
- **Eavesdrop range, counter < threshold:**
  - `s = Session('Quest', q, player_u64, ev_type=10, arg=row)`;
  - record `hidden_at_start = self.hide is not None`;
  - `event_start(player, q, 10, 0, row)` + `event_play(player, q, scene, [], flags)`. Flags come from scene-flags.json, else 0 (no camera cutscene in scenes 6-9: INFERRED);
  - credit rule `status`: send `quest-op use-action {levelRow:row, hidden, source:'range-434'}` now.
- **Eavesdrop range, counter already ≥ threshold** (the client should not send it: `IsAcceptEvent` false): the safety-net start+finish, no op.
- **Return for that session** (710/486 family):
  - send `event_finish(q, 10, 1, row)` (arg echoed, MEASURED-live sample :65142);
  - credit rule `both`: send the op with `hidden = hidden_at_start and self.hide is not None` only if status == 0 and hidden;
  - rule `return`: send it if status == 0;
  - otherwise log `USEACTION range row r scene n returned status x: no credit`.
- **Hint range:** with HINT=1, the same session plays the hint scene and sends no op. With HINT=0, the safety net.
- **Zone change / travel / death with the session open:** `event_finish` first (live3 defect 3 recovery, live3.md:86-87), no credit.
- **Rules accepted:** UpdateQuest 718 updates the ToDo. The seq changes at the last range (65662) or at once (65682: 2→3).

## 6. Offline tests to write

Front: `work/original-client-run/test_use_action.py` (fake clock, fake link, no sockets).

1. Switch off: 473 action 120 at an ENpc target, 473 action 2245, and 434 rows 5107907/5411165 produce exactly today's bytes and rules messages (confirm path, ACS 700 on refusal, `range_flow`/safety net).
2. Part A happy path (65628 at seq 4, target `(instance of 1003001) | 1<<32`):
   - no `confirm`, no ACS 700;
   - after 1.5 s, Effect bytes for each EFFECT variant (`self`: +0x70 = player id; `npc`: low dword, upper 0; `none`: no packet);
   - quest-op `{op:'use-action', questId:65628, action:120, npc:1003001, source:'473'}`.
3. Part A non-matches fall through unchanged: wrong seq (3, 5), wrong NPC (1003057), wrong action (121), quest not active.
4. CT 105 during CASTING: ACS 15 only, no Effect, no op. A zone change during CASTING: no op.
5. Variant `953`: no op at cast end. A 953 `{target NPC, handler 65628, arg 120}` gives EventStart(type 18, arg 120) + EventFinish(65628, 18, 1, 120) + op source '953'. A second 953 or a late timer adds no second op. Variant `both`: exactly one op whichever comes first.
6. Hide:
   - out of combat: Effect with entry `0e 00 30 0000 00 6602` and a StatusEffectList holding (614, 0, 0.0);
   - in combat: ACS 700 and no status;
   - re-use toggles it off;
   - a 473 for action 3 keeps it; any other action removes it;
   - CT 104 614 removes it;
   - a zone change removes or keeps it per HIDE_ZONE;
   - a rules engage intent while hidden is ignored.
7. Part B 65682, hidden, 434 arg 5107907 at seq 2:
   - EventStart(type 10, arg 5107907) + EventPlay scene 9;
   - return 710 status 0 gives EventFinish arg 5107907 and an op with hidden True;
   - return status 0x38 gives no op.
   - Not hidden: scene 9 plays and no op (CREDIT=both). CREDIT=return: op with hidden False. CREDIT=status: op at the 434.
8. Hint row 5411165: HINT=1 plays scene 16 with no op; HINT=0 gives the safety-net bytes.
9. 65662: the three rows in two territories (128, 129) give three ops in any order. A row whose territory is not the current one is ignored. The hint rows 5403407/5404406/5404407 send no op.
10. With `OF_QUEST_RANGE=1` and the use-action switch both on, a claimed 434 sends no `range` op. `range_flow` still handles unrelated rows.
11. Session hygiene: a 434 while another session of q is open closes it first (`_server_start` rule, station_flow.py:391-394). A zone change with the range session open emits EventFinish.

Rules: new class `UseActionChecks` in the Server.Checks suite, temp save dir, ephemeral ports.

1. Catalog: the `useAction` blocks parse; bad counter names throw; definitions without the block are unchanged (hash of the parsed catalog for the existing playable.json).
2. target-npc: refusals `not-active`, `not-a-use-action-step`, `wrong-action`, `wrong-npc`; success moves 65628 4→5 with a receipt; a replay with the same operation id is idempotent; a second op gives `already-credited`.
3. status-range:
   - 65682 seq 2→3 on 5107907;
   - 65662 stays at seq 4 until UI8BL, UI8AL and UI8BH are all 1, then seq 5;
   - `unknown-range`, `hint-only`, `not-hidden` (and accepted under CREDIT=return), `already-credited`.
4. QuestHost with the switch off: `use-action` answers `unknown-op`, byte-identical. QuestRange refuses `owned-by-use-action` for the claimed rows when both are on.
5. Save round trip (temp dir): counters and seq survive a reload; `InitCounters` zeroes the range counters on step entry.

Fast tier after the build: `sh work/e14/run-suites.sh work/e28/w-use-action fast`. No spawn source changes, so tools/job_audit/check_enemy_names.py is not needed for this capability alone.

## 7. Live checklist lines (to append to work/e28/live-checklist.md)

- use-action A (65628 seq 4, CNJ): target 身受重傷的鬼哭隊隊員 and cast 療傷. Can it be targeted, does the cast bar finish, does the client send op 953 (log `USEACTION`/`IPC op=953`), does the ToDo tick and the journal move to seq 5? If no 953 appears, keep `OF_QUEST_USE_ACTION=473`. If the Effect looks wrong, try `OF_QUEST_USE_ACTION_EFFECT=npc` or `none`.
- use-action Hide (ROG ≥ Lv10): press 隱遁 out of combat. Does the status icon 隱遁 show, is the movement speed reduced, does Sprint keep it and any other action drop it, does it survive a zone change? Wrong zone behaviour: `OF_QUEST_USE_ACTION_HIDE_ZONE=keep`.
- use-action B (65682 seq 2, 134 拉撒格蘭關 near (181, 70, 332)):
  - Not hidden: does the client send 434 for row 5107907 at all, what does the scene 9 rejection branch return (status byte), and does the outer row 5411165 play hint scene 16?
  - Hidden: does scene 9 play the cargo dialogue and the quest go to seq 3?
  - Variants: credit `OF_QUEST_USE_ACTION_CREDIT=return|status`, hint off `OF_QUEST_USE_ACTION_HINT=0`.
- use-action B (65662 seq 4, 128/129, once a definition exists): the three eavesdrops in any order. Does each ToDo line tick separately (UI8BL/UI8AL/UI8BH), and does seq 5 come only after the third?

## 8. OPEN items

- Whether the client sends 473 for an ENpc target in the instance|1<<32 form, and whether it then sends 953 (type 18). What arg 953 carries.
- Whether the client sends 434 for an unqualified range, and the EventReturn status after `CancelEventScene`.
- The correct Effect main target for a client-placed NPC. The cast-end animation lock if no Effect is sent.
- Whether Hide survives zoning and whether CT 104 may remove it. Whether the rules' Status 614 has a speed effect that the client applies by itself.
- The EventNotice packet (opcode slots 375-379 unknown). Not needed for the ToDo display, per live3.
- MP cost of the Part A Cure (not spent here: adaptation).
- 65628 listener rows of 1003001 carry questUInt8A 1 and 18 (work/e27/lanes/class-CNJ/FINAL/class-CNJ.patch blockers). The 18 is undecoded.

## 9. Quests this unblocks (and what else each still needs)

use-action is never the sole closed token. After this capability lands:

| Quest | Definition source lane | Still closed after use-action |
| --- | --- | --- |
| 65628 水之試煉 (CNJ Lv15, prereq 65627/65683) | class-CNJ FINAL (`data/original-client/quests/e27-class-CNJ/65628.json`); also held by gap-data-1, gap-data-3 and gap-order-1 (register from one lane) | eobj-interact + **event-item** use of 2000121 無濁的清水 on EObj 2000889 at seq 1 (out of scope here: a separate item-on-object carrier); event-enemies (Level 3799227, BNpcName 136 污濁的水元精, binding INFERRED); quest-battle 16 (territory 234); scene mapping for seqs 2-6 (§3 adds seq 4/5) |
| 65682 消逝之星 (ROG Lv20, prereq 65681) | gap-data-5 FINAL (`e27-gap-data-5/65682.json`, scene map `e27-gap-data-5/scenes/65682.json`); gap-cap-4 cedes it (INTEGRATION-MANIFEST.md:92) | scene-map correction (§1.3: scenes 9 and 16); eobj-interact (EOBJECT1-4); event-enemies seq 4 (ENEMY0 5110355 / ENEMY1 5110356); quest-battle 93 (seq 7 賈可 scene 48, INFERRED); order-dp steps 1, 3, 5 |
| 65662 中飽私腹 (ROG Lv10, prereq 65680) | **none**: only data/original-client/quests/definitions-e25d.json (WAVE3-SUMMARY.md:59 "only mentioned"); scene map data/original-client/quests/scenes/65662.json is order-dp and contradicted for seq 5-7 | a definition file with the corrected scene table; quest-battle 90 (seq 6 維・凱碧 scene 13, IsAcceptDirectorResult at seq 6); upstream 65680 not playable |

Fully opened by use-action alone: 0. Part B Hide also lets every ROG/NIN use 隱遁 normally, which is refused today as `no-rule-ability`.
