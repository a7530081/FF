# duty-packets

switch: OF_DUTY_WIRE

# Duty packet side: director id, CT 819, minimal Duty Finder, opening-territory refusal gap

Labels: MEASURED-static = read from a project file (file:line given; exe facts are cited through work/e26/ref/duty.md, I did not re-read the exe). INFERRED = reasoning. OPEN = needs the client.

## 0. Current flow (what exists today)

Enter:
- The only way in is the chat/control test aid `duty start <cfc>` (bridge_front.py:709 forwards `command`; Program.cs:2268-2269 does register with skipUnlock, then commence). MEASURED-static.
- DutyHost answers `ready`, then `enter` (DutyHost.cs:108-129). Program.DutyAnswer leaves the field party and calls DutyWorldEnter (Program.cs:2058-2065, 2087-2115).
- Front: r_duty_result -> duty_enter_zone -> _duty_zone_in (bridge_front.py:2324-2365, 3087-3107). zone_change sends PrepareZoning + instanced InitZone (flags 0x80, instance @4, CFC @6), and ACS 100 goes out immediately after InitZone (bridge_front.py:2365).
- PlayerSpawn is sent later by zone_c.burst_b on the client's 866 (zone_c.py:361-368). Its director field at CommonSpawn+0x40 is hard-coded 0 (zone_c.py:171). MEASURED-static.
- CT 801 -> 834; FinishZoning -> BoundByDuty bits, EObjs, level sync, intro, commence (bridge_front.py:2381-2405).

Leave:
- Exit EObj prompt, proximity, or test aid `duty leave` -> rules `duty-op leave` -> `return` result -> ArriveTravel to the launch point (DutyHost.cs:170-177; Program.cs:2079-2080) -> front TerminateDirector 3 s after the return zone, conditions cleared (bridge_front.py:2971-2998).
- CT 819 is ALREADY wired: bridge_front.py:2406-2409 sends `duty-op leave mode=alone`, p1 is already logged because 819 is in CT_LOGGED (duty_director.py:58; bridge_front.py:2373-2375), and a check exists (test_duty_director.py:207-210). MEASURED-static. It has never been received live because nobody pressed the button (docs/original-client-play.md:3128, 3401).

Duty Finder:
- Nothing. C2S 330/635/797/929 fall to the UNHANDLED log (zone_c.py:73, 397-405). The front never sends `duty-sync`; `ready` results are only logged. MEASURED-static.

## 1. Switch

One new front variable, default unset = no token = byte-identical: `OF_DUTY_WIRE`, a comma list, only read when OF_DUTY=1.

| token | effect |
|---|---|
| `spawnid` | PlayerSpawn +0x40 = director handler for duty instances |
| `acs-late` | ACS 100 sent after PlayerSpawn instead of after InitZone |
| `forced` | CT 819 p1 != 0 -> rules mode `timeout` instead of `alone` |
| `finder-log` | decode and log C2S 330/635/797/929, send nothing |
| `finder` | 330 -> rules register -> 871 + 388 -> wait for the client's reply -> commence |
| `finder-auto` | with `finder`: commence at once on `ready`, no wait for a reply |
| `finder-unlock` | experiment: ACS 131 per unlocked duty after zone-in |

Rules side: the opening fix sits under the existing `OF_OPENING=1` (already default-off, never run live) plus one new override `OF_OPENING_TESTAID_EXIT=1`.

## 2. Director id in PlayerSpawn / InitZone

Evidence:
- InitZone needs NO change. CFC @6 is already sent and was seen in a live log, name still blank (work/e26/ref/protocol-map.md:105; duty_flow.py:96-106). MEASURED.
- Global parameter 55 (the name inside the brackets of LogMessage 1531 etc.) is written in the ContentDirector constructor only if LocalPlayer exists and LocalPlayer+0xF4 equals the director handler (work/e26/ref/duty.md:62-77). MEASURED-static via duty.md.
- PlayerSpawn +0x40 maps to GameObject+0xF4: INFERRED. The only project line is the quest-battle order note at docs/original-client-play.md:3022; duty.md:78 says it did not re-read this.
- Whether the ACS 100 reorder is needed is OPEN. work/lane-instance-wire/findings.md:11 says the client queues ACS 100 while the player or map is not ready, and a director was created live with the current order (docs/original-client-play.md:2050). That suggests `spawnid` alone may be enough, so the two are separate tokens.

