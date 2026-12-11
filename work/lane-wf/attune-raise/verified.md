# attune-raise: verified findings (workflow 2026-12-08; independent re-check applied)

## Verdicts
Method: every item below was re-disassembled from work/original-client-run/game/ffxiv_dx11.exe (sha256 d0a0673b…) with my own copies of the tools in D:/Download/remake/work/lane-wf/attune-raise-verify/, plus the installed TC sheets and the local reference trees. Nothing was launched. "CONFIRMED" means I traced operand, branch and caller myself; it does not mean observed in the running client.

RAISE (7)
- CONFIRMED (MS) Accept = CT 200 {5}, decline = CT 205 {0}. Callback 0xa0fee0, jump table 0xa10054: kind 2 -> 0xa0ffb7. Accept path needs result count > 0 and value 0; 0xa0ffca `lea edx,[rax+5]` with eax == 0, then ecx = 0xc8 at 0xa0ff9c, state (+0x10) = 3. Otherwise ecx = 0xcd, all args 0, word [+0x2c] = 1 (so +0x2c = 1, +0x2d = 0).
- CONFIRMED (MS) Kinds 1/4/5/6/8/9 -> return path (0xa0ff31), kind 7 -> CT 0x89c, kind 10 -> 0xb570e0, kind 3 -> nothing.
- CONFIRMED (MS) Prompt is driven by status 148. 0xa1070b calls 0x862760(StatusManager, 0x94, 0xE0000000); 0xE0000000 means "any source" (0x862778). Remaining time = |f32 at entry+4| (0x862570), raiser = u32 at entry+8 (0x8625a0). Entries are 0x10 bytes {u16 id, u16 param, f32 time, u32 source}, which matches the tuple `_status_entries` builds (bridge_front.py:2581).
- CONFIRMED (MS) 3.0 s gate: state 1 -> 2 at 0xa10b9f compares the death timer with the float at 0x1fdc028 = 3.0. Dead test is chara+0x2354 == 2.
- CONFIRMED (MS) Suppression: chara+0x2355 in 3..5 (0xa1074c) or content +0x1fe5 & 0x20 (0xa10764) -> no dialog.
- CONFIRMED (MS) Decline latch: 0xa1061b..0xa10637. While +0x2c == 1 the update returns unless "has status 148" (0x864be0) equals +0x2d (0 after a decline). So no dialog of any kind is shown until 148 is gone.
- CONFIRMED (MS) Dialog text: AgentRevive id 0xa9; agent+0x44 = raiser, +0x40 = seconds (0xae9df0..0xae9e00); name empty -> Addon 0x70 (112), else Addon 0xecb (3787) (0xae9e41 / 0xae9e6b). 0xaea900 skips the lookup for 0xE0000000. Sheet rows: Addon 112 接受復活嗎？, 3787 要接受<name>的救助嗎？.
- CONFIRMED (MS) Auto-accept hook 0x80f2e0 is `xor al,al; ret`.
- CONFIRMED (MS) After accept the module stays in state 3, closing every dialog each frame (0xa10210), and returns to 0 only when chara+0x2354 != 2 (0xa105ed).
- CORRECTED (MS) 0x820890 is not just "plays VFX 112". It plays VFX 0x70 on the local player, calls 0x821610(WarpInfo, 0x1e), stores the position, sets WarpInfo state 3 and Condition 45, and returns a bool. CT 200 {8} is sent only if it returns true; if false the client prints LogMessage 0x1e41 (7745 切換區域時無法進行該操作。) and sends nothing.
- CONFIRMED with a limit (MS) 0x820890 has two direct rel32 callers (0xa0ff60, 0xa1099f), both in the Revive module. Indirect calls are not excluded.
- CONFIRMED (MS) Timeout path has no CT: 0xa101a0 -> 0xaea120 -> 0xaea850 (close by addon id through vf 0xa8). UNVERIFIABLE statically whether that close fires the callback; if it does, the result count is <= 0 and the client sends CT 205 {0}.
- CONFIRMED (MS, sheet) Status 148 復活 接受別人發動的復活; 1140; 43 衰弱; 44 瀕死; 418 生還 (invulnerability text); 2648 生還 (short text). No duration column.
- UNVERIFIABLE Durations (60 s offer, 100 s weakness/brink, ~5 s 生還) and the 20% HP figure. Nothing local supports them; they are project choices.
- REF only (checked in the local Kawari copy, servers/world/src/server/mod.rs:2076-2115): AcceptRevive sends PrepareZoning {same territory, WarpType::Resurrection = 8, vfx 113, hide 2, fade 1, flag 0x2} then warps to the entrance. It is the return path, not an in-place raise. "Warp 5 = revive by others" was not found in the local Kawari enum (it is Unk5 there): UNVERIFIABLE.
- NOT RE-DERIVED AC 200 {0,1,0,113} stand-up and KO packets (existing E10/E20 code, seen live per the docs).

