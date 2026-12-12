# qb-entry-ct9003: answer the quest-battle prompt's ClientTrigger 0x232b (9003) so the Yes/No window opens

Spec only. Written 2026-12-13 against the working tree at HEAD 740b4dbb. Nothing was built, run, installed or played, and no listener was opened. The only programs run were static readers on the local exe copy `work/original-client-study/ffxiv_dx11.exe` (capstone disassembly, never executed) and the project's sheet reader on the installed TC EXD (read-only). The scratch scripts are in the session scratchpad, not the repo.

Labels:
- MEASURED-live (file:line): seen in an owner session log.
- MEASURED-static (address): read from the bytes of the local exe copy (sha256 d0a0673b…1ead10, the same build as R10 `modules/native_index/README.zh-TW.md:5`). It shows what the code does, not what the client showed.
- MEASURED-local: read from the TC sheets or a project data file.
- REF: the R10 reference folder, Kawari or Sapphire. These are clues only.
- INFERRED: reasoning from the above.
- OPEN: needs the client.

Nothing below is a claim about client behaviour.

## 0. Decision in one paragraph

CT 0x232b is the client's generic "server-confirmed request" command. `YesNoQuestBattle` (the quest Lua call in every 2.0 battle prompt) sends it as `[slot, 10, questBattleId, 1]` and then **yields the Lua scene**. The client opens the Yes/No window (Addon 102421 「要開始「〔…〕」的戰鬥嗎？…」 / 102422 「是」 / 102423 「否」) only when the server sends a reply to that slot. The reply must:
- carry the request type 10,
- carry params `[questBattleId, dialogFlag]`,
- arrive while the quest's event is still the client's current event.

Two server carriers reach the same client function. ActorControlSelf category 925 is the default here; the IPC family 748/206/845 is the alternative. The front adds one new module, `qb_prompt.py`, which:
- answers CT 9003 for an open quest-battle-prompt session,
- asks the rules first with a side-effect-free `battle-check`, so an entry that cannot be served is known before Yes. This closes E27 review S1 up front.
- keeps a watchdog for prompts it could not answer.

What happens after Yes is unchanged: `battle-enter` goes to the modes prompt, aid-win and instance. S3, S5 and S7 are fixed in the same change.

## 1. Evidence

### 1.1 Live (session 3, log `work/original-client-run/logs/play-1797112684-front.log`)

| # | Fact | Where |
|---|---|---|
| L1 | Stele click: Talk 766 `94453e00 01000000 1f020100 000018c3` (target 0x3e4594 type 1, handler 0x1021f = 66079), EventStart type 1 arg 0 `94453e00 01000000 1f020100 01000000`, EventPlay scene 3 | F54707-F54713 (live3.md:80) |
| L2 | 2.26 s later the client sends op 119 (32 B) `2b230000 00000000 0a000000 23000000 01000000 00000000 0000000000000000`: CT 0x232b, p1 0, p2 10, p3 35, p4 1, +0x14 0, target 0 | F54781-F54782 |
| L3 | No other client event traffic for 31 s. The owner saw only the SystemTalk pages, no Yes/No, then the lock. | live3.md:81-82 |
| L4 | A zone change interrupts the scene: op 710 `1f020100 0300 38 02 00000000 00000000`, so scene 3 gets status 0x38 | F55756-F55757 |
| L5 | Unlock recipe: EventStart `94453e00 00000000 1f020100 01000000` (target type 0) + EventPlay scene 1 → client op 710 scene 1 status 0x39 at once → EventFinish `1f020100 01000000 …` + Conditions 792 byte0 0. The owner could move again. | F59742-F59753 |
| L6 | Yes/No answers of other windows use the event-return family: Esc [0] / accept [1] on offers (op 486), and hand-over cancel op 710 flag 0x02 / confirm op 702 | live3.md:59-62, 142 |

### 1.2 Static (local exe; every address re-read in this session)

