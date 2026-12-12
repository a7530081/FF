# Spec: trade-single-retry (live3 / E27 must-fix M1)

Date 2026-12-12. Read-only spec writer. Nothing was built, run or played for this file.

**Labels**
- **MEASURED** (file:line) means a local trace line or code read now. A `F<n>` line is in `work/original-client-run/logs/play-1797112684-front.log`, which is live3 session B.
- **INFERRED** means best-evidenced but not measured in the client.
- **OPEN** means unknown.

Code base: the working tree at HEAD 740b4dbb. trade_multi.py, QuestTradeMulti.cs, event_flow.py and scene_flow.py last changed in 3f535ad8, so they are unchanged since 2dfbadf0.

Capability token: `trade-single-retry` (work/e28/capabilities.json:21, work/e28/plan.md:21).

## 1. Defect

All facts in this section are MEASURED-static.

**The front side**
- `work/original-client-run/trade_multi.py:153-165` `pre_route` ignores `trade['mode']`. It finishes the event with no scene for any credited NPC of the current trade step (`:161`), so "single" rows are caught too.
- `trade_done` is reset to `{}` by `install()` (`:129`) for every new EventFlow, which means every zone. Only `note()` (`:168-181`) refills it, from quest-result / quest-update messages. The quest-state sync (`bridge_front.py:2415-2426`, `event_flow.py:262 apply_sync`) never refills it.

**The rules side**
- `src/Reimagined.Runs/QuestTradeMulti.cs:112` refuses `already-credited` for every mode.
- `:119` decrements the item nibble at the trade.
- `:133-134` `CompleteBlock` returns `trade-first` until the single NPC is credited.

**What a refusal does to the event**
- `work/original-client-run/event_flow.py:737-744`: a refused rules answer inside a SceneRun drops the deferred follow-up EventPlay and finishes with result 0.
- The test at `test_trade_multi.py:317-325` shows that behaviour (for per-npc).

**The failure, on 66003 seq 255**
1. Trade 5 is confirmed. The hand-over is accepted, `tradeDone=[1002631]`, and UI8BH goes 3 -> 0.
2. The player presses Esc on reward scene 94. `scene_flow.py:230-237` then sets `rewardTaken False`, `stop`, and sends no `complete`.
3. A re-talk is finished silently by `pre_route`.
4. After a zone change, the window reopens. The confirm is refused `already-credited` and 94 is dropped.
5. `complete` is unreachable for good.

65938 / 1003244 is the same.

**Scope**
- The defect exists only while `OF_QUEST_TRADE_MULTI=1` and `OF_QUEST_ALLOW_HANDOVER=1` (`QuestTradeMulti.cs:100`) and the quest has a trade-multi.json row.
- The legacy `HandOver` on a `report` step (`ClientQuests.cs:558-562`) already acknowledges every repeat without change. MEASURED-static.

## 2. Evidence used

