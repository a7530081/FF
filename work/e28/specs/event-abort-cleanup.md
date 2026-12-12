# Spec: event-abort-cleanup (E28, capability order 3)

Read-only spec writer, 2026-12-12. Nothing was built, run or played. Marks: **MEASURED** (file:line; `F` = line of
work/original-client-run/logs/play-1797112684-front.log, `C` = play-1797116599-front.log, `R` = play-1797112684-rules.log),
**MEASURED-static** (code or data read now), **REFERENCE** (reference folder, clue only, re-checked), **INFERRED**, **OPEN**.
Engineering checks of this spec never prove client behaviour; only a live session does.

## 0. Problem in one paragraph

The front keeps the open events in `EventFlow.open` (event_flow.py:661). A zone change throws the whole flow away without any
EventFinish: `zone_change` (bridge_front.py:4590) calls `_events_reset` (bridge_front.py:4613), which is `self.evflow = None`
(bridge_front.py:1027-1028). `EventFlow.release_all` exists (event_flow.py:934-939) but nothing calls it. The client still holds its
event, interrupts the scene itself after the new InitZone, sends a return with status 0x38, and the new flow ignores it
(event_flow.py:845-849, "no open session ignored"). The client then never sends FinishZoning, so the rules keep `HOLD field until the client is
ready`. The player sees a black screen and, after a later reload, stays "occupied in event". The only recovery seen so far is an extra
EventStart, EventPlay and EventFinish for the stuck handler.

## 1. Evidence

### 1.1 Live session 3 (MEASURED-live unless marked)

| # | Fact | Source |
|---|---|---|
| E1 | Stele Talk 766 `94453e00 01000000 1f020100 000018c3` → EventStart 721 `94453e00 01000000 1f020100 01000000 …` (target type 1) + EventPlay 502 scene 3, handler 0x1021f (66079), plan [3], QUEST-BATTLE PROMPT | F54707-F54713 (live3.md:80) |
| E2 | During the prompt the client sends only CT 119 `2b230000 00000000 0a000000 23000000 01000000 …` (CT 9003 [0,10,35,1]) and pings. There is no return | F54781/F54782 (live3.md:82) |
| E3 | The TEST AID travel at t=126.444 → zone change at 126.465 (no EventFinish sent), the client's 866 at 126.482, PlayerSpawn (BURST-B), then the new flow is built at 126.575 | front log 55590-55740 region (`E3 CMD travel`, `ZONE change -> 134`, `EVENTS flow for territory 134`) |
| E4 | 0.36 s after InitZone the client sends 710 `1f020100 0300 38 02 00000000 00000000` = handler 0x1021f, scene 3, **status 0x38**, count 2. The front logs `return for handler 0x1021f with no open session ignored (already finished)` | F55756-F55759 (live3.md:83) |
| E5 | No FinishZoning (CT 0xC9) follows that travel. The next `BRIDGE ready -> rules (client FinishZoning)` is at front line 56011 (t=211.78), after the `travel rezone` at 166.49 | front log line 56011; rules R773 `HOLD field until the client is ready (tick 134412)` and `HOLD released: client ready (tick 139533)` |
| E6 | After that reload, camera and Esc menu work but there is no movement and no actions. `scenetest status` / `finish all` report nothing open on our side | F59430, F59442 (live3.md:86) |
| E7 | **Recovery:** EventStart 721 `94453e00 00000000 1f020100 01000000 …` (same handler, target low dword 0x3e4594 with **type byte 0**, ev type 1, flags 0, arg 0) + EventPlay 502 `94453e00 00000000 1f020100 0100…` (scene 1, flags 0, no params) → the client answers at once with 710 `1f020100 0100 39 00 …` (scene 1, **status 0x39**, count 0) → EventFinish 177 `1f020100 01 00 0000 00000000 00000000` (type 1, **result 0**, arg 0) + Conditions 792 byte0 0x00 (16 B zero). The owner saw a "cutscene interrupted"-type message, then could move (POS move from t=367.0, ActionRequest at t=369.7) | F59742-F59753 (live3.md:86) |
| E8 | A non-zero return inside an **open** session is already answered with EventFinish result 0 + 792. The client continued normally. Status 0x32 ("do not ride", 65643 scene 5): `6b000100 0500 32 02 …` → EventFinish + 792 | C1009-C1015 (live3.md:143); event_flow.py:854-858 |
| E9 | Rules HOLD: `!clientReady` holds the field (Program.cs:1845-1855). Only the front's `ready` releases it (Program.cs:720-722). The front sends `ready` at the client's FinishZoning (bridge_front.py:695-697) or after the 120 s fallback (bridge_front.py:152, 604) | MEASURED-static |