| # | Fact | Address |
|---|---|---|
| S1 | Lua name `YesNoQuestBattle` → callback 0x140c6ff30. GetQuestBattleProgress → 0x140c6fa80. | R10 `modules/native_index/data/lua_native_bindings.jsonl.gz` (REF index); callback bytes read locally |
| S2 | The callback reads Lua arg 1 (the quest object → its QuestEventHandler) and arg 2 (QB id → esi). Optional arg 3 is a bool (bpl, default 0). Optional arg 4 is a bool (dil, default 1). | 0x140c6ff4c-0x140c6ffcc |
| S3 | If arg 3 is true: `0x1408028c0(module, handler+0x338, 11, qb, arg4)`. Else, if module 0x142946bc0 is set and its +8 word ≠ 0: a local dialog `0x140c6f010(handler, qb, 1)` with no packet (meaning OPEN). Else: `0x1408028c0(module, handler+0x338, 10, qb, arg4)`. Every branch then calls 0x1405bef10(L, 0), the Lua yield. | 0x140c6ffe1-0x140c7005a |
| S4 | `0x1408028c0` = `slot = 0x140802c40(module, cb)`, then `ExecuteCommand(0x232b, slot, kind, qb, arg4)` (GameMain.ExecuteCommand 0x140a6ed60, REF name). It is generic: 14 callers (e.g. 0x1409ca7d0, 0x14103b510, 0x141b6b8a0…). Kawari lists 9003 as "OpenUnk1 … Mogpendium or Retainer Bell" (REF `modules/tw_protocol/source/kawari/core/src/ipc/zone/client/client_trigger.rs:737`). | 0x1408028c0-0x1408028ec |
| S5 | `0x140802c40` stores the callback pointer in the first empty slot of the module's vector and returns its index. **p1 is that index**, so it is 0 only when no other request is pending. The reply must echo it. | 0x140802c40-0x140802dd5 |
| S6 | Reply consumer `0x140802de0(module, slot, value, params*, count)`: takes `slots[slot]`, clears it, tail-calls `cb->vf[1](value, params, count)`. `0x140802e20(module, slot, value)` is the same with four zero params and is called only by client code (0x14103b6b0). | 0x140802de0, 0x140802e20 |
| S7 | Carrier A: ActorControl handler 0xa73d80 category **925** (jump table 0xa811a4, index = category, no base). The case calls 0x140802de0 with slot = p1, value = p2, params = [p3, p4, p5, p6], count 4, when module 0x142929370 exists. ActorControl 921, ActorControlSelf 522 and ActorControlTarget 791 all enter 0xa73d80 (duty_director.py:25, MEASURED-static earlier). Argument order p1→r8, p2→r9, p3..p6→stack args 1..4 is consistent with the categories already used live (ACS 100, 203). | 0x140a7d696-0x140a7d6f4; prologue 0x140a73dae-0x140a73e54 |
| S8 | Carrier B: main dispatch case 0x17c3426 for server opcodes **748** (slot 382), **206** (383) and **845** (384) (`data/original-client/opcodes-tc-7.3.json:931, 5123, 5929`). It calls 0x140802de0 with slot = payload+0 u32, value = +4 u32, count = +8 u8, params = +0xc u32[]. The recorded payload size is null for all three, so capacity per opcode is OPEN. | 0x1417c3426-0x1417c3454 |
| S9 | The quest handler's +0x338 callback object has vtable 0x142078328, written at 0x140c65013; vf[1] = 0x140c6fea0. vf[1] does nothing unless `EventFramework current handler == this quest handler`. 0x140b6da80 reads the top of the event queue +0x3c60/+0x3c68/+0x3c70, or +0x3c88 when the queue is empty, so the reply must come after EventStart and before EventFinish. Then:
- value 10 → `0x140c6f010(handler, params[0], (u8)params[1])`
- value 11 → `0x140c6f540(handler, params[0], (u8)params[1], (u8)params[2])`
- any other value is ignored | 0x140c6fea0-0x140c6ff1b |
| S10 | `0x140c6f010` (kind 10): if flag byte == 0xFF, it calls `handler->vf[0x2a0](0, 3)` (vtable 0x142077a48, vf 0x140c67c70) and opens no window. Otherwise it builds the format args from:
- the quest Title (QuestEventHandler +0x348),
- the QB id,
- a value looked up from sheet 0x347 row qb → sheet 0x1dc (+0x5e == qb → +0x62).

Then it opens the window `0x140c6fc70(handler, Addon 102421, args, Addon 102422, Addon 102423, 3, flag, 0)`. Kind 11 (0x140c6f540) is the same with Addon 102424/102425/102426. Its params[0] goes through sheet lookup 0x1407f94d0 (+0x8a). | 0x140c6f03f-0x140c6f41e, 0x140c6f571-0x140c6f95d |
| S11 | `0x140c6fc70` with flag == 0 first sends `ExecuteCommand(0x337 = CT 823, 0, 0, 0, 0)`, then shows the window through 0x1416b7260. With flag ≠ 0 it shows the window through EventFramework 0x140b71310 + 0x140b6e1e0. Both paths open the same three strings; which one the original uses is OPEN. | 0x140c6fc8a-0x140c6fcf5, 0x140c6fcfa-0x140c6fe7b |
| S12 | `vf[0x2a0](0, 3)` (the 0xFF path) runs client-side entry checks with LogMessage 7784 「跨界組隊或是團隊加入狀態下無法進行該操作。」, 3718 「在組隊狀態下或處於大地使者和能工巧匠職業時無法進入任務戰場。」 and 3722 「任務中無法進入任務戰場。」. The same vf with r8b = 4 sends CT 823 with p1 = byte1, p2 = byte2 of its third argument. So 0xFF is **not proven to be a clean refusal**, and CT 823 is a candidate carrier of the menu answer. | 0x140c67c70-0x140c67df9 |
| S13 | Scene 3 of 66079 is `SystemTalk(_30); SystemTalk(_31); if not IsHowTo(79) then HowTo(79) end; return quest:YesNoQuestBattle(QUESTBATTLE0)`. The scene returns the call's single result. The `{"result": 8}` in data/story/scenes/66079.json is a decoder artefact. | luac `D:/Download/nj4h96/raw/luac/ffxiv/0b0000/d01fa5cd_0_0000003d2600.luac` FUNC 0.0.3, instructions 26-29 (decoded with tools/story/luab_decode.py) |

### 1.3 Local sheets

- Addon 102421 / 102424 「要開始「〔…〕」的戰鬥嗎？\n\n※此任務是等級同步任務，\n　超過上限時會自動調整為：\n　等級：〔…〕〔…〕」; 102422 / 102425 「是」; 102423 / 102426 「否」 (`素材提取/named_tables/exd/Addon_0_tc.exd`).
- QuestBattle 35 → quest 66079, TerritoryType 252 (e0038), LevelSync 9, TimeLimit 30 (`data/original-client/quest-battles/35.json`).