ATTUNE CAST (1), (3), (4), (5)
- CONFIRMED (MS) AC 921, ACS 522 and ACT 791 all reach 0xa73d80 through 0x17c21bc. Opcode jump table 0x17c4f4c: 921 -> 0x17c215b, 791 -> 0x17c21e3, 522 -> 0x17c2234 (recorder call 0x807b00, then 0x17c227c -> 0x17c21bc). This reconciles the two earlier documents: both addresses are the same path.
- CONFIRMED (MS) Case 3 (0xa74b61) reads p1 ([rsp+0x70]), p2 ([rsp+0x78]), target and the flag byte only. p1 != 0: 0x891c10(chara+0x1ba0, p2, target), then for the local player 0x8a54f0(AM, p2, target). p1 == 0: returns at 0xa74bcb for the local player.
- CONFIRMED (MS) Start: 0x891c10 queues EventAction +6 and +8 through 0x5d5f00 and calls 0x8977e0(CastInfo, type 4, id, seconds = byte row+0xc). 0x8a54f0 sets AM+0x24 = 2, +0x34 = cast time, +0x38 = target, sets Condition 0x1e (0x8a5673), then calls 0xb65e70 (0x8a5688).
- CONFIRMED (MS) Natural completion needs no packet. 0x8c4890..0x8c49f2: elapsed >= CastInfo+0x38, local player, 0x896f20(type, id) == 2 -> 0x897950, clear chara+0xd6e bit 0, 0x886e70 slots 0..1, 0x8c27e0, clear Condition 0x1e (0x8c4951), then 0x8c2940.
- CORRECTED detail (MS) 0x896f20 is the spell-id lookup. For type 4 it returns Action id 2 (任務指令) via table 0x896fe4 entry 3 -> 0x896f8d. The test is "spell id == 2", not a type code.
- CONFIRMED and extended (MS) 0x8c2940 for type 4 loads esi = EventAction row +0xa (0x8c2a80..0x8c2a90), looks the row up at 0x8c2e8a, and esi is passed to the play call 0x878be0(chara+0xa20, si) at 0x8c32b4..0x8c32bb. This closes the analyst's unknown 10, except that I did not prove every branch between 0x8c2ed2 and 0x8c32b4 is taken (INF).
- CONFIRMED (MS, sheet) EventAction 19 共鳴: +6 = 169 aettouch_start, +8 = 170 aettouch_loop, +0xa = 171 aettouch_end, +0xc = 5.
- CONFIRMED (MS) Site A 0x8a59a9 is inside 0x8a5760, whose only direct caller is 0x8c3750 in CancelCast 0x8c3670 (local player only). Condition 0x1e is cleared only when AM+0x24 == 2 (0x8a5981).
- CONFIRMED (MS) AC 15 (0xa7b6f6): CancelCast(chara, type = p2, id = p3, showInterrupted = (p4 == 1)). p1 is a LogMessage id, used only if non-zero and the Action row has +0x3d & 8 (0xa7b74f..0xa7b768).
- CONFIRMED, load-bearing (MS) CancelCast does not compare type/id with the running cast. For type 4 with chara+0xd6e bit 0 clear it stops EventAction +6 and +8 (0x8c3707..0x8c3733). For any other type it skips that stop but still cancels the local cast through 0x8a5760.
- CONFIRMED (MS) CancelCast has 7 direct callers: 0xa7b737, 0xa7b7ca, 0xa7b939, 0x8c1aa8, 0x9a3cff, 0x9ab778, 0x9abafe.
- CONFIRMED (MS) CT 105 sender 0xa4e280 sends cmd 0x69 with all args 0. Three sites: 0x7463ca, 0x747bad (gate 0x8a5a50, input id 0x20b or 3, mask on +0x2a344) and the tail jump 0xb65ed4.
- CONFIRMED (MS) 0xb65e70 gate as described: (global != 0 or EF+0x3c88 != 0 or +0x3c78 != 0 or +0x4208 > 0) and +0x447a == 0, then 0xb71020 true (needs +0x447b set) and 0xb70a10 false. Meaning UNK. Because the attune cast runs inside an event (721 already sent), the first condition may well hold; whether CT 105 then goes out depends on +0x447b: UNVERIFIABLE statically.
- UNVERIFIABLE Whether the client cancels locally on movement, and what input id 0x20b is. No CT 105 line exists in any text log under work/.
- NOT RE-DERIVED The 0xb65ef0 -> 0x16b38c0 -> 0x9a3bd0 chain, the 0x8a00a5 "AM+0x44 == 4 until the end timeline stops" detail, and "all three timelines share slot 1".

