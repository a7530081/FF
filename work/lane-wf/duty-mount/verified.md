# duty-mount: verified findings (workflow 2026-12-08; independent re-check applied)

## Verdicts
Independent re-derivation, static only (nothing launched). Exe copy D:/Download/remake/work/original-client-run/game/ffxiv_dx11.exe, TC sheets, bridge log D:/Download/remake/work/original-client-run/logs/lobby-b-1796668793-e19d-xdir.log. My dumps and scripts: D:/Download/remake/work/lane-wf/duty-mount-verify/.

REFUTED
1. "Sastasha is InstanceContent row 1 / handler 0x80030001" — REFUTED (MS sheet + log). InstanceContent row 4 has +0x8a = 4 (its CFC link, read by exe 0x1893570 -> CFC getter 0x7f93a0); row 1 links to CFC 1 監獄廢墟托托・拉克千獄. cfc-4.json has instanceContentRow 4 and the live run sent handler 0x80030004 (log line 372/374). The values quoted for "row 1" (90 min, WinBGM 18, type 2, +0xa7 bit1 clear) are the same on row 4, so conclusions hold, but the P1 A/B value 0x80030001 is wrong: it must be 0x80030004.
2. "Global param 0x37 is written in exactly three places" — REFUTED (MS). Three more writers use `add r8, 0x37` before 0x98f5f0: 0x1674d72 (func 0x1674c80), 0x16743f0 (func 0x1674370), 0x16744c9 (func 0x1674470). 0x1674c80 is reached from ActorControl category 1609 (case 0xa7ef63) and sets the name with NO EventId condition, from InstanceContent row = p1>>16. Other 0x98f5f0 callers whose index I could not read are not excluded.
3. "Concrete director subclass is UNK" — RESOLVED (MS). Factory for 0x8003 is 0x188db80 (registered at 0xb48f3d). It switches on ACS 100 p2 (InstanceContent row). Row 4 -> 0x188dcc0 -> ctor 0x19185a0, vtable 0x22866f0, which differs from base 0x21c7de8 only in slot 0 and slot 0x9d8. So for Sastasha 0xba8/0xbb0/0xbc0 are empty and 0xbf0 returns 0. Rows 2-10 and most of 2-99 get their own subclasses (base only for 1, 11, 16, 66, 67, 69-72, 74-85, 87-98, and >99 unless type 7); those were not checked.
4. "ACS 100 ordering not guaranteed only for the AC 105 alternative" — the same uncertainty applies to P1 itself (see UNVERIFIABLE 1).
5. "DirectorUpdate is vfunc 0x1e0 = 0x1895300" (implied) — corrected (MS): slot 0x1e0 is thunk 0xb5ab10 (cat >= 0x80000000 -> 0xb5b890, else vfunc 0x9f0 = 0x1895300).