### 1.2 Earlier sessions and docs

- EventFinish must echo the start's handler, type and arg, or the client's queue entry is not matched (MEASURED-static 0xb68893-0xb688a3,
  docs/original-client-event-packets.md:37). The player stays locked until EventFinish (INFERRED in the same file, :41).
- Condition 32 (OccupiedInQuestEvent) is set by the client at Talk and cleared by EventFinish only when the EventStart flags have bit 1. The
  front therefore sends Conditions 792 after every EventFinish, but not while zoning, because 792 overwrites BetweenAreas (E15 MEASURED,
  bridge_front.py:880-890 docstring of `_conditions_release`).
- An EventFinish sent **during a playing cutscene** (duty intro, 8 s fallback) left the screen black after the cutscene ended (E24 MEASURED,
  docs/original-client-play.md:3125). This is why the 150 s / 1800 s timers exist (event_flow.py:560-563) and why this spec never
  finishes a running cutscene on a timer while the player stays in the zone.
- Return status byte (+6) and its meaning (E21 static, event_flow.py:851-853): 0x32/0x33 cancelled, 0x35 busy, 0x39 no target, 0x40
  unknown handler, 0x4e range, 0x51 refused. **0x38 is not in that list.** INFERRED from E4: "interrupted by zone change". OPEN: the exact
  client meaning.