| Fact | Label | Source |
| --- | --- | --- |
| Talk 766 at the report NPC opens scene 5 (plan [5, 94] via the overlay) | MEASURED-live | F34043, F34045, F34047 |
| Cancel of the trade window: op 710, 16 B, no credit, EventFinish | MEASURED-live | F34123-F34126 (live3.md:59) |
| Confirm: op 702, 40 B, params [1, 2000347, 3, 0] after the tail is stripped; then UpdateQuest; then EventPlay scene 94 | MEASURED-live | F34476-F34482 (live3.md:60) |
| UpdateQuest before the trade, `...d301ff00 02000000 00000030`: entry +0xb = 0x30, so UI8BH = 3 | MEASURED (as sent by us) | F27049 |
| UpdateQuest after the confirm: entry +0xb = 0x00, so UI8BH = 0 | MEASURED (as sent by us) | F34480 |
| Reward return: op 486, [1, 4092]; then clear, QuestCompleteFlag, item, EventFinish | MEASURED-live | F34625-F34639 |
| Esc on a reward scene: op 486 [0, 0, 0, 0] -> EventFinish, quest stays seq 255; a re-talk replays the same reward scene and completes | MEASURED-live on 66131, which has no trade | F36550-F36814 (live3.md:62) |
| Esc on scene 94 of 66003 / scene 90 of 65938 behaves like 66131 | INFERRED (analogy) | - |
| The base (un-overlaid) scene map plays the reward scene alone at seq 255 for the report NPC: 66003 actor 1002631 plan [(94)], role reward, completesStep, stepType report; 65938 actor 1003244 plan [(90)], role reward | MEASURED-static | data/original-client/quests/scenes/66003.json, 65938.json (seq 255 interactions; trade scene 5 of 66003 sits in unusedScenes) |
| The client Lua reads the seq-255 event-item count from UI8BH (eventItemVars, client-lua-static) | MEASURED-static (data); its effect on a replayed trade window is OPEN | scenes/66003.json:456-478 |
| Sapphire 3.3 ManSea005 (66079): `Scene00005` NpcTrade -> return -> Scene00006 reward; `finishQuest` only on reward result 1; no item removal at the trade | reference clue only (other quest, 3.3) | R10 modules/quest_dispatch/source/sapphire/src/scripts/quest/mainquest/limsa/ManSea005.cpp:157-184 |

## 3. Packets

Nothing new goes on the wire. Every packet below is already built or decoded. Sizes are payload bytes after the 0x10 IPC header.

### 3.1 Client -> server

**Talk, op 766, 16 B.** MEASURED (`event_packets.py:150-180`, F34043 `raw=b1a13b0001000000d301010000000000`).

| Offset | Type | Field |
| --- | --- | --- |
| +0 | u64 | target. The low u32 is the object id (0x3ba1b1). Byte +4 is the object type (1 = ENpc). |
| +8 | u32 | handler (0x101d3 = 66003) |
| +0xc | u32 | 0 for an NPC |

**EventReturn family.** MEASURED (`event_packets.py:192-199`).

| Offset | Type | Field |
| --- | --- | --- |
| +0 | u32 | handler |
| +4 | u16 | scene |
| +6 | u8 | status (0 = normal; non-zero = aborted, `event_flow.py:851-858`) |
| +7 | u8 | param count |
| +8 | u32[count] | params |

The last two dwords of a Quest handler are a tail that is stripped (`event_flow.py:859-863`). live3.md calls byte +7 a "flag", but the decoder reads it as the count: 2, 6 and 4 match the param counts.

| Case | Op | Size | Hex | Params after strip | Source |
| --- | --- | --- | --- | --- | --- |
| Trade cancel | 710 | 16 B | `d3010100 0500 00 02 00000000 00000000` | [] | MEASURED-live, F34124 |
| Trade confirm | 702 | 40 B | `d3010100 0500 00 06 01000000 db851e00 03000000 ...` | [1, 2000347, 3, 0] | MEASURED-live, F34477 |
| Reward taken | 486 | 24 B | `d3010100 5e00 00 04 01000000 fc0f0000 ...` | [1, 4092] | MEASURED-live, F34626 |
| Reward Esc | 486 | 24 B | `53020100 0100 00 04 00000000 ...` | [0, 0] | MEASURED-live on 66131, F36550 |

For the reward return, params[1] is the reward item.

### 3.2 Server -> client

All MEASURED from `event_packets.py`.

**EventStart, op 721, 24 B.** `:75`.

| Offset | Type | Field |
| --- | --- | --- |
| +0 | u64 | target |
| +8 | u32 | handler |
| +0xc | u8 | type |
| +0xd | u8 | flags |
| +0x10 | u32 | arg |

**EventPlay, op 502 family.** `:82`. F34482 plays scene 0x5e with no params (40 B).