CONFIRMED (MS, re-derived)
A1: LogMessage 1531 raw has macro 02 29 03 EB 39 03 (gstr 56 -> index 0x37); InstanceContentType col0 = 1531 for 1-7, 9-13, 17, 19, 20 and 7100 for 8. Ctor tail 0xb5b40c-0xb5b508: CFC id from 0x29113d4, 0x7c-byte CFC copy to +0x4d0, name to +0x358, param set only if LocalPlayer (0x2918af0) non-null AND [player+0xf4] == *(director+0x338). SetTitle 0xb55ad0 has the same condition. SetEventId 0x855f30 = `or [rcx+0x9b],0xc; mov [rcx+0xf4],edx`; its 6 callers are as listed; spawn apply reads common +0x40 (0x8899cc). InitDirector 0xb49810: factory call 0xb49937, then vfunc 0x858, then (vfunc 0x890 returns 1) SetEventId(player, handler) at 0xb49982 — after the ctor. InitZone +6 stored unconditionally at 0x5d2a96. Log InitZone bytes = territory 1036, instance 1, CFC 4, flags 0x80.
A1b: 0xb58d10 sets +0xd48 = a1 + const and flags (&0xf7 | r8b<<3 | 4); vfunc 0xa20 = word[+0xe0c] x 60; ScreenImage table 0x21c8aa0 type 2 = rows 3/4/5/102 (120021 jingle 8, 120022 jingle -1, 120023 jingle 9, 120024 jingle 8); banner block skipped on [+0x546] bit0; CFC 4 has it clear.
A2: jump table 0x18959f0; cases 1-6 and 0xf at 0x1895344 / 0x1895449 / 0x1895490 / 0x18954d6 / 0x1895517 / 0x18955a3 / 0x18958f4 behave as described. Argument mapping is now MS, not INF: 0xa7c243 -> 0xb6a8e0 -> vfunc(this, cat, a1=r8d, a2=r9d, a3, a4). AC 130/131: p1 row, flag = (p2 == 1).
A3: 240 fields incl. the +0x28 bit 0x4 gate at 0xa849c7 and bits 0/1/3/4; 940 = entity at +0x10, three floats to +0x1a4/+0x1a8/+0x1ac, first time sets flag bit0, calls 0x1633590, state 1; 926 = case 0x17c2947 calls 0xa84e40(r14d) which looks up the chest by +0x78 == id among 40 slots, payload unused by the lookup; client open = opcode 0x17f (383), size 0x18, u32 entity (obj+0x78) at payload +0, same buffer layout as ClientTrigger 119 in 0xa6ed60; callers 0x1633a9d and jmp 0x5f37bf.
A4: CT 0x333 from 0xb570e0; five callers pass 0, 0xa2a617 passes bl. TerminateDirector 0xb6a270 as described.
A6 (code read, by function): `_dsend` sends without src; `p_open_treasure` puts xyz in the float slots (log line 635 shows 373.2/46.7/-222.5 sent as timers); `p_create_treasure` writes b[0x28] = 0/1 only; `DirectorState.restart` sends a1 = 0; `p_player_spawn` writes 0 at common +0x40; no 383 in `CLIENT_HANDLED` or anywhere in bridge_front.py / zone_c.py / duty_director.py; CT 819 forwarded as leave; `ZoneConn.ipc` accepts `src=`.
B: full regeneration from sheets matches the table row for row (60 named mounts with actions, 52 eligible; ids, names, BGM rows, categories) and equals the analyst JSON. Counts 451 / 324 / 316, seats 305/11/7/1, FlyingCondition 318/5/1, bit 0x40 only on unnamed rows 131 and 132, 32 no-emote mounts (same list), emotes 117 / 113. Exe reads confirmed: IsMountAction 0x8aadb0 (Mount+0x38 -> 6 x u16), emote gate Mount+0x54 bit 2 at 0x5e4149, state fn 0x5e4f40 returns 3 when mounted, 0x5e4490 state 3 = Emote+0x26 bit0 then +0x14, ride BGM Mount+0x32 at 0x865e5c, auto-use path 0x897a85 calls GetActionStatus/UseAction with type 1.

CONFIRMED on prior-lane evidence, not re-derived
- r14d in the dispatcher is the segment source actor: rests on the measured note in `ZoneConn.ipc` (NPC packets need the NPC id as src). So "926 with default src never finds the chest" stands.

UNVERIFIABLE (not checked or not decidable statically)
1. That P1 as written fills the name. The director is created only when LocalPlayer != null, [0x29113c0] == 2 and [0x2722a40] is 0 or 1; otherwise the request is queued (0xb499da) and replayed by 0xb49740. In the run ACS 100 was sent 11 ms BEFORE PlayerSpawn (840.234 vs 840.245). Whether the ctor ran on the old player object before the new spawn was applied cannot be decided statically.
2. "0x40000003 is a screen fade" — vfunc 0x490 / 0xe7f00 not re-read; only the call (0, 0x5a, 1) and timer slot 3 / 3000 ms are confirmed.
3. 334 field reads; UI event 0x16 agents; ICD addon for the timer.
4. Topic B: category gates 0x89d8e4 / 0x89f1f0 / 0x9ad84b, Action+0x2c == 0x19 branch, permission row 0x61, condition 43, CT 500/501, dive gate, and the mounted hotbar wire request (only the auto-use path is measured as type 1).
5. Dialog kind 10 = leave; meaning of non-zero CT 819 p1.