### 1.4 What this resolves and what stays OPEN

- p2 10 is the request type for a plain `YesNoQuestBattle(qb)` call. It is 11 when the Lua passes `true` as the extra argument (MEASURED-static S3). In 2.0 that happens only in 70057, 70058 and 70127 (MEASURED-local, data/story/scenes).
- The reply packet is resolved to two carriers (S7, S8). Whether the client shows the window from our reply is OPEN (first live line).
- OPEN: the Yes/No return shape. INFERRED: EventReturn op 710 scene 3 `[1]` for Yes and `[0]` for No. R10 also says the scene keeps "the first value of YesNoQuestBattle" (REF, `modules/quest_execution/README.zh-TW.md:28`).
- OPEN: whether CT 823 also arrives (S11, S12).
- OPEN: the dialog flag the original uses (0 or non-zero).
- OPEN: the meaning of p4 and of module 0x142946bc0.

## 2. Packets

### 2.1 Client → server (MEASURED-live layout, L2; field meaning MEASURED-static S2-S5)

ClientTrigger op 119, 32 B:

| off | type | value 66079 | meaning |
|---|---|---|---|
| 0 | u16 | 0x232b | command |
| 4 | u32 | 0 | p1 = request slot (S5). Echo it. |
| 8 | u32 | 10 | p2 = request kind: 10 YesNoQuestBattle, 11 YesNoQuestBattle(…, true). Other values come from other callers (retainer bell, Mogpendium…): log them, do not answer. |
| 0xc | u32 | 35 | p3 = QuestBattle id (Lua arg 2) |
| 0x10 | u32 | 1 | p4 = Lua arg 4 bool, default 1 (meaning OPEN) |
| 0x14 | u32 | 0 | unused here |
| 0x18 | u64 | 0 | target (none) |

Follow-ups the front must accept:
- **CT 823** (0x337): p1..p4 0 with dialog flag 0 (S11), or p1/p2 = menu bytes (S12). Log it raw. In the default it changes nothing.
- **EventReturn** op 710 (or the 486 family) for handler 0x10000|qid, scene = the prompt scene. It is handled by the existing `SceneRun.on_return` branch `role == 'quest-battle-prompt'` (scene_flow.py:238-247).
- Status bytes 0x38/0x39 (interrupted, L4/L5) end the session without a rules op (existing, test_station_flow.py:458-460).

### 2.2 Server → client: the reply

The reply is sent only while the session's EventStart is current (S9): after EventStart and the prompt EventPlay, and before any EventFinish of that handler.

**Variant A (default, `reply=acs925`)**: ActorControlSelf op 522, 32 B, built by `duty_director.p_acs(925, slot, kind, qb, flag, 0, 0)`:

| off | u16/u32 | value | meaning |
|---|---|---|---|
| 0 | u16 | 925 | category (S7) |
| 4 | u32 | slot | echo of CT p1 (S5, S6) |
| 8 | u32 | kind | echo of CT p2: 10 or 11 (S9 dispatch) |
| 0xc | u32 | qb | params[0] = CT p3 (S10: name and level lookup) |
| 0x10 | u32 | flag | params[1] low byte = dialog flag (§3 `dialog=`): default 1 |
| 0x14 | u32 | 0 | params[2]: kind 11 uses its low byte (S9). Default 0. |
| 0x18 | u32 | 0 | params[3] |
| 0x1c | u32 | 0 | pad |

Source actor = the player (as for ACS 100). INFERRED: the ACS→0xa73d80 argument order (S7). If ACS is ignored live, the same args can go as AC 921 from the player actor (docs/original-client-travel-packets.md:102 rule); that is token `reply=ac921`.

**Variant B (`reply=ipc748` | `ipc206` | `ipc845`)**: a dedicated opcode with this payload (S8):

| off | type | value |
|---|---|---|
| 0 | u32 | slot |
| 4 | u32 | kind |
| 8 | u8 | count = 2 (3 for kind 11) |
| 9 | 3 B | 0 |
| 0xc | u32[count] | qb, flag[, p2] |

The payload is padded to 32 B. INFERRED: the per-opcode frame size is unrecorded, and the client reads only `count` params. Slot order suggests that 748 is the smallest family member (INFERRED, from the EventResume family ordering in event_packets.py:60-61).

**Refusal** (rules `battle-check` refused, §4). The token `refuse=` selects the variant:
- `dialog` (default): send the normal reply anyway. The Yes then gets today's measured refusal path: `battle-enter` refused → EventFinish result 0 (test_station_flow.py:446-451), plus a SystemLogMessage line naming the reason. Every packet after the window is on a path that has already been measured, so nothing new is left yielded.
- `ff`: reply with flag 0xFF. This takes the client's own entry-check path (S12, effect INFERRED). It may print 3718/3722/7784 or behave in a way not yet seen.
- `finish`: no reply. The watchdog unlock (§2.3) runs at once.

### 2.3 Watchdog unlock (the "event abort" recipe)

The watchdog is used only when the front does not reply:
- unknown kind,
- no matching session,
- `refuse=finish`,
- switch off while the scene is yielded.

It is also used when a zone change or travel is about to happen while a prompt session is open (live3.md:87).