Changes:
1. zone_c.py p_player_spawn, line 171: replace the literal `0` with `c.get('director', 0)`. One-token hunk; byte-identical while the key is absent. Unavoidable: this is the only PlayerSpawn builder and is also used by the respawn path (zone_c.py:263).
2. bridge_front.py _duty_zone_in (2351): the director must be known BEFORE zone_change, because the client's 866 triggers burst_b. Hook before `self.zone_change(z)`: when `spawnid` is on, compute `ddr.handler_id(ddr.load_duty_info(cfc)['row'])` and set `z['_director'] = handler` (skip when row <= 0).
3. bridge_front.py zone_change (4264-4265, next to the z['pos'] assignment): one line that either sets `self.c.zs.chara['director'] = m['_director']` or pops the key. It must pop on every non-duty zone change, otherwise the return city's PlayerSpawn carries a stale handler. With the token off `_director` is never present and the key never existed, so the pop is a no-op.
4. `acs-late`: in _duty_zone_in skip the `_dsend(st.init(), ...)` at 2365 and set `self.duty_init_pending = st`. In bridge_front.after_spawn (545), one hook line after `super().after_spawn()`: send `st.init()` if pending and `self.duty_director is st`. st.inited becomes true there, before FinishZoning, so the `st.commenced / st.inited` test at 2396 still holds (INFERRED from the 866 -> PlayerSpawn -> CT 201 order; OPEN live).
5. Put the helper code (token parser, handler lookup, pending send) in a NEW module work/original-client-run/duty_wire.py so bridge_front gets only the hook lines.
6. Do not edit duty_flow.py's flow statuses: test_duty_flow.py:77 requires at least 8 `unknown` steps.

## 3. ExecuteCommand / CT 819

- No new handler is needed (see section 0).
- Client side facts (duty.md:31-45, MEASURED-static via duty.md): p1 = `forced`, the UI confirm sends 0. The button path needs EventFramework state 6, a ContentDirector, director vf[+0xac8], and RaptureAtkModule +0x82b2 != 8. Quest-battle directors (0x8006) use CT 808 p2=0x80000000, not 819.
- Optional `forced` token: at bridge_front.py:2409 map p1 != 0 to `mode='timeout'`. DutyHost only echoes mode (DutyHost.cs:175), so nothing changes on the rules side. Off = `alone` as today.
- Comment fixes only: duty_director.py:57 and bridge_front.py:2407 "p1 meaning UNKNOWN" -> p1 = forced.
- The handler ignores 819 when `duty_director` is None (bridge_front.py:2378). Keep that.

## 4. Minimal Duty Finder

Evidence (duty.md:96-122, MEASURED-static via duty.md; no live packet exists for any of them):
- C2S 330 QueueDuties, 40 B: +0 u8, +8 u64 settings, +0x1A 5 x u16 CFC, +0x24 u8.
- C2S 635 roulette 24 B; 797 cancel 8 B (one u8); 929 8 B, meaning INFERRED ("commence/withdraw" candidate).
- S2C 871, 40 B: +0 u8 state, +1 classJob, +2 languages, +8 u64 settings, +0x10 rouletteId, +0x13 bit0 beganQueue, +0x14 5 x u32 CFC.
- S2C 388: +0 u8 state, +8 u64 settings, +0x1C u32 CFC, at least 0x28 B.
- QueueStates 0 None, 1 Pending, 2 Queued, 3 Ready, 4 Accepted, 5 InContent.
- The two FFCS copies name the 388 handler differently (protocol-map.md:79), so "388 opens the ready window" is INFERRED.
- InitZone +0x12 bit 2 resets queue state on zoning (duty.md:132).

Blocker, OPEN: where the client stores "duty unlocked" is unknown (duty_flow.py:163-165). If the window does not list the duty, 330 never arrives. ACS 131 UnlockInstanceContent {row, 1} is an INFERRED candidate only (findings.md:18; duty_director.py:34), hence the separate `finder-unlock` token.

