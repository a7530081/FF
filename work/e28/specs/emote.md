# E28 spec: emote (quest emote steps, report-by-emote, emote at an event object)

Status: implementation-ready spec. Nothing implemented, nothing played. Writer: read-only spec agent, 2026-12-13.
Marks: **MEASURED-live** (owner session live3, front log line), **MEASURED-static** (exe disassembly, installed TC Lua or sheet read
here, no client run), **MEASURED** (repo source, file:line), **REF** (Sapphire / Kawari, clue only), **INFERRED**, **OPEN**.
Read: work/e28/live3.md (whole); session B front log `work/original-client-run/logs/play-1797112684-front.log` lines 86250-89142;
docs/original-client-event-packets.md §0-§5; work/event-re/{fw_start_finish,b71640}.asm and new disassembly of the local exe
(work/event-re/d.py, read-only, nothing executed); event_packets.py, event_flow.py, scene_flow.py, station_flow.py, bridge_front.py;
QuestHost.cs, ClientQuests.cs, RunService.Quests.cs; data/original-client/quests/{playable,definitions-e25d,msq-arr}.json and
scenes/69393.json; data/story/scenes/<id>.json; the readable Lua `D:/Download/nj4h96/scripts_readable/game_script/quest/...`
(read-only; cited below as `LUA-<id>:line`); Sapphire sources under work/world-evidence-pack/v2/research_completion/rewards_scripts/sources/Sapphire
(`SAP`); sibling specs hand-over-multi.md, qty0-multi-talk.md, eobj-interact.md, event-abort-cleanup.md; c5-sys-emotes FINAL/READY.md;
the R10 reference folder (only Kawari client_trigger.rs: CT 500 layout, nothing about the emote event).

---

## 0. Summary

