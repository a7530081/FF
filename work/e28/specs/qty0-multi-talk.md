# E28 spec: qty0-multi-talk (shared rule: multi-target talk steps whose sheet ToDo qty is 0 or 1)

Status: implementation-ready spec, nothing implemented, nothing played. Marks: **MEASURED** (file:line), **MEASURED-static** (decoded
client Lua or sheet data read here, no client run), **MEASURED-live** (owner session live3), **INFERRED**, **OPEN**.
Writer read: work/e28/live3.md (whole), INTEGRATION-MANIFEST.md §21 and line 24, msq-b/FINAL/READY.md, c5-arr-post/FINAL/{HOOKS,READY}.md and
STATUS.md, src/Reimagined.Runs/ClientQuests.cs, QuestTradeMulti.cs, RunService.Quests.cs, src/Reimagined.OriginalFront/QuestHost.cs,
work/original-client-run/{event_flow,scene_flow,event_packets,trade_multi}.py, docs/original-client-event-packets.md, data/story/scenes/<id>.json
for 11 quests, Codex work/codex/expansion-handoff/multi-talk-{flags,evidence}/ and work/codex/arr-post/five-sages/ (read-only), reference
Sapphire Common.h (clue only).

## 0. Defect (MEASURED-static, source)

- Loader: a step's `Qty` is the largest Quest-sheet ToDo `qty` whose counter is known; `counterMax` is never read
  (ClientQuests.cs:216-223, :227). Every step below therefore loads `Qty` 0 (or 1 for 66155) and `TodoCounter` null (or UI8AL).
- Talk: `Credit(q, p, st, npc, Math.Min(st.Qty, Math.Max(1, targets)))` (ClientQuests.cs:545). Need 0 or 1 skips the counting branch
  (`need > 1`, :408) and calls `Advance` (:419). **The step ends after the first target.**
- Proof already recorded: rule probe on 66313 (msq-b READY.md "engineering probe confirmed"); 66711 predicted `Accept` then `Talk(1007533)`
  gives seq 255 (c5-arr-post STATUS.md:28, :76; Codex five-sages STATUS.md reproduced it at fe35800).
- Same arithmetic exists in `Emote` (:441) and `Interact` (:390-400, `Credit(..., st.Qty)` with Qty 0). Out of scope here; see §9.

## 1. What the client expects (three Lua patterns, MEASURED-static from data/story/scenes/<id>.json hooks)

The client never writes quest variables; it reads them through the quest Lua: `GetTodoArgs` (journal counter and its max), `IsAnnounce`
(marker over the NPC), `IsAcceptEvent` (whether a click sends Talk 766 at all). The server owns the bytes.

| Pattern | Quests (step) | GetTodoArgs | IsAnnounce / IsAcceptEvent per target |
|---|---|---|---|
| **F** flag + total | 66284 s1, 66313 s1, 66474 s1 | one ToDo: total counter UI8AH, max = N (3/4/4) | each target has its own flag nibble; `1 <= flag` -> IsAnnounce false. IsAcceptEvent: 66313/66474 also false (no 2nd talk sent); **66284 always true** (repeat scenes 3/5/7) |
| **S** shared counter | 66379 s1, 66496 s1, 66499 s1, 66155 s2 | one ToDo: UI8AL, max N (2/3/3/3) | every target: false only when `N <= UI8AL` (step done). Per-target distinction not visible in the decode (see §4 bits) |
| **T** one ToDo per target | 66711 s1, 66245 s1, 66433 s1 | N ToDos, max 0 each (checkbox), own counter each | own counter: `1 <= c` -> IsAnnounce and IsAcceptEvent false |

Per-target counters (actor define -> ENpcBase -> counter), MEASURED-static; the order is **not** the ToDo / targetEnpc order in general:

| Quest | Name (TC) | Step | Need | Total/shared | Targets: ENpcBase name -> flag counter |
|---|---|---|---|---|---|
| 66284 | 橋上的證言 | 1 | 3 | AH | 1006204 悠閒的商人 AL, 1006205 散漫的商人 BH, 1006206 多話的商人 BL |
| 66313 | 秘密企圖 | 1 | 4 | AH | 1006221 瓦爾德哈爾 AL, 1006222 阿達琳德 BH, 1006223 西弗里德 BL, 1006224 泰爾博特 CH |
| 66474 | 異端審問官的側面 | 1 | 4 | AH | 1006466 若約 **CH**, 1006441 阿爾布瓦茲 AL, 1006448 奧斯特福 BH, 1007585 派翠克 BL |
| 66379 | 酒神傳說 | 1 | 2 | AL (shared) | 1006308 都利姆・弗利姆, 1006309 雲格巴爾 (no own counter) |
| 66496 | 停滯的航船 | 1 | 3 | AL (shared) | 1006498 阿爾扎・伽彌爾扎, 1006499 菲爾克曼, 1006500 奇・阿妮布 |
| 66499 | 波濤之間 | 1 | 3 | AL (shared) | 1006506 艾拉毗・塔洛毗, 1007639 路易士, 1006505 阿爾德烏維爾 |
| 66155 | 窮人的想法 | 2 | 3 | AL (shared) | 1003965 害怕的貧民, 1003966 卑屈的貧民, 1003967 苦惱的貧民 (sheet qty **1**, counterMax 3) |
| 66711 | 拂曉之所在 | 1 | 5 | none | 1007533 雅・修朵拉 AL, 1007534 桑克瑞德 BH, 1007531 帕帕力莫 BL, 1007530 伊達 CH, 1007478 尤里安傑 CL |
| 66245 | 另類的招呼 | 1 | 3 | none | 1000615 AL, 1000557 BH, 1000553 BL |
| 66433 | 四大名門 | 1 | 3 | none | 1006395 妮娜 AL, 1006396 克拉韋蘭 BH, 1006377 福勒莫爾 BL |

- Names above are the decode's define names (= playable.json/e27-b `name`, TC ENpcResident). The implementer's generator must re-read them from the
  TC sheet (rule: names verbatim) and fail on a mismatch. 66245 names were not printed in my read; take them from the sheet.
- 66245 and 66433 are **new findings**: installed in playable.json, pattern T, same early end; they are not in the manifest's rerun list.
- 66711 cross-check: Codex evidence.json rows (work/codex/expansion-handoff/multi-talk-flags/evidence.json, quest 66711) give the same five
  counters AL/BH/BL/CH/CL for ACTOR1..5 and say the raw IsAnnounce/IsAcceptEvent also read `GetQuestBitFlag8` bits 1..5 (MEASURED-static by
  Codex from the raw script; our decode omits bit reads, so for the other ten quests whether bits are read is **OPEN**).

## 2. Packets (both ends)

Nothing new on the wire; this capability changes **which bytes** the existing UpdateQuest carries and **when** the step advances.

Client -> server (all MEASURED, existing parsers, no change):
- Talk request **766**, 16 B: `+0 u64 target (instance id | 1<<32 for an ENpc), +8 u32 handler (= quest id, 0x10000|row), +0xc u32 0`
  (docs/original-client-event-packets.md:154; MEASURED-live e.g. live3.md:32 raw `d63a3c00 01000000 15020100 00000000`, :45, :66).
- Scene return **710** (<=2 params, 16 B) / 486 (<=4, 24 B): `+0 u32 handler, +4 u16 scene, +6 u8 status, +7 u8 count, +8 u32 params[]`
  (doc :161). Plain talk scenes return 710 `[0, 0]` (MEASURED-live live3.md:45, :79). Status 0x38/0x39 = interrupted (live3.md:83, :86).
- The client sends **no** 766 when IsAcceptEvent is false (MEASURED-live analogue live3.md:39, :111: click gives only CT 3 select). So for
  patterns F(66313/66474) and T a credited NPC will normally not reach the server at all.

Server -> client (MEASURED builders, event_packets.py):
- EventStart 721 (24 B, :75-79), EventPlay 502 family (:82-92; `+0 u64 target, +8 handler, +0xc u16 scene, +0x10 u64 flags, +0x18 u8 count,
  +0x1c params`), EventFinish 177 (16 B, :95-99) - unchanged, produced by SceneRun.
- **UpdateQuest 718, 24 B** (event_packets.py:266-274; test_event_packets.py:86): `+0 u8 slot, +1..3 0, +4 16-byte QuestWork entry, +20..23 0`.
  Entry (event_packets.py:247-255): `+0 u16 quest (id-0x10000), +2 u8 seq, +3 u8 flags, +4 u8 acceptClassJob, +5 0, +6 u16 markerA, +8 u16 markerB,
  +0xa..+0xf six variable bytes`. Nibble names: byte i = (UI8A..UI8F)[i]; `UI8xL` = low nibble, `UI8xH` = high nibble (ClientQuests.cs:93,
  :291-301; REFERENCE Sapphire Common.h:758-776 `UI8AL:4` first = low bits). The journal counter display through these nibbles is MEASURED-live
  (kill counters live3.md:29, EObj 1/2/3 :47-50, emote 1/3..3/3 :109-110, trade 1/2/3 :67, :73).
