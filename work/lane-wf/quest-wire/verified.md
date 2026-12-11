# quest-wire: verified findings (workflow 2026-12-08; independent re-check applied)

## Verdicts
Labels: MS = I re-derived it from the exe / Lua / code / logs; REF = reference source, read but unverified for TC 7.3; INF = inferred; UNK = unknown. Static only; nothing was launched. Exe sha256 d0a0673b3869f208b786fdc4741174b8ea27e6604d441df82c6b5fcd2d1ead10.

## REFUTED (each one changes a patch or an expected measurement)

1. **"C→S 710 on accept = count 1, [1]" — REFUTED for quest handlers.**
   - MS: the queued return request (type 0xd, built by 0x16b3e80) finishes through its vf2 0x16ac2f0, which tail-jumps handler vf 0x148 with (params = req+0x10, count = req+0x40c).
   - MS: the quest handler vtable is 0x2077a48 and its vf 0x148 is 0xc663d0. When params is non-null it copies the qword at handler+0x5c8 into params[count] and adds 2 to count, then calls the base 0xb3f100.
   - So every quest EventReturn on the normal path carries Lua count + 2 values. Accept is count 3 `[1, f_lo, f_hi]`, which does not fit 710 (2 slots) and goes out on 486.
   - MS (logs): the only status-0 quest returns ever logged are three real clicks on 65719, all op 486 `b7000100 0000 00 03 01000000 00000000 00000000` (play-1796713761-front.log lines 3176, 3259, 3590).
   - The same mechanism explains the "count 2" abort returns (0x35 / 0x4e / one 0x39): Lua count 0 plus 2. The direct abort call at 0xb748b9 passes params = NULL and gives count 0 (`59010100 0400 39 00`).
   - Meaning of the handler+0x5c8 qword: UNK. 0x1982630 can set bit 0, so the tail is not guaranteed zero.

2. **Guild join answer "params[0] == 7" (event_flow GUILD_JOIN_RESULT, guild-join-results.json, scene_flow) — REFUTED.**
   - MS: in clsthm001_00183 OnScene00000 the YesNo is the 8th call (index 7). The scene map's `{"result": 7}` is "result of call #7", the same notation as `ret#4` / `{"result": 92}` in scenes/65881.json. It is not a literal 7.
   - MS: all three real returns were `[1, 0, 0]`, and the front logged "guild dialogue scene 0 returned [1, 0, 0]: declined" each time (lines 3180, 3263, 3594).
   - INF: the owner clicked Yes on those. This is the most likely cause of "choices closed the window" on 雅雅凱.

3. **Scene 3 "No → `[0]`" — REFUTED as stated.** MS: CancelEventScene (0x16c9520 → 0x168b4d0) queues a type-0x10 request whose vf1 0x16ad870 calls 0xb6d8a0(framework, 0x32, 1), i.e. cancels the scene with reason 0x32 before `return 0` can run. What reaches the server is UNK (a status-0x32 return, or nothing).

4. **Kill notice `sendEventNotice(player, questId, 3, 2, count, 3)` — REFUTED (REF misquoted).** ClsThm020.cpp uses notice id 1, 2, 3, one per enemy, with args [count, 3].

5. **"Kill-progress notice: TC opcode UNK" — partly resolved.**
   - MS: opcodes 189 / 271 / 440 / 484 / 982 share dispatch case 0x17c2faa → 0xa6d420 → 0xb68b20 → handler vf 0x150 (quest: 0xc66450).
   - MS layout: +0 handler u32, +4 id u8, +5 count u8, +8 u32 params. With count > 1, 0xc66450 reads p[0], p[1].
   - REF/INF: this is Sapphire's Notice family. Capacity and size per opcode: UNK.

6. **"Add `evfinish <result>`" — partly refuted.** `travel evfinish` already exists (bridge_front.py about line 1567). It only lacks a result argument.

7. **"Abort params were zero in every logged case" — REFUTED.** `0900050003000200e67926896f358ed9` (handler 0x50009, status 0x02, count 0) carries stack garbage after the header. MS: 0xb4f560 does not initialise the buffer when status ≠ 0.