EVENT NOTICE (2)
- CONFIRMED (MS) Opcodes 484/271/189/440/982 are vtable slots 375..379 and all map to case 0x17c2faa: ecx = [pkt+0], dl = [pkt+4], r9b = [pkt+5], r8 = pkt+8 -> 0xa6d420. No other opcode maps there. The opcode is not consulted.
- REFUTED "Sapphire variant names were not found in the local copy". They are in work/world-evidence-pack/v2/research_completion/rewards_scripts/sources/Sapphire/src/common/Network/PacketDef/Zone/ServerZoneDef.h:1467-1490 (FFXIVIpcNoticeN {u32 handlerId, u8 noticeId, u8 numOfArgs, 2 pad, u32 args[N]}; NoticeHeader N=1, Notice2/4/8/16/32) and ServerIpcs.h:242-247. The struct matches the measured layout byte for byte.
- INF, better supported The 2/4/8/16/32 mapping. Sapphire has a header variant before both families (EventPlayHeader 0x1C2, NoticeHeader 0x1E8). In TC the slot before each family (332 = opcode 925, 374 = opcode 391) falls to the default case, which fits "header variant unhandled, then 2/4/8/…". Still an analogy.
- NOT RE-DERIVED "no duty-recorder size entry" (taken from work/lane-instance-wire/s1_slot_table.txt).