Steps:
1. EventFinish(handler, the session's ev_type, result 0, the session's arg). This is the existing `EventFlow._finish`.
2. If the client returns no EventReturn within `UNLOCK_CHECK_S` (2 s), use the MEASURED-live recipe L5: EventStart(handler, target = the session target with type 0, ev_type, arg) + EventPlay(handler, scene 1, flags 0). Then, on the client's 0x39 return or after 2 s more, send EventFinish + Conditions 792 byte0 0.

Variant `unlock=recipe` skips step 1 (the measured sequence only). Bare EventFinish while the Lua is yielded is INFERRED. The L5 sequence is MEASURED-live, but only after a status-0x38 interrupt.

## 3. Front: `work/original-client-run/qb_prompt.py` (new) and hooks

Switch: `OF_QB_PROMPT=1`. It is read on every call and is off by default. Off means every hook returns before logging or sending, so the bytes are identical to today's. Tokens are read from `OF_QB_PROMPT_WIRE` (comma list; unknown words are logged once and ignored):

| token | values | default | evidence |
|---|---|---|---|
| `reply=` | `acs925`, `ac921`, `ipc748`, `ipc206`, `ipc845` | `acs925` | S7 / S8, INFERRED choice |
| `dialog=` | `1`, `0` | `1`: no extra client CT, and the same value the client's own local path passes (S3) | S11 INFERRED |
| `refuse=` | `dialog`, `ff`, `finish` | `dialog` | §2.2 |
| `unlock=` | `finish-then-recipe`, `recipe` | `finish-then-recipe` | §2.3 |
| `yes=` | `return`, `ct823` | `return` (EventReturn [1] = Yes) | `ct823`: CT 823 with p1 ≠ 0 also counts as Yes when no EventReturn follows within 3 s (S12, INFERRED) |
| `check=` | `rules`, `none` | `rules` | `none` replies at once without asking the rules |

Functions:
- `on(env=None) -> bool`: `OF_QB_PROMPT == '1'`.
- `on_client_trigger(b, p) -> bool`: the hook. It is called first in bridge_front's `if op == e3.C_TRIGGER:` block, one line: `if qbp is not None and qbp.on_client_trigger(self, p): return` placed before `self._travel_trigger(p)` (bridge_front.py:713). It returns True only for cmd 0x232b with kind 10/11 while on.
- `find_prompt(flow, qb) -> Session|None`: the open session in `flow.open` (event_flow.py:661) whose `ctx['run']` is a SceneRun with `run.cur` scene role `quest-battle-prompt` and `startsQuestBattle.questBattleId == qb`. If there is none, it returns the newest open Quest session whose `ctx['quest']` has any interaction with that battle (logged `matched by quest`).
- `reply_packet(slot, kind, qb, flag, p2=0) -> (name, opcode, payload)`, per token `reply=`.
- `on_rules(b, m)`: hook for `quest-result {op:'battle-check'}` in bridge_front `r_quest_result` (bridge_front.py:2446). It sends the reply, or applies the refusal policy, and records the reason on the session.
- `before_zone(b, why)`: hook at the top of the zone-change path (`zone_change` and the TEST AID travel). If a prompt session is open (`ctx['qbPrompt']` set), it runs the §2.3 unlock and logs `QB PROMPT closed before zone change (<why>)`.
- `expire(b, now)`: called from the existing `evflow.expire` tick. It drives the §2.3 timers and the `yes=ct823` timer.

Session state, kept in `s.ctx['qbPrompt']`: `{slot, kind, qb, p4, phase, t0, reason}`.

Log lines (prefix `QB PROMPT`, one per transition): `CT 9003 slot %d kind %d qb %d p4 %d -> session %#x scene %d`, `check -> %s`, `reply %s %s`, `CT 823 %s`, `return scene %d status %#x params %s`, `unlock step %d`.

Hooks in event_flow.py: none. The existing Yes path is reused:
- `SceneRun.on_return` emits `battle-enter`;
- `station_flow.rewrite_rules` adds eobj/instance (station_flow.py:526-533).

The prompt is played today only for allow-listed quests and instance-binding quests (`station_flow.battle_quest`, station_flow.py:177-179). This capability changes nothing there; widening it to all 99 quests is §6.

## 4. Rules host (.NET) additions

1. **quest-op `battle-check`** `{questId, questBattleId, seq, npc, eobj, instance, kind}`.
   - QuestHost.cs dispatches it to the new method `StationTrial.BattleCheck(...)` with the same arguments as `BattleEnter`. It runs the same shared checks (StationTrial.cs:71-82) and changes no state.
   - Answer: `quest-result {op:'battle-check', accepted, reason, questId, questBattleId}`. It is never applied to the quest log.
   - By mode:
     - `prompt`: refused `quest-battle-entry-not-served` (the refusal policy then still shows the window under `refuse=dialog`).
     - `aid-win`: accepted when `PassPromptPossible(step, npc, eobj)`.
     - `instance`: `QuestBattleInstanceHost.Check(...)` = every refusal of `Enter` (QuestBattleInstanceHost.cs:122-138) without `EnterWorld`, plus the new pass check below.
   - Off (`BattleMode` null): `unknown-op` (front: refusal policy).