| Offset | Type | Field |
| --- | --- | --- |
| +0 | u64 | target |
| +8 | u32 | handler |
| +0xc | u16 | scene |
| +0x10 | u64 | flags |
| +0x18 | u8 | count |
| +0x1c | u32[] | params |

**EventFinish, op 177, 16 B.** `:95`.

| Offset | Type | Field |
| --- | --- | --- |
| +0 | u32 | handler |
| +4 | u8 | type |
| +5 | u8 | result |
| +8 | u32 | arg (echoes the EventStart) |

**UpdateQuest, op 718, 24 B.** `:266`.
- +0 u8 slot, then +4 a 16-byte entry (`:247`).
- Entry layout: +0 quest u16 (row - 0x10000), +2 seq, +3 flags, +4 acceptJob, +6 markerA u16, +8 markerB u16, +0xa..+0xf UI8A..UI8F.
- UI8BH is the high nibble of +0xb.

**The completion set is unchanged** (F34629-F34639, `event_flow.py:942-968`): UpdateQuest clear, QuestCompleteFlag 419, UpdateInventorySlot, SystemLogMessage, QuestTracker 820, EventFinish, Conditions 792.

### 3.3 Packets per variant

- **`reward`:** a re-talk of a credited single NPC sends EventStart 721 -> EventPlay (afterScene) -> [client 486] -> the completion set or EventFinish. This is the same shape as F36602-F36814 on 66131. No trade window and no hand-over op.
- **`retrade`:** a re-talk sends EventStart -> EventPlay (tradeScene) -> [client 702] -> EventPlay (afterScene) -> [486] -> completion. This is the first-time shape F34043-F34639, except that the UpdateQuest after the confirm keeps UI8BH (see 4.2).

## 4. Variants and switch

**Switch:** `OF_QUEST_TRADE_SINGLE_RETRY`.
- Read on every call on both ends and never cached.
- It takes effect only when `TradeMulti.On` and the row mode is `single`.
- Per-npc rows are never affected: their `already-credited` refusal and the front's silent finish are the MEASURED-live 66207 behaviour (live3.md:67). Whether that should become an "already given" line belongs to `quest-var-sync`, not here.

| Value | Name | Front: re-talk of a credited single NPC | Rules: repeat hand-over on a credited single row | Rules: item nibble at the trade |
| --- | --- | --- | --- | --- |
| unset / `0` / anything else | off | today: silent finish (`pre_route`) | today: `already-credited` refusal | today: decremented (`:119`) |
| `reward` (**default in Play-Trial**) | reward-only | plays only afterScene, from the base scene-map interaction (seq, enpc), through `_scene_begin(..., 'report')` | idempotent accept (safety net) | decremented, as today |
| `retrade` | replay trade | no short-circuit: the overlay plan [tradeScene, afterScene] plays again | idempotent accept, so the follow-up afterScene is released | **not** decremented; the nibble stays until `complete` clears the entry |

**Why `reward` is the default (INFERRED)**
- Every piece of it is in local data or traces.
- The base scene map already binds the report NPC at seq 255 to the reward scene alone (section 2).
- live3 shows that a replayed reward scene after Esc completes normally (66131).
- The client was told UI8BH = 0 after the confirm (F34480). A replayed trade window would read an event-item count of 0, which `retrade` avoids only by changing the measured UpdateQuest.

**Why `retrade` is kept as the alternative**
- It matches the original server's likely flow: the items stay until completion and the trade window reappears.
- But its only source is a Sapphire 3.3 script for a different quest (66079), which is a reference clue. It is INFERRED.

**Safety net.** The idempotent accept is on for both non-off values. A front that loses `trade_done` and opens the window anyway still gets the follow-up scene, if the client lets the player confirm (OPEN for `reward`, where the nibble is 0).

## 5. Rules host (src/Reimagined.Runs, src/Reimagined.OriginalFront)

### 5.1 `QuestTradeMulti.cs` (TradeMulti)

