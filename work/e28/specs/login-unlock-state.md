# Spec: login-unlock-state (E28, capability order 6)

Read-only spec writer, 2026-12-13. Nothing was built, run or played. This file is the only one written.
Marks:
- **MEASURED-live** (live session 3; `F` = line of work/original-client-run/logs/play-1797112684-front.log, `R` = play-1797112684-rules.log).
- **MEASURED-static**: code, data or exe read now (exe = work/original-client-study/ffxiv_dx11.exe, the byte-identical copy of the game exe; addresses are RVAs).
- **REFERENCE**: reference folder, clue only, re-checked against local data.
- **INFERRED**, **OPEN** as usual.

Engineering checks never prove client behaviour.

## 0. Problem and the central answer

At login the front builds PlayerSetup 483 with only two kinds of state:
- the mount orders (zone_c.py:299-314);
- unlock links 1 and 4 (zone_c.py:155-160).

The rules already know `home 9` and `attuned [9,125]` (R37 `travel-sync -> {"type":"travel-state",...,"home":9,"attuned":[9,125],...}`), but none of it reaches the client:
- `travel_flow.playersetup_patch` (travel_flow.py:62-77) has no caller at login.
- The login travel-state is answered synchronously inside `burst_a` (zone_c.py:302-305). Only `mountOrders` is used.
- The reader loop forwards it only to `self.conn` (bridge_front.py:441-458), and `link.conn` is attached in `after_spawn` (bridge_front.py:595). So at login the message reaches no zone connection. Even later, `on_rules` would drop it while `not in_world` (bridge_front.py:2382-2383).
- So `r_travel_state` never runs. Its ACS 507 (bridge_front.py:1585-1592) is never sent, and session B's front log has no `TRAVEL state` / `TRAVEL home point` line (MEASURED-live, grep of the log).

Results (MEASURED-live):
- empty teleport window (live3.md:176);
- blank home point in the revive dialog (live3.md:162-164);
- the duty finder answers 「無法使用該指令」 with no packet sent (live3.md:117-119).

**Central finding (new, MEASURED-static, appendix A): the duty finder is not gated by an UnlockLink.**
- The client's main-command availability routine (chunks 0xa50fe3 / 0xa51235) enables each MainCommand row with `0xe2f280(agent, row, enabled)`.
- Row 0x21 = 33 「任務搜尋器」 is enabled when `0x1892a80()` returns true, or one of three other client flags is set.
- `0x1892a80` is the client's IsContentFinderUnlocked. It returns true when any byte of the six "unlocked InstanceContent" bit arrays at 0x2940caa..0x2940cf5 is non-zero, plus two fixed ids checked through 0x1892d60.
- The arrays live inside **PlayerState**. Its base is 0x2940648: ACS 507 writes the home point to 0x294090c = base + 0x2c4 (0xa7c04d), and travel-packets.md:137 gives that field as PlayerState+0x2c4.
- They are filled at login by the PlayerSetup copy routine. work/travel-re/m_psmap.txt:612-760 has byte copies `S 1633.. <- P 2682..` (S = P − 1049).
- At runtime they are changed one bit at a time by `0x1892bb0(InstanceContent row, bool)`. Its only caller is the ActorControl dispatcher case for **category 131** (0xa7d55a → call 0xa7d56b; the case address is from e3_acs_live.json `"131": "0xa7d55a"`).