2. **S1 fix.** Add `QuestBattleInstanceHost.PromptPassable(QuestDef q, QuestStepDef step, int npc, int eobj)`, mirroring `PassPrompt` (QuestBattleInstanceHost.cs:217-229) without calling runs: talk + npc, interact-eobj + eobj, or talk + eobj with one target NPC. Otherwise refuse `prompt-step-not-passable`. Call it in `Check` and at the start of `Enter`. In `Result("won")`, if `PassPrompt` is still refused (data changed in between), emit `quest-battle-state {phase:'lost', outcome:'prompt-step-refused'}` instead of a won state with an unchanged log.
3. **S3 fix** (Program.cs:2195-2197): read `career.TownLocation` before `fields.Leave`. If it is null, return `quest-battle-no-launch` while the character is still present.
   - *Correction (E28 build-2, checked against the code):* `fields.Leave` persists the current position as the town location (FieldWorld.cs:706-713, `Persist` when the destination is null), so the launch point must still be read **after** `Leave`; the value read before it is only the null check and the fallback. Implemented that way.
4. **S5 fix** (bridge_front `r_quest_battle_enter`, bridge_front.py:2461; qb_front.py:79-82): when the front is not in instance mode (`qbf is None` or `not qbf.on()`), send `quest-battle-op {op:'leave', mode:'front-off'}` and log it, exactly as the "no duty lane" branch does.
5. **S7 fix** (station_flow.instance_quests / apply): add `quest-battles/instance-bindings.json` field `waive: false` (or a `notWaived` list) for 65856 until its seq 3 has a scene. The waiver for the quest-battle capability is skipped for such quests and logged.
6. ~~No change to `QuestCatalog.FrontServedCapabilities` / `event_flow.SUPPORTED_CAPABILITIES`.~~ *Correction (E28 build-2):* the stage requires the capability gate bump on both ends. `quest-battle` is added to both lists (tools/claude/check_capabilities.py passes), but it is served only while `OF_QB_PROMPT=1` + `OF_QUEST_BATTLE=instance` + `OF_DUTY=1` (`QuestBattlePrompt.On` / `qb_prompt.capability_on`) and, because the lists are global, **per quest** only when the quest's battle is in `instance-bindings.json`, not `waive: false`, and passes the enemy gate (`QuestCatalog.ServedFor` / `event_flow.unsupported_capabilities` -> `qb_prompt.quest_served`). `Reachable()` uses the per-quest rule, so the skill lock is unchanged for every quest whose battle is not served.

## 5. Quest-definition fields

- Scene map (`data/original-client/quests/scenes/<id>.json`, generator `work/lane-scenes/build_scenes.py`). For each scene with `startsQuestBattle`, add `requestKind` = 11 when the decoded `YesNoQuestBattle` call has an extra argument `true`, else 10 (source data/story/scenes/<id>.json `steps[].args`, client-lua-static). If the field is missing, the front accepts 10 and 11 and logs the kind.
- instance-bindings.json battle entry: optional `promptScene` (int), `requestKind` (10/11) and `waive` (bool, §4.5). The loader (QuestBattleInstanceHost.cs:20-45) ignores unknown fields today; add the three as optional with defaults null / 10 / true.
- Station allow-list (`data/original-client/quests/station-trial.json`): unchanged.

## 6. State machine (front, per prompt session)

```
IDLE --Talk 766 / eobj route--> PLAYING (EventStart + EventPlay prompt scene; SceneRun.cur = prompt scene)
PLAYING --CT 9003 kind 10/11, session found--> CHECKING (rules battle-check sent; check=none -> REPLIED at once)
PLAYING --CT 9003, no session / unknown kind--> log only (unknown kind) | UNLOCKING (no session but an open quest-battle handler)
CHECKING --check accepted--> REPLIED (reply flag=dialog)
CHECKING --check refused--> refuse=dialog: REPLIED (reason kept) | refuse=ff: REPLIED(0xFF) | refuse=finish: UNLOCKING
CHECKING --no answer in RULES_WAIT_S--> treat as refused (reason rules-timeout)
REPLIED --EventReturn prompt scene [1] (yes=return)--> existing SceneRun Yes: battle-enter -> mode answer (instance zone-in / aid-win / refusal EventFinish 0)
REPLIED --EventReturn [0] or [] --> existing: EventFinish, no op
REPLIED --status 0x38/0x39--> existing: session finished, no op
REPLIED --CT 823--> logged; yes=ct823 and p1 != 0 and no EventReturn in 3 s -> as Yes
REPLIED --no return for PROMPT_HARD_LIMIT_S (600 s)--> UNLOCKING (log OPEN timeout policy)
any --zone change / TEST AID travel--> UNLOCKING first, then the zone change
UNLOCKING --step 1 EventFinish; step 2 L5 recipe if no return--> IDLE (quest unchanged)
```

Invariants (tests):
- At most one reply per (session, slot).
- No reply after an EventFinish of the handler.
- The quest log changes only through the existing `battle-enter` answer.

## 7. Offline tests (engineering only; none proves client behaviour)

Python `work/original-client-run/test_qb_prompt.py`. It uses the test_station_flow.py harness (`bridge()`, `talk()`, `ret()`, `answer()`, fake `c.sent` / `link.msgs`, temp save dir, no sockets) and checks:

1. Off (`OF_QB_PROMPT` unset, `0`, `yes`): CT 9003 is handled exactly as today (logged by nothing new, no packet, no rules message). The bytes of `c.sent` equal a run with the module removed (qbp = None).
2. Decoding: the live payload L2 (`2b230000…01000000…`) decodes to slot 0, kind 10, qb 35, p4 1. Kinds 9 and 12 are logged and not answered.
3. 66079 path (env SCENES_NEW, QUEST_EOBJ, QUEST_BATTLE=aid-win, QB_PROMPT=1):
   - talk on the stele → EventStart + EventPlay 3;
   - CT 9003 → exactly one rules `quest-op battle-check {66079, 35, seq 1, eobj 2001582, instance 4081044, kind 10}`;
   - accepted answer → exactly one ActorControlSelf `p_acs(925, 0, 10, 35, 1, 0, 0)` (32 B, check every byte);
   - no EventFinish yet;
   - then `ret(…, 3, [1])` → today's `battle-enter`.
4. The slot is echoed: CT p1 = 3 gives ACS p1 = 3.
5. Kind 11 (synthetic 70127 session with `requestKind` 11) → ACS p2 = 11, p3 = qb, p4 = flag, p5 = 0.
6. Each `reply=` token gives the opcode and payload of §2.2: 748/206/845 have count 2 at +8 and params at +0xc, 32 B. `ac921` is AC 921 from the player. `dialog=0` → flag 0.
7. Refusal per token (rules answer `accepted:false reason quest-battle-entry-not-served`):
   - `dialog`: reply sent; then `[1]` → EventFinish result 0 and a SystemLogMessage line;
   - `ff`: flag 0xFF;
   - `finish`: no reply, EventFinish at once, and after the fake clock passes 2 s with no return, the L5 sequence (EventStart type 0 target, EventPlay scene 1, then EventFinish + Conditions 792 byte0 0), matching F59742-F59753 byte for byte except the timestamps.
8. No session (CT 9003 with no open event) → logged, no packet. With an open quest handler whose scene is not a prompt → no reply.
9. Rules silent beyond RULES_WAIT_S → refusal policy with reason `rules-timeout`.
10. Zone change while REPLIED → unlock before `zone_change` (order checked in `c.sent`).
11. CT 823 is logged. `yes=ct823` with p1 1 and no return in 3 s → `battle-enter` once. A later EventReturn does not send a second one.
12. No reply after EventFinish: CT 9003 arriving after the session finished → no ACS 925.

.NET: extend `StationTrial.Checks` (and `QuestBattleInstanceChecks` if present):
- `battle-check` in each mode (off → unknown-op; prompt → not served; aid-win → accepted only for a passable step; instance → each Enter refusal reason, plus `prompt-step-not-passable` for a step type that cannot be passed).
- The quest log and world are byte-identical after every `battle-check`.
- S1: Result(won) with an unpassable prompt → state phase lost outcome prompt-step-refused.
- S3: a null TownLocation → refused, and `fields.Present` is still true.
- S7: 65856 is not waived with `waive:false`.

Data check:
- For each of the 99 quests below, the scene map has a prompt scene whose `startsQuestBattle.questBattleId` equals the data/story/scenes define value.
- `requestKind` matches the Lua argument count (96 × 10, 3 × 11).

Run (implementer): `sh work/e14/run-suites.sh work/e28/w-qb-entry fast`, and rebuild with `sh work/original-front-build.sh`. Spawn sources are unchanged, so `check_enemy_names.py` is needed only when a battle is converted into instance-bindings.json.

## 8. Play-Trial.cmd and live checklist

The front and rules both need the variables.

Proposed Play-Trial lines (each switch can be turned off with one line):
- `set OF_QB_PROMPT=1`. Default tokens; no `OF_QB_PROMPT_WIRE` line is needed.
- `OF_QUEST_BATTLE`: Play-Trial has none today. Without one the rules answer `unknown-op` and the default policy still opens the window, so the prompt is measurable. The decision on `instance` belongs to the instance-mode capability: it needs `OF_DUTY=1`, `OF_DUTY_WIRE=spawnid,acs-late` and converted battles, and is out of this spec.
  - *Correction (E28 build-2, checked against the code):* `OF_QB_PROMPT` alone does **not** make the prompt measurable. Without `OF_QUEST_BATTLE`, `station_flow.route_quest_eobj` ends the 66079 click before the prompt scene (station_flow.py:515) and `event_flow.scene_interaction` never returns an interaction with a `startsQuestBattle` scene (event_flow.py:378), so no prompt scene is played and no CT 9003 is sent. Play-Trial.cmd therefore sets `OF_QB_PROMPT=1 OF_QUEST_BATTLE=instance OF_DUTY=1 OF_DUTY_WIRE=spawnid,acs-late`; the first measurable prompt is 66086 (NPC 穿袍子的少女, QB37), see work/e28/live-checklist.md Q1.
- Play-Original.cmd: unchanged.