```csharp
public const string RetrySwitch = "OF_QUEST_TRADE_SINGLE_RETRY";
/// <summary>"reward" | "retrade" | null (off), read per call.</summary>
public static string? Retry => Environment.GetEnvironmentVariable(RetrySwitch) is "reward" or "retrade" and var v ? v : null;
```

**`HandOverMulti`, replacing line 112:**

```csharp
if (p.Credited?.Contains(npc) == true)
    return !row.PerNpc && Retry is not null ? (true, null, QuestRules.View(q.Id, p)) : (false, "already-credited", null);
```

- The repeat changes nothing: no counter, no nibble, no Advance.
- The `no-item` check (`:113-114`) stays after it, so a repeat with nibble 0 is still accepted.

**Replacing line 119:**

```csharp
if (row.ItemVar is { } v && !(Retry == "retrade" && !row.PerNpc)) p.Counters[v] = have - n.PerTrade;
```

- `CompleteBlock` (`:133-134`) is unchanged: credited still unblocks `complete`.
- The `complete` clear removes the entry, so the nibble disappears with it.

**New helper:**

```csharp
public static bool IsRepeat(QuestDef q, QuestProgress? p, int npc) =>
    q.Trade?.At(p?.Seq ?? -1) is { PerNpc: false } r && r.Npc(npc) is not null && p!.Credited?.Contains(npc) == true;
```

### 5.2 `RunService.Quests.cs:157-168` (QuestHandOver)

- Unchanged apart from a `say` line when `IsRepeat` was true before the call: `quests: hand-over <q> repeat accepted (single, OF_QUEST_TRADE_SINGLE_RETRY=<v>)`. Compute the flag before calling `rules.HandOver`.
- The receipt is the normal `store.Mutate` operation.
- The outcome still carries `TradeDone`.

### 5.3 Quest-state carries `tradeDone` (protocol addition, both values)

- `ClientQuests.cs:334`: add `[JsonIgnore(WhenWritingNull)] public Dictionary<int,int[]>? TradeDone { get; init; }` to `QuestSnapshot`.
- `RunService.Quests.cs:52` `Snap`: when `TradeMulti.On && TradeMulti.Retry is not null`, set `TradeDone = { questId: TradeMulti.Done(q, p) }` for every active quest with `q.Trade` and a non-empty list. Otherwise leave it null.
- `QuestHost.cs:52-55` `State`: a second anonymous shape with `tradeDone = s.TradeDone` only when it is non-null, as `QuestResult` does at `:183-189`. The off-state bytes stay identical.
- Wire: `{"type":"quest-state", ..., "tradeDone": {"66003": [1002631]}}`. The keys are strings in JSON.

No other host op is added. The ops `hand-over` and `complete` are unchanged in name and fields (`QuestHost.cs:114-119`).

## 6. Front (work/original-client-run)

### 6.1 trade_multi.py

```python
RETRY = 'OF_QUEST_TRADE_SINGLE_RETRY'
def retry():                       # read per call
    v = os.environ.get(RETRY)
    return v if v in ('reward', 'retrade') else None
```

**`install()`.** Keep the unpatched getter: `docs._trade_multi_original = original` before `docs.get = get`. It is idempotent and only an attribute.

**`pre_route`, after `tr` is found (`:158-160`):**

```python
if tr.get('mode') == 'single' and retry() is not None:
    if base not in done.get(qid, set()):
        return False                                   # first trade: normal overlay path
    if retry() == 'retrade':
        step.notes.append('trade-single-retry: NPC %d credited, trade replayed (retrade)' % base)
        return False                                   # overlay [trade, after]; host accepts the repeat
    it = _base_interaction(flow, qid, act['seq'], base) # unpatched scene-map record
    npc = next(n for n in tr['npcs'] if n['enpc'] == base)
    if it is None or not it['playPlan'] or it['playPlan'][0]['scene'] != npc['afterScene']:
        step.notes.append('trade-single-retry: no base reward interaction for %d/%d, trade replayed' % (qid, base))
        return False                                   # fall back to retrade shape (host safety net)
    s.ctx.update(quest=qid, seq=act['seq'])
    step.notes.append('trade-single-retry: NPC %d credited (quest %d seq %d): reward scene %d only (reward)' % (base, qid, act['seq'], npc['afterScene']))
    flow._scene_begin(s, step, it, 'report')
    return True
```

