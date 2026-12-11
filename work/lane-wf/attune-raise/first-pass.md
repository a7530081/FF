# attune-raise: first pass (unverified)

# lane-wf/attune-raise: static results (2026-12-08, no launch, no input, no network)

Scope: exe copy `work/original-client-run/game/ffxiv_dx11.exe`, installed TC sheets, local reference sources. Labels: MS = measured statically (exe RVA or sheet row); REF = reference source, unverified for this build; INF = inferred; UNK = unknown. Dumps and helper scripts are in `D:/Download/remake/work/lane-wf/attune-raise/` (`regen.sh` rebuilds them). Nothing here was observed in the running client.

## Corrections to earlier findings
- **State 5 is not ActorSetPos-only.** `work/lane-attune/findings.md` section 2 attributes WarpInfo state 5 to ActorSetPos alone. InitZone (0x81fdf0, at 0x82037c) sets it too. MS.
- **VFX 112 is not an aethernet VFX.** 0x820890 (plays VFX 0x70 = 112 on the player) has exactly two callers, 0xa0ff60 and 0xa1099f, both in the Revive module (the death-return path before CT 200 {8}). The earlier "client's own warp uses VFX 112" rationale for aethernet is withdrawn. MS.
- **Warp type 4 for aethernet is withdrawn.** It was REF Sapphire only; see section 6.
- **CT 200 is not always {8}.** The `s5_ct_scan` row "CT 200 p1=8" for site 0xa0ffa9 misses the non-immediate path: 0xa0ffca `lea edx,[rax+5]` sends CT 200 {5}. The E10 notes already had this.

## (1) What stops the aetheryte touch loop for the local player
- **The client ends the cast itself.** Per-frame cast update 0x8c4540, completion chunk 0x8c4890..0x8c49f2: when elapsed ≥ total and the character is the local player (0x853320 at 0x8c48cd) and the cast is type 4 EventAction (0x896f20 returns 2 for type 4, table 0x896fe4), it does the following. MS.
  - 0x897950 clears CastInfo.
  - Clears chara+0xd6e bit 0.
  - 0x886e70(chara+0x1978, slot 0..1, 1) and 0x8c27e0 release the cast VFX slots.
  - Clears Condition 0x1e at 0x8c4951.
  - Calls 0x8c2940(chara, type 4, id, ...).
- **0x8c2940 takes the end timeline.** For type 4 it loads `esi = EventAction row +0xa` (0x8c2a80..0x8c2a90) and looks that ActionTimeline row up at 0x8c2e8a for the timeline container chara+0xa20. MS up to the row lookup; that the play call follows is INF.
- **Sheet row.** EventAction 19 共鳴: +6 = 169 `normal/aettouch_start`, +8 = 170 `aettouch_loop`, +0xa = 171 `aettouch_end`, +0xc CastTime 5. All three timelines share Slot 1, so 171 replaces the loop (INF). MS for the row.
- **Start reads +6 and +8.** 0x891c10 plays +6 then queues +8 through 0x5d5f00, and sets CastInfo type 4 with CastTime seconds. MS.
- **Category 3 with p1 = 0 does nothing for the local player.** 0xa74bba..0xa74bcb exits when 0x853320 is true. For other characters it clears the cast and plays row +0xa via 0x878ed0 (0xa74c63..0xa74caa). MS.
- **ActionManager side.** After completion, 0x8a00a5..0x8a0114 keeps AM+0x44 == 4 until the +0xa timeline is no longer playing (0x87a640). MS.
- **No completion packet seen.** The completion chunk has no ClientTrigger send among its direct calls. 0xb65ef0 → 0x16b38c0 → 0x9a3bd0 is a scripted-actor hook (gated by 0x853460 and a table lookup 0x9af3d0), not a network send as far as first-level calls show. MS for the calls; "client sends nothing on completion" is INF.