8. **"EXP and gil are not presented" — half refuted.** Gil changes are sent as an 835 currency-slot update (inventory_flow.loot_packets_from, the `changed` list), just without a chat line. Quest 65881 pays 0 gil anyway. EXP is not sent (see CONFIRMED 14).

## CONFIRMED (MS, re-derived)

1. **Marshal 0xb4f560.**
   - Status ≠ 0 skips marshalling. Otherwise number → int (0x17deea0), boolean → 1/0, string → separate pointer and count-1, other → 0.
   - Clears framework+0x3c50 at 0xb4f6e9 only when handler+0x328 == framework+0x3c28 (this handler owns the coroutine).
   - Queues through 0x16b3e80 only if handler+0x78 ≠ 0xffff and bit 4 of handler+0x90 is clear.
   - 0xb4f950 / 0xb4f7d0: resume; anything but yield (1) → marshal; error codes land in handler+0x94.
2. **Status = handler+0x94.** MS at 0x16ac41d; default 0x40 when the handler is null. Wire +6 matches the logs.
3. **Status values re-derived.**
   - 0x35: 0xb4aee6 finds framework+0x3c50 ≠ 0 → 0xb4afdb.
   - 0x3c: 0xb4b016.
   - 0x39: 0xb748aa, target pointer null.
   - 0x51: 0xb74916, vf 0x270 returned false.
4. **QuestOffer 0xc6e2c0.** Global 0x27292a0, `handler+0x505 |= 0x40`, opens the addon via 0xa074b0, then yields. Callback 0xc646b0 (vtable slot at 0x2077960): AtkValue 3 = accept; 30-slot count; LogMessage 0x6a0 = 1696; pushes a boolean and resumes.
5. **QuestReward 0xc6e540 and callback 0xc64810 → 0xc6e640.**
   - Cancel → (false, choice).
   - Optional rewards present but none picked → ClientTrigger 0x335 {questId}, no resume.
   - 0xc6ae00: when 0xc7a7e0 passes and 0xc72ac0 fails → LogMessage 0x64e = 1614 and (false, x). When 0xc7a7e0 fails → (false, x) silently.
   - Success → `handler+0x505 |= 0x80`, (true, dword agent+0x320).
   - 0xa08620 stores AtkValue[1] there and matches it against the five optional-slot ids, so the second value is an id, not an index. "Item id" is INF.
6. **Lua bindings.** Talk 0x16c7180 (in the actor class block with TurnTo 0x16ca1d0 / WaitForTurn / PlayActionTimeline), SystemTalk 0x16c71e0, YesNo 0x16c7270, QuestOffer 0xc6e2c0, QuestReward 0xc6e540, QuestAccepted 0x16c74e0, QuestCompleted 0x16c7510, NpcTrade 0x16c7480.
7. **Lua clsthm020_00345 scenes 0–4** read as described: scene 0 returns the numbers 1 / 0; scene 4 returns r3, r4.
8. **EventFinish 177.**
   - Dispatch 0x17c30cd..0x17c30dd → 0xa6d3c0 → 0xb687b0, with +0 handler, +4 type, +5 result, +8 arg.
   - Entry matched on (handler, type, arg); result stored at entry+0x28.
   - If the entry is the top one, `[entry+0x20] & 0x02` is clear (mask 0x02, not "bit 2") and result is in 0x0a..0x32 → 0xb6d8a0(fw, 0x33, 1) → handler vf 0x1b0(0x33). When that returns true, the normal end 0xb6ba40 is skipped for this packet.
   - Results 0 and 1 go straight to 0xb6ba40.
9. **UpdateQuest handler 0xa8be40.** Wire entry: +0 quest u16, +2 seq, +3 flags, +4 accept ClassJob, +0xa..0xf six vars. Slot rule (empty takes; same id updates; different nonzero id ignored) confirmed. Matches the logged `5901 02 00 07`.
10. **e21-eq3 false advance.** Lines 313–315: 710 `59010100 0300 35 02` was followed by UpdateQuest seq 2.
11. **Code facts.**
    - event_flow.EventFlow.on_scene_return receives `status` and never reads it.
    - Legacy `_on_return` mode 'talk' sends quest-op talk with no check on params.
    - scene_interaction skips fadeOutWithoutFadeIn scenes, so 65881 seq 1 runs on the legacy path.
