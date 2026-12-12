SYNTHESIS: no Talk in 182, the stuck event mode, and the black screen after a refused zone line (read-only; no edits, builds, runs or git writes)

Paths are relative to D:/Download/remake unless absolute. "log1" = work/original-client-run/logs/play-1797085638-front.log. "log2" = work/original-client-run/logs/play-1797087540-front.log. Times in log1 are seconds after the 182 InitZone (abs 1797056936.7).

## 0. What I checked myself, and corrections to the three reports

**Confirmed (MEASURED):**
- log1:265-272. The client sent 506 `0300130000000000`. 2 ms later we sent EventStart, EventFinish and Conditions(792, byte0 0), plus the note "unhandled-event ... started and finished at once". No EventPlay was sent.
- The arg values:
  - The EventFinish arg (0) is MEASURED from the hex at log1:268.
  - The EventStart arg (0) is INFERRED from code (`event_flow.py:578-579`: `arg = d.get('arg', 0)`), because the hex at log1:267 is cut off before byte +0x10.
  - `event_packets.py:184-185` decodes 506 into the handler only.
- Route: `EventFlow.on_client` (`event_flow.py:1215-1220`) sends every non-Talk client start to `unhandled_start_step`. The no-flow safety net is at `bridge_front.py:950-961`.
- Correct line numbers:
  - The test aid `evopen` hard-codes `arg=0` at `bridge_front.py:1689`.
  - The duty director's 506 answer is at `bridge_front.py:2950-2955`. It sends EventStart type 15 (arg 0) and EventPlay scene 1, and finishes only on the client's return (lines 2959-2965).
  - So the duty case is not "start and finish at once". Investigator 1's "same cause as the duty exit circle" is weak (see 1A-4).
- **Jumps:** UpdatePosition airborne flags (0x1000, 0x10001000, 0x10011000, 0x10041000) appear in log1 only at 314.6-316.6 s (L2325-2394) and 410.9-411.9 s (L3001-3044). After that there are none for about 790 s. Log2 has 5 jump runs.
  - This means jumping still worked about 410 s after the 506 pair. The pair did not cause the space-bar symptom.