AETHERNET (6)
- CONFIRMED (MS) PrepareZoning layout (0x820810): +0 u32 LogMessage, +4 u16 territory, +6 u16 VFX, +8 u16, +0xa warp type -> WarpInfo+0xc, +0xb hide, +0xc fade, +0xd flags.
- CONFIRMED (MS) Hide (0x8206a0): 0 = local player untouched; 2 = 0x8c13a0(player, 0.5) and the mount; 1 or >= 3 = vf 0x140(9, 0).
- EXTENDED (MS) 0x8c13a0 clears bit 4 of chara+0x235b and sets a fade rate; its sibling 0x8c13e0 sets the bit. So hide 2 is a 0.5 s fade-out. I found no fade-in on the no-InitZone path.
- CONFIRMED (MS) Flags (0x81dca0): bit 0 skips the territory-name lookup, bit 1 -> +0x50, bit 2 -> +0x51, bit 3 -> +0x48 = 1 and 0xa3a150, bit 4 -> +0xc6. Fade 0xFF = none, else fade x 30 (vf 0x490) or vf 0x4b0 when +8 != 0. Condition 45 is always set (0x81dec5). PrepareZoning does not write the state field.
- CONFIRMED (MS) WARP_TYPE_NORMAL = 1, RENTAL_CHOCOBO = 9, CHOCOBO_TAXI = 10, TOWN_TRANSLATE = 15 (0xb5200a..0xb5204f, immediates paired with strings by me). 0x5d4106 tests warp type 15 or 31. The local Kawari enum also names 15 TownTranslate (REF).
- UNVERIFIABLE That aethernet uses 15; no local source sends it for aethernet.
- CONFIRMED (MS) ActorSetPos (0x8209a0): +0 u16 rot, +2 warp type, +3 flags, +4 u32 -> 0x5d3f00, +8 xyz. Local player with warp type != 0 and != 0x13: state = 5, Condition 45, +4 = 0, +0x54 = 0 (0x820c36..0x820c6f). Types 5 and 8 call 0x87a0e0. Mask 0x9000d0 = types 4, 6, 7, 20, 23 -> 0x879750.
- ADDED (MS) ActorSetPos never writes WarpInfo+0xc, so CT 201's p2 is the PrepareZoning warp type. Type 0x1e is treated like 0x13 at 0x820a8b.
- CONFIRMED (MS) InitZone sets state 5 at 0x82037c.
- CONFIRMED (MS) State 5 release is client-side (0x81e645..0x81f09b): clears Conditions 51 and 45, sends CT 201 {p1 = mask, p2 = WarpInfo+0xc} at 0x81ef5c, calls 0x8211d0 (which sends CT 0x330), state = 0. Floats checked: 3.0 (0x1fdc028), 45.0 (0x1fdc088).
- CORRECTED, gates the analyst left out (MS):
  a. After the 3.0 s / +0x50 gate there is a second one: elapsed >= 20.0 s (0x1fe4e04) or 0x1854a50(…) >= 0x50.
  b. 0xa33220 must return 1: seven actor ids at 0x2944ae8+0x20 must each be 0xE0000000 or resolve in the object table; 0xa332d0 sends CT 0x6c for missing ones.
  c. Before the ready check, if +0x54 == 0 and GameMain is loaded, a position test (0xc867a0) can print LogMessage 0x119, send CT 0xd6 and move to state 4.
- RESOLVED (MS + REF) The global 0x29113bc that must equal 2 is GameMain+0x4094 (GameMain = 0x290d328; 0x5d42f0 reads the same byte). The local ClientStructs GameMain.cs:31 names the field before the territory ids TerritoryLoadState (2 = loaded). It has no rip-relative writer; it is written through the object pointer. Staying 2 without an InitZone is INF. So "client-driven release with no InitZone" is not refuted, but still unmeasured.
- QUALIFIED "Flag 0x8 can block the ready check". The +0x48 test at 0x81e75c is real, but the current zone_change already sends flags 8 (zone_c.py:118: warp 1, hide 1, fade 1, flags 8) and zone changes complete live. For the InitZone path it does not block.

FRONT CODE FACTS THE PATCHES DEPEND ON (read, not edited)
- bridge_front.py:1794 logs CT 200 {5} / CT 205 and does nothing. r_raise (3099) clears player_native_dead and stands the player up at once. r_hp (2531) stands the player up on any hp > 0 while player_native_dead.
- bridge_front.py:1833-1841 answers every CT 105 with ACS 15 {538, 1, act, 1}, where act = p1 = 0.
- bridge_front.py:618 runs the whole FinishZoning chain (ready, status and stats resend, duty commence) on any CT 201.
- p_actor_set_pos (bridge_front.py:235) defaults to warp 0.
- zone_change already contains an OF_AETHERNET_FX probe (VFX 112, hide from OF_AETHERNET_FX_HIDE, warp type unchanged).

## Corrected findings
# lane-wf/attune-raise: corrected static results (2026-12-08; no launch, no input, no network)

Labels: MS = measured statically (exe RVA or sheet row), REF = reference source unverified for this build, INF = inferred, UNK = unknown. My dumps are in D:/Download/remake/work/lane-wf/attune-raise-verify/ (raise_cb.asm, revive_update.asm, revive_rest.asm, agent_close.asm, cat3.asm, castupdate.asm, castfinish.asm, castfinish2.asm, castcancel.asm, amcancel.asm, ameventcast.asm, ac15.asm, ef_ct105.asm, prepzone.asm, setpos.asm, warp_update.asm, ripref_29113bc.txt, sheets_v.txt). Nothing was observed in the running client.