- **The per-npc branch is unchanged:** the existing lines 161-165.
- **`_base_interaction`:**
  - It returns the interaction of `docs._trade_multi_original(qid)` with `sequence == seq` and `actor.id == base`. That is `None` when the original getter is missing or no record matches.
  - Its `scenes` must contain the afterScene record with role `reward`.
  - SceneRun then sends `complete` on [1, choice] (`scene_flow.py:230-235`) and stops on Esc. An Esc leaves the quest at seq 255, so a third talk repeats the same path.

**`note_sync(flow, msg)`** (new):
- It does nothing unless `on()` and `retry()`.
- `flow.trade_done` is updated from the key `tradeDone` in the message: `{int(k): set(map(int, v))}`. Quests that are absent are left untouched. A missing key changes nothing, which keeps today's behaviour.

### 6.2 bridge_front.py `r_quest_state` (:2415-2426)

After `self.evflow` exists (after `_events_build`), call:

```python
if tm is not None: tm.note_sync(self.evflow, m)
```

- Guarded import as in event_flow.py:62.
- A new EventFlow after a zone change gets the list back from the zone-in sync.

### 6.3 Unchanged

- scene_flow.py.
- event_packets.py.
- The `note()` path.
- `event_flow.py:1012` (the hook already passes `act`).

## 7. Quest-definition fields

No new required field. The existing trade-multi.json row fields are sufficient (`QuestTradeMulti.cs:13-30`, `trade_multi.py:67-71`):
- `trades[].mode` must be `single`.
- `trades[].npcs[].enpc`, `tradeScene` and `afterScene`.
- `itemVar`, and `seeds[]` for retrade.

**Precondition the generator must hold.** `work/e26/tools/build_trade_multi.py --check` gains a check: for each single row, the base `scenes/<q>.json` interaction (seq, enpc) has `playPlan[0].scene == afterScene` with role `reward`.
- Today 66003 -> 94 and 65938 -> 90 hold (MEASURED-static, section 2).
- A future single row that fails the check is reported, and the front falls back to `retrade` for it.

**Optional per-row override, for a future row whose reward scene must be preceded by the trade:** `"retry": "retrade"` on the trade object. When present it overrides the switch value for that row. Not needed for 66003 / 65938.

## 8. State machine (single row, quest at the trade seq, switch on)

| State | Event | Variant | Next | Rules op |
| --- | --- | --- | --- | --- |
| S0 not credited | Talk | both | T (scene tradeScene) | - |
| T | 710 cancel / Esc | both | S0, EventFinish | none |
| T | status != 0 | both | S0, EventFinish result 0 | none |
| T | 702 [1, item, qty] | both | wait for rules | hand-over |
| wait | accepted | both | R (EventPlay afterScene), state S1 | - |
| wait | refused (no-item, wrong-npc, ...) | both | S0, EventFinish result 0 | - |
| R | 486 [1, choice] | both | completion | complete; clear, flag, reward |
| R | 486 [0, ...] (Esc) | both | S1, EventFinish | none |
| S1 credited | Talk | reward | R directly (base interaction) | - |
| S1 | Talk | retrade | T again | then a repeat hand-over, accepted idempotent -> R |
| S1 | Talk with the front list lost (no sync key) | both | T | repeat hand-over -> accepted -> R. For `reward`, the client may block the confirm with nibble 0 (OPEN). |
| S1 | zone change / reload | both | S1. Credited is persisted (TradeMulti.Checks Program.cs:229-236), and `tradeDone` comes back in the quest-state (5.3 / 6.2). | - |
| any | `complete` accepted | both | quest done; the front's `note()` pops `trade_done[q]` (`trade_multi.py:178-179`) | - |