- REFERENCE (clue only, re-checked against local ids): Sapphire `ManSea005.cpp` (= 66079; QB id constant 35 at :47 matches the CT 9003 p3 = 35
  of E2 and data/original-client/quest-battles/index.json per work/e28/plan.md a1 #2). Its scene-3 return calls `eventFinish(player,
  eventId, 1)` and **then** `createAndJoinQuestBattle` (:133-134); its zone-reload scene also calls eventFinish before the reload (:150-151).
  So the emulator closes the event before every zone move. Path:
  D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quest_dispatch/source/sapphire/src/scripts/quest/mainquest/limsa/ManSea005.cpp.
  That scene is also played with HIDE_HOTBAR (:126). That flag belongs to qb-entry-ct9003, not to this spec.

### 1.3 Code facts the implementation depends on (MEASURED-static)

- The return goes through `_events_client` (bridge_front.py:964). Line 988 drops every event packet while `self.evflow is None or not
  in_world or zoning`, and line 972-987 answers only *starts* when no flow exists. A stale return must be checked **before** line 972.
- E4 arrived after BURST-B (in_world True, zoning False) and after the new flow was built. The registry of aborted events therefore lives on
  the bridge object, not on the flow (the flow is replaced at every zone).
- `zone_change` order (bridge_front.py:4590-4613): zoneline cancel → ACS 700 for a running client cast → `travel_cast_cancel` →
  `self.zoning = True; in_world = False` (:4602) → DeleteActor loop → scene-hold off → `_events_reset` → PrepareZoning/InitZone. Every zone move
  passes through it: rules `zone` (:2372), duty and quest-battle entry `_duty_zone_in` (:2512), `_rezone_here` (:4588). This is the single
  choke point.
- The TEST AID `travel rezone` already warns `events still open … (dropped with the flow; the client may keep them)` (bridge_front.py:1676-1678).
  It does not close them.
- `Session` keeps kind, handler, target, ev_type, arg (event_flow.py:634-641). The echo needs ev_type and arg. A nested SwitchTalk child points
  to its parent through ctx['parent'], and `_finish` closes the parent after the child (event_flow.py:682-684).
- A QB prompt scene is recognisable: `SceneRun.by_scene[cur]['startsQuestBattle']` and role `quest-battle-prompt` (scene_flow.py:238-246),
  `station_flow.py:509` `prompt = any(sc.get('startsQuestBattle') …)`.
- The player's death: `_apply_death` player branch (bridge_front.py:4033-4059). No event handling is done there.

## 2. Packets (byte layouts, payload after the 0x10 IPC header)

| Dir | Op | Size | Layout | Label |
|---|---|---|---|---|
| C→S | 710 (Return, ≤2 params; family 486/702/921/522/791/589/872, 512 ext) | 16 | +0 handler u32, +4 scene u16, +6 **status u8**, +7 count u8, +8 params u32[count] | MEASURED (event_packets.py:139-140, 192-199; E4, E7, E8 bytes) |
| S→C | 177 EventFinish | 16 | +0 handler u32, +4 ev type u8, +5 result u8, +6 pad u16, +8 arg u32, +0xc pad | MEASURED (event_packets.py:95-99; E7 bytes). Result 0 releases (E7). Result meaning otherwise OPEN (U4) |
| S→C | 721 EventStart | 24 | +0 target u64 (low dword id, byte 4 type), +8 handler, +0xc ev type u8, +0xd flags u8, +0x10 arg u32 | MEASURED (event_packets.py:75-79; E1, E7 bytes) |
| S→C | 502 EventPlay | 40 | +0 target u64, +8 handler, +0xc scene u16, +0x10 flags u64, +0x18 count u8, +0x1c params | MEASURED (event_packets.py:82-92; E7) |
| S→C | 792 Conditions | 16 | byte k>>3 bit k&7; byte0 0x00 = all clear (InCombat 0x02 / Casting 0x04 mirrored) | MEASURED (E7; bridge_front.py `_conditions_release`) |
| C→S | 119 ClientTrigger CT 9003 | 32 | +0 cmd u32 0x232b, +4 p1 0, +8 p2 10, +0xc p3 35 (QuestBattle id), +0x10 p4 1 | MEASURED E2. Meaning of p2/p4 OPEN. Reply belongs to qb-entry-ct9003 |
| C→S | 119 CT 0xC9 FinishZoning | 32 | +0 u16 0xC9 | MEASURED-static e3_exp.py:45, used at bridge_front.py:695 |

No new packet is invented. Every server packet of this spec is one of 177, 721, 502 and 792, built with the existing `event_packets` functions.

## 3. Front design

### 3.1 Switch

`OF_EVENT_ABORT`: a comma list of tokens, read on every call (as OF_QB_WIRE is). Unset, empty or `0` means off. With it off, every hook returns
at once and the wire stays byte-identical to today (test T0).

| Token | Effect | Label |
|---|---|---|
| `late` | Answer a **stale return** with EventFinish echo, result 0, plus 792. A stale return is a return/return_ext whose handler is in the abort registry and has no open session. It is answered every time it comes (`late=once`: only for records still `dropped`) | INFERRED (E4 + E8 analogy: every non-zero return so far that got EventFinish released the client) |
| `late-any` | As `late`, but also for a non-zero-status return with no session and **no** record. The echo is ev type 1, arg 0 (Talk) | INFERRED, weaker: the echo may not match. Off in the trial |
| `pre` | In `zone_change`, before `self.zoning = True`, finish every open session (children first), result 0, then send one 792 and record each as `finished-pre` | INFERRED + REFERENCE (Sapphire eventFinish before createAndJoinQuestBattle) |
| `reopen` | After the client's FinishZoning, run the E7 recovery (§3.4) for every record still `dropped`. `reopen=all` also covers `finished-pre` records that never saw a client return | Sequence MEASURED-live (E7), trigger INFERRED |
| `retry=<s>` | If no FinishZoning arrives `<s>` seconds (default 10) after a zone change that left records not `closed`, send their EventFinish echo once more (no EventStart while loading) | INFERRED |
| `death` | Player death (native fall): after the fall packets, finish every open session (result 0) + 792 and record them `finished-death` | INFERRED (no live death with an open event yet) |
| `prompt=<s>` | QB-prompt watchdog (§3.5). Default 15 s | INFERRED |
| `cmd` | Chat `/unstick` (text `unstick`) and control `event unstick`: finish every open session, then the E7 recovery for the newest record. With no record, use the handler of the last EventStart sent, kept by the bridge | Sequence MEASURED-live (E7) |

**Play-Trial default (proposal):** `set OF_EVENT_ABORT=late,pre,reopen,retry=10,death,prompt=15,cmd`. Remove the line, or `set OF_EVENT_ABORT=0`,
to return to today's behaviour. Play-Original.cmd stays unset. Only the E7 sequence and the open-session answer (E8, existing code) are
MEASURED-live. `late`, `pre`, `retry`, `death` and `prompt` are INFERRED and need live-checklist lines (§7).

### 3.2 Abort registry (bridge-owned, survives `_events_reset`)

`self.event_aborts`: an ordered list, at most 8 records. Records older than 300 s are dropped. The list is cleared on `close()` and at a new
login (`hello`/`select`). Fields:

```
{handler, kind, target (u64 as sent in EventStart), ev_type, arg, questId|None, scene (last EventPlay scene)|None,
 cutscene: bool, qbPrompt: bool, reason: 'zone'|'death'|'prompt-timeout'|'command'|'dropped-zone',
 state: 'dropped'|'finished-pre'|'finished-death'|'finished-late'|'reopen-sent'|'closed',
 territoryFrom, t (time.monotonic()), returns: [status...]}