12. **Auto-advance patches.** All five `orig` byte strings match the exe. Replacement code disassembles as intended. Call targets are 0x17de4b0 (pushboolean, tag 1) and 0x17de5f0 (cvtsi2sd, tag 3). Jumps land on the epilogues 0xc6e33b / 0xc6e5bb. `[rsp+0x28]` is the lua_State (0x5be5f0). Never executed.
13. **LogMessage rows** 1601, 1602, 1614, 1696, 1318, 1312, 1319: text as quoted (TC sheet).
14. **EXP not sent after a quest.** `_apply_quest_msg` has no handling for `reward.exp`, and Program.cs `Diff()` (line 1999) returns when the character is not in a field, so no `level` message is emitted in town.
15. **Real clicks do send Talk 766 with a quest handler.** Seen for 0x100b7, 0x1023c, 0x100a3, 0x112f0 and others. For 0x10159 specifically: never logged.
16. **REF (read, unverified for TC):** Sapphire ClsThm020 flags (HIDE_HOTBAR for scenes 0/1/2/4; FADE_OUT|HIDE_UI|INVIS_ENPC|SET_INVIS_BASE|DISABLE_SKIP for scene 3), seq set before scene 1, and seq 2 only on result[0] == 1.

## UNVERIFIABLE (not re-derived; treat as unconfirmed)