Proposed entries for `work/e28/live-checklist.md`. The coordinator writes them; this file may not be edited by this writer.
- `qb-entry-ct9003 (INFERRED reply ACS 925): at a quest-battle prompt (66079 stele first) check that the Yes/No window 「要開始「…」的戰鬥嗎？」 appears after the system text; front log `QB PROMPT reply acs925`; if no window, set OF_QB_PROMPT_WIRE=reply=ipc748 (then ipc206, ipc845, ac921).`
- `qb-entry-ct9003 dialog flag (INFERRED 1): note whether CT 823 appears in the log and whether the window looks normal; alternative OF_QB_PROMPT_WIRE=dialog=0.`
- `qb-entry-ct9003 Yes shape (INFERRED EventReturn [1]): press 是 and record the raw op 710/486 params and any CT 823; if Yes is not recognised, set OF_QB_PROMPT_WIRE=yes=ct823.`
- `qb-entry-ct9003 refusal (INFERRED refuse=dialog): with the battle not served, press 是 and check that the window closes, a system line appears and the player can move; alternatives OF_QB_PROMPT_WIRE=refuse=ff or refuse=finish.`
- `qb-entry-ct9003 unlock (MEASURED-live recipe, EventFinish first INFERRED): trigger a zone change during the window (TEST AID travel) and check the player is free afterwards; alternative OF_QB_PROMPT_WIRE=unlock=recipe.`
- `qb-entry-ct9003 No: press 否 and check the player is free and the quest is unchanged (journal step text).`

## 9. Quests this unblocks

Basis: work/e27/lanes/arr-quest-status-v2.json. 99 quests carry the closed token `quest-battle`; 24 of them have it as their only closed token. Every one of the 99 has a `YesNoQuestBattle` scene (MEASURED-local data/story/scenes).

This capability removes the **entry lock only**. A quest becomes completable only when:
- its battle is served after Yes (instance mode, plus the battle converted from its qb lane into instance-bindings.json, plus the enemy gate decision on blk-qb-enemies data-level `bound` rows);
- its other closed tokens are served.

The definition source "e25d" means the quest's definition is already in data/original-client/quests/definitions-e25d.json (main tree; v2 lane null). The QB lane is the qb-1..4 FINAL lane holding the battle (QB26 → qb-1, QB52 → qb-3 per the manifest); "main" means the battle file is already in data/original-client/quest-battles/ (QB 5060/5061/5063).

### 9.1 Sole blocker (24)

| quest | name | Lv | QB | definition | QB lane |
|---|---|---|---|---|---|
| 65624 | 大鬥將的末路 | 50 | 101 | gap-data-6 | qb-4 |
| 65665 | 牢獄之影 | 9 | 15 | gap-data-3 | qb-1 (in instance-bindings) |
| 65697 | 蕾亞的遺物 | 14 | 14 | gap-data-2 | qb-1 |
| 65854 | 突破阻隔 | 25 | 27 | job-WAR | qb-2 |
| 65872 | 銅刃之中的正義 | 14 | 39 | gap-order-4 | qb-2 |
| 65888 | 射向深淵的光 | 25 | 42 | gap-data-3 | qb-2 |
| 65992 | 策劃戰術的關鍵 | 10 | 50 | e25d | qb-2 |
| 65997 | 巴術最高級命題的證明 | 30 | 53 | job-SCH | qb-3 |
| 66005 | 背叛的代價 | 9 | 29 | gap-data-2 | qb-2 (in instance-bindings) |
| 66080 | 雨燕塔殖民地的黑暗 | 14 | 36 | e25d | qb-2 |
| 66086 | 大霸王樹下 | 4 | 37 | gap-data-1 | qb-2 (in instance-bindings) |
| 66103 | 拳聖 | 30 | 33, 34 (two prompts) | job-MNK | qb-2 |
| 66216 | 前行之路（雙蛇黨） | 20 | 46 (scenes 5, 6) | gap-order-4 | qb-2 |
| 66217 | 前行之路（黑渦團） | 20 | 48 (scenes 5, 6) | e25d | qb-2 |
| 66218 | 前行之路（不滅隊） | 20 | 47 (scenes 5, 13) | gap-data-1 | qb-2 |
| 66260 | 克拉克希奧的決心 | 22 | 57 | gap-data-2 | qb-3 |
| 66347 | 憤怒的風車看守人 | 30 | 59 | e25d (in playable.json) | qb-3 |
| 66448 | 異端審問 | 38 | 60 (scenes 4, 18) | gap-data-5 | qb-3 |
| 66519 | 重振旗鼓 | 44 | 62 (scenes 3, 14) | gap-data-6 | qb-3 |
| 66590 | 頂級戰士 | 50 | 67 | job-WAR | qb-3 |
| 66633 | 被遺忘的學問 | 30 | 83 | job-SCH | qb-4 |
| 66635 | 現實化的怨恨 | 40 | 84 | job-SCH | qb-4 |
| 66638 | 新時代的學者 | 50 | 85 | job-SCH | qb-4 |
| 66992 | 絕不倒下 | 50 | 89 | gap-data-4 | qb-4 |

### 9.2 Also blocked by other closed tokens (75)

Format: quest QB [definition / QB lane]; other tokens.