- QuestTracker 820 after every entry change - unchanged (event_flow.py:967-968).

Worked bytes (vars = entry +0xa..+0xf), quest 66313 (entry +0 = `09 03`, 66313-65536 = 0x309):

| After | Counters | vars |
|---|---|---|
| accept (seq 1) | AH 0 | `00 00 00 00 00 00` |
| 瓦爾德哈爾 | AL 1, AH 1 | `11 00 00 00 00 00` |
| 阿達琳德 | + BH 1, AH 2 | `21 10 00 00 00 00` |
| 西弗里德 | + BL 1, AH 3 | `31 11 00 00 00 00` |
| 泰爾博特 | step done -> seq 255, counters cleared | `00 00 00 00 00 00`, entry +2 = `ff` |

66474 first talk 若約: CH 1, AH 1 -> `10 00 10 00 00 00`. 66711: 雅・修朵拉 `01 00 00 00 00 00`, + 桑克瑞德 `01 10 00 ..`, + 帕帕力莫 `01 11 00 ..`,
+ 伊達 `01 11 10 ..`, 尤里安傑 -> seq 255. 66496 (shared): `01 ..`, `02 ..`, third -> seq 255.
Optional BitFlag8 (variant §4): byte 5 (entry +0xf) OR mask; msb: target k -> `0x80 >> (k-1)`; 66711 after two talks byte 5 = `c0`.

## 3. Rules host (src/Reimagined.Runs, src/Reimagined.OriginalFront)

### 3.1 Data: side table `data/original-client/quests/multi-talk.json` (new, generated)

Same pattern as trade-multi.json (QuestTradeMulti.cs:34-89): loaded by `QuestCatalog.LoadCore` via `Discover(playableJsonPath)`; missing or bad
file = empty table (log the issue). Not merged into playable.json, because regenerating playable.json drops merges (msq-b READY hook 6).

```json
{ "schema": "multi-talk/1",
  "evidence": "client-lua-static data/story/scenes/<id>.json IsAnnounce/IsAcceptEvent/GetTodoArgs; client-sheet Quest ToDo qty/counterMax",
  "quests": [ { "questId": 66474, "name": "異端審問官的側面",
    "steps": [ { "seq": 1, "mode": "flag-total", "need": 4, "total": "UI8AH",
      "targets": [ { "enpc": 1006466, "name": "若約", "actor": "ACTOR1", "flag": "UI8CH", "bit": 1, "repeatScene": null, "acceptAfter": false },
                   { "enpc": 1006441, "name": "阿爾布瓦茲", "actor": "ACTOR2", "flag": "UI8AL", "bit": 2, "repeatScene": null, "acceptAfter": false } ] } ] } ] }
```
- `mode`: `flag-total` (F), `shared` (S; `total` = the shared counter, `flag` null), `per-todo` (T; `total` null).
- `need` = F/S: the GetTodoArgs max of the counted ToDo; T: number of targets. Generator asserts `need == len(targets)` and that every target is
  in the playable step's `targetEnpc`; otherwise the quest goes to `open[]` with the reason (no row attached).
- `bit` = the target's ordinal among the step's actor defines (1-based). INFERRED (Codex evidence.json: 66711 ACTOR1..5 -> bits 1..5; 67159
  bits follow actor order while counters do not). Used only by the bits variant.
- `acceptAfter` = IsAcceptEvent still true for a credited target (66284 true; 66313/66474/T false; S true). `repeatScene` from the lane data
  (66284: 3/5/7, msq-b patch `repeatScene`), else null.
- Generator: `tools/quest_multitalk/build_multi_talk.py` (+ `check_multi_talk.py`, unit tests). Inputs: playable.json, optional extra
  definition files (`--defs data/original-client/quests/e27-b/66284.json`), data/story/scenes/<id>.json, TC sheets for names. Selection: talk
  steps (type `talk` only; `attune-aetheryte` is the intro tour's) with >1 target where (max counterMax > max qty) or (>1 ToDo, all qty <= 1, distinct
  counters). Expected output today: the 10 rows of §1 (66284 only when its definition file is passed). Python, `-I -B -X utf8`.

### 3.2 Model (ClientQuests.cs)