New module work/original-client-run/duty_finder.py (pure builders/parsers + two entry points taking the bridge):
- Constants for the opcodes above; `FINDER_CTX = 0x4446` so finder results are told apart from the `duty start` test aid, which uses ctx 0 (Program.cs:2263).
- `parse_queue_duties(p)`, `parse_cancel(p)`, `parse_929(p)`, `parse_roulette(p)` (raw fields + hex).
- `p_queue_update(state, class_job, languages, settings, roulette, began, cfcs)` 40 B; `p_notify(state, cfc, settings)` 40 B with every unlisted byte 0.
- `on_client(bridge, op, p) -> bool`:
  - `finder-log`: log only.
  - `finder`, op 330: first non-zero CFC -> `link.send(type='duty-op', ctx=FINDER_CTX, op='register', cfc=...)`; remember settings and class.
  - op 797: only while the finder state is `ready-pending` -> `duty-op commence answer=withdraw`. Never otherwise: DutyHost's withdraw clears Active without a phase check (DutyHost.cs:123) and would drop an entered duty.
  - op 929 while `ready-pending`: log p, then `duty-op commence answer=commence` (INFERRED meaning).
  - op 635: log, no rules op (roulette is not modelled).
- `on_result(bridge, m) -> bool`, only for ctx == FINDER_CTX and op `register`:
  - accepted + `ready`: send 871 {state 2, began 1, cfc}, then 388 {state 3, cfc}; state -> `ready-pending`. With `finder-auto`, send commence immediately.
  - refused: send 871 {state 0}.
  - Never consume the `enter` result: the existing path at bridge_front.py:2328-2335 zones in.
- State values 2 and 3 are INFERRED from the enum names; make them overridable (`OF_DUTY_FINDER_STATES=2,3`) for the live A/B.

Hooks in existing files:
- bridge_front.py imports: guarded `import duty_finder as dfn` / `import duty_wire as dwr` next to lines 40-47.
- bridge_front.on_client_ipc: one line before `if op == C_TREASURE_OPEN` (671): `if dfn is not None and self._duty_on() and dfn.on_client(self, op, p): return`.
- bridge_front.r_duty_result: one line after the log at 2327: `if dfn is not None and dfn.on_result(self, m): return`.
- No rules change: register / commence / withdraw already exist with ctx echoed (DutyHost.cs:86-129).
- zone_c.CLIENT_HANDLED untouched; the first-seen UNHANDLED line for 330 stays as extra evidence.

## 5. Opening-territory refusal gap (docs/original-client-play.md:3709)

Evidence, MEASURED-static:
- TravelHost refuses zone-line, teleport-query, teleport-commit, return, aethernet in an opening territory (TravelHost.cs:27, 97-101), wired only when openingOn (Program.cs:192-193).
- Duty registration never passes TravelHost: Program.cs:765-767 and DutyTestAid (2264-2269) both go through DutyHost.Handle. `enter` then moves the character, and `leave` returns to the launch point via ArriveTravel directly (Program.cs:2079-2080).
- `travel to` calls ArriveTravel / fields.EnterAtArrival directly (Program.cs:1997-2015).
- Covered already: client zonejump goes through travelHost.Handle (Program.cs:1747-1752); KO return goes through travelHost.Handle `return` and is refused, so the character stands up in place (Program.cs:2906-2916).

Is duty-from-opening actually harmful? INFERRED: the launch point is the opening territory, so the return lands back in it; but the round trip saves locations (opening-live-steps.md:104 warns about saved moves) and the opening rule is "no exit but the quest move". Refuse it.

Changes:
1. DutyHost.cs: add a settable `public Func<int, bool>? IsOpening { get; set; }` and one guard in `case "register"` after the unknown-duty check: `if (IsOpening is not null && IsOpening(who().Here.Territory)) return Result(ctx, name, false, TravelHost.OpeningRefusal);`. Null by default, so nothing changes. One guard covers the client op, the future finder path, and `duty start` (skipUnlock does not skip it).
2. Program.cs:199 area: when openingOn, set `dutyHost.IsOpening` to the same predicate used at line 193 (pull it into one local so both hosts share it).
3. Program.cs TravelTestAid `case "to"` (1997): one guard at the top: if openingOn, the current territory is an opening map, and `OF_OPENING_TESTAID_EXIT` != "1" -> `Say("travel to refused in the opening territory ...; set OF_OPENING_TESTAID_EXIT=1 to use this test aid as a rescue")` and break. The override keeps the documented rescue hatch (play.md:3709); opening-live-steps.md does not instruct the owner to use `travel to`, it only mentions `travel to 182` as an aside (line 104).
4. Codex overlap: neither DutyHost.cs nor Program.cs is in the avoid list, but apply-order.md:16 notes layer 11 touched Program.cs death handling. Keep the three hunks to single lines.