- **Event pairing:** every EventStart in log1 has a matching EventFinish. The sends are at 1.21, 337.67, 458.81 (evopen), 527.89, 788.19 and 917.27 s, and the finishes at 1.21, 393.91, 458.99, 671.41, 872.87 and 944.92 s.
- **Scene 4 cutscene:** at log1:3534-3536, scene 4 of 66130 played cutscene 188 "with flags 0x0". The client sent CT 0x133 {0xbc} at 528.1 s and CT 0x33f {0xbc} at 531.8 s. The front's "SCENE hold off" came only at 663.2 s (log1:3734).
  - Nothing in docs/*.md says what CT 0x133/0x33f mean (OPEN). The investigator's claim that "the cutscene ended after 3.7 s" is unverified.
- **No counter-example in old logs:** I checked all 44 logs that contain a client 506 (the opening session, plus e19d/e24/e25 duty sessions). None has a Talk 766 in the same zone segment after the 506. Log1 and its lobby-b twin have exactly one 766 each, and that one is at 130 after the zone change.
  - This is consistent with "after a 506, no Talk", but it is weak: in the duty logs the owner may have had nothing talkable to click.
- **Op 492:** documented as movement-state bits (`docs/original-client-travel-packets.md:59`). It also appears in log2, where Talk works. I am dropping it as a clue.

**New static facts:** I disassembled the copied exe with `work/original-client-study/e2_pe.py`. Nothing was run.
- **S1 (MEASURED 0xb67ff0, EventStart).** The parameters are rcx = framework, edx = handler, r8 = target, r9b = type, [rsp+0x130] = arg (r13d), [rsp+0x138] = flags.
  - The pending-request match compares all four fields: handler at 0xb6811d, target at 0xb68132, type at 0xb68148, and **arg at 0xb6815d** (`cmp r11d(+0x3c9c), r13d`).
  - Only a full match clears the pending request (0xb68195-0xb681c5).
  - On any mismatch, control jumps to 0xb681d1. That branch calls handler vfunc +0x718 (meaning OPEN) and does **not** clear the pending request.
  - The event still becomes current later: 0xb682c8 and 0xb68366 write fw+0x3ce8. That is why the duty intro plays even with arg 0.
- **S2 (MEASURED 0xb6559f-0xb657aa, the 506 sender; packet id 0x1fa at 0xb65754).**
  - It writes the pending request through 0xb4a780 at fw+0x3c80 (0xb656dd).
  - type = byte global [rip+0x1bc3605] (0xb6566c), arg = dword global [rip+0x1bc35ff] (0xb65676), target = the player object's GameObjectId.
  - Whether that arg global is 182 is OPEN. FFXIVClientStructs says "EventParam: TerritoryType Id", and R10/Kawari shows 182 (both clues only).
  - It also calls handler vfunc +0x718 and +0x658 before sending.
- **S3 (MEASURED, the Talk path in 0xb71640).**
  - It **overwrites** the pending request with its own values (0xb7181f calls 0xb4a780 at fw+0x3c80). It does not refuse because a request is already pending.
  - So "a stale 506 request blocks Talk" is not supported by this function (INFERRED from code shape).
  - The 766 build (0x2fe at 0xb7190a) is skipped when bit 4 of global 0x290e5a3 is set (0xb718fe). The 506 sender has the same test on the same global (0xb65746, where a set bit acts as success with no packet). Since 766 works in 130, that bit is probably not the 182 difference (INFERRED).
  - Bit 2 of the vfunc +0x658 result means "start locally, send nothing" (0xb718bc). That is still the most likely client-side place where Talk is suppressed (OPEN).

## 1. Ranked causes

### A. No Talk 766 on 維蒙德 / 莫莫蒂 in 182

1. **The client's Opening handler 0x130003 never ran a scene (strongest, INFERRED).**
   - MEASURED: the only wire difference between the 182 and 130 zone-ins is the client 506 and our immediate start+finish.
   - MEASURED: no scene 0 or 40 was ever played. Only scene 30 (evopen at 458.8 s, onQuestAccepted) was. Talk was still missing after it: 莫莫蒂 CT3 at 508 s and 687 s with no 766.
   - The decoded Opening Lua (`data/story/opening/uldah.json` openingScenes / openingHooks) puts onLogin, which enables the event ranges, only inside scenes 0 and 40.
   - The failure affects an unaccepted quest NPC (維蒙德) and a seq-255 turn-in NPC (莫莫蒂) alike. So it is territory or event state, not quest state.
   - The mechanism would be that vfunc +0x658 for these handlers returns "local / not startable" while the Opening handler has no Lua state (S3 bit 2). That part is OPEN.
   - Reference (R10, clue only): retail sends EventStart(type 15, arg 182) and then EventPlay scene 0 (flags 0x4BAC05, params [0]).
2. **The EventStart arg is 0 instead of the territory id (INFERRED, cheap to test).**
   - S1 makes this real at the client level: a mismatched arg leaves the 506 pending request unconsumed and takes the vfunc +0x718 branch.
   - S3 weakens "this blocks Talk directly". It can still matter through +0x718 or the handler's own state, and it costs one line to test.
3. **A client gate on the opening-only layer EVT_OP_ONLY_ENPC, rather than a territory-wide one (OPEN).**
   - Both clicked NPCs are on that layer (`data/original-client/npcs/182.json`). No NPC on QST_OP_AND_PUB_ENPC_001 or EVT_OP_ONLY_BOX was clicked.
   - The test in step 1 of section 3 separates "territory-wide" from "opening layer only".
4. **The same cause as the duty exit circle (weak).**
   - The duty intro plays a scene and finishes on the return, so it is not the same answer.
   - The duty exit object is server-spawned (see the candidates in `docs/original-client-play.md:3152-3155`).
   - Keep the two separate unless fixing 1 or 2 also fixes the exit circle.
- Excluded:
  - Range or facing: the player stood 0.9-1.7 y away and the client did its approach (MEASURED).
  - Quest prerequisites: `data/story/quests/quests/66130.json` has none, and the marker was visible.
  - The InitZone or territory map: the 182 InitZone equals 130's apart from the territory id.
  - Op 492.

### B. Space bar acting as dialogue auto-advance (until relog, still there after zoning)

These have their own lifetime: Talk worked at 130 (917 s) while the space bar was reportedly still wrong. Do not merge them with A.

1. **Scene 4 of 66130 played cutscene 188 with flags 0** (log1:3536), with no CONDITION_CUTSCENE or HIDE_UI.
   - The local table `data/original-client/quests/scene-flags.json:132` gives 0xC02 for this scene (Sapphire 3.3, INFERRED).
   - The scene return came 131 s later, and the onset bracket (last jump at 411.9 s) fits.
   - INFERRED, moderate. Absence of jumps is weak evidence, because the owner may not have tried to jump.
2. **The second type-15 start on 0x130003 (evopen at 458.8 s)**, server-initiated, arg 0, and no client request (S1 mismatch path). It is the first event after the last jump. INFERRED, weak: CT 1011/1011/816 at 459.3 s look like a normal exit.
3. **Server-initiated evtalk starts with no client pending request** (527.9 s, 788.2 s). INFERRED. These are test aids only, never the real flow.
4. **No SetMode(Normal) after EventFinish** (R10 Kawari clue). Weak: every finish was followed by Conditions 0.
- The 506 pair is excluded (MEASURED: jumps at 314 s and 411 s came after it).

## 2. Fix spec (all default-off; the 182 test needs only the front)

**F0: runtime switching, so variants can be tried without restarting the front.**
- Each 506 arrives once per zone-in, and environment variables cannot be changed from outside a running process. So add two control-file test-aid verbs.
- File: `work/original-client-run/bridge_front.py`. Add `'openmode'` and `'rezone'` to the travel verb list at line 1080, and handle them in `_travel_test` (line 1604, next to `evopen` at 1680):
  - `travel openmode <off|arg|scene40|scene0>` sets `os.environ['OF_OPENING_ENTER']` and logs `TRAVEL TESTAID openmode <v>`. The variable is read at 506 time.
  - `travel rezone` runs the same-territory reload `_rezone_here(reason)` from F3.R2. The client should then send 506 again; confirm it with the `IPC#… op=506` line.
- Default: `OF_OPENING_ENTER` unset or `off` gives today's bytes exactly.

**F1: `arg` = territory id (one variable changed).**
- `event_flow.py:570` `unhandled_start_step(d, player_id=0, territory=0)`: when `d['kind'].startswith('EnterTerritory')` and `os.environ.get('OF_OPENING_ENTER','off') != 'off'` and `territory` is set, use `arg = territory`. Both the EventStart and the EventFinish then carry 182, because the arg is shared.
- Pass `self.table.territory` from `EventFlow.on_client` (1219-1220). Pass `self.a.territory` from `bridge_front.py:960`.
- The answer is EventStart{target = player id 0x10000002, handler 0x130003, type 15, flags 0, arg 182}, then EventFinish{0x130003, 15, result 1, arg 182}, then Conditions 0. Same timing as today.
- Add the note `opening-enter mode arg: arg 182`.

**F2: play the Opening scene (`scene40` / `scene0`).**
- `event_flow.py` `EventFlow.on_client`: insert before line 1215:
  - Condition: `k == 'EnterTerritory?' and (d['handler'] >> 16) == 0x13 and mode in ('scene40', 'scene0')`.
  - Build `s = Session('Opening', d['handler'], self.player_id, ev_type=15, arg=self.table.territory)`, then `st = Step(); self._start(s, st); s.scenes = plan; self._play_next(s, st)`, add a note, and `return st`.
  - If `d['handler']` is already in `self.open`, finish it with result 0 first, as line 1218 does.
- The return goes through the existing generic path: `on_scene_return` at 791, then `_on_return`, whose `else: _play_next` at 1060-1061 chains the next scene. EventFinish(type 15, arg 182) is sent only after the last return, and `_events_apply` adds the 792 release. This is the same path `evopen` already used live: 710, then finish.
- Plans:
  - `scene40`: `[dict(scene=40, flags=0, params=[seq])]`, with `seq = int(os.environ.get('OF_OPENING_SEQ','0'))`. OPENING_SEQ_* values are OPEN (opening.md L8). 0 means new and enables the outside ranges.
  - `scene0`: `[dict(scene=0, flags=0x4BAC05, params=[0]), dict(scene=1, flags=int(os.environ.get('OF_OPENING_SCENE1_FLAGS','0'),0), params=[])]`. The 0x4BAC05 value is an R10 retail capture, a clue only. Scene 1 runs SystemTalk, SelectControlMode and HowTo. The Sapphire scene-1 value 0x2001 is listed in `work/e26/ref/opening.md` section 5. Try 0 first.
- Ordering: EventStart, then EventPlay in the same bundle step, then wait for 710/486 for each scene, then EventFinish and 792. Never finish before the last return.
- Risk: scene 0 is DISABLE_SKIP with 4 cutscenes, and a plain session has no return timeout (`_cur_is_cutscene` only covers a SceneRun, 732-734). The escape is the existing `travel evfinish`.
- After scene 0 or 40, the ranges are live:
  - The spawn (40.211, 4.0, -151.389) equals POS_SEQ_1_CLOSED_RETURN_1. The circle ERANGE_SEQ_1_CLOSED_1 has radius 7.18. 維蒙德 is about 7.1 y from spawn, so inside; 莫莫蒂 is outside.
  - Walking out sends 364, which goes to the E26-ranges tap (`rgf`) and then the start+finish safety net. That is acceptable for the test, since retail would play scene 20.
  - After 66130 is accepted, the ranges stay on until Opening scene 30 runs. A follow-up (not needed for this test) is to auto-play `0x130003` scene 30 as a nested type-7 event after the accept. Sapphire does this only for Gridania (opening.md A11).
- Persisting the sequence (0/1/2) in the rules is follow-up work and needs .NET. It is not needed for this session.

**F4 (stuck space bar): no new code.**
- Run the session with `OF_QUEST_SCENE_FLAGS=1` (existing, read at call time, `scene_flag_table.py:31-34`). Scene 4 then plays with 0xC02 from scene-flags.json:132.
- Optional variant: `travel env`-style toggling is not needed, because the flags are read at each play.
- No `evtalk` or `evopen` in this session.

**F3: recovery gap (a refused zone line leaves the client black).**
- MEASURED causes:
  - (a) log1:8018-8021 and 8386-8389: 527 for exit 2377078, then "RULES exit 2377078 -> 131: destination not served", then only pings. The client is stuck in BetweenAreas, as documented ("If nothing answers, the client stays in BetweenAreas", `docs/original-client-travel-packets.md:44`).
  - The 130→131 case itself is already fixed: the TownExit path goes to `TravelZoneJump` (`src/Reimagined.OriginalFront/Program.cs:1963-1965`), and log2:818/1322 show "zone-line accepted". Do not reopen it.
  - Silent paths that remain: `Program.cs:1797` ("not an exit of", Say only), `Program.cs:1965` (Say only, when `TravelZoneJump` returns false), and `TravelHost.cs:97-100` (opening refusal, `accepted=False`, op 'zone-line').
  - The front's refusal branch `bridge_front.py:1494-1501` covers only aethernet, teleport-commit and return, not 'zone-line'.
- Fix, all in the front:
  - In `bridge_front.py` at 720-724 (C_ZONEJUMP), when `OF_ZONELINE_RESCUE=1`, record `self.zj_pending = (time, exitId, pos)` and start `threading.Timer(float(os.environ.get('OF_ZONELINE_RESCUE_S','3')), self._zoneline_rescue, ('no answer',))`.
  - Cancel the timer in `zone_change()` (4339, at the first line under the lock).
  - In `r_travel_result`, add `'zone-line'` with `not accepted` to the refusal branch (1494), calling `_zoneline_rescue('refused: '+reason)` right away.
  - `_zoneline_rescue` uses a ladder chosen by `OF_ZONELINE_RESCUE_MODE` (default `rezone`, because what clears BetweenAreas is OPEN):
    - R1 `release`: `_conditions_release('zone line refused', byte0=…)` (a 792 that clears cond 45), plus `r_warp` to the last UpdatePosition sample at least 12 y from the 527 position (keep a small ring of POS samples), plus the client refusal line ACS 203 code 4 (`teleport_reply_steps(accepted=False, code=4)`). Then check after 3 s whether UpdatePosition resumes; if not, escalate to R2.
      - Caveat: `_conditions_release` returns early while `self.zoning` is set. The client is in BetweenAreas without the front's flag set, so that early return does not apply.
    - R2 `rezone` (`_rezone_here`): call `self.zone_change(dict(territory=self.a.territory, x=…, y=…, z=…, rot=self.rot + math.pi))` at that pulled-back position. This is the known-good PrepareZoning + InitZone + PlayerSpawn path. The rules territory does not change, and the rules learn the position from the next move. In 182 this also re-triggers 506, which is intended.
  - Log line: `ZONELINE rescue <mode> exit <id>: <why>`.

## 3. Live test plan (one session, one fresh Ul'dah character, OF_OPENING=1)

Switches at launch: `OF_OPENING_ENTER` off, `OF_QUEST_SCENE_FLAGS=1`, `OF_ZONELINE_RESCUE=1`. Use no evtalk, evopen or evscene. Do not accept 66130 until step 4.

The rule after every event finish, for B: the owner presses space once on open ground. Confirmed when an UpdatePosition `flags=00001000` / `10001000` line follows within about 1 s; refuted when only walking flags or none follow.

0. **Baseline (zero code).** After the screen appears, press space (jump expected).
   - Then click 梅梅納魯 1001301 (14.2, 7.0, -83.9, public layer) and 冒險者指導教官 1017073 (31.3, 7.0, -80.3).
   - Also 尤尤塔吉 1004577 (9.8, 4.0, -148.2, BOX layer) and 帕帕斯 1006023.
   - Then click 維蒙德.
   - Look for `IPC#… op=766` after each `CT3` / ClientTrigger 3 line.
   - Public-layer NPCs send 766 but opening-layer ones don't: the cause is the opening layer (cause A3), and the opening-handler variants still apply. No NPC sends: territory-wide (A1/A2).
1. **`travel openmode arg`, then `travel rezone`.**
   - Confirm: `op=506` again, then EventStart and EventFinish whose hex ends `…030013000f010000b6000000…`, i.e. arg 0xb6 at +8 of the EventFinish.
   - Click 維蒙德. A 766 means A2 is confirmed and you stop there. Otherwise continue.
2. **`travel openmode scene40`, then `travel rezone`.**
   - Confirm: an EventPlay for handler 0x130003 scene 40 (0x28), then the client's `op=710` return, then EventFinish arg 182.
   - The ranges are now on: walking out of the 7.18 y circle should produce `op=364` (absent in the log1 baseline), which shows onLogin ran.
   - Click 維蒙德 and look for 766.
3. **`travel openmode scene0`, then `travel rezone`.**
   - Expect 4 cutscenes, then the tutorial and control-mode window, then 710 for scene 0 and again for scene 1, then EventFinish.
   - If it hangs, use `travel evfinish`.
   - Click 維蒙德 and 莫莫蒂 and look for 766.
   - If no variant produces a 766: A1 and A2 are refuted for this client. The next step is static: read vfunc +0x658 of the Quest/DefaultTalk handler classes, and the vfunc +0x718 mismatch branch at 0xb681d1 (S1).
4. **After a 766 works**, accept 66130 normally and turn it in to 莫莫蒂.
   - Scene 4 plays cutscene 188 with 0xC02. Then press space.
   - Jump works: B1 is supported (flags 0 was the trigger). If space is still auto-advance: refute B1 and record which event came last.
5. **Zone-line rescue.** In 182 (refused by OpeningRefusedOps), walk into a city exit if the client sends 527 there. Otherwise test in 130 with an exit to an unserved territory.
   - Confirm: `ZONEJUMP …`, then a refusal or "not served", then `ZONELINE rescue rezone …`, then PrepareZoning and InitZone into the same territory, then the client's FinishLoading and CT 201. The picture comes back, and there are no ping-only periods over 3 s.

Record each result under E26-live in `docs/original-client-play.md`, labelled MEASURED or OPEN.

## 4. Remaining OPEN items

- The value of the 506 arg global (0xb65676) and whether it is 182.
- What vfunc +0x718 does on an arg mismatch.
- vfunc +0x658 for the opening NPC handlers.
- The meaning of CT 0x133/0x33f.
- What clears BetweenAreas without a reload.
- The OPENING_SEQ values.
- The correct scene-1 flags.
- R10 material (Kawari/Sapphire) is used only as clues. Its OpeningUldah.cpp and EventHandlers.cpp are not shipped.

# RAW REPORTS

SCOPE: read-only wire-diff of work/original-client-run/logs/play-1797085638-front.log (182 session; t0 = L184 InitZone, abs 1797056936.7) against the 130 zone-ins in the same log (L5446, L8132) and play-1797087540-front.log. Relative times below are seconds after the 182 InitZone. Nothing was run or edited.

A. ZONE-IN WIRE DIFF, 182 vs 130
1. MEASURED, server to client at the 182 login (L181-271): InitZone (112 B, territory 0xb6, login flag), QuestActiveList, QuestCompleteList, DailyQuests, ACS 0x209 and 0x260. Then PlayerSpawn after FinishLoading (866), ActorGauge, social lists, a second Quest* trio plus QuestTracker, and after the client's CT201 (FinishZoning) ACS 0xc8{1}, StatusEffectList and PlayerStats. Finally EventStart, EventFinish and Conditions(792, all zero).
2. MEASURED, the 130 zone change (L5446-5530) sends the same set (PrepareZoning, InitZone, PlayerSpawn, ACS 0x209/0xc8, ActorGauge, quest lists, StatusEffectList, PlayerStats) with these differences. It adds LocationDiscovered(614) at L5501; the 182 login never sends 614. It has no EventStart/EventFinish/Conditions trio. The 182 login has the trio and 130 does not.
3. MEASURED, client to server: the only packet present in 182 and absent in 130 is op 506 (8 B, payload 03001300 00000000, handler 0x130003). It arrives at 1.19 s, 1 ms after CT201 (L254, L265). It is never sent at 130, in log 2, or in the 3 other zone-ins in log 1.
4. MEASURED, op 247 (632 B, payload starts 01550200) was sent once, at the 130 zone-in at 873.7 s (L5517). It never appears in 182, in log 2, or at the L8173 zone-in. Meaning unknown and probably unrelated (OPEN; also listed in work/e26/ref/protocol-map.md:22).
5. MEASURED, the post-zone-in client chatter is the same in 182 and 130. CT 1011 {0xeea}, CT 1011 {0xee3}, CT 816, CT 3201 and CT 201 appear in both. CT 1002 has arg 3 on a session's first login (182 at L287, and log 2 at 776.7 at 130) and arg 2 on later zone changes. So the 1002 arg is not 182-specific.
6. OPEN: the log truncates hex at about 88 bytes. InitZone, PlayerSpawn, PlayerSetup and the EventStart arg field cannot be compared byte for byte from the logs. The EventStart arg was verified from code, not from the log. event_flow.py:577-582 (unhandled_start_step) takes arg = d.get('arg', 0). decode_client(506) (event_packets.py:184-185) returns only the handler, so arg is always 0.

B. THE 506 PAIR (L265-272)
7. MEASURED, we answered 506 within 2 ms with EventStart {target 0x10000002, handler 0x130003, type 15, flags 0, arg 0}. Then EventFinish {handler 0x130003, type 15, result 1, arg 0}, then Conditions all zero. There was no EventPlay. The client received handler, type and arg echoed consistently. The log line says "started and finished at once".
8. REFERENCE, a real capture in the R10 Kawari tests (modules/tw_protocol/source/kawari/core/src/ipc/zone/server/event_start.rs:80-98 and event_scene.rs:140-165) shows the retail opening start. EventStart: handler 0x130003, type 15, flags 0, **arg = 182**, target = the player's object id. Then EventPlay scene 0 with flags NO_DEFAULT_CAMERA | INVIS_ENPC | CONDITION_CUTSCENE | HIDE_UI | HIDE_HOTBAR | SILENT_ENTER_TERRI_ENV/BGM/SE | DISABLE_SKIP | DISABLE_STEALTH (about 0x4BAC05), params [0]. So the project deviates from retail in three ways: arg 0 instead of 182, no scene, and an immediate finish. R10 is unverified third-party data and was used only as a clue. FFXIVClientStructs (legacy/r4 ffcs_EventHandler.cs:648) comments "EnterTerritory = 15, EventParam: TerritoryType Id". This agrees that arg should be the territory id.
9. MEASURED in docs/original-client-event-packets.md:36-37 and :100-110: EventStart (0xb67ff0) "consumes a matching client pending request (fw+0x3c88 handler, +0x3c90 target, +0x3c98 type, +0x3c9c arg)". Whether the match compares arg is not measured (OPEN).
10. MEASURED, the same arg-0 answer to 506 is used for the duty director (20 of 20 506 samples are 0400038000000000, handler 0x80030004). There the scene plays and the player unlocks. But the duty exit circle has the same open symptom. docs/original-client-play.md:3152 says no Talk 766 was ever sent, only UpdatePosition and op 492. No e24/e25 duty log contains a 766. So there are two zone types, opening and duty, where an arg-0 reply to 506 is followed by no Talk. INFERRED: both may share one cause.

C. WHAT THE CLIENT SENT AROUND THE NPC CLICKS IN 182
11. MEASURED, in 182 the client sends only 911, 316, 492 and 119 (plus 506 once). CT3 target is 0x3c9267 (維蒙德) at 79.7 s (L1263) and 107.3 s (L1413). For 莫莫蒂 (0x3c9260) it is at 417.2 s, 508.2 s and 686.8 s. The CT3 payload has the same layout as at 130 (id, 1).
12. MEASURED (computed from POS lines and data/original-client/npcs/182.json), the client did the interact approach. At L1265 the player was 3.6 y from 維蒙德 (33.38, -151.99) and walked in a straight line to 1.74 y, then stopped. For 莫莫蒂 the distance after 4 s was about 2.2 y at all three clicks. At 130 the same approach-then-stop is followed by Talk 766 (CT3 at 914.9 s, 766 at 917.26 s, L6712). In log 2 CT3 comes about 0.4 s before 766 (L403/L408). So in 182 the client's interact pipeline runs up to the final decision and then sends nothing.
13. MEASURED, op 492 (8 B) is not the Talk request. docs/original-client-travel-packets.md:59 says it is movement-state bits sent on change (REFERENCE Kawari StandardControlsPivot: 4 = begin pivot, 0 = end). The second dword (0x21a for this character, 0x1f1 in log 2) is documented as uninitialised. 492 pairs appear at 70 s, 111 s, 149 s and so on, in and out of events. They also appear in log 2 where Talk works, and they are not tied to any CT3 or 766. INFERRED: right-mouse camera pivot; ignore it as a clue.

D. DID THE CLIENT STAY IN EVENT MODE AFTER THE PAIR?
14. MEASURED, counter-evidence against a lingering opening event. After the 182 pair the client moved freely (UpdatePosition kept coming) and sent CT 1011, 1011, 1002 and 816 about 0.34 s later. The same chatter arrives about 0.36 s after the later evopen 0x130003 pair (L3278-3286), with no zone change. INFERRED: the client treats a type-15 EventFinish as completing the enter-territory event.
15. MEASURED, EventStart/EventFinish accounting in log 1 is 6 and 6, and every start has a finish with the same handler, type and arg. The pairs are the 506 pair (1.19 s), evtalk 66130 (337.65 to 393.89 s), evopen 0x130003 scene 30 (458.80 to 458.97 s, return 710 then finish), evtalk 1003988 scene 4 (527.88 to 671.39 s), evtalk 0x10238 scenes 0, 50 (788.18 to 872.86 s) and the real Talk at 130 (917.26 to 944.90 s). No send lacks a matching finish in the log.
16. MEASURED, three server-initiated EventStarts (evtalk, evtalk, evopen) had no client request, so no pending request existed for them.
17. MEASURED, the Conditions packet is always all zero in every finish. The project never sets event Conditions at start, whereas Kawari event.rs sets and removes them and also sends SetCharacterMode. See docs U10 (REFERENCE only).
18. Onset bracket for the space-bar symptom, MEASURED (airborne flags are visible in UpdatePosition). Jumps appear in log 1 as UpdatePosition flags 0x1000-type with y above the ground. There are only two runs: 314.6-316.6 s and 410.9-411.9 s (L2325, L3001). After 412 s (abs about 1797057348.6) there are none in the remaining 790 s, including about 200 s of running at 130. Log 2 (no test aids) has 5 jump runs in about 300 s. So jumping worked after evtalk #1 finished at 393.9 s and the symptom began later. The sends in the window, in order, are: evopen type 15 scene 30 (458.8 s); evtalk scene 4 with cutscene 188 at flags 0 (527.9 s; CT307{0xbc} at 528.07 s and CT831{0xbc} at 531.75 s, then the scene-4 return only at 663.2 s); evtalk 0x10238 (788.2 s). Caveat: absence of jumps is weak evidence, since the owner may not have tried to jump.
19. MEASURED, the EventFinish at 872.86 s and the 130 PrepareZoning/InitZone (L5443/L5452) are 15 ms apart. Talk at 130 worked afterwards (917.26 s), so a leaked event is not shown there. The relog clearing the symptom shows it is client-side state.

SUMMARY: nothing in the wire shows a start that was never finished. The differences that stand out are the retail-deviating answer to 506 (arg 0, no scene, instant finish) and, for the space-bar symptom, a cutscene played with flags 0 after the last jump.

HYPOTHESES:
[
 {
  "label": "H1",
  "cause": "The 506 answer carries arg 0 where retail (and the ClientStructs comment) uses the territory id 182, so the client's own pending EnterTerritory request is not consumed. A still-pending request blocks later interaction requests: the interact pipeline runs but no 766 is sent.",
  "evidence": "REFERENCE: R10 Kawari test capture shows EventStart handler 0x130003, type 15, arg 182. ClientStructs gives EventParam as the territory id for type 15. MEASURED: our reply uses arg 0 because the 506 decoder has no arg. MEASURED: the doc says EventStart consumes a pending request matched on handler, target, type and arg (arg compare OPEN). MEASURED: the client auto-approaches the NPC (3.6 y to 1.74 y) but sends nothing at arrival. The duty director, also answered with arg 0, has the same 'no Talk at the exit circle' symptom (play.md:3152). Talk worked at 130 after a zone change reset the state.",
  "test": "Cheapest and most decisive: answer 506 with EventStart arg = territory id (182) and EventFinish echoing 182, still with no scene. Zone in as a new character and double-click 維蒙德 near the spawn. If a 766 appears the cause is confirmed. Then try the same arg change on the duty director and see whether the duty exit Talk starts. Needs a one-line change in event_flow.unhandled_start_step (arg = territory for type 15) before it can be run."
 },
 {
  "cause": "The opening handler's Lua was never run because we never played a scene. Retail plays scene 0 (new character) or scene 40 (already seen, calls onLogin with the sequence, and so EnableEventRange). The handler may stay uninitialised and Talk on the opening-layer NPCs (layer EVT_OP_ONLY_ENPC, which the Opening script's ENPC_* bindings relate to) is not started. The earlier 'evopen 0x130003 30' test aid does not refute this: scene 30 only runs onQuestAccepted (DisableEventRange), it was sent with arg 0, and it came after the first pair.",
  "evidence": "REFERENCE: retail sequence is EventStart(arg 182), EventPlay scene 0 with about 0x4BAC05 flags, then return and finish. INFERRED: data/story/opening/uldah.json OnScene00040 = onLogin, OnScene00030 = onQuestAccepted. MEASURED: evopen scene 30 (458.8 s) was answered with 710 and finished, and Talk was still absent afterwards (CT3 at 508 s and 687 s with no 766). MEASURED: only scene 30 has ever been tried.",
  "label": "H2",
  "test": "After H1 is tried, send EventStart(arg 182) + EventPlay scene 40 (params [sequence 0 or 1], flags 0) and wait for the 710 return before EventFinish(arg 182). Compare with scene 0 plus retail flags 0x4BAC05 on a fresh character. evopen currently hard-codes arg 0 in bridge_front.py:1603, so it needs an optional arg."
 },
 {
  "label": "H3",
  "cause": "The click on the opening NPC resolves to a client-local event handler (handler +0x6c bit 2). The client starts it itself and sends nothing, then aborts or shows nothing because the opening Lua state is absent. This would explain 'approach, then no packet'.",
  "evidence": "MEASURED in docs/original-client-event-packets.md:48 and :168: for a local handler the client starts the event through 0xb67ff0 and sends nothing. The Opening script itself uses BindCharacter(ENPC_QUEST_OFFER) and Talk for the same NPCs (OnScene00010/00020), so the NPCs are tied to the opening handler. No packet at all was sent after the approach. INFERRED only.",
  "test": "Static: read the 0xb71640 selector path for these NPCs with the existing capstone loader work/original-client-study/e2_pe.py and see which handler and vfunc +0x658 result the 66130 NPC gets in an Opening territory. Live: after H1/H2, watch whether the click produces a local dialogue or camera change."
 },
 {
  "label": "H4-S2",
  "cause": "For the space-bar symptom: the cutscene 188 in scene 4 was played with scene flags 0 (no CONDITION_CUTSCENE or HIDE_UI, retail uses about 0xC02 or more), so the client's cutscene or event input mode did not get restored cleanly. The client-side state survived the zone change and only a relog cleared it.",
  "evidence": "MEASURED: last jump at 411.9 s. The cutscene was started at 528.07 s (CT307{0xbc}) and ended at 531.75 s (CT831{0xbc}, only 3.7 s), but the scene did not return until 663.2 s, 131 s later. The play.md E26-live1 notes say HUD hiding did not happen at flags 0. Jump absence is weak because the owner may not have tried to jump. No unmatched EventStart exists in the log (6/6).",
  "test": "Rerun the same flow with OF_QUEST_SCENE_FLAGS=1 (Play-Trial.cmd, 0xC02) and with no test aids at all; press space for jump immediately after each event. If the symptom returns only after the cutscene scene, flags 0 is the cause. Separately test evopen with arg 182 to rule out the second type-15 start (458.8 s)."
 },
 {
  "label": "H5-S2",
  "cause": "A second type-15 start for the same handler (evopen at 458.8 s) was sent while the client had never run the first one's scene, leaving the opening handler or fw current-event state inconsistent. It persists across zone and clears on relog.",
  "evidence": "MEASURED: evopen start/finish both accepted (710 returned, then CT 1011/1011/816 chatter at 459.3 s, as at a normal zone-in), so the client did leave the event. Hence only a weak candidate. It is the first send after the last jump (411.9 s).",
  "test": "Run a session with no test aids except the cutscene replay (H4-S2), then another with only evopen, checking for jump flags in UpdatePosition after each (airborne flag 0x1000 with y above ground)."
 }
]

---

SCOPE. Read-only. Nothing executed. R10 root = D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10 (abbreviated R10). Kawari dir = R10/modules/tw_protocol/source/kawari. Sapphire dir = R10/modules/quest_dispatch/source/sapphire/src. Our log = D:/Download/remake/work/original-client-run/logs/play-1797085638-front.log.

A. WHAT R10 SHIPS AND DOES NOT SHIP (so every "not found" below is bounded)
- MEASURED, Kawari: only a partial subset. There is no servers/world/src/main.rs, no event/ module (dispatch_event, EventHandler) and no Lua scripts. The code that dispatches EnterTerritoryEvent and StartTalkEvent is therefore absent. The opening script is absent. The zone_data cache behind cached_npc_base_ids is absent. No *.bin test fixtures were found, so only the asserts are citable.
- MEASURED, Sapphire (595 files under Sapphire dir): world/Event/{Director,EventDefs.h,EventHandler.*,ScenePlayParam,SceneResult}, world/Manager/{EventMgr.*,QuestMgr.*}, world/Quest, world/Actor/Player.*, plus quest and questbattle scripts.
- MEASURED, Sapphire files listed only in R10/modules/enemies/provenance/sapphire_tree.json and NOT shipped: src/scripts/opening/OpeningUldah.cpp (4004 bytes), OpeningLimsa.cpp, OpeningGridania.cpp, src/world/Network/Handlers/EventHandlers.cpp, src/world/Script/ScriptMgr.cpp and NativeScriptMgr.cpp. Also in the manifest only: modules/quest_dispatch/source/SAPPHIRE_MANIFEST.json (pins commit 620aed10). OPEN: how Sapphire answers the client's enter-territory request, and what its Opening script sends. Do not fill this from memory.
- Not a server: ffcs under R10/modules/tw_protocol/source/ffcs is client-struct documentation (FFXIVClientStructs).
- Both servers target a global build (Sapphire 3.3, Kawari 7.58h1). Their packet details are INFERRED for TW 7.3. The TW build facts are in R10/modules/tw_protocol/patches/tw73.rs (quest opcodes only) and are not about openings.

B. REFERENCE CLUES THAT BEAR ON THE OPENING (all INFERRED for TW, from a global build)
B1. EnterTerritory EventStart as captured on retail (Kawari event_start.rs:80-99 assert test, comment "aether intro"):
- target = player id (ObjectId 277124129 = 0x10849421, type None), handler 0x130003, event_type 15 (EnterTerritory), flags 0, event_arg = 182 (the territory id).
- Same file :31-32 doc: type 15 is "events started by EnterTerritoryEvent". Struct :54-65.
- ffcs EventHandler.cs:647-650 says "EnterTerritory = 15, // EventParam: TerritoryType Id". EventHandler.cs:48-49 says VirtualFunction(20) ProcessEnterTerritory(ushort territoryTypeId). So the client appears to use the event param as a territory id.
- Sapphire EventMgr.cpp:577-591 (eventStart) sends EventStartPacket(player, actor, eventId, type, param1, param2) and stores param2 as the event param. eventFinish at :509-570 echoes pEvent->getEventParam() in EventFinish. So EventStart and EventFinish carry the same param.
- DIFFERENCE, MEASURED: our 506 decode (work/original-client-run/event_packets.py:~181 "if opcode == 506") returns only the handler. unhandled_start_step (event_flow.py:571-583) therefore sets arg = d.get('arg',0) = 0. The EventFinish at log line 268 shows arg 0 (hex ...030013000f0100000000000000000000). The EventStart arg bytes are cut off in log line 267, so EventStart arg 0 is INFERRED from the code. Retail uses 182. Our duty-director EnterTerritory also uses arg 0 (bridge_front.py:2951 event_start(me, handler, type 15), no arg) and that has live evidence of working, so arg 0 alone is not proven to break anything.

B2. First EventPlay after that EventStart (Kawari event_scene.rs:135-168 assert test):
- same player target, handler 0x130003, scene 0, flags NO_DEFAULT_CAMERA | INVIS_ENPC | CONDITION_CUTSCENE | HIDE_UI | HIDE_HOTBAR | SILENT_ENTER_TERRI_ENV/BGM/SE | DISABLE_SKIP | DISABLE_STEALTH.
- Computed sum 0x004BAC05 (flag bits event_scene.rs:30-63; Sapphire EventDefs.h:8-43), params [0].
- Already recorded in work/e26/ref/opening.md A8.
- Retail sends scene 0 immediately after the EventStart. Nothing in R10 shows EventStart followed directly by EventFinish for a new character's opening.
- INVIS_ENPC (0x4) hides the layout ENpcs during the cutscene.

B3. How a reference server finishes or abandons an event:
- Kawari zone_connection/event.rs:78-175 start_event. It sends EventStart first (:89-97). If a handler exists (:123-150) it toggles the handler's Condition and sends the Conditions packet, sets the character mode, optionally sends ActorControl DisableEventPosRollback (category 138, actor_control.rs:360) and pushes the event.
- Unscripted fallback (:151-172): EventStart, EventFinish(result 1, arg echoes event_arg), a notice, then Conditions again. The comment says "We have to send this again to ensure the client doesn't get stuck."
- Our safety net has the same shape (EventStart, EventFinish, Conditions), so start-and-finish-at-once is not shown wrong by the references. Our Conditions byte0 = 0 (log :270).
- event_finish (:51-75) sends set_character_mode(Normal) (an ActorControl SetMode broadcast, actor.rs:292-310; actor_control.rs:95-100), removes the Condition, sends Conditions, then EventFinish(result 1, arg).
- We do not send a SetMode packet after EventFinish. OPEN whether that matters for opening events.
- Conditions of interest (condition.rs:19-23): OccupiedInEvent 6, OccupiedInQuestEvent 7, OccupiedInCutSceneEvent 10. WatchingCutscene is 29 and 48. Sapphire sets InNpcEvent on eventStart (EventMgr.cpp:586) and clears WatchingCutscene on finish (:563-570).

B4. Talk routing:
- Client packet: Kawari client/mod.rs:146-150 StartTalkEvent { actor_id: ObjectTypeId, handler_id: HandlerId, 4 pad }. Same 16-byte shape as our op 766 (event_packets.py CLIENT_START[766]). EnterTerritoryEvent is client/mod.rs:398-401, { handler_id, 4 pad } = our 8-byte op 506.
- The handler id in a Talk is whatever the client chooses for that NPC. Kawari resolves a base id from a server cache keyed by the clicked object id (event.rs:99-110).
- Sapphire routes NPC talk to the QUEST script by actor id (ManWil001.cpp:52-72 onTalk: Actor0 1003987 plays scene 0, Actor1 1003988 plays scene 4). It plays the scene as QUEST event 66130 (:80-83, :134-137), not through the Opening handler.
- Quest-script details:
  - Accept: scene 0 returns result 1, then player.setOpeningSequence(2) (:87-90), then scene 1 (flags FADE_OUT|CONDITION_CUTSCENE|DISABLE_SKIP|HIDE_UI, :98-101), then scene 2 (HIDE_HOTBAR), then Seq 255.
  - Turn-in: scene 4 (FADE_OUT|CONDITION_CUTSCENE|HIDE_UI) then scene 5; finishQuest on result 1.
  - Constants: OpeningEventHandler = 1245187 (:44). CutEvent = 188 (:38). Actor positions: Wymond (33.38, 4.1, -151.99) and Momodi (21.08, 7.45, -78.81), both teri 182 (:35-36).
  - Opening handler used in only one place: Gridania quest ManFst001.cpp:71-72 starts it as a NESTED event (type 7) with 0x130002 scene 0x1E after quest scene 2.
- Evidence file: modules/quest_dispatch/data/cross_namespace_opening_dispatch.json. Limsa sets the sequence at ManSea001.cpp:137.
- So in Sapphire the opening handler is not involved in the quest NPC's talk. What the Opening handler does before the first talk is OPEN, because OpeningUldah.cpp and EventHandlers.cpp are not shipped.

B5. Opening sequence state:
- Sapphire has only a uint8 getter/setter (Player.cpp:1279-1287, Player.h:123-126 and :891). It is set to 2 on quest accept in ManWil001.cpp:89, ManFst001.cpp:47 and ManSea001.cpp:137.
- Kawari has no opening-sequence field or tutorial flag anywhere in PlayerSetup or ActorControl (player_setup.rs and actor_control.rs contain no opening state; only generic beginner_training and cutscene_seen bitmasks, player_setup.rs:225 and :294). OPEN whether Sapphire sends the sequence in PlayerSetup (its PlayerSetup packet code is not shipped).
- Opening sheet: 82 columns; R10 legacy/r6/catalog/schema/Opening.json and modules/quest_dispatch/data/opening_parameter_bindings.json row 1245187 (OpeningUldah, first quest 66130) hold only a name, a quest id and ERANGE/POS/ENPC/NCUT/BGM defines. The last 12 columns of the row are all 0. There is no flag column that enables NPC talk.
- Define ENPC_QUEST_OFFER = 3969639 = 0x3c9267 (our Wymond layout instance). The Opening script uses it in scene 20 (BindCharacter + Talk "喂，你要跑去哪裡啊" + move back), and scene 10 for ENPC_ALWAYS_CLOSED_1..3. It is a layout-instance id of an ENpc, not a server entity. (data/story/opening/uldah.json)

B6. Are the opening ENpcs server-spawned?
- Evidence points the other way, MEASURED. Kawari's server spawn packets are SpawnNpc (battle NPC only: spawn_npc.rs, the tests read BattleNpc), SpawnObject (EObj/AreaObject) and SpawnPlayer. The only non-actor "NPC" target in the retail ClientTrigger test is an EObjOrNpc object id 1140471 for a "random NPC in New Gridania" (client_trigger.rs:825-845, id at :840). That is a layout-instance sized number, not an entity id.
- Our own live evidence agrees: in both territory 130 (play-1797087540-front.log:405 target 0x3209af, then Talk 766 at :408, 0.43 s later) and territory 182 (play-1797085638-front.log:1265 target 0x3c9267) the target is a layout id with type 1.
- So "a non-interactive layout duplicate" is not supported by anything in R10. The quest NPCs are client layout objects in both territories, the same shape as the working city case. The difference is only that in 182 no 766 follows.

C. OUR MEASURED STATE (for the comparison, our logs)
- play-1797085638-front.log:265 client op 506 payload 0300130000000000. :267 EventStart(type 15) with arg 0 by code, :268 EventFinish, :269 Conditions 792 byte0 0, :270-271 "unhandled-event handler 0x130003 ... started and finished at once". :272 also prints "UNHANDLED client op=506 (first of its kind)".
- Wymond clicks: CT3 target 0x3c9267 at :1265 and :1415 with no 766. Momodi 0x3c9260 at :3184, :3506, :4198 with no 766. Injected 'travel evtalk' at :2503 and :3531 plays quest 66130 scenes.
- In the whole session (before the test aids) only the Opening scene 30 route exists in the notes. Scenes 0/40 (the onLogin path that enables the ranges) were never played after the 506. work/e26/ref/opening.md section 7 (L1-L3) already lists this as unmeasured.
- Op 492 (len 8) appears at :1179 and :1188 (0.33 s apart) about 9 s before the first Wymond CT3 at :1265. It is handled as UNHANDLED (:1181). R10 has no C2S 492 meaning: modules/protocol_predispatch/data/predispatch_profiles.json "492" (line 12764) is an S2C dispatch entry, not the client opcode, so it must not be mapped. OPEN.

D. WHAT THIS DOES NOT EXPLAIN
- R10 contains no rule that blocks NPC Talk on the client side while an opening handler is absent. Whether the client's own Opening event handler (created on entry to a territory with intended use 6) gates NPC interaction is OPEN. The retail captures only show the success path (EventStart arg 182, scene 0, flags 0x4BAC05).
- Space bar acting as auto-advance after the session is consistent with the client still believing an event is current. R10 has no explanation. The R5 note R10/legacy/r5/event_reply/README.zh-TW.md says S2C EventPlay-family callbacks only act when the client has a handler for that event id with the matching scene, so a stale handler can survive a mismatched finish. Whether our EventFinish (handler/type/arg echo) clears the client's handler for 0x130003 is OPEN.
- ManFst001 and Limsa show the Opening handler can be re-entered as a nested event after quest scene 2 (Gridania only). For Ul'dah we have no source for such a nested scene 30 (the Sapphire Uldah script does not start it).

HYPOTHESES:
[
 {
  "label": "H1 opening handler never run",
  "cause": "The client's own opening handler (0x130003) is created on territory entry, but the server never played Opening scene 0 (new character) or 40 (returning), so the opening state the client expects (onLogin, enabling the event ranges, hand-over of control after scene 1) never happens. The unhandled-event path starts and finishes the event at once, leaving the opening territory in a state the client treats as not ready for quest NPC interaction.",
  "evidence": "MEASURED: log lines 265-271 show 506 answered with Start+Finish only; no scene ever played. INFERRED from Kawari event_start.rs:80-99 and event_scene.rs:135-168: retail answers with EventStart(type 15, arg 182) then EventPlay scene 0, flags 0x004BAC05, params [0]. Sapphire quest scripts (ManWil001.cpp:52-72) talk through the quest handler, so it is not the talk request being routed wrongly.",
  "test": "Live, owner-driven, new Ul'dah character with OF_OPENING=1. Answer the 506 with EventStart(target=player, handler 0x130003, type 15, flags 0, arg 182), then EventPlay scene 0 (flags 0x4BAC05, params [0]); wait for the client's EventReturn (op 710 or 486); then scene 1 (Sapphire flags in opening.md section 5); wait for its return; then EventFinish with the same type and arg 182. Only then click Wymond and look for op 766 in the front log. Variant: use scene 40 [sequence] for a returning character."
 },
 {
  "label": "H2 EventStart/Finish arg 0 instead of territory id 182",
  "cause": "The client calls ProcessEnterTerritory(territoryTypeId) with the event param, and retail passes 182. Our EventStart/EventFinish carry arg 0, so the client's opening handler state is initialised with territory 0 and ignores later interaction in 182.",
  "evidence": "MEASURED: event_packets.py decode of 506 has no arg, so event_flow.py:577-581 sends arg 0 (EventFinish arg 0 visible at log :268). INFERRED: Kawari event_start.rs:95-98 (arg 182), ffcs EventHandler.cs:48-49 and :647-650. Counter-evidence: the duty-director EnterTerritory with arg 0 works live (bridge_front.py:2951).",
  "test": "Same live run as H1 but change only the arg (182 in both EventStart and EventFinish) while still answering with an immediate Start+Finish. If 766 now appears on clicking Wymond, arg was the cause; if not, H2 is excluded and H1 stays."
 },
 {
  "label": "H3 client keeps a stale event handler, blocks talk and later steals the space key",
  "cause": "The immediate EventFinish for an event type 15 handler does not fully clear the client's event state (compare Kawari event_finish: SetMode Normal, Condition removal, Conditions packet). The client therefore still thinks it is in an event, refuses to start a Talk, and later treats space as dialogue auto-advance, even after zoning to 130, until relog.",
  "evidence": "MEASURED symptoms: no 766 despite the marker; space acting as auto-advance persisted after zoning and was cleared by relog (session notes). INFERRED: Kawari zone_connection/event.rs:51-75 and :151-172 (extra Conditions resend), actor.rs:292-310 (SetMode); R5 note in legacy/r5/event_reply/README.zh-TW.md about handler existence and scene match. Our Conditions byte0 is 0 (log :269-270) and we send no SetMode.",
  "test": "Offline packet inspection first: dump what our front sends after the 506 (EventFinish bytes, Conditions bits) and compare against Kawari event.rs:51-75 (Condition bits 6/7/10, SetMode Normal). Then a live run that adds ActorControl SetMode(Normal) and a second Conditions packet after the EventFinish, with no scene change, and see if 766 appears. Check the space-bar symptom separately by testing that run with no 'travel evtalk' or 'evopen' aids."
 },
 {
  "label": "H4 test aids poisoned the later part of the session",
  "cause": "The persisting space-bar behaviour was produced by the test aids (server-initiated EventStart not requested by the client, 'evopen 0x130003 30' with EventStart type 15 + scene 30, and a cutscene scene played with flags 0), not by the opening failure; it is a separate, self-inflicted client state.",
  "evidence": "MEASURED: aids used at log lines 2503 (evtalk), 3531 (evtalk), 5263 (evtalk) and the evopen/cutscene steps in the session; Kawari lua.rs:494-509 StartTalkEvent shows a server may start a talk event, but only inside an already running event stack, not out of nowhere. OPEN: no reference describes a client left in auto-advance.",
  "test": "Fresh character, relog, enter 182 with the aids disabled; confirm the space bar jumps normally before any quest NPC interaction. Then run each aid on its own and check the space bar after each (zone to 130 and back)."
 },
 {
  "label": "H5 client-side gate on the quest NPC not related to the server",
  "cause": "The client decides whether to send Talk from its own state: the quest-offer ENpc layout object may only be interactable after the opening handler finishes scene 1 (the Opening script's scene 20 binds ENPC_QUEST_OFFER, so the NPC participates in the opening), or the quest must be offerable by the client's own checks (previous quests, class/level, the quest list or completed bitmap in our InitZone/quest-list packets).",
  "evidence": "MEASURED: marker visible, CT3 target sent (log :1265, :1415), no 766; in 130 the same shape works (play-1797087540-front.log:405-408). INFERRED: Opening define ENPC_QUEST_OFFER = 0x3c9267 in opening_parameter_bindings.json and scene 20 in data/story/opening/uldah.json; ffcs QuestEventHandler.cs:14-47 shows the client holds quest prerequisites (PreviousQuest, QuestLock) itself. OPEN: no R10 text states the gate.",
  "test": "Offline: compare the quest list / completed-quest bitmap and quest-slot packets we send for this new character against the 130/131 sessions that did get a Talk, including territory-specific differences. Live: with H1 applied, if talk still fails, try clicking Momodi and Wymond after the opening scene 1 returns and watch which of them sends 766; also try triggering the NPC from keyboard interact vs mouse."
 }
]

---

SCOPE: client-data angle only. I read local project data, the front code and the logs. Nothing was edited, built, started or executed. "log" below means work/original-client-run/logs/play-1797085638-front.log. The raw logs are in a gitignored folder, so Grep does not search them. I used bash grep and sed on them.

Short answer: nothing in the decoded client scripts or placement data gates Talk on 維蒙德 or 莫莫蒂. The data explains the symptom only indirectly. The one real difference between 182 and 130 that data can show is the Opening event handler 0x130003. The client started it itself with op 506. We answered with EventStart(type 15, arg 0) and EventFinish in the same moment, and never ran its scenes 0 or 40. Those scenes are the only client-side Lua that sets up the opening state (onLogin, EnableEventRange). The strongest discriminating test uses NPCs that are already in the data and have not been clicked yet (see H2).

(1) What the client scripts require before 維蒙德 can be talked to

- MEASURED, data/story/opening/uldah.json:
  - The decoded Opening script (openinguldah.luab) has only these hooks: onLogin (line 905), OnPreWithinRange (line 859) and onQuestAccepted. It also has scenes 0, 1, 10, 20, 30 and 40.
  - No hook anywhere calls IsTalk, CanTalk, BindEvent or any layer or NPC-enable function for 維蒙德. The only NPC bindings are BindCharacter inside scenes 10 and 20, and they only run after a scene is started.
  - Scene 0 plays the cutscenes. Scene 1 shows the tutorial text and the HowTo movement/camera prompt (OnScene00001, line ~560-600). Neither touches NPC state.
  - onLogin(p1, p2) enables EVENT_OUTSIDE_RANGE only if p2 <= OPENING_SEQ_1, and always enables EVENT_WITHIN_RANGE for WITHIN_RANGES_ALWAYS. onQuestAccepted disables the outside ranges.
  - The ranges are ERANGE_* EventRange objects (Level type 49). ERANGE_HOWTO_ANN_AND_QUEST sits at (33.92, 4.1, -152.06), radius 3.23, which is on top of 維蒙德 at (33.376, 4.1, -151.994).
  - OnPreWithinRange only shows HowTo and returns false for the two HowTo ranges.
  - Scene 20 (BindCharacter ENPC_QUEST_OFFER, "你要跑去哪裡啊") is only the "walked out of the circle" pull-back. It is not the quest talk.
- MEASURED, data/story/scenes/66130.json:
  - The quest script has no Talk gate for ACTOR0 (維蒙德) while the quest is unaccepted (SEQ_0).
  - The only gating hooks are IsAcceptEvent and IsAnnounce. They return true only for SEQ_FINISH and ACTOR1 (莫莫蒂), plus EOBJECT0-3. Everything else returns false.
  - Quest acceptance for 維蒙德 therefore comes from the Quest sheet (Issuer, Level row 3969639), not from the Lua hook.
  - The quest params carry OPENING_EVENT_HANDLER = 1245187 (0x130003). No decoded scene uses it. R10 shows Sapphire running a nested opening scene 30 after acceptance (work/e26/ref/opening.md A11). That scene was already tried live with no effect (docs/original-client-play.md, E26-live1 OPEN list).
- MEASURED, data/story/quests/quests/66130.json: requirements are previousQuests [], class category "所有職業", level 1, acceptChecks [], questLock []. Nothing in the Quest sheet blocks it. The marker the owner saw agrees with this.
- INFERRED: the client Lua never sees an NPC click. Whether Talk is sent is decided by the engine's handler selector. docs/original-client-event-packets.md section 3, point 4 records it: InteractWithHandlerFromSelector 0xb71640 calls handler vfunc +0x658. Bit 2 set means the client starts the event itself and sends no 766 (MEASURED code). What +0x658 returns for a quest or DefaultTalk handler in an intended-use-6 territory is not in any local data (OPEN).

(2) Are 維蒙德 and 莫莫蒂 in 182 on a conditional layer, and are they the same kind of object as the city NPCs that answer Talk?

- MEASURED, data/original-client/npcs/182.json (lines ~794 and ~921) with state/conversion-cache/territories/w1t1/scene/markers.json:
  - 維蒙德 is instance 3969639 and 莫莫蒂 is instance 3969632, both on layer EVT_OP_ONLY_ENPC, layerSets [10].
  - 冒險者指導教官 and the 帕帕斯/博塔爾夫/納納穆克 NPCs are on the same layer.
  - The three "always closed" NPCs are on EVT_OP_ONLY_BOX, layerSets [21].
  - Four NPCs are on QST_OP_AND_PUB_ENPC_001, layerSets [15, 16777217]: 梅梅納魯, 馬爾特爾, 維亞娜, 艾瑟爾伯特. Layer name and sets come from the markers.
- MEASURED, markers.json: festivalId, effectiveFestivalId and effectiveTemporary are all 0/false for these NPCs. There is no festival or temporary gate in the data.
- MEASURED, markers.json nativeData: opening NPCs have the same fields as city NPCs (BaseId, MoveAi 1, WanderingRange 6, EventGroup 0, Behavior 0, trigger null). Across all 1202 EventNPCs, the 33 on OP layers have the same pattern as the other 1169. Both are layout EventNPC placements, so the data shows no difference in object kind.
- MEASURED, handlers (npcs/182.json and 130.json):
  - 維蒙德 has Quest 66130 (issuer) and DefaultTalk 590444.
  - 莫莫蒂 has Quests 66130 (target) and 66104/66105/66106 (issuers).
  - City NPCs such as 維蒙德 1001285 in 130 (a different ENpcBase) have the same handler kinds (Quest, DefaultTalk, SwitchTalk).
- MEASURED: 130 has 18 opening-only markers that the generator skips (counts.skippedByReason in npcs/130.json). The client therefore hides the opening layers in 130 and shows them in 182. The client does pick layers per territory, and it picked correctly in 182. The NPC and its quest marker are visible.
- The layer-set ids ("layerSets raw, not interpreted") are not decoded anywhere in the project. The data cannot say which set the client activates in 182.
- MEASURED, log:
  - The target packet is ClientTrigger 3 with arg 0x3c9267 and type 1 (hex 03000000 67923c00 01000000, log line ~1263). That equals instanceId | 1<<32, the same encoding as the working Talk targets in 130 (event_flow.py NpcTable.resolve_target, line ~331).
  - So the client is selecting the same kind of object.
- MEASURED, log lines ~1275-1415:
  - The player walked to (33.94, 4.10, -151.23). That is about 0.9 m from 維蒙德 at (33.376, 4.1, -151.994).
  - The player stayed there about 3 s and then re-targeted (line ~1415). Still no 766.
  - Range or facing is therefore not the explanation.
- MEASURED, log lines ~3184 and ~3506: 莫莫蒂 (0x3c9260) was clicked after the quest was accepted. The quest was then at seq 255 (log line ~3535 "quest 66130 seq 255"). At seq 255 the quest Lua IsAcceptEvent returns true for ACTOR1. Still no 766. The Quest-state explanation is therefore weak.
- MEASURED: only these 182 targets were ever clicked: 維蒙德, 莫莫蒂, and 0x5f0cec. The id 0x5f0cec is not in the 182 table (6228204, close to the 冒險者指導教官 instance 6229228); it may be one of the 20 unnamed markers the generator skipped. The 3b47ed target in the log is the 130 aetheryte. No DefaultTalk-only NPC, no QST_OP_AND_PUB NPC and no EVT_OP_ONLY_BOX NPC was clicked in 182. That is the gap the test below fills.

(3) How the front builds NPC state and whether 182 differs from 130

- MEASURED, bridge_front.py lines ~836-838: OF_NPC_SPAWN defaults to 0, so no ENpc spawn packets are sent in either territory. The client places ENpcs from its own layout (comment on line ~834, "the client places the standing ENpcs of 130 itself"). NpcTable.visible() (event_flow.py ~316) only feeds the optional server spawn batch and quest-gated spawn. It does not tell the client anything.
- MEASURED, log line 248: "EVENTS flow for territory 182: 13 placed NPCs". Policy for all 13 is 'standing'. Nothing is spawned.
- MEASURED, zone_c.py p_init_zone (line 84): InitZone sends only territory, weather, flags and the position hint. There is no layer-set, festival or quest-layer data in it for any territory. The 182 login InitZone (log line 184) differs from 130 only in the territory word (0xb6). Flags are 0 (INITZONE_FLAG_LOGIN is not set in this session). No other layer packet exists.
- MEASURED: zone_c.py TERRITORY_MAP has 182: 13, the TerritoryType map column, the same as 130.
- MEASURED, log lines 256-272: the one packet-level difference between the 130 and 182 arrivals in this front.
  - On FinishZoning the client sent op 506 "03001300 00000000" (handler 0x130003, 8 bytes).
  - The front's unhandled_start_step (event_flow.py:570) replied EventStart(target = the player, type 15, flags 0, arg 0) plus EventFinish(type 15, result 1).
  - Right after that it sent Conditions byte0 = 0, in the same millisecond.
  - Op 506 is not handled in 130, as a territory sends it only for duty directors.
- MEASURED, docs/original-client-event-packets.md section 2: EventStart consumes a client pending request and sets fw+0x3ce8 = handler, and EventFinish clears it. Both are balanced in this log (6 EventStart, 6 EventFinish).
- REFERENCE only (R10, work/e26/ref/opening.md A8): Kawari starts the opening with EventStart type 15, handler 0x130003, arg 182, then EventPlay scene 0. We send arg 0 and no EventPlay.
- 'travel evopen 0x130003 30' played only scene 30 with params [], so only the onQuestAccepted branch ran. Scenes 0 and 40 (onLogin with a sequence parameter) have never been served to this client. Scene 1 has not either.

(4) TerritoryIntendedUse 6

- MEASURED: data/territories/served-index.json w1t1.siblingUses: 130 -> 0, 182 -> 6. data/original-client/territories-supplement.json labels 6 "opening". That label is INFERRED ("unverified for 6/17/29"). The same entry has fixedTime 1300, bgm 1035, exclusiveType 0 and contentFinderCondition 0.
- MEASURED, data/original-client/travel/territories.json: 182 has mountAllowed false, enableReturn true, enableCompanion false, the same as 130. The only different column in the data is intendedUse.
- REFERENCE: Kawari's ZoneInit comment says transition_territory_filter_key (offset 8) "uses the ambient sound from the TerritoryIntendedUse row" and is otherwise unused. We send 0 there for every territory. Kawari's world code special-cases only Inn for intended use.
- What the TC client does for use 6 beyond starting the Opening handler is not in any local data. The R10 note (INFERRED) says the client sends 506 itself in opening territories. That agrees with the log, where it sent 506 with no server prompt. We send nothing different for use 6.

Op 492

- MEASURED: it is the movement-state bits packet (sent on change, 8 bytes, "u32 flag + u32 id"). See docs/original-client-travel-packets.md lines 59 and 127, and docs/original-client-features.md line 94. It appears 11 times in the 130 log (play-1797087540) as well, always next to UpdatePosition with flags 02/06. In this log it comes only with walking. It is not an interaction attempt and not a Talk substitute.

Space-bar auto-advance

- Only an observation from data: every EventStart has a matching EventFinish in this log, so a plain unmatched start is not visible. The session used several server-initiated starts with no client request (evtalk, evopen). Event state that persisted across zoning and cleared on relog is not explained by any measured data.

HYPOTHESES:
[
 {
  "label": "H1 Opening handler never ran its scenes (strongest)",
  "cause": "On FinishZoning the client starts the territory's Opening handler 0x130003 itself (op 506). We answer EventStart(arg 0) + EventFinish with no EventPlay, so scenes 0/40 never run. Those scenes run the client-side onLogin, EnableEventRange and tutorial setup. The client may treat an intended-use-6 territory's NPC interaction as not ready until that handler has run a scene, so vfunc +0x658 returns not-startable for every handler.",
  "evidence": "INFERRED. MEASURED: log 267-272 shows the instant EventStart+Finish with arg 0. Kawari uses arg 182 and EventPlay scene 0 (REFERENCE). Only scene 30 has been served with evopen. The failure covers both 維蒙德 (unaccepted quest) and 莫莫蒂 (accepted seq 255), so it is not quest-specific. Talk works in 130, where no Opening handler exists.",
  "test": "Fresh character in 182, no test aids. Answer op 506 for 0x130003 with EventStart(type 15, arg 182) + EventPlay scene 0 with params [0] and flags 0x4BAC05 (or scene 40 with params [1]), let the client return, then EventFinish. Then click 維蒙德 and check the front log for op 766. Do this in one session together with the H2 and H3 clicks."
 },
 {
  "label": "H2 Territory-wide vs EVT_OP_ONLY layer only",
  "cause": "Either every NPC in 182 fails to send Talk (event-system state, H1/H4), or only NPCs on EVT_OP_ONLY_* layers fail (a handler-registration issue for opening-only placements).",
  "evidence": "MEASURED: only 維蒙德 (3969639), 莫莫蒂 (3969632) and 0x5f0cec were ever clicked in 182. The four QST_OP_AND_PUB_ENPC_001 NPCs, the three EVT_OP_ONLY_BOX NPCs and the DefaultTalk-only NPCs were never clicked. These layers are the same ones 130 uses for ordinary NPCs, with the same handler kinds.",
  "test": "In one session click, in 182: 梅梅納魯 1001301 at (14.2, 7.0, -83.9, QST_OP_AND_PUB, Quest+DefaultTalk), 冒險者指導教官 1017073 at (31.3, 7.0, -80.3, DefaultTalk only), 尤尤塔吉 1004577 at (9.8, 4.0, -148.2, BOX layer), 帕帕斯 1006023 at (36.1, 8.0, -101.6). Compare which send 766. If the public-layer NPCs send Talk and the OP-only ones do not, the cause is in the opening-only handlers. If none send, it is territory state."
 },
 {
  "label": "H3 EventStart argument or flags differ from Kawari",
  "cause": "The EventStart we send for 0x130003 has arg 0. Kawari's reference has arg = territory 182, and the client may need it for the handler's own state.",
  "evidence": "MEASURED: log 267 hex ends 03001300 0f000000 with arg 0. REFERENCE only: work/e26/ref/opening.md A8 (Kawari event_start.rs:32,95-98, arg 182). The earlier evopen test also used arg 0.",
  "test": "Cheap variant of the H1 test: send arg 182 in EventStart and compare against arg 0 with the same scene 0 play. A single changed variable per run."
 },
 {
  "label": "H4 Stale or mismatched client event state",
  "cause": "The immediate Start+Finish, or the later server-initiated starts (evtalk with no client request, evopen), leave a client event slot or Condition set. That explains the space-bar auto-advance that persisted across zoning, and may also block interaction.",
  "evidence": "MEASURED: log 267-272 and the evtalk/evopen starts at 2504, 3267, 3533, 5264. The first click failed before any test aid (log 1263, 1415), so the aids cannot be the original cause of the missing Talk. The aids may be the cause of the space-bar state.",
  "test": "Run a session with no test aids at all: log in to 182, click only, do not use evtalk or evopen. Then run the H1 session with the same rule. The space-bar symptom needs its own clean run with only the real flow."
 },
 {
  "label": "H5 Unknown engine rule for intended-use-6 territories (OPEN)",
  "cause": "The client's handler selector or a territory flag for TerritoryIntendedUse 6 may refuse Talk for reasons not in any local sheet. The vfunc +0x658 result for these handlers is not decoded.",
  "evidence": "INFERRED. The use-6 label itself is INFERRED (territories-supplement.json). No local data lists what the engine does for use 6. The decoded Lua, the Quest sheet and the placement data all show no gate (see findings 1 and 2).",
  "test": "Static: read vfunc +0x658 for the Quest and DefaultTalk handler classes in the read-only exe (docs/original-client-event-packets.md section 8 check 1 style) and look for a territory-use or opening-handler-state test. This does not need the game. Run it only if H1 to H4 give no change."
 }
]