## Corrections to the analyst's text
1. **0x820890 does more than play VFX 112.** It also sets WarpInfo state 3 and Condition 45, and CT 200 {8} is sent only if it returns true. On false the client prints LogMessage 7745 and sends nothing. MS.
2. **"Two callers" means two direct rel32 callers.** Indirect calls are not excluded. MS.
3. **The Sapphire Notice structs are in the local pack** (ServerZoneDef.h:1467-1490, ServerIpcs.h:242-247). The layout matches the measured handler. REF.
4. **0x896f20 returns a spell id.** For type 4 it returns Action 2 任務指令; the completion test is "spell id == 2". MS.
5. **State-5 release has three more gates** than listed (see section 6). MS.
6. **Flag 0x8 does not block the InitZone path.** The front already sends flags 8 on every zone change and those complete live.
7. **Earlier corrections stand:** InitZone also sets state 5 (0x82037c); warp type 4 has no support in this exe; CT 200 carries {5} for accept-raise and {8} for return.

## (1) What stops the touch loop for the local player
- The client ends the cast itself at 0x8c4890..0x8c49f2: clears CastInfo, releases cast VFX slots, clears Condition 0x1e (0x8c4951), calls 0x8c2940. MS.
- 0x8c2940 loads EventAction row +0xa for type 4 and passes it to the play call 0x878be0(chara+0xa20, id) at 0x8c32b4. MS for both ends; that every branch in between is taken is INF.
- EventAction 19: +6 = 169 start, +8 = 170 loop, +0xa = 171 end, cast time 5. MS.
- Category 3 with p1 = 0 returns early for the local player (0xa74bcb). MS.
- No server packet is needed for the end animation. INF until A1 is run.

## (2) EventNotice opcodes
- 484/271/189/440/982 share case 0x17c2faa; the handler reads `count` u32s from +8 and ignores the opcode. MS.
- Layout {u32 handler, u8 notice, u8 count, 2 pad, u32 args[]} equals Sapphire FFXIVIpcNoticeN. REF.
- Capacities 2/4/8/16/32 in slot order: INF. Support: Sapphire has a header variant before both the EventPlay and Notice families, and in TC the slot before each family is unhandled.
- 484 with count <= 2 in a 16-byte payload is safe under either reading.

## (3) Condition 0x1e clear sites
- Site A 0x8a59a9: inside 0x8a5760, reached only from CancelCast 0x8c3670 for the local player, and only when AM+0x24 == 2. MS.
- Site B 0x8c4951: natural completion. MS.
- AC 15 maps to CancelCast(type = p2, id = p3, showInterrupted = p4 == 1); p1 is an optional LogMessage id. MS.
- **CancelCast does not check type/id against the running cast.** Any AC/ACS 15 for the player cancels the event cast; only type 4 with the right id also stops timelines 169/170. MS.

## (4) AC 921 or ACS 522
- Equivalent for category 3. Both reach 0xa73d80 with the same p1, p2, target 0xE0000000 and flag. MS.

## (5) Move or hit during the cast
- CT 105 (all args 0) has three send sites: two input handlers (input id 0x20b or 3) and EventFramework 0xb65e70, called at every local event-cast start. MS.
- Whether 0xb65e70 actually sends at attune start depends on EF+0x447b: UNK.
- No client packet for movement or being hit was found. Whether the client cancels locally on movement: UNK.
- Sapphire interrupts in its position handler (PacketHandlers.cpp:176-177) and on CANCEL_CAST (PacketCommandHandler.cpp:468-472). REF, lines checked.

## (6) Aethernet
- PrepareZoning 474 layout, hide branches and flag bits as the analyst listed. MS.
- Hide 2 is a 0.5 s fade-out (0x8c13a0). No fade-in was found on a path without InitZone. MS / UNK.
- WARP_TYPE_TOWN_TRANSLATE = 15 is registered for Lua; completion code special-cases 15 and 31. MS. That aethernet uses 15: INF.
- ActorSetPos 937 with warp type != 0 and != 0x13 sets state 5 and Condition 45 for the local player. It does not store the warp type; CT 201's p2 comes from PrepareZoning. MS.
- State 5 exits on the client: CT 201 {mask, warp type}, then CT 0x330 from 0x8211d0. MS. Conditions, in order:
  1. GameMain+0x4094 (TerritoryLoadState) == 2, module-ready predicates, player draw object ready.
  2. +0x48 clear, or the EventFramework predicates pass.
  3. elapsed >= 3.0 s, or +0x50 set (flag 0x2).
  4. elapsed >= 20.0 s, or 0x1854a50 >= 0x50.
  5. 0xa33220 == 1 (every listed party actor id resolves in the object table; missing ones trigger CT 0x6c).
  6. Otherwise completion at 45.0 s with a non-zero mask.