- 419 → 0xa8c220 and 820 → 0xa8ca70; the entry +6/+8 ids and the QuestManager+0x5cf bitmap.
- Statuses 0x4e, 0x4f, 0x40, 0x36, 0x3a, 0x3e (0x4e / 0x39 / 0x40 are only log-correlated).
- "Reason 0x33 sends no EventReturn."
- QuestAccepted / QuestCompleted being purely client-side.
- The 760 sender's 14 callers.
- "No packet can resume QuestOffer": 0xc646b0 is referenced only by the vtable slot, and 0xc6e380 / 0xc6e3c0 have no static reference I could find. This is absence of evidence, not proof.
- What 0xb6ba40 does to a scene that is still running. The 0x35 chain is consistent with the coroutine staying busy, but I did not read the function.
- The reason → result table at 0xb3f304 (only the table's existence was seen).

## Corrected findings
# Quest wire, corrected (TC 7.3 client; static only, nothing launched)

Labels: MS = measured from exe / Lua / code / logs; REF = Sapphire reference, unverified for TC; INF = inferred; UNK = unknown.
Scratch: `D:\Download\remake\work\lane-wf\quest-wire-verify\` (d.py, names.py, ptr.py, chk.py, notes.txt).

## 0. Where it is actually stuck

- **Guild join is misread (MS wire + INF).** The 雅雅凱 guild dialogue (65719) returned `[1, 0, 0]` on all three real clicks, and the front logged "declined" because it waits for 7. The 7 is the call index of YesNo in the scene map, not a value. INF: those clicks were Yes. This is the most likely cause of "choices closed the window".
- **Quest returns carry two extra trailing params (MS).** See section 1. No real accept of 65881 has been logged, so this has not bitten yet, but every expected payload and the injection aid assumed the wrong shape.
- **Status byte ignored (MS).** `on_scene_return` never reads it. In e21-eq3 a 0x35 return produced UpdateQuest seq 2.
- **Injected returns leave the client scene running (MS + INF).** The client has one scene coroutine (framework+0x3c50). An unclicked Talk keeps it, and every later EventPlay returns 0x35. INF: EventFinish result 0 or 1 does not free it.
- **Quest EXP is never shown in town (MS code).** `_apply_quest_msg` ignores `reward.exp`, and `Diff()` returns outside a field.

## 1. EventReturn family (710 / 486 / 702 / 921 / 522 / 791 / 589 / 872)

- **Layout (MS):** +0 handler u32, +4 scene u16, +6 status u8 (= handler+0x94), +7 count u8, +8 u32 params.
- **Quest handlers append two values (MS).** Quest vf 0x148 = 0xc663d0 appends the qword at handler+0x5c8 as two dwords. Count on the wire = Lua count + 2.
  - Meaning of that qword: UNK. Bit 0 can be set (0x1982630), so strip by position, never by value.
  - Expected status-0 shapes: plain talk scene = count 2 on 710; accept, or scene 3 Yes = count 3 `[1, f, f]` on 486; reward = count 4 `[1, optionalId, f, f]` on 486.
  - Non-quest handlers (DefaultTalk, shops, aetheryte) are not affected. Their plain returns are count 0 in the logs.
- **Abort returns (MS).** Status ≠ 0 means params are not marshalled and the buffer may be garbage. Quest aborts show count 2 (queued path) or 0 (direct call at 0xb748b9). Branch on status before reading count or params.

## 2. Accept sequence (quest 65881, handler 0x10159)

1. C→S Talk 766 {target, handler}. MS that real clicks send quest handlers for other quests; never logged for 0x10159.
2. S→C EventStart 721 + EventPlay scene 0. Flags 0 is screen-verified; REF uses 0x2000.
3. Client runs Talk, then QuestOffer 0xc6e2c0 (JournalAccept, no packet), then `return 1` or `return 0`.
4. C→S on accept: **op 486**, status 0, count 3, `[1, f, f]`. Decline: `[0, f, f]`.
5. Server (REF order): accept in rules → 718 (+820) → EventPlay scene 1; on decline, scene 2.
6. Scene 1: three Talks, then QuestAccepted (LogMessage 1601; client-side behaviour not re-derived). Return on 710: count 2, `[f, f]`.
7. S→C EventFinish result 1.

## 3. Scene 3 (seq 1)

- Yes → FadeOut → `return 1` → wire `[1, f, f]` on 486.
- No → CancelEventScene cancels with reason 0x32 (MS). What reaches the server is UNK. It must not advance the quest.
- REF: seq 2 only when result[0] == 1.
- Kill notice (REF): notice ids 1, 2, 3 per enemy, args [count, 3]. Candidate TC opcodes 189 / 271 / 440 / 484 / 982 (MS shape: +0 handler, +4 id u8, +5 count u8, +8 params). Sizes UNK.

## 4. Scene 4 (completion)

- QuestReward returns (true, id) on success or (false, choice) on cancel or failed client check. LogMessage 1614 appears only when 0xc72ac0 fails.
- With optional rewards and nothing picked, the client sends ClientTrigger 0x335 {questId} and does not resume (answer UNK).
- Wire: `[1, optionalId or 0, f, f]`, count 4, on 486. "Item id" is INF: 0xa08620 matches the value against the five optional-slot ids.
- Server order as logged in e21-eq4: 718 clear, 419, 835s, 488s (rows 750 / 751), 820, 177. No EXP packet.
- 65881 rewards: gil 0, ExpFactor 400, items 4728 ×5 and 2219 ×1.

## 5. EventFinish 177

- Layout (MS): +0 handler, +4 type, +5 result, +8 arg.
- Result in 0x0a..0x32 on the top stack entry with `[entry+0x20] & 0x02` clear cancels the running scene with reason 0x33 and defers the normal end.
- Results 0 and 1 take the normal end at once.
- Whether a return follows a 0x33 cancel: UNK.

## 6. Hand-over (NpcTrade 0x16c7480)

Return carrier and item removal: UNK, not analysed further.

## 7. Zero-click exercise

- **Server half exists.** `questop accept` (OF_QUEST_TEST_AID=1) and `travel evreturn`. The latter must be fixed to send the real shape (patch 3).
- **Client half.** The five memory patches in `D:\Download\remake\work\lane-wf\quest-wire\out\autoadvance_patches.json` are statically valid: original bytes match, targets and epilogues are right. They have never been executed.
  - They skip `handler+0x505 |= 0x40` / `|= 0x80` and the pending-offer globals; the effect is UNK.
  - The Talk patch affects every dialogue. Use it only in a disposable test launch.
- **No packet-only way** to resume QuestOffer was found (not provable statically).

## Corrected patches
For the agent that owns `src/` and `work/original-client-run/`. I edited none of those files. Ordered by how directly each blocks player-clicked quests.

## P1. Guild join answer (new; likely fixes the 雅雅凱 complaint)

- **Files:** `D:\Download\remake\work\original-client-run\event_flow.py` (`_on_return` mode 'guild-join', `GUILD_JOIN_RESULT`, `guild_join_result`); `D:\Download\remake\work\original-client-run\scene_flow.py` (`SceneRun.on_return`, GUILD_JOIN_STEP branch).
- **Change:** join when `params[0] == 1` after the P2 strip. Stop reading `"result": N` from guild-join-results.json as a literal; N is a call index.
- **Evidence:** MS wire (three real `[1, 0, 0]` returns logged as declined). INF that those clicks were Yes.
- **Settle it:** one owner "No" click should give `[0, 0, 0]`.
- **Possible gap:** the scene also returns the YesNo result on its not-qualified branch. `RunService.GuildJoin` applies `rules.AcceptBlock`; whether that equals the client's IsQuestAcceptQualified is UNK.

## P2. Status first, then strip the quest tail

- **File / function:** `event_flow.py` `EventFlow.on_scene_return`, at the top, before the `waiting == 'rules'` check. `SceneRun.on_return` has no status argument, so do it here.
- **Status ≠ 0:** log the code (0x35 busy, 0x39 no target, 0x40 unknown handler, 0x4e range, 0x51 start refused, 0x32 / 0x33 cancelled), send no rules op, play no next scene, `_finish(s, step, result=0)`.
- **Status 0 and `s.kind == 'Quest'`:** `params = params[:-2]` when `len(params) >= 2`. Strip by position; the tail can be non-zero. Do not strip for other handler kinds.
- Fixes the false advance in e21-eq3 and makes real returns parse.

## P3. Injection aid and fixtures (same change as P2)

- **File:** `D:\Download\remake\work\original-client-run\bridge_front.py`, `travel evreturn` (about lines 1554–1566).
- **Change:** for quest handlers append two zero dwords and choose the opcode by count (≤ 2 → 710 / 16 B, 3–4 → 486 / 24 B). Today `bytes(16 - len(payload))` goes negative at 3 params.
- Without this, P2 turns every injected `[1]` into `[]`. Update test_event_flow.py and test_e*.py fixtures that inject quest returns.

## P4. Only advance on Yes

- **File / function:** `event_flow.py` `_on_return`, mode 'talk'; and the completing-talk rule at the end of `SceneRun.on_return`.
- **Change (after P2):** if the stripped params are non-empty, require `params[0] == 1` before quest-op talk. Empty params (a plain talk scene) advance as now.
- **Risk:** a scene that returns some other single value would be blocked. Prefer the scene map's `returns` when scenes/<id>.json exists.
- **Related:** the legacy accept branch `not any(offer) and cur.get('accepted')` requires `params[0] == 1`; for quests without an offer scene the real return is empty after the strip, so they would never be accepted (INF risk).

## P5. Reward choice

- **File:** `scene_flow.py` role 'reward'; `event_flow.py` mode 'report'.
- **Change:** complete only when `params[0] == 1`. Pass `params[1]` as the choice (an id; 0 = none). `RunService.QuestComplete` already accepts an index or an item id.
- Normalising HQ with `id % 1_000_000` is INF; leave it out until it is seen on the wire.

## P6. Show quest EXP

- **Files:** `D:\Download\remake\src\Reimagined.OriginalFront\Program.cs` quest-op case (line 615); or `event_flow.py` `_apply_quest_msg`.
- **Change:** after an accepted quest-op complete, emit the same `level` message that `PlayerDownAndProgress` (lines 2476–2483) builds, and update shownLevel / shownExp. Do it outside `Diff()`, which returns when the character is not in a field.
- Gil already goes out as an 835 slot update; only a chat line is missing.

## P7. Cancel a still-running scene (INF; gate on M1)

- **Files:** `event_flow.py` `_finish` callers (release_all, expire, talk on an already-open handler, unexpected scene); `scene_flow.py` FINISH_ABORT.
- **Change:** when the client scene may still be running, send EventFinish with a result in 0x0a..0x32 (for example 0x1a). Keep 1 for clean ends.
- Client preconditions: top stack entry, `[entry+0x20] & 0x02` clear.
- Extend the existing `travel evfinish` with an optional result argument to measure this.

## P8. Scene flags (REF, low priority)

- Scenes 0/1/2/4: 0x2000. Scene 3: 0x2 | 0x4 | 0x800 | 0x80000 | 0xF8400FFF.
- Currently 0; scene 0 with 0 is screen-verified.

## P9. Test-only auto-advance

- Opt-in flag in the in-memory launcher, disposable state only, never the default play path.
- Use the bytes in `D:\Download\remake\work\lane-wf\quest-wire\out\autoadvance_patches.json`. They were verified against the exe; check `orig` before writing.

## Not a patch yet

- **Kill-progress notice:** family 189 / 271 / 440 / 484 / 982; sizes unknown.
- **Hand-over.**
- **ClientTrigger 0x335.**

## Measurements for the owning agent (I ran none)

- **M1, EventFinish cancel.** `evtalk 1002279 65881`, wait for scene 0, `evfinish 0x1a`, then `evscene 65881 2`. Expect no 0x35. Control: result 1 gives 0x35.
- **M2, accept.** With P9 patches or a real click: expect op 486 `59010100 0000 00 03 01000000 ........ ........`, then 718 / 820 and EventPlay scene 1, then 710 scene 1 count 2, and LogMessage 1601 on screen.
- **M3, completion.** Expect op 486 scene 4 count 4 `[1, 0, f, f]`, then 718 clear / 419 / 835 / 488, LogMessage 1602, and after P6 an EXP line.
- **M4, scene 3 No.** One real "No" click: record what arrives (status 0x32, or nothing).
- **M5, status regression.** Stand 80 m away and `evtalk`. Expect status 0x4e and no quest-op.
- **M6, guild join.** Owner clicks No once, then Yes once on 雅雅凱: expect `[0, 0, 0]`, then `[1, 0, 0]` and the join.

## Remaining unknowns
- **Real click on 雅雅凱 for 65881:** whether the client sends Talk 766 with handler 0x10159. Quest handlers are sent for other quests; this one was never logged.
- **handler+0x5c8 qword** (the two trailing return params): meaning unknown. Zero in the three logged cases.
- **Guild join:** whether the three logged `[1, 0, 0]` returns were Yes clicks. One No click settles it.
- **Guild join qualification:** whether `rules.AcceptBlock` matches the client's IsQuestAcceptQualified.
- **Scene 3 "No":** what the server receives after CancelEventScene (reason 0x32).
- **Reason 0x33:** whether any return follows an EventFinish-triggered cancel.
- **EventFinish cancel:** what sets `[entry+0x20] & 0x02`, and whether the UI is fully restored afterwards.
- **0xb6ba40:** what the normal end does to a scene that is still running.
- **Notice family 189 / 271 / 440 / 484 / 982:** capacity and packet size per opcode; what quest vf 0x150 (0xc66450) displays.
- **Slots 345–352 (112 / 276 / 439 / 517 / 529 / 551 / 593 / 779 → 0xa6d1c0):** name and use.
- **ClientTrigger 0x335 {questId}:** what the server should answer.
- **Hand-over:** NpcTrade (0x16c7480) return carrier and which packet removes the item.
- **Reward return:** whether the second value carries +1,000,000 for HQ.
- **Auto-advance patches:** never executed. Effect of skipping the handler+0x505 flags and the pending-offer globals is unknown.
- **Quests without an offer scene:** whether the legacy accept branch ever sees `params[0] == 1`.
- **Not re-derived by me:** 419 / 820 handlers, the 718 +6/+8 bitmap, statuses 0x4e / 0x4f / 0x40 / 0x36 / 0x3a / 0x3e, the 760 callers, QuestAccepted / QuestCompleted internals, the 0xb3f304 table values.
- **JournalAccept / JournalResult with a real mouse:** a full click-through accept and complete has not been observed in any log.
