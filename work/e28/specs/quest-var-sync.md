# E28 spec: quest-var-sync (per-target quest variables, event-item seeds, re-talk scene)

Read-only spec, 2026-12-13. Nothing was built, run or played for this file. Marks: **MEASURED** (file:line; `-live` = owner session),
**MEASURED-static** (local data/code read, no client), **REFERENCE** (reference folder / emulator source, clue only), **INFERRED**, **OPEN**.
Front log lines `B F<n>` = `work/original-client-run/logs/play-1797112684-front.log` line n (live session 3, session B).

Capability token `quest-var-sync` (work/e28/capabilities.json order 1). No Codex alternative exists: `work/codex/takeover2/` has no
`quest-var-sync` (or equivalent) folder (checked 2026-12-13); no e27 lane owns this token. So there is no proposal to compare.

## 0. Result in one paragraph

The client decides quest markers and whether a click becomes an event from the quest script hooks `IsAnnounce` / `IsAcceptEvent`, which read
the six variable bytes we send in UpdateQuest 718. For per-target steps the script gives **each target its own nibble** (66207: guard
1004599 = UI8AL, 1004600 = UI8BH, 1004601 = UI8BL; the ToDo counter is UI8AH). We only write the ToDo counter, so the per-target markers
never clear. Fix: a generated per-quest table (`quest-vars.json`) taken from the local Lua hooks; on each distinct credit the rules set the
target's nibble (capped at the Lua threshold), the front plays the script's "already done" scene on a re-talk instead of a silent finish,
and the same table supplies event-item nibble seeds for hand-over steps that trade-multi.json does not cover. 69393 is **not** a per-target
quest (all three NPCs gate on the shared `3 <= UI8AL`), so its markers staying during seq 1 is what the script prescribes; its unreported
伊達 hand-in has a different, still OPEN cause (section 2.5; evidence points at the emote event answer, not at vars).

## 1. Sources read

- work/e28/live3.md (all), work/e28/capabilities.json, work/e28/plan.md:18.
- Front: work/original-client-run/event_packets.py:238-273 (718 layout), event_flow.py:73 (UI8_VARS), :156-175 (quest_vars, entry_from_msg),
  :251-283 (QuestMirror), :942-970 (_apply_quest_msg), :997-1012 (_route_Quest, trade-multi pre_route hook), trade_multi.py:153-181,
  station_flow.py:481-520 (route_quest_eobj), :614 (emote_target), intro_tour.py:31-81 (existing per-quest var model), zone_c.py:206/385 (logging).
- Rules: src/Reimagined.Runs/ClientQuests.cs:93 (CounterNames), :291-302 (VarBytes), :341 (View), :378 (Interact), :406-421 (Credit),
  :423-429 (Advance), :433 (Emote), :473-481 (Accept), :483-489 (InitCounters), :497 (IsK1Step), :520 (EventEnemyKilled), :535 (Talk),
  :553 (HandOver), :594 (CompleteBlock); QuestTradeMulti.cs:108-134; IntroTour.cs; src/Reimagined.OriginalFront/QuestHost.cs:50 (Entry), :183-196.
- Docs: docs/original-client-event-packets.md:154 (766), :236-256 (718 / 398 / entry table), docs/original-client-play.md:4510 (66105 live), :4544-4549 (WP-A).
- Data: data/story/scenes/<id>.json (Lua static decode: defines, scenes, hooks), data/original-client/quests/scenes/<id>.json (scene map:
  interactions, unusedScenes, eventItemVars), playable.json, definitions-e25d.json, trade-multi.json, intro-tour.json,
  work/e27/lanes/arr-quest-status-v2.json (521-quest status).
- Reference (clue only, nothing executed): `D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quest_dispatch/source/sapphire/src/`
  common/Common.h:716-790 (QuestData union), world/Quest/Quest.cpp:20-53, 312-318 (BitFlag getters/setters),
  scripts/quest/subquest/thanalan_central/SubWil025.cpp (= 66207). The reference has **no** script for 69393 (XxaUsa103_03857);
  blackshroud_east/GaiUsa103.cpp is quest 66253 (8 actors) and is not used as evidence here.

## 2. Evidence

### 2.1 UpdateQuest 718 and the variable bytes

| Fact | Mark |
|---|---|
| 718 = 24 B: +0 u8 slot (<30), +4 16-byte QuestWork entry; entry +0 quest u16 (row-0x10000), +2 seq, +3 flags, +4 AcceptClassJob, +6/+8 marker ids, +0xa..+0xf six variable bytes A..F | MEASURED docs/original-client-event-packets.md:238,244-252; event_packets.py:247-273 |
| Nibble names: index i of UI8AL,UI8AH,UI8BL,UI8BH,...,UI8FH = byte i/2, low nibble first | REFERENCE Common.h:760-777 (struct b); used by ClientQuests.cs:93/:291 and event_flow.py:156 |
| AL = byte A low, BH = byte B high, on the client | **MEASURED-live**: 66069 F2559 entry bytes `... 01 20` (A=0x01, B=0x20) → owner photo at F2568: 星點栗鼠 (counter UI8AL, playable.json) 1/3, 大黃蜂 (UI8BH) 2/3. 69393 F86723 A=0x01 → owner "1/3" (live3.md:111) |
| AH = byte A high | MEASURED-live (weaker): 66207 F38347 A=0x10 after guard 1, 66003 F23225 A=0x10, F23557 A=0x20; owner saw the ToDo count rise (live3.md:51,111) |
| CH = byte C high (event-item count) | MEASURED-live display only: after 66207 accept the owner saw 黃昏捲餅 x3 (live3.md:66) and all three trades took 1 item; the rules seed UI8CH=3 (trade-multi.json seeds; QuestTradeMulti.cs:125-130). The byte itself was not logged (next row) |
| The front log shows only the first 16 payload bytes of every sent packet: `b[:0x28 + 0x30]` (zone_c.py:206) = slot + entry +0..+0xb, i.e. var bytes A and B only. live3's "the planned UI8CH 3 is not in the packet" (live3.md:66) and "all vars 0 at seq 255" (live3.md:73,115) are **log truncation artefacts**, not defects: bytes C..F were never visible | MEASURED zone_c.py:206; B F37193 hex ends at byte B |
| BitFlag8 = byte F, `GetQuestBitFlag8(q, n)` tests bit `1 << (8-n)` (n=1 → 0x80) | REFERENCE Common.h:745-756 (struct a: BitFlag48..BitFlag8 alias bytes A..F), Quest.cpp:20-23, 312-318. TC position OPEN. TC Lua calls it with n=1..8 (MEASURED-static: 3,294 calls in data/story/scenes, indices 1-8) |
| No `IsAnnounce`/`IsAcceptEvent` target rule of the 521 2.0 quests uses BitFlag; BitFlag8 appears only in `IsTodoChecked` (19 rows), `GetGimmickState` (21), `IsAcceptDirectorResult` (39) | MEASURED-static (scan of data/story/scenes for the 521 ids) |

### 2.2 The per-target rule in the scripts (MEASURED-static)

66207 SubWil025_00671 (data/story/scenes/66207.json hooks):

- `IsAnnounce` seq 1: ACTOR1 1004599 false when `1 <= UI8AL`, else true; ACTOR2 1004600 false when `1 <= UI8BH`; ACTOR3 1004601 false when `1 <= UI8BL`.
  Seq 255: ACTOR0 帕帕夏恩 true, guards false.
- `IsAcceptEvent` seq 1: all three guards **true regardless of vars**; seq 255: ACTOR0 and all guards true.
- `GetTodoArgs` index 0 → (UI8AH, 3); index 1 → (UI8AL, 0). `GetEventItems` seq 0 UI8BH, seq 1 UI8CH, seq 255 UI8CL (item 2000463).
- Scenes by speaker key (data/story/scenes/66207.json `speakerKey`): GINCHUA 1,2,3,11; GINCHUB 4,5,6,12; GINCHUC 7,8,9,13. Trade scenes 1/4/7,
  thanks 2/5/8, scenes 3/6/9 are single-line talks listed in `unusedScenes` (data/original-client/quests/scenes/66207.json), 11/12/13 are the
  seq-255 lines already in the scene map.
- REFERENCE agreement (SubWil025.cpp onTalk / Scene00002Return / Scene00005Return / Scene00008Return / checkQuestCompletion): ACTOR1 at seq 1
  plays 1 when `UI8AL == 0`, else 3; ACTOR2 4 / 6 on UI8BH; ACTOR3 7 / 9 on UI8BL; the thanks return sets the actor's nibble to 1, then
  `UI8AH += 1`, `UI8CH -= 1`, seq 255 when all three nibbles are set; accept sets `UI8CH = 3`. Sapphire also sets BitFlag8 bits 1/2/3,
  which the TC 66207 script never reads.

Conclusion (INFERRED, strong): our 718 after guard 1004600 carried A=0x10 (AH=1) but B=0x00, so `IsAnnounce` kept the marker (live3.md:68,73).
The only earlier live sample that sent per-target nibbles is the intro tour (66105, guild UI8AL / merchant UI8BH, intro_tour.py, live2
docs/original-client-play.md:4510); no observation of those NPC markers after credit is recorded (searched docs/original-client-play.md and
work/e26/live), so the marker effect itself stays unmeasured.
Because `IsAcceptEvent` stays true, the client keeps sending Talk 766 on a credited guard (B F38591, F38641, F38675, MEASURED-live) and the
script expects the server to play 3/6/9 ("already given"), not to finish silently.

66003 SubSea055_00467: seq 2 `IsAcceptEvent` **and** `IsAnnounce` EOBJECT0 2001237 false when `1 <= UI8AL`, EOBJECT1 2001238 on UI8BH,
EOBJECT2 2001239 on UI8BL (ToDo counter UI8AH). With the flags sent, the client should stop glowing the object and should stop sending the
Talk (INFERRED). live3 observed exactly the unflagged behaviour: the repeat click on 2001238 sent 766 again and replayed scene 3 (B F23605-F23636).

66069 ClsPgl020_00533: seq 2 ENEMY0/1/2 gate on `3 <= UI8AL / UI8BH / UI8BL` = the kill counters we already send (no change needed; MEASURED-live counters).

69393 XxaUsa103_03857: seq 1 ACTOR1 1000563, ACTOR2 1000576, ACTOR3 1000587 are all false when `3 <= UI8AL`, true otherwise, in both hooks
(**shared** counter). So with correct vars every NPC keeps its marker until the third dance; the live3 "markers stay" for 69393 (live3.md:111,114)
is the scripted behaviour during seq 1 (INFERRED from the Lua) and this capability does not change it. Seq 255 has no rows (all false).

### 2.3 Reset at sequence change

Keep the current rule (InitCounters on Advance, ClientQuests.cs:423-429/483-489: all nibbles cleared, then the new sequence's counters and
seeds written). Evidence: 66003 uses UI8BH as EOBJECT1's flag at seq 2 and as the 潮濕的黑土 count (3) at seq 255 (scene map eventItemVars);
the live seq-255 trade confirmed qty 3 (B F34477 params [1, 2000347, 3], MEASURED-live) after the clear. 66207 moves its item nibble UI8CH →
UI8CL between seq 1 and 255. Keeping vars across a sequence would corrupt these (MEASURED-static conflict). Sapphire keeps them (REFERENCE,
SubWil025 setSeq without clear) — offered only as a variant (OF_QUEST_VARS_ADVANCE=keep).

### 2.4 Event-item nibbles

