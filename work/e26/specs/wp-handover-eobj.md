# wp-handover-eobj: implementation spec for two work packages (2.0 main story)

WP-A = multi-NPC item hand-over (quests 66207, 65856, 66039, 65938, 66003).
WP-B = event-object (EObj) interaction and trial install (65913, 66003 now; 65711, 65981, 69391 when data arrives).

Status: SPEC ONLY. Written from a static read of the tree on 2026-12-12. Nothing was built, run, started or measured by the author. Nothing here proves client behaviour.
Labels: MEASURED-live (seen in a client log, file:line) / MEASURED-static (read from local data or code, file:line) / INFERRED / OPEN. Codex material (`work/codex/**`) and the R10 folder are clues, never MEASURED.
Line numbers are "as read" on a tree where `event_flow.py`, `bridge_front.py`, `scene_flow.py` are being edited by another agent right now (git status: M on all three). Always re-anchor by function name; the line is only a hint.
Interpreter for every python command below: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`.

---------------------------------------------------------------------------------------------------
## 0. Ground facts both packages rely on

### 0.1 What is MEASURED-live today (one fact each, with the log line)

| Fact | Evidence | Caveat |
| --- | --- | --- |
| NpcTrade window cancel returns an empty param list, confirm returns `[1]`, both on the ordinary scene-return carrier (710 family, not a yield). After the quest tail (2 dwords) is stripped. | `docs/original-client-play.md:4458`; `work/original-client-run/logs/play-1797087540-front.log:3356` and `:3413` (cancel, `returned []`), `:3457` (confirm, `returned [1]`). Raw: cancel = IPC op=710 len=16 `...0400 0002...` (scene 4, count byte 2 = tail only, log `:3350-3352`); confirm = op=486 len=24 `3802010004000003 01000000 0000...` (count 3 = `[1,0,0]`, log `:3453-3454`). | Quest 66104 at Ul'dah 131, handled by `intro_tour.py` (an own path, not `scene_flow.SceneRun`). Whether `SceneRun`'s `item-hand-over` branch (`scene_flow.py` `on_return`, role `item-hand-over`) sees the same shape is INFERRED. The log text still says "M2 unmeasured" because the string was written before the run. |
| Clicking a client-placed NPC or aetheryte sends Talk 766 with target = (layout instance id, type 1). | `docs/original-client-event-packets.md:154,189-194`; `work/e26/ref/eobj-area.md` section 3c (61 samples, 4 log files). | Nothing recorded for a quest EObj. |
| In the starting zone 182 the client sent only target selection (CT 3), not Talk 766. Cause OPEN. | `docs/original-client-play.md:4459,4466`; `work/codex/live-support/evidence.md` "182" section. | This is the template for the "select-only" carrier in WP-B. |
| A click on a server-spawned duty object produced no 766 in the zero-input batches (count 0). Not a measurement of a click. | `work/e26/ref/eobj-area.md` 3c row 3. | |

### 0.2 What is MEASURED-static and decides the design

| Fact | Evidence |
| --- | --- |
| Rules `QuestRules.HandOver` advances a `deliver-item` step at the FIRST NPC and keeps no per-NPC record. This is where early completion happens (not in the front: `SceneRun` already suppresses its own `talk` op after a confirmed hand-over, `scene_flow.py` `on_return` last block, condition `'handOverConfirmed' not in self.outcome`). | `src/Reimagined.Runs/ClientQuests.cs` `HandOver` (~503-511): `if (st.Type == "deliver-item") { p.Seq = q.NextSeq(p.Seq) ?? 255; InitCounters(q, p); }` |
| `Talk`/`Emote` already count distinct NPCs through `Credit()` and `QuestProgress.Credited` (persisted set). `HandOver` does not use it. | `ClientQuests.cs` `Credit` (~358), `Talk` (~392), `Emote` (~384). |
| 66207 seq 1 and 65856 seq 2 will not count even if `Credit` is reused: the ToDo rows are `qty 0 / counterMax 3` (66207 UI8AH) and `qty 4 / counterMax 4` (65856 UI8AH), and `QuestCatalog.Load` only keeps a counter when `qty > 0` and takes the max (`ClientQuests.cs` Load, "todos" loop). So 66207 gets `Qty=0, TodoCounter=null`; `InitCounters` seeds a ToDo counter only for `IsObjectiveType` steps, and `deliver-item` is not in that list. | `data/original-client/quests/definitions-e25d.json` (66207 step 1 `todos`), `ClientQuests.cs` `IsObjectiveType` (~442), `InitCounters` (~433). |
| The event item the client shows in the trade window is a quest-variable count (nibble), per sequence: 66207 seq 0 UI8BH, seq 1 UI8CH, seq 255 UI8CL (item 2000463); 65856 seq 1 UI8BH, seq 2 UI8CL (2000239); 66039 seq 1 UI8CH, seq 255 UI8BH (2000369); 65938 seq 1 and 255 UI8BH (2000342); 66003 seq 2 UI8CH, seq 255 UI8BH (2000347). Neither side seeds any of these today except the intro tour (`RunService.IntroTour.cs`, `ItemCounter`). | `data/original-client/quests/scenes/<id>.json` key `eventItemVars` (label `client-lua-static`); `src/Reimagined.Runs/RunService.IntroTour.cs` (`p.Counters[row.ItemCounter] = 1`). |
| Offer gate today: `_available` refuses a quest with capability `hand-over` unless `OF_QUEST_ALLOW_HANDOVER=1`; the host refuses the op `hand-over` with `hand-over-disabled` without the same variable. | `event_flow.py` `_available` (~394), `src/Reimagined.OriginalFront/QuestHost.cs:116-117`. |
| `QuestCatalog.Load` throws for 66039 (kill row with `bnpcNameId: null` and no counter) and 65843. One throwing quest in the merged trial catalog breaks the whole host catalog. | `work/e26/specs/stations-5-16.md` CRITIQUE "Confirmed"; `work/codex/live-support/objectives/STATUS.md` A13; `ClientQuests.cs` Load (`kill without counter`). |

### 0.3 Which quest has what (MEASURED-static, `definitions-e25d.json` + `scenes/<id>.json`)

| Quest | In playable.json / trial file | Capabilities (data) | Hand-over shape | Scene map readiness |
| --- | --- | --- | --- | --- |
| 66207 美味的慰勞品 (Lv4, prev 66131, territory 141) | neither | `hand-over` | seq 1 `deliver-item`, 3 NPCs 1004599/1004600/1004601, each its own interaction, trade scene then talk scene (1->2, 4->5, 7->8), item 2000463 x1 each, ToDo UI8AH 0/3. Report 1003995 scene 10 (reward). | order-dp (INFERRED order), `mappedForPlay: false` |
| 65856 成功的兩面 (Lv9, prev 65843, 141->130) | neither | `hand-over`, `quest-battle` | seq 2 `deliver-item`, 4 NPCs 1002948-51, scenes (3->4, 6->7, 9->10, 12->13), item 2000239 x1 each, UI8AH 4. Seq 3 has NO scene mapping (`stepsWithoutMapping [3]`). Seq 5 quest battle QB18 (prompt on NPC 1002952, scenes 16->17). | structure for seq 2 |
| 66039 奪回娜夏孔雀石！ (Lv10, prev 65864, 140) | neither | `event-enemies` (hand-over NOT listed) | seq 255 report: NpcTrade 2000369 x3 (scene 10, `ret==1` -> scene 11 reward) on NPC 1002061. | mapped, but see 0.2: `Load` throws |
| 65938 土地的希望 (Lv10, prev 65933, 134->138) | `trial/65938.json` | `event-enemies` | scene 6 = `item-hand-over` (2000342 x1) is bound to EObj 2001257 at seq 1 (non-completing); report 1003244 plays scene 90 (reward) only. Codex A17: initiator conflict, native trade at PC 6, text key LYULF. | mapped; initiator OPEN |
| 66003 芳香的陸上勇者 (Lv5, prev 66002, 134) | `trial/66003.json` | `eobj-interact` | scene 5 (`item-hand-over`, 2000347 x3 "黑土") is in `unusedScenes`; report 1002631 plays scene 94 (reward) only. Codex: "5 trade, 94 reward". | order-dp; scene 5 not bound |

Prerequisite check (MEASURED-static): 66002 (prev of 66003), 65843 (prev of 65856), 65711, 65981, 69391, 66086, 66039 are not in playable.json. For aids: `/say questgrant <id>` marks a quest completed without reward (`bridge_front.py` `questgrant`, needs `OF_QUEST_TEST_AID=1`), so a chain can be bypassed for measurement.

---------------------------------------------------------------------------------------------------
## 1. File ownership (each shared file has exactly one owner)

| File | Owner | Rule for the other package |
| --- | --- | --- |
| `work/original-client-run/event_flow.py` | WP-A | WP-B adds NO hunk. Its hooks (`stn.resolve_eobj` and `stn.eobj_route` in `on_talk`, `stn.rewrite_rules` in `_scene_apply`) already exist. If WP-B phase 2 needs a new client packet kind, it asks WP-A for one extra line in `on_client` (see B-6). The other agent's current edits must be merged first. |
| `work/original-client-run/scene_flow.py` | WP-A (only if a test shows a defect in the `item-hand-over` branch) | WP-B never edits it. |
| `work/original-client-run/bridge_front.py` | WP-B (log lines, optional carrier tap only) | WP-A adds NO hunk: its front hook is installed from `EventFlow.__init__` the way `intro.install` is. |
| `work/original-client-run/station_flow.py`, `quest_trial.py` | WP-B | WP-A does not edit; WP-A reads `station_flow.allow_list()` never. |
| `src/Reimagined.Runs/ClientQuests.cs` | WP-A | WP-B phase 3 (per-object counters) is sequenced AFTER WP-A merge and adds one line in `Interact` plus a NEW file. |
| `src/Reimagined.Runs/RunService.Quests.cs`, `src/Reimagined.OriginalFront/QuestHost.cs` | WP-A | WP-B none. |
| `src/Reimagined.OriginalFront/Program.cs`, `StationTrial.cs` | nobody in this round | |
| `src/Reimagined.OriginalFront/QuestTrial.cs` | WP-B (per-file load isolation) | WP-A does not edit. |
| `data/original-client/quests/station-trial.json` and `work/e26/tools/build_station_trials.py` | WP-B | WP-A's one cross-package request (list 65856) is a one-line data request, see A-8. |
| `data/original-client/quests/trial/65913.json, 66003.json, 65938.json, 65915.json, ...` (existing) | WP-B (generated) | WP-A never edits them. WP-A's need for 66003/65938 is served by an in-memory overlay (A-4), not by changing these files or `scenes/*.json`. |
| `data/original-client/quests/trial/66207.json`, `trial/65856.json` (NEW) | WP-A | generated by a new WP-A tool, see A-6. |
| `scenes/<id>.json`, `playable.json`, `definitions-e25d.json`, `work/codex/**` | nobody (read-only) | |

New-file names are unique per package (`trade_multi*`, `QuestTradeMulti*`, `build_trade_multi.py`, `trade-multi.json` for A; `eobj_*` / `wp_b_*` for B). Merge order: WP-A (rules + front hand-over) and WP-B phase 1 (no code) can run in parallel; WP-B phase 3 after WP-A.

---------------------------------------------------------------------------------------------------
## 2. WP-A: multi-NPC item hand-over

### A-0 Goal and non-goals
Goal: for a step whose quest data lists N NPCs that each take one trade, the player can deliver to each NPC separately; cancel changes nothing; each confirm credits exactly that NPC once; the step advances only when all N are credited; the event item count shown by the client goes down by one per trade.
Non-goals: no item-inventory model (event items are quest variables, not inventory rows); no quest battle (65856 stops at seq 3, see A-9); no kill/EObj upstream steps of 66039/65938 (their gates belong to Codex data and WP-B).

### A-1 Switches
| Switch | Read by | Default | Meaning |
| --- | --- | --- | --- |
| `OF_QUEST_ALLOW_HANDOVER=1` | both (existing) | off | existing opt-in; still required. |
| `OF_QUEST_TRADE_MULTI=1` (NEW) | front AND rules host, read on every call, never cached | off | enables the per-NPC path for quests listed in `data/original-client/quests/trade-multi.json`. Without ALLOW_HANDOVER it does nothing and logs `TRADE-MULTI ignored: needs OF_QUEST_ALLOW_HANDOVER=1 and OF_SCENES_NEW=1`. |

Off-state requirement (closes the hole where trial files + ALLOW_HANDOVER but no MULTI would still complete early):
1. Every quest in `trade-multi.json` carries a NEW closed capability token `hand-over-multi` in its `capabilities`. It is in neither `event_flow.SUPPORTED_CAPABILITIES` nor `ClientQuests.FrontServedCapabilities`, so with the switch off `_available` (front) refuses to offer it (`unsupported_capabilities`) and the host `Reachable` treats it as unserved. `trade_multi.apply()` removes the token in memory only when the switch AND ALLOW_HANDOVER AND `plans.scenes_new` are on (same pattern as `station_flow.apply`).
2. Host: a NEW arm in `QuestHost.Handle` placed BEFORE the existing `"hand-over" when ... == "1"` arm: `"hand-over" when TradeMulti.Handles(q) && !TradeMulti.On => refused "trade-multi-off"`. So even with TEST AID accept (`QuestAccept` has no capability check, MEASURED-static in the CRITIQUE section of stations-5-16.md) the legacy early-completing `HandOver` can never run for these quests.
3. `tools/claude/check_capabilities.py` must still pass: neither capability set is edited (token is trial-only).

### A-2 Data contract (NEW file `data/original-client/quests/trade-multi.json`, generated)
Schema 1. One row per quest, one `trades` row per step:
```
{ "questId": 66207, "evidence": "definitions-e25d.json + scenes/66207.json (client-lua-static eventItemVars)",
  "items": [ { "eventItemId": 2000463, "name": "黃昏捲餅" } ],
  "trades": [ { "seq": 1, "mode": "per-npc", "counter": "UI8AH", "need": 3,
                "npcs": [ { "enpc": 1004599, "tradeScene": 1, "afterScene": 2, "perTrade": 1 }, ... ] } ],
  "seeds":  [ { "seq": 1, "var": "UI8CH", "count": 3, "basis": "INFERRED: 3 NPCs x 1; ToDo counterMax 3" },
              { "seq": 255, "var": "UI8CL", "count": 0, "basis": "client-lua-static eventItemVars; nothing left after the last trade" } ],
  "scenePatch": null }
```
Rules for the generator `work/e26/tools/build_trade_multi.py` (NEW, WP-A; `--check` mode like `build_station_trials.py`): reads only `definitions-e25d.json`, `scenes/<id>.json`, `npcs/<territory>.json`; refuses (exit 1, writes nothing for that quest) when a listed NPC has no `item-hand-over` interaction at that seq, when `need != len(npcs)` unless explicitly overridden with a stated basis, or when the quest would make `QuestCatalog.Load` throw (66039). Never writes `playable.json`, `scenes/*`, `trial/65913.json` etc., or anything under `work/codex`.

Rows to generate in this round:

| Quest | Mode | Content | Status |
| --- | --- | --- | --- |
| 66207 | per-npc, seq 1, need 3 | NPCs and scene pairs from section 0.3; seed UI8CH=3 at seq 1; UI8CL at seq 255 = 0 | PILOT (hand-over is its only capability) |
| 65856 | per-npc, seq 2, need 4 | scene pairs 3/4, 6/7, 9/10, 12/13; seed UI8BH=4 at seq 1, UI8CL=4 at seq 2 (carry) | data row yes; offered only with A-8 |
| 66003 | single (report trade), seq 255, need 1, qty 3 | `scenePatch`: seq 255 actor 1002631 playPlan `[5, 94 when ret[0]==1]`; seed UI8BH=3 on entering 255 (carry of the 3 collected soils) | INFERRED link 5->94 (Codex: "5 trade, 94 reward", `verified` only statically) |
| 65938 | single (report trade), seq 255, need 1, qty 1 | `scenePatch`: add interaction seq 255 actor 1003244 playPlan `[6, 90 when ret[0]==1]`; the existing seq-1 interaction of EObj 2001257 (scene 6) stays untouched and stays refused by WP-B's gate (`hand-over interaction needs OF_QUEST_ALLOW_HANDOVER=1`) | initiator OPEN (Codex A17); the NPC variant is a labelled candidate |
| 66039 | single (report trade), seq 255, qty 3, NPC 1002061 | NO trial file, NO row emitted; generator prints `66039 blocked: QuestCatalog.Load throws (null bnpcNameId); wait for Codex B5/A13 data` | BLOCKED |

### A-3 Rules host (NEW code, `src/Reimagined.Runs/`)
1. NEW file `QuestTradeMulti.cs`: `TradeTable` (loads `trade-multi.json` once per host start; path next to `playable.json`, same discovery as `QuestTrial.Resolve`; file missing = empty table), `static bool On` (reads `OF_QUEST_TRADE_MULTI` and `OF_QUEST_ALLOW_HANDOVER` on every call), and `QuestRules` support methods (static helpers taking `QuestRules`/log/def; `QuestRules` is `sealed` and not partial, so they are static helpers or extension methods).
2. `ClientQuests.cs` (WP-A owned) hunks:
   - `HandOver(...)`: first lines `if (TradeTable.Find(q.Id, p.Seq) is { } row && TradeTable.On) return TradeMulti.HandOverMulti(this, log, q, p, row, npc);` otherwise unchanged (legacy behaviour byte-identical, see tests).
   - `Advance(...)` and `Accept(...)` (after `InitCounters`): `TradeMulti.Seed(q, p)` when `On` (sets the item nibble and the ToDo counter to 0 for the new seq; see A-2 `seeds`, carry rule below). `InitCounters` itself is not changed (shared with all quests).
   - `CompleteBlock(...)` (hardening): when a `single` trade row exists for the report step and the trade was not credited, return `"trade-first"`. Optional but recommended so a stray `complete` op cannot skip the trade.
3. `HandOverMulti` algorithm (all refusals are `(false, reason, null)`, no mutation):
   - `not-active` if the quest is not active; `not-a-hand-over-step` if `p.Seq != row.Seq`; `wrong-npc` if `npc` not in `row.Npcs`.
   - `already-credited` if `npc` is in `p.Credited` (key = the NPC's ENpcBase id, which is below 2^32, so it never collides with the EObj `(eobj<<32)|instance` keys).
   - `no-item` if the item nibble (`row.ItemVar` of this seq) is below `perTrade`.
   - Else: `Credited.Add(npc)`, `Counters[row.Counter] = Credited.Count`, `Counters[itemVar] -= perTrade`. If `mode == per-npc` and `Credited.Count == need`: `Advance(q, p)` (the shared private method, so credited is cleared and counters re-initialised) and return the new entry. If fewer: return `View(q.Id, p)` with the same seq (no early completion). `mode == single` never advances (the reward scene's `complete` op ends the quest, exactly like the legacy report-step hand-over).
   - Carry rule for seeds: when entering a seq whose `eventItemVars` row names a different nibble than the previous seq, the new nibble starts with the previous nibble's remaining count and the old nibble is cleared (INFERRED; only affects what the client's key-item list shows).
4. `QuestHost.cs` hunks (WP-A): the `trade-multi-off` arm (A-1), and `QuestResult(...)` gains one optional field `tradeDone: int[]` (the NPC ids credited so far) from the quest's `Credited` set, emitted only when the quest has a trade row and the switch is on. Persistence: `Credited` is already a persisted `SortedSet<long>`; add a check that a save/load round trip keeps it.
5. `RunService.Quests.cs` `QuestHandOver`: unchanged signature; it calls `rules.HandOver` which now branches.

### A-4 Front (NEW file `work/original-client-run/trade_multi.py`, 3 guarded hooks in `event_flow.py`)
Module API (all functions test `on()` first; with the switch off every function returns before doing anything, like `station_flow`):
- `on()`; `table(path=None)` (cached by mtime like `station_flow.allow_list`); `describe()`.
- `apply(plans, supported, log)`: for quests in the table whose `capabilities` contain `hand-over-multi`: requires `on()`, `OF_QUEST_ALLOW_HANDOVER=1`, `plans.scenes_new`; removes the token from a deep copy (`plans.quests[qid] = copy`) and logs `TRADE-MULTI quest <id> enabled ...; TRIAL, never played in the client`. Otherwise logs why not.
- `install(flow)`: wraps `flow.scene_docs.get` with an in-memory overlay that applies `scenePatch` rows (deep copy, own cache dict; the on-disk scene docs and `quest_trial.scene_docs` are untouched). Contract with WP-B: the overlay must leave every interaction of other seqs byte-identical (in particular 66003 seq 2 and 65938 seq 1, which `station_flow.pick_interaction` reads); a test asserts it by hash.
- `pre_route(flow, s, step, qid, base, act)`: called from `_route_Quest` for an active quest before `scene_interaction`. If the quest has a trade row at `act['seq']`, `base` is one of its NPCs and `flow.trade_done[qid]` (filled from `tradeDone` in rules answers, or from our own accepted hand-over) already contains `base`: finish the event without a scene (note `trade-multi: NPC <id> already delivered`) and return True. Otherwise return False and the normal path (`scene_interaction` -> `_scene_begin`) plays the trade scene.
- `note(msg)`: from `_apply_quest_msg`, store `tradeDone` for the quest.
Hooks in `event_flow.py` (WP-A owned file, merge on top of the other agent's edits): a guarded `import trade_multi as tm`; one line at the end of `EventFlow.__init__` (`tm.install(self)`, next to `intro.install`); one line in `_route_Quest` (active-quest branch, before `scene_interaction`); one line in `_apply_quest_msg` (`tm.note(msg)`). `bridge_front._events_build` is not touched: `apply()` is called from `EventFlow.__init__` too (after `plans` is final: the other callers `qtr.apply` and `stn.apply` already ran in `_events_build` before `EventFlow(...)` is constructed).

Existing behaviour that is reused as is (MEASURED-static in code, behaviour in client INFERRED): `scene_interaction` picks the interaction of the clicked NPC (`docs.interaction(qid, seq, actor_id=base)`), `SceneRun` plays the trade scene, on `params[0]==1` emits `quest-op hand-over {npc, seq, items, raw}` and then plays `afterScene` when the plan's `when` holds; on cancel (`stop=True`) no next scene, no rules op, `EventFinish` OK. The extra raw params after the leading 1 (Gridania variant `[1,a,b,c]` in `intro_tour.py` comments) are only logged.

### A-5 Tests to add (new files; none run by the author)
Python `work/original-client-run/test_trade_multi.py` (pattern: `test_station_flow.py` and `sr_flow` in `test_event_flow.py`, no sockets):
1. Off: with `OF_QUEST_TRADE_MULTI` unset the plans, `SUPPORTED_CAPABILITIES`, `_available` results and the legacy 65839/66155/65864 hand-over sequences are identical to a baseline snapshot taken before the change (hash of the step lists and of the rules messages).
2. Gate: ALLOW_HANDOVER without TRADE_MULTI -> 66207 not offered (token closed); TRADE_MULTI without ALLOW_HANDOVER -> not offered and a log line; both -> offered at Lv4 with 66131 completed.
3. Per-NPC: cancel on NPC1 (`return [0,0]`-tail form giving `[]`) -> zero rules messages, `EventFinish` result OK, quest unchanged; confirm NPC1 -> exactly one `hand-over` rules message with `npc`, `seq` 1 and raw; rules answer entry (seq 1, AH 1, CH 2) -> scene 2 plays; confirm NPC2, NPC3 -> final answer carries seq 255; a `talk` op is NEVER emitted in any permutation of the three NPCs (property test over 6 orders); repeat NPC1 after delivery -> finished without a scene.
4. Status/abort: status != 0 return, wrong scene return, and a refusal (`already-credited`, `no-item`) all end with exactly one `EventFinish` echoing handler/type/arg (invariant stated at the top of `scene_flow.py`).
5. Overlay: 66003 seq 255 plan `[5, 94]`; 65938 seq 255 NPC 1003244 plan `[6, 90]`; every other interaction doc hash-equal to the unpatched doc.
6. Generator: `build_trade_multi.py --check` clean; 66039 produces no row.
C# new project `tests/Reimagined.TradeMulti.Checks` (copy the csproj/Program pattern of `tests/Reimagined.StationTrial.Checks`): `HandOverMulti` on a synthetic catalog built from the real definitions rows of 66207 and 65856: all orders of the NPCs, no advance before the last, `already-credited`, `wrong-npc`, `no-item`, `not-a-hand-over-step`; counters/vars bytes after each step; `Credited` JSON round trip; legacy `HandOver` result for 65839 unchanged with the switch off and with it on; `trade-multi-off` arm in `QuestHost`; downstream-reachability snapshot (see risk R3).
Regression to run by the implementer after merge (not by this spec's author): `test_event_flow.py`, `test_scene_flow.py`, `test_station_flow.py`, the existing `Reimagined.Quests.Checks`, `tools/claude/check_capabilities.py`.

### A-6 Install
`OF_QUEST_TRIAL=66207` on BOTH sides (front `quest_trial.apply`, host `QuestTrial.Resolve`), `OF_SCENES_NEW=1`, `OF_QUEST_ALLOW_HANDOVER=1`, `OF_QUEST_TRADE_MULTI=1` on both. The trial file `trial/66207.json` is generated by `build_trade_multi.py` in the playable per-quest shape plus a `trial` block (copy the key set from `trial/66003.json`); `capabilities = ["hand-over", "hand-over-multi"]`. Scene maps: `scenes/66207.json` is read as is (`quest_trial.scene_docs` falls back to the normal folder when `trial/scenes/<id>.json` does not exist, MEASURED-static in `quest_trial.scene_docs.get`). No `trial/scenes/*` file is written for 66003/65938 (overlay instead); fallback only if the overlay proves unworkable: write `trial/scenes/<id>.json` and keep every seq-2 (66003) / seq-1 (65938) interaction byte-identical, because WP-B's `pick_interaction` reads that same document.

### A-7 Live measurement steps (owner operates; nothing was run)
Common setup (a COPY of the save under `state\original-client-runs\<name>`): front and host shell: `$env:OF_SCENES_NEW='1'; $env:OF_QUEST_ALLOW_HANDOVER='1'; $env:OF_QUEST_TRADE_MULTI='1'; $env:OF_QUEST_TRIAL='66207'; $env:OF_QUEST_TEST_AID='1'; $env:OF_OWNER_TEST='1'; $env:OF_SCENE_PROBE='1'`. Rebuild the host first (new `QuestTradeMulti.cs`, `QuestHost.cs`, `ClientQuests.cs`).

| # | Step | Expect (INFERRED) | Record |
| --- | --- | --- | --- |
| 0 | Start; log must show `TRADE-MULTI quest 66207 enabled` and `EVENTS ... hand-over on`. `/say setlevel 4`, `/say questgrant 66131`. | no `ignored` line | the two log lines |
| 1 | Ul'dah 141, 帕帕夏恩 1003995 (75.3, 2.1, 316.4): accept 66207. | quest in journal, ToDo "將黃昏捲餅交給衛兵" 0/3 | rules log `quest-result accept`; entry vars (UI8AH 0, UI8CH 3) |
| 2 | Open the key-item / event-item list. | 黃昏捲餅 x3 shown | screenshot description; if absent the seed-by-variable assumption (INFERRED) is wrong, note it and continue |
| 3 | Go to guard 1004600 認真的銀胄團衛兵 (126.0, 14.5, 278.5). Talk; in the trade window press CANCEL. | no rules op; quest unchanged; player can move | front lines: `SCENEPROBE return ... scene=4 params=[...]`, `quest return tail [...] stripped`, then `returned []`-equivalent; confirm the carrier is the 710 family like `play-1797087540-front.log:3356` (this is the first generic-SceneRun observation) |
| 4 | Talk again, place the item, CONFIRM. | `hand-over` op for NPC 1004600, answer accepted at seq 1 with AH 1, CH 2; scene 5 (thanks) plays; journal 1/3 | raw op/len/params; if the window has no item to place, or the client sends a yield (147 family) instead of a return, record `intro: YIELD`-style lines and stop: the carrier or the seed is wrong |
| 5 | Talk to 1004600 again. | finished with no window (front pre-check) | note: or the window opens again and the host answers `already-credited` (both acceptable, record which) |
| 6 | Deliver to 1004599 (89.9, 4.6, 425.4) then 1004601 (-62.4, 4.6, 261.3). | after the third: seq 255, journal "向帕帕夏恩報告"; NOT before | entries after each delivery; no `quest-op talk` in the front log |
| 7 | Report to 1003995. | scene 10 reward, quest complete, one reward | log, reward packet |
| 8 | Negative run (new save copy): unset `OF_QUEST_TRADE_MULTI` on both sides, keep ALLOW_HANDOVER. | 66207 is not offered; with `questop accept` aid, a hand-over op is refused `trade-multi-off`, quest does not advance | the refusal line |
| 9 | 66003/65938/65856 variants after the pilot passes (each needs its own upstream state: 66003 after WP-B's three soils, 65938 after the K1 kill, 65856 after A-8). Record who triggers the trade scene (NPC 1002631 / 1003244 and whether a window appears). | open | the initiator, scene numbers, params |
Pass criteria for WP-A phase 1: steps 3, 4, 6 observed once each; early completion absent; no stuck event mode after the cancel. Anything else stays OPEN; record it in `work/e26/live/` (new file `trade-multi.md`).

### A-8 Cross-package request (data only, to WP-B)
65856 also has the closed capability `quest-battle` and is not in `station-trial.json`, so `station_flow.apply` will not waive it. One line in `build_station_trials.py` `PILOTS` (WP-B owner) is needed, plus both-side `OF_QUEST_BATTLE=prompt`. Until then 65856 is simply not offered (this is the safe state).

### A-9 Honest scope and known stops
- Multi-NPC per-NPC delivery exists only in 66207 and 65856. 66039, 65938 and 66003 are single-NPC report trades (qty 3, 1, 3).
- 65856: after the 4th delivery the quest advances to seq 3 (talk to 1002947) which has no scene mapping: it stalls there, expected and to be recorded. Seq 4 (`1002955`/EObj 2001851) and seq 5 (QB18 prompt on 1002952) are WP-B/Codex territory.
- 66039: no trial file until Codex B5 (isolating filter) or complete data exists.
- Nothing grants or removes real inventory items; "acquire" and "deduct" are quest-variable changes made by our host (INFERRED display effect). Codex lists acquisition and deduction as OPEN for every trade (`work/codex/live-support/turn-in/STATUS.md` A17 table).

---------------------------------------------------------------------------------------------------
## 3. WP-B: event-object interaction and trial install

### B-0 Pinning the phrase "the three trial quests"
Three readings exist; the design covers all with one mechanism (a named install set of trial files loaded together):
- Set S1 (now): 65913 + 66003 (both `eobj-interact` only, trial files exist). Matches the task text "65913, 66003 now".
- Set S2 (live-batch "3 件需另裝入試驗名單"): 65913, 66003, 65938 (`work/codex/live-support/cities/live-batch.md` last line; 65938 additionally needs `OF_QUEST_EVENT_ENEMIES=1` on both sides and shares its trade with WP-A).
- Set S3 (later): 65711, 65981, 69391, when data arrives (section B-7).

### B-1 Facts about the objects (MEASURED-static, `data/original-client/npcs/<territory>.json` `eobjs`)
| Quest | EObj base | Layout instance id | Layer / layerSet | Position | Scene (plan, `scenes/<id>.json`) | Confidence |
| --- | --- | --- | --- | --- | --- | --- |
| 65913 (148) | 2000748 | 3800559 | QST_SubFst056 / 4 | (-189.2, 30.4, -98.8) | 1 (`empty-handler`) | order-exact |
| | 2000749 | 3800562 | same | (-164.1, 23.0, -86.2) | 2 | order-exact |
| | 2000750 | 3800569 | same | (-151.2, 14.4, -73.0) | 3 | order-exact |
| | 2000751 | 3800617 | same | (-169.3, 18.6, -72.1) | 4 | order-exact |
| 66003 (134) | 2001237 | 3929266 | QST_SubSea055_001 / 3 | (-129.4, 46.7, -192.5) | 2 | order-dp |
| | 2001238 | 3929267 | same | (-121.8, 46.0, -210.8) | 3 | order-dp |
| | 2001239 | 3929268 | same | (-132.9, 45.4, -228.9) | 4 | order-dp |
| 65938 (134) | 2001255 (levelRow 3927161), 2001256-59 | 3927155, 3927157, 3927159, 3927160 for 2001256-59 | QST_SubSea105_001 / 5 | see `npcs/134.json` | 1 / 5 / 6 / 95 / 96 | order-dp; only 2001255 selectable per Codex (PC listing), clue |
`questUses` is empty in the npcs table for 66003 and 65938 (Codex A16: 13 targets all empty; the link is the quest's own `targetEobj`). `definitions-e25d.json` `levelRow` is null for 66003 and 65938's four non-first objects; 65913 has levelRows equal to the instances. Quest data for 65913 and 66003 each have distinct EObj bases per object, so `Interact`'s base-only key (`Credit` with `need`) counts them correctly: 4 distinct bases for 65913 (UI8AL 0..4), 3 for 66003 (UI8AH 0..3). The step has no per-object counter split.
Event actions (MEASURED-static from `station-trial.json`): 65913 `EVENT_ACTION_SEARCH = 1`; 66003 `EVENT_ACTION_SEARCH = 1`, `EVENT_ACTION_PROCESS_MIDDLE = 16`. The cast time (EventAction Time column) was not read locally: OPEN.

### B-2 Placement resolution (existing code, what it already covers)
`station_flow.resolve_eobj(flow, target)` (as read ~177): low dword of the 766 target = layout instance id, looked up in `flow.table.doc['eobjs']` (placement table, type byte not required to be 1 and logged as `targetType`); fallback = a `targetEobj[].levelRow` of the current step of an active quest. Both cover S1 (65913 via table and levelRow; 66003 via table only, because its `levelRow` is null). `EventFlow.on_talk` consults it only when `table.resolve_target` returns None and `OF_QUEST_EOBJ=1`. `station_flow.route_quest_eobj` then runs `pick_interaction(docs, qid, seq, base)` and `SceneRun`, and `rewrite_rules` turns the completing `talk` op into `interact {questId, seq, eobj, instance}`. On the host `QuestInteract` -> `QuestRules.Interact` checks the EObj base and, when the quest data names an instance, that instance; `Credit` counts distinct bases.
What phase 1 must NOT change: this chain. It is complete for S1 as engineering; its only unknown is the click carrier.

### B-3 The click carrier (OPEN). Candidates with evidence from our docs
| # | Candidate | Evidence for | Evidence against / gaps | Test in phase 1 |
| --- | --- | --- | --- | --- |
| C1 | Talk 766, target (layout instance id, type 1), handler = quest id (0x1xxxx) | 766 build site 0xb718ec, layout `{u64 target, u32 handler, u32 0}` MEASURED-static (`docs/original-client-event-packets.md:47,154`); NPC and aetheryte clicks MEASURED-live with target = instance id, type 1 (`eobj-area.md` 3c); quest listener rows of EObjs are event type 1 (906 rows, `eobj-area.md` section 1) | no click on a quest EObj ever logged; whether the client draws quest EObjs itself and when they are targetable is OPEN (`docs/original-client-event-packets.md` check 1) | `SCENEPROBE start kind=Talk ... target=0x1<instance> = eobj <base> layer <layer>` (decoder in `scene_probe.py` `tap`) |
| C2 | Talk 766 with a handler that is NOT the quest id (EObj Data column) | aetherytes and shops use their own handler classes 0x5xxxx/0x40047 (`event_flow.py` `on_talk`, `handler_kind`); TC EObj has `Data` | `eobj_route` leaves non-Quest handlers on their old route, so a click would be answered by the safety net (start+finish) and nothing credited | same line; read `handler=` |
| C3 | 953 ActionResult (event type 18) on the object | listener type 18 has 59 EObj rows; 953 `mov r9b, 0x12` (`eobj-area.md` section 1, INFERRED-strong) | for quests 65913/66003 the listener rows are type 1 per `scenes` triggers `interact-eobj`; no live sample of 953 | `SCENEPROBE start kind=ActionResult` (decoded by `event_packets.decode_client` opcode 953) |
| C4 | 994 (type 2 emote start) | only for emote steps | not applicable to these quests | included only to rule it out |
| C5 | Type 8 EventItem (item used on object) | 46 EObj rows | not a click carrier; applies to 65843-type quests; no send site found | ruled out |
| C6 | 434 WithinRange | range quests | EObj click is not a range event | ruled out |
| C7 | Select-only (CT 3, nothing else) | exactly the 182 behaviour (`docs/original-client-play.md:4459,4466`) | cause OPEN; candidates: object not targetable until the quest state says so, out of interact range (`CheckInteractRange` 0xb709f0, `docs/original-client-event-packets.md`), object not drawn | no `SCENEPROBE start`; look at the raw `IPC#... op=` lines around the click |
| C8 | Nothing sent (client-local handling) | `docs/original-client-event-packets.md` 6a "client-local branch" | would mean the quest EObj is a client-local Lua event; then no server path exists | no IPC line at all |
Also record, for every click: the spawn/visibility question ("is the object drawn and highlighted?"), `ObjectSpawn` byte 2 semantics are INFERRED (`eobj-area.md` 3b: byte 2 is `not_targetable` in Kawari; the code parameter is named `targetable`, default 1) and the sub-switch `OF_QUEST_EOBJ_SPAWN` already exists for that.

### B-4 Phase 1: measurement, NO code change
Switches: `OF_SCENES_NEW=1; OF_QUEST_TRIAL=65913,66003; OF_QUEST_EOBJ=1; OF_QUEST_TEST_AID=1; OF_OWNER_TEST=1; OF_SCENE_PROBE=1` on the front; host needs `OF_QUEST_TRIAL=65913,66003` only. Save copy.
Prereqs by aid: 65913: `/say setlevel 10`, `/say questgrant 65912`; 66003: `/say setlevel 5`, `/say questgrant 66002` (66002 is in no list, the aid marks it completed without reward, so the 66003 offer gate `previous` passes).
Order: S1 install both at once (this is the "install together" test), then play 65913 first (steps in `work/e26/live/stations.md` section 3 table apply unchanged), then 66003 (issuer 加肯特 1002627 (203.4, 111.7, -213.9); then 羅特威達 1002629 (52.8, 64.5, -185.7); soils at the three positions in B-1; report 佛茹阿爾 1002631 (0.0, 57.9, -308.8)).
For the first click on each of the two quests record: (1) is the object drawn, can it be targeted; (2) the raw `IPC#<n> op=<opcode> len=<len>` lines from the click to the next server packet (any opcode); (3) the `SCENEPROBE start` line; (4) `station eobj:` lines (`target type N`, plan, `completesStep`); (5) whether a cast bar or any animation plays; (6) the host line `quest-result interact accepted/refused: <reason>`; (7) repeated click on the same object (expected: rules refuse `already-credited`, event ends result 0, the scene is played once more by the front before the answer; record it, see B-6 gap).
Decision after phase 1: C1 confirmed -> nothing more is needed for S1 beyond fixes the log shows; C2/C3/C7/C8 -> B-6.

### B-5 Trial install of several quests together (mechanism, S1/S2/S3)
Today: front `quest_trial.apply` (per id, tolerant) and host `QuestTrial.Resolve` (merges every readable trial file into a copy of playable.json under `<stateDir>/quest-trial/`) already accept a comma list; `station_flow.apply` then waives closed capabilities only for quests in `station-trial.json` whose EVERY closed capability has its switch on. Gaps to close (WP-B):
1. Per-file load isolation on the host: `QuestTrial.Resolve` adds each file with only a shape check, but `QuestCatalog.Load` of the merged document throws on a bad quest (66039/65843 class) and disables ALL trial quests. Change: after `list.Add(...)` attempt `QuestCatalog.Load` on a temp copy; on exception remove that file's quest and `say("QUEST TRIAL: <id> rejected: <exception>")`. `work/codex/live-support/catalog/filter.patch` and `Filter.cs.in` are a clue for the same idea (read it as data; re-implement or apply after review; B5 in `stations-codex-requests.md`).
2. Front/host parity report: new tool `work/e26/tools/check_trial_install.py` (WP-B): for a given id list prints per quest: trial file present, closed capabilities, required switches (from `station-trial.json`), previous quests and whether each is in playable.json, level, issuer territory/position, and the missing `questgrant`/`setlevel` aids; exits 1 if a listed id has no file or two files claim the same id. `build_station_trials.py` gains a `installSets` block in `station-trial.json` (`S1`, `S2`, `S3` with the exact `OF_QUEST_TRIAL` string and switch list) so `describe()` can print it; `test_station_flow.py` asserts the block matches `PILOTS`.
3. Offer gate stays strict: a trial quest whose switch is off is not offered on the front (`stn.apply` leaves the capability closed; log `STATION quest <id> stays closed: also needs <switch>`).
Install-set reading check (to be done with the tool, by the implementer, listing what MEASURED-static tells now): downstream playable quests whose `previous` is a trial quest (66159<-65856, 66004<-66003, 69390<-65981, 65916<-65915, 65868<-69389). Because `Reachable` is recursive over `Previous` (`ClientQuests.cs` ~106-117, CRITIQUE in `stations-5-16.md`), merging a trial quest into the host catalog can change which of those downstream quests are "reachable" and therefore `RunService.QuestPlayable` and the interim skill lock while the trial list is set. Decide: accept and log, or keep the trial quests invisible to `Reachable` via a trial-only flag. This is a decision for the owner; the tool must print the affected ids.

### B-6 Phase 2 (conditional on phase 1; default off)
Only if phase 1 shows a carrier other than C1, add ONE new default-off sub-switch (suggested name `OF_QUEST_EOBJ_CARRIER=<kind>` where kind is `953` or `handler-any`) and keep all code in `station_flow.py`:
- C3 (953): `station_flow.on_other(flow, d)` for `d['kind']=='ActionResult'` with `d['target']` resolving by `resolve_eobj` and `d['handler']` a quest id -> same route as `route_quest_eobj`. `EventFlow.on_client` needs one new line before the `CLIENT_START_KINDS` safety-net branch: `if stn is not None and stn.on('eobj'): r = stn.on_other(self, d); if r is not None: return r`. This is the only touch on `event_flow.py` and it is requested from WP-A (owner of the file).
- C2 (handler not the quest id): `eobj_route` also maps a handler that is not of kind `Quest` to the active quest whose current-step `targetEobj` contains the resolved base (logged, sub-switch only).
- C7/C8 (select-only or nothing): no code; the answer is about visibility/targetability; next step is `OF_QUEST_EOBJ_SPAWN=1` (existing) with `OF_QUEST_EOBJ_SPAWN_HANDLER=0|<quest id>` as already described in `work/e26/live/stations.md` section 3, using the INFERRED byte-2 semantics.
- Known gap carried (not fixed here): a repeated click on a credited object replays the scene before the rules refusal. A fix needs the rules answer in `EventFlow.on_rules` (WP-A file); proposed as `stn.note_result` called from there after both packages merged.

### B-7 Deferred quests: what data must arrive and where it plugs in (Codex = clues, re-verify locally)
| Quest | Needs | Source offered by Codex (clue) | Local plug-in point | Rule gap that must be fixed first |
| --- | --- | --- | --- | --- |
| 65711 尋找測量器材 | placements and per-object counters of EObj 2000141 (AL1), 2000147 (BH2), 2000148 (BH2), 2000149 (BL1); Level/LGB instance ids 2538891, 2648853, 2648854, 2648855 | `work/codex/live-support/objectives/STATUS.md` A3 (layer 78674, area 148) | trial file step 1 `targetEobj[].levelRow` = instance (rules `TargetEobjPlacements` and front `resolve_eobj` fallback #2 both use it) plus `position`; add the four to the `eobjs` table only if the object must also be spawned | `Interact` supports ONE `TodoCounter` (the ToDo with the largest qty). With todos (1 AL, 2 BH, 1 BL) `Qty=2`, `TodoCounter=UI8BH`: two distinct clicks would advance the step wrongly. Needs per-object counter mapping: NEW `src/Reimagined.Runs/QuestObjectCounters.cs` + one line in `Interact`, after WP-A merged (ClientQuests.cs owner) |
| 65981 追蹤可疑者 | placements of 2000953 (3802075) and 2001194 (4202446) in no npcs table; QB11 | targets/STATUS.md A2 (layer 83208) | same, `levelRow` already in the definition | quest-battle is not served; `OF_QUEST_BATTLE=prompt` on both sides gives only the prompt (refused after Yes); `aid-win` is a labelled TEST AID; seq 2 -> 3 sequence and the second sword's appearance moment OPEN |
| 69391 森林面對的威脅 | egg EObj 2000010 instance 1450121 (an LGB instance, no Level row), 3 kills of BNpcName 120 (UI8BH), mixed kill+EObj step | objectives/STATUS.md A4 | step has `kills` and `targetEobj` together; `KillStepDone` ignores EObj, `Interact` requires an interact step type | mixed-step rule (EObj credit AL and kills BH both required): new rule file, cross-owner with Codex A4; do not install before it |
Installing S3 together: only after each file passes `check_trial_install.py` and the host isolation (B-5.1); expected `OF_QUEST_TRIAL=65711,69391,65981` order does not matter for the loader but does for play (69391 needs 65711 completed; 65981 needs 65737 and level 5; 65711 needs 69390 completed).

### B-8 Tests to add (WP-B, extend `test_station_flow.py`, plus its C# sibling)
1. Both-instance resolution table: for every object of B-1 (65913 x4, 66003 x3), a synthetic Talk 766 with target `(instance | 1<<32)` and handler = quest id resolves to the right base, plays the plan scene from the scene map, and emits `interact` with `eobj`/`instance`; wrong type byte still resolves and logs `target type`.
2. S1/S2 install-set test: `OF_QUEST_TRIAL=65913,66003` loads both plans, `station_flow.apply` waives `eobj-interact` only with `OF_QUEST_EOBJ=1`; with the switch off neither is offered; `installSets` equals `PILOTS`.
3. Host isolation (C#, `Reimagined.StationTrial.Checks`): a deliberately broken trial file (kill without counter) is rejected and the others still load; a merged catalog of S1 equals `QuestCatalog.Load` of playable.json plus the two quests.
4. Carrier tests (phase 2 only): 953 and handler-any are inert with the sub-switch off.
5. Regression: all existing `test_station_flow.py` cases unchanged; `check_capabilities.py` parity.

### B-9 Live steps beyond phase 1
Use `work/e26/live/stations.md` section 3 (65913) and add the 66003 and S1-together rows as new rows in a NEW file `work/e26/live/eobj-install.md` (that existing file is not edited by this spec). Each row cites B-3's carrier table and records exactly the seven items of B-4.

---------------------------------------------------------------------------------------------------
## 4. Risks (ranked) and unknowns

R1. Event item display and acquisition (WP-A): the trade window may need real item state the client reads from somewhere other than the quest variable nibble; if so the window is empty or the client sends a yield. Mitigation: live step A-7.2/4 decide before any other package work; the intro run only proves `[1]` after `ItemCounter=1` was set, not why the item was there.
R2. EObj carrier (WP-B): if quest EObjs are client-local or select-only (C7/C8), the whole eobj chain (65913, 66003, and 65711/65981/69391 later) is blocked until visibility/targetability is understood; the 182 precedent says select-only can happen.
R3. Catalog side effects of installing trial quests (both): one throwing file kills the merged host catalog (B-5.1), and `Reachable` recursion changes the playable/skill-lock set for downstream quests (66159, 66004, 69390, 65916, 65868) while the trial list is set.
R4. Scene order confidence (both): 66207 (order-dp), 66003 (order-dp), 65938 (initiator conflict) are INFERRED; a wrong binding looks like a quest bug in the client.
R5. Merge conflicts: `event_flow.py`/`bridge_front.py`/`scene_flow.py` are currently modified by another agent; WP-A's 3 hooks in `event_flow.py` and WP-B's possible `on_client` line must be applied on top of that tree, re-anchored by function name.

Unknowns to record, not to guess: EventAction cast time; whether the client shows trade items for per-seq nibbles exactly as seeded; the `EventStart` type/arg for an object-started quest event (default talk type used); the repeated-click UX; the Gridania trade return shape `[1,a,b,c]` for any later city.