- `QuestStepDef.MultiTalk` (record `MultiTalkStep(string Mode, int Need, string? Total, IReadOnlyList<MultiTalkTarget> Targets)`,
  `MultiTalkTarget(int Enpc, string? Flag, int Bit, int? RepeatScene, bool AcceptAfter)`), attached at load from the table; null otherwise.
- `QuestProgress.Flags8` (`int?`, JsonIgnore WhenWritingNull, like `Credited` :286-288). `VarBytes()` ORs it into `b[5]`. Saves of quests
  without a row keep their bytes.
- Load check: with bits on, a step whose own counters use byte F (UI8FL/UI8FH) -> row refused (`bitflag-conflict`). None of the 10 rows uses
  byte F (max is C) - MEASURED-static.

### 3.3 State machine (`Talk`, only when `MultiTalkRule.On` and `st.MultiTalk is { } mt`; else today's code path unchanged)

```
Talk(log, q, npc):
  not active            -> refuse not-active
  step.Type != talk     -> refuse not-a-talk-step         (existing order of checks kept)
  npc not in mt.Targets -> refuse wrong-npc
  npc in p.Credited     -> refuse already-credited        (no byte change)
  p.Credited += npc
  n = |p.Credited ∩ mt.Targets|
  F: Counters[target.Flag] = 1; Counters[mt.Total] = min(15, n)
  S: Counters[mt.Total]    = min(15, n)
  T: Counters[target.Flag] = 1
  bits on: Flags8 |= mask(target.Bit)                     (msb: 0x80>>(bit-1); lsb: 1<<(bit-1))
  n >= mt.Need -> Advance(q, p)   (clears Credited, Counters, Flags8; seq = next; InitCounters)
  answer entry (QuestRules.View)
InitCounters on entering a multi-talk step: Counters[Total] = 0 (F/S), Counters[each Flag] = 0 (F/T); Flags8 = bits on ? 0 : null.
```
- Clearing at advance: INFERRED (REFERENCE: Sapphire-generated quest scripts reset the per-target vars before setting the next sequence; not in
  the local reference folder, recollection only). The next steps' hooks never read these vars at SEQ_FINISH (MEASURED-static, §1 decode), so
  clearing or keeping them shows the same client state.
- Idempotence: the op stays receipted by `store.Mutate` (RunService.Quests.cs:78-86); a replayed operation id returns the stored outcome.
- `QuestOutcome.TalkDone` (`int[]?`, JsonIgnore when null, like TradeDone ClientQuests.cs:329-332): the credited targets of the current step;
  set only when the switch is on and the quest has a row (also on refusals already-credited/wrong-npc so the front can resync).
- Other callers of `QuestTalk` with one NPC (QuestBattleInstanceHost.cs:220/226 PassPrompt, StationTrial.cs:95, StarterClass.cs:35): none of the
  10 steps is a prompt/station/starter step (MEASURED-static: no questBattles/capabilities on them except 66155 hand-over, 66711 cutscene).
  Add a check that fails if a multi-talk row ever coincides with a prompt step.

### 3.4 Host protocol (QuestHost.cs)

- Request unchanged: `{type:"quest-op", ctx, op:"talk", questId, seq, npc}` (scene_flow.py:279, event_flow.py:1095, QuestHost.cs:107).
- Answer: existing `quest-result` (QuestHost.cs:171-195) plus `talkDone: [enpc...]` only when `o.TalkDone` is non-null (third branch, same
  shape as the tradeDone branch :183-189). With the switch off the answer bytes are identical to today.
- Startup log line: `MULTI-TALK on: <n> steps (<ids>), bits=<off|msb|lsb>` or `MULTI-TALK off`; table issue -> `MULTI-TALK table <issue>`.

## 4. Switches and variants (each one line in Play-Trial.cmd; Play-Original.cmd unchanged)

| Switch | Values | Default in Play-Trial.cmd | Evidence |
|---|---|---|---|
| `OF_QUEST_MULTI_TALK` | unset/`0` = today (early end); `1` = table rule §3.3; `count` = count distinct targets to `need`, write only the total/shared counter (no per-target flags) | `1` | counting need: MEASURED-static (GetTodoArgs max / ToDo count); per-target flag writes: INFERRED (clear the marker per decode IsAnnounce) |
| `OF_QUEST_MULTI_TALK_BITS` | `off` / `msb` / `lsb` | `off` | BitFlag8 = 6th var byte: REFERENCE Sapphire Common.h:744-756 (reference folder modules/enemies/reference_rules/source_evidence/sapphire/src/common) + Codex INFERRED R10 route_steps 6th byte 52/52 msb-consistent. Off by default because a wrong bit could make IsAcceptEvent false for an uncredited NPC and lock the step; `1` alone already completes every step |
| `OF_QUEST_MULTI_TALK_REPEAT` (front) | `scene` / `silent` / `rules` | `scene` | what a credited target does when the client still sends 766 (66284, pattern S): `scene` = play `repeatScene` if listed else the head scene, **no rules op**; `silent` = EventFinish only (MEASURED-live trade-multi behaviour, owner read it as "cannot talk", live3.md:67-68); `rules` = today (scene replays, host refuses, EventFinish result 0; MEASURED-live harmless for EObj live3.md:49) |