With the switch off, every row behaves as today, the defect included. With per-npc rows nothing changes.

## 9. Offline tests to write

Ephemeral loopback ports and temp save dirs only. No client.

### C# `tests/Reimagined.TradeMulti.Checks/Program.cs`

1. **Change line 219.** Under `Switches(true, true)` with Retry unset, the repeat is still `already-credited`; keep this as the off check. Add: with `OF_QUEST_TRADE_SINGLE_RETRY=reward`, the repeat is `Ok`, its entry is byte-equal to the first answer's entry, `Credited` is unchanged, and `CompleteBlock` is null.
2. **retrade.** The first hand-over keeps UI8BH = 3. The repeat is accepted with UI8BH still 3. `complete` clears the quest, and there is no double reward: the reward is applied once and the second `complete` is refused `not-active`.
3. **Per-npc 66207 unchanged** under both values: a repeat is `already-credited`, and the order checks of `per_npc_66207_every_order...` still pass with the switch set.
4. **Round trip.** Credited survives a JSON reload, and the repeat is accepted after the reload (an extension of `:229-236`).
5. **Host.** On a temp state dir:
   - A `quest-sync` answer carries `tradeDone {"66003": [1002631]}` only when TradeMulti.On and Retry are set.
   - With Retry unset, the quest-state JSON is byte-identical to today's.
   - A repeat `hand-over` answer is accepted and logs the `repeat accepted` say line.
   - `complete` after it completes once (an extension of `host_on_three_deliveries...` at `:263`).
6. **Switch read per call:** set and unset inside one process.

### Python `work/original-client-run/test_trade_multi.py`

Tests 7-9 run on the fake bridge used at `:280-325`, for 66003 at seq 255 with `tradeDone=[1002631]`.

7. **reward.**
   - Trade 5 is confirmed and accepted, then scene 94 plays. Esc on 94 ([0, 0] + tail) gives EventFinish, no `complete` op, and the mirror stays at seq 255.
   - A re-talk sends EventStart, then EventPlay **94** (not 5). There is no hand-over op and no silent finish.
   - Taking the reward sends `complete` with choice 4092.
   - Starts equal finishes.
8. **reward, front list lost.**
   - Call `evflow.trade_done.clear()`, then feed a quest-state with `tradeDone {"66003": [1002631]}` through `r_quest_state`. A re-talk plays 94 directly.
   - Without the key, a re-talk plays 5. The host answers a repeat with accepted, and 94 follows: the safety net.
9. **retrade.**
   - A re-talk plays 5 again. Confirm sends hand-over. The host answers accepted (synthetic), and 94 plays.
   - A refusal `already-credited` still ends with result 0. This guards the off state on the host.
10. **Off.**
    - With `OF_QUEST_TRADE_SINGLE_RETRY` unset, today's behaviour is unchanged: the silent finish, and the existing `:317-325` checks.
    - With the switch set, 66207 per-npc re-talks still finish silently: the measured 66207 behaviour.
11. **`_base_interaction` for 65938.** Seq 255, 1003244, returns plan [90] with role reward. A synthetic single row whose base plan head is not afterScene falls back to the trade replay with the note.
12. **Generator check.** `build_trade_multi.py --check` passes. A doctored afterScene fails the new precondition.

Add to the runner unset list in `work/e14/run-suites.sh`, as for the other OF_* switches: `OF_QUEST_TRADE_SINGLE_RETRY`.

## 10. Launcher and live checklist lines (for the implementer)

**Play-Trial.cmd.** Add after the existing `set` lines. One line turns it off: `set OF_QUEST_TRADE_SINGLE_RETRY=0`.
```
set OF_QUEST_TRADE_SINGLE_RETRY=reward
```
- It needs `OF_QUEST_TRADE_MULTI=1` and `OF_QUEST_ALLOW_HANDOVER=1`, which the trade-multi capability enables. Alone it changes nothing.
- Play-Original.cmd stays unchanged.