## 6. New checks (all in new files)

- work/original-client-run/test_duty_wire.py:
  - no token: p_player_spawn bytes equal with and without the code path; `_duty_zone_in` packet order unchanged (ACS 100 right after InitZone).
  - `spawnid`: +0x60 of the 664 B packet (0x20 + 0x40) = 0x80030000 | row for cfc 4; the key is gone after a non-duty zone_change; the respawn path carries the same value.
  - `acs-late`: no ACS 100 before after_spawn, exactly one after; `st.inited` true before FinishZoning; commence still follows.
  - `forced`: CT 819 p1=1 -> mode `timeout`; p1=0 -> `alone`; no token -> always `alone`.
- work/original-client-run/test_duty_finder.py:
  - parser round trip for 330 (offsets 0x1A, 0x24, length 40) and builders (871: 40 B, CFC u32 @0x14, began bit @0x13; 388: CFC @0x1C).
  - no token: on_client returns False for 330/635/797/929 and sends nothing.
  - `finder`: 330 -> one register with FINDER_CTX; ready -> 871 then 388; 929 -> commence; 797 while pending -> withdraw; 797 when not pending -> nothing; `enter` result not consumed; ctx 0 results ignored.
- .NET: a new file tests/Reimagined.Duty.Checks/OpeningRefusalChecks.cs (or a new self-test group if that project cannot host it): IsOpening null -> register accepted as before; predicate true -> `opening-territory`, Active stays null, also with skipUnlock; `travel to` refused with OF_OPENING=1 and accepted with the override.

## 7. Risks

- A non-zero PlayerSpawn director field may change party list, targeting or event behaviour (duty.md:90). Single token, easy to back out.
- `acs-late` could delay the director past FinishZoning on a slow load and skip the intro/commence branch at bridge_front.py:2396.
- 388 with guessed state bytes may open a window the client then waits on, or do nothing. `finder-auto` avoids a stuck queue but skips the prompt.
- Queue state left at Queued/Ready after zoning could keep the Duty Finder button in a wrong state; the InitZone +0x12 bit 2 reset is not sent today (OPEN).
- The withdraw-without-phase-check in DutyHost.cs:123 is an existing hazard for any future caller.
- I did not build or run anything; every statement about the client is static or inferred.

## files_to_touch
- D:/Download/remake/work/original-client-run/zone_c.py
- D:/Download/remake/work/original-client-run/bridge_front.py
- D:/Download/remake/work/original-client-run/duty_director.py
- D:/Download/remake/src/Reimagined.OriginalFront/DutyHost.cs
- D:/Download/remake/src/Reimagined.OriginalFront/Program.cs

## new_files
- D:/Download/remake/work/original-client-run/duty_wire.py
- D:/Download/remake/work/original-client-run/duty_finder.py
- D:/Download/remake/work/original-client-run/test_duty_wire.py
- D:/Download/remake/work/original-client-run/test_duty_finder.py
- D:/Download/remake/tests/Reimagined.Duty.Checks/OpeningRefusalChecks.cs

## live_observations
- OF_DUTY_WIRE=spawnid, enter Sastasha: does the chat line show the duty name inside the brackets instead of an empty pair? Any change to party list, targeting or the intro?
- If still blank: OF_DUTY_WIRE=spawnid,acs-late and repeat; check the front log still shows CT 801, 834 and the commence.
- Inside the duty, open the Duty Finder / duty info window and press the leave button: is it enabled, and does the log show 'DIRECTOR client CT 819' with p1 0, followed by the return to the launch point?
- OF_DUTY_WIRE=finder-log outside a duty: does the Duty Finder list Sastasha at all? If yes, register once and capture the 330 payload (CFC at +0x1A), then cancel and capture 797.
- If the duty is not listed: repeat with finder-unlock and note whether it appears (ACS 131 candidate).
- OF_DUTY_WIRE=finder: after registering, what does the client show after 871 then 388 (queued state, ready window, nothing)? Which opcode and payload does pressing commence or withdraw send (929 expected, unconfirmed)?
- After zoning in through the finder path, is the Duty Finder state clean (no leftover queue indicator), and again after leaving?
- OF_OPENING=1 in 181/182/183: `duty start 4` and `travel to 130` both show the refusal line; with OF_OPENING_TESTAID_EXIT=1 `travel to` works.