1. **Root cause of "op 994 only for the first emote" and, most likely, of "伊達 not offered": our EventStart answers the client's emote
   request with arg 0. The client keeps the request pending, and a pending request blocks every later emote request.**
   - The client records an emote request as pending in EventFramework +0x3c88 (handler), +0x3c90 (target), +0x3c98 (type 2) and
     +0x3c9c (arg = the emote id). MEASURED-static: the candidate entry is written at 0xb63752 (`[entry+0x2c] = emote id`) and 0xb63756
     (`[entry+0x28] = 2`); 0xb639ec calls 0xb4a780, which copies handler/target/type/arg into fw+0x3c88.. (0xb4a79d-0xb4a7b3).
   - EventStart (0xb67ff0) consumes the pending request only when handler, target, type **and arg** match
     (0xb6811d / 0xb68132 / 0xb68148 / 0xb6815d). On a mismatch it builds a second event entry (0xb681d1-0xb68212). The pending slot
     stays set.
   - The emote sender exits at once while a request is pending: 0xb633f6 `cmp dword [rcx+0x3c88],0; jne 0xb63b51` (no 994). Same for
     `[rcx+0x3c78] != 0` (queue) at 0xb63403.
   - Our front answers the 994 with arg 0, because `unhandled_start_step` reads `d['arg']` while the 994 decoder stores the emote id under
     `d['emote']` (MEASURED event_flow.py:617; event_packets.py:176-177). Live: EventStart `907e110001000000110f010002000000` (type 2,
     arg 0) F86712, EventFinish `110f010002010000 00000000` F86713.
   - MEASURED-live: after F86716 the client sent **no** 766 and **no** 994 for the rest of session B (lines 86717-89780), although the owner
     emoted twice more (CT 500 F87519, F88132) and clicked 伊達 (CT 3 only, F89138). Before the emote, four Talk 766 to 諾蕾克希亞 had
     been answered with arg 0 = the Talk request's arg 0, and the client kept sending requests (F86530-F86589).
   - Pending is cleared only by a matching EventStart (0xb68195) or by the abort/clear helpers 0xb75540, 0xb667b0, 0xb6a438 and 0xb6a755
     (MEASURED-static writes 0xb75550, 0xb667c0, 0xb6a551, 0xb6a7d0). 0xb75540 is the EventStart abort path (handler not found, target
     0xE0000000, target object not found; docs §2).
   - Fix (default): EventStart and EventFinish of an emote event carry **type 2, arg = emote id** (REF SAP EventHandlers.cpp:93
     `eventStart(player, actorId, eventId, Emote, 0, emoteId)`, EventMgr.cpp:579-590; EventFinish param3 = the event's param).
   - Label: the mechanism is MEASURED-static; that it is *the* cause of the live symptom is INFERRED (strong). The Talk path's gating by
     the pending slot is INFERRED: b71640 reads fw+0x3c88 at 0xb71849, but the branch was not traced to the 766 send.
2. **Quest variables do not explain the missing 994.** 69393's IsAcceptEvent was true for 阿密希亞 and 德蕾希亞 after emote 1
   (UI8AL 1 < 3, BitFlag8 bits never set; LUA-69393:161-209). So the client would have offered them.
3. **Per-NPC flags.** IsAnnounce / IsAcceptEvent test `GetQuestBitFlag8(id, 1..3)` for ACTOR1..3 (LUA-69393:170,185,200 and
   :221,236,251). The rules never set them, so the markers stay (MEASURED-live, live3.md:114). Set the bit at credit, with the field name
   and byte/bit layout of hand-over-multi.md §1.3/§4.1 (BitFlag8 = var byte F; index k = bit `0x80 >> (k-1)`).
4. **The installed 69393 scene map is wrong.** Speaker keys put 阿密希亞 in scenes 2-4, 諾蕾克希亞 in 5-7 and 德蕾希亞 in 8-10
   (LUA-69393:52-113). scenes/69393.json maps 阿密希亞 to 5/6 by order-dp and lists 2-4 as unused. The emote route needs its own
   per-NPC table with talk-before, correct-emote and wrong-emote scenes (§6).
5. **The emote event plays a response scene and credits on its return** (REF SAP pattern: onEmote -> SceneNNNNN ->
   SceneReturn -> counter + BitFlag8 (+ seq at the last one); SAP ClsGla050.cpp onEmote/Scene00002Return/checkQuestCompletion;
   GaiUsa101.cpp onEmote: emote 11 -> scene 5, else scene 6).
6. **Hidden emote steps.** 4 2.0 MSQ reports complete by an emote whose scene holds QuestReward: 65948, 66979, 69399, 69408 seq 255
   (ToDo text 「對…做「…」的情感動作」, msq-arr.json; Lua reward in the emote scene). **65948 杳無音訊的造船師 is in playable.json with
   no closed capability; its talk interaction is mapped to complete the quest (playable.json seq 255 interactions[0] headScene 100,
   completesStep true).** That is the current adapted behaviour; the original needs 質疑. Two more steps target an event object
   (66280 張望 at a mark, 66618 祈禱 at gravestones; 65996 seq 5 also targets an EObj).

---

## 1. Evidence

### 1.1 Live (session B, stamp 1797112684, OF_QUEST_EMOTE=1; MEASURED-live)

| Front line | What |
|---|---|
| F86258 | accept: Talk 766 `feda400001000000110f010000000000` = target 0x10040dafe (伊達 1006674), handler 0x10f11 (69393) |
| F86530-F86593 | 4x Talk 766 at 諾蕾克希亞 (target 0x100117e90), each answered EventStart(type 1, arg 0) + EventFinish at once; the client kept sending |
| F86620/F86628 | op 492 `0400000070020000` then `0000000070020000` (before the first 994; also near every emote later) |
| F86703-F86705 | CT 500 `f4010000 0b000000 00000000 00000000 00000000 70020000 907e1100 01000000` -> emote 11, +0x14 = 0x270, target 0x100117e90; front ActorControlTarget 791 cat 290 {11, 0, 0} |
| F86709-F86711 | **op 994** `907e1100 01000000 110f0100 0b00 0000` = target 0x100117e90, handler 0x10f11, emote u16 11 at +0xc, u16 0 at +0xe |
| F86712 | EventStart 721 `907e110001000000 110f0100 02 00 0000` (+0x10 arg 0; log truncates the last 8 bytes, they are zero by construction event_packets.py:75-79) |
| F86713 / F86715 | EventFinish 177 `110f0100 02 01 0000 00000000`; Conditions 792 byte0 0 |
| F86716-F86717 | `unhandled-event handler 0x10f11 kind Emote? type 2 ... started and finished at once`; `UNHANDLED client op=994` |
| F86722 (rules) | `quests: emote 11 at 1000576 -> quest 69393 seq 1` (credited from CT 500, before / independent of 994); UpdateQuest `01000000 110f0100 02000000 00000100` = slot 1, quest 0x0f11, seq 1, acceptJob 2, var A = 0x01 |
| F87519-F87531 | CT 500 at 0x100145445 (阿密希亞, Level row 1332293); no 994; credited from CT 500; var A = 0x02 |
| F88132-F88144 | CT 500 at 0x100117e9b (德蕾希亞, Level row 1146523); no 994; credited; UpdateQuest seq 0xff, vars 0 |
| F87357 | repeat at 諾蕾克希亞: no credit (distinct-NPC rule) |
| F89138 | clicking 伊達: CT 3 `03000000 feda4000 01000000...` only; no 766 |
| 86717-89780 | no 766, 994 or EventStart at all |

- MEASURED-live: the CT 500 / 994 target is (Level row id, type 1): 0x117e90 = 1146512, 0x145445 = 1332293, 0x117e9b = 1146523 are the
  `levelRow` values of the three NPCs in playable.json 69393 seq 1. station_flow.py:617 ("seen live only with no target") is stale.
- Rendered (owner, live3.md:111): count 1/3..3/3 works; markers stay; no NPC reaction; journal 「向伊達報告」 checked and green marker
  over 伊達; click on 伊達 does nothing.
- Op 492 is not an emote carrier (it appears before the first 994, F86620, and around talks). Meaning OPEN.

### 1.2 Client exe (MEASURED-static; build 2026.11.05, RVAs; work/event-re/d.py over the read-only copy)

| RVA | Fact |
|---|---|
| 0xb633a0 | emote-event sender. rcx = EventFramework, rdx = target object, r8w = emote id (stored at [rsp+0x40], 0xb633cf) |
| 0xb633e9-0xb63419 | early exit (no 994) if global 0x2729068 != 0, **fw+0x3c88 != 0 (pending request)**, fw+0x3c78 != 0 (queue) or fw+0x4208 > 0 |
| 0xb636df-0xb636f2 | for each candidate handler of the target: vfunc +0x720(handler, target, r9b = **2**, [rsp+0x20] = emote id) |
| 0xb63720-0xb6375b | accepted candidate -> table 0x2728c50 + n*32: +0x20 handler ptr, +0x28 type 2, +0x2c emote id, +0x30 0x100, +0x34 -1 |
| 0xb63978 / 0xb63889 | reads arg (0x2728c7c) and type (0x2728c78) of the chosen entry |
| 0xb639ec -> 0xb4a780 | stores the pending request: fw+0x3c88 handler, +0x3c90 target, +0x3c98 type, +0x3c9c arg |
| 0xb63ae3-0xb63b14 | 994 payload: +0 target u64 (vfunc +8), +8 handler u32, +0xc emote u16 (from [rsp+0x40]); opcode 0x3e2, size 0x20 incl. header |
| 0xb63aa2-0xb63ac0 | client-local branch (handler flag bit 2): starts the event itself via 0xb67ff0, sends nothing |
| 0xb67ff0 | EventStart: edx handler, r8 target, r9b type, [rsp+0x130] arg; pending consumed only on full match 0xb6811d-0xb6815d, cleared 0xb68195-0xb681c5 |
| 0xb68893-0xb688a3 | EventFinish matches handler, type and arg (docs §0.1) |
| 0xb6c94b-0xb6c9cd | talk-selector setup: same table, type **1**, arg = ebp, then 0xb71640 (Talk 766) |
| 0xb71849 | Talk path reads fw+0x3c88 (gating not traced: INFERRED) |

### 1.3 Client Lua (MEASURED-static; readable decode, nothing executed)

69393 輕快的問候 (`game_script/quest/038/xxausa103_03857.txt`, defines from data/story/scenes/69393.json):
ACTOR0 1006674 伊達, ACTOR1 1000563 阿密希亞, ACTOR2 1000576 諾蕾克希亞, ACTOR3 1000587 德蕾希亞.

| Lua | Fact |
|---|---|
| :161-209 IsAcceptEvent(a0..a4) | SEQ_1 only. ACTORn: false if `3 <= UI8AL`, else `not BitFlag8(n)` (n = 1, 2, 3). Every other actor and every other seq (SEQ_FINISH included): false. a4 is not read |
| :212-261 IsAnnounce | identical rule (marker) |
| :263-277 GetTodoArgs | ToDo 0 = (UI8AL, 3); ToDo 1 = (UI8AL, 0) |
| :127-147 IsTodoChecked | ToDo 0 checked when `UI8AL >= 3`; ToDo 1 never |
| :52-113 | scenes 2/3/4 AMEEXIA, 5/6/7 KNOLEXIA, 8/9/10 DELLEXIA (one Talk each, see §6.1) |
| :115-125 | scene 11 YDA, QuestReward / QuestCompleted |

- data/story/scenes/69393.json `hooks.IsAcceptEvent` drops the BitFlag8 test (shows `return true`); the bytecode constants confirm it
  (prototype 0/1/1 calls GetQuestBitFlag8 with constants 1, 2, 3). Read flags from the readable Lua, not from that JSON (same note as
  hand-over-multi.md:84).
- Whether vfunc +0x720 is the Lua IsAcceptEvent, and whether IsAcceptEvent gates ordinary sheet-listener talks, is OPEN.
  Counter-evidence that it does not gate everything: 69408's IsAcceptEvent also returns false for every actor at SEQ_FINISH
  (LUA-69408:299-412 IsAcceptEvent, :414- IsAnnounce), yet its report needs an event at 艾德爾斯坦 (scene 25 holds QuestReward, LUA-69408:224-245). 66207's Lua has an
  explicit SEQ_FINISH ACTOR0 true (LUA-W025:213-215) and its report worked live. So 伊達 at seq 255 keeps one competing cause (§10 O2).

### 1.4 Reference (REF, clue only)

- SAP `world/Network/Handlers/EventHandlers.cpp:71-104` eventHandlerEmote: `eventStart(.., Emote, 0, emoteId)`, script onEmote, then
  `checkEvent` = finish with result 1 if no scene was played (EventMgr.cpp:498-505).
- SAP `common/Network/PacketDef/Zone/ClientZoneDef.h:309-315` FFXIVIpcEventHandlerEmote {u64 actorId, u32 eventId, u16 emoteId}:
  same as the measured 994.
- SAP `common/Common.h:716-790`, `world/Quest/Quest.cpp:20-24, 312-319`: BitFlag8 = 6th var byte, index k = `1 << (8-k)`.
- SAP quest patterns: ClsGla050 (65792) onEmote per actor, Scene00002Return `checkQuestCompletion; setBitFlag8(1, true)`, at count 4:
  clear UI8AL and BitFlag8(1..4), setSeq(Seq2). GaiUsa101 (66251) emote 11 -> scene 5 (return: setSeq(SeqFinish)), other emote -> 6.
  ManFst407 (66057) / GaiUsc605 (66541): right emote -> scene, wrong emote -> the next scene.
- SAP sends an EventNotice for each count. No TC 7.3 opcode for it is known locally: OPEN, specify **no packet** (as hand-over-multi.md §2).
- Kawari (R10 `modules/tw_protocol/source/kawari/core/src/ipc/zone/client/client_trigger.rs:218-228`): CT 500 {emote u32, pad 4,
  hide_text u32}; matches F86703. Kawari has no emote event handler.

---

## 2. Packets (payload after the 0x10 IPC header)

### 2.1 Client -> server

| Op | Size | Layout | Mark |
|---|---|---|---|
| 119 ClientTrigger cmd 500 | 32 | +0 u32 0x1f4, +4 emote u32, +8 u32 0, +0xc u32 hide_text?, +0x10 u32 0, +0x14 u32 (0x270 live, OPEN), +0x18 target u64 (Level row, type 1 for a client-placed NPC) | MEASURED-live F86703 |
| 994 emote event request | 16 | +0 target u64, +8 handler u32, +0xc emote u16, +0xe u16 0 | MEASURED-live F86709, MEASURED-static 0xb63ae3 |
| 710 family EventReturn | 16+ | {handler, scene u16, status u8, count u8, params}; quest handlers append a 2-dword tail (event_flow.py strips it) | MEASURED |
| 766 Talk | 16 | {target u64, handler, 0} | MEASURED |

### 2.2 Server -> client (unchanged layouts; new values in bold)

| Op | Layout (event_packets.py) | Emote event values |
|---|---|---|
| 791 ActorControlTarget cat 290 | {emote, 0, flags, 0}, target = CT target | unchanged (bridge_front.py:2073), MEASURED-live that the emote plays |
| 721 EventStart (24) | +0 target u64, +8 handler, +0xc type u8, +0xd flags u8, +0x10 arg u32 (:75-79) | target = the 994 target, handler = 994 handler, **type 2, arg = emote id** |
| 502 family EventPlay | +0 target, +8 handler, +0xc scene u16, +0x10 flags u64, +0x18 count, +0x1c params (:82-92) | response scene from §6; flags as SceneRun / sft table today; params none |
| 718 UpdateQuest (24) | +0 slot, +4 entry (+0xa..+0xf vars A..F) (:266-274) | after the credit: var A low nibble = count (UI8AL); **var F |= 0x80 >> (k-1)** for the NPC's BitFlag8 k |
| 177 EventFinish (16) | +0 handler, +4 type u8, +5 result u8, +8 arg u32 (:95-99) | **type 2, result 1, arg = emote id** (echo of the start) |
| 792 Conditions | as today after EventFinish | unchanged |

Example, 69393, first emote at 諾蕾克希亞 (expected bytes, nothing measured):
EventStart `907e110001000000 110f0100 02 00 0000 0b000000 00000000`; EventPlay scene 6; on its return quest-op emote; UpdateQuest
entry vars `01 00 00 00 00 40` (A = 0x01, F = 0x40 for BitFlag8(2)); EventFinish `110f0100 02 01 0000 0b000000 00000000`.

Log: zone_c truncates the dump; add the `QUESTVARS` line of hand-over-multi.md §3.4 (same format) so var byte F is visible.

---

## 3. Front design (work/original-client-run)

### 3.1 Switches (read on every call; unset = today, byte for byte)

| Switch | Values | Default in Play-Trial.cmd | Meaning |
|---|---|---|---|
| `OF_QUEST_EMOTE` | `1` | `1` (already) | existing: CT 500 target -> ENpcBase id; waives the `emote` capability for allow-listed quests |
| `OF_QUEST_EMOTE_ARG` | `emote` / `zero` | `emote` | arg of EventStart/EventFinish for **every** 994 answer (safety net included). `zero` = today's arg 0 |
| `OF_QUEST_EMOTE_CREDIT` | `event` / `ct500` / `event+ct500` | `event` | who credits: the 994 event's response-scene return (quest-op emote); `ct500` = today's CT 500 -> `emote` message; `event+ct500` = event, plus a CT 500 fallback when no 994 follows within 1.5 s |
| `OF_QUEST_EMOTE_SCENES` | `table` / `none` | `table` | `table` = play the §6 response scene; `none` = no scene (start+finish at once with the correct arg) and credit at once |
| `OF_QUEST_EMOTE_FLAGS` | `bitflag` / `off` | `bitflag` | rules write BitFlag8 at a credit (§4.2). Shares the parse rule of `OF_QUEST_TRADE_FLAGS` but is its own variable |
| `OF_QUEST_EMOTE_REPORT` | `emote` / `talk` | `emote` | report-by-emote steps (§6.3): `emote` = talk plays the talk-before scene, the emote plays the reward scene; `talk` = today (talk completes) |
| `OF_QUEST_EMOTE_EOBJ` | `1` | off | emote at a quest EObj target (§5.4); needs `OF_QUEST_EOBJ=1` |

`OF_QUEST_EMOTE_ARG=emote` alone is safe to turn on everywhere (it only changes a value the client compares). It is the fix for the
stuck request. All others are INFERRED variants.

### 3.2 Code changes by hook

1. event_packets.py:176-177 `decode_client` 994: also set `d['arg'] = d['emote']` (keep `emote`).
2. event_flow.py:607-631 `unhandled_start_step`: for `Emote?` take `arg = d.get('emote', 0)` when `OF_QUEST_EMOTE_ARG != 'zero'`; note
   `emote-arg %d (OF_QUEST_EMOTE_ARG)`. Same for the open-handler branch at :1278-1281.
3. event_flow.py:1272 `on_client`: before the safety net, `if k == 'Emote?' and stn is not None and stn.on('emote'): r = stn.on_emote_event(self, d)`;
   if `r` is not None return it (the existing C4 EObj carrier route keeps its place before it).
4. station_flow.py new `on_emote_event(flow, d)` (state machine §5): resolve target with `flow.table.resolve_target` (+ the type-1 form
   used by `emote_target`, :623); build `Session('Quest', handler, target, ev_type=2, arg=emote)`; `flow._start`; choose the role via
   `emote_table.lookup(quest, seq, npc)`; play via `flow._scene_begin(s, step, it, 'use-emote')` with a synthetic interaction
   `{sequence, actor:{id}, playPlan:[{scene}], scenes:[...from scenes/<id>.json by scene number], completesStep}`.
5. station_flow.py `rewrite_rules` (:524-536): when `s.ctx.get('emote')` is set, a completing `quest-op talk` becomes
   `quest-op emote {questId, seq, npc, emote}`. Reward ops (`complete`) pass unchanged.
6. event_flow.py `_scene_apply` (:714): call `stn.rewrite_rules` also when `s.ctx.get('emote') is not None`.
7. bridge_front.py:2074-2075 CT 500: send the `emote` rules message only when `OF_QUEST_EMOTE_CREDIT` is `ct500` (today) or, for
   `event+ct500`, from the fallback timer (§5 E5). With `event`, log `EMOTE ct500 emote %d target %#x (credit waits for 994)` and send
   `emote` with `target=None` so QuestHost.LastEmote still updates but nothing is credited (QuestHost.cs:208 returns on a non-numeric target).
8. event_flow talk route: for a quest NPC listed in the emote table at the current seq, a Talk 766 plays the table's `talk` scene
   (non-completing) instead of the scene-map interaction (the 69393 map is wrong, §0.4). Hook: `pick_interaction` override in
   station_flow when `stn.on('emote')`.
9. New module `emote_table.py`: loads data/original-client/quests/emote-steps.json (§6), validates, `lookup(qid, seq, npc|eobj)`.
10. station_flow.py:617 docstring: target form is MEASURED-live (Level row, type 1).

### 3.3 Logging (needed for the next live session)

- `EMOTE event quest %d seq %d npc %d %s emote %d -> role %s scene %s (arg %d)`
- `EMOTE credit quest %d npc %d -> count %d/%d bitflag %s` (from the quest-update entry)
- `EMOTE pending? ct500 emote %d target %#x without 994 after 1.5 s` (always logged when a CT 500 hits an emote-table target, whatever
  the credit mode; this is the live test for the root cause)
- `QUESTVARS ...` (hand-over-multi.md §3.4).

---

## 4. Rules-host design (src/Reimagined.Runs, src/Reimagined.OriginalFront)

### 4.1 Protocol

- No new op. `quest-op emote {questId, npc, emote}` exists (QuestHost.cs:111 -> RunService.QuestEmote:123-131 -> QuestRules.Emote
  ClientQuests.cs:433-442). The front now sends it with a ctx from the scene return, so a refusal ends the event with result 0
  (`_scene_rules_answer`, event_flow.py:735-741).
- New optional field `eobj` (int) on the same op for §5.4; `npc` may then be 0.
- QuestHost.OnEmote (:203-219) stays for `ct500` mode.

### 4.2 QuestRules.Emote changes (ClientQuests.cs:433-442)

```csharp
public (bool Ok, string? Reason, QuestEntry? Entry) Emote(ClientQuestLog log, QuestDef q, int npc, int emote, int eobj = 0)
{
    if (!log.Active.TryGetValue(q.Id, out var p)) return (false, "not-active", null);
    var st = q.Step(p.Seq);
    if (st is null || st.Type != "use-emote") return (false, "not-an-emote-step", null);
    var key = eobj > 0 ? EobjKey(eobj) : npc;                  // EObj key in its own range (eobj-interact.md §4.4 convention)
    if (eobj > 0 ? !st.TargetEobjs.Contains(eobj) : !st.TargetNpcs.Contains(npc)) return (false, eobj > 0 ? "wrong-eobj" : "wrong-npc", null);
    if (st.EmoteIds.Count == 0) return (false, "no-emote-data", null);
    if (!st.EmoteIds.Contains(emote)) return (false, "wrong-emote", null);
    int need = EmoteNeed(st);                                  // see below
    if (EmoteFlags.On && st.EmoteFlag(key) is int k)          // BitFlag8 k from emote-steps.json, 1..8
        SetBitFlag8(p, k);                                     // before Credit, so the not-last credit carries it; Advance clears it
    return Credit(q, p, st, key, need);
}
```

- `EmoteNeed(st)`: `st.EmoteNeed ?? Math.Min(Math.Max(st.Qty, st.CounterMax), Math.Max(1, targets))`. `EmoteNeed` comes from
  emote-steps.json (`need`, from the Lua `N <= UI8xx` constant). This fixes 66057 seq 2 (sheet qty 0, counterMax 3), which
  qty0-multi-talk.md:244 left to this spec. Today: `Math.Min(st.Qty, ...)` = 0 -> ends at the first NPC.
- `SetBitFlag8(p, k)`: `var nib = k <= 4 ? "UI8FH" : "UI8FL"; p.Counters[nib] |= 8 >> ((k-1) % 4);`, the same code as
  hand-over-multi.md §4.1. If qty0-multi-talk's `Flags8` field lands first, write that field instead; the bytes are identical (var F).
  The loader rejects a step whose ToDo counter or another flag uses the same nibble.
- `Credit` must not reject the flag write on a repeat. `already-credited` returns before the write (move the flag write after the
  `Credited.Add` check in Credit, or test `p.Credited` first).
- At the last credit `Advance` clears counters and flags (ClientQuests.cs:423-428). This matches SAP checkQuestCompletion. IsTodoChecked
  at seq 255 then reads UI8AL = 0 (ToDo 0 unchecked). The owner saw ToDo 1 checked at seq 255 (live3.md:111), so the journal is fine.
  A variant that keeps UI8AL at need is not specified, because the evidence is the owner's screen.
- `EmoteFlags.On` = `OF_QUEST_EMOTE_FLAGS == "bitflag"` (read per call).
- Report-by-emote (§6.3) needs no rules change. The reward scene's return sends `quest-op complete` (scene_flow.py:235), validated by
  QuestComplete at seq 255 as today. The front checks the emote id before it chooses the reward scene.

### 4.3 Model / loader

- `QuestStepDef` gains `int? EmoteNeed`, `IReadOnlyDictionary<long,int> EmoteFlags` (key npc or EObj key -> BitFlag8) and
  `IReadOnlyList<int> CounterMaxes` if the loader does not keep counterMax already (it does not; qty0-multi-talk.md:13).
- Source: data/original-client/quests/emote-steps.json merged by quest id and seq at catalogue load. Mismatch with the definition
  (NPC not in targetEnpc, emote not in emoteIds) is `InvalidDataException`.
- Capability serving follows the shared rule of the other E28 specs: `emote` is waived for quests whose every emote step has an
  emote-steps.json row, when `OF_QUEST_EMOTE=1` (station_flow.apply :238-240 already unblocks use-emote steps; extend `apply` to also
  require the table row, else log `STATION quest %d stays closed: emote step %d has no emote-steps.json row`).

### 4.4 Persistence

Nothing new: flags live in `Counters` (UI8FH/UI8FL), already persisted and in `VarBytes` (ClientQuests.cs:291-301).

---

## 5. State machine (front; one 994)

```
E0 idle
 CT500(emote e, target T)            -> ACT 290 echo (always). credit mode ct500: rules `emote` (today). event+ct500: arm fallback(T, e, 1.5 s).
                                        Log EMOTE pending? if T is an emote-table target and no 994 follows in 1.5 s.
 994(T, H, e)
   H not Quest (H>>16 != 1), quest inactive, no plan, or (quest, seq, target) not in the emote table
                                     -> EventStart(T, H, 2, arg e) + EventFinish(H, 2, 1, arg e)          [safety net, fixed arg]
   else role = 'emote' if e in step.emoteIds else 'wrong'
     scene = table[quest][seq][target][role]
     scene missing (wrong-emote scene unknown or 'none')
                                     -> EventStart(.., 2, e) + EventFinish(.., 2, 1, e)                    [no credit]
     OF_QUEST_EMOTE_SCENES=none and role 'emote'
                                     -> EventStart; rules quest-op emote (ctx) -> UpdateQuest -> EventFinish  (E3 directly)
     -> E1: EventStart(T, H, 2, arg e); EventPlay(T, H, scene)        (Session ev_type 2, arg e; waiting 'return')
E1 waiting for the scene return
   710 return status != 0            -> EventFinish result 0 (existing abort path)                          [no credit]
   710 return, role 'wrong'          -> EventFinish(H, 2, 1, e)
   710 return, role 'emote', use-emote step
                                     -> E2: quest-op emote {questId, seq, npc|eobj, emote} (ctx); waiting 'rules'
   710 return, role 'reward' (report-by-emote) -> SceneRun reward path: quest-op complete {choice} -> 419 + list update -> EventFinish
E2 waiting for the rules
   accepted                          -> UpdateQuest (mirror) [+ QuestTracker as today] -> EventFinish(H, 2, 1, e) -> E0
   refused / 5 s timeout             -> EventFinish(H, 2, 0, e) -> E0 (existing expire path)
766 Talk at an emote-table NPC at its seq -> table 'talk' scene, non-completing (EventStart type 1, arg 0, as today)
fallback timer fires (event+ct500)  -> rules `emote` {target = ENpcBase id} (today's path) and log `EMOTE fallback credit`
```

Rules invariants: one credit per NPC per step (Credited set), the last credit advances the seq, flags are cleared at the advance.
A second 994 at a credited NPC (only if the client still accepts it, i.e. flags off) plays the emote scene again and the rules answer
`already-credited` -> finish result 0. That is harmless.

### 5.4 Emote at an event object (OF_QUEST_EMOTE_EOBJ=1, needs OF_QUEST_EOBJ=1; INFERRED)

- The 994 target is the EObj's (layout id, type 1) (INFERRED, the NPC form; eobj_probe C4 logs it). Resolve with `resolve_eobj`.
- Same machine with key `eobj`. Steps: 65996 seq 5 (跳舞 at an EObj, ToDo 「對愚者瀑布的〔…〕做「跳舞」的情感動作」),
  66280 seq 1 (張望 22 at 「風精靈暫留地東邊的印記」, step type `unknown` in msq-arr.json), 66618 seq 1/5 (祈禱 58 at
  gravestones, typed interact-eobj). The EObj ids and their response scenes come from the Lua (`a3 == a0.EOBJECTn`) through the
  generator. If a row is missing, the step stays closed.
- If the client sends nothing for an EObj emote, OPEN; the TEST AID `select` carrier (station_flow C7) is the measured fallback for
  objects and may route to the same machine with emote = the step's first emote id (`OF_QUEST_EOBJ_CARRIER=select`, test only).

---

## 6. Quest-definition data: data/original-client/quests/emote-steps.json (new, generated)

Generator: `work/e28/tools/build_emote_steps.py` (new). Inputs, all read-only: readable Lua
`D:/Download/nj4h96/scripts_readable/game_script/quest/<dir>/<native>.txt` (copy results only; short reads, no locks; per the nj4h96
rule), data/story/scenes/<id>.json (`defines` actor -> ENpcBase), the Emote sheet (names verbatim: 11 跳舞, 12 質疑, 22 張望,
23 展示, 30 激勵, 35 安撫, 41 歡迎, 58 祈禱, 59 帝國式軍禮; `client_tables/sheets/emote_tc.jsonl.gz`), the definition files.

Schema:

```json
{ "schema": "e28-emote-steps/1", "generatedBy": "work/e28/tools/build_emote_steps.py",
  "quests": [ { "questId": 69393, "name": "輕快的問候", "source": "game_script/quest/038/xxausa103_03857",
    "steps": [ { "seq": 1, "kind": "use-emote", "emoteIds": [11], "need": 3, "counter": "UI8AL",
      "targets": [ { "enpcBaseId": 1000563, "name": "阿密希亞", "define": "ACTOR1", "bitFlag8": 1,
                     "scenes": { "talk": 2, "emote": 3, "wrong": 4 }, "roleEvidence": "INFERRED text+timeline" }, ... ],
      "evidence": { "flags": "LUA-69393:161-209", "need": "LUA-69393:166 (3 <= UI8AL)", "scenes": "LUA-69393:52-113" } } ] } ] }
```

- `kind`: `use-emote` or `report-emote` (seq 255, the emote scene holds QuestReward).
- `bitFlag8`: from the IsAcceptEvent branch `a3 == a0.ACTORn` -> `GetQuestBitFlag8(r, k)`. Absent when the Lua has no IsAcceptEvent
  (66251, 65948, 69399) or the branch has no flag.
- `need`: the constant of `N <= GetQuestUI8xx` in that branch, else the ToDo max of GetTodoArgs, else 1.
- `scenes.emote` / `scenes.wrong`: from defines `SEQ_n_ACTORm_EMOTEOK` / `_EMOTENO` when present (MEASURED-static, e.g. 65948);
  else from the REF SAP onEmote (when present for the same quest id); else INFERRED from the Talk text and timeline (the talk-before
  line asks for the 「greeting」 / emote; the correct-emote line thanks; the wrong-emote line is puzzled, TROUBLE timeline).
  `roleEvidence` records which rule applied. A target without an `emote` scene is not written (step stays closed).
- The generator asserts: every target in the definition's targetEnpc; distinct bitFlag8 per step; nibble UI8FH/UI8FL not used by the
  step's counter; emote names match the ToDo text 「…」 verbatim.

### 6.1 Rows (values for the implementer to check against the generator output)

69393 輕快的問候 seq 1, emote 11 跳舞, need 3, counter UI8AL (MEASURED-static flags/need; roles INFERRED):

| ENpcBase | Name | Define | BitFlag8 | talk | emote | wrong | Text basis (LUA-69393) |
|---|---|---|---|---|---|---|---|
| 1000563 | 阿密希亞 | ACTOR1 | 1 | 2 | 3 | 4 | 2 BYEBYE 「…我是不會教給連「問候」…」 (:56); 3 TALK1 「也請你多指教呼啾」 (:63); 4 TROUBLE 「……這是在做什麼呼啾？」 (:70) |
| 1000576 | 諾蕾克希亞 | ACTOR2 | 2 | 7 | 6 | 5 | 7 BYEBYE 「…不會給連「問候」都不會的人類的」 (:91); 6 JOY_BIG 「請多指教呼啾」 (:84); 5 TALK1 「啊，這個不是食物呼啾」 (:77) |
| 1000587 | 德蕾希亞 | ACTOR3 | 3 | 8 | 9 | 10 | 8 TALK1 「…不能和連「問候」都不會的「人類」有深交」 (:98); 9 JOY_BIG 「也請你多指教呼啾」 (:105); 10 TROUBLE 「……這是什麼儀式的動作嗎呼啾？」 (:112) |

Report seq 255: Talk at 1006674 伊達 scene 11 (unchanged, structure). The installed scenes/69393.json seq-1 interactions (5..10 by order)
must not be used for these NPCs while the table is on (§3.2 item 8).

66251 初次接觸 seq 3, emote 11, need 1, target 1000580 科姆希奧 (ACTOR2), no IsAcceptEvent in the Lua (no flag): talk 4 (「……你有什麼事呼啾？」, LUA `007/gaiusa101_00715.txt`:108),
emote 5 (「你居然會我們的問候方式呼啾？」, :116), wrong 6 (「連「跳舞」都不會的話」, :124); scene 3 (:101) is the earlier-seq look-away line. REF SAP GaiUsa101 onEmote 11 -> 5, else 6 agrees.
Seq 255 report scene 7/8 (NpcTrade, hand-over served) and 9 (reward), unchanged.

69408 士氣如火 seq 2, emote 30 激勵, need 3, counter UI8AL, flags ACTOR7 1006648 不滅隊一等鬥兵 -> 1, ACTOR8 1006649 不滅隊上等鬥兵 -> 2,
ACTOR9 1006650 不滅隊二等鬥兵 -> 3 (LUA-69408:348/363/378; seq 1 also flags ACTOR1 勞班 with BitFlag8(1), :308, a talk step). Scenes by speaker ENPC1/2/3 = 9-11 / 12-14 / 15-17. Emote scenes 10, 13, 16
(thanks lines). Talk = 11, 14, 17 (「誰來激勵一下我」, 「能不能請你激勵一下我」, 「只要你激勵我一下」). Wrong = 9, 12, 15. ENPCn -> ACTOR(6+n)
by order is INFERRED; the generator must confirm it from the scene's `TurnTo` target or mark the row INFERRED.
Seq 255 **report-emote** at 1006646 艾德爾斯坦 (ACTOR10), emote 30: talk 24 (「請激勵我……」, :219), emote 25 (QuestReward, LUA-69408:224-245),
wrong: none known (scene 26 is the after line). Definition today: `report` talk scene 25 completes (definitions-e25d.json).

65948 杳無音訊的造船師 seq 255 **report-emote** at 1002274 哈爾德布羅達 (ACTOR1), emote 12 質疑: talk 1 (「咦？難道說，你在瞪我？」, LUA `004/subsea115_00412.txt`:39), emote 100 =
define `SEQ_1_ACTOR1_EMOTEOK` (QuestReward), wrong 99 = `SEQ_1_ACTOR1_EMOTENO` (empty body: play it, the client returns at once, or
finish with no scene) (MEASURED-static defines, data/story/scenes/65948.json). Today playable.json completes it by talk (scene 100).

66979 追查難民暴動的原因 seq 255 report-emote, emote 35 安撫 at the 顫抖的男人 (speaker TREMBLEMAN01443): emote 16 (reward), wrong 17,
talk 10/13/15 (by seq, generator; roles from the summary of an earlier read, re-check). 69399 浮村怪事 seq 255 report-emote, emote 35 at 梅德羅德: emote 5 (reward),
talk 3/4/6, wrong none (roles from an earlier read, re-check). Both are INFERRED rows to be produced by the generator;
the ENpcBase ids come from msq-arr.json seq-255 targetEnpc (not re-read here).

Other steps (generator output; not hand-checked here): 65792 seq 1 (4 NPCs, 展示 23, flags 1-4 LUA-65792:594-654) and seq 2
(1004222 法爾莫爾); 65996 seq 5 (EObj), 8, 9; 66002 seq 1 (1002640 賽弗林, 質疑 12, flag 1); 66057 seq 2 (3 NPCs, 帝國式軍禮 59,
counter UI8AH, need 3, flags from LUA-66057:883-947) and seq 3; 66476 seq 3 (1006468 普呂妮亞, 質疑); 66540 seq 1 (1006709
帝國軍百夫長, 59; also requires the imperial gear worn, REF SAP checkRequiredItems in ManFst407, and the 帝國式軍禮 unlock: Emote 59 has a
nonzero UnlockLink, c5-sys-emotes READY.md); 66541 seq 9 (1006561 魔導裝甲, 歡迎 41; SAP: 41 -> scene 42, else 43).

---

## 7. Variants (each a one-line switch in Play-Trial.cmd; Play-Original.cmd unchanged)

| Question | Default (trial) | Alternative | Evidence for the default |
|---|---|---|---|
| EventStart/EventFinish arg of an emote event | `OF_QUEST_EMOTE_ARG=emote` | `zero` (today) | MEASURED-static match rule 0xb6815d + pending store 0xb63752/0xb4a780; REF SAP |
| Who credits | `OF_QUEST_EMOTE_CREDIT=event` | `ct500` (today, MEASURED-live counting works), `event+ct500` | REF SAP credit at scene return; the client only sends 994 where IsAcceptEvent accepts |
| Response scene | `OF_QUEST_EMOTE_SCENES=table` | `none` | Lua has one scene per role; owner noted the missing reaction (live3.md:111) |
| Per-NPC flags | `OF_QUEST_EMOTE_FLAGS=bitflag` | `off` | MEASURED-static IsAnnounce/IsAcceptEvent; byte/bit layout REF SAP (INFERRED for TC) |
| Report by emote | `OF_QUEST_EMOTE_REPORT=emote` | `talk` (today for 65948) | ToDo text (client-sheet) + reward in the emote scene (Lua) |
| Emote at an EObj | off | `OF_QUEST_EMOTE_EOBJ=1` | target form INFERRED, nothing live |

---

## 8. Offline tests to write (no client; ephemeral loopback ports; temp save dirs; never state/original-client or careers.json)

Front (python, test_emote_flow.py, pure EventFlow with a fake rules answerer like test_trade_multi.py):
1. Decode: 994 `907e110001000000110f01000b000000` -> target 0x100117e90, handler 0x10f11, emote 11, arg 11.
2. Safety net with `OF_QUEST_EMOTE_ARG` unset/`zero`: EventStart bytes equal F86712 (arg 0); with `emote`: +0x10 = 11 and EventFinish
   +8 = 11; type byte 2 in both.
3. Full run 69393 with the table: accept -> 994 at 諾蕾克希亞 emote 11 -> EventStart(type 2, arg 11) + EventPlay scene 6 -> return ->
   one `quest-op emote {questId 69393, npc 1000576, emote 11}` with ctx -> answer accepted -> UpdateQuest, then EventFinish(arg 11).
   No EventFinish before the rules answer.
4. Wrong emote (emote 12) at 阿密希亞 -> scene 4, no rules op, finish arg 12.
5. Talk 766 at 德蕾希亞 at seq 1 -> scene 8 (not scene 9/10 of the order-dp map), no rules op.
6. Credit mode `event`: CT 500 sends no crediting `emote` message (target None). `ct500`: today's message. `event+ct500`: no 994 within
   the timer -> one fallback message; 994 within the timer -> none.
7. Refusal (`already-credited`) -> EventFinish result 0, arg echoed.
8. 65948 with `OF_QUEST_EMOTE_REPORT=emote`: talk -> scene 1, no complete; 994 emote 12 -> scene 100 -> quest-op complete; emote 11 ->
   scene 99 or finish, no op. With `talk`: today's behaviour (scene 100 on talk).
9. Every switch unset: byte-identical packets to today for the live3 inputs (replay F86530-F88144 inputs).
10. `EMOTE pending?` line is logged for a CT 500 at a table target with no 994.

Rules (C#, Server.Checks style, temp RunService store):
11. 69393: three emotes at three NPCs -> counts 1, 2 then seq 255. With flags on, vars byte F = 0x80, 0xC0 after the first two (in
    either order: 0x80|0x40 etc.), then 0 at seq 255. Off: byte F stays 0 (today).
12. Repeat at a credited NPC -> `already-credited`, byte F unchanged.
13. 66057 seq 2 with need from emote-steps.json (3): no advance after the first NPC (today: advance = the bug).
14. Loader: a row whose NPC is not in targetEnpc, a duplicate bitFlag8 or a nibble clash -> InvalidDataException.
15. EObj key: Emote(.., npc 0, emote, eobj) credits only a listed EObj and never collides with an NPC key.

Data (python): generator reproduces §6.1 rows for 69393, 66251, 65948; names verbatim against ENpcResident and the Emote sheet;
`tools/job_audit/check_enemy_names.py` is not affected (no spawn change).

Suite: `sh work/e14/run-suites.sh work/e28/w-emote fast` after the change.

---

## 9. Live-checklist lines (implementer appends to work/e28/live-checklist.md)

- emote ARG: 69393, /dance at 諾蕾克希亞 then at 阿密希亞: front log must show **two** `op=994` lines (root cause test). If only one, the arg fix did not unstick the request: report the `EMOTE pending?` lines (`OF_QUEST_EMOTE_ARG=zero` restores today's bytes for comparison).
- emote report: after the third emote, click 伊達: a Talk 766 must arrive and scene 11 play. If CT 3 only, the competing cause (IsAcceptEvent at SEQ_FINISH) is live: note it; alternative `OF_QUEST_EOBJ_CARRIER=select`-style server start (TEST AID) to finish the quest.
- emote scene: each NPC plays a reaction (scenes 3 / 6 / 9 for the right emote, 4 / 5 / 10 for a wrong one). Wrong text or no reaction -> `OF_QUEST_EMOTE_SCENES=none`.
- emote flags: the marker over a credited NPC disappears after its emote (BitFlag8). If it stays, `QUESTVARS` must show byte F; if F is set and the marker stays, the bit order is wrong: report (no switch; layout OPEN).
- emote credit: count shows only after the reaction scene (event mode). If the count never moves, `OF_QUEST_EMOTE_CREDIT=ct500` (MEASURED-live counting).
- emote talk-before: talking to 德蕾希亞 before the emote shows 「你有什麼事呼啾？…」 (scene 8). Other text -> report the scene number.
- report-by-emote 65948 (Lv10 Limsa): talking to 哈爾德布羅達 shows 「難道說，你在瞪我？」; /質疑 gives the reward scene. If no 994 arrives, `OF_QUEST_EMOTE_REPORT=talk`.
- 69408 艾德爾斯坦: /激勵 must give the reward (scene 25). Talk alone shows scene 24.
- emote 492: note whether op 492 [4, x] / [0, x] still appears around emotes (meaning OPEN, no switch).

---

## 10. OPEN

- O1. The cause of "994 only for the first emote" is INFERRED; the mechanism is MEASURED-static. The live test is checklist line 1.
- O2. 伊達 at seq 255: either the stuck request (O1) or a client-side IsAcceptEvent gate at SEQ_FINISH (LUA-69393 has no SEQ_FINISH
  branch). The 69408 counter-example (§1.3) makes the gate unlikely. Not decided.
- O3. vfunc +0x720 vs Lua IsAcceptEvent; whether a4 is the emote id (the 69393 Lua ignores it, so the client offers any emote).
- O4. TC 7.3 position of BitFlag8 (var byte F, MSB-first) is REF SAP 3.3 plus our 16-byte entry; INFERRED.
- O5. EventNotice per count (SAP) has no known TC opcode; nothing is sent.
- O6. Op 492 payload [4|0, 0|0x270] and CT 500 +0x14 = 0x270 (624): meaning unknown.
- O7. Emote scenes' flags (SAP uses HIDE_HOTBAR 0x2000); today's SceneRun / sft flags are used unchanged.
- O8. Whether a zone change clears a stuck pending request (helpers 0xb6a438 / 0xb6a755 not traced). If it does, re-entering the zone
  is the player's recovery under `OF_QUEST_EMOTE_ARG=zero`.
- O9. An EventStart with target 0xE0000000 aborts through 0xb75540, which clears the pending slot (MEASURED-static). This is a
  candidate generic unstick packet for event-abort-cleanup.md, not used here.
- O10. 66540: gear check and the 帝國式軍禮 unlock (Emote 59 UnlockLink) are separate capabilities; the emote route alone does not open it.

---

## 11. Quests (2.0 MSQ / class / job, ids from v2 arr-quest-status-v2.json; definition source)

| Quest | Name | Lv | Kind | Emote steps | Other closed | Definition source |
|---|---|---|---|---|---|---|
| 69393 | 輕快的問候 | 21 | main | seq 1 (3 NPCs) | - | playable.json (installed); scenes/69393.json needs the §6 override |
| 66251 | 初次接觸 | 21 | main | seq 3 | - (hand-over served) | definitions-e25d.json (main tree); upstream 66246 |
| 69408 | 士氣如火 | 49 | main | seq 2 (3 NPCs) + seq 255 report-emote | - | definitions-e25d.json; upstream 70057 |
| 65948 | 杳無音訊的造船師 | 10 | main | seq 255 report-emote | - (in playable.json, today talk-completes) | playable.json |
| 66979 | 追查難民暴動的原因 | 50 | main | seq 255 report-emote | - (v2: needs-live-measurement) | msq-arr.json / definitions-e25d.json |
| 69399 | 浮村怪事 | 27 | main | seq 255 report-emote | - (v2: needs-live-measurement) | msq-arr.json / definitions-e25d.json |
| 65792 | 粉碎戰斧的劍風 | 5 | class GLA | seq 1, 2 | event-enemies | gap-data-6 FINAL (READY) or Codex takeover2/gap-data-6 replacement.patch (compare at integration) |
| 65996 | 灑脫的佯攻戰術 | 25 | class ACN | seq 5 (EObj), 8, 9 | eobj-interact, event-enemies | job-SCH FINAL (READY) -> e27-job-SCH/65996.json |
| 66002 | 倒賣的疑惑 | 5 | main | seq 1 | eobj-interact, event-enemies | definitions-e25d.json |
| 66057 | 逃離中央堡 | 46 | main | seq 2 (need 3), 3 | eobj-interact, quest-battle | gap-data-5 FINAL (READY) -> e27-gap-data-5/66057.json |
| 66476 | 雪夜的回憶 | 40 | main | seq 3 | eobj-interact | definitions-e25d.json |
| 66540 | 奪取魔導裝甲 | 46 | main | seq 1 | eobj-interact, quest-battle (+ gear, emote unlock) | gap-cap-4 FINAL (READY) or Codex takeover2/gap-cap-4 replacement.patch |
| 66541 | 魔導兵器所見之夢 | 46 | main | seq 9 | quest-battle | definitions-e25d.json |
| 66280 | 蠻神拉姆 | - | main | seq 1 (EObj, 張望) | v2 missing-data | blk-msq-missing (no READY: original patch + REVIEW.md) |
| 66618 | 偉人的足跡 | 45 | job WHM | seq 1, 5 (EObj, 祈禱) | eobj-interact | job-WHM FINAL (READY) -> e27-job-WHM/66618.json |

- Opened by this capability alone (emote route + report-emote): **69393, 66251, 69408**. 65948, 66979 and 69399 become original-faithful
  (today their report completes by talk or is unmeasured). 69393 becomes naturally reachable once 66251 opens (needsTestGrant [66251]).
- Not emote steps despite a SAP onEmote: 65998, 65999, 66001 (SAP generic `onProgress(EVENT_ON_EMOTE)` forwarder, no emote ToDo).
  The other SAP onEmote ids (65576, 65703, 65970, 65971, 66000, 66198, 66253, 66256, 66320, 66547, 66579) are not in v2's 521
  (side quests or 3.3 ids of renumbered quests), out of this round.