- Side branch: a position test at 0x81e5c2 can send CT 0xd6 and move to state 4 instead. UNK when it fires.
- PrepareZoning alone sets Condition 45 and no state. If the following ActorSetPos carries warp 0, nothing clears Condition 45. MS.

## (7) Raise
- The accept/decline dialog opens when the local player has been dead >= 3.0 s and holds status 148; remaining time and raiser come from the status entry. MS.
- Raiser resolves by party list, then object table -> Addon 3787; source 0xE0000000 or unresolved -> Addon 112. MS.
- Accept: CT 200 {5}. Decline or empty result: CT 205 {0}. MS.
- After a decline no dialog is shown while any 148 remains. MS.
- After accept the module waits in state 3 until the character mode is no longer 2. MS.
- Return dialog accept: 0x820890 (VFX 112, WarpInfo state 3, Condition 45), then CT 200 {8}. MS.
- Timeout: dialog closed with no CT in the module path; a late CT 205 from the addon close is possible. UNK.
- Stand-up packets (AC 200 {0,1,0,113} then SetMode 1) and KO packets (HP 0, AC 14, AC 2 {2,0}) are the existing E10/E20 path; not re-derived here.
- 衰弱 43 / 瀕死 44 / 生還 418 are plain status entries. Durations and the 20% HP figure are project choices, not client or sheet values.

## Corrected patches
# Corrected patch proposals (none applied; I edited nothing outside work/lane-wf/attune-raise-verify/)

All are for the front in work/original-client-run/. Each behind its own switch, default off.

## P1. OF_RAISE_PROMPT
Files: bridge_front.py (`r_raise` 3099, `r_hp` 2531, `_e19_trigger` 1794, `_status_entries` 2581).
1. **`r_raise` for the player while `player_native_dead`:** do not clear `player_native_dead` and do not call `_raise_native`. Store `pending_raise = {source, hp, until}`. Put `(148, 0, remaining, raiser actor id)` first in the player's entries (the list is cut at 30) and resend 851.
   - Use a spawned companion's actor id as source for Addon 3787; otherwise the client shows Addon 112.
2. **`r_hp` must also be gated.** Today any hp > 0 while `player_native_dead` stands the player up (2531-2543). While `pending_raise` exists, hold that message instead; otherwise the field revive pre-empts the dialog.
3. **CT 200 with p1 == 5 and a pending raise:** remove 148, run `_raise_native` (AC 200 {0,1,0,113}, SetMode 1 after `RAISE_STAND_S`), then set HP and resend statuses with 43 or 44 plus 418. SetMode 1 is what releases the client's Revive state 3.
4. **CT 205:** drop the pending raise and resend the list without 148 at once. Required: the client shows no dialog while 148 remains.
5. **Expiry:** same as CT 205. Tolerate a late CT 205 with no pending raise.
6. **Re-offer after a decline:** send a list without 148 first and the new 148 in a later packet (at least one client frame apart), or the decline latch suppresses the new dialog.
7. **Rules side:** the player counts as dead until the front reports accept (`raise-answer`), as the analyst proposed.
8. **Values that are project choices (UNK in every local source):** 60 s offer, 20% HP, 100 s for 43/44, ~5 s for 418, and 418 rather than 2648.
9. **AI companions:** unchanged.

Sub-switch OF_RAISE_WARP: keep as an A/B only, labelled REF. Use warp type 8 (what the local Kawari sends, for its return path); warp 5 has no local support. Apply the P3 same-territory rules below (pending-warp flag, non-zero warp byte in ActorSetPos, hide risk).