## open_items
- PlayerSpawn +0x40 -> GameObject+0xF4 mapping is INFERRED (only docs/original-client-play.md:3022 and duty.md:78, which did not re-read it).
- Whether the ACS 100 reorder is needed at all: findings.md:11 says the client queues it; unresolved until the spawnid-only run.
- Client-side duty unlock storage is unknown (duty_flow.py:163); the Duty Finder may not list any duty, which blocks 330 entirely.
- 871/388 state byte values, the real meaning of 929 and 196, the length of S2C 120, and whether 388 opens the ready window are all unmeasured.
- Roulette 635 has no rules model; spec only logs it.
- DutyHost 'commence answer=withdraw' clears Active without a phase check (DutyHost.cs:123); not fixed here, the finder front guards against it.
- Quest-battle directors (0x8006) need the same PlayerSpawn field and CT 808 p2=0x80000000 abandon; out of scope here.
- With OF_OPENING off, a career saved in an opening territory can still move out and save elsewhere (play.md:3678); not addressed.
- The .NET check location (Duty.Checks project vs OriginalFront self-test) needs a look at the project file; I did not open it.
- Nothing was built or run; a suite was running on the tree.

# CRITIQUE

verdict: Mostly sound, with one build-breaking item and several design holes to fix before implementation. Nothing was built or run; all checks were static reads of the working tree.

What survived (MEASURED-static):
- CT 819 is already wired: bridge_front.py:2406-2409 sends duty-op leave mode=alone, 819 is in CT_LOGGED (duty_director.py:58) so p1 is logged at 2373-2375, and test_duty_director.py:207-209 covers it.
- Entry and leave citations hold: Program.cs:765-767, 2058-2080, 2087-2115, 2264-2269; DutyHost.cs:108-129, 170-177; bridge_front.py:2324-2365 and 2971-2998.
- zone_c.py:171 hard-codes director 0, and p_player_spawn is the only PlayerSpawn builder (callers at zone_c.py:263 and 366). Replacing the literal with c.get('director', 0) is byte-identical while the key is absent.
- C2S 330/635/797/929 are in no handler set (zone_c.py:73-77) and S2C 871/388 are not in SCRAMBLED (zone_c.py:40), so there is no opcode collision.
- The on_client_ipc and r_duty_result hooks are inert when the token is off. BridgeConn.lock is an RLock (e3_exp.py:274), so an after_spawn hook may take it.
- The opening gap is real: duty register and `travel to` never pass TravelHost (Program.cs:765-767, 1997-2015). Opening maps have Exits = [] (Territories.cs:230), so TownExit is not a further bypass.
- The proposed hunks do not textually overlap Codex's uncommitted hunks (DutyHost.cs +8 lines at 52; Program.cs 2532-2536). New test_*.py files are picked up by the glob at work/e14/run-suites.sh:48.

The blocking item is the DutyHost guard referencing TravelHost.OpeningRefusal, which breaks the Duty.Checks build. The other problems are the acs-late race, the None crash in the spawnid lookup, the Registered-session cleanup, the 871/388 default states, the unsafe 797/929 mappings, and the .NET check placement.