## (2) EventNotice opcodes 484 / 271 / 189 / 440 / 982
- **Not derivable per opcode from the exe.** All five (vtable slots 375..379) share one case, 0x17c2faa: `ecx = [pkt+0]` handler id, `dl = [pkt+4]` notice, `r9b = [pkt+5]` count, `r8 = pkt+8` args → 0xa6d420 → 0xb68b20 → handler vf 0x150(notice, args, count). The opcode is never consulted and none of the five has a duty-recorder size entry (`e2_sizes.json`). MS.
- **Likely capacities.** The EventPlay family in slots 333..340 ascends 2/4/8/16/32/64/128/255 in slot order (`event_packets.EVENT_PLAY`). By the same order: 484 = 2 args (16 B), 271 = 4 (24 B), 189 = 8 (40 B), 440 = 16 (72 B), 982 = 32 (136 B). INF. Sapphire variant names were not found in the local copy: UNK.
- **Practical consequence.** The client reads `count` u32s from +8 whatever the opcode, so 484 with count ≤ 2 and a 16-byte payload is the minimal safe choice. INF.

## (3) Condition 0x1e clear sites
Both are fallthrough .pdata chunks of larger functions, which is why no E8 caller was found.
- **Site A, 0x8a59a9.** Inside ActionManager cancel 0x8a5760..0x8a5a44. Only caller: 0x8c3750 in Character::CancelCast 0x8c3670(chara, actionType, actionId, showInterrupted), taken only for the local player. MS.
  - Server trigger: AC 15, case 0xa7b6f6 → 0x8c3670 with type = p2, id = p3, r9b = (p4 == 1). MS.
  - Other callers of 0x8c3670: 0xa7b7ca and 0xa7b939 (dispatcher; owning categories not resolved, UNK), 0x8c1aa8 (the Kill / AC 14 path), 0x9a3cff, 0x9ab778, 0x9abafe (0x9a.... module, no CT sends inside). MS.
  - For type 4, CancelCast stops EventAction +6 and +8 through 0x879820 at 0x8c3707..0x8c3733. So AC 15 {x, 4, 19, y} also stops the touch start/loop. MS.
  - 0x8a5760 also clears Conditions 0x39, 0x1b, 0x57 and AM+0x24..+0x33; Condition 0x1e only when AM+0x24 == 2. MS.
- **Site B, 0x8c4951.** The natural completion described in (1). No packet needed. MS.

## (4) Category 3: AC 921 or ACS 522
- **They are equivalent.** All three ActorControl opcodes funnel into 0x17c21bc → 0xa73d80(actor, category, p1, p2, p3, p4, p5, p6, target, flag). MS.
  - AC 921 (0x17c21a3): p5 = p6 = 0, target 0xE0000000.
  - ACS 522 (0x17c227c): p5/p6 from +0x24/+0x28, target 0xE0000000.
  - ACT 791 (0x17c222b): target from +0x28.
- **Case 3 reads only p1, p2, target and the flag byte** (0xa74b61..0xa74bb0). AC and ACS give identical values for all four. Only ACT would give a real cast target (CastInfo+0x10, AM+0x38); the effect of that is UNK. MS.
- The A/B in the earlier plan is unnecessary; use whichever the front already sends for the player.

## (5) What the client sends when the player moves or is hit during an event-action cast
- **CT 105 has three send paths** (sender 0xa4e280, all args 0). MS.
  - Input handlers 0x7463ca and 0x747bad. Gate: "is casting" 0x8a5a50, input id 0x20b or 3 pressed (0x603830), mask 0x473c on +0x2a344 clear.
  - EventFramework 0xb65e70, called at every local event-cast start (0x8a5688), tail-jumps to the sender.
- **Input ids.** 3 = ESC/CANCEL in the local ClientStructs enum; 523 = QUICK_PANEL there, which may be shifted for this build (REF/UNK). Neither is a movement input in that enum.
- **0xb65e70 gate is unresolved.** It needs a pending event entry (+0x3c78 / +0x3c88 / +0x4208), +0x447a not yet set, 0xb71020 true and 0xb70a10 false. Meaning UNK. Risk: a CT 105 may arrive immediately after category 3.
- **Movement.** No client packet specific to moving while casting was found. Sapphire interrupts the current action in its position handler (`PacketHandlers.cpp:178`) and on the cancel-cast command (`PacketCommandHandler.cpp:472`). REF. Whether the client cancels the cast locally on movement input was not found: UNK.
- **Being hit.** No client packet. The server would decide and send AC 15. INF.