Play-Trial.cmd lines (implementer): `if not defined OF_QUEST_MULTI_TALK set OF_QUEST_MULTI_TALK=1` and
`if not defined OF_QUEST_MULTI_TALK_REPEAT set OF_QUEST_MULTI_TALK_REPEAT=scene`. Read the variables on every call (never cached), like
TradeMulti.On (QuestTradeMulti.cs:100). 66155 additionally needs `OF_QUEST_ALLOW_HANDOVER=1` (seq 1 hand-over) - not set by this capability.

Codex alternatives compared: FiveSages.cs (quest-specific second rule set for 66711) - **not adopted** (c5-arr-post STATUS.md:71, REVIEW.md:16);
TalkPredicate.cs (observe-only pre-check of BitFlag8, unregistered, needs host-side flag values we do not have) - not adopted; its evidence
(per-target counters and bits for 66711) is used for §1 and the bits variant. There is no work/codex/takeover2/qty0-multi-talk folder.

## 5. Front (work/original-client-run, new module `multi_talk.py`, hooks like trade_multi.py)

- `note(flow, msg)` from `_apply_quest_msg` (event_flow.py:942-944 calls tm.note there): keep `flow.talk_done[qid] = set(msg['talkDone'])`;
  drop on `cleared`/`completeFlag` and when the entry's seq differs from the stored one (trade_multi.py:168-181 pattern).
- `pre_route(flow, s, step, qid, base, act)` from `_route_Quest` next to tm.pre_route (event_flow.py:1012): switch on, active quest, current seq
  has a row, `base` credited -> per `OF_QUEST_MULTI_TALK_REPEAT`: `scene` -> `_scene_begin` with a synthetic interaction
  `{playPlan:[{scene: repeatScene or headScene}], completesStep: false}` (SceneRun then sends no talk op, scene_flow.py:277); `silent` ->
  `flow._finish`; `rules` -> return False (today). Note line: `multi-talk: NPC <id> already credited (quest q seq s): <variant>`.
- Uncredited targets: no front change. SceneRun plays the head scene and sends `quest-op talk` (scene_flow.py:274-280); the answer's entry goes out as
  UpdateQuest (event_flow.py:948-951, entry_from_msg :170-175). A host refusal ends the event with result 0 (event_flow.py:737-744, no hang).
- Lost list (front restart / new zone flow): the host's `already-credited` refusal is the guard (as test_trade_multi.py:317-321).
- 66284 needs `OF_SCENES_NEW=1` (msq-b READY "Switch name"); Play-Trial.cmd already sets it (line 5).

## 6. Offline tests to write (all ephemeral; temp save dirs; no listeners on the reserved ports)

.NET (new `tests/Reimagined.MultiTalk.Checks`, or a section in Reimagined.Quests.Checks; run in the fast tier):
1. Off: 66711 Accept, Talk(1007533) -> seq 255 (pins the old behaviour); answer JSON has no `talkDone`; VarBytes identical to HEAD.
2. On, 66711: all 120 orders -> seq stays 1 until the 5th; exact vars per §2; already-credited; wrong-npc for 1007722 阿爾菲諾 and issuer 1006693.
3. On, 66313 vars table §2 byte for byte; 66474 若約 -> `10 00 10 00 00 00` (non-order mapping).
4. On, S: 66379 (2), 66496/66499 (3), 66155 seq 2 (3, sheet qty 1) -> next seq only at need; shared counter 1..need-1.
5. On, T: 66245, 66433 (3 each).
6. On, 66284 with a temp playable.json + e27-b/66284.json merged: 3 merchants, seq 255 at the third.
7. `count` variant: only total/shared nibble changes, flags stay 0, advance at need.
8. Bits msb/lsb: byte 5 values (66711: 80, c0, e0, f0 / 01, 03, 07, 0f); bits=off -> Flags8 null and not serialised; a synthetic row using
   UI8FH with bits on -> `bitflag-conflict`.