## wrong_or_unsupported
- BUILD BREAK (MEASURED-static): the DutyHost.cs guard returns TravelHost.OpeningRefusal, but tests/Reimagined.Duty.Checks/Reimagined.Duty.Checks.csproj:11 compiles DutyHost.cs alone with Runs; TravelHost.cs is not included (only Travel.Checks compiles it). With TreatWarningsAsErrors the Duty.Checks build fails. Also the const is at TravelHost.cs:28, not 27.
- The new file tests/Reimagined.Duty.Checks/OpeningRefusalChecks.cs cannot work as described. Duty.Checks/Program.cs is top-level statements with local helpers (Check/True/Eq/Fresh), so a second file cannot hold top-level code or reuse them, and needs a call line in Program.cs, which Codex layers 11/15 modified (+61 lines uncommitted). The `travel to` check cannot live there at all: TravelTestAid is a private method of Bridge in OriginalFront/Program.cs, reachable only from SelfTest (Program.cs:3345, not partial; E26-opening group near 3933-4046).
- The acs-late design has a race (MEASURED-static): _duty_zone_in (bridge_front.py:2351-2365) calls zone_change, releases the lock, then re-takes it. The spec sets duty_init_pending only after that. burst_b -> after_spawn runs on the connection reader thread (zone_c.py:361-368) without the bridge lock. If the client's 866 lands in the gap, ACS 100 is never sent, st.inited stays False and the commence branch at 2396 is skipped for good. A real client load makes it unlikely, but a synchronous fake in the new test, or the spawn-timeout path, can hit it.
- spawnid step 2: `ddr.load_duty_info(cfc)['row']` raises TypeError when the cfc file is missing, because load_duty_info returns None (duty_director.py:140-147). This would run on the timer thread before zone_change, so the player would never zone in. Today DirectorState handles None with `or {}`, and the existing try/except sits after zone_change.
- Stale handler on reconnect: zs.chara belongs to the server, not the connection (zone_c.py:263, 366 read self.zs.chara). The spec pops the key only in zone_change. A disconnect inside a duty followed by a relog sends the login PlayerSpawn (burst_b) with the old handler. This only happens with the token on.
- The 871/388 default states `2,3` are labelled 'INFERRED from the enum names', but work/e26/ref/protocol-map.md (section 3.1) records the Kawari sequence: 871 state 1, then 388 type 3, and calls 388 +0 a NotifyType, not a QueueState. The default should follow that reference (1, then 3). The 871 field names (languages, rouletteId, beganQueue) differ between duty.md and protocol-map.md (+2 'unknown'; +0x13 bit0 prints LogMessage 7480), so offsets are static but names are INFERRED. The spec's 'MEASURED-static via duty.md' overstates the names.
- 797 -> withdraw is unsafe. duty.md:116 lists UpdateQueueState itself as a caller of the 797 builder, so the client may send 797 on its own in reaction to our 871 (INFERRED). In the spec's ready-pending state that would withdraw the registration at once.
- 929 -> commence is unsafe as a default. It has four unnamed call sites (duty.md:117) and an unread payload byte; the spec maps any 929 in ready-pending to commence.
- finder-unlock cannot work as specified. The front never sends duty-sync (no occurrence in bridge_front.py) and r_duty_state only logs (2316-2319), so the front has no unlocked list. The hook list contains neither a duty-sync send nor an r_duty_state hook.
- Unverifiable citation: 'opening-live-steps.md ... mentions `travel to 182` as an aside (line 104)'. The file contains no 'travel to' text at all. Line 104 warns against zone lines, teleport, Return and duties in a switch-off session. The rescue-hatch wording is only at docs/original-client-play.md:3709.
- 'Pull the predicate into one local so both hosts share it' understates the hunk. The lambda at Program.cs:193 is inside the travel-data block, while dutyHost is built at 199 outside it. This needs a hoist that rewrites line 193 (inside the live-verified travel wiring) or a second copy of the lambda.
- The guard `IsOpening(who().Here.Territory)` calls DutyWho, which runs runs.GetQuestSnapshot(Op("duty-who")) and bumps the op counter (Program.cs:2042-2052). This is harmless but unnecessary; Bridge already holds `territory`.
- 'InitZone +0x12 bit 2 reset is not sent today' is not established. p_init_zone puts flags at +0x12 (zone_c.py:89) and the duty sends 0x80 only, but whether 'bit 2' means 0x4 or 0x2 was not read. Keep it OPEN.
- The forced token is said to change nothing on the rules side. That is true for DutyHost (it echoes mode at 175), but 'timeout' is the mode the rules use for their own time-limit abandon (Program.cs:2183), so logs would mix up a client-forced leave with a rules timeout. It has low value.