So the original client opens the duty finder as soon as one InstanceContent row is unlocked: at login through the PlayerSetup content bits (payload 0xa7b..0xac5, §2.2), and at runtime through **ACS 131 `{row, 1}`**. The UnlockLink id for the finder (the brief's OPEN item) is resolved: there is none.

The quest scripts agree (MEASURED-static):
- 65781 scene 5 (data/story/scenes/65781.json) shows SCREENIMAGE1 when `p1:IsContentFinderUnlocked() == false`, otherwise SCREENIMAGE2.
- 65594/65595/65596 「行會特令」 scene 2 show 「開放了「任務搜尋器」！」 under the same condition.
- Their Quest.InstanceContentUnlock = 10001 (a guildhest).

The fix therefore has three parts:
- **H:** home point at PlayerSetup 0x8c.
- **A:** attune bits at PlayerSetup 0x3bf.
- **C:** the InstanceContent unlock bits in PlayerSetup at login, plus ACS 131 at the moment of a new unlock.

## 1. Evidence

### 1.1 Live session 3 (MEASURED-live)

| # | Fact | Source |
|---|---|---|
| L1 | Teleport window empty ("傳送沒東西可以選擇"); no client packet while the window is open | live3.md:176 |
| L2 | Rules know `home 9`, `attuned [9,125]`, `mountOrders []` at login | R37 |
| L3 | Front used only the mount list at login: `E19 MOUNTS login unlock list: rows [] orders []`; no `TRAVEL state` line in the whole log | F120; grep `TRAVEL state` / `TRAVEL home point` in play-1797112684-front.log = 0 hits |
| L4 | Revive dialog 「…目前返回點：」 with a blank name; CT 200 arg 8 → rules death-return moved to 130 at the aetheryte plaza (the rules home works, the client never learnt it) | F69726-F69756; live3.md:162-164 |
| L5 | Duty finder: client message 「無法使用該指令」, no client packet after F89138 | live3.md:117-119 |
| L6 | Teleport (UnlockLink 4) and Return (UnlockLink 1) main commands work. Return was cast twice (F8465-F8658, R469-R470) | live3.md:177 |

### 1.2 Packet docs and code (MEASURED-static)

| # | Fact | Source |
|---|---|---|
| S1 | PlayerSetup 483 = 2848 B. Payload 0x8c u16 → PlayerState+0x2c4 home aetheryte (Return destination). 0x3bf 30 B → UIState+0x19e88, attune bit per Aetheryte row (240 bits, LSB-first). 0x363 92 B → UIState+0x19e2c unlock links | docs/original-client-travel-packets.md:137-141; copy at 0x9de697 `st S+708 (=0x2c4) <- P 140 (=0x8c) word` work/travel-re/m_psmap.txt |
| S2 | ACS 507 `{aetheryte}` sets home PlayerState+0x2c4 (0xa7c048). ACS 509 `{aetheryte<240, unlocked}` sets one attune bit (0xa4c520) | travel-packets.md:109, :111 |
| S3 | Teleport list: UpdateAetheryteList 0xa1b8d0 lists a row only if Aetheryte+0x37 bit0 (IsAetheryte), Order+0x36 ≠ 0 **and** the attune bit is set | travel-packets.md:153 |
| S4 | Builders exist: `tp.ps_set_home` (travel_packets.py:358-359), `tp.ps_set_attuned` (:346-347), `tp.acs_set_home` (:290-291), `tp.acs_aetheryte_unlock` (:280-283, raises ≥240), `e3.p_acs` (e3_exp.py:150-151: `<HxxIIIIIII` cat, p1..p6, 0 = 32 B) | code |
| S5 | `playersetup_patch(buf, state, discover_all=True)` also re-sets mount bits and, by default, **marks every map discovered**. Do not call it with the default | travel_flow.py:62-77 |
| S6 | Login travel-state is fetched only inside the `OF_MOUNT_LIST != '0'` gate (zone_c.py:302). `RunService.TravelSync` also clears session travel state (mounted / pending teleport), so it must be fetched **once** per login (bridge_front.py:332-341 docstring) | code |
| S7 | The reader loop forwards rules messages to `self.conn` only (bridge_front.py:441-458). `link.conn` is set in `after_spawn` (bridge_front.py:595). `on_rules` then drops everything except entered/zone/log/mode/stats while `not in_world or zoning` (bridge_front.py:2382-2383). `in_world` is set in `after_spawn` (bridge_front.py:587-590) | code |
| S8 | Duty side: `DutyHost` exists only with `OF_DUTY=1` (Program.cs:251-253). `duty-sync` → `Sync()` `{type:"duty-state", unlocked:[cfc], cleared, active}` (DutyHost.cs:105, :72-76). `Unlocked()` = catalogue duties whose `UnlockQuest` is in QuestsSeen (= completed ∪ active, Program.cs:2289) and `Level >= LevelRequired` (DutyHost.cs:66-70) | code |
| S9 | The front never sends `duty-sync`. `r_duty_state` / `r_duty_update` only log (bridge_front.py:2474-2480) | code |
| S10 | `DutyDef` has no InstanceContent field (ClientDuties.cs:16-17, loader :34-47). The duty files carry `duty.instanceContentRow` | data/original-client/duties/cfc-*.json |
| S11 | Catalogue CFC → InstanceContent row: 1→1, 2→2, 3→3, 4→4, 6→6, 8→8, 11→11, 15→15, 16→**86**, 27→27, 32→32, 56→20001, 57→20002, 58→20003, 59→20004, 60→20005, 61→20006, 66→20011, 72→20017, 77→20022, 79→20024, 84→20029, 830→20082 (23 duties) | duty files `instanceContentRow` |
| S12 | Quest.InstanceContentUnlock (local Quest sheet, pinned schema state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml, read now): 65594/65595/65596 行會特令 = 10001; 66406 = 10; 66515 = 13; **0** for every catalogue MSQ quest (65781, 66213, 66196, 66050, 66337, 66368, 66488, 69409, 70058, 65611, 65902, 65879, 66393, 66055, 65899, 66726, 66897, 69421, 65620, 65905). The MSQ duty unlock therefore comes from the script parameter INSTANCEDUNGEON0, i.e. server-side, and the catalogue's `unlock.msqQuest` carries it | sheet read; duty files `unlock.msqQuest` |
| S13 | 65781 definition: seq 3 = talk 黃衫隊警備兵, seq 4 = instance-entry. Scene 5 (the YELLOWJACKET talk) holds the finder screen image, so the original unlock lands **after** scene 5 returns and before the entry. This is INFERRED from the script condition: the image "finder opened" can only show if the finder was still locked during the scene | definitions-e25d.json 65781 steps; scenes/65781.json scene 5 |
| S14 | ACS 131 is already emitted by the duty director on clear (duty_director.py:34, :244; never live) | code |

### 1.3 Exe facts (MEASURED-static, this session; excerpts in appendix A)

| # | Fact |
|---|---|
| X1 | The main-command availability chunk 0xa50fe3..0xa5139e calls `0xe2f280(rcx=agent, edx=MainCommand row, r8b=enabled)`. Each row is bound to a test of the unlock-link array at 0x2959a3c (= UIState+0x19e2c; link 245 at 0x2959a5a mask 0x20 matches the reference contract's `byte_offset 0x19e4a mask 32`). Rows and links: 0x24 = 36 返回 ← link 1; 0x23 = 35 傳送 ← link 4; 8 討伐筆記 ← link 21 or 22; 0x1f = 31 推薦任務 ← link 9; 0x2a = 42 搭檔 ← link 17; 0x3c = 60 挑戰筆記 ← link 92; 0x40 = 64 探索筆記 ← link 97. Row names are from the local MainCommand sheet. The mapping row ↔ edx is INFERRED-strong (7 independent matches, including links 1/4 for Return/Teleport, live L6) |
| X2 | Row 0x21 = 33 任務搜尋器 is enabled if `call 0x1892a80` is true, or `[0x2959c31] & 1` (UIState+0x1a021, meaning OPEN), or `[0x2940d47] >= 3`, or `[0x2940d46] & 1`. The last two are written by AC case 933 (0xa7fcdb) and by function 0xa83950; their meaning is OPEN and they are not needed |
| X3 | 0x1892a80 loops over 6 content types (table at 0x21c8a60) and their byte arrays at 0x2940caa / 0x2940cc6 / 0x2940cd8 / 0x2940ce2 / 0x2940cf0 / 0x2940cf3. It returns 1 at the first non-zero byte, and also checks 2 ids from 0x21c8a90 through 0x1892d60 |
| X4 | 0x1892bb0 (ecx = InstanceContent row, dl = unlocked) maps the row to an array by range (jump table 0x1892d34 decoded). The bit is set by 0x9e6d30: `byte[idx>>3] \|= 1<<(idx&7)`, LSB-first, with idx = row − base. The ranges, with PlayerState address and size:<br>• 30001-30153 (type 0): 0x2940caa, 28 B<br>• 1-103 (type 1, dungeons): 0x2940cc6, 18 B<br>• 10001-10014 (type 2, guildhests): 0x2940cd8, 10 B<br>• 20001-20105 (type 3, trials): 0x2940ce2, 14 B<br>• 40001-40044 (type 4): 0x2940cf0, 3 B<br>• 50001-50006 (type 5): 0x2940cf3, 2 B<br>Rows 15001-15027 and 35001-35032 are classified but **ignored** (type > 5 → ret). Every catalogue row (S11) and 10001 fall inside the accepted ranges |
| X5 | ACS 131 case 0xa7d55a: `p2 == 1` → unlocked flag, `p1` → row, `call 0x1892bb0`. Then `0xb69fc0(row, flag)` walks a list and calls refresh virtuals on entries tagged 0x1d. That this is a UI-agent refresh is INFERRED. Neither function calls a LogMessage or ScreenImage, so a resend should be silent (INFERRED) |
| X6 | PlayerSetup copies payload 0xa7a..0xb10 (151 B) byte-by-byte to PlayerState+0x661..+0x6f7 (= 0x2940ca9..0x2940d3f) in 0x9e14f6..0x9e1c94 (m_psmap.txt:612-762, rows `S 1633 <- P 2682` .. `S 1783 <- P 2832`). That block holds:<br>• the type byte array 0x2940ca9 (P 0xa7a);<br>• the six unlock arrays (P 0xa7b..0xac5);<br>• the "cleared" arrays read by 0x1893290 at 0x2940cf5.. (P 0xac6..).<br>So **each login overwrites the whole state**, and a stale array from an earlier character cannot survive a PlayerSetup. ACS 131 is the only runtime writer of the six unlock arrays (callers of 0x1892bb0: one site) |

### 1.4 Reference (clue only, re-checked)

- R10 `legacy/r4/native/data/unlock_link_native_contract.json`: the unlock-link helper (flag array UIState+0x19e2c, `link >> 3`, `1 << (link & 7)`; ids ≥ 0x10000 are quest ids; bypass link 245). This agrees with X1 and E15 (work/lane-e15-re/FINDINGS.txt:18-19).
- Sapphire `UnlockEntry` (modules/quest_dispatch/source/sapphire/src/common/Common.h:518-550): Return 1, Teleport 4, HuntingLog 21, CompanionMenu 17, ChallengeLog 92, SightseeingLogMenuItem 97. These agree with X1. It has no content-finder entry, which agrees with X2.
- FFXIVClientStructs (modules/native_index/source/ffcs/.../UIState.cs:83-92, :225-228): the offsets of the link and aetheryte arrays agree with S1, and `IsInstanceContentUnlocked` is a static, which agrees with X3/X4. Nothing here is used as fact.

## 2. Packets (payload after the 0x10 IPC header)

### 2.1 Client → server

None. The teleport window and the finder lock are client-local (L1, L5). Existing requests stay as they are: CT 202 teleport, 473 return, duty finder 330/388 (duty-packets spec).

### 2.2 Server → client

| Packet | Opcode | Layout | When | Level |
|---|---|---|---|---|
| PlayerSetup | 483, 2848 B | Today's bytes plus three changes. Nothing else changes: 0x363 links stay `0x12` (+ OF_STORE links), no discovery arrays, no mount change.<br>• home: `u16 @0x8c` (Aetheryte row, 0 = none);<br>• attune: for each attuned row `r < 240`, `b[0x3bf + (r>>3)] \|= 1 << (r&7)`;<br>• content: for each unlocked InstanceContent row, `b[base + (i>>3)] \|= 1 << (i&7)`, with `(base, first row, bytes)` = `(0xa7b, 30001, 28)`, `(0xa97, 1, 18)`, `(0xaa9, 10001, 10)`, `(0xab3, 20001, 14)`, `(0xac1, 40001, 3)`, `(0xac4, 50001, 2)` and `i = row − first`, which must be `< bytes*8` and inside the X4 ranges.<br>Never write 0xa7a (type byte array) or 0xac6..0xb10 (cleared arrays) in the default | login burst_a | offsets MEASURED-static (S1, X4, X6); display effect INFERRED |
| ActorControlSelf 131 | 522, 32 B | `u16 cat=131 @0, pad, u32 p1 = InstanceContent row @4, u32 p2 = 1 @8, u32 p3..p6 = 0, u32 0` (`e3.p_acs(131, row, 1)`) | at a new unlock (§3.4); variant `OF_LOGIN_CONTENT=acs/both` also after spawn | handler MEASURED-static; finder effect INFERRED |
| ActorControlSelf 507 | 522, 32 B | `e3.p_acs(507, home)` | only variant H=acs/both, after spawn | MEASURED-static handler (REFERENCE name) |
| ActorControlSelf 509 | 522, 32 B | `tp.acs_aetheryte_unlock(r, 1)` per row | only variant A=acs/both, after spawn; runtime attune unchanged (bridge_front.py:1613-1618) | MEASURED-static handler |

Examples:
- home 9 → bytes 0x8c..0x8d = `09 00`;
- attuned 9 → byte 0x3c0 |= 0x02; attuned 125 → byte 0x3ce |= 0x20;
- content: IC 4 (Sastasha) → byte 0xa97 |= 0x08; IC 86 → byte 0xaa1 |= 0x20; IC 20001 (CFC 56) → byte 0xab3 |= 0x01; IC 20082 (CFC 830) → byte 0xabd |= 0x02; IC 10001 → byte 0xaa9 |= 0x01;
- ACS 131 IC 4: `8300 0000 04000000 01000000 00000000 00000000 00000000 00000000 00000000`.

## 3. Front design (work/original-client-run)

### 3.1 Switches

The master switch is **`OF_LOGIN_UNLOCK`**: unset or `0` = today's bytes and packets, byte-identical; `1` = on. Sub-switches pick a variant and are read only when the master switch is 1:

| Switch | Values (default first) | Meaning |
|---|---|---|
| `OF_LOGIN_HOME` | `ps` \| `acs` \| `both` \| `0` | home at PlayerSetup 0x8c / ACS 507 after spawn / both / none |
| `OF_LOGIN_ATTUNE` | `ps` \| `acs` \| `both` \| `0` | attune bits at 0x3bf / ACS 509 per row after spawn / both / none |
| `OF_LOGIN_CONTENT` | `ps` \| `acs` \| `both` \| `0` | login content bits in PlayerSetup (§2.2) / ACS 131 per row after every after_spawn / both / none. Runtime ACS 131 (§3.4) is sent in every mode except `0` |
| `OF_LOGIN_CONTENT_SOURCE` | `catalog` \| `both` | `catalog`: rows of unlocked catalogue duties only (registrable). `both`: also Quest.InstanceContentUnlock rows of completed quests (e.g. 10001 at 行會特令, so the finder opens at Lv10 as in the original, but lists content the rules cannot run) |
| `OF_LOGIN_CONTENT_TIMING` | `event` \| `scene` \| `now` | runtime unlock delivery (§3.4) |
| `OF_LOGIN_CONTENT_TYPEBITS` | `0` \| `1` | `1`: also set every bit of the type byte array (PlayerSetup 0xa7a). Last resort if the finder opens but lists nothing (§9, the 0x1892d60 first branch). INFERRED, no evidence that it is needed |

Play-Trial.cmd gets `set OF_LOGIN_UNLOCK=1`. It also needs `set OF_DUTY=1`, which the instance-duty spec owns: without DutyHost there is no content list and C is a no-op (log line). Play-Original.cmd stays unchanged.

### 3.2 Login (zone_c.py burst_a, between `PlayerStats` and `PlayerSetup`)

1. **One travel fetch.** If `OF_LOGIN_UNLOCK=1` and the bridge is up, call `bf.LINK.request_travel(10)` once, independent of `OF_MOUNT_LIST`. Reuse the same `tstate` for the mount list (zone_c.py:301-305), so there is never a second `travel-sync`. Keep the result on `self.e3.login_travel = tstate`.
2. **One duty fetch.** If `OF_LOGIN_UNLOCK=1` and `OF_LOGIN_CONTENT != 0`, call a new `bf.LINK.request_duty(10)`, modelled on `request_travel` (bridge_front.py:332-341):
   - it sends `{"type":"duty-sync"}` and waits for `duty-state`;
   - `duty-result` with reason `duty-disabled` also ends the wait, and returns None;
   - the reader loop at bridge_front.py:441 gets `elif t == 'duty-state': self.duty = m; self.duty_ev.set()`, and the same for `duty-result` with `op == 'duty-sync'`.

   Store the result as `self.e3.login_content = [ic rows]`, deduplicated, keeping only rows inside the X4 ranges. Log `LOGIN content unlocked cfc %s -> ic %s` and every dropped row with its reason.
3. **Patch PlayerSetup.** After `ps = p_player_setup(c)` and the flight / mount / store patches, call a new pure `login_unlock.patch_player_setup(ps, tstate, rows, home_mode, attune_mode, content_mode, typebits)`.
   - In home/attune mode `ps`/`both` it calls only `tp.ps_set_home` and `tp.ps_set_attuned` (rows 0-239; ignore and log others). Never call `playersetup_patch` with `discover_all=True`.
   - In content mode `ps`/`both` it sets the §2.2 content bits for `rows`.
   - Log `LOGIN home %d attuned %s content %s (PlayerSetup 0x8c/0x3bf/0xa7b..)`.
4. Everything else in burst_a is unchanged.

### 3.3 After spawn (bridge_front.py after_spawn:587, after `in_world = True`)

1. Home mode `acs`/`both`: send `ACS 507 {home}` once per zone connection, and set `self.home_sent = home`, so `r_travel_state` does not repeat it (bridge_front.py:1589).
2. Attune mode `acs`/`both`: send `ACS 509 {r, 1}` per attuned row, once per zone connection.
3. Content mode `acs`/`both`: send ACS 131 `{row, 1}` for each row of `login_content ∪ content_sent` (the runtime set, §3.4), in ascending row order, at every after_spawn (idempotent). Log `LOGIN content ACS131 %s`.
4. Mode `ps`: nothing here. A zone change sends no new PlayerSetup, and the PlayerState arrays persist (X6: only PlayerSetup and ACS 131 write them).
5. ACS 522 is not in SCRAMBLED (zone_c.py:40), but these packets must still go after InitZone. after_spawn guarantees that.
6. Relog: the next login's PlayerSetup carries every row unlocked so far, including the runtime ones, because the rules state is the source.

### 3.4 Runtime unlock (state machine per InstanceContent row)

`DUTY` = the rules duty-state/duty-update. `held` = waiting for the right moment.

```
LOCKED --(DUTY lists row, not yet sent)--> PENDING(quest q, cfc)
PENDING --timing now-------------------------------> SENT
PENDING --timing event: no open event-------------> SENT
PENDING --timing event: EventFinish of open event-> SENT
PENDING --timing scene: return of scene S of q----> SENT    (S = the scene of q whose ops contain a screen_image
                                                            with a condition mentioning IsContentFinderUnlocked;
                                                            from data/story/scenes/<q>.json)
PENDING --timing scene, HARD release (any first): q has no such scene; S is not in the served
          plan of its step; q reaches a step of type instance-entry; any UpdateQuest of q after
          S's step; q completed; zone change -> SENT
SENT    --(next after_spawn)--> SENT (re-sent, idempotent; content mode acs/both only)
```

- **Rules trigger.** After any quest op that changes QuestsSeen or the level (accept, complete, level-up, questgrant, setlevel), the rules compare `DutyHost.Unlocked()` with the last set they emitted. If the set grew, they send `{"type":"duty-update", "unlocked":[cfc...], "content":[{"cfc":4,"ic":4,"quest":65781}], "newly":[{"cfc":4,"ic":4,"quest":65781}]}` (§4).
- **Front.** `r_duty_update` (bridge_front.py:2479-2480) feeds `newly` into the state machine and works with `OF_DUTY=1` or `OF_LOGIN_UNLOCK=1`. `r_duty_state` keeps logging. A message that arrives while not in world is dropped by `on_rules`, which is fine: the next zone-in sends the whole list (§3.3).
- **Why `event` is the default.** It never withholds the unlock. Variant `scene` matches the script better (INFERRED from S13: the rules unlock at accept, because QuestsSeen includes active quests (S8), but the client shows its "finder opened" image only if the finder is still locked during scene 5 at seq 3). But 65781 seq 3 has no scene mapping in definitions-e25d (`scenes: None`, `sceneDispatch: "incomplete"`), so the front may never play scene 5. With `scene`, the hard-release rules above keep the finder from staying locked at the instance-entry step. Variant `now` sends immediately.
- **A failure is visible** as SCREENIMAGE2 ("duty added") instead of SCREENIMAGE1 ("finder opened"), or as the finder already being openable before the talk. Neither blocks play.

### 3.5 Files

- New `work/original-client-run/login_unlock.py` (pure, like travel_flow.py), containing:
  - `switches(env)`;
  - `patch_player_setup(ps, tstate, rows, home_mode, attune_mode, content_mode, typebits) -> bytes`;
  - `content_rows(duty_state, source) -> (rows, dropped)`;
  - `ic_slot(row) -> (payload_byte, mask) | None` (the X4 ranges and the §2.2 bases);
  - `acs131(row, on)`;
  - `class ContentQueue` (the §3.4 machine; scene lookup via data/story/scenes);
  - `after_spawn_steps(state, first) -> [Step]`.
- zone_c.py: about 15 lines in burst_a, behind `OF_LOGIN_UNLOCK`.
- bridge_front.py: `request_duty` plus the reader-loop branch; after_spawn hook; `r_duty_update` hook; EventFinish / scene-return hook calling `ContentQueue.on_event_finish(handler, scene)`. The existing `_finish` path in event_flow is where the return of a scene is known; use the same hook point as `_conditions_release`.

## 4. Rules-host protocol additions (src/)

1. **ClientDuties.cs.** `DutyDef` gains `int InstanceContent` (append it last to the record, so positional uses keep compiling), loaded from `duty.instanceContentRow` (default 0) at :34-47.
2. **DutyHost.cs.**
   - `Sync()` adds `content = Unlocked().Select(c => new { cfc = c, ic = catalog.Duties[c].InstanceContent, quest = catalog.Duties[c].UnlockQuest }).Where(x => x.ic > 0)`.
   - Add `public object? UnlockDiff()`. It keeps `HashSet<int> lastUnlocked`, which `Sync()` sets. It returns `{type:"duty-update", unlocked, content, newly}` when `Unlocked()` gained members, and null otherwise.
3. **Program.cs.** After every quest-changing path (the QuestHost answers for accept, report or complete, questgrant, setlevel, the level-up from kill or quest EXP): `if (dutyHost?.UnlockDiff() is { } d) Emit(d);`. One helper, `EmitDutyUnlocks()`, called at those sites.
4. **Variant `OF_LOGIN_CONTENT_SOURCE=both`.** Quest.InstanceContentUnlock of **completed** quests must reach the front. Add a small `QuestContentUnlocks` table (quest → IC row) generated into `data/original-client/quests/instance-content-unlock.json` by a tool reading the local Quest sheet with the pinned schema (as the gap-unlock-2 builder does). `Sync()` then adds `sheetContent:[{quest, ic}]` for completed quests. No DutyDef is created for these rows, so registration stays refused (`unknown-duty`). This is the gap-unlock-2 S1/S2 dependency; with `catalog` nothing reads the file.
5. **No new travel message.** `travel-state` already carries `home` and `attuned` (L2).

## 5. Quest-definition fields

None are required for the default. The `scene` timing reads `data/story/scenes/<quest>.json` (existing, MEASURED-static) and finds the first scene whose ops contain `kind == "screen_image"` with `IsContentFinderUnlocked` in `condition`. Known: 65781 → 5; 65594/65595/65596/66300/66406/66515/66550/66671 → 2. 66213 and 66196 have no such scene and use the fallback. The catalogue's `unlock.msqQuest.id` (duty files) is the quest key for a catalogue row.

## 6. Offline tests to write

Constraints: no client, fake LINK or ephemeral loopback, temp save dirs, no listener on 54994-54996/17480/17431.

Python, `work/original-client-run/test_login_unlock.py`:
1. Switch off: PlayerSetup bytes and the burst_a packet list are byte-identical to today's. Use a fake LINK returning travel-state `{home 9, attuned [9,125]}`. Also check `OF_MOUNT_LIST=0` with the switch off: no travel-sync is sent.
2. Switch on, `ps`/`ps`:
   - `u16 @0x8c == 9`;
   - `b[0x3c0] & 0x02`, `b[0x3ce] & 0x20`;
   - row 240 ignored and logged;
   - 0x363 still `0x12` (plus store links when OF_STORE);
   - discovery 0x3ea..0x5e5 unchanged;
   - name 0x323 and flag 0x866 unchanged;
   - mount bits equal to the mount-list path.
3. Exactly one `travel-sync` per login with the switch on, including when `OF_MOUNT_LIST=0`.
4. `acs`/`acs`: no 0x8c / 0x3bf change; after_spawn sends ACS 507 `{9}` once and ACS 509 `{9,1}`, `{125,1}`; `r_travel_state` later does not repeat 507.
5. Content, mode `ps` (default):
   - duty-state `{unlocked [4,16,56,830], content [{4,4},{16,86},{56,20001},{830,20082}]}` → PlayerSetup bytes 0xa97 = 0x08, 0xaa1 = 0x20, 0xab3 = 0x01, 0xabd = 0x02 (§2.2 examples);
   - every other byte of 0xa7a..0xb10 is 0;
   - no ACS 131 at after_spawn.
   - `duty-result duty-disabled` → no content bits, one log line, and the login does not wait 10 s (the wait ends on the result).
6. Content, mode `acs`: no PlayerSetup content bits. After_spawn sends ACS 131 `{4,1}`, `{86,1}`, `{20001,1}`, `{20082,1}` (exact 32-byte payloads), after InitZone in packet order, and again at a second after_spawn. Mode `both`: both.
7. Row validation:
   - IC 0, 104, 10015, 15001 and 35001 are dropped with reasons;
   - 86, 10001 and 20082 are kept;
   - a test asserts that the §2.2 bases equal PlayerState address − 0x2940648 + 1049 for the six X4 arrays.
8. Runtime timing:
   - `event` (default): `duty-update newly [{cfc 4, ic 4, quest 65781}]` during the accept event → ACS 131 `{4,1}` right after that EventFinish.
   - `scene`: nothing at the accept EventFinish; the return of scene 5 of handler 0x10000+65781 sends `{4,1}`.
   - `scene` hard releases: (a) the scene is never played and the quest reaches the seq-4 instance-entry step → sent; (b) completion without scene 5 → sent; (c) a zone change → sent at the next after_spawn. Case (a) is the 65781 definition as it is today.
   - `now`: sent at once.
9. Relog after a runtime unlock: the next PlayerSetup has the bit (the rules state is the source), so nothing is lost when the ACS was never sent.
10. Mutation self-check: flipping the home offset to 0x8e, the attune base to 0x3be, or the dungeon base to 0xa96 makes tests 2/5 fail.

.NET, `tests/Reimagined.Duty.Checks` (new file `LoginUnlockChecks.cs`):
1. DutyCatalog loads InstanceContent: 4→4, 16→86, 56→20001, 830→20082.
2. `Sync()` has `content` aligned with `unlocked`.
3. `UnlockDiff()`: null at start; after the who-callback reports 65781 seen at Lv15, it returns `newly [{cfc 4, ic 4, quest 65781}]`; a second call returns null.
4. Level gate: 65781 seen at Lv14 → nothing new until Lv15.
5. Program wiring (self-test group or Duty.Checks bridge harness, as DutyOpeningChecks.cs:37 does): accepting 65781 via questgrant + setlevel 15 emits exactly one `duty-update`.

Tier: `sh work/e14/run-suites.sh work/e28/w-login-unlock fast`. Rebuild the rules host with `sh work/original-front-build.sh`. `tools/job_audit/check_enemy_names.py` is not needed, because no spawn source changes.

## 7. Live-checklist lines to add (work/e28/live-checklist.md; the implementer adds them)

- `login-unlock-state H (INFERRED)`: after login, open the teleport window. It should list the attuned main aetherytes (e.g. 乙太之光 for Ul'dah) with a gil cost, and die once to see 「目前返回點：」 with the city's aetheryte name. If the name is still blank, set `OF_LOGIN_HOME=both`. If the list is empty, set `OF_LOGIN_ATTUNE=both`.
- `login-unlock-state C (INFERRED)`: with a character past the 65781 accept at Lv15 (or `questgrant 65781` + `setlevel 15`), relog and open the main menu 任務搜尋器. It should open, and 天然要害沙斯塔夏溶洞 should be listed (note any client packet).
  - If it does not open, set `OF_LOGIN_CONTENT=both` (PlayerSetup + ACS 131).
  - If it opens but the list is empty, try `OF_LOGIN_CONTENT_TYPEBITS=1`.
- `login-unlock-state C runtime (INFERRED)`: accept 65781 without relogging; the finder should open after the accept talk ends (`OF_LOGIN_CONTENT_TIMING=event`). For the original's "finder opened" image at 黃衫隊警備兵 (seq 3, scene 5), try `OF_LOGIN_CONTENT_TIMING=scene`.
- `login-unlock-state C second character (INFERRED)`: log out and in with a character that has no duty unlocked. The finder should say 「無法使用該指令」 again, because PlayerSetup overwrites the arrays (X6).

## 8. Variants (all selectable; defaults are the best-evidenced choice)

| Topic | Default | Alternatives | Why the default |
|---|---|---|---|
| Home | PlayerSetup 0x8c | ACS 507, both | Copy routine MEASURED (S1); one packet, present before any UI opens |
| Attune | PlayerSetup 0x3bf | ACS 509 per row, both | Same copy routine; the teleport list reads the bit (S3) |
| Finder / duty list at login | PlayerSetup content bits (0xa7b..0xac5) | ACS 131 per row after every zone-in; both; off | The copy routine fills the arrays at login (X6), so one packet, before any UI; ACS 131 is the runtime writer (X4/X5) |
| Content source | catalogue duties | + Quest.InstanceContentUnlock rows (10001 etc.) | Never list content the rules cannot run; `both` is the original's Lv10 opening via 行會特令 |
| Runtime timing | first EventFinish after the unlock | after the scene that tests IsContentFinderUnlocked (with hard releases); immediately | Never withholds the unlock; `scene` follows S13 but 65781 seq 3 has no scene mapping yet |
| Listing gate | content arrays only | + all bits of the type byte array 0xa7a | 0x1892d60's main path reads the six arrays; the first branch is OPEN (§9) |

## 9. OPEN

- Whether the finder window, once enabled, lists a duty from the IC bit alone. 0x1892d60 (called by the finder code, 0x1892a80 and 26 other sites) takes a row through 0x7f94d0 (row +0x7c = content id, +0x9e = content type) and checks, in order:
  - a byte at +4 of a second row from 0x7f9530; if it is non-zero, the bit (byte − 1) of the type byte array 0x2940ca9 (PlayerSetup 0xa7a; AC 182 at 0xa7f4dd writes it);
  - else, +0x96 ≠ 0 → 0xb56830;
  - else (types other than 8 and 0xd) → 0x1896880 (id → type, index), then the bit in one of the six arrays.

  Which sheet 0x7f9530 returns, and so which content types take the first branch, is OPEN. Variant `OF_LOGIN_CONTENT_TYPEBITS=1`. A client-side level check may also apply. Live only.
- The meaning of the other three finder enable flags (X2) and of AC 933 / 0xa83950. Not needed.
- The PlayerSetup "cleared" arrays (P 0xac6..0xb10, read by 0x1893290) are not set. Whether the finder or journal wants cleared duties marked is out of scope (the instance-duty spec can fill them from `DutyHost.Cleared`).
- The teleport gil cost shown by the client (GetTeleportCost untraced, travel-packets.md §7 #4). It is not changed here.
- Which quest grants UnlockLinks 1/4 in the original. Sapphire REFERENCE: Return at ManSea002/ManWil002/ManFst002 rewards. The project keeps granting both at login (zone_c.py:157); unchanged.
- Other locked main commands (X1): 31 推薦任務 (link 9), 42 搭檔 (17), 8 討伐筆記 (21/22), 60 挑戰筆記 (92), 64 探索筆記 (97). No 2.0 quest step needs them; the quest-granted links (e.g. Sapphire HuntingLog 21 from class quests) are out of scope. Note for the owner: these windows answer 「無法使用該指令」 too.

## 10. Quests it unblocks (necessary, not sufficient)

This capability removes only the client-side locks. Duty registration, entry, clear and the NPC party belong to the instance-duty spec, and the other closed tokens stay. Source: work/e27/lanes/arr-quest-status-v2.json `closedTokens`; duty ids from definitions-e25d `instances`; catalogue = data/original-client/duties.

**A. instance-duty quests whose duties are all in the catalogue (finder can list them after this): 26.**

| Quest | Name (TC) | Kind/Lv | Duty CFC | Other closed tokens | Definition lane |
|---|---|---|---|---|---|
| 65781 | 挑戰沙斯塔夏之人 | main 15 | 4 | — | gap-cap-2 |
| 66213 | 在塔姆塔拉的深處 | main 16 | 2 | — | none (definitions-e25d) |
| 66196 | 消失在銅鈴中的夢 | main 17 | 3 | quest-battle | gap-data-5 |
| 65879 | 凶猛火神伊弗利特 | main 20 | 56 | eobj-interact, quest-battle | gap-cap-1 |
| 66050 | 千獄深處的響聲 | main 24 | 1 | — | gap-order-3 |
| 66337 | 達爾坦庫爾家的悲劇 | main 28 | 6 | eobj-interact | none |
| 66368 | 布雷福洛克斯的乳酪 | main 32 | 8 | — | gap-cap-1 |
| 66393 | 憤怒土神泰坦 | main 34 | 57 | eobj-interact | none |
| 66488 | 石衛塔霸主 | main 41 | 11 | — | none |
| 66055 | 暴虐風神迦樓羅 | main 44 | 58 | — | gap-cap-1 |
| 65611 | 別有洞天 | main 50 | 27 | — | none |
| 65620 | 冷若霜雪的冰神濕婆 | main 50 | 79 | — | gap-cap-2 |
| 65899 | 艾奧傑亞的支柱 | main 50 | 59, 60, 61 | — | gap-cap-2 |
| 65902 | 前往密約之塔 | main 50 | 32 | — | none |
| 65905 | 迎戰尊嚴王 | main 50 | 84 | — | gap-cap-3 |
| 66726 | 大逆不道 | main 50 | 66 | eobj-interact, event-enemies | gap-data-1 |
| 66897 | 決戰利姆薩・羅敏薩 | main 50 | 72 | — | gap-cap-2 |
| 69409 | 南方堡死戰 | main 50 | 15 | — | gap-cap-2 |
| 69421 | 制裁之雷 | main 50 | 77 | eobj-interact | none |
| 70058 | 超越幻想，究極武器 | main 50 (missing-data) | 16, 830 | quest-battle | none |
| 66627 | 業火的召喚 | job 30 (missing-data) | 56 | quest-battle | job-SMN |
| 66628 | 大地的召喚 | job 35 | 57 | quest-battle | job-SMN |
| 66631 | 烈風的召喚 | job 45 | 58 | quest-battle | job-SMN |
| 66060 | 超越幻想，究極武器 | out-of-scope (retired) | 16 | eobj-interact | gap-data-6 |
| 66211 | 挑戰沙斯塔夏之人 | out-of-scope (retired) | 4 | — | gap-data-6 |
| 66672 | 南方堡死戰 | out-of-scope (retired) | 15 | — | gap-data-5 |

Net in scope: **23** (the 3 retired variants are never served).

**B. Partly covered: 11.** The relic quests 66655-66663 and 67115 (job-WAR/PLD/MNK/DRG/BLM/BRD/SMN/SCH; 66660 and 67115 have no lane) need CFC 59/60/61 (in the catalogue) and 74/14/75 (not). 65893 (gap-unlock-1) needs 27 (in) and 13/20/21 (not).

**C. Duties not in the catalogue (finder stays empty for them until a duty file exists; gap-unlock-2 S2): 23.**
- 65630, 65632, 65894, 65895, 65896, 65966, 65967;
- 66457, 66664-66669, 66671, 66677, 66946;
- 67060, 67061, 67062;
- retired 66572, 66718;
- 70127, which has no instance list.

**D. Attune-step quests, 7:** 65621, 65644, 65659, 65660, 66104, 66105, 66106 (冒險者入門 variants; definitions-e25d `attune` capability; served in memory by intro_tour, OF_QUEST_INTRO=1).
- Their in-quest attune already works at runtime: ACS 509 via r_travel_attuned (MEASURED-live for 66105 attune 9 per e28 plan).
- This spec adds persistence across relogs and the teleport list / home name.
- v2's `attune` token is on 65645 冒險者入門 (gap-data-2), which is the same family.

Counted together: 60 instance-duty + 7 attune = the brief's 67. Of these, at most 23 + 7 can become normally playable once the instance-duty spec also lands.

## Appendix A. Exe excerpts (MEASURED-static)

Exe: work/original-client-study/ffxiv_dx11.exe (RVA; image base 0x140000000).
Loader: work/travel-re/_pe.py → work/original-client-study/e2_pe.py, with capstone in the study venv.
How the excerpts were produced (scratch only, not kept):
- a linear scan of `.text` for `E8/E9 rel32` to a target;
- a rip-relative displacement scan for targets in [0x2940ca0, 0x2940d50);
- `dfunc(rva, n)` disassembly.

To reproduce, use the same two scans with `from _pe import *` and run `python -I` from the study venv.

```
; main-command availability (rcx=rbp agent, edx=MainCommand row, r8b=enabled)
00a50fbd movzx r8d, byte [rip+0x1f08a77]   ; 0x2959a3c = UIState+0x19e2c byte 0
00a50fc5 mov edx, 0x24 ; shr r8b,1 ; and r8b,1 ; call 0xe2f280      ; row 36 返回  <- link 1
00a50ff9 movzx r8d, byte [rip+0x1f08a3b] ; mov edx,0x23 ; shr r8b,4 ; and 1 ; call 0xe2f280   ; row 35 傳送 <- link 4
00a51016 test byte [rip+0x1f08a21],0x60 ; mov edx,8 ; setne r8b ; call 0xe2f280                ; row 8 <- link 21|22
00a51235 call 0x1892a80                    ; IsContentFinderUnlocked
00a5123c jne 00a51259
00a5123e test byte [rip+0x1f089ec],1       ; 0x2959c31
00a51247 cmp  byte [rip+0x1eefaf9],3       ; 0x2940d47
00a51250 test byte [rip+0x1eefaef],1       ; 0x2940d46
00a51259 mov r8b,1 / 00a5125e xor r8d,r8d
00a51261 mov edx, 0x21 ; mov rcx, rbp ; call 0xe2f280                ; row 33 任務搜尋器
00a5126e ... mov edx,0x2a (shr 1, byte 0x2959a3e) -> link 17 ; 00a5128a mov edx,0x1f (byte 0x2959a3d bit1) -> link 9
00a5131f ... mov edx,0x3c (byte 0x2959a47 bit4) -> link 92 ; 00a5136f mov edx,0x40 (byte 0x2959a48 bit1) -> link 97

; 0x1892a80 IsContentFinderUnlocked
01892a9e lea r10,[0x21c8a60]  ; {u8 type, u32 count} x6
01892aaf lea rsi,[0x2940caa] ; ... rbp 0x2940cc6, r14 0x2940cd8, r15 0x2940ce2, r12 0x2940cf0, r13 0x2940cf3
01892b2f cmp byte [rcx], dil ; jne -> return 1
01892b48 lea rbx,[0x21c8a90] ; 2 ids -> call 0x1892d60 ; == 1 -> return 1

; 0x1892bb0 SetInstanceContentUnlocked(ecx=row, dl=on): ranges
lea r8d,[rcx-1];      cmp 0x66   -> type 1, 0x12 bytes   (1..103)
lea r8d,[rcx-0x2711]; cmp 0xd    -> type 2, 10 bytes     (10001..10014)
lea r8d,[rcx-0x4e21]; cmp 0x68   -> type 3, 14 bytes     (20001..20105)
lea r8d,[rcx-0x7531]; cmp 0x98   -> type 0, 0x1c bytes   (30001..30153)
lea r8d,[rcx-0x9c41]; cmp 0x2b   -> type 4, 3 bytes      (40001..40044)
lea r8d,[rcx-0xc351]; cmp 5      -> type 5, 2 bytes      (50001..50006)
lea r8d,[rcx-0x3a99]; cmp 0x1a   -> type 7 -> ignored    (15001..15027)
lea r8d,[rcx-0x88b9]; cmp 0x1f   -> type 0xc -> ignored  (35001..35032)
01892c77 shr eax,3 ; cmp eax,r9d ; jae ret ; jump table -> jmp 0x9e6d30(bitset, array, index, on)
callers of 0x1892bb0: only 00a7d56b (ActorControl dispatcher 0xa73d80)

; ACS 131 case (e3_acs_live.json "131": "0xa7d55a")
00a7d55a cmp dword [rsp+0x78],1 ; mov edi,[rsp+0x70] ; mov ecx,edi ; sete bl ; movzx edx,bl
00a7d56b call 0x1892bb0
00a7d570 call 0xb60ef0 ; movzx r8d,bl ; mov edx,edi ; mov rcx,rax ; call 0xb69fc0   ; agent refresh, no LogMessage
; dispatcher prologue: [rsp+0x70] = r8d (p1), [rsp+0x78] = r9d (p2)
```

The rip-relative xref scan for [0x2940ca0, 0x2940d50) found 68 sites:
- the AC dispatcher cases: 131 via 0x1892bb0; 182 (0xa7f4dd, bitset at 0x2940ca9); 196/197 (0xa7f915/0xa7f947, 0x2940d40/0x2940d43); 0xa80d8f (0x2940ca4); 933 (0xa7fcdb, writes 0x2940d46);
- 0xa83950 (0x2940d47..0x2940d4c);
- readers.

A rip scan cannot see register-based stores. The PlayerSetup copy (0x9ddf90) writes through `rsi` = PlayerState = 0x2940648, so it is taken from work/travel-re/m_psmap.txt:612-762 instead. The base was verified by ACS 507: `00a7c04d mov word [rip+0x1ec48b8], ax` → 0x294090c = PlayerState+0x2c4.

```
; jump table 0x1892d34 (type -> array), each case: lea rcx,[0x2940648] ; lea rdx,[array] ; jmp 0x9e6d30
type0 -> 0x2940caa   type1 -> 0x2940cc6   type2 -> 0x2940cd8   type3 -> 0x2940ce2   type4 -> 0x2940cf0   type5 -> 0x2940cf3
; 0x9e6d30 bitset(rcx, rdx=array, r8d=index, r9b=on): byte[idx>>3] |= / &= ~ (1 << (idx&7))
```