9. Persistence: talk two targets, reload RunService from the temp store -> Credited/counters kept, re-talk refused, no double count; replay of
   the same operation id returns the stored outcome.
10. Table missing / unreadable -> identical to off, issue logged; row with a target not in the step -> row dropped, quest in log line.
11. Emote and Interact outcomes unchanged with the switch on (regression for §9 scope).
12. Walk tests at Program.cs:745/:931 (talk every target) still finish every installed quest with the switch on.

Python (`test_multi_talk.py`, no sockets, model host like test_trade_multi.py):
13. Off: 66313 flow packet bytes identical to today.
14. On: first talk -> one `quest-op talk`; host answer -> UpdateQuest 24 B with vars `11 00 ..` (hex compare) + QuestTracker + EventFinish.
15. Credited re-talk per REPEAT variant: 66284 `scene` -> EventPlay scene 3, no rules op, one EventFinish; S quest `scene` -> head scene replay,
    no rules op; `silent` -> EventFinish only; `rules` -> today's refusal path.
16. talkDone dropped on completeFlag / seq change; lost list -> refusal -> EventFinish result 0.
Generator: 17. build reproduces the 10 rows of §1 exactly (11 with `--defs` 66284), names checked against the TC sheets, 66474 CH/AL/BH/BL order,
66155 need 3; mutation tests (wrong counter, extra target, need != targets) fail the checker.
After data generation: run `tools/job_audit/check_enemy_names.py` only if spawn sources change (this capability changes none).

## 7. Quests unblocked (2.0) and their definition source

Registration-blocked (becomes registrable): **66284 橋上的證言** - msq-b FINAL (`e27-b/66284.json`, scene map `e27-b/scenes/66284.json`; still needs
`questgrant 66283`, its chain 66280/66282 has no definition).
Installed today but ending early (rerun after the change): **66711** (installed, range c5-arr-post / msq2x-21-23), **66313, 66379, 66474, 66496, 66499,
66155** (installed from definitions-e25d via playable.json; 66155 also needs OF_QUEST_ALLOW_HANDOVER=1), and, found here, **66245 另類的招呼** and
**66433 四大名門** (installed, pattern T). Total 10 + 1 = 11 quests; the manifest's "8" omits 66245/66433.
Later beneficiaries (definitions-e25d steps with the same shape; generator decides, other capabilities still block them): 66110 消失之人的下落
(msq-a / gap-unlock-1), 66255 陌生人 (msq-b, gap-cap-1; event-enemies), 66391 s3 (gap-data-3), 66412 s2/s4 (gap-data-4; hand-over), 66446 s2
(gap-order-6; event-enemies), 65855 s2/s7 (class-MRD), 66614 s3 (job-BLM; quest-battle), 66638 s2 (job-SCH; quest-battle). INFERRED until the
generator classifies them.

## 8. Live checklist lines (implementer appends to work/e28/live-checklist.md)

- INFERRED multi-talk 66313 (or 66711): after each NPC the journal counter goes 1/4..4/4 (66711: each ToDo ticks), that NPC's marker clears, the
  others keep theirs, report only after the last; alternative: `OF_QUEST_MULTI_TALK=count` (counter only), off = `OF_QUEST_MULTI_TALK=0`.
- INFERRED multi-talk 66379/66496 (shared counter): markers may stay over talked NPCs; try `OF_QUEST_MULTI_TALK_BITS=msb` (then `lsb`) and check that
  the talked NPC's marker clears and an untalked NPC still opens a talk.
- INFERRED 66284 re-talk of a credited merchant plays its repeat line (scene 3/5/7) without changing the counter; alternatives
  `OF_QUEST_MULTI_TALK_REPEAT=silent` / `rules`.

## 9. OPEN / out of scope

- OPEN: whether the ten non-66711 scripts also read BitFlag8 (our decode drops bit reads); whether the original clears the per-target vars when the
  step ends; the exact original repeat behaviour for pattern S; any server event notice ("x/N" popup) the original sends - none is sent today
  and none is specified here.
- Same arithmetic defect, separate capability: use-emote 66057 s2 (qty 0, counterMax 3); interact/investigate steps with qty 0 and counterMax > 1
  (definitions-e25d: 66234, 66318, 66323, 66384, 66392, 66447, 66634, 65849, 65996; per-ToDo shape 66613, 66618, 66625); deliver-item 66297,
  66463 (trade-multi covers only 66207, 65856). The table format above extends to them by adding `kind`.