**Proposed entry for work/e28/live-checklist.md** (the file does not exist yet):
```
- trade-single-retry (INFERRED, OF_QUEST_TRADE_SINGLE_RETRY=reward): 66003 at 佛茹阿爾 1002631 seq 255 - confirm the trade, press Esc on the reward window, talk again: expect the reward window (scene 94) without the trade window, then take it -> quest complete once; also rezone between Esc and re-talk. If the reward window does not open or the quest cannot be completed, set OF_QUEST_TRADE_SINGLE_RETRY=retrade (trade window again, items kept until completion); 0 = old behaviour.
```

## 11. Quests unblocked

**The two installed single rows** (data/original-client/quests/trade-multi.json):

| Quest | Name | What this capability changes | Still closed by | Definition source lane |
| --- | --- | --- | --- | --- |
| 66003 | 芳香的陸上勇者 (Lv5, Limsa) | Esc on reward 94 no longer makes the quest unfinishable. The happy path already completed in live3 (F34629). | eobj-interact (trial / allow-list only). Not naturally reachable: prerequisite 66002 is upstream not playable (arr-quest-status-v2.json). | Trade row: work/e26/tools/build_trade_multi.py (E27-handover). Definition: gap-order-6 (`data/original-client/quests/e27-gap-order-6/66003.json` is in that lane's FINAL patch and not yet in the tree). Trial file: `data/original-client/quests/trial/66003.json`. |
| 65938 | 土地的希望 (Lv10, Limsa) | The same, for reward scene 90 at 利爾夫 1003244. | event-enemies (S2 only). The trade initiator is OPEN (Codex A17: the scene map binds trade scene 6 to EObj 2001257 at seq 1; the NPC variant is a labelled candidate). | Trade row: build_trade_multi.py. definitionLane null (v2). Trial file: `data/original-client/quests/trial/65938.json`. No wave lane defines it. |

This capability alone unblocks neither quest from closed to playable. It removes a stuck state that 66003 hits in trial play.

**Affected once trade-multi is served generally.**
- plan.md:21 says 151 quests with a trade.
- My count over `data/original-client/quests/scenes/<id>.json`, restricted to the 521 ids of arr-quest-status-v2.json:
  - **167** quests have an interaction scene with role `item-hand-over` or `handsOverItems`, or an unusedScenes record with role `item-hand-over`.
  - **101** have such a scene inside a seq-255 (report) interaction.
- The counting rules differ, so the 151 is not reproduced here (OPEN which rule plan.md used).
- Only quests that receive a `single` row are affected. Without a row they stay on the legacy report hand-over, which is already idempotent.

**Codex alternatives.** There is no `work/codex/takeover2/trade-single-retry` and no takeover2 lane for trade-multi.
- `work/codex/takeover2/gap-order-6/STATUS.md:20` audits 66003 only for the order-dp rows and leaves "66003 額外的場景 5 交易流程仍待核實" OPEN.
- The gap-order-6 FINAL HOOKS H4 says the same.
- live3 item 2 has since MEASURED the 5 -> 702 -> 94 flow for 66003 (F34043-F34639). That closes H4's trade-flow question for the first trade, but not for the retry.
- No proposal to choose between.

## 12. OPEN

1. Whether the client lets the player confirm a replayed trade window when the UI8BH nibble is 0. This only matters for the `reward` safety net and the lost-list case without the sync key.
2. Whether the original server removes the event item at the trade or at completion. This decides whether `retrade` or `reward` matches the original. The only clue is Sapphire 3.3 for 66079.
3. Esc on scene 94 / 90 itself. INFERRED from 66131.
4. The 65938 trade initiator (A17).
5. The 151 count rule.