## P2. OF_ATTUNE_CAST
Files: event_flow.py (`_route_Aetheryte` 1041), event_packets.py, bridge_front.py (CT 105 branch 1833).
- **Sequence:** 766 -> 721 -> category 3 {1, 19} on either AC 921 or ACS 522 -> wait 5.0 s -> ACS 509 -> notice on 484, 16-byte payload {u32 handler, u8 0, u8 count, 2 pad, u32 args[2]}, count 1 arg 1 on the first teleport unlock, else count 0 -> EventFinish 177 -> Conditions 792.
- Drop category 3 {0, 19} and the AC/ACS A/B.
- **CT 105 must be intercepted before the generic reply (blocking).** The existing branch answers every CT 105 with ACS 15 {538, 1, 0, 1}. That reaches the client's CancelCast, which cancels the local cast without checking type or id, and skips the type-4 timeline stop. Add an attune branch ahead of it:
  - CT 105 within ~300 ms of the category 3 send: log and ignore (possible 0xb65e70 emission).
  - Later CT 105: treat as cancel.
- **Cancel reply:** AC or ACS 15 {p1, 4, 19, p4}; skip 509, then 177 and 792. p1 = 0 for silence or a LogMessage id (Sapphire uses 0x219, REF); p4 = 1 to show the interrupted state, 0 not to. Type 4 and id 19 are what stop timelines 169/170.
- **Movement:** on a position update beyond a small threshold during the cast, send the same cancel reply.
- A1 is only meaningful with the CT 105 branch in place.

## P3. OF_AETHERNET_FX
Files: bridge_front.py (`zone_change` 3335, CT 201 handler 618, `p_actor_set_pos` 235), travel_packets.py. An OF_AETHERNET_FX probe (VFX 112, configurable hide) is already in `zone_change`; extend it.
- **Cross-territory:** PrepareZoning {warp 15, hide 2 (A/B 1, 0), fade 1, flags 8, VFX 0 vs 112 A/B}; InitZone and arrival ACS 200 as today. Flags 8 is what the front sends now and completes live. The CT 201 that follows carries p2 = 15; the existing handler ignores p2.
- **Same-territory (sub-switch, weakest support):**
  1. PrepareZoning {same territory, warp 15, **hide 0** (hide 2 only as an A/B: it fades the player out and no fade-in was found), fade 1, flags 0x2}.
  2. After ~0.5-1 s, ActorSetPos {pos, rot, **warp 15**}. The warp byte must not be 0 or 0x13; `p_actor_set_pos` defaults to 0, and with 0 Condition 45 stays set.
  3. **Set a pending-warp flag and consume the next CT 201 before the FinishZoning chain at line 618 (blocking).** Otherwise ready, status and stats resends and duty commence all fire again.
  4. If no CT 201 arrives in ~6 s, fall back to the full `zone_change`.
  - Expect the party-actor gate: with recruited companions whose actor ids the client lists but cannot resolve, the client sends CT 0x6c and waits up to 45 s.

## P4. Corrections to record (docs owner)
- work/lane-attune/findings.md section 2: InitZone also sets state 5; warp type 4 unsupported; 0x820890 belongs to the Revive return path and also sets WarpInfo state 3 and Condition 45.
- work/lane-attune/findings.md section 1: the ACS path is 0x17c2234 -> 0x17c227c -> 0x17c21bc -> 0xa73d80 (resolved); the Notice family matches Sapphire FFXIVIpcNoticeN.
- work/lane-instance-wire/findings.md section D: accept-raise is CT 200 {5}; return is CT 200 {8}.