- **eobj-interact.**
  - 65604 QB6 [e25d / qb-1]
  - 65606 QB5 [job-BRD / qb-1]
  - 65607 QB4 [job-BRD / qb-1]
  - 65680 QB91 [gap-data-4 / qb-4]
  - 65681 QB92 [gap-cap-2 / qb-4]
  - 65691 QB95 [gap-cap-3 / qb-4; in playable.json]
  - 65749 QB96 [gap-cap-4 / qb-4]
  - 65751 QB97 [gap-data-4 / qb-4]
  - 65753 QB98 [e25d / qb-4]
  - 65769 QB99 [gap-cap-4 / qb-4]
  - 65770 QB100 [gap-cap-1 / qb-4]
  - 65799 QB21 [job-PLD / qb-1]
  - 65849 QB25 [class-MRD / qb-1]
  - 65950 QB24 [gap-data-1 / qb-1]
  - 65976 QB56 [class-CNJ / qb-3]
  - 65981 QB11 [e25d / qb-1]
  - 65983 QB12 (scenes 6, 7) [gap-cap-2 / qb-1]
  - 65993 QB50 [gap-data-6 / qb-2]
  - 65995 QB52 [job-SCH / qb-3]
  - 66079 QB35 [e25d, in playable.json / qb-2; the live case]
  - 66087 QB38 [gap-cap-3 / qb-2]
  - 66094 QB30 [class-PGL, in playable.json / qb-2]
  - 66318 QB58 [e25d / qb-3]
  - 66477 QB61 (scenes 2, 9) [gap-cap-4 / qb-3]
  - 66503 QB86 [e25d / qb-4]
  - 66595 QB68 [job-PLD, in playable.json / qb-3]
  - 66596 QB69 [job-PLD / qb-3]
  - 66597 QB70 [job-MNK / qb-3]
  - 66602 QB71 [job-MNK / qb-3]
  - 66608 QB72 [job-DRG, in playable.json / qb-3]
  - 66612 QB73 [job-BLM / qb-3]
  - 66615 QB75 [job-WHM / qb-3]
  - 66620 QB76 [job-WHM, in playable.json / qb-4]
  - 66624 QB77 [job-BRD / qb-4]
  - 66626 QB78 [job-BRD / qb-4]
  - 66632 QB82 [job-SMN / qb-4]
  - 70057 QB5060, **kind 11** [e25d / main]
- **event-enemies.**
  - 65853 QB26 [job-WAR / qb-1]
- **eobj-interact and event-enemies.**
  - 65627 QB54 [class-CNJ / qb-3]
  - 65683 QB54 [class-CNJ / qb-3]
  - 65797 QB19 [e25d / qb-1]
  - 65798 QB20 [gap-data-6 / qb-1]
  - 65824 QB19 [gap-order-4 / qb-1]
  - 65977 QB17 [job-WHM / qb-1]
  - 65994 QB51 [gap-data-1 / qb-2]
  - 69398 QB13 [gap-data-6 / qb-1]
- **With wait-at-location.**
  - 65591 QB7 [class-LNC / qb-1]; also eobj-interact and event-enemies.
- **With use-action.**
  - 65682 QB93 [gap-data-5 / qb-4]; also eobj-interact and event-enemies.
- **hand-over-multi.**
  - 65856 QB18 [gap-data-5 / qb-1, in instance-bindings]. S7 keeps its waiver off.
- **emote.**
  - 66057 QB65 [gap-data-5 / qb-3]; also eobj-interact.
  - 66540 QB63 [gap-cap-4 / qb-3]; also eobj-interact.
  - 66541 QB64 [e25d / qb-3]
- **instance-duty.**
  - 65879 QB45 [gap-cap-1 / qb-2]; also eobj-interact.
  - 66196 QB44 [gap-data-5 / qb-2]
  - 66628 QB80 [job-SMN / qb-4]
  - 66631 QB81 [job-SMN / qb-4]
- **missing-data (stay closed with their data gaps).**
  - 65592 QB8, 55 (two prompts) [class-LNC]
  - 65612 QB2 (scenes 2, 11; QUESTBATTLE1 = 3 is defined but no YesNo uses it) [job-BRD]
  - 65628 QB16 (scenes 17, 34) [class-CNJ]
  - 65662 QB90 [e25d]
  - 65684 QB94 [gap-data-6]
  - 65800 QB22 [job-PLD]
  - 65801 QB23 [job-PLD]
  - 65855 QB28 [job-WAR]
  - 65886 QB40 [e25d]
  - 65887 QB41 [gap-order-3]
  - 65889 QB43 [job-BLM]
  - 65975 QB9, 10 (two prompts) [job-DRG]
  - 66098 QB31 [job-MNK]
  - 66102 QB32 [job-MNK]
  - 66585 QB66 [job-WAR]
  - 66614 QB74 [job-BLM]
  - 66627 QB79 [job-SMN]
  - 70058 QB5061, **kind 11** [e25d]
  - 70127 QB5063, **kind 11** [gap-data-3]

Multi-prompt quests need their second prompt matched by scene and QB id (`find_prompt` matches on the current scene, not the first one): 65592, 65612, 65975, 66103, and the same-QB pairs 65628, 65983, 66216, 66217, 66218, 66448, 66477, 66519.

## 10. Open items (top first)

1. Whether our ACS 925 (or 748/206/845) reply opens the window: first live line. The static path is complete from the packet to 0x140c6fc70; the dialog is not rendered offline.
2. Yes shape and CT 823 (S11, S12). The dialog flag 0 vs non-zero.
3. The 0xFF path is a client entry check, not a proven refusal (S12).
4. Bare EventFinish while the Lua is yielded (§2.3 step 1).
5. Module 0x142946bc0 (the local-dialog branch, S3) and the meaning of p4.
6. After Yes, everything belongs to the instance-mode capability (zone-in, director 0x8006, enemies, return), which is unmeasured (work/e26/specs/wp-quest-battle.md section 10).