## Corrected findings
# Duty completion and mount actions — corrected findings (static, 2026-12-08; nothing run live)

Labels: MS measured statically, REF reference source, INF inferred, UNK unknown. Scratch: D:/Download/remake/work/lane-wf/duty-mount-verify/ (a1.asm, f_1895300.asm, factory*.asm, treasure.asm, w37.asm, mb.py, sa.py, sc.py).

## Corrections to the previous write-up
- **Sastasha is InstanceContent row 4, handler 0x80030004** (MS sheet: row 4 +0x8a = CFC 4; log: `DIRECTOR begin ... InstanceContent row 4 handler 0x80030004`). Every "row 1" in the earlier text should read row 4. Sheet values are the same (90 min, WinBGM 18, type 2, +0xa7 bit1 clear).
- **Director class for row 4 is known** (MS): factory 0x188db80 -> ctor 0x19185a0 -> vtable 0x22866f0, identical to base 0x21c7de8 except slots 0 and 0x9d8. vfuncs 0xba8 / 0xbb0 / 0xbc0 are empty and 0xbf0 returns 0. Other dungeons (rows 2, 3, 5-10 and most below 100) have their own subclasses, unchecked.
- **Param 0x37 has more than three writers** (MS): also 0x1674c80 (ActorControl 1609, unconditional, name from InstanceContent row p1>>16), 0x1674370, 0x1674470. What that 0x1674xxx module is: UNK.
- **InitDirector is deferred, not just "queued by the client"** (MS 0xb49810 / 0xb49740): it is created only when LocalPlayer exists, [0x29113c0] == 2 and [0x2722a40] is 0 or 1; otherwise stored and replayed each update. TerminateDirector also purges the pending queue.
- **ACS 109 argument mapping is MS**: vfunc 0x1e0 (thunk 0xb5ab10) -> vfunc 0x9f0 = 0x1895300(this, cat, a1, a2, a3, a4).

## A1. Empty name in 「…」任務開始
- LogMessage 1531 uses global string 56 (index 0x37) (MS).
- The ICD ctor and SetTitle write it only if the local player exists and its EventId (+0xf4) equals the director's handler id (MS 0xb5b4b1-0xb5b4c5, 0xb55af0-0xb55b04).
- InitDirector sets the player's EventId after the ctor (MS 0xb49982), so a player spawned with 0 never matches at ctor time. Root cause stands (INF from MS).
- REF support: newer Kawari CommonSpawn.handler_id is documented as needing to be set on the local player for UI, and its player spawn sends `content_handler_id`; it sends InitDirector in reply to a client message, not straight after InitZone.
- Run order (log): InitZone 840.231, ACS 100 840.234, PlayerSpawn 840.245, CT 808 + CT 801 p1 0 at 840.910, FinishZoning 840.912. ACS 100 goes out before the spawn, so whether the ctor saw the old or the new player object is UNK.
- A non-zero player EventId is already the steady state after InitDirector, so P1 adds no new state. One reader found: 0x898fb6 refuses an action with error 0x555 when the target has an EventId whose handler type has flag bit 2 and the caster's EventId differs (MS). Relevant if duty monsters are ever spawned with the handler id.

## A1b. Timer
- 0x40000001 -> 0xb58d10(a1, running) sets director+0xd48 and flags; max = TimeLimitmin x 60 (MS).
- ScreenImage: vfunc 0xbf0 is asked first, then table 0x21c8aa0; type 2 = rows 3 / 4 / 5 / 102 (MS). Which image is which banner: INF.
- Commence also calls 0xa4ce10(obj, 0x39) for type 2 (MS, purpose UNK).
- Which addon draws the timer: UNK.

## A2. DirectorUpdate categories (MS)
| Category | Effect |
|---|---|
| 0x40000001 | timer = a1 s running; ScreenImage idx 0; LogMessage from +0xe30; UI event 0x16 {2, a1}; vfunc 0xba8 |
| 0x40000002 | stop timer; ScreenImage idx 1 unless IC+0xa7 bit1; if a1 != 0 BGM setter 0xb57c90(a1); vfunc 0xbb0(a2) (empty for row 4) |
| 0x40000003 | stop timer; if a1 == 1: UIModule vfunc 0x490(0, 0x5a, 1) and timer slot 3 for 3000 ms. No banner, no BGM. What 0x490 shows: not re-read |
| 0x40000004 | timer = a1 running, no banner |
| 0x40000005 | clears running bit, 0xb583b0; then vfunc 0x490(2, 0x3c, 1) or a flag, by director word +0x78 |
| 0x40000006 | timer = a1 s running; ScreenImage idx 3; a2 -> +0x1fc0, a3 byte -> +0x1fde; vfunc 0xba8; UI event 0x16 {3, a1} |
| 0x4000000f | timer = a1 not running; vfunc 0xbc0; slot 5 for 3000 ms |
- Clear banner + music = 0x40000002 with a1 = 18 (BGM_System_WinLoop) (MS for the handler and sheet; that it sounds right is unobserved).
- AC 130 / 131: p1 = InstanceContent row, flag = (p2 == 1) (MS).

## A3. Treasure
- 240 layout as previously tabled (MS), including: item count and ids are read only with +0x28 bit 0x4; +0x20 becomes the chest's EventId.
- 940: entity at +0x10; +0 / +4 / +8 are three floats stored to +0x1a4 / +0x1a8 / +0x1ac, not a position (MS). Names CountdownTime / CountdownStartTime / ClaimTime are REF.
- 926: chest found by the id passed to the handler (segment source actor per the measured ipc convention), matched against obj+0x78 (MS).
- 940 and 926 are both skipped when global byte 0x290e5a3 has bit 4; the same bit suppresses CT 801 (MS; meaning UNK, tested in about 440 places).
- Client open request: opcode 383, u32 entity at +0 (MS). It is sent only if 0xb74050(local player) passes; after sending the chest gets flag 0x10; kind 1 chests also call 0xa4ce10(…, 0x6e) (MS).
- 334 / 338 / 696 / 307 / 970: not decoded.

## A4 / A5
- Leave: CT 819 {u8}; 5 senders pass 0, one passes a variable (MS). AC 101 as described (MS).
- Wipe / restart: 0x40000005 then 0x40000006 with a1 = seconds (MS).

## A6. Current code (read, by function)
- `BridgeConn._dsend` sends with the default source, so 926 cannot find the chest.
- Coffer flow is 240 -> 926; 940 is test-aid only and `p_open_treasure` sends xyz as the three timers.
- No handler for client opcode 383.
- `DirectorState.restart` sends a1 = 0.
- `p_create_treasure` never sets +0x28 bit 0x4, so item_count / items are ignored by the client.
- `p_player_spawn` writes 0 at common +0x40; it is sent from two places in zone_c.py.
- `_duty_zone_in` sends ACS 100 right after InitZone, before PlayerSpawn.
- CT 819 is forwarded to the rules as leave.

## Topic B — mounts
- Sheet facts all re-counted and equal (MS): 451 rows, 324 named, 316 eligible, 60 named with actions (52 eligible); seats 305 / 11 / 7 / 1; FlyingCondition 1 x 318, 0 x 5 (103, 128, 378, 404, 405), 2 x 1 (mount 1); Mount+0x54 bit 0x40 only on unnamed rows 131 and 132.
- The 60-mount table in the previous write-up (B3) is correct as written, ids and TC names verbatim; only 84 胖莫古利 has 2 seats among them.
- Client mechanics confirmed (MS): IsMountAction 0x8aadb0; emote gate Mount+0x54 bit 0x02; mounted emote state 3 needs Emote+0x26 bit0 and uses Emote+0x14; ride BGM read from Mount+0x32 in the mount setup and passed to 0x819fd0 client-side; auto-use path issues type 1.
- The 32 mounts refusing emotes: same list as before (MS).
- Not verified: the hotbar wire request (473 / 117, type 1 is INF), category gates, permission row, condition 43, dive.

## Server work implied
- Duty: P1-P5 below. Mount actions: none required by static evidence; `_mount_action` already matches the client list check.

## Corrected patches
Proposals only; nothing edited. Owner: the lane that writes D:/Download/remake/work/original-client-run/ and src/. Functions are named because line numbers drift.

**P1. Duty name — `zone_c.p_player_spawn`, `BridgeConn.zone_change` / `_duty_zone_in` (changed from the original).**
- Write the handler id at common-spawn +0x40 for the player's own spawn in the duty: `struct.pack_into('<III', b, o + 0x40, c.get('director', 0), INVALID, INVALID)`. Value for Sastasha is 0x80030004, not 0x80030001.
- Set `chara['director']` before the instance InitZone and clear it to 0 on every other zone change; both `p_player_spawn` send sites in zone_c.py read the same dict.
- Also send ACS 100 no earlier than the instance PlayerSpawn. Today it goes out 11 ms before it, and the ctor needs the player's EventId at construction time. With both changes the name is set whichever way the client orders creation (INF; MS for the condition).
- Keep it behind one switch (e.g. OF_DUTY_SPAWN_EVENTID=1) for the A/B.
- Do not use AC 105 or AC 1609 as the fix: 105 races the ctor; 1609 sets the name unconditionally but its module and side effects are UNK.

**P2. 926 source — `duty_director.Pkt`, `DirectorState.fade_treasure`, `BridgeConn._dsend`.** Unchanged. Add `src` to `Pkt`; `fade_treasure` sets src = chest entity; `_dsend` passes `src=k.src` to `self.c.ipc` (it already accepts `src`).

**P3. Coffer open — `zone_c.CLIENT_HANDLED`, bridge_front client dispatch, `duty_director.p_open_treasure`.** Unchanged in substance.
- Handle client opcode 383: u32 entity at payload +0; map to `DirectorState.treasures[ent]['index']`; send the rules `duty-op coffer`.
- On the award send 940 then 926 (src = chest) after the delay.
- `p_open_treasure(entity, countdown=0.0, start=0.0, claim=0.0)`; 0 / 0 / 0 is INF.
- Ignore a repeat 383 for a chest already opened.

**P4. Restart timer — `DirectorState.restart` and its caller in `_director_on_result`.** Send a1 = seconds for the timer (0x40000006 sets the timer to a1 and starts it; MS). Using the remaining time is INF. Fix the label "args 0 REF Kawari" (Kawari marks the args unknown).

**P5. 240 flags — `duty_director.p_create_treasure`.** `b[0x28] = (1 if not_targetable else 0) | (4 if item_count > 0 else 0)`. Update the docstring: +0x14 -> obj+0x1a4, +0x18 f32, +0x1c -> obj+0x1ac, +0x28 bit field.

**P6. Clear variant — `_director_on_result`.** Keep default '2'. Relabel 0x40000003 {1} as "UIModule vfunc 0x490(0, 0x5a, 1) + timer slot 3 for 3 s; no banner, no BGM". Do not call it a fade until observed.

**P7. Labels — `duty_director.py` header, `duty_flow.py`.** Replace "UI event 0x5a", "940 xyz + entity", "926 entity @0 INFERRED". Mark `duty_flow.py` superseded or update: client open = 383, leave = CT 819 {0}. Record: DirectorUpdate args are MS; Sastasha director uses vtable 0x22866f0 with empty 0xba8/0xbb0/0xbc0.

**P8. CT 819.** Unchanged: keep forwarding, log p1.

**P9. Mount actions — `_mount_action`.** No required change. Optional hardening: refuse when `ride_mount` is 0. Optional data: per-mount emoteAllowed (Mount+0x54 bit 0x02), per-emote mounted timeline (Emote+0x14).

**New caution (no patch yet).** If duty monsters or objects are later spawned with the handler id at +0x40, the player must carry the same id or the client refuses actions on them with error 0x555 (MS 0x898fb6). P1 covers this.

**Zero-input measurements, in order**
1. P1 A/B: spawn +0x40 = 0x80030004 with ACS 100 after PlayerSpawn, vs today. Read the chat line.
2. If still empty: same with ACS 100 delayed until after FinishZoning, to separate the two orderings.
3. `director complete2 18` then `director complete3`: record banner, music, and what 0x490 shows.
4. 240, then 940 with floats 0 and src default, then 926 with src = chest vs src = player.
5. 240 with count 1 and one item, with and without bit 0x4.
6. Wipe, then 0x40000006 with a1 = 0 vs a1 = remaining seconds.
Owner clicks still needed: opening a chest (383), leave-duty confirmation (CT 819 p1), a mount skill press (opcode / type), a mounted emote.

## Remaining unknowns
- **P1 outcome.** Whether the client builds the director before or after it applies the instance PlayerSpawn when ACS 100 arrives first. The gate globals 0x29113c0 (must be 2) and 0x2722a40 (must be 0 or 1) were not traced to their writers. The proposed order (spawn first, then ACS 100) avoids the question but is unobserved.
- **Other dungeons' director classes.** Only InstanceContent row 4 was resolved. Rows 2, 3, 5-10 and most rows below 100 get subclasses whose 0xba8 / 0xbb0 / 0xbc0 / 0xbf0 overrides were not read.
- **ActorControl 1609 and the 0x1674xxx module.** It writes the content name unconditionally and also owns a CT 819 sender; what it is and when retail sends it is unknown. Writers 0x1674370 / 0x1674470 have no direct callers found.
- **Param 0x37 writers.** Callers of 0x98f5f0 that load the index some other way than `add r8, 0x37` were not classified, so the list of six is a lower bound.
- **Global byte 0x290e5a3 bit 4.** Skips 940, 926 and CT 801; meaning unknown (tested in about 440 places).
- **CT 801 p1 = 0 sender for this director.** 0xb55aa0 sends it, but which vfunc of the InstanceContent director calls it was not pinned.
- **0x40000003.** What UIModule vfunc 0x490(0, 0x5a, 1) displays and what timer slot 3 fires.
- **0x40000005 branch.** Meaning of director word +0x78 (0xFFFF or 6) and the +0x15b flag.
- **Timer UI.** Which addon draws it and whether it needs DirectorVars or objective text.
- **Banner identities.** ScreenImage 120021 / 120022 / 120023 / 120024 were not opened; "start / clear / restart" are inferred from the code paths.
- **Loot packets.** 334 fields, and 338 / 696 / 307 / 970, not decoded. Retail values for the three 940 floats unknown.
- **240 fields.** Meaning of +0x12, +0x24 and flag bits 1, 3, 4.
- **CT 819.** Meaning of non-zero p1; that dialog kind 10 in 0xa0fee0 is the leave prompt.
- **Segment source actor.** Taken from the prior measured note in `ZoneConn.ipc`; I did not trace the dispatcher's caller.
- **Mount skill wire request and response.** Hotbar press not traced to a send; response and recast are REF only.
- **Topic B items not re-read.** Category gates, Action+0x2c == 0x19 branch, permission row 0x61, condition 43, CT 500 / 501 senders, dive gate.
- **The user's ultracode question** is outside this step; it supplies only the checked duty and mount facts for the parent to use.