## (6) Aethernet: PrepareZoning warp type, hide, and state 5 release
- **PrepareZoning 474 layout** (0x820810): +0 u32 LogMessage, +4 u16 territory, +6 u16 VFX on the player, +8 u16 loading-screen id, +0xa warp type → WarpInfo+0xc, +0xb hide, +0xc fade, +0xd flags. MS.
- **Hide byte** (0x8206a0). MS for the branches; what the vf 0x140 call looks like is UNK.
  - 0: local player untouched.
  - 2: 0x8c13a0(player, 0.5), also on the mount.
  - 1 or ≥ 3: vf 0x140(9, 0).
- **Flags** (0x81dca0). MS.
  - bit 0: skip the territory-name lookup.
  - bit 1 (0x2): WarpInfo+0x50 = 1.
  - bit 2: +0x51.
  - bit 3 (0x8): +0x48 = 1 plus 0xa3a150.
  - bit 4: +0xc6.
- **Fade and Condition.** Fade 0xFF = no screen fade; otherwise fade × 30 via vf 0x490, or vf 0x4b0 when +8 is non-zero. PrepareZoning always sets Condition 45 (0x81dec5). MS.
- **Warp type constants.** The exe registers WARP_TYPE_NORMAL = 1, RENTAL_CHOCOBO = 9, CHOCOBO_TAXI = 10, TOWN_TRANSLATE = 15 at 0xb5200a..0xb5204f (`warptype_strs.txt`). Completion code tests for 15 or 31 at 0x5d4106. MS. That aethernet is type 15 matches the ClientStructs comment (REF); no local Lua dump references WARP_TYPE_*.
- **ActorSetPos 937 layout** (0x8209a0): +0 u16 rotation, +2 u8 warp type, +3 u8 flags, +4 u32, +8 xyz. MS.
  - For the local player, warp type ≠ 0 and ≠ 0x13 sets state 5, Condition 45, +4 = 0, +0x54 = 0 (0x820c36..0x820c6f).
  - Warp type 5 or 8 additionally resets the timeline container (0x87a0e0 at 0x820bb5).
  - Types in mask 0x9000d0 (4, 6, 7, 20, 23) stop timelines.
- **State 5 release is client-driven** (WarpInfo update 0x81e63c..0x81f09b). MS.
  - Ready check: module-ready predicates, global 0x2911_3bc == 2, draw object ready, and at 0x81e744..0x81e760 a block on +0x48 unless EventFramework predicates pass.
  - Then elapsed ≥ 3.0 s, or +0x50 set (PrepareZoning flag 0x2).
  - Then: clear Conditions 51 and 45, send CT 201 {p1 = diagnostic mask, p2 = warp type} at 0x81ef5c, call 0x8211d0 (CT 816), state = 0.
  - After 45.0 s it completes anyway with p1 non-zero (bits built at 0x81e869 onward).
- **CT 201 is a notification, not a request.** No server reply is needed to leave state 5. INF from the code path.

## (7) Raise prompt, answers, stand-up, KO, weakness
- **The prompt is driven by a status, not a dedicated packet.** Revive module (global 0x2940f20) update 0xa10520, state 2: the player is dead (chara+0x2354 == 2) for ≥ 3.0 s, then 0x862760(StatusManager, 0x94, any source) at 0xa1070b. MS.
  - If status 148 is present, dialog kind 2 opens with remaining = |entry+4| (0x862570) and raiser = entry+8 (0x8625a0).
  - Suppressed when mode arg chara+0x2355 is 3..5, or content flag +0x1fe5 & 0x20.
- **Sheet rows.** Status 148 復活 "接受別人發動的復活"; 1140 復活 "可選擇在原地復活" (dialog kind 7 → CT 0x89c); 43 衰弱; 44 瀕死; 418 生還 (description mentions temporary invulnerability, Flags 39); 2648 生還 (short description). MS.
- **Dialog text** (AgentRevive, agent id 0xa9, 0xae9de6). MS.
  - agent+0x44 = raiser id, +0x40 = seconds.
  - 0xaea900 resolves the name from the party list, then the object table.
  - Name found: Addon 3787 "要接受<name>的救助嗎？". Otherwise Addon 112 "接受復活嗎？".
  - The countdown is refreshed each frame from the status's remaining time (0xaea200; kinds 2, 5, 10).