`GetEventItems` returns (EventItem, nibble) per sequence (scene-map `eventItemVars`, client-lua-static); NpcTrade is called with
`NPC_TRADE_INVENTORY_MODE_EVENT, ..., ITEM0, <count>` (66207 scenes 1/4/7 count 1, data/story/scenes/66207.json trade steps) and
`GetNpcTradeItemInfo` gives `{ITEM0, count, ...}` (e.g. 66079 seq 255 count 1). MEASURED-live with a seeded nibble: 66105 (intro tour UI8CH,
docs/original-client-play.md:4510 trade [1]), 66003 (UI8BH 3), 66207 (UI8CH 3). No live result of an **unseeded** hand-over is recorded
(searched docs/original-client-play.md for 65839 / 65864 / 66155: only plans, e.g. :1736, and engineering checks, :4548): whether the client
then opens an empty trade window or refuses is OPEN; that it cannot hand over an item it shows as 0 is INFERRED. Today only trade-multi.json
(4 quests) and intro-tour.json (7 quests) seed item nibbles.

Items collected during a step have their own nibble while collecting: 66003 `GetEventItems` seq 2 → UI8CH, seq 255 → UI8BH (MEASURED-static).
Nothing increments UI8CH on an object credit today; live3 says the item "is obtained at once" (live3.md:51) but whether the key-item list showed
1/2/3 soils was not recorded (OPEN). Rule 5b (section 4) adds the increment.

### 2.5 69393 report at 伊達 not offered (OPEN, not a var cause)

- MEASURED-live: from the first emote event (B F86711, client op 994 handler 0x10f11, answered by our EventStart+EventFinish in the same
  millisecond, F86712-F86716, "started and finished at once") to the end of session B (F89780) the client sent **no** op 766, 994, 486, 710
  or 702 for any handler (counted over F86718-F89780: 0). Before it, Talk 766 to 0x10f11 worked (F86256 accept, F86530-F86589 four talks).
  Only CT 3 selects (F86753, F87506, F87995, F89138), CT 500 emotes, CT 830 and op 492 pairs followed. The only confirmed talk attempt
  after the first emote is the click on 伊達 (F89138, live3.md:111); the other CT 3 lines may be emote targeting, so "no request at all" is
  measured for one deliberate click only. The duty-finder message later in the session is also client-local (live3.md:119).
- Rejected var hypothesis (MEASURED-static + live): 69393 has no `IsAcceptEvent` seq-255 row, but neither do 66069, 66003 and 69389, whose
  reports worked live (live3.md:32,60,97); 66207 reported with bytes A/B zero at seq 255 (F46450, F49678-F50129).
- Leading candidate (INFERRED): the instant start+finish answer to the client-initiated emote event left the client's event state blocked
  (no event request afterwards, while movement and emotes still worked). This belongs to the `emote` capability (serve op 994 with
  the actor's reaction scene and finish after the client's return). Note for that capability: the 69393 scene map binds the wrong scenes
  (ACTOR1 阿密希亞 = speaker AMEEXIA scenes 2,3,4, but data/original-client/quests/scenes/69393.json binds it to 5,6 = KNOLEXIA).
- Second candidate (INFERRED): the character was still in the looping /dance (op 492 pairs `04000000 70020000` / `00000000 ...`, OPEN meaning).
- quest-var-sync does not block or fix 69393; it only must not regress it. Live check line L5 below.

## 3. Packets

Client → server (unchanged inputs, all MEASURED-live; layouts from live3.md and docs/original-client-event-packets.md):

| Op | Use here | Layout |
|---|---|---|
| 766 Talk (16 B) | click on an NPC / object of the quest | u32 instance/actor id, u32 type (1), u32 handler (0x10000 + quest row), u32 0 (stele 66079 had a non-zero last u32, B F54707) |
| 702 (40 B) | NpcTrade confirm | u32 handler, u16 scene, u8 status, u8 param count (6), u32 params[6] = [1, item id, qty, 0, 0, 0], then 8 more bytes (F40463 ends `03000000 00000000 0080bf`, meaning OPEN, truncated) (B F38343, F40463) |
| 710 (16 B) | scene return / trade cancel | u32 handler, u16 scene, u8 status, u8 param count (2), u32 params[2] (B F34124: [0, 0]) |
| 486 (24 B) | scene return with params (reward choice etc.) | u32 handler, u16 scene, u8 status, u8 param count (3 or 4), u32 params[] (B F12331, F37190) |
| 119 CT 500 | emote at target | u32 0x1f4, u32 emote, ..., u64 target at +0x18 (B F86705) |
| 994 (16 B) | client-started emote event | u64 target, u32 handler, u32 emote (B F86709) |

Server → client:

| Packet | Change |
|---|---|
| 718 UpdateQuest | Same 24-byte layout. Bytes +0xe..+0x13 (entry +0xa..+0xf) now carry the per-target nibbles in addition to ToDo counters and item seeds. One 718 per accepted credit (as today), before any follow-up scene |
| 398 QuestActiveList (login / zone-in) | Same entries: the rules snapshot (QuestSnapshot.Active → QuestHost.cs:52-55 → event_flow.py:294) already carries `vars`; the flags must survive save/load (they live in QuestProgress.Counters, which is persisted) |
| 820 tracker, 419 complete flag | unchanged |
| Re-talk | existing EventStart 721 (already sent by `_start`) + EventPlay 502 of the repeat scene (flags as the scene-flag table gives, default 0) + EventFinish 177 after the client's 710/486 return. No rules op, no 718 |

Logging (engineering, needed for the next live check): after each sent 718 the front logs one line
`QUESTVARS slot <s> quest <q> seq <n> vars <12 hex chars A..F> named {UI8AL:1,...} flags-from-table [<define>=<var>...]` so all six bytes are
visible despite zone_c.py:206.

## 4. Data: `data/original-client/quests/quest-vars.json` (new, generated)

Generator `work/e28/tools/build_quest_vars.py` (or `tools/story/build_quest_vars.py`; `--check` mode), input = data/story/scenes/<id>.json
(hooks, defines, scenes), data/original-client/quests/scenes/<id>.json (interactions, unusedScenes, eventItemVars), the quest definition
(playable.json / definitions-e25d.json / lane definition), trade-multi.json, intro-tour.json. Each input recorded with sha256.

```
{ "schema": "quest-vars/1", "generatedBy": "...", "inputs": {...sha256},
  "quests": [ { "questId": 66207, "nativeId": "SubWil025_00671", "source": "data/story/scenes/66207.json",
      "seqs": [ { "seq": 1, "kind": "per-target",
          "todo": [ {"index": 0, "var": "UI8AH", "max": 3} ],
          "targets": [ {"define": "ACTOR1", "kind": "enpc", "id": 1004599, "var": "UI8AL", "threshold": 1,
                        "announceOffWhenSet": true, "acceptWhenSet": true, "repeatScene": 3, "repeatBasis": "speaker GINCHUA, unusedScenes"},
                       ... ],
          "items": [ {"eventItemId": 2000463, "var": "UI8CH", "seed": 3, "seedBasis": "sum of NpcTrade counts of seq 1 (1+1+1)"} ] },
        { "seq": 255, "kind": "none", "items": [ {"eventItemId": 2000463, "var": "UI8CL", "seed": 0, "seedBasis": "no trade at seq 255"} ] } ],
      "status": "ok" } ],
  "refused": [ {"questId": ..., "seq": ..., "reason": "flag var UI8AH equals the qty>1 ToDo counter" } ] }
```

Extraction rules (all from the Lua static decode; label of every field = client-lua-static unless noted):

1. Parse `IsAnnounce` and `IsAcceptEvent` step conditions. Remove negated groups `not (... == SEQ_x)` and `not (pN == X)` first, then read
   `GetQuestSequence(...) == SEQ_x` (SEQ_FINISH = 255), the positive target `p3 == <define>` / `p4 == <define>` (ACTOR*, EOBJECT*, EVENTRANGE*;
   ENEMY* are kill counters and are skipped), and the gate `<T> <= p1:GetQuestUI8<XY>(...)`. Result `[false]` under a gate = "off when set".
2. Per (quest, seq): kind = `per-target` when two or more targets each have a different gate nibble; `shared` when all targets gate on the same
   nibble (that nibble is the ToDo counter: nothing new is written); `single` when one target; `mixed` when some share a nibble
   (65711: EOBJECT1 and EOBJECT2 both `2 <= UI8BH`). Target ids from the defines (ENpcBase / EObj base / Level row for EVENTRANGE).