## missing
- No lifecycle for the new Registered-but-not-entered state (MEASURED-static). `duty start` registers and commences in one step, so this state has never been held open. InDuty is true only for Entered/Cleared (Program.cs:437), so while the finder waits the player can still teleport or zone. Launch is captured at register (DutyHost.cs:116), so the later return goes to a stale point. DutySession.Leave refuses outside Entered (ClientDuties.cs:104), so `duty leave` cannot clear it. If the 388 window never shows or the client reconnects, Active stays Registered and every later register, including `duty start`, answers duty-in-progress for the rest of the host session. The spec needs a front timeout and withdraw on zone_change and disconnect, and a reset of the finder state on enter, withdraw and refused commence.
- Whether the Duty Finder can be opened at all is not covered. The main-menu entry may be gated by an unlock link (PlayerSetup 0x363; zone_c.py:155-158 sends links 1 and 4 only). INFERRED/OPEN. Add it as the first live observation, before the 'is the duty listed' question.
- Opening the window may send other requests that expect an answer (penalty or info requests). finder-log decodes only four opcodes. The live step should collect every UNHANDLED line seen while the window opens; zone_c.py:397-404 already logs repeats with OF_DUTY=1.
- S2C 120 (state 0 clears the whole queue state, duty.md:103) is the natural cleanup after enter or withdraw. The spec lists only its length as open and proposes no token for it.
- Codex replay risk is not stated. DutyHost.cs, OriginalFront/Program.cs and Duty.Checks/Program.cs all carry uncommitted Codex hunks, and apply-order.md replays the patch chain on fresh copies. The new hunks do not overlap textually but shift line numbers. They should be applied after the Codex layers are committed and noted in the apply order.
- The mapping PlayerSpawn +0x40 = Kawari CommonSpawn.handler_id can be raised from pure inference to reference-backed. The local Kawari copy (work/world-evidence-pack/.../common_spawn.rs:207-217) orders handler_id, one u32, tether_target_id, max HP, which matches zone_c's 0x40/0x44/0x48/0x4c. The client side (GameObject+0xF4) is still not re-read.
- test_duty_wire should include the reconnect case (login PlayerSpawn after a duty carries 0) and the early-866 case for acs-late.
- The first live run should use `spawnid` alone. Stage 2 is a comma list, so say plainly that the tokens are independent and must not be combined in that run, otherwise a name fix cannot be attributed.

## corrected_points
- DutyHost guard: use a literal "opening-territory" or a const local to DutyHost, with a check that it equals TravelHost.OpeningRefusal in the OriginalFront self-test. Prefer `public Func<bool>? InOpening { get; set; }` wired in Bridge as `() => <opening predicate>(territory)`, so who() is not called. Place the guard in `case "register"` before Active is set. Null by default means no change.
- Program.cs wiring: either add a small private Bridge method (IsOpeningTerritory(int)) used by the new dutyHost line and the `travel to` guard and leave line 193 untouched (the lambda is duplicated, but there is no edit to the verified travel wiring), or state that hoisting rewrites line 193.
- .NET checks: put the DutyHost guard check in a new static class file in Duty.Checks that takes its own helpers, plus one call line in Duty.Checks/Program.cs (Codex-touched; unavoidable, keep it to one line). Alternatively put both checks in the existing E26-opening SelfTest group in OriginalFront/Program.cs. The `travel to` refusal and the OF_OPENING_TESTAID_EXIT override can only be checked in SelfTest.
- acs-late: build the DirectorState (pure, no sends) and set the pending marker before zone_change, or after setting it in _duty_zone_in flush at once when self.c.stage == 'spawned'. Send from the after_spawn hook under `with self.lock` (RLock).
- spawnid: get the handler from the DirectorState built before zone_change (st.handler, skip when st.row <= 0) inside the existing try/except pattern, so a missing cfc file can never stop the zone-in. Clear chara['director'] on the login burst (new connection) as well as in zone_change.
- Finder defaults: 871 state 1 then 388 type 3 (Kawari reference, protocol-map.md section 3.1), still overridable. Label the 871/388 field names INFERRED and only the offsets MEASURED-static.
- 797 and 929: in the first `finder` round keep both log-only. Add separate tokens (for example finder-797 and finder-929) that enable withdraw or commence only after a finder-log capture shows when the client sends them and with which payload byte. Use finder-auto for the first end-to-end entry.
- Registered-state cleanup: with `finder` on, the front sends `duty-op commence answer=withdraw` when ready-pending passes a timeout, on any zone_change that is not the duty enter, and on disconnect. The finder state resets on the enter result, the withdraw result and a refused commence. Add one live or selftest check that `duty start` still works after an abandoned finder registration.
- finder-unlock: either add to the hook list a duty-sync send after zone-in and a one-line hook in r_duty_state (2316), or drop the token and send ACS 131 only for a cfc typed in a test aid.
- Remove the opening-live-steps.md:104 'travel to 182' citation; keep docs/original-client-play.md:3709 as the only source for the rescue hatch.
- forced token: drop it, or use a distinct mode string (for example 'client-forced') so rules logs do not confuse it with the rules' own timeout abandon (Program.cs:2183).
- Live observation list: add as item 0 'can the Duty Finder window be opened from the menu at all, and which UNHANDLED client ops appear when it opens'. State that the spawnid run must be done alone before acs-late is added.