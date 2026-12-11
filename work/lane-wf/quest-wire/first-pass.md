# quest-wire: first pass (unverified)

# Quest wire: what the TC 7.3 client sends and expects (static analysis; nothing launched)

Labels: MS = measured from the client exe, client Lua or existing run logs; REF = Sapphire reference in `D:\Download\remake\work\world-evidence-pack`; INF = inference; UNK = not determined. RVAs are relative to the image base of the TC 7.3 exe. Helper scripts and dumps are in `D:\Download\remake\work\lane-wf\quest-wire\` (`out\*.asm`, `out\st94.txt`, `out\b3f100_reason_to_result.txt`, `out\autoadvance_patches.json`).

## 0. Where it is actually stuck

- **Real clicks (MS, logs):** the failures recorded with a real target are status 0x39 (e16-q1, target object null) and 0x4e (e20-q1, player about 80 m from the NPC). Both are target/range conditions, not quest-logic errors.
- **Injected returns (MS + INF):** the chain of 0x35 results in e21-eq3 is an artefact of the test aid. The client has one global scene coroutine; an unclicked Talk in scene 0 keeps it, and every later EventPlay is refused with 0x35. The front's EventFinish result 0 or 1 does not cancel a running scene.
- **Front ignores the status byte (MS):** in e21-eq3 (lines 313-315) scene 3 came back with status 0x35 and the front still sent quest-op talk, producing UpdateQuest seq 2. That is a false quest advance.
- **First real-click unknown (UNK):** whether a real click on 雅雅凱 makes the client send Talk 766 with handler 0x10159. The client chooses that itself from its quest state (503/718/PlayerSetup); not resolved statically.
- **No server-only accept (MS):** QuestOffer is resumed only by the JournalAccept addon callback. No packet makes it return true.

## 1. Packet layouts

- **EventReturn family 710/486/702/921/522/791/589/872 (MS):** +0 handler u32, +4 scene u16, +6 status u8, +7 count u8, +8 u32 params. Status is `handler+0x94`, the abort reason.
- **EventFinish 177 (MS, dispatch 0x17c30ba):** +0 handler u32, +4 type u8, +5 result u8, +8 arg u32.
- **UpdateQuest 718 (MS, handler 0xa8be40):** writes QuestManager 0x295a0e0 + slot*0x18 + 0x18: u16 quest, +0x1a seq, +0x1b flags, +0x1c..0x21 six vars, +0x22 accept ClassJob.
  - Empty slot takes the id; same id updates; 0 clears; a different nonzero id on an occupied slot is ignored.
  - It then calls the event refresh 0xb69140 and sets UI dirty flags.
  - Entry +6/+8 u16 ids set or clear MSB-first bits in QuestManager+0x5cf (64-byte bitmap, same area as the 503 tail). Meaning UNK; zeros are screen-verified (E13).
- **419 → 0xa8c220 (completed), 820 → 0xa8ca70 (tracker, 10 entries) (MS).**
- **Slots 345-352, opcodes 276/439/551/529/112/517/593/779 (MS):** layout +0 handler u32, +4 scene u16, +6 count u8, +8 params; handler 0xa6d1c0 → 0xb67e50. It looks up the handler and, only if `handler+0x78 == scene`, calls handler vf 0x128(scene, params, count). So it is a server message to the scene that is currently running. Name is INF (Sapphire's UpdateEventScene family fits the shape). Whether this is the kill-progress notice is UNK.

## 2. Accept sequence (quest 65881, handler 0x10159)

Client Lua: `D:\Download\nj4h96\scripts_readable\game_script\quest\003\clsthm020_00345.txt`.

1. **C→S Talk 766**, target NPC, handler 0x10159 (MS for layout; UNK whether a real click emits it).
2. **S→C EventStart 721, EventPlay scene 0.** REF: Sapphire uses flags 0x2000 (HIDE_HOTBAR); flags 0 is screen-verified here.
3. **Client runs OnScene00000 (MS):** Talk, then `QuestOffer`, then `return 1` or `return 0`.
4. **QuestOffer 0xc6e2c0 (MS):**
   - Requires global 0x27292a0 == 0, otherwise the error string "QuestOfferは連続で呼べません。".
   - Sets `handler+0x505 |= 0x40`, opens JournalAccept (addon 0xbc) via 0xa074b0, then yields. No packet.
   - Callback 0xc646b0 / 0xc6e3c0: AtkValue[0]==3 means accept. It counts the 30 quest slots; if full, LogMessage 1696 and false. It pushes a boolean and resumes.
5. **C→S 710 on accept (MS, marshal 0xb4f560):** `{handler, scene 0, status 0, count 1, [1]}`. Decline is `[0]`.
   - Marshal rule: number → int, boolean → 1/0, string → separate pointer, other → 0.
   - It clears EventFramework+0x3c50 (scene owner) before queuing the return.
6. **Server (REF order):** set seq 1 → UpdateQuest 718 (+ tracker 820) → EventPlay scene 1 on accept, scene 2 on decline.
7. **Scene 1 (MS):** Talk x3, then `QuestAccepted` 0x16c74e0 → 0x168a1b0: jingle plus LogMessage 1601 「接受了任務「」！」. It is client-side only and needs no server quest state. C→S 710 scene 1, status 0, count 0.
8. **S→C EventFinish result 1** (REF; MS that 1 is the clean-end value in the client's own table).

## 3. Progress scene 3

- **Lua (MS):** cutscene, then `YesNo`; line 138 tests `r8 == true`. Yes → FadeOut → `return 1`; No → CancelEventScene / `return 0`.
- **REF:** Sapphire plays it with FADE_OUT 0x2 | INVIS_ENPC 0x4 | HIDE_UI 0x800 | DISABLE_SKIP 0x80000 | SET_INVIS_BASE 0xF8400FFF, and sets seq 2 only when result[0]==1.
- **Kill progress (REF):** `sendEventNotice(player, questId, 3, 2, count, 3)`. The TC opcode for that packet is UNK.

## 4. Completion scene 4

1. **Lua (MS):** Talk…, SystemTalk, `r3, r4 = QuestReward`; if r3 then `QuestCompleted`; `return r3, r4`.
2. **QuestReward 0xc6e540 (MS):** global 0x27292d0, `handler+0x505 &= ~0x40`, opens JournalResult (addon 0xbd). Callback 0xc64810 → 0xc6e640(handler, result, choice):
   - Result ≠ 0 (cancel): resumes with (false, choice).
   - Result 0 with optional rewards present but none selected (`agentdata+0x278 == 0` or `+0x27c == -1`): sends ClientTrigger 0x335 (821) {questId} and does not resume. Purpose UNK.
   - Gil/cap overflow checks may show a YesNo (texts 0x1201/0x240/0x241).
   - Then 0xc7ca10 collects reward item ids (HQ ≥ 1,000,001 normalised) and async-loads Item rows; the callback is handler vf 0x178 = 0xc6ae00.
   - 0xc6ae00 runs the client's own condition checks (0xc7a7e0, 0xc72ac0 against `handler+0x70`). On failure: LogMessage 1614 「無法完成任務，沒有滿足任務條件。」 and (false, x). On success: `handler+0x505 |= 0x80`, resume (true, dword `agentdata+0x278`).
3. **C→S 710 (MS):** scene 4, status 0, count 2, `[1, selected optional ITEM ID]`. The second value is an item id (0 if none), not an index. It may carry +1,000,000 for HQ (INF from the normalisation code).
4. **QuestCompleted 0x16c7510 → 0x168a260 (MS):** LogMessage 1602 「完成了任務「」！」, client-side only.
5. **Server after `[1, x]` (MS from e21-eq4 log, REF order):** 718 clear, 419 completed bit, item packets (835 x2, 488 x2), 820, 177; then 398/503/820. That run logged `UpdateClassInfo resent ... exp 0` and no level/EXP line, so EXP and gil are not presented.

## 5. Status byte and abort returns

- **Meaning of status values (MS):**
  - 0x40: PlayScene 0xb747b0 could not find the handler (0xb726b0).
  - 0x39: target GameObject is null; LogMessage 1318 「劇情被中斷。」.
  - 0x51: handler vf 0x270 returned false.
  - 0x35: scene start 0xb4ae40 / 0xb55040 found EventFramework+0x3c50 ≠ 0, i.e. the scene coroutine is busy (any handler).
  - 0x4e: periodic check 0xb71310 → 0xb70a10 failed (target missing from the object table or out of range).
  - 0x4f: 0xb74050 failed.
  - 0x36 → LogMessage 1312; 0x3a/0x3e → 1319 「無法開始過場劇情。」.
  - 0x33 → no EventReturn is sent.
  - Lua error codes also land in `handler+0x94`.
- **Abort payloads (MS, logs):** `5901010000004e02 00000000 00000000` and `5901010002003902 00000000 00000000`. Abort returns can carry count 2 with zero params; `39 00` was also seen. The "count 0" rule holds only for the 0xb4f560 path. A reader must branch on status before using count or params.
- **Only clears of +0x3c50 (MS):** 0xb4f6ea (scene return), 0xb61410, 0xb6d139.

## 6. EventFinish result semantics

- **Handler 0xb687b0 (MS):** matches the event stack entry by (handler, type, arg) and stores the result at entry+0x28.
  - If the entry is the top one, entry+0x20 bit2 is clear and result is in 0x0a..0x32, it calls 0xb6d8a0(framework, 0x33, 1). That cancels the running scene through handler vf 0x1b0; for quests, vf 0x4d0 = 0xc66c50 closes JournalAccept/JournalResult.
  - Otherwise it takes the normal end 0xb6ba40.
- **Client's own reason → result table (MS, 0xb3f304/0xb3f350):** 0 → 1, 0x4e → 0x1a, 0x43 → 0x0b, 0x41..0x50 → 0x21..0x2e, 0x32 → 0x3f, 0x38 → 0x3e, default 0x3c.
- **INF:** sending result 0x1a would tear down a stuck scene without an EventReturn. Not executed. What sets entry+0x20 bit2 is UNK.

## 7. Hand-over (NpcTrade)

- **MS:** the 760 sender 0xa6f960 has 14 callers, all inside InventoryManager (0x83ac1c-0x844959), reached from 0xb138e0 / 0xb147f0 / 0x828450.
- **UNK:** whether the NpcTrade scene call reaches it, what the scene returns, and which packet removes the item.

## 8. Zero-click exercise of the accept path

- **Server side only (MS):** the existing `evtalk` / `evscene` / `evreturn` aids in `D:\Download\remake\work\original-client-run\bridge_front.py` drive the server flow, but leave the client's Talk waiting; that produced the 0x35 chain.
- **Client side (INF, unexecuted):** in-memory patches for a disposable launch, listed in `D:\Download\remake\work\lane-wf\quest-wire\out\autoadvance_patches.json`:
  - Talk 0x16c7180 and SystemTalk 0x16c71e0: `40 53 48` → `31 c0 c3` (return 0 values at once).
  - QuestOffer 0xc6e2d3 (22 B): `ba01000000488d4c2420e86ed794ff488b4c24284c8b` → `488b4c2428ba01000000e8ce01b700b801000000eb52` (push true, return 1).
  - QuestReward 0xc6e553 (34 B): `ba01000000488d4c2420e8eed494ff488b4c24284c8bc0ba01000000e8bc25b70048` → `488b4c2428ba01000000e84effb600488b4c242831d2e88200b700b802000000eb46` (returns (true, 0); only valid for quests without optional rewards).
  - YesNo 0x16c7270 (24 B): `40534883ec20488bd9e8729c49ff488bd3488b88e8010000` → `4883ec28ba01000000e832721100b8010000004883c428c3` (push true).
- **Checks done on the patch assumptions (MS):**
  - `[rsp+0x28]` is the lua_State, written by 0x5be5f0 (`mov [rcx+8], rdx`) at 0xc6e2ce / 0xc6e54e, before both patch sites.
  - 0x17de5f0 takes an integer in rdx (`cvtsi2sd xmm0, rdx`).
  - 0x17de4b0 is pushboolean, and the Lua tests `== true`.
- Jump targets are checked arithmetically only. These patches skip QuestOffer's side effects (`handler+0x505 |= 0x40`, global 0x27292a0); the effect of skipping them is UNK.

## Patches
Proposals for the agent that owns `src/` and `work/original-client-run/`; I edited none of those files. Ordered by how directly they block player-clicked quests.

## Patch proposals

1. **Honour the status byte.** `D:\Download\remake\work\original-client-run\event_flow.py` `EventFlow.on_scene_return` and legacy `_on_return`; `D:\Download\remake\work\original-client-run\scene_flow.py` `SceneRun.on_return`.
   - Branch on payload +6 before reading count or params. Abort returns arrive with count 2 and zero params (MS).
   - On nonzero status: end the session, send no rules op, play no follow-up scene, and log the reason (0x35 busy, 0x39 target missing, 0x40 unknown handler, 0x4e target/range, 0x4f, 0x51 start failed).
   - Fixes the false advance in e21-eq3, where a 0x35 return still produced UpdateQuest seq 2.

2. **Only advance on a Yes.** `scene_flow.py` `SceneRun.on_return` role `talk`, and `event_flow.py` `_on_return` mode `talk` (65881 seq 1 scene 3 takes the legacy path because of the fadeOutWithoutFadeIn gate).
   - When the scene's declared returns include both `[1]` and `[0]` (YesNo scenes), require `params[0] == 1` before sending quest-op talk.
   - Same rule for scene 0: `[0]` plays scene 2 and changes no quest state.

3. **Reward choice is an item id.** `scene_flow.py` `SceneRun` role `reward`, or `D:\Download\remake\src\Reimagined.OriginalFront\QuestHost.cs` before calling complete.
   - Treat `params[1]` as an item id; normalise HQ with `id % 1_000_000` when `id > 1_000_000`; 0 means no optional choice.
   - `D:\Download\remake\src\Reimagined.Runs\RunService.Quests.cs` `QuestComplete` already accepts an item id.
   - Only complete when `params[0] == 1`. `[0, x]` means the player cancelled, or the client's own condition check failed (LogMessage 1614).

4. **Show quest EXP and gil.** `D:\Download\remake\src\Reimagined.OriginalFront\Program.cs` quest-op dispatch (about line 615) and `event_flow.py` `_apply_quest_msg`.
   - After an accepted quest-op complete, emit the same `level` message that `PlayerDownAndProgress` (about lines 2437-2482) emits for combat.
   - Have the front send its existing EXP-gain packets and a gil update; `_apply_quest_msg` currently ignores `reward.exp` and `reward.gil`.
   - Evidence: e21-eq4 logged `UpdateClassInfo resent ... exp 0` and no level line.

5. **Cancel a still-running scene (INF; gate on M1 below).** `event_flow.py` `_finish` / FINISH constants; `scene_flow.py` FINISH_ABORT.
   - When the client scene may still be running (release_all, expire, a Talk on an already-open handler, an unexpected scene, a 0x35 return), send EventFinish with a result in 0x0a..0x32, for example 0x1a. Keep 1 for clean ends.
   - Preconditions in the client: the entry is top of the event stack and its +0x20 bit2 is clear. What sets bit2 is unknown.

6. **Scene flags (REF, low priority).** Scene tables under `D:\Download\remake\data\original-client\quests\scenes\` / the EventPlay builder in `D:\Download\remake\work\original-client-run\event_packets.py`.
   - Scenes 0/1/2/4: 0x2000.
   - Scene 3: 0x2 | 0x4 | 0x800 | 0x80000 | 0xF8400FFF.
   - Currently 0; scene 0 with 0 is already screen-verified.

7. **Test aids.** `D:\Download\remake\work\original-client-run\bridge_front.py`.
   - Add `evfinish <result>` to the travel aids.
   - Add opt-in auto-advance memory patches to the in-memory launcher behind a flag such as `OF_TEST_AUTOADVANCE=1`, disposable state only, never the default play path. Use the bytes in `D:\Download\remake\work\lane-wf\quest-wire\out\autoadvance_patches.json` and verify the original bytes before writing.

8. **Not proposed as code.** Kill-progress notice (opcode unknown) and hand-over item removal (path unknown).

## Zero-input live measurements (for the owning agent; I ran none)

- **M1, EventFinish cancel.** `evtalk 1002279 65881`, wait for scene 0 Talk, send EventFinish result 0x1a, then `evscene 65881 2`.
  - Expect: no 710 with status 0x35.
  - Control: the same with result 1 should give 0x35.
  - Decides patch 5.
- **M2, accept path with patches.** Auto-advance patches on, setpos next to 雅雅凱 (x -196, z 62.5), `evtalk`.
  - Expect client 710 `59010100 0000 00 01 01000000`, then server 718/820 and scene 1, client 710 scene 1 count 0, and LogMessage 1601 in a screenshot.
- **M3, completion.** Seq 255, scene 4, with patches.
  - Expect 710 `[1, 0]`, then 718 clear / 419 / loot packets, LogMessage 1602 on screen, and (after patch 4) an EXP line.
- **M4, scene 3.** With the YesNo patch.
  - Expect 710 `[1]`; screenshot after EventFinish to see whether the screen fades back in.
- **M5, status handling regression.** Leave the character 80 m away and `evtalk`.
  - Expect 710 status 0x4e, and after patch 1 no quest-op and no UpdateQuest in the log.

## Unknowns
- **Real click → Talk 766:** whether clicking 雅雅凱 makes the client send 766 with handler 0x10159. The client picks the handler from its own quest state; only a real click, or a trace of the target-interaction path, settles it.
- **Auto-advance patches:** never executed. Jump targets are checked arithmetically only. Skipping QuestOffer's `handler+0x505 |= 0x40` and the pending-offer global may change later behaviour.
- **EventFinish 0x0a..0x32:** the cancel branch is measured, the end state is inferred. Not known: what sets entry+0x20 bit2, whether the UI is fully restored, and whether the client still sends a return (the 0x33 path suggests not).
- **Abort returns with count 2:** which code path builds them (not 0xb4f560) was not traced; the two params were zero in every logged case.
- **ClientTrigger 0x335 (821) {questId}:** sent when optional rewards exist but none is selected; what the server should answer is unknown.
- **UpdateQuest +6/+8 ids and the QuestManager+0x5cf bitmap (503 tail):** meaning unknown; zeros work.
- **Slots 345-352 (276/439/551/529/112/517/593/779):** layout and dispatch measured; name and use unknown, including whether quests use them.
- **Kill-progress notice:** Sapphire's EventNotice has no identified TC opcode; todo-counter display for kill quests is unresolved.
- **Hand-over:** whether NpcTrade reaches the 760 sender 0xa6f960, what the scene returns, and which packet (760/836) removes the item.
- **Scene 3:** whether the screen fades back in after FadeOut + EventFinish with flags 0.
- **Scene 4:** whether HowTo / ScreenImage calls wait for input.
- **0xc7a7e0:** content of this client-side completion check not read; 0xc72ac0 checks the event target at handler+0x70.
- **HQ offset in the reward return:** inferred from the normalisation code, not observed on the wire.
- **JournalAccept / JournalResult with a real mouse:** opening is screen-verified only for the accept window in earlier evidence; a full click-through accept and complete has not been observed in any log I read.