3. Collision check (refuse the seq, record the gap, quest keeps today's behaviour): a target gate nibble that equals the seq's ToDo counter with
   qty > 1 while the kind is per-target; a gate nibble equal to an event-item nibble of the same seq; a gate in byte F while a BitFlag8 bit of
   the same seq is written; a target not present in the quest definition's step targets.
4. Repeat scene (INFERRED rule, REFERENCE-checked on 66207): the lowest scene in `unusedScenes` whose speakers equal the target's own scenes in
   that seq (Lua `speakerKey`, not the order-dp scene map), numbered after the target's last mapped scene and before the next target's first
   scene, and whose steps contain only turn/wait/animation/talk (no trade, reward, offer, accepted, battle). No such scene → `repeatScene: null`.
5. Item seeds (INFERRED, each with `seedBasis`): for seq N and item I with nibble V: (a) sum of the NpcTrade counts of I in the trade scenes
   bound to seq N; else (b) the carried count from seq N-1 when seq N-1 collected I (eobj/kill ToDo qty, like 66003 3); else (c) 1 when the
   Quest sheet lists I in the quest's itemsUsed and seq N has a use-item/hand-over step; else omit (OPEN, quest not seeded). trade-multi.json and
   intro-tour.json rows win; the generator only copies them (identical values or refusal).
   5b. Collected items (INFERRED): when seq N is an interact-eobj / kill step and the same seq has an item nibble (66003 seq 2 UI8CH), the
   item nibble rises by 1 on each accepted credit (written as `"perCredit": 1`), capped at 15; the carry of rule (b) is that final value.
7. ToDo maxima: `todo.max` is read from `GetTodoArgs` (index → (nibble, max)). Where the sheet ToDo qty is 0 but the Lua max is > 0
   (66313 / 66474: UI8AH max 4; 66297: 3), the Lua max is the step's need (the sheet export is lossy, docs/original-client-quests.md:40).
8. Completion of a per-target or mixed seq (rule for the rules host, section 5): the seq is done when **every** table target gate is
   satisfied (and every Lua ToDo with max > 0 is full), not when `min(Qty, targets)` distinct credits arrived. MEASURED-static reason: in 66245,
   66433, 66711 each NPC has its own qty-0 ToDo (sheet), and in 66313/66474/66297 the sheet qty is 0, so today's Credit (ClientQuests.cs:406,
   `need > 1` false) advances on the **first** NPC (early completion, NPCs skipped). This overlaps the `qty0-multi-talk` token
   (capabilities.json order 18: 66284, 66711, 66313, 66474 are per-target and are covered here; 66379, 66496, 66499, 66155 are shared-counter
   steps and need only rule 7's max, which the same table provides).
6. BitFlag8 (phase 2, separate list `bitflags`): IsTodoChecked rows `GetQuestBitFlag8(q, n)` mapped to their ToDo index. Written only under
   OF_QUEST_VARS_BITFLAG=1 (default off, position OPEN).

## 5. Rules host

New file `src/Reimagined.Runs/QuestVars.cs`:

- `QuestVarTable` (Load/Discover exactly like TradeTable, QuestTradeMulti.cs:42-100; missing file = empty table; unknown nibble name → issue).
- `QuestDef.Vars` (attached in QuestCatalog.LoadCore next to `Trade`).
- `QuestVars.On` = env `OF_QUEST_VARS` == "1", read on every call.
- `MarkTarget(QuestDef q, QuestProgress p, int seq, long targetId)`: if On and the seq row has the target: `p.Counters[var] = min(threshold, cur+1)`
  (threshold 1 → 1; 65711 two objects on UI8BH≥2 → 1 then 2).
- `Seed(QuestDef q, QuestProgress p)`: after InitCounters, write the seq's item seeds not already written by TradeMulti.Seed; also write
  the Lua ToDo counters of rule 7 from 0 (InitCounters writes only qty>1 sheet counters, ClientQuests.cs:483-489).
- `StepDone(QuestDef q, QuestProgress p)` (rule 8): true when every gate of the current seq row is satisfied and every Lua ToDo is full.
  In Credit / HandOverMulti, when On (and OF_QUEST_VARS_COMPLETE is not `first`) and the seq has a table row of kind per-target or mixed, `StepDone` replaces the `count < need` test
  (the ToDo counter is still incremented as today). A quest whose table row was refused keeps today's rule.
- `PerCredit`: rule 5b item increment, applied in Credit.
- Skip a quest that IntroTour serves while OF_QUEST_INTRO=1 (66104/66105/66106/65621/65659/65660/65644: same nibbles, intro owns them).

Hook points (ClientQuests.cs):

| Where | Change |
|---|---|
| Credit :406-421 | after `p.Credited.Add(key)` succeeds (and on the single-objective path before Advance): `QuestVars.MarkTarget(q, p, p.Seq, TargetIdOf(key))` (EObj key `(base<<32)|instance` → base) |
| QuestTradeMulti.HandOverMulti :108-122 | after `p.Credited.Add(npc)`: MarkTarget |
| EventEnemyKilled :520 | none (ENEMY targets are counters) |
| Interact :378, Emote :433, Talk :535 | through Credit (no extra code) |
| Advance :423, Accept :473 | after InitCounters / TradeMulti.Seed: `QuestVars.Seed(q, p)` |
| VarBytes :291 | unchanged for nibbles; with OF_QUEST_VARS_BITFLAG=1 add names `BF8.1`..`BF8.8` → byte F, bit per OF_QUEST_VARS_BITORDER; throw when byte F also holds UI8FL/UI8FH |

Protocol: no new message type and no new field is required. `entry.vars` (int[6], QuestHost.cs:50) already carries the bytes;
`entry.counters` names them. `tradeDone` stays as is (trade-multi). Optional: the host prints `quests: vars <q> seq <n> <named>` after
MarkTarget for the rules log. CompleteBlock and the already-credited refusals are unchanged (the rules remain the authority).

## 6. Front

- `event_flow.py` loads quest-vars.json once (same path discovery as trade-multi) and exposes `target_done(qid, seq, target_id)` =
  nibble of `QuestMirror.active[qid]['vars']` ≥ threshold. Using the mirror vars (not a separate credited list) survives zone rebuilds and
  logins, unlike `trade_done` (docs/original-client-play.md:4547).
- `_route_Quest` (:997-1012), before the trade-multi pre_route: when On, the quest is active, the clicked base is a table target of the
  current seq and `target_done` is true: play `repeatScene` if not null (SceneRun, one scene, no rules op) and finish on the return; null →
  finish at once (today's behaviour). This replaces trade_multi.pre_route for quests in the table (pre_route remains for OF_QUEST_VARS=0).
- `station_flow.route_quest_eobj` (:481): same guard for an EObj target, so a credited object no longer replays its credit scene
  (live3.md:49,54 (2)).
- Shared-counter seqs (69393 and the 37 listed at the end) have no per-target nibble, so `target_done` cannot tell a credited target.
  They keep today's behaviour (the rules refuse `already-credited`; the front plays whatever the scene map plays and sends no credit).
  A `credited` list in `entry`/`quest-state` (generalising `tradeDone`) would be needed for a repeat scene there; not part of this capability.
- `_apply_quest_msg` (:942): the QUESTVARS log line of section 3.
- `event_packets.py`: no change (layout fixed). `quest_vars()` keeps raising on unknown names.

## 7. State machine (per quest q, sequence S, target T of S)

```
         accept / Advance(S)                       credit(T) ok (rules)
 ──► [S entered: nibbles cleared,  ──────────►  [T credited: Counters[var(T)] = min(thr, +1),
      ToDo counters 0, item seeds]               ToDo counter +1 (if distinct nibble), item nibble −perTrade]
             │                                         │ 718 sent; client IsAnnounce(T) → false (marker off, INFERRED)
             │ click T, not done                       │
             └─► credit scene(s) → rules op            ├─ click T again, IsAcceptEvent(T) true (66207) → front plays repeatScene → EventFinish (no op)
                                                        ├─ click T again, IsAcceptEvent(T) false (66003 EObjs) → client sends nothing (INFERRED)
                                                        └─ all targets credited / ToDo full → Advance(S+1 or 255) → nibbles cleared, seeds
 refusals (already-credited, wrong-npc, no-item, ...) change nothing and send no 718 (as today)
 save/load, zone change: vars persist in QuestProgress.Counters → 398 at login carries them
```

## 8. Switches and variants (each selectable by one line; Play-Trial.cmd sets the defaults marked trial, Play-Original.cmd unchanged)

| Switch | Values | Trial default | Meaning / evidence |
|---|---|---|---|
| OF_QUEST_VARS | 0 / 1 | **1** (INFERRED) | 1 = per-target nibbles + table item seeds + repeat scenes; 0 = exactly today's bytes and silent re-talk |
| OF_QUEST_VARS_COMPLETE | all / first | all | rule 8: a per-target seq advances after every gate (all) or on the first credit as today (first) |
| OF_QUEST_VARS_RETALK | scene / silent | scene | silent = finish at once on a credited target (today) |
| OF_QUEST_VARS_ADVANCE | clear / keep | clear | keep = Sapphire-style (REFERENCE); refuses quests whose nibbles change meaning across sequences (66003, 66207) |
| OF_QUEST_VARS_SEED | table / off | table | off = only trade-multi/intro seeds (today) |
| OF_QUEST_VARS_BITFLAG | 0 / 1 | 0 | phase 2: IsTodoChecked BitFlag8 bits (position OPEN) |
| OF_QUEST_VARS_BITORDER | msb / lsb | msb | n=1 → 0x80 (REFERENCE Quest.cpp:22) vs 0x01 |

None of these values is MEASURED-live, so none may be set without the INFERRED label; Play-Trial gets `set OF_QUEST_VARS=1` and
`set OF_QUEST_VARS_RETALK=scene` with a comment naming this spec.

## 9. Offline tests

Rules (`tests/Reimagined.QuestVars.Checks`, registered in work/e14/run-suites.sh fast tier):

1. Table load: 66207 seq 1 = {1004599 UI8AL, 1004600 UI8BH, 1004601 UI8BL}, todo UI8AH 3, item UI8CH 3; 66003 seq 2 = {2001237 AL, 2001238 BH,
   2001239 BL}; 69393 seq 1 kind shared (no target var); 65711 mixed (UI8BH threshold 2).
2. 66207 all 6 orders with OF_QUEST_VARS=1: the 24-byte 718 after each guard, all bytes asserted (not just A/B), e.g. after 1004600 first:
   byte A 0x10, byte B 0x10 (BH=1), byte C 0x20 (CH=2); final seq 255 entry with UI8CL 0 and every other nibble 0.
3. Same flows with OF_QUEST_VARS=0: entries byte-identical to today's (golden from current code).
4. 66003 three objects in 6 orders; repeat on a credited object refused `already-credited`, no 718.
5. Advance clears flags; seq-255 seed of 66003 UI8BH = 3 is unchanged; save → JSON → load keeps Counters (flags included) and the 398 entry.
6. Intro quests with OF_QUEST_INTRO=1: bytes identical to IntroTour (no double write).
7. Collision refusals: a synthetic row whose flag equals the qty>1 counter is refused at load and the quest behaves as with the switch off.
8. ADVANCE=keep variant: 66003 and 66207 refused with a reason; a quest without nibble reuse keeps its flags.
9. Kill counters (66069) unchanged with the switch on.
10. Rule 8 completion: 66245 / 66433 / 66711 (one qty-0 ToDo per NPC) and 66313 / 66474 / 66297 (sheet qty 0, Lua max 4/4/3) advance only
    after the last distinct NPC with OF_QUEST_VARS=1, and still advance on the first NPC with OF_QUEST_VARS=0 (today's rule, golden bytes).
11. Rule 5b: 66003 seq 2 UI8CH = 1, 2, 3 after each object; seq 255 UI8BH = 3 after the advance.

Front (`work/original-client-run/test_quest_vars.py`, plus reruns of test_trade_multi, test_event_flow, test_station_flow, test_intro_tour,
test_scene_flow):

1. 66207 re-talk on a credited guard → EventPlay of scene 3/6/9 (by guard), then EventFinish after the 710 return; no rules op; RETALK=silent →
   one EventFinish only (today's packets byte-identical).
2. Credited 66003 object click → no credit scene replay; repeat scene null → EventFinish.
3. `target_done` after a simulated zone rebuild (mirror from 398) still true.
4. QUESTVARS log line shows 12 hex chars equal to the entry bytes.
5. Generator `--check`: rerun reproduces quest-vars.json byte-for-byte; every target id resolves to a placed NPC/EObj in the quest definition.

Rules host rebuilt with `sh work/original-front-build.sh`; fast tier `sh work/e14/run-suites.sh work/e28/w-<stage> fast`.

## 10. Live-checklist lines (proposed text for work/e28/live-checklist.md)

- L1 quest-var-sync 66207: after each guard's hand-over the marker over **that** guard disappears, the others stay. Alternative: `OF_QUEST_VARS=0` (today: all stay). INFERRED.
- L2 quest-var-sync 66207: clicking a guard who already got his 黃昏捲餅 plays one line (3/6/9: "帕帕夏恩閣下，請看！…" / "中薩納蘭，沒有異常！" / "唔，話雖如此……天氣還是好熱！") and ends normally. Alternative: `OF_QUEST_VARS_RETALK=silent`. INFERRED.
- L3 quest-var-sync 66003: a collected 潮濕的黑土 stops glowing / no longer reacts to a click. Alternative: `OF_QUEST_VARS=0`. INFERRED.
- L4 quest-var-sync item seeds: on a hand-over quest outside trade-multi (e.g. 65864 or 66164 at seq 255) the trade window shows the item with the right count. Alternative: `OF_QUEST_VARS_SEED=off`. INFERRED.
- L5 69393 (regression watch only): markers stay over the three sylphs until the third dance (scripted); after the third dance check whether 伊達 accepts a Talk. If not, first move/stop dancing and retry; record whether any op 766/994 is logged at all after the first emote (see section 2.5). Not switched by this capability.
- L7 quest-var-sync rule 8 (e.g. 66245 另類的招呼 or 66433 四大名門): the step needs all three NPCs, the journal ticks each one, and the sequence moves only after the last. Alternative: `OF_QUEST_VARS_COMPLETE=first` (today: first NPC ends the step). INFERRED.
- L6 logging: the QUESTVARS line for every 718 matches what the journal shows (counts, item counts).

## 11. OPEN

- Which hook the TC client uses for the marker (IsAnnounce, INFERRED from the name and from 66207/66003 behaviour) and whether
  `IsAcceptEvent` false suppresses the Talk (INFERRED). Measured by L1-L3.
- Byte C..F positions on the client beyond the CH display evidence; BitFlag8 byte and bit order (REFERENCE only).
- Item seed counts outside trade-multi/intro (rule 5, INFERRED); unseeded trade behaviour.
- 69393 伊達 report (section 2.5): emote-capability question.
- Repeat scenes chosen by rule 4 for quests other than 66207 are INFERRED; quests where rule 4 finds nothing keep the silent finish.
- Quests in the list below whose definition lane is not yet integrated (`definitionLane` not playable.json) get the behaviour only after their
  lane lands; the table is generated for all 521 ids so it does not need regenerating per lane (inputs hashed).

## 12. 2.0 quests affected (from the 521 of work/e27/lanes/arr-quest-status-v2.json)

How the numbers were made (scratch scripts, not kept): every quest of the 521 with data/story/scenes/<id>.json; hooks parsed as in section 4.
- Group A, per-target or mixed nibbles in IsAnnounce/IsAcceptEvent (marker + re-talk fix): **65** quests.
- Group B, event-item nibbles (eventItemVars) on a quest with a hand-over / deliver step and no trade-multi row (seed fix; INFERRED blocking): **146**.
- Group C, BitFlag8 in IsTodoChecked / GetGimmickState / IsAcceptDirectorResult (phase 2, OF_QUEST_VARS_BITFLAG): **47**.
- Union **217**; of these **57** have no other closed token in v2 (50 playable-untested, 4 needs-live-measurement, 2 playable-live-verified
  (66104/66105, intro), 1 definition-ready-pending-integration (66284 msq-b)).
- Quests having at least one sequence of each kind: per-target 62, mixed 3, shared 37 (nothing new written), single-target gate 255 (the gate
  is written on the credit that also advances the sequence, so it is cleared at once and has no visible effect).
- The capability estimate of 193 (blocks, est.) / 32 (sole) in capabilities.json came from step data (multi-target steps); this Lua-based count
  differs (217 / 57) because it adds the item-seed group and drops multi-target steps that gate on a shared counter (e.g. 69393). For group A the
  effect is twofold: markers / re-talk (66207 was completed live with the markers wrong, so this alone does not block), and rule 8: the
  qty-0 per-target steps (66245, 66433, 66711, 66313, 66474, 66297, 66284) currently complete on the first NPC, i.e. they are "completable"
  only by skipping NPCs. 66046 (seq 1 Lua gates ACTOR1 and ACTOR2, the definition lists one target 1005015) is refused by collision rule 3
  until its definition is fixed. True blockers are group B (INFERRED) and the IsAcceptEvent positive gate of 66280 (`UI8AL < 1`, the only
  positive var gate in the 521; definition missing, blk-msq-missing).

Rows sorted by: no other closed token first, then level. "definition lane" = definitionLane of v2, else playable.json, else the definition file.

#### Group A (65 quests)

| id | name | Lv | kind | v2 state | other closed tokens | definition lane | detail |
|---|---|---|---|---|---|---|---|
| 65621 | 冒險者入門 | 1 | main | playable-untested | - | gap-cap-3 | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1 |
| 65644 | 冒險者入門 | 1 | main | playable-untested | - | playable.json | seq 1: ACTOR1 UI8BH>=1, ACTOR2 UI8AL>=1 |
| 65659 | 冒險者入門 | 1 | main | playable-untested | - | gap-cap-3 | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1 |
| 65660 | 冒險者入門 | 1 | main | playable-untested | - | gap-cap-4 | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1 |
| 66104 | 冒險者入門 | 1 | main | playable-live-verified | - | playable.json | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1 |
| 66105 | 冒險者入門 | 1 | main | playable-live-verified | - | playable.json | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1 |
| 66106 | 冒險者入門 | 1 | main | playable-untested | - | gap-cap-3 | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1 |
| 66046 | 前往枯骨營地 | 17 | main | playable-untested | - | playable.json | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1 |
| 66245 | 另類的招呼 | 20 | main | playable-untested | - | playable.json | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1 |
| 66284 | 橋上的證言 | 24 | main | definition-ready-pending-integration | - | msq-b | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1 |
| 66297 | 外來者的奮鬥 | 25 | main | playable-untested | - | playable.json | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1 |
| 66313 | 秘密企圖 | 27 | main | playable-untested | - | playable.json | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1, ACTOR4 UI8CH>=1 |
| 66412 | 寂靜的葬送 | 35 | main | needs-live-measurement | - | gap-data-4 | seq 4: ACTOR18 UI8AL>=1, ACTOR19 UI8BH>=1, ACTOR24 UI8BL>=1, ACTOR25 UI8CH>=1 |
| 66433 | 四大名門 | 37 | main | playable-untested | - | playable.json | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1 |
| 66474 | 異端審問官的側面 | 40 | main | playable-untested | - | playable.json | seq 1: ACTOR1 UI8CH>=1, ACTOR2 UI8AL>=1, ACTOR3 UI8BH>=1, ACTOR4 UI8BL>=1 |
| 66711 | 拂曉之所在 | 50 | main | playable-untested | - | playable.json | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1, ACTOR4 UI8CH>=1, ACTOR5 UI8CL>=1 |
| 65645 | 冒險者入門 | 1 | main | definition-ready-pending-integration | attune | gap-data-2 | seq 1: ACTOR1 UI8BH>=1, ACTOR2 UI8AL>=1 |
| 65711 | 尋找測量器材 | 4 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 1: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=2, EOBJECT2 UI8BH>=2, EOBJECT3 UI8BL>=1 |
| 66207 | 美味的慰勞品 | 4 | main | waiting-capability | hand-over-multi | definitions-e25d.json | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1 |
| 66003 | 芳香的陸上勇者 | 5 | main | waiting-capability | eobj-interact | gap-order-6 | seq 2: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT2 UI8BL>=1 |
| 66090 | 堅若磐石 | 5 | class | waiting-capability | eobj-interact,event-enemies | class-PGL | seq 1: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT2 UI8BL>=1, EOBJECT3 UI8CH>=1, EOBJECT4 UI8CL>=1 |
| 65856 | 成功的兩面 | 9 | main | waiting-capability | hand-over-multi,quest-battle | gap-data-5 | seq 2: ACTOR2 UI8AL>=1, ACTOR3 UI8BH>=1, ACTOR4 UI8BL>=1, ACTOR5 UI8CH>=1 |
| 65662 | 中飽私腹 | 10 | class | missing-data | quest-battle,use-action | definitions-e25d.json | seq 4: EVENTRANGE0 UI8BL>=1, EVENTRANGE1 UI8AL>=1, EVENTRANGE2 UI8BH>=1 |
| 66091 | 疾風迅雷 | 10 | class | waiting-capability | combo-credit,eobj-interact | class-PGL | seq 1: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT2 UI8BL>=1, EOBJECT3 UI8CH>=1, EOBJECT4 UI8CL>=1 |
| 66234 | 疾風迅雷 | 10 | class | waiting-capability | combo-credit,eobj-interact | class-PGL | seq 1: EOBJECT0 UI8CL>=1, EOBJECT1 UI8AL>=1, EOBJECT10 UI8CH>=1, EOBJECT2 UI8BH>=1, EOBJECT3 UI8BL>=1 |
| 65950 | 烈火中的勝利號 | 14 | main | waiting-capability | eobj-interact,quest-battle | gap-data-1 | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1 |
| 65983 | 大樹之蔭下蠢動的黑暗 | 14 | main | waiting-capability | eobj-interact,quest-battle | gap-cap-2 | seq 2: ACTOR3 UI8AL>=1, EVENTRANGE0 UI8BH>=1 |
| 65628 | 水之試煉 | 15 | class | missing-data | eobj-interact,event-enemies,quest-battle,use-action | class-CNJ | seq 6: ACTOR16 UI8BH>=1, ACTOR17 UI8BH>=1, ACTOR6 UI8AL>=1, EVENTRANGE0 UI8BL>=1 |
| 66154 | 背後的同謀 | 17 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-4 | seq 1: ACTOR1 UI8BL>=1, ACTOR2 UI8AL>=1, ACTOR3 UI8BH>=1 |
| 65799 | 蠢動的黑暗 | 20 | class | waiting-capability | eobj-interact,quest-battle | job-PLD | seq 2: ACTOR2 UI8AL>=2, ACTOR3 UI8AL>=2, EOBJECT0 UI8BH>=1 |
| 65887 | 圍困之危 | 20 | class | missing-data | eobj-interact,quest-battle | gap-order-3 | seq 3: ACTOR4 UI8AL>=1, ACTOR5 UI8BH>=1, ACTOR6 UI8BL>=1 |
| 66047 | 英雄之卵 | 20 | main | waiting-capability | eobj-interact | gap-data-4 | seq 2: ACTOR5 UI8AL>=1, EOBJECT0 UI8BH>=1, EOBJECT1 UI8BL>=1 |
| 66216 | 前行之路（雙蛇黨） | 20 | main | waiting-capability | quest-battle | gap-order-4 | seq 2: ACTOR4 UI8AL>=1, EVENTRANGE0 UI8BH>=1 |
| 66217 | 前行之路（黑渦團） | 20 | main | waiting-capability | quest-battle | definitions-e25d.json | seq 2: ACTOR4 UI8AL>=1, EVENTRANGE0 UI8BH>=1 |
| 66218 | 前行之路（不滅隊） | 20 | main | waiting-capability | quest-battle | gap-data-1 | seq 2: ACTOR4 UI8AL>=1, EVENTRANGE0 UI8BH>=1 |
| 66274 | 穿針引線 | 23 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-2 | seq 1: EOBJECT2 UI8AL>=1, EOBJECT3 UI8BH>=1, EOBJECT4 UI8BL>=1 |
| 65996 | 灑脫的佯攻戰術 | 25 | class | waiting-capability | emote,eobj-interact,event-enemies | job-SCH | seq 3: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT2 UI8BL>=1 |
| 66102 | 烈火光明星，馳騁奔流星 | 25 | class | missing-data | eobj-interact,quest-battle | job-MNK | seq 3: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT2 UI8BL>=1, EOBJECT3 UI8CH>=1 |
| 66318 | 小阿拉米格的大麻煩 | 27 | main | waiting-capability | eobj-interact,quest-battle | definitions-e25d.json | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1, EOBJECT0 UI8CH>=1, EOBJECT1 UI8CL>=1 |
| 66323 | 怨念之岩 | 28 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 2: EOBJECT1 UI8AL>=1, EOBJECT2 UI8BH>=1, EOBJECT3 UI8BL>=1, EOBJECT4 UI8CH>=1, EOBJECT5 UI8CL>=1 |
| 65855 | 斬斷宿怨之日 | 30 | class | missing-data | eobj-interact,event-enemies,quest-battle | job-WAR | seq 2: ACTOR2 UI8AL>=1, ACTOR3 UI8BH>=1; seq 7: ACTOR4 UI8AL>=1, ACTOR5 UI8BH>=1, ACTOR6 UI8BL>=1 |
| 65889 | 膽小之人的勇氣 | 30 | class | missing-data | event-enemies,quest-battle | job-BLM | seq 1: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1 |
| 67096 | 培育陸行鳥的秘訣 | 30 | other | waiting-capability | eobj-interact | gap-order-6 | seq 1: EOBJECT0 UI8CL>=1, EOBJECT1 UI8AL>=1, EOBJECT2 UI8BH>=1, EOBJECT3 UI8BL>=1, EOBJECT4 UI8CH>=1 |
| 66384 | 友情之果 | 33 | main | waiting-capability | eobj-interact | gap-order-6 | seq 1: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT2 UI8BL>=1 |
| 66391 | 永遠的海雄旅團 | 33 | main | waiting-capability | eobj-interact,event-npc | gap-data-3 | seq 3: ACTOR4 UI8BL>=1, ACTOR5 UI8BH>=1, ACTOR6 UI8CH>=1, ACTOR7 UI8CL>=1, ACTOR8 UI8AL>=1 |
| 66392 | 口哨隨風 | 33 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 1: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT2 UI8BL>=1 |
| 66634 | 找回失去的記憶 | 35 | job | waiting-capability | eobj-interact | job-SCH | seq 1: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT2 UI8BL>=1, EOBJECT3 UI8CH>=1 |
| 66425 | 回收遺失的貨物 | 36 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-3 | seq 1: EOBJECT1 UI8AL>=1, EOBJECT2 UI8BH>=1 |
| 66447 | 線索 | 38 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 3: EOBJECT2 UI8BH>=1, EOBJECT3 UI8AL>=1, EOBJECT4 UI8BL>=1 |
| 66448 | 異端審問 | 38 | main | waiting-capability | quest-battle | gap-data-5 | seq 3: ACTOR2 UI8AL>=1, EVENTRANGE0 UI8BH>=1 |
| 66463 | 炊事前線 | 39 | main | waiting-capability | event-enemies | definitions-e25d.json | seq 3: ACTOR1 UI8AL>=1, ACTOR2 UI8BH>=1, ACTOR3 UI8BL>=1 |
| 66477 | 對抗巨龍的歷史 | 40 | main | waiting-capability | eobj-interact,quest-battle | gap-cap-4 | seq 1: ACTOR1 UI8AL>=1, EVENTRANGE0 UI8BH>=1 |
| 66519 | 重振旗鼓 | 44 | main | waiting-capability | quest-battle | gap-data-6 | seq 2: ACTOR2 UI8AL>=1, EVENTRANGE0 UI8BH>=1 |
| 66537 | 帝國頻道阻塞干擾 | 45 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-1 | seq 1: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT4 UI8BL>=1 |
| 66601 | 無明的內地 | 45 | job | missing-data | eobj-interact,event-enemies | job-MNK | seq 2: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT2 UI8BL>=1 |
| 66613 | 求索的旅途，綢繆的出路 | 45 | job | missing-data | eobj-interact,event-enemies | job-BLM | seq 1: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT2 UI8BL>=1 |
| 66618 | 偉人的足跡 | 45 | job | waiting-capability | eobj-interact | job-WHM | seq 1: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT2 UI8BL>=1 |
| 66625 | 渴求淨罪之地 | 45 | job | waiting-capability | eobj-interact | job-BRD | seq 1: EOBJECT0 UI8AL>=1, EOBJECT1 UI8BH>=1, EOBJECT2 UI8BL>=1, EOBJECT3 UI8CH>=1 |
| 66637 | 軍事學治療法 | 45 | job | waiting-capability | event-enemies | job-SCH | seq 2: ACTOR2 UI8AL>=1, ACTOR3 UI8BH>=1, ACTOR4 UI8BL>=1 |
| 66057 | 逃離中央堡 | 46 | main | waiting-capability | emote,eobj-interact,quest-battle | gap-data-5 | seq 2: ACTOR10 UI8BH>=1, ACTOR7 UI8BL>=1, ACTOR9 UI8AL>=1 |
| 66121 | 傳說中的戰技 | 50 | job | waiting-capability | eobj-interact | job-WAR | seq 2: ACTOR3 UI8BL>=1, ACTOR4 UI8AL>=1, ACTOR5 UI8BH>=1 |
| 66614 | 黑魔的引導，法師的真實 | 50 | job | missing-data | eobj-interact,quest-battle | job-BLM | seq 3: ACTOR12 UI8BL>=1, ACTOR13 UI8AL>=1, ACTOR14 UI8BH>=1 |
| 66632 | 邪道與正道 | 50 | job | waiting-capability | eobj-interact,quest-battle | job-SMN | seq 3: EOBJECT0 UI8AL>=1, EVENTRANGE0 UI8BH>=1 |
| 66638 | 新時代的學者 | 50 | job | waiting-capability | quest-battle | job-SCH | seq 2: ACTOR1 UI8AL>=1, ACTOR5 UI8BH>=1, ACTOR6 UI8BL>=1 |
| 66883 | 異邦的來訪者 | 50 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 6: ACTOR14 UI8BH>=1, ACTOR15 UI8AL>=1 |

#### Group B (146 quests)

| id | name | Lv | kind | v2 state | other closed tokens | definition lane | detail |
|---|---|---|---|---|---|---|---|
| 65839 | 預約的禮品 | 4 | main | playable-untested | - | playable.json | seq 0 UI8BH; seq 1 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 69390 | 沙蚤的卵袋 | 4 | main | playable-untested | - | playable.json | seq 1 UI8BH; seq 255 UI8BH |
| 69391 | 森林面對的威脅 | 4 | main | needs-live-measurement | - | definitions-e25d.json | seq 1 UI8BL; seq 2 UI8BH; seq 255 UI8BH |
| 66004 | 海盜往事 | 5 | main | playable-untested | - | playable.json | seq 1 UI8BH; seq 2 UI8BH; seq 255 UI8BH |
| 65864 | 寶石商人的憂鬱 | 10 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 65866 | 貧民區的聯隊長 | 10 | main | playable-untested | - | playable.json | seq 1 UI8BH; seq 255 UI8BH |
| 65868 | 世代相傳的護身刀 | 10 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 65916 | 傳閱傳令信 | 10 | main | playable-untested | - | playable.json | seq 0 UI8BH; seq 1 UI8BH/UI8BL; seq 2 UI8BH/UI8BL/UI8CH; seq 255 UI8BH/UI8BL/UI8CH |
| 65984 | 祭典的準備 | 14 | main | playable-untested | - | playable.json | seq 2 UI8BH; seq 255 UI8BH |
| 66164 | 落日下的銀胄團 | 14 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 66177 | 籌備晚餐會 | 14 | main | playable-untested | - | playable.json | seq 2 UI8BH; seq 255 UI8BH |
| 66225 | 藍色的刺青 | 14 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 66226 | 紳士淑女的嗜好 | 14 | main | playable-untested | - | playable.json | seq 2 UI8BH; seq 255 UI8BH |
| 66155 | 窮人的想法 | 18 | main | playable-untested | - | playable.json | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8BH; seq 3 UI8BH; seq 255 UI8BH |
| 65808 | 生命、魔晶石，萬物的答案 | 19 | main | playable-untested | - | playable.json | seq 0 UI8BH; seq 1 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 69394 | 林中摯友 | 21 | main | needs-live-measurement | - | definitions-e25d.json | seq 2 UI8CH; seq 255 UI8BH |
| 66273 | 成熟的友情 | 23 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 69396 | 永不忘懷 | 23 | main | playable-untested | - | playable.json | seq 0 UI8BH; seq 1 UI8BH/UI8BL; seq 2 UI8BH/UI8BL; seq 3 UI8BH; seq 4 UI8BH; seq 255 UI8BH |
| 69397 | 佳釀 | 23 | main | playable-untested | - | playable.json | seq 1 UI8BH; seq 255 UI8BH |
| 66279 | 巴斯卡隆的禮物 | 24 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 66297 | 外來者的奮鬥 | 25 | main | playable-untested | - | playable.json | seq 0 UI8BH; seq 1 UI8CH; seq 255 UI8BH |
| 66310 | 獸角製藥帶來的緣份 | 27 | main | playable-untested | - | playable.json | seq 1 UI8BH; seq 2 UI8BH; seq 3 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 66312 | 再次光臨小阿拉米格 | 27 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 66367 | 回憶的土產酒 | 31 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 69402 | 美酒配佳餚 | 32 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 66381 | 密林中的男人 | 33 | main | playable-untested | - | playable.json | seq 0 UI8BH; seq 1 UI8BH; seq 255 UI8BH |
| 66412 | 寂靜的葬送 | 35 | main | needs-live-measurement | - | gap-data-4 | seq 2 UI8BH; seq 3 UI8BH; seq 4 UI8CL/UI8DH; seq 5 UI8BH/UI8BL |
| 66414 | 落葉歸根 | 35 | main | playable-untested | - | playable.json | seq 0 UI8BH; seq 1 UI8BH |
| 69403 | 靜止的時間 | 35 | main | playable-untested | - | playable.json | seq 0 UI8BH; seq 1 UI8BH/UI8BL/UI8CH; seq 2 UI8BH/UI8BL/UI8CH; seq 255 UI8BH |
| 69404 | 天上飛過之物 | 38 | main | playable-untested | - | playable.json | seq 2 UI8BH; seq 3 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 66460 | 冷淡的前哨 | 39 | main | playable-untested | - | playable.json | seq 0 UI8BH/UI8BL; seq 1 UI8BH/UI8BL; seq 2 UI8BH/UI8BL; seq 3 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 69405 | 技術進步 | 39 | main | playable-untested | - | playable.json | seq 1 UI8BH; seq 255 UI8BH |
| 66491 | 首席弟子 | 41 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 66495 | 真首席弟子 | 41 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 66497 | 幻影群島怪談 | 42 | main | playable-untested | - | playable.json | seq 1 UI8BH; seq 2 UI8BH; seq 255 UI8BH |
| 66498 | 才、才不怕鬼！ | 42 | main | playable-untested | - | playable.json | seq 2 UI8BH; seq 255 UI8BH |
| 66511 | 企業號準備就緒！ | 43 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 66516 | 帝國的動向 | 44 | main | playable-untested | - | playable.json | seq 0 UI8BH; seq 1 UI8BH |
| 65906 | 伊達的決心 | 50 | main | playable-untested | - | playable.json | seq 1 UI8BH; seq 2 UI8BH/UI8BL; seq 3 UI8BH |
| 66898 | 海都的地下組織 | 50 | main | playable-untested | - | playable.json | seq 255 UI8BH; seq 255 UI8BH |
| 66996 | 艾奧傑亞的守護者 | 50 | main | needs-live-measurement | - | definitions-e25d.json | seq 1 UI8BH; seq 2 UI8BH |
| 69412 | 前往喪靈鐘 | 50 | main | playable-untested | - | playable.json | seq 1 UI8BH; seq 255 UI8BH |
| 69414 | 前往石之家 | 50 | main | playable-untested | - | playable.json | seq 0 UI8BH; seq 1 UI8BH |
| 65645 | 冒險者入門 | 1 | main | definition-ready-pending-integration | attune | gap-data-2 | seq 0 UI8BH; seq 1 UI8CH |
| 65646 | 擊滅粉碎團 | 5 | class | waiting-capability | eobj-interact,event-enemies | gap-cap-2 | seq 6 UI8BH; seq 7 UI8BH; seq 8 UI8BH |
| 65792 | 粉碎戰斧的劍風 | 5 | class | waiting-capability | emote,event-enemies | definitions-e25d.json | seq 6 UI8BL; seq 7 UI8BH; seq 255 UI8BH |
| 65883 | 迫近之危 | 5 | class | waiting-capability | eobj-interact,event-enemies,event-npc | definitions-e25d.json | seq 1 UI8BH; seq 2 UI8BH; seq 3 UI8BH/UI8BL; seq 4 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 65981 | 追蹤可疑者 | 5 | main | waiting-capability | eobj-interact,quest-battle | definitions-e25d.json | seq 3 UI8BH; seq 255 UI8BH |
| 65991 | 創造現實的魔紋 | 5 | class | waiting-capability | eobj-interact,event-enemies | gap-data-4 | seq 4 UI8BH; seq 255 UI8BH |
| 66002 | 倒賣的疑惑 | 5 | main | waiting-capability | emote,eobj-interact,event-enemies | definitions-e25d.json | seq 4 UI8BH; seq 5 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 66079 | 海詞石窟的潛伏者 | 5 | main | waiting-capability | eobj-interact,quest-battle | playable.json | seq 1 UI8BH; seq 2 UI8BH; seq 255 UI8BH |
| 66090 | 堅若磐石 | 5 | class | waiting-capability | eobj-interact,event-enemies | class-PGL | seq 1 UI8DH; seq 2 UI8BH; seq 3 UI8CL; seq 255 UI8BH |
| 65571 | 勇氣之卵石 | 10 | class | waiting-capability | eobj-interact,event-enemies | class-LNC | seq 2 UI8BH; seq 255 UI8BH |
| 65679 | 勇氣之卵石 | 10 | class | waiting-capability | eobj-interact,event-enemies | class-LNC | seq 2 UI8BH; seq 255 UI8BH |
| 65884 | 凋零之危 | 10 | class | waiting-capability | eobj-interact,event-enemies | gap-data-6 | seq 4 UI8BH; seq 5 UI8BH/UI8BL; seq 6 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 65885 | 凋零之危 | 10 | class | waiting-capability | eobj-interact,event-enemies | gap-data-1 | seq 4 UI8BH; seq 5 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 65923 | 取回遺留的貨物 | 10 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-3 | seq 1 UI8BH; seq 255 UI8BH |
| 65939 | 燈塔異狀 | 10 | main | waiting-capability | eobj-interact,event-enemies | definitions-e25d.json | seq 1 UI8BH; seq 2 UI8BH; seq 3 UI8BH/UI8BL; seq 4 UI8BH/UI8BL; seq 5 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 65951 | 不見蹤影的造船師 | 10 | main | waiting-capability | event-enemies | gap-order-3 | seq 2 UI8BL/UI8CH/UI8CL; seq 3 UI8BH/UI8BL/UI8CH; seq 255 UI8BH/UI8BL/UI8CH |
| 66039 | 奪回娜夏孔雀石！ | 10 | main | waiting-capability | event-enemies | gap-data-3 | seq 1 UI8CH; seq 255 UI8BH |
| 65697 | 蕾亞的遺物 | 14 | main | waiting-capability | quest-battle | gap-data-2 | seq 4 UI8BH; seq 5 UI8BH; seq 255 UI8BH |
| 65983 | 大樹之蔭下蠢動的黑暗 | 14 | main | waiting-capability | eobj-interact,quest-battle | gap-cap-2 | seq 0 UI8BH; seq 1 UI8BH |
| 66043 | 海都與沙都 | 14 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 0 UI8BH/UI8BL; seq 1 UI8BH/UI8BL; seq 2 UI8BH/UI8BL; seq 3 UI8BH/UI8BL; seq 4 UI8BH/UI8BL; seq 5 UI8BH/UI8BL; seq 6 UI8BH; seq 7 UI8BH; seq 8 UI8BH; seq 255 UI8BH |
| 66064 | 海都與森都 | 14 | main | waiting-capability | eobj-interact | gap-order-5 | seq 0 UI8BH/UI8BL; seq 1 UI8BH/UI8BL; seq 2 UI8BH/UI8BL; seq 3 UI8BH/UI8BL; seq 4 UI8BH/UI8BL; seq 5 UI8BH/UI8BL; seq 6 UI8BH/UI8BL; seq 7 UI8BH/UI8BL; seq 8 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 66080 | 雨燕塔殖民地的黑暗 | 14 | main | waiting-capability | quest-battle | definitions-e25d.json | seq 0 UI8BH; seq 1 UI8BH |
| 66082 | 森都與沙都 | 14 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 0 UI8BH/UI8BL; seq 1 UI8BH/UI8BL; seq 2 UI8BH/UI8BL; seq 3 UI8BH/UI8BL; seq 4 UI8BH/UI8BL; seq 5 UI8BH/UI8BL; seq 6 UI8BH; seq 7 UI8BH; seq 8 UI8BH; seq 255 UI8BH |
| 66087 | 至寶的暗影 | 14 | main | waiting-capability | eobj-interact,quest-battle | gap-cap-3 | seq 0 UI8BH; seq 1 UI8BH |
| 66094 | 鬥魂不再 | 15 | class | waiting-capability | eobj-interact,quest-battle | class-PGL | seq 1 UI8BH; seq 2 UI8BH; seq 3 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 6 UI8BH; seq 255 UI8BH |
| 66154 | 背後的同謀 | 17 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-4 | seq 1 UI8CH; seq 255 UI8BH |
| 66158 | 空虛的財富 | 19 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 2 UI8BH; seq 3 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 255 UI8BH |
| 65592 | 命運的長槍 | 20 | class | missing-data | eobj-interact,quest-battle,wait-at-location | class-LNC | seq 3 UI8BH; seq 4 UI8BH |
| 65799 | 蠢動的黑暗 | 20 | class | waiting-capability | eobj-interact,quest-battle | job-PLD | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8BL/UI8CH; seq 3 UI8BH/UI8BL; seq 4 UI8BH/UI8BL; seq 5 UI8BH/UI8BL; seq 6 UI8BL/UI8CH; seq 255 UI8BH/UI8BL |
| 65853 | 移動山脈庫加塔 | 20 | class | waiting-capability | event-enemies,quest-battle | job-WAR | seq 5 UI8BL/UI8CH; seq 6 UI8BH/UI8BL; seq 7 UI8BH/UI8BL; seq 255 UI8BL/UI8CH |
| 65887 | 圍困之危 | 20 | class | missing-data | eobj-interact,quest-battle | gap-order-3 | seq 3 UI8CH/UI8CL/UI8DH; seq 4 UI8BH/UI8BL/UI8CH |
| 66098 | 點燃鬥魂 | 20 | class | missing-data | eobj-interact,event-enemies,quest-battle | job-MNK | seq 2 UI8CH; seq 3 UI8BH; seq 4 UI8BH; seq 255 UI8BH |
| 66246 | 誘人的特產 | 20 | main | waiting-capability | event-enemies | gap-order-4 | seq 1 UI8BH; seq 2 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 66255 | 陌生人 | 21 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-1 | seq 3 UI8BH; seq 255 UI8BH |
| 65684 | 不動搖的決意 | 25 | class | missing-data | event-enemies,quest-battle | gap-data-6 | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8BH |
| 65888 | 射向深淵的光 | 25 | class | waiting-capability | quest-battle | gap-data-3 | seq 2 UI8BH; seq 3 UI8BH/UI8BL; seq 4 UI8BH/UI8BL; seq 5 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 65996 | 灑脫的佯攻戰術 | 25 | class | waiting-capability | emote,eobj-interact,event-enemies | job-SCH | seq 3 UI8CH; seq 4 UI8BH; seq 8 UI8BH; seq 9 UI8BH; seq 10 UI8BH |
| 66292 | 佯動的狼煙 | 25 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-3 | seq 0 UI8BH; seq 1 UI8BH/UI8BL; seq 255 UI8BH |
| 66318 | 小阿拉米格的大麻煩 | 27 | main | waiting-capability | eobj-interact,quest-battle | definitions-e25d.json | seq 1 UI8DH/UI8DL; seq 2 UI8BH/UI8BL |
| 66323 | 怨念之岩 | 28 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8DH/UI8DL; seq 255 UI8BH/UI8BL |
| 66335 | 推理的熱情 | 28 | main | waiting-capability | event-enemies | definitions-e25d.json | seq 1 UI8BH; seq 255 UI8BH |
| 66336 | 白百合的秘密 | 28 | main | waiting-capability | eobj-interact | gap-cap-1 | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8BH; seq 3 UI8BH; seq 255 UI8BH |
| 65801 | 納爾札爾雙劍 | 30 | class | missing-data | event-enemies,quest-battle | job-PLD | seq 2 UI8BL/UI8CH; seq 3 UI8BH/UI8BL; seq 4 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 65889 | 膽小之人的勇氣 | 30 | class | missing-data | event-enemies,quest-battle | job-BLM | seq 0 UI8BH; seq 1 UI8CH; seq 2 UI8BH; seq 3 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 255 UI8BH |
| 65997 | 巴術最高級命題的證明 | 30 | class | waiting-capability | quest-battle | job-SCH | seq 0 UI8BH; seq 4 UI8BL; seq 5 UI8BH; seq 6 UI8BH/UI8BL; seq 7 UI8BH; seq 8 UI8BH; seq 255 UI8BH |
| 66348 | 維斯凱特的考驗 | 30 | main | waiting-capability | eobj-interact,event-enemies | definitions-e25d.json | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8BH; seq 255 UI8BH |
| 66591 | 自由騎士的誓約 | 30 | job | waiting-capability | eobj-interact,event-enemies | job-PLD | seq 2 UI8BH; seq 3 UI8BH/UI8BL/UI8CH; seq 4 UI8BH/UI8BL; seq 255 UI8BH |
| 66597 | 亡國的雷鳴 | 30 | job | waiting-capability | eobj-interact,quest-battle | job-MNK | seq 1 UI8BH; seq 2 UI8BH/UI8BL; seq 3 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 66621 | 詩與弓交織的旋律 | 30 | job | waiting-capability | eobj-interact | job-BRD | seq 3 UI8BH; seq 4 UI8BH; seq 255 UI8BH |
| 67096 | 培育陸行鳥的秘訣 | 30 | other | waiting-capability | eobj-interact | gap-order-6 | seq 1 UI8DH; seq 2 UI8BH; seq 3 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 6 UI8BH |
| 69401 | 堅鋼龜的巨蛋 | 30 | main | waiting-capability | eobj-interact,event-enemies | gap-order-6 | seq 2 UI8BH; seq 3 UI8BH |
| 66357 | 烏氏的試煉 | 31 | main | waiting-capability | eobj-interact,event-enemies | definitions-e25d.json | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8BH; seq 255 UI8BH |
| 66358 | 蟲肉很美味 | 31 | main | waiting-capability | eobj-interact,event-enemies | definitions-e25d.json | seq 1 UI8BH; seq 2 UI8BH; seq 3 UI8BH; seq 255 UI8BH |
| 66368 | 布雷福洛克斯的乳酪 | 32 | main | waiting-capability | instance-duty | gap-cap-1 | seq 4 UI8BH; seq 255 UI8BH |
| 66384 | 友情之果 | 33 | main | waiting-capability | eobj-interact | gap-order-6 | seq 1 UI8CH; seq 255 UI8BH |
| 66386 | 人的命運，酒的命運 | 33 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-2 | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8BH; seq 255 UI8BH |
| 66054 | 遠方來客 | 35 | main | waiting-capability | event-enemies | definitions-e25d.json | seq 1 UI8BH; seq 2 UI8BH; seq 255 UI8BH |
| 66598 | 藍色的戰場 | 35 | job | waiting-capability | eobj-interact,event-enemies | job-MNK | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8BH; seq 255 UI8BH |
| 66425 | 回收遺失的貨物 | 36 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-3 | seq 1 UI8CH/UI8CL/UI8DH; seq 255 UI8BH/UI8BL/UI8CH |
| 66447 | 線索 | 38 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 3 UI8CH; seq 4 UI8BH; seq 255 UI8BH |
| 66463 | 炊事前線 | 39 | main | waiting-capability | event-enemies | definitions-e25d.json | seq 0 UI8BH; seq 1 UI8BH/UI8BL; seq 3 UI8CH; seq 4 UI8BH; seq 255 UI8BH |
| 65753 | 靜與動 | 40 | job | waiting-capability | eobj-interact,quest-battle | definitions-e25d.json | seq 2 UI8BH; seq 3 UI8BH |
| 66475 | 埋藏在雪中的真相 | 40 | main | waiting-capability | eobj-interact,event-enemies | definitions-e25d.json | seq 2 UI8BH; seq 255 UI8BH |
| 66476 | 雪夜的回憶 | 40 | main | waiting-capability | emote,eobj-interact | definitions-e25d.json | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8BH; seq 3 UI8BH; seq 4 UI8BH; seq 5 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 66599 | 不和的旋律 | 40 | job | waiting-capability | eobj-interact,event-enemies | job-MNK | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8BH; seq 3 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 66492 | 翻越火牆 | 41 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 0 UI8BH/UI8BL; seq 1 UI8BH/UI8BL; seq 2 UI8BH/UI8BL; seq 3 UI8BH; seq 255 UI8BH |
| 66503 | 瘋狂的歌聲 | 42 | main | waiting-capability | eobj-interact,quest-battle | definitions-e25d.json | seq 1 UI8BH; seq 2 UI8BH; seq 3 UI8BH; seq 5 UI8BH; seq 255 UI8BH |
| 69406 | 最後的偏屬性水晶 | 43 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-1 | seq 1 UI8BH; seq 2 UI8BH/UI8BL; seq 255 UI8BH |
| 66537 | 帝國頻道阻塞干擾 | 45 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-1 | seq 0 UI8BH; seq 1 UI8DH; seq 255 UI8BH |
| 66600 | 脈輪的波紋 | 45 | job | waiting-capability | eobj-interact,event-enemies | job-MNK | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8BH; seq 255 UI8BH |
| 66606 | 雙龍邂逅 | 45 | job | waiting-capability | eobj-interact,event-enemies | job-DRG | seq 9 UI8BH; seq 10 UI8BH/UI8BL; seq 255 UI8BH/UI8BL |
| 66607 | 邪龍之聲 | 45 | job | waiting-capability | event-enemies | job-DRG | seq 0 UI8BH; seq 1 UI8BH; seq 255 UI8BH |
| 66618 | 偉人的足跡 | 45 | job | waiting-capability | eobj-interact | job-WHM | seq 0 UI8BH/UI8BL/UI8CH; seq 1 UI8CH/UI8CL/UI8DH; seq 2 UI8BH; seq 3 UI8BH; seq 5 UI8BH |
| 66619 | 惡徒的報應 | 45 | job | waiting-capability | event-enemies | job-WHM | seq 3 UI8BH; seq 255 UI8BH |
| 66636 | 還原古代設計 | 45 | job | waiting-capability | eobj-interact,event-enemies | job-SCH | seq 0 UI8BH; seq 1 UI8BH; seq 2 UI8BH/UI8BL; seq 3 UI8BH/UI8BL/UI8CH; seq 4 UI8BH; seq 5 UI8BH; seq 6 UI8BH |
| 69407 | 另一類軍裝 | 45 | main | waiting-capability | eobj-interact | gap-data-1 | seq 1 UI8BL/UI8CH; seq 2 UI8BH/UI8BL; seq 3 UI8BH/UI8BL/UI8CH/UI8CL; seq 255 UI8BH/UI8BL |
| 66057 | 逃離中央堡 | 46 | main | waiting-capability | emote,eobj-interact,quest-battle | gap-data-5 | seq 3 UI8BH; seq 4 UI8BH |
| 66541 | 魔導兵器所見之夢 | 46 | main | waiting-capability | emote,quest-battle | definitions-e25d.json | seq 2 UI8BH; seq 3 UI8BH |
| 65610 | 剿滅特別行動隊 | 50 | main | missing-data | eobj-interact,event-enemies | definitions-e25d.json | seq 2 UI8BH; seq 255 UI8BH |
| 65893 | 滴水之恩 | 50 | other | waiting-capability | instance-duty | gap-unlock-1 | seq 2 UI8BL/UI8CH; seq 3 UI8BH/UI8BL; seq 4 UI8BL/UI8CH; seq 5 UI8BH/UI8BL |
| 65894 | 挑戰未知的工匠 | 50 | other | waiting-capability | instance-duty | definitions-e25d.json | seq 2 UI8BL/UI8CH; seq 3 UI8BH/UI8BL; seq 4 UI8BL/UI8CH; seq 5 UI8BH/UI8BL |
| 65895 | 激情與夢想 | 50 | other | waiting-capability | instance-duty | gap-unlock-1 | seq 1 UI8BH; seq 2 UI8BH; seq 3 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 6 UI8BH; seq 7 UI8BH; seq 8 UI8BH |
| 65896 | 慈母手中物 | 50 | other | waiting-capability | instance-duty | definitions-e25d.json | seq 3 UI8CH/UI8CL/UI8DH; seq 4 UI8BH/UI8BL/UI8CH; seq 5 UI8BH; seq 6 UI8BH |
| 65901 | 收繳來的武器 | 50 | main | waiting-capability | eobj-interact | gap-order-6 | seq 1 UI8BH; seq 2 UI8BH |
| 65962 | 廢棄月臺的偶遇 | 50 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 4 UI8BH; seq 255 UI8BH |
| 66121 | 傳說中的戰技 | 50 | job | waiting-capability | eobj-interact | job-WAR | seq 3 UI8BH; seq 255 UI8BH |
| 66655 | 復甦的上古武器（勇悍斧） | 50 | job | waiting-capability | eobj-interact,instance-duty | job-WAR | seq 1 UI8BH; seq 2 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 7 UI8BH; seq 9 UI8BH; seq 15 UI8BH; seq 16 UI8BH/UI8BL; seq 17 UI8BH/UI8BL/UI8CH; seq 18 UI8BH/UI8BL/UI8CH |
| 66656 | 復甦的上古武器（無鋒劍柯塔納） | 50 | job | waiting-capability | eobj-interact,instance-duty | job-PLD | seq 1 UI8BH; seq 2 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 7 UI8BH; seq 9 UI8BH; seq 15 UI8BH; seq 16 UI8BH/UI8BL; seq 17 UI8BH/UI8BL/UI8CH; seq 18 UI8BH/UI8BL/UI8CH |
| 66657 | 復甦的上古武器（釋法來） | 50 | job | waiting-capability | eobj-interact,instance-duty | job-MNK | seq 1 UI8BH; seq 2 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 7 UI8BH; seq 9 UI8BH; seq 15 UI8BH; seq 16 UI8BH/UI8BL; seq 17 UI8BH/UI8BL/UI8CH; seq 18 UI8BH/UI8BL/UI8CH |
| 66658 | 復甦的上古武器（穿心槍蓋博爾格） | 50 | job | waiting-capability | eobj-interact,instance-duty | job-DRG | seq 1 UI8BH; seq 2 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 7 UI8BH; seq 9 UI8BH; seq 15 UI8BH; seq 16 UI8BH/UI8BL; seq 17 UI8BH/UI8BL/UI8CH; seq 18 UI8BH/UI8BL/UI8CH |
| 66659 | 復甦的上古武器（星塵杖） | 50 | job | waiting-capability | eobj-interact,instance-duty | job-BLM | seq 1 UI8BH; seq 2 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 7 UI8BH; seq 9 UI8BH; seq 15 UI8BH; seq 16 UI8BH/UI8BL; seq 17 UI8BH/UI8BL/UI8CH; seq 18 UI8BH/UI8BL/UI8CH |
| 66660 | 復甦的上古武器（酒神杖） | 50 | job | waiting-capability | eobj-interact,instance-duty | definitions-e25d.json | seq 1 UI8BH; seq 2 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 7 UI8BH; seq 9 UI8BH; seq 15 UI8BH; seq 16 UI8BH/UI8BL; seq 17 UI8BH/UI8BL/UI8CH; seq 18 UI8BH/UI8BL/UI8CH |
| 66661 | 復甦的上古武器（月神之弓） | 50 | job | waiting-capability | eobj-interact,instance-duty | job-BRD | seq 1 UI8BH; seq 2 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 7 UI8BH; seq 9 UI8BH; seq 15 UI8BH; seq 16 UI8BH/UI8BL; seq 17 UI8BH/UI8BL/UI8CH; seq 18 UI8BH/UI8BL/UI8CH |
| 66662 | 復甦的上古武器（綠瞳列傳） | 50 | job | waiting-capability | eobj-interact,instance-duty | job-SMN | seq 1 UI8BH; seq 2 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 7 UI8BH; seq 9 UI8BH; seq 15 UI8BH; seq 16 UI8BH/UI8BL; seq 17 UI8BH/UI8BL/UI8CH; seq 18 UI8BH/UI8BL/UI8CH |
| 66663 | 復甦的上古武器（萬辭全書） | 50 | job | waiting-capability | eobj-interact,instance-duty | job-SCH | seq 1 UI8BH; seq 2 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 7 UI8BH; seq 9 UI8BH; seq 15 UI8BH; seq 16 UI8BH/UI8BL; seq 17 UI8BH/UI8BL/UI8CH; seq 18 UI8BH/UI8BL/UI8CH |
| 66677 | 神秘地圖 | 50 | other | waiting-capability | instance-duty | gap-unlock-1 | seq 1 UI8BH; seq 255 UI8BH |
| 66718 | 埋沒聖堂的尋石之旅 | 50 | other | out-of-scope | instance-duty | gap-data-6 | seq 2 UI8BH; seq 255 UI8BH |
| 66883 | 異邦的來訪者 | 50 | main | waiting-capability | eobj-interact | definitions-e25d.json | seq 5 UI8BH/UI8BL; seq 6 UI8BL/UI8CH |
| 66894 | 逝於海中的生命 | 50 | main | missing-data | event-enemies | gap-data-3 | seq 0 UI8BH; seq 1 UI8BH; seq 3 UI8BH; seq 255 UI8BH |
| 67062 | 霧過天晴破艦島 | 50 | other | waiting-capability | eobj-interact,instance-duty | gap-unlock-1 | seq 3 UI8BH; seq 255 UI8BH |
| 67115 | 復甦的上古武器（吉光） | 50 | job | waiting-capability | eobj-interact,instance-duty | definitions-e25d.json | seq 1 UI8BH; seq 2 UI8BH; seq 4 UI8BH; seq 5 UI8BH; seq 7 UI8BH; seq 8 UI8BH/UI8BL; seq 9 UI8BH; seq 15 UI8BH; seq 16 UI8BH/UI8BL; seq 17 UI8BH/UI8BL/UI8CH; seq 18 UI8BH/UI8BL/UI8CH |
| 67207 | 再會石綠湖 | 50 | job | waiting-capability | eobj-interact,event-enemies | job-SCH | seq 3 UI8BH; seq 255 UI8BH |
| 67255 | 不淨之物 | 50 | job | waiting-capability | eobj-interact,event-enemies | gap-order-3 | seq 1 UI8BH; seq 2 UI8BH; seq 3 UI8BH; seq 4 UI8BH |

#### Group C (47 quests)

| id | name | Lv | kind | v2 state | other closed tokens | definition lane | detail |
|---|---|---|---|---|---|---|---|
| 65584 | 土之試煉 | 5 | class | waiting-capability | eobj-interact,event-enemies | class-CNJ | bitflag:GetGimmickState |
| 65883 | 迫近之危 | 5 | class | waiting-capability | eobj-interact,event-enemies,event-npc | definitions-e25d.json | bitflag:GetGimmickState |
| 65571 | 勇氣之卵石 | 10 | class | waiting-capability | eobj-interact,event-enemies | class-LNC | bitflag:IsTodoChecked |
| 65679 | 勇氣之卵石 | 10 | class | waiting-capability | eobj-interact,event-enemies | class-LNC | bitflag:IsTodoChecked |
| 65628 | 水之試煉 | 15 | class | missing-data | eobj-interact,event-enemies,quest-battle,use-action | class-CNJ | bitflag:GetGimmickState |
| 65781 | 挑戰沙斯塔夏之人 | 15 | main | waiting-capability | instance-duty | gap-cap-2 | bitflag:IsAcceptDirectorResult |
| 65629 | 希爾菲的試煉 | 20 | class | waiting-capability | eobj-interact,event-enemies | class-CNJ | bitflag:GetGimmickState |
| 66102 | 烈火光明星，馳騁奔流星 | 25 | class | missing-data | eobj-interact,quest-battle | job-MNK | bitflag:GetGimmickState |
| 66292 | 佯動的狼煙 | 25 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-3 | bitflag:GetGimmickState |
| 66335 | 推理的熱情 | 28 | main | waiting-capability | event-enemies | definitions-e25d.json | bitflag:IsTodoChecked |
| 65977 | 領悟自然 | 30 | class | waiting-capability | eobj-interact,event-enemies,quest-battle | job-WHM | bitflag:GetGimmickState |
| 66609 | 罪人的低語，命運的神諭 | 30 | job | waiting-capability | eobj-interact,event-enemies | job-BLM | bitflag:GetGimmickState |
| 66358 | 蟲肉很美味 | 31 | main | waiting-capability | eobj-interact,event-enemies | definitions-e25d.json | bitflag:GetGimmickState |
| 66457 | 獻給親愛的戰友 | 35 | other | waiting-capability | eobj-interact,instance-duty | gap-unlock-1 | bitflag:GetGimmickState |
| 66610 | 預言的時刻，獻祭的鮮血 | 35 | job | waiting-capability | eobj-interact,event-enemies | job-BLM | bitflag:GetGimmickState |
| 66616 | 森林的哀嘆 | 35 | job | waiting-capability | event-enemies | job-WHM | bitflag:IsTodoChecked |
| 66422 | 冰雪大地 | 36 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-4 | bitflag:IsTodoChecked |
| 66475 | 埋藏在雪中的真相 | 40 | main | waiting-capability | eobj-interact,event-enemies | definitions-e25d.json | bitflag:IsTodoChecked |
| 66611 | 他鄉的知己，異族的友人 | 40 | job | missing-data | eobj-interact,event-enemies | job-BLM | bitflag:GetGimmickState |
| 66617 | 角尊的榮譽 | 40 | job | missing-data | event-enemies | job-WHM | bitflag:IsTodoChecked |
| 69406 | 最後的偏屬性水晶 | 43 | main | waiting-capability | eobj-interact,event-enemies | gap-cap-1 | bitflag:IsTodoChecked |
| 66588 | 英雄巡禮 | 45 | job | waiting-capability | event-enemies | job-WAR | bitflag:IsTodoChecked |
| 66589 | 較量 | 45 | job | waiting-capability | event-enemies | job-WAR | bitflag:IsTodoChecked |
| 66619 | 惡徒的報應 | 45 | job | waiting-capability | event-enemies | job-WHM | bitflag:IsTodoChecked |
| 65589 | 第四分隊的危機 | 50 | main | waiting-capability | eobj-interact,event-enemies | gap-data-3 | bitflag:IsTodoChecked |
| 65611 | 別有洞天 | 50 | main | waiting-capability | instance-duty | definitions-e25d.json | bitflag:IsAcceptDirectorResult |
| 65620 | 冷若霜雪的冰神濕婆 | 50 | main | waiting-capability | instance-duty | gap-cap-2 | bitflag:IsAcceptDirectorResult |
| 65630 | 禍起沙斯塔夏 | 50 | other | waiting-capability | instance-duty | gap-unlock-1 | bitflag:IsAcceptDirectorResult |
| 65632 | 聖堂中的陷阱 | 50 | other | waiting-capability | instance-duty | definitions-e25d.json | bitflag:IsAcceptDirectorResult |
| 65893 | 滴水之恩 | 50 | other | waiting-capability | instance-duty | gap-unlock-1 | bitflag:IsAcceptDirectorResult |
| 65894 | 挑戰未知的工匠 | 50 | other | waiting-capability | instance-duty | definitions-e25d.json | bitflag:IsAcceptDirectorResult |
| 65895 | 激情與夢想 | 50 | other | waiting-capability | instance-duty | gap-unlock-1 | bitflag:IsAcceptDirectorResult |
| 65896 | 慈母手中物 | 50 | other | waiting-capability | instance-duty | definitions-e25d.json | bitflag:IsAcceptDirectorResult |
| 65902 | 前往密約之塔 | 50 | main | waiting-capability | instance-duty | definitions-e25d.json | bitflag:IsAcceptDirectorResult |
| 65905 | 迎戰尊嚴王 | 50 | main | waiting-capability | instance-duty | gap-cap-3 | bitflag:IsAcceptDirectorResult |
| 65966 | 古堡凶影 | 50 | other | waiting-capability | instance-duty | gap-unlock-1 | bitflag:IsAcceptDirectorResult |
| 65967 | 血染古神殿 | 50 | other | waiting-capability | instance-duty | definitions-e25d.json | bitflag:IsAcceptDirectorResult |
| 66632 | 邪道與正道 | 50 | job | waiting-capability | eobj-interact,quest-battle | job-SMN | bitflag:GetGimmickState |
| 67060 | 靈殿昏暗的深處 | 50 | other | waiting-capability | eobj-interact,instance-duty | gap-unlock-1 | bitflag:IsAcceptDirectorResult |
| 67061 | 夙願得償 | 50 | other | waiting-capability | instance-duty | definitions-e25d.json | bitflag:IsAcceptDirectorResult |
| 67062 | 霧過天晴破艦島 | 50 | other | waiting-capability | eobj-interact,instance-duty | gap-unlock-1 | bitflag:IsAcceptDirectorResult |
| 67115 | 復甦的上古武器（吉光） | 50 | job | waiting-capability | eobj-interact,instance-duty | definitions-e25d.json | bitflag:IsAcceptDirectorResult |
| 67225 | 飛躍極限 | 50 | job | waiting-capability | event-enemies | job-DRG | bitflag:IsTodoChecked |
| 67255 | 不淨之物 | 50 | job | waiting-capability | eobj-interact,event-enemies | gap-order-3 | bitflag:IsTodoChecked |
| 69409 | 南方堡死戰 | 50 | main | waiting-capability | instance-duty | gap-cap-2 | bitflag:IsAcceptDirectorResult |
| 69421 | 制裁之雷 | 50 | main | waiting-capability | eobj-interact,instance-duty | definitions-e25d.json | bitflag:IsAcceptDirectorResult |
| 70058 | 超越幻想，究極武器 | 50 | main | missing-data | instance-duty,quest-battle | definitions-e25d.json | bitflag:IsAcceptDirectorResult |

Shared-counter quests (no new bytes; behaviour unchanged by this capability, section 6; those with a sheet qty 0 get rule 7's Lua max): 37: 65582, 65603, 65604, 65606, 65665, 65670, 65697, 65792, 65849, 65886, 65888, 65907, 65913, 65923, 65927, 66001, 66002, 66094, 66110, 66155, 66255, 66379, 66412, 66446, 66496, 66499, 66586, 66894, 66979, 66993, 66996, 67255, 69393, 69394, 69408, 69410, 69417

## 13. Corrections after implementation (E28 build-1, 2026-12-13; the code is the reference, engineering checks only)

The spec was checked against src/Reimagined.Runs/ClientQuests.cs, QuestTradeMulti.cs, work/original-client-run/event_flow.py and
station_flow.py while implementing. Where it was wrong or incomplete:

1. Generator: `tools/story/build_quest_vars.py` (`--check`, `--stats`). Definition lookup order: playable.json, data/original-client/quests/e27-*/,
   trial/, definitions-e25d.json (the source is recorded per quest as `definitionSource`). The section 12 counts are reproduced exactly
   (group A 65 = per-target 62 + mixed 3; shared 37; single 255). Rows: 377 quests, 35 actionable per-target/mixed sequences, 10 actionable
   shared sequences, 38 refused sequences (each with its reasons).
2. Rule 8 needs its own path in Credit: a qty-0 step never reaches the `need > 1 && TodoCounter` branch (section 5 assumed it does). The
   implemented branch runs first for a key that is a table target of an actionable row (QuestVars.Rule8).
3. The legacy hand-over (ClientQuests.HandOver, deliver-item) bypasses Advance, so Seed and rule 8 are hooked there as well (66297, 65889,
   66463, 66883 deliver to three or two NPCs; before, the first hand-over ended the sequence).
4. Shared rows (hook 1 of work/e27/lanes/msq-b/FINAL/READY.md): section 6 said they keep today's rule. A shared row whose gate threshold
   equals the number of targets, whose Lua ToDo is that counter with that maximum, and whose step type has a credit path, now also advances only
   after its last distinct target (66379, 66496, 66499, 66155 seq 2 listed; 65849, 66110, 66255, 66412, 66446 not listed). Rows where the
   sheet ToDo qty already counts the targets are `status: sheet-counted` and untouched (69393 is one; section 9 test 1 "no target var" was wrong:
   its three sylphs gate on UI8AL >= 3). The front's `target_done` answers only for a nibble no other target of the row shares (shared and
   the shared part of mixed rows: the rules' already-credited refusal decides, as before).
5. Rule 3 also refuses: a target whose kind does not match the step's credit path (an NPC gate on an interact-eobj step or vice versa),
   EVENTRANGE / AETHERYTE targets (credited outside Credit), unsupported step types (attune-aetheryte, investigate, kill, enter-area,
   use-action-at-location), a Lua ToDo maximum or a sheet qty above the number of gated targets. The same checks run again at run time
   (QuestVars.Collision), so a hand-edited or synthetic row cannot break a quest.
6. Rule 5c: itemsUsed comes from the local quest records (data/story/msq/quests/<id>.json, data/story/quests/quests/<id>.json, `itemsUsed`
   local-sheet); the count is the number of NPCs that trade at that sequence when it has one item (each NpcTrade count is read from the Quest
   sheet at run time by GetNpcTradeItemInfo, not decoded: 1 per NPC, INFERRED), and each such target gets `tradeCount` 1 (the legacy hand-over
   takes it from the nibble). Rule 5c is tried after 5b.
7. trade-multi.json rows win: their seeds are copied (65856 seq 2 would be 1 by rule 5c; trade-multi says 4, kept, `ownRule` records ours).
   The rules host writes table seeds only for quests without a trade-multi row.
8. Capability gate: the token `quest-var-sync` is in both literals (event_flow.SUPPORTED_CAPABILITIES, ClientQuests.FrontServedCapabilities;
   tools/claude/check_capabilities.py passes) and is served only while OF_QUEST_VARS=1 on both ends (QuestCatalog.Served,
   event_flow.served_capabilities). Only newly registered quests carry it (66284); quests already in playable.json are not retagged.
9. Repeat scenes are played only for NPC targets; a credited event object is finished at once (66003: IsAcceptEvent is false once set, so the
   client should not even send the click, INFERRED).
10. Start lines: QuestSwitches.Names (rules host) and intro_tour.QUEST_SWITCHES (front) end with the five OF_QUEST_VARS* switches; the front
    also logs `EVENTS quest-vars switch on ...` per flow build.
11. Play-Trial.cmd sets `OF_QUEST_VARS=1` (INFERRED, comment names this spec) and `OF_QUEST_ALLOW_HANDOVER=1` (MEASURED-live, live3 item 2).
    RETALK=scene is the code default, so no line is needed. Play-Original.cmd is unchanged.
12. Not implemented (phase 2): OF_QUEST_VARS_BITFLAG / OF_QUEST_VARS_BITORDER.
13. live3.md item 2b shows the 66207 accept packet with all vars 0 although trade-multi seeds UI8CH 3 (golden and these checks show
    `000030000000`); a live check is in work/e28/live-checklist.md (L4b).