- **Answers** (callback 0xa0fee0, table 0xa10054). MS.
  - Accept: CT 200 {5}, Revive state 3.
  - Decline or any non-positive result: CT 205 {0}, and +0x2c = 1, +0x2d = 0.
  - After a decline, no dialog at all is shown, not even the return one, until status 148 is gone (0xa1061b..0xa10637).
  - Auto-accept hook 0x80f2e0 is a stub returning 0.
- **Timeout.** When 148 disappears the module closes kind 2 through 0xa101a0 → 0xaea120 → 0xaea850 (addon close) with no CT in that path, and shows the return dialog. MS. Whether the addon close fires the callback (a late CT 205) is UNK.
- **Return dialog** (kinds 1/4/5/6/8/9): accept = 0x820890 (VFX 112) then CT 200 {8}. Kind 10 = leave duty (0xb570e0). MS.
- **Stand-up.** State 3 returns to 0 only when mode ≠ 2 (0xa105ed). MS. Existing E10/E20 path: AC 200 {0, 1, 0, 113} plays timeline 77 and LogMessage 560, then SetMode 1; the stand-up was seen live in e20-erz.
- **Retail-style stand-up.** PrepareZoning {same territory, hide 2, flags 0x2, VFX 113} then a warp. REF Kawari (its `AcceptRevive`, warp type 8). ClientStructs names warp type 5 "Revive by others" and 8 "Resurrection". REF. MS support: ActorSetPos types 5 and 8 reset the timeline container.
- **KO.** Existing: HP 0, AC 14, AC 2 {2, 0}; live in E20. Mode arg must stay outside 3..5 or the dialogs are suppressed. MS.
- **Weakness / brink / Transcendent.** Plain StatusEffectList 851 entries {u16 id, u16 param, f32 seconds, u32 source}: 43, 44, 418. Durations are not in the sheets: UNK (the project uses 100 s as INF).

## Key files
- `D:/Download/remake/work/lane-wf/attune-raise/revive_module.asm`, `raise_a0fee0.asm`, `agent_revive.asm`, `status_getters.asm`
- `D:/Download/remake/work/lane-wf/attune-raise/eventaction_end_8c4890.asm`, `castfinish_8c2940.asm`, `castcancel_8c3670.asm`, `am_cancel_8a5760.asm`, `am_eventcast_8a54f0.asm`
- `D:/Download/remake/work/lane-wf/attune-raise/ac_dispatch_cases.asm`, `prepzone2.asm`, `actorsetpos_8209a0.asm`, `warpinfo_all.asm`, `warptype_strs.txt`, `sheets_out.txt`, `addon_out.txt`

## Patches
# Patch proposals (none applied; I did not edit src/, data/, tests/, docs/ or work/original-client-run/)

All are for the front in `work/original-client-run/`. Each should sit behind its own switch, default off.

## P1. OF_RAISE_PROMPT — original accept/decline resurrection dialog
Files: `bridge_front.py` (`r_raise`, `_e19_trigger`, `_status_entries`).
1. **`r_raise` for the player while `player_native_dead`:** do not stand up at once. Store `pending_raise = {source: raiser actor id, hp, until: now + 60}`. Add `(148, 0, remaining, raiser actor id)` to the player's status entries and resend StatusEffectList 851.
   - The raiser must be a spawned actor or party member so 0xaea900 resolves the name (Addon 3787); otherwise the client shows Addon 112.
   - The 60 s offer length is INF.
   - The dialog only appears ≥ 3.0 s after death (Revive state 1 → 2), so a raise that lands earlier just waits.
2. **`_e19_trigger`, CT 200 with p1 == 5 and a pending raise:** remove 148, then run the existing `_raise_native` (AC 200 {0, 1, 0, 113} → SetMode 1 after `RAISE_STAND_S`). In `done_player` set HP to 20% of max and resend the status list with 43 (or 44 if 43/44 was already present) plus 418 生還.
   - 418 seconds: INF, about 5 s; 43/44 keep the project's 100 s.