# Zero-input measurements (pass criteria)
- **R1.** Player dead >= 3 s; send 851 with (148, 0, 60.0, companion actor id). Pass: "要接受<companion>的救助嗎？" with a countdown. Repeat with source 0xE0000000: "接受復活嗎？".
- **R2.** With the dialog open, resend the list without 148. Pass: raise dialog closes and the return dialog reappears. Log whether a CT 205 arrives.
- **R3.** Diagnostic: SetMode {2, 3} while 148 is present. Pass: no dialog.
- **R4 (owner click).** Accept -> CT 200 {5}; decline -> CT 205 {0}. After a decline, confirm no dialog until 148 is removed, then the return dialog. Then stand-up with the chosen HP and icons.
- **R6.** After a decline, send 148 again without removing it first: expect no dialog (latch). Then remove and re-add: expect the dialog.
- **A1.** Category 3 {1, 19}. Pass: touch animation, 5 s bar, end animation and idle at +5 s with no further packet; a queued 0x750 action is then accepted. Log any CT 105 and its time offset.
- **A2.** During the cast send AC 15 {0, 4, 19, 1}. Pass: bar interrupted, loop stops. Compare with ACS 15 {538, 1, 0, 1} (expected: bar ends but the loop animation may continue).
- **A3.** Notice on 484, count 1 arg 1, then count 0. Pass: VFX and LogMessage (plus the UNLOCK_TELEPO image for arg 1). If nothing shows, try 271 with 24 bytes.
- **A4.** During the cast, move the player with no server cancel. Record whether the client cancels locally and whether CT 105 is sent.
- **B1.** Cross-territory, warp 15, hide 2 vs 1 vs 0, screenshot at +0.3 s.
- **B2.** Same-territory, hide 0, flags 0x2. Pass: CT 201 p1 == 0, p2 == 15 within ~2 s, then CT 0x330; player visible; Condition 45 released (a queued action is accepted). Repeat with flags 0 (expect ~3 s) and with hide 2 (check visibility). Run once solo and once with companions spawned. A CT 201 with non-zero p1 near 45 s is the timeout mask; a CT 0xd6 means the state-4 branch fired.

## Remaining unknowns
1. **Raise dialog close.** Whether closing the dialog by removing status 148 fires the callback and so a late CT 205. The addon side was not traced.
2. **Durations and HP.** Raise offer length, 衰弱 / 瀕死 / 生還 durations and the HP after a raise are in no sheet and no local reference source.
3. **418 vs 2648.** Which 生還 row applies where.
4. **In-place raise sequence.** Only Kawari's return-to-entrance path exists locally (warp 8). Nothing local shows what retail sends for an in-place raise, or supports warp type 5.
5. **Return dialog, WarpInfo state 3.** 0x820890 puts the client in state 3 with Condition 45 before CT 200 {8}. The exit from state 3 (0x81f0dc, 0x821410) was not traced. It matters if the server ever answers a return with anything other than a zone change.
6. **Revive module side gates.** Flag +0x2f, the global byte tested at 0xa105b6, and predicate 0x5d3300 at the top of the update.
7. **EventNotice capacities.** The 2/4/8/16/32 mapping is still an analogy; the exe handler is size-agnostic.
8. **0xb65e70.** Whether it sends CT 105 at attune start depends on EF+0x447b; meaning unknown. No CT 105 appears in any text log.
9. **Input id 0x20b**, and whether the client cancels an event cast on movement by itself.
10. **CancelCast callers.** Which ActorControl categories own 0xa7b7ca and 0xa7b939 (0xa7b939 is probably the ACS 700 chunk the front already uses; not confirmed), and what 0x9ab615 / 0x9ab960 are.
11. **End timeline.** The branches between 0x8c2ed2 and the play call at 0x8c32b4 were not all followed.
12. **Hide visuals.** What vf 0x140(9, 0) looks like, and what fades the player back in after hide 2 when no InitZone follows. Fade-in exists as 0x8c13e0 with ActorControl callers, but the owning categories were not resolved.
13. **Aethernet departure VFX** and whether retail uses warp type 15 for aethernet.
14. **Same-territory release.** Whether TerritoryLoadState stays 2, what 0x1854a50 returns with nothing loading, when the state-4 branch (CT 0xd6) fires, and how the party-actor gate behaves with recruited companions.
15. **ActorSetPos fields.** Flag bits at +3, and the +4 u32 (compared with GameMain+0x40b4; a change triggers 0x803080 and 0x1853f50).
16. **ACT 791 for category 3.** Effect of a real cast target.
17. **Not re-derived by me:** the 0xb65ef0 chain, the AM+0x44 == 4 detail, the timeline-slot claim, the recorder-size claim, and the existing AC 200 / KO packet mappings.

Nothing here was run against the client.