```

The bridge also keeps `self.last_event_start = (target, handler, ev_type, arg)`, updated in `_events_apply` for every EventStart it puts on the
wire (`cmd` uses it when the registry is empty).

### 3.3 State machine (per record)

```
open session ──zone_change, pre on────────► finished-pre ──client stale return──► (late) finished-late ──► closed
     │                                          │
     │                                          └─FinishZoning, reopen=all, no return seen──► reopen-sent
     ├─zone_change, pre off───────────────────► dropped ──client stale return──► (late) finished-late ──► closed
     │                                          │──no FinishZoning in retry s──► (retry) EventFinish again, state unchanged
     │                                          └─FinishZoning, still dropped (reopen)──► reopen-sent
     ├─player death (death)───────────────────► finished-death ──► closed at the next FinishZoning or after 300 s
     └─QB prompt watchdog (prompt)────────────► finished-late (reason prompt-timeout) ──► closed
reopen-sent ──any return for the handler──► EventFinish(result 0) + 792 ──► closed
reopen-sent ──no return in 3 s──────────► EventFinish(result 0) + 792 ──► closed (logged "reopen: no return, finished anyway")
```

Each transition that sends packets logs one `EVENTS abort …` line and sends one rules message (§4).

### 3.4 Recovery sequence (`reopen` / `cmd`) — exact E7 form

1. EventStart 721: target = `record.target & 0xFFFFFFFF` with **type byte 0**, handler, ev_type = record.ev_type, flags 0, arg = record.arg.
   E7 used type byte 0 on an EObj layout instance and got 0x39 at once (no target: event_flow.py:852). The variant
   `OF_EVENT_ABORT_REOPEN_TARGET=orig` sends the original target (type byte kept). For an ENpc or a present actor that may *play* the scene
   (OPEN).
2. EventPlay 502: same target, handler, scene `OF_EVENT_ABORT_REOPEN_SCENE` (default **1**, as E7), flags 0, no params.
3. Open a minimal probe-like `Session` in the current flow (or, with no flow, keep it in the record) waiting for a return. On the return (any
   status), or after 3 s: EventFinish(handler, ev_type, **0**, arg) + 792 (`_conditions_release('event abort reopen')`).
4. Never send a rules quest-op for it. Never touch the quest log (E7 showed scene 1 of 66079 returning 0x39; a 0 status with params must
   still not credit anything).

### 3.5 QB-prompt watchdog (`prompt=<s>`)

- Armed when a CT 9003 arrives (CT path before the qb_prompt hook, cmd 0x232b, payload as E2) while an open session has `qbPrompt` (its current
  scene has `startsQuestBattle` or role `quest-battle-prompt`). **Corrected at build-3:** qb-entry-ct9003 exists (qb_prompt.py) and its hook
  returns True also when it sent no reply, so the watchdog does not key on that return value. It keys on the session's `ctx['qbPrompt']`
  phase instead: a session in phase `checking`, `replied` or `unlocking` is qb_prompt's (its 600 s limit owns the Yes/No window), and the
  watchdog drops it.
- Also armed, with a longer limit (`prompt-noct=<s>`, default 60), when a qbPrompt scene waits for its return without any CT 9003.
- When it fires: EventFinish(result 0) + 792 for that session, record `finished-late` with reason `prompt-timeout`, a rules `event-abort`,
  and LogMessage-free (no invented text). The quest stays at its step and the player can talk to the stele again.
- Never armed for a session whose current scene is a cutscene (E24 black-screen precedent).

### 3.6 Hook points (front)

| Where | What |
|---|---|
| new module `work/original-client-run/event_abort.py` | `on(env)`, `tokens(env)`, the registry, `zone_out(bridge)`, `stale_return(bridge, d)`, `after_finish_zoning(bridge)`, `on_death(bridge)`, `ct9003(bridge, p)`, `tick(bridge, now)`, `unstick(bridge, why)`. Guarded import as for qbf/stn: `eab = None` on ImportError |
| event_flow.py | new `EventFlow.abort_all(result=0) -> (Step, records)`: children before parents, echo type/arg, `run.done = True`. `release_all` stays as it is |
| bridge_front.py `zone_change` (after the ACS 700 block, before :4602) | `if eab is not None and eab.on(): eab.zone_out(self)`. With `pre`, the abort step goes through `_events_apply` while in_world is still True, so the 792 goes out before PrepareZoning. Without `pre`, the open sessions are recorded `dropped` |
| bridge_front.py `_events_client` (before :972) | decode once. If kind is return/return_ext and `eab.stale_return(self, d)` handled it, return |
| bridge_front.py FinishZoning branch (:694-697) | after `_send_ready`: `eab.after_finish_zoning(self)` (reopen; closes `finished-death`) |
| bridge_front.py `_apply_death` player branch (:4048-4057) | `eab.on_death(self)` after the fall packets |
| bridge_front.py CT path (:713-716) | `eab.ct9003(self, p)` for cmd 0x232b |
| bridge_front.py `_events_apply` (end) | `eab.after_apply(self, step)`: remember `last_event_start` for each EventStart packet; arm `prompt-noct` for a prompt scene waiting for its return (build-3: the only place a newly played prompt scene is seen) |
| bridge_front.py timer | `_events_expire` calls `eab.tick(self)` **outside** its `in_world and not zoning` guard (retry must fire while loading); the module also arms its own threading timers (qb_prompt pattern `_arm`/`_timer`/`TIMERS`/`CLOCK`), because `_events_expire` is only scheduled for cutscene and rules waits |
| bridge_front.py chat (:772 area) and `command()` | `unstick` (chat) and `event unstick` (control), only with `cmd` |
| bridge_front.py `_travel_test` rezone (:1676-1678) | with `pre`, the warning becomes `events closed before the rezone` (zone_out already did it) |
| Play-Trial.cmd | one `set OF_EVENT_ABORT=…` line with a `rem` naming the off value |

### 3.7 What is deliberately not done

- No EventFinish of a cutscene on a timer while the player stays in the zone (E24). Only a zone change, death, `/unstick` or the qbPrompt
  (not a cutscene) ends one.
- No `ready` to the rules before the client's FinishZoning. E8 MEASURED: monsters hit a loading player (Program.cs:1846-1850). The HOLD is
  released by unblocking the client, not by lying to the rules.
- No invented LogMessage or "event cancelled" text. The client's own message (E7) is the only one.

## 4. Rules-host protocol additions (src/Reimagined.OriginalFront/Program.cs)

1. front → rules `{"type":"event-abort","reason":"zone|late|death|prompt-timeout|reopen|command","handler":int,"questId":int|null,"scene":int|null,"status":int|null,"territory":int}`.
   Sent once per record transition that sends packets. Only with OF_EVENT_ABORT on, so the default wire to the rules is unchanged.
   - `Handle` gets `case "event-abort":`. It logs `EVENT abort quest {q} handler {h:x} scene {s} status {st:x} reason {r} (tick {tick})`.
   - It sets `InScene = false` when the reason is death, prompt-timeout or command. The world must not stay paused after the front closed
     the cutscene. Zone and late are already covered by ZoneChanged at :1870.
   - It **never** changes the quest log, never credits, never refunds. Abort = no progress (E8 precedent: 0x32 gave no progress).
   - Opening exit: if `openingExit.Pending` is for that quest and the reason is zone, log only (OPEN whether to release; the login repair
     already exists, OpeningExit.cs:27).
2. HOLD diagnostics, log only: if `!clientReady` for more than 30 s (then every 60 s), print
   `HOLD still waiting for the client after {n} s (last event-abort: {reason} {handler:x} / none)`. No behaviour change. The release stays
   `ready` (Program.cs:720-722).
3. Self-check in the existing Program.cs check block (near :3913-3922, same style): `event-abort` with reason command after `scene on` →
   `!InScene`; quest log byte-identical before and after; an unknown reason is logged and ignored.
4. No new rules switch is needed (log plus InScene only, reached only from a switched-on front). Rebuild with `sh work/original-front-build.sh`.

## 5. Quest-definition fields

None new is required. The abort logic is generic and uses fields that already exist:
- `scenes[].startsQuestBattle` (scene docs, read by scene_flow.py:242 and station_flow.py:509) marks a qbPrompt session.
- `scenes[].isCutscene` (`by_scene[cur].get('isCutscene')`, event_flow.py:774) excludes cutscenes from the prompt watchdog.
- Optional, data-only, default absent: `scenes[].abortScene` (int) = the scene to play in the E7 recovery instead of 1. Use it only when a
  live check shows scene 1 plays visibly for some handler. Not to be filled now (no evidence).

## 6. Offline tests to write (no client, ephemeral loopback or fake connections, temp save dirs)

New file `work/original-client-run/test_event_abort.py`, plus one rules self-check. Bytes marked MEASURED-log come from the live3 log lines
cited. They prove "the front answers as specified", not client behaviour.

| # | Test | Expect |
|---|---|---|
| T0 | OF_EVENT_ABORT unset: open session 0x1021f → zone_change → feed `1f020100030038020000000000000000` | Packets byte-identical to today: no 177 before PrepareZoning, note `no open session ignored` (E4) |
| T1 | `EventFlow.abort_all`: open SwitchTalk parent + DefaultTalk child (nest type 7, arg 5) and a Quest session | 177 child, then parent, then quest; each echoes its type/arg; result 0; `open` empty; `run.done` True |
| T2 | `pre`: session from E1 (target 0x1003e4594, handler 0x1021f, type 1, arg 0) → zone_change | Order: 177 `1f020100 01 00 0000 00000000 00000000`, 792 zero, DeleteActor…, 474, 916. Record `finished-pre`. One rules `event-abort` reason zone |
| T3 | `late`, pre off: same as T0 but switch on; after BURST-B feed the E4 710 | 177 `1f020100 01 00 …` + 792 byte0 0 (MEASURED-log shape of F59751/F59753). Record `finished-late`. `late=once` after `pre` → no second 177 |
| T4 | `late` while zoning (return before 866) | 177 sent, 792 deferred until FinishZoning (never while zoning) |
| T5 | `reopen`: record `dropped`, then feed CT 0xC9 | 721 `94453e00 00000000 1f020100 01000000 00000000 00000000`, 502 scene 1 (MEASURED-log F59744/F59745). Feed `1f020100010039000000000000000000` (F59750) → 177 + 792 (F59751/F59753). Record `closed`. No rules quest-op |
| T6 | `reopen`, no return | after 3 s (injected clock) 177 + 792, note `no return, finished anyway` |
| T7 | `retry=10`: zone_change with a `dropped` record, no FinishZoning, clock +10 s | one extra 177, no 721 |
| T8 | `death`: open Talk session + rules `death` for the player | AC 14 / SetMode 2 first, then 177 (result 0) + 792 |
| T9 | `prompt=15`: session whose scene has `startsQuestBattle`, feed the E2 CT payload `2b230000000000000a0000002300000001000000…`, clock +15 s | 177 + 792 + rules event-abort reason prompt-timeout. Quest mirror unchanged. Not armed when the qb hook returns True. Not armed for an isCutscene scene |
| T10 | `cmd`: chat `/unstick` with an empty registry after one EventStart | E7 sequence on `last_event_start` |
| T11 | Registry bound and expiry: 9 records → 8 kept; record older than 300 s ignored by `late`; cleared on close | as stated |
| T12 | Existing suites unchanged with the switch off: test_event_flow.py, test_bridge.py, test_live_replay.py, test_e26_live2.py, test_qb_instance.py, test_scene_probe.py | all pass (fast tier `sh work/e14/run-suites.sh work/e28/w-<stage> fast`) |
| T13 | Rules self-check (§4.3) | passes in the OriginalFront checks |

Spawn sources do not change, so tools/job_audit/check_enemy_names.py is not needed for this capability.

## 7. Live-checklist lines to add (work/e28/live-checklist.md)

- event-abort `pre` (INFERRED): talk to a quest NPC or the 66079 stele and, while the dialogue is open, use `travel to …`. The new zone must
  load without a black screen and the player must be able to move. Alternative: `OF_EVENT_ABORT=late,reopen,cmd` (no pre).
- event-abort `late` (INFERRED): same with `pre` removed. The log must show `EVENTS abort late … status 0x38` and FinishZoning within a few
  seconds. Alternative: `late=once` / `late-any`.
- event-abort `reopen` (sequence MEASURED-live E7, trigger INFERRED): if locked after a reload, the log must show `reopen` and the client's
  "interrupted" message, then movement. Alternative: `OF_EVENT_ABORT_REOPEN_TARGET=orig`, `OF_EVENT_ABORT_REOPEN_SCENE=<n>`.
- event-abort `prompt=15` (INFERRED): at the 66079 stele, without the qb-entry answer, the text page must close within about 15 s and the player
  must be able to move and click the stele again. Alternative: `prompt=0` (off) or a longer value.
- event-abort `death` (INFERRED): die while a dialogue is open (talk during combat). The Revive dialog must appear and, after the return, the
  player must be able to talk again. Alternative: drop `death`.
- `/unstick` (MEASURED sequence): type it while "occupied in event". The player must be able to move. Alternative: control `event unstick`.

## 8. Variants where the evidence is ambiguous

| Question | Default | Alternative (switch value) | Why the default |
|---|---|---|---|
| Close before or after the zone? | both `pre` and `late` | `late` only; `pre` only (drop `late`) | REFERENCE closes before. E4 shows the client asks after. Both are cheap; a second unmatched 177 is INFERRED harmless (doc :37, the queue entry is not matched) |
| Answer a stale return once or every time | every time | `late=once` | after `pre` the client may still be waiting |
| Echo when no record exists | off | `late-any` | type/arg unknown |
| Recovery target | low dword, type 0 (E7) | `OF_EVENT_ABORT_REOPEN_TARGET=orig` | only E7 is measured |
| Recovery scene | 1 (E7) | `OF_EVENT_ABORT_REOPEN_SCENE=<n>`; data `abortScene` | only E7 is measured |
| Auto-recovery after FinishZoning | `reopen` (dropped only) | `reopen=all`; drop `reopen` (only `/unstick`) | a visible "interrupted" message on every zone is unwanted |
| QB-prompt timeout | 15 s after an unanswered CT 9003; 60 s without CT | `prompt=<s>`, `prompt-noct=<s>`, `prompt=0` | E2: the client waits forever without an answer |
| EventFinish result byte on abort | 0 (E7, E8) | none | measured release |

## 9. OPEN

- O1: Meaning of status 0x38 (E4: after a zone change). O2: whether the client accepts EventFinish while it is still loading (T4 defers
  only the 792). O3: whether `pre` during a playing scene leaves anything visible after the load (E24 was a same-zone cutscene). O4: whether
  `/unstick` chat input is possible while "occupied in event". E6 showed the Esc menu working; chat is untested. Control `event unstick` is the
  fallback. O5: CT 9003 reply packet (owned by qb-entry-ct9003). O6: 69393 report click giving only CT3 (live3.md:115). This spec does not
  claim to fix it. A stale client-side event after the emote "started and finished at once" path is one candidate. Check with `scenetest status`
  plus `/unstick` in the next live session.

## 10. Quests unblocked

**Build-3 result (re-derived from v2 at apply time, Play-Trial switch set):** 0 quests newly registered. No v2 `closedTokens` entry is
resolved by this capability and no definition carries the token `event-abort-cleanup`. Of the 99 quest-battle quests, 9 are in playable.json:
66086 has no closed capability, and the other 8 still have `eobj-interact` and/or an unserved battle. 21 are not registered and have only
`quest-battle` closed. Only 65665 and 66005 have a served battle (qb_prompt.served_quests), and they stay closed for the build-2 reasons
(65665: prerequisite 69391 not registered and its own order-dp; 66005: seq 1/2/3/5 order-dp only). The rest have no instance-bindings
battle. The capability removes the lock as a reason. It is not what keeps any of these closed. The list below is the spec writer's
original count.

**Hard-blocked (99): every 2.0 quest with a quest-battle step.** Without this capability the QB prompt locks the player (E1-E6), so the
prompt cannot even be retried. This capability is **necessary but not sufficient**: entering the battle still needs qb-entry-ct9003 (plan.md a1
#2) and each quest's other closed tokens. List from work/e27/lanes/arr-quest-status-v2.json (`closedTokens` contains `quest-battle`). Format:
id (definition lane; `base` = no lane, data/original-client/quests/definitions-e25d.json or playable.json; `*` = state missing-data in v2, so
it stays closed with its gap even after both capabilities):

- **Main (33):** 65624 (gap-data-6), 65665 (gap-data-3), 65697 (gap-data-2), 65856 (gap-data-5), 65872 (gap-order-4), 65879 (gap-cap-1),
  65950 (gap-data-1), 65981 (base), 65983 (gap-cap-2), 66005 (gap-data-2), 66057 (gap-data-5), 66079 (base, in playable.json), 66080 (base),
  66086 (gap-data-1), 66087 (gap-cap-3), 66196 (gap-data-5), 66216 (gap-order-4), 66217 (base), 66218 (gap-data-1), 66260 (gap-data-2),
  66318 (base), 66347 (base, in playable.json), 66448 (gap-data-5), 66477 (gap-cap-4), 66503 (base), 66519 (gap-data-6), 66540 (gap-cap-4),
  66541 (base), 66992 (gap-data-4), 69398 (gap-data-6), 70057 (base), 70058* (base), 70127* (gap-data-3).
- **Class (41):** 65591 (class-LNC), 65592* (class-LNC), 65604 (base), 65606 (job-BRD), 65607 (job-BRD), 65612* (job-BRD), 65627 (class-CNJ),
  65628* (class-CNJ), 65662* (base), 65680 (gap-data-4), 65681 (gap-cap-2), 65682 (gap-data-5), 65683 (class-CNJ), 65684* (gap-data-6),
  65691 (gap-cap-3), 65797 (base), 65798 (gap-data-6), 65799 (job-PLD), 65800* (job-PLD), 65801* (job-PLD), 65824 (gap-order-4),
  65849 (class-MRD), 65853 (job-WAR), 65854* (job-WAR), 65855* (job-WAR), 65886* (base), 65887* (gap-order-3), 65888 (gap-data-3; FINAL keeps
  it closed, QB42 entry OPEN), 65889* (job-BLM), 65975* (job-DRG), 65976 (class-CNJ), 65977 (job-WHM), 65992* (base), 65993 (gap-data-6),
  65994 (gap-data-1), 65995 (job-SCH), 65997 (job-SCH), 66094 (class-PGL), 66098* (job-MNK), 66102* (job-MNK), 66103* (job-MNK).
- **Job (25):** 65749 (gap-cap-4), 65751 (gap-data-4), 65753 (base), 65769 (gap-cap-4), 65770 (gap-cap-1), 66585* (job-WAR), 66590 (job-WAR),
  66595 (job-PLD), 66596 (job-PLD), 66597 (job-MNK), 66602 (job-MNK), 66608 (job-DRG), 66612 (job-BLM), 66614* (job-BLM), 66615 (job-WHM),
  66620 (job-WHM), 66624 (job-BRD), 66626 (job-BRD), 66627* (job-SMN), 66628 (job-SMN), 66631 (job-SMN), 66632 (job-SMN), 66633 (job-SCH),
  66635 (job-SCH), 66638 (job-SCH).

(The kind split follows v2 `kind`. Class-kind rows include job-lane quests that v2 files as `class`. Total 99. The integrator should
re-derive the list from v2 at apply time rather than copy it.)

**Recovery path (all 521):** with `late`, `pre`, `death`, `cmd`, any quest interaction interrupted by travel, a zone line, a teleport, death or a
duty/QB entry no longer leaves the player locked or the rules HOLD waiting. This is not a completion claim for any quest.

## 11. Build-3 corrections and implementation notes (2026-12-13, verified against the code)

- Line numbers at build-3 (before the hooks were added): `zone_change` bridge_front.py:4610, `_events_client` :975, `_events_reset` :1038,
  `_events_expire` :969, `_apply_death` :4053, FinishZoning branch :699-701, CT path :719, chat :765-779, `_travel_test` rezone warning :1686-1689,
  `EventFlow.release_all` event_flow.py:968, `on_scene_return` "no open session ignored" :875-883. Rules: Handle `ready` Program.cs:723-728,
  HOLD :1848-1858, the E24 scene-hold self-check :3920-3928.
- qb_prompt ownership: in `zone_change` `qbp.before_zone` runs first and unlocks every prompt session it owns: EventFinish, then its own L5
  recipe after 2 s without a return. Those sessions leave `flow.open`, so `eab.zone_out` records only what is still open, and `reopen` never
  repeats qb_prompt's recipe (checked under the full Play-Trial set by test_event_abort.py). zone_out does record each prompt that qb_prompt
  unlocked at this zone change as `finished-pre` (owner qb_prompt) and sends no packet for it. `late` therefore answers the client's
  post-InitZone 0x38 return. That return is exactly live3 E4 (a stele prompt). `retry` covers it too. The second EventFinish after
  qb_prompt's own is INFERRED harmless (section 8).
- `EventFlow.abort_all(result=0) -> (step, sessions)`: children first, a session closed by a child's cascade is skipped (no second EventFinish).
- `late` closes a record at once (`finished-late` is logged, then the state is `closed`). `late` (every) still answers a later stale return for
  that handler. `reopen-sent` records are answered by any return whatever the `late` token is.
- The 792 of a stale return while zoning is deferred to FinishZoning (`eab_cond_pending`).
- `unstick` while zoning is refused with a log line (the recovery's EventStart must not go out while loading).
- Capability gate: the token `event-abort-cleanup` is in both literals (event_flow.SUPPORTED_CAPABILITIES, ClientQuests.cs
  FrontServedCapabilities). It is served only while OF_EVENT_ABORT is on, with the same parsing on both ends (`event_abort.on`,
  `Reimagined.Runs.EventAbort.On`: unset, empty, blank or 0 = off). No quest definition carries it, so offers and Reachable are unchanged.
  It is deliberately **not** added to quest-battle definitions: REMing the OF_EVENT_ABORT line would then close 66086.
- Rules host: `case "event-abort"` -> `EventAbortReport` (log; InScene off for death/prompt-timeout/command; unknown reason logged and
  ignored; quest log untouched). HOLD diagnostics every 60 s after 30 s (log only). The self-check sits next to the E24 scene-hold block.