3. **CT 205:** drop the pending raise and resend the status list without 148 immediately. This is required: while 148 stays, the client shows no dialog at all. The return dialog then comes back on its own.
4. **Expiry at `until`:** same as CT 205 (remove 148). Tolerate a late CT 205.
5. **AI companions:** keep the instant stand-up (no dialog exists for them).
6. **Rules side:** hold the "revived" result until the front reports accept, or let the front report accept/decline/timeout to the rules host (`link.send(type='raise-answer', accepted=...)`). Either way the monster-disengage logic must treat the player as dead until accept.

Sub-switch **OF_RAISE_WARP** (A/B only): on accept send PrepareZoning {same territory, warp 5, hide 2, fade 1, flags 0x2, VFX 113}, then ActorSetPos {pos, rot, warp 5}, then SetMode 1 and HP/status. The mechanism is MS in parts; the sequence is REF/INF.

## P2. OF_ATTUNE_CAST — revises lane-attune section 4
Files: `event_flow.py` (`_route_Aetheryte`), `event_packets.py`.
- **Sequence:** 766 → 721 → category 3 {1, 19} on the opcode already used for the player (AC 921 and ACS 522 are equivalent) → server waits 5.0 s → ACS 509 → `event_notice(handler, 0, [1] if first teleport unlock else [])` on opcode 484, 16-byte payload {u32 handler, u8 notice, u8 count, 2 pad, u32 args[2]} → EventFinish 177 → Conditions 792.
- **Drop** the category 3 {0, 19} step (ignored for the local player) and the AC/ACS A/B.
- **Cancel:** on a position update that moves the player more than a small threshold during 'cast', send AC 15 {0x219, 4, 19, 0} and skip 509. This stops timelines 169/170 and clears Condition 0x1e on the client.
- **CT 105 guard:** treat a CT 105 as cancel only if it arrives more than ~300 ms after the category 3 send. 0xb65e70 can emit one at cast start; log any earlier one and ignore it.
- **No server "end animation" packet:** the client plays 171 itself.

## P3. OF_AETHERNET_FX — revises lane-attune section 2
Files: `bridge_front.py` (`zone_change`), `travel_packets.py`.
- **Cross-territory aethernet:** PrepareZoning {warp 15, hide 2, fade 1, flags 8, VFX 0 at first}. The departure VFX id is UNK; A/B 112 vs 0. InitZone as today; arrival ACS 200 as today.
- **Same-territory aethernet (sub-switch):** PrepareZoning {same territory, warp 15, hide 2, fade 1, flags 0x2 without 0x8} → about 0.5–1 s → ActorSetPos 937 {pos, rot, warp 15}.
  - Flag 0x2 skips the 3 s minimum wait.
  - Flag 0x8 sets WarpInfo+0x48, which can block the ready check at 0x81e75c.
  - Completion is the client's CT 201 {0, 15}. If none arrives within about 6 s, fall back to the full `zone_change`.

## P4. Corrections to record (docs owner)
- `work/lane-attune/findings.md` section 2: state 5 is also set by InitZone; VFX 112 belongs to the Revive return path only; warp type 4 is not supported by this exe's evidence.
- `work/lane-instance-wire/findings.md` section D: accept-raise is CT 200 {5}, return is CT 200 {8}.

# Zero-input live measurements (pass criteria)
- **R1.** With the player dead ≥ 3 s, send StatusEffectList including (148, 0, 60.0, companion actor id). Pass: screenshot shows "要接受<companion>的救助嗎？" with a countdown. Repeat with source 0xE0000000: expect "接受復活嗎？".
- **R2.** With R1's dialog open, resend the list without 148. Pass: raise dialog closes, return dialog reappears; log whether a CT 205 arrives.
- **R3.** While dead with 148 present, send SetMode {2, 3}. Pass: no dialog (mode-arg suppression). Diagnostic only.
- **R4.** Accept and decline need an owner click. Expect CT 200 {5} / CT 205 {0} in the front log. Then stand-up with HP 20%, icons 43 and 418.
- **R5 (OF_RAISE_WARP).** After a simulated accept (TESTAID), send PrepareZoning (warp 5, hide 2, flags 2) + ActorSetPos warp 5. Pass: CT 201 {0, 5} within about 2 s, character standing after SetMode 1.
- **A1.** Category 3 {1, 19}. Pass: touch animation, 5 s cast bar, at +5 s the end animation and idle with no further packet; then a queued 0x750 action is accepted (Condition 0x1e released). Log any CT 105 within 300 ms of the send.
- **A2.** During the cast, send AC 15 {0x219, 4, 19, 0}. Pass: bar interrupted, loop stops.
- **A3.** Notice on 484 with count 1 arg 1, then count 0. Pass: VFX + LogMessage (+ UNLOCK_TELEPO image for arg 1). If nothing shows, try 271 with a 24-byte payload.
- **A4.** During the cast, MoveTo the player with no server cancel. Record whether the client cancels locally and whether it sends CT 105.
- **B1.** Cross-territory with warp 15, hide 2 vs 1 vs 0. Screenshot at +0.3 s to label the three hide branches.
- **B2.** Same-territory path with flags 0x2. Pass: CT 201 p1 == 0, p2 == 15 within about 2 s. Repeat with flags 0x2 | 0x8 and with flags 0 (expect about 3 s). A CT 201 with non-zero p1 at about 45 s is the timeout mask; decode it against 0x81e869 onward.

## Unknowns
1. **Raise-dialog close callback.** Whether closing the raise dialog programmatically (status 148 removed) fires the SelectYesNo callback and so a late CT 205. The close path 0xaea120 → 0xaea850 shows no send, but the addon side was not traced.
2. **Durations.** Raise offer (60 s assumed), 衰弱 / 瀕死 (100 s assumed), 生還 418. None are in the sheets, and the local Sapphire copy has no weakness or Transcendent code.
3. **418 vs 2648.** Which 生還 row retail applies in which content. Both rows exist; 418 carries the invulnerability description.
4. **Retail accept-raise sequence.** Only Kawari's return-to-entrance path exists locally (warp 8, hide 2, flags 0x2, VFX 113). Whether warp type 5 is what retail sends for an in-place raise is REF from an enum comment.
5. **EventNotice per-opcode sizes.** Cannot be derived from the exe (shared size-agnostic handler, no recorder entry). The 2/4/8/16/32 mapping is by slot-order analogy with EventPlay.
6. **0xb65e70 gate.** The condition under which this EventFramework call, made at every local event-cast start, sends CT 105 (fields +0x3c78, +0x3c88, +0x4208, +0x447a, +0x447b; predicates 0xb71020, 0xb70a10).
7. **Input id 0x20b.** The second key that triggers CT 105. The local ClientStructs enum says QUICK_PANEL, which may not match this build.
8. **Local cancel on movement.** Whether the client cancels an event-action cast on movement input by itself. No such path was found; 0x9ab615 / 0x9ab960, which call CancelCast locally, were not identified.
9. **Other CancelCast callers.** Which ActorControl categories own 0xa7b7ca and 0xa7b939.
10. **End timeline play call.** The dump of 0x8c2940 shows the row +0xa lookup at 0x8c2e8a but I did not follow it to the actual play call.
11. **Hide visuals.** What vf 0x140(9, 0) (hide 1) looks like, and which way 0x8c13a0(player, 0.5) (hide 2) fades.
12. **Aethernet departure VFX.** No client or reference source ties a VFX row to town-translate warps.
13. **State-5 ready check details.** The global at 0x29113bc that must equal 2, and the exact meaning of the +0x48 block at 0x81e744..0x81e760, for a same-territory warp with no InitZone.
14. **ActorSetPos fields.** The +3 flag bits (bit 0, bit 1) and the +4 u32 (passed to 0x5d3f00).
15. **ACT 791 for category 3.** Whether a real cast target changes facing or the cast bar.

Nothing in this lane was run against the client; every sequence above still needs the listed zero-input measurements or an owner click.
