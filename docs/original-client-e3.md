# E3: auto-combat and NPC allies on the original TC client — static preparation

Date: 2026-12-06. Status: **prepared statically, self-tested over loopback, not yet run against the client.** Nothing in this document is client behaviour until the main session runs it. The game was not started for this work.

Scope: private, offline, single-player experiment (see `AGENTS.md`). Every socket binds 127.0.0.1. Nothing connects to an official server, and no account or credential is used (only the dummy `DEV.TestSID` zeros). The install and `D:/Download/nj4h96` stay read-only. Files live in `work/original-client-run/`, which `.gitignore` excludes via `work/`. Background: `docs/original-client-route.md`, `docs/original-client-protocol.md`, `docs/original-client-e1.md` (stages B and C, live results).

Labels:
- **MEASURED**: read from the exe copy `work/original-client-study/ffxiv_dx11.exe` (SHA-256 `D0A0673B…1EAD10`). The handler or instruction RVA is given.
- **REFERENCE**: from Kawari, Sapphire or FFXIVClientStructs. These are AGPL or MIT. I read them for behaviour and wrote the code independently. The commits are listed in §9.
- **SHEET**: a row in the local TC sheets (`named_tables/exd`), checked by `test_e3.py`.
- **INFERRED**: our own reasoning.

## 1. Files

| File | Change | SHA-256 (prefix) |
|---|---|---|
| `work/original-client-run/e3_exp.py` | New. Packet table, builders and client decoders. A per-connection driver runs E3.1–E3.6, each behind its own flag. A timed script and a control file drive it. | `ccfa33c1da63` |
| `work/original-client-run/zone_c.py` | `ipc(..., src=)` carries the segment source actor. The E3 hooks fire after InitZone, after PlayerSpawn, on every client IPC and on close. E3 packets are merged into `OPS`, and the E3 flags are parsed. | `6e83b214565c` |
| `work/original-client-run/launch_mem.py` | E3.0 no-input login patches, default OFF (`E3_AUTO_START`, `E3_AUTO_CHARA`, the latter now including the 0x4b8080 auto-Yes stub). They are logged to `logs/launch-patches.log`. | `c7d968e961ad` |
| `work/original-client-run/run_e3.ps1` | New. One command per experiment: server, game, captures, cleanup. | `54fc53a624ae` |
| `work/original-client-run/capture_window.py` | New. Captures the game window to PNG with no input sent. | `55fde20e0b08` |
| `work/original-client-run/test_e3.py` | New self-test (73 checks). | `3f57934e218a` |
| `work/original-client-study/e3_*.py` | Static-analysis scanners used for this stage. They are read-only on the exe copy. | — |

## 2. E3.0: from launch into the world with no input

Command-line options (MEASURED):
- The dev-config keys AutoLogin (0x54), Ticket, World, ZoneName, SqexID and StandAloneLogin (0x59) are registered at `0xb3062` and read by getter `0x92b40`.
- Their only consumer is the network-config builder `0x45b630`. It reads Ticket, StandAloneLogin and World, and nothing reads AutoLogin, ZoneName or SqexID.
- None of them touches the title or character-select state machine. **No argument gives a no-input login.**

The opening movie is already skipped (MEASURED):
- SYS config 0x3d1 is `CutsceneMovieOpening`, read through getter `0xb28b0`.
- The check at `0x4ad59f` skips the movie when the value is 1.
- The copied `userdata/FFXIV.cfg` already holds `CutsceneMovieOpening 1`.

Lobby agent (MEASURED):
- It updates in `0x4acb30` and switches on `[agent+0x11d7]`.
- **State 9 (title idle):** at `0x4ad3ba` it calls `0x4bf100(agent, out, slot=[+0x1319])`, but only when the data-centre flag `[+0x131a]` is set. This is the same path as pressing Start: `0x4afd40`, then the lobby connect `0x4b6420`, which sets state 0xb at `0x4b6812`.
- **Service account:** a single account is picked automatically (`0x4bf08c`).
- **Character select:** `[+0x1179]` is pre-set to 0 (`0x4b3656`).
- **State 2 (character list):** the first pass with a list (`[+0x1206]==0xFF`) jumps away at `0x4ad823`.
- **Login request:** `0x4ad857` sets state 2 and calls `0x4af460(agent, [+0x1179])`. **Corrected after the live run `auto-1796520974`:** `0x4af460` does not log in. With no `+0x70c` flags it calls `0x4b8080`, which opens the SelectYesno dialog with Lobby row 25 「要以<name>登入嗎？」 (the text seen live) and callback kind 3 to the agent.
- **Login confirmation (MEASURED):** the agent's ReceiveEvent is vtable slot 0 (ctor `0x4a69d4` stores vtable `0x202ecf8`; slot 0 = `0x4bb6f0`). A non-zero kind goes through the table at `0x4bec98`; kind 3 = `0x4bd5d1`. On value 0 (Yes; getter `0x6059d0` returns 0 for any non-int too) it finds the selected character and starts the login (`0x4bd759`, `0x4bd768`, sets `[+0x1310]=1`). The game itself re-dispatches `ReceiveEvent(agent, ret, values, count, 3)` at `0x4bd5b2`, so calling it from code is an existing pattern.

Patches in `launch_mem.py`. All are default off. Each one checks the original bytes in the suspended process and is verified against the exe copy by `test_e3.py`.

| Guard | RVA | Original → new | Effect |
|---|---|---|---|
| `E3_AUTO_START=1` | 0x4ad3c1 | `74 29` (je) → `66 90` | Title idle always takes the "data centre chosen" auto-start. |
| same | 0x4ad3c3 | `44 0f b6 87 19 13 00 00` (movzx r8d,[rdi+0x1319]) → `41 b8 01 00 00 00 66 90` (mov r8d,1) | Slot 1 = `DEV.LobbyHost01`. |
| `E3_AUTO_CHARA=1` | 0x4ad823 | `e9 24 03 00 00` (jmp 0x4adb4c) → `e9 2f 00 00 00` (jmp 0x4ad857) | The first list-ready pass requests login with character 0; fires once. Live: this alone stops at the confirm dialog. |
| same | 0x4b8080 (68 B) | function prologue `48 89 5c 24 08 …` → stub `push rbx; sub rsp,0x50; zero 32 B; AtkValue{type 3 Int, 0}; [rsp+0x20]=3; ReceiveEvent(agent, &ret, &value, 1, 3) via [[rcx]]; add rsp,0x50; pop rbx; ret` | The confirm dialog is never created; Yes is answered directly. 0x4b8080 has only two callers (`0x4af941`, `0x4bd5a8`), both on the login path. |

Risks (INFERRED):
- The auto-Yes stub runs ReceiveEvent from inside the agent update (`0x4acb30` → `0x4af460` → stub) rather than from the UI event dispatch. The kind-3 body only touches agent state and opens the login flow, so this is expected to be safe, but it is untested live. If it crashes, the frames will name `0x4bd5d1`–`0x4bd7a1`.
- A lobby failure that returns to the title auto-retries. Each retry is visible in the server log as a new lobby `ACCEPT`.
- The block at `0x4ad381` is skipped while `[agent+0x89c]==1`, and its meaning is unknown.
- **Fallback for the start step:** change `0x4bb786` from `75 19` to `75 62`, so event 0 jumps into the Start case. This is not implemented.

`run_e3.ps1 -AutoLogin` sets both guards. Without `-AutoLogin` the old manual flow applies.

## 3. Experiments and packets

All E3 packets go out after InitZone. The InitZone mode is 0, not 0xFA, so the 19 scrambled opcodes are sent plain (live-proven for PlayerSpawn 159). `zone_c.ipc()` still refuses a scrambled opcode before InitZone.

**Segment source** (MEASURED, every dispatcher case `0x17c1d9a…`): the handlers receive `ecx = r14d` = the segment's source actor. Every NPC packet (spawn, cast, effect, HP, ActorControl, delete) is therefore sent with the NPC's id as segment source; the target is always the player.

**Ids:**
- NPC ids start at `0x40000001`.
- Spawn indices start at 1 and are unique; 0 is the player.

### E3.1 Movement (`--e3-move`)

| Client opcode | Size | Layout | Source |
|---|---|---|---|
| 911 UpdatePosition | 24 | f32 rot @0, flags @4..7, f32 x,y,z @8 | TW name; layout from the live log (`lobby-b-1796489465-c.log`, decoded samples in `test_e3.py`) |
| 316 ping | 32 | u32 ms counter @0, 8 zero bytes, f32 x,y,z @0xc, f32 rot @0x18 | live log, plus the MEASURED timer resend at `0x1bcc499` (every 10000 ms, with no reply check) |
| 603 | 40 | assumed to share the 911 head | INFERRED ("UpdatePositionInstance (likely)", E2) |

The server keeps `pos` and `rot`, logs `POS move|ping x= y= z= rot= moved=`, and places spawns relative to the latest position.

### E3.2 Monster spawn / despawn (`--e3-monster`, commands `spawn` / `despawn`)

**Test placement in Ul'dah, not content:**
- BNpcBase 351, BNpcName 262 **星點栗鼠** (SHEET, verbatim), ModelChara 26 (SHEET: BNpcBase 351 Column3).
- This is the Western Thanalan (territory 140) resident already bound in `tools/engine_route/prepare_field_hunts.py` (`RESIDENTS[140]`, Lodestone source `1adfb316681`).
- Level 2 and HP 120 are INFERRED.
- Battalion 4 and aggression 1 are REFERENCE (the Kawari tiny-mandragora capture).

| Packet | Opcode | Size | Layout source |
|---|---|---|---|
| NpcSpawn | 198 (TW, **scrambled**) | 656 (MEASURED recorder) | MEASURED `0xa71480`: spawn index `+0x7e`, subkind `+0x82` (the pet/owner skip only applies to subkind 2), owner `+0x54`, then 0x290 bytes copied to `0xa8a420`. Rest of the layout is KAWARI `NpcSpawn`/`CommonSpawn` (16-byte head, CommonSpawn at +0x10). It reads the Kawari tiny-mandragora sample correctly. Kind 2 / subkind 5 = enemy. |
| DeleteActor | 706 (slot 274, likely) | 8 (MEASURED) | MEASURED `0xa71670`: u8 spawn index @0. Actor id @4 is KAWARI. Source = the NPC. |

### E3.3 NPC allies, recruit / disband (`--e3-allies`, `--e3-party none|helpers|partylist|both`)

The owner's direction: allies are **not** present at login. They appear on the `recruit` command and vanish on `disband` (from the timed script or the control file).

**Ally rows:**
- The two allies use BNpcName 4130 **阿爾菲諾** and 5239 **阿莉塞** as display text (SHEET, verbatim).
- These are **protocol-test labels only**. No BNpcBase or placement binding is verified: the TC DawnGrowMember columns are not BNpcBase rows.
- Appearance is the player's customize with ModelChara 0. This gap is recorded.

**NpcSpawn for allies:** kind 2, subkind 9 (NpcPartyMember; `--e3-ally-subkind`), owner = player, battalion 0.

**Party-list mechanism (answer).** I could not find a single proven mechanism. What was checked (MEASURED unless marked):
- **Subkind 9 alone does not add a party-list row.**
  - On the character object, ObjectKind is at +0x90 and SubKind at +0x91. ClientStructs' 0x8C/0x8D are wrong for this build.
  - Subkind 9 is tested by the targeting rules (`0x8947a0`) and by predicates `0x8533d0` and `0x8536d0`. Both predicates need an instanced-duty director (`0xb6db80`, type 0x8003). Predicate `0x853420` needs the HasHelpers flag at `0x2943e91`.
  - INFERRED: outside a duty, heals or ally targeting on these NPCs may be restricted.
- **Buddy / duty-helper storage.**
  - The Buddy array is at `0x2941ab8`: 9 × 0x3F0 bytes, holding entity, HP, max HP, DataId u16 and statuses.
  - The duty-helper block is at `0x2943e88`.
  - It is filled by **ActorControlSelf category 276** (case `0xa7518e` → `0xa239f0`): p1 = slot 0..6, p2 = 1 sets HasHelpers, p3 = DataId.
  - Also by **category 257** (case `0xa75497` → `0xa24740`): p5 = 2 selects Buddy index p2+2, and when p4 ≠ 0 the entry's entity becomes p3. p5 exists only in ActorControlSelf; it is read at `0x17c2292`.
  - The UI routine `0xe3cfc0` walks the 7 helper slots, looks each up in the character manager (so the NPC must be spawned first), and reads class and level from the DataId row (sheet probably DawnGrowMember, REFERENCE). That it is the party-list display is INFERRED; its gate `0xdab50` is unidentified.
- **PartyList 136** (slot 283, **scrambled**, 3672 B, handler `0xa83a80`).
  - Layout: 8 × 456-byte entries. Each has name @0, content id @0x30, actor @0x38, entity @0x3c, parent @0x40, HP @0x44, max HP @0x48, MP @0x4c, world @0x50, zone @0x52, class @0x55, level @0x57 and statuses @0x58.
  - Header: party id @0xE40, channel @0xE48, leader @0xE50, count @0xE51.
  - Field names match Kawari HEAD. Whether an entry with content id 0 / NPC id is shown is not determined. The handler also runs leave/change-party logic.

**Implemented, behind `--e3-party`.**

`helpers`, sent on recruit for each ally:
- ActorControlSelf 276 `(slot, 1, --e3-helper-dataid)`.
- ActorControlSelf 257 `(player, slot, npc_id, 1, 2)`.

On disband it sends the same two with p2 = 0 and entity `0xE0000000`.

`partylist`, sent unscrambled:
- PartyList with the player plus the allies, count 3. On disband, count 0.

`both` sends the two together. The recommended first try is `helpers`. If no party frames appear, the allies still render and fight; only the rows are missing.

**Client Party Finder / duty-support UI (not built).** Kawari HEAD names TrustInformation (728 B) and DutySupportInformation (80 B) as window-initialisation packets (REFERENCE). Driving the client's own Trust/Duty Support window as the recruitment screen would need:
1. those packets' TC opcodes and layouts;
2. the ClientTrigger or event the window sends on "register", decoded from the live log;
3. a server reply that runs our `recruit`.

Not started.

### E3.4 Server-driven combat display (`--e3-combat`, `--e3-hate`, command `fight`)

**Scripted demo:**
1. `spawn` the monster.
2. `recruit` the allies.
3. `fight` runs every `--e3-gcd` seconds (2.5 by default):
   - player ActorCast Blizzard → after the cast, player Effect with damage 30;
   - ActorControlSelf 16 for the GCD sweep;
   - player MP update and monster HP update;
   - ally 1 auto-attack Effect (action 7 攻擊, 8 damage);
   - ally 2 ActorCast Blizzard with an NPC cast bar, then Effect (12 damage).
4. At 0 HP: ActorControl 6, 14 and 2 from the monster, then DeleteActor 3 s later.

Blizzard is SHEET Action 142 **暴雪**: ClassJob 7, cast 25 × 100 ms, CooldownGroup 58, so recast index 57 (INFERRED from ClientStructs).

| Packet | Opcode | Size | Layout (MEASURED unless noted) |
|---|---|---|---|
| ActorCast | 166 **scrambled** | 32 | `0xa73400`: u16 action @0, u8 type @2, u8 @3, u32 action @4, f32 cast @8, u32 target @0xc, u16 rot @0x10, u8 interruptible @0x12, u32 @0x14 (only for cast type 0x11), u16 x/y/z @0x18/1a/1c. Position quantisation is REFERENCE (Sapphire floatToUInt16). |
| Effect | 872 **scrambled** | 120 | `0xa73b20` → `0x8b9220`. Head: u64 target @0, u32 action @8, u32 global seq @0xc, f32 lock @0x10, u32 @0x14 (0xE0000000 in samples), u16 source seq @0x18, u16 rot @0x1a, u16 animation action @0x1c (the packet is dropped if that row is missing, `0x8b928f`), u8 variation @0x1e, u8 kind @0x1f (1 = Action; Kawari calls it "flag"), u8 flags @0x20 (bit 2 = apply lock when seq 0), u8 count @0x21. Body: 8 × 8-byte effects @0x2a (entry layout REFERENCE Kawari: type 3 damage, u8 kind, u8 type \| element<<4, u16 amount @+6), then u64 target @0x70 (upper half must be 0). This is Kawari's 124 B minus the trailing pad, and it reads Kawari's retail sample. |
| AoeEffect8/16/24/32 | 335/175/619/186 **scrambled** (likely) | 632/1208/1784/2360 | Same head. Effects from 0x2a are 8 × 8 B per target. Target ids at 0x2a + 64n + 6 (AoE8 +0x230, MEASURED `0xa73b80`), then 8 bytes. The size formula 56 + 72n matches all four recorded sizes. The larger variants are INFERRED. `--e3-aoe` makes the allies use AoE8. |
| UpdateHpMpTp | 589 | 8 | `0xa718a0`: u32 HP, u16 MP, u16 TP/GP. Source = the actor. HP 0 does not kill. |
| ActorControl | 921 **scrambled** | 24 | u16 cat @0, p1..p4 @4..0x10 (`0x17c215b`, switch at `0xa811a4`, 626 live categories). Used: 2 SetStatus (p1 = 2 is dead, value REFERENCE), 6 defeat log (p1 killer), 14 death animation, 4 combat on/off. |
| ActorControlSelf | 522 | 32 | Adds p5 @0x14 and p6 @0x18. Used: 16 start recast (p1 group, p2 elapsed/100, p3 total/100), 700 action rejected, 276/257 helpers, 200 ZoneIn, 521/608 item level / equip flags. |
| ActorControlTarget | 791 | 32 | u64 target @0x18; needed for category 50 SetTarget. Builder only. |
| UpdateHate / UpdateHater | 801 / 984 (likely) | 72 / 264 | `0xa84460` / `0xa844c0`: u8 count, then {u32 id @4+8i, u8 percent @8+8i} × 8 / × 32. `--e3-hate` sends them with ActorControl 4. |

**Server-initiated cast on the player (answer, MEASURED, INFERRED effect).**
- The ActorCast handler checks for the local player at `0xa73526` (`0x853320`).
- For the local player it only adjusts a cast the client itself has already started (`0x897880`, compare `0x8978ab`), then plays the cast animation (`0x8c3550`).
- It never fills the cast state that other actors get (`0x8977e0`).
- **Expectation: casting animation without a cast bar on the player.** NPC casts take the normal path, so they get a bar.

**Effect.** An Effect with source = player and sequence 0 is supported:
- the client assigns its own sequence (`0x8b9a6e`) and plays rotation, animation and damage (`0x8b9b5a–68`);
- with a non-zero sequence the animation is skipped, because the client assumes it already played it.

**Cooldown (answer).**
- The Effect path starts no recast.
- The GCD sweep needs **ActorControlSelf category 16** (group, elapsed/100, total/100). Category 17 (Kawari "Cooldown") only adjusts a running group.
- The scripted fight sends category 16 together with the player's ActorCast (cast start), as retail does, not with the Effect.
- A second option, opcode **895 UpdateRecastTimes** (640 B, not scrambled, handler `0xa730b0`), sets all 80 groups at once. Its layout is not decoded, so it is not built.
- The client does not need to have issued the request itself for category 16.

If the missing player cast bar is unacceptable, the fallback is the route doc's option (b): a client-side plugin that calls `UseAction`. That is a decision for the owner and is not part of this stage.

### E3.5 Client action requests (`--e3-actions off|log|honour|reject`)

| Client opcode | Size | Layout (MEASURED senders, all called from ActionManager `0x89948d`) |
|---|---|---|
| 473 ActionRequest | 32 | u8 exec @0, u8 type @1, u32 action @4, u16 sequence @8, u16 @0xa, u16 @0xc, u64 target @0x10, u32 arg @0x18. Sender `0xa709c0`; identical to Kawari, and reads Kawari's sample. |
| 117 position-targeted | 32 | same head, f32 x,y,z @0x10. Sender `0xa70ac0`; chosen when Action +0x3c bit 1 is set or for action 0xdf5. |
| 115 target + position | 40 | u32 action @0, u8 @4, u8 type @5, u16 @6/8/0xa, u64 target @0x10, f32 xyz @0x18. Sender `0xa70bd0`. |

Handling modes:
- **honour:** after the action's cast time (Blizzard 2.5 s in real time, because the client runs its own bar), send an Effect that echoes the request sequence at +0x18. It does damage if the target is the monster, and sends category 16 for Blizzard.
- **reject:** send ActorControlSelf **700** with p2 type, p3 action and p6 sequence. MEASURED `0xa7b8f3` clears the queued action and cast, prints a log line and resets the recast. p1 (log message id) is sent as 0, which is untested.
- **log:** decode only.

### E3.6 Loading wait (`--e3-load quests,daily,pong,itemlevel,zonein|all`)

**Measured live (stage C log):**
- InitZone → FinishLoading → PlayerSpawn took 0.33 s.
- **46 s** then passed until the client's first ClientTrigger 0xC9 (FinishZoning, KAWARI) at t=606.6.
- The server now logs `LOADWAIT <s>` on that trigger, so each flag gives a one-run verdict.

**Answer.**
- `0xc6c170` returns true only when four "quest data ready" bytes are all set: `0x295b17c`, `0x295b17d`, `0x295b17f` and `0x295b188`. Each is set by exactly one handler, and `0xa8b880` clears them. The reset function `0xa8b830` has one caller, `0x5d1a70`, which is called only from game init `0xc8510` and the lobby path `0x4a78cf` (MEASURED). So the gate is **not** reset on a zone change: once the four packets have been sent in a session, later zone-ins should not wait on them again.
- Our server sends none of the four packets that set them.
- Sapphire 5.58: "daily quest info -> without them sent, login will take longer"; Kawari d6b7f9b: UnkZoneLoad1/2 "makes everything load faster" (REFERENCE).
- That this gate is what the loading screen waits on is INFERRED. A 45 s constant was not found.

| Item | Packet | Opcode / slot | Size | Layout (MEASURED) |
|---|---|---|---|---|
| quests | QuestActiveList | 398 / 362 | 480 (KAWARI) | 30 entries; `0xa8bbf0` sets `0x295b17c` |
| quests | QuestCompleteList | 503 / 364 | 816 (KAWARI) | 0x2ef-byte bitmask + 0x40 bytes; `0xa8c070` sets `0x295b17d` |
| daily | DailyQuests | **682** / 522 | 56 | u8 @0, 12 × {u16 quest, u8 flags, pad} from +4; `0xa8c4d0` sets `0x295b17f` |
| daily | DailyQuestRepeatFlags | **698** / 524 | 8 | u8 @0, u16 @1; `0xa8c5a0` sets `0x295b188` |
| pong | PingReply | **499** / 5 | 32 (KAWARI) | Zone loop `0x1bcbf96`: echo u32 ms @0 (latency stored at `[conn+0xbcc]`), u32 interval @4 (≥ 100; 333 KAWARI), u8 @8, u16 @0xa |
| itemlevel | ActorControlSelf 521 SetItemLevel, 608 SetEquipDisplayFlags | 522 | 32 | categories exist in the switch; values REFERENCE |
| zonein | ActorControlSelf 200 ZoneIn (reply to trigger 0xC9) | 522 | 32 | category exists; p1 = 1 REFERENCE |

Details:
- All payloads are zero. INFERRED: each handler sets its ready byte unconditionally.
- Slots 522–524 follow Sapphire 3.x DailyQuests 0x320 / DailyQuest 0x321 / QuestRepeatFlags 0x322.
- None of the opcodes above is scrambled.
- Timing is set by `--e3-load-when burst|initzone|spawn` (default `initzone`: right after InitZone, before FinishLoading). `burst` sends them before the first packet of burst A, `spawn` after PlayerSpawn. If the first run shows no change, retry with `spawn`.

**Other causes judged unlikely:**
- Unanswered pings: the ping sender is a timer only.
- InitResponse: loading had already passed it.

**Corrections to earlier notes:**
- Server opcodes 316 (slot 2) and 632 (slot 3) are not the ping reply or InitResponse. Their handlers `0x185f010` and `0x185f430` set a bitmask and read a u16 plus 10-element array. InitResponse is still unidentified and evidently not needed.
- `docs/original-client-e1.md` C.3 listed ActorControlSelf SetItemLevel as blocked; opcode 522 is known.
- The op-333 56-B handler `0xa86be0` acts only in instanced content (director byte +0xe26 == 9), so it is not DailyQuests.

## 4. Run-book (main session)

Every run is a single command with no keyboard or mouse input when `-AutoLogin` is given. Run it from `D:\Download\remake\work\original-client-run` in PowerShell. Each run:
1. Starts `zone_c.py` for `Seconds + 60` with tag `-<Name>`.
2. Launches the game through `run_e1.ps1`, which keeps the non-loopback kill watch.
3. Saves window captures every `ShotEvery` s to `logs\<Name>-<stamp>-NN.png`.
4. Stops the game and server.
5. Prints the E3 lines of the log and the listener count, which must be 0.

```powershell
# 0. no-input login only (also measures the current load wait)
.\run_e3.ps1 -Name auto -AutoLogin -Seconds 150
# 1. E3.6 loading: the four gate packets only first (compare LOADWAIT with ~46 s)
.\run_e3.ps1 -Name load -AutoLogin -Seconds 150 -ServerArgs '--e3-load quests,daily'
#    then '--e3-load all' (adds pong, item level, ZoneIn); if unchanged, add '--e3-load-when spawn' or 'burst'
# 2. E3.1 movement (no input -> pings only; walking needs a human or stays for later)
.\run_e3.ps1 -Name move -AutoLogin -Seconds 120 -ServerArgs '--e3-load all --e3-move'
# 3. E3.2 monster: spawn at 10 s, despawn at 60 s
.\run_e3.ps1 -Name mon -AutoLogin -Seconds 150 -ShotEvery 10 -ServerArgs '--e3-load all --e3-monster --e3-script 10:spawn,60:despawn'
# 4. E3.3 allies + party list via duty helpers (then repeat with --e3-party partylist)
.\run_e3.ps1 -Name party -AutoLogin -Seconds 150 -ShotEvery 10 -ServerArgs '--e3-load all --e3-allies --e3-party helpers --e3-script 10:recruit,70:disband'
# 5. E3.4 full scripted fight
.\run_e3.ps1 -Name fight -AutoLogin -Seconds 180 -ShotEvery 5 -ServerArgs '--e3-load all --e3-move --e3-monster --e3-allies --e3-party helpers --e3-combat --e3-hate --e3-script 10:spawn,14:recruit,20:fight,120:disband'
# 6. E3.5 action requests (needs a key press by a human; rejection first)
.\run_e3.ps1 -Name act -AutoLogin -Seconds 240 -KeepGame -ServerArgs '--e3-load all --e3-monster --e3-actions reject --e3-script 10:spawn'
```

**Control file.** Any run can add `--e3-control logs\e3-control.txt`. Lines appended after the player spawns are executed: `spawn`, `despawn`, `recruit`, `disband`, `fight`, `stop`. Example: `Add-Content logs\e3-control.txt recruit`. Free-form lines for live probing without a restart:
- `ac <who> <cat> <p1..p4>`: ActorControl 921 from `player`, `monster`, `ally1`, `ally2` or a hex id;
- `acs <cat> <p1..p6>`: ActorControlSelf 522;
- `raw <PacketName> <who> <hex payload>`: any packet in `OPS`, size-checked.

**Monster rows.** `--e3-monster-rows <BNpcBase>,<BNpcName>,<ModelChara>` overrides 351/262/26 for a retry with a different model (the name is still read verbatim from the TC sheet).

**Manual flow.** Without `-AutoLogin`, click Start and select the character as in stage C.

**Captures.** `run_e3.ps1` runs `capture_window.py --process ffxiv_dx11.exe` (largest visible window of that image; a folder window titled like the game cannot match). It can also be run by pid or title:

```powershell
..\original-client-study\venv\Scripts\python.exe -B capture_window.py --pid <pid> --out logs\x.png
```

The pid is in `conn-watch.log`. The script is DPI-aware; for a DPI-unaware window the bitmap is the physical size (the self-test's 320×200 Tk window came back 1008×717). PrintWindow on a DX11 window may return black. The script then copies the window's screen rectangle instead and says so; that fallback needs the window visible and unobscured.

**What to look for (log `logs\lobby-b-<stamp>-<Name>.log`, grep `E3 `):**

| Step | Log line | Screen |
|---|---|---|
| E3.0 | `logs\launch-patches.log` lists 0x4ad3c1/0x4ad3c3/0x4ad823; lobby `ServiceLogin` then `GameLogin` within seconds, with no clicks | title flashes, then the Ul'dah loading screen |
| E3.6 | `E3.6 load packets sent after InitZone`, `E3 LOADWAIT x.xs` | loading screen much shorter than about 46 s |
| E3.1 | `E3 POS ping x=…` every 10 s; `POS move` when walking | — |
| E3.2 | `E3 MONSTER spawned id=0x40000001 index=1 … 星點栗鼠` then `MONSTER despawned` | a marmot about 4 m in front with the name 星點栗鼠 and an enemy nameplate, then it disappears |
| E3.3 | `ALLY recruited` × 2, `PARTY helpers set` | two Hyur NPCs beside the player; whether party-list rows appear is the key observation |
| E3.4 | `FIGHT start`, `HP 星點栗鼠 90/120 …`, `DEATH`, `FIGHT end` | player Blizzard animation (cast bar expected **absent**), damage numbers, ally cast bar, HP bar falling, death animation, GCD sweep on the hotbar if Blizzard is slotted (the hotbar is empty for this character, so the sweep may be invisible) |
| E3.5 | `ACTIONREQ op=473 {…}` and `rejected seq=` / `honoured seq=` | no hung action; a red log line for a rejection |

**Decision table:**

| Observation | Likely cause | Next try |
|---|---|---|
| `LAUNCH FAILED` with an AssertionError (RVA, bytes) | the exe copy differs, or an E3.0 site differs | rehash the copy; run without `-AutoLogin` |
| `-AutoLogin`: game sits on the title, no lobby `ACCEPT` | `[agent+0x89c]==1` branch, or the title UI not ready | run without `-AutoLogin` to confirm; then add the `0x4bb786` fallback patch |
| `-AutoLogin`: stops at 「要以…登入嗎？」 | auto-Yes stub not applied (old `launch_mem.py`) | check `launch-patches.log` lists `0x4b8080` |
| `-AutoLogin`: crash right after the character list | auto-Yes stub (re-entrant ReceiveEvent) | run with the stub removed (edit the E3 list) and click Yes once to confirm the rest |
| `-AutoLogin`: lobby reconnects repeatedly | auto-start re-fires after a lobby failure | read the first connection's log; fix the lobby step; run with `E3_AUTO_START` only |
| Character list shown, no `GameLogin` | `0x4af460` opens another dialog | run with `E3_AUTO_START=1` only and click once; trace `0x4af460` |
| Crash dialog right after `NpcSpawn` | CommonSpawn field rejected (ModelChara 26 + BNpcBase 351, customize, name) | note the stack frames and look them up in `e3_*.py` (`d.py <rva>`); retry with `--e3-monster-rows` (another verified BNpcBase/BNpcName/ModelChara triple), or probe single fields with the control file's `raw NpcSpawn …`; compare against `0xa8a420` reads |
| Crash on ally spawn only | subkind 9 path (duty director predicates `0x8533d0`/`0x8536d0`) or ModelChara 0 human NPC | `--e3-ally-subkind 0`; then the stack frames |
| Crash dialog with frames in `0xa7518e`/`0xa24740` region | helper ActorControlSelf | `--e3-party partylist` or `none` |
| Crash after PartyList | 3672-B layout, or leave/change-party logic | `--e3-party helpers`/`none`; compare `0xa83a80` |
| Disconnect right after a scrambled packet (198/166/872/921/136) | obfuscation state not as expected | check the InitZone mode byte in the tx .bin; try the same packet unscrambled-type (e.g. AoE vs Effect) |
| Effect sent, nothing visible | animation row missing (`0x8b928f`), target id wrong or upper half non-zero, or src not the player | check the `SEND Effect … src=` line; try `--e3-effect-flags 4` |
| Player animates but HP numbers missing | effect-entry layout | swap damage-type nibble; compare the Kawari sample |
| Monster HP bar unchanged | UpdateHpMpTp source not the monster | check the `src=0x4000…` on the HP sends |
| Monster does not die visually | category values (2/p1=2, 14) | try ActorControl 2 alone; then 14 with other params |
| Nameplate stays yellow during the fight | hate packets needed | rerun with `--e3-hate` |
| `LOADWAIT` still about 46 s with `all` | a different gate | try each item; trace from `0xc6c170` callers to the loading-screen fade |
| Client action hangs (key press, nothing happens) | wrong reply | `--e3-actions reject` vs `honour`; check `seq` |
| No GCD sweep visible | the test character's hotbar is empty | expected in no-input runs; E3.5 and the sweep need one human-assisted run (slot Blizzard, press it) |
| Any non-loopback connection | `run_e1.ps1` kills the game | record it in `conn-watch.log`; stop |

## 5. Likely first-run failures, ranked

1. **No party-list rows for the allies** (high). The mechanism is unproven, and the predicates want a duty director. The allies still fight.
2. **No cast bar on the player for the server-initiated Blizzard** (high, predicted by `0x897880`). The animation and damage should still play. This is a product decision (accept, or use a client plugin), not a bug.
3. **E3.0 auto-login stalls or loops** (medium). Three unknowns: `[+0x89c]`, title UI readiness and the `0x4af460` behaviour.
4. **Monster spawn crash or invisible model** (medium). CommonSpawn fields beyond the four measured anchors are Kawari 7.3; ModelChara/BNpcBase consistency is untested in TC.
5. **Loading wait unchanged** (medium-low). The gate is measured, but its link to the loading screen is inferred.
6. **Death or HP display wrong** (medium-low). Category parameter values are REFERENCE.
7. **Capture returns black** (medium). The fallback needs an unobscured window.
8. **E3.5 and the GCD sweep unobservable in no-input runs** (certain). The hotbar is empty and nothing presses a key; these two need one human-assisted run.

## 6. Self-tests

`..\original-client-study\venv\Scripts\python.exe -B test_e3.py` → **73/73** (console: `logs/selftest-e3-console.txt`). `test_zone_c.py` stays 40/40 and `test_lobby_b.py` 32/32 after the `zone_c.py` changes. `run_e3.ps1 -NoGame` was dry-run twice: the server received the flags, the capture loop logged "no window yet", and 0 listeners were left.

**Static checks:**
- **Opcodes and sizes:**
  - every E3 opcode sits at its expected handler slot in the exe dispatcher table, with the recorded size where one exists and a consistent scrambled flag;
  - all builder sizes match, including the AoE formula against the four recorded sizes.
- **Layouts:**
  - the NpcSpawn and Effect offsets read Kawari's captured samples;
  - the ActionRequest decoder reads Kawari's sample, and the 911/316 decoders read the live-log samples;
  - the NpcSpawn and DeleteActor handler instructions are disassembled from the exe copy.
- **ActorControl categories:** every category used exists in the 626-entry switch.
- **Sheets:**
  - the monster's BNpcName/ModelChara rows and the Western Thanalan binding;
  - the ally labels;
  - Action 142/7 fields.
- **Patches and tools:**
  - the three E3.0 patch sites, disassembled before and after, recorded in `launch_mem.py` and default off;
  - the auto-Yes stub: original 68 bytes match the exe copy, the stub decodes to `ReceiveEvent(…, 1, 3)` ending in `ret`, vtable slot 0 = `0x4bb6f0`, kind 3 → `0x4bd5d1`, and `0x4b8080` has exactly two callers;
  - the PNG writer;
  - a real PrintWindow capture of a throwaway Tk window with 8 colour bars, and `--process` image-name matching.

**Loopback checks.** One scripted run per flag against a fabricated client:
- **load:** the quest/daily/item-level packets come before PlayerSpawn; ping → 499 echo; 0xC9 → ZoneIn; `LOADWAIT` is logged.
- **move:** POS logging.
- **monster:** spawn/despawn with NPC segment source.
- **party:** recruit sends 2 spawns with subkind 9 and owner, helpers 276/257, and PartyList count 3; disband sends count 0, clears the helpers and deletes both allies.
- **fight:**
  - player and NPC ActorCast;
  - player Effect with seq 0 and ally Effects;
  - category 16 group 57 / 250;
  - monster HP falling to 0;
  - death 6/14/2, then delete;
  - hate on/off;
  - scrambled packets only after InitZone.
- **actions:** reject → 700 with p6 = seq; honour → Effect echoing seq.
- **control file:** only new lines are executed; free-form `ac`/`acs`/`raw` lines are sent with the right source and size.
- **load-when spawn:** the four gate packets come right after PlayerSpawn.
- **NpcSpawn target:** CommonSpawn target @0x10 is 0xE0000000, as in both Kawari captures.
- **recast timing:** category 16 follows the player's ActorCast and precedes its Effect.
- **Cleanup:** every run ends with no E3 thread alive and all sockets released.

These prove internal consistency only. They do not prove that the TC client accepts any packet.

## 7. Design note: Python protocol front ↔ existing .NET rules

**Goal.** The owner's minimum is automatic combat plus NPC party members. The existing .NET host (`docs/server-v31.md`; `Reimagined.Server`, `Reimagined.Combat`, `Reimagined.Runs`) already owns:
- job auto-casting strategies;
- AI companions using the same legal skill pools and resources as the player;
- monsters, quests and settlement.

The Python zone front should become a thin translator: the original client's packets in and out, with no game rules.

**Process boundary.**
- Two local processes:
  - `zone_c.py`, the protocol front on 54994/54995;
  - the .NET host, as today on its own loopback port, not 17431 during experiments.
- They are joined by one loopback TCP connection carrying newline-delimited JSON. Stdlib on both sides; no new dependency.
- The .NET side is authoritative and ticks the world.
- The front owns everything protocol-level:
  - sessions, spawn indices and entity-id mapping;
  - opcode and layout choices;
  - the scrambled-before-InitZone guard;
  - the client's sequence numbers.
- Either side restarting drops the session; the front then shows the player in town without NPCs.

**Messages, front → rules (player state in):**
- `hello {characterId, jobId, level}`
- `pos {x, y, z, rot, t}`, from 911/316
- `zone {territory}`
- `request {seq, actionId, target, kind}`, from 473/117/115, only when manual input is enabled
- `trigger {id, params}`, from ClientTrigger
- `command {recruit|disband|enterField|leave}`, from the control file or later a client UI hook

**Messages, rules → front (events out; the front maps ids):**
- `spawn {id, kind: enemy|ally, bnpcBase, bnpcName, name, modelChara, level, hp, mp, pos, rot}`
- `despawn {id}`
- `cast {source, actionId, castTime, target}` → ActorCast
- `effect {source, actionId, targets: [{id, damage|heal, element}], seqEcho?}` → Effect / AoE by target count
- `hp {id, hp, mp}` → UpdateHpMpTp
- `death {id, killer}` → ActorControl 6/14/2
- `recast {group, elapsed, total}` → ActorControlSelf 16
- `reject {seq, actionId, msg}` → ActorControlSelf 700
- `combat {on}` and `hate {entries}` → ActorControl 4, UpdateHate/UpdateHater
- `party {members}` → helper ActorControlSelf or PartyList, as chosen by E3.3
- `move {id, pos, rot}` → ActorMove 222, 16 B (layout to be measured)

**Recruitment as an explicit step.** `command recruit` makes the rules create the AI companions for the content being entered, using the same legal skill pools, prerequisites, job resources and auto-casting rules as the player. The rules then emit `spawn(ally)` + `party`. `disband` (or leaving the content) emits `party []` + `despawn`. Allies never exist outside a recruited party.

**Smallest end-to-end milestone: "auto-combat + 2 NPC allies vs field monsters outside Ul'dah".**
- The client enters Western Thanalan (territory 140) by InitZone.
- `recruit` spawns two allies.
- The .NET host spawns real resident monsters (星點栗鼠, BNpcBase 351 / BNpcName 262, at the bound placements).
- When the player comes near, the THM auto-cast strategy picks Blizzard/Fire by MP and element state, and the allies run their own job strategies.
- Every cast and effect is rendered by the original client.
- Kills grant progress through the existing settlement.

Needs:
1. E3 passes for spawn, effect, death and loading. The party rows are optional.
2. ActorMove 222 for NPC chase and follow.
3. Zone change into territory 140: InitZone with that territory, plus spawn positions from `data/territories`.
4. The JSON bridge and a .NET adapter that exposes per-tick events instead of HTTP snapshots.
5. Mapping .NET skill ids to TC Action rows. The project already binds Action rows for THM/BLM.

**Rough ordered work list:**
1. Run E3.0, then E3.6 → E3.2 → E3.4 → E3.3, and record the evidence.
2. Measure ActorMove (222) and ActorSetPos, and add NPC movement.
3. Zone into territory 140 at a bound aetheryte; carry position across the change.
4. Define the JSON bridge schema and write a .NET `ProtocolFrontAdapter` that consumes it, reusing the authoritative tick, combat and AI libraries.
5. Spawn the field's resident monsters from the existing bindings; hand aggro/hate to the rules.
6. Player auto-casting from the THM strategy; decide on the missing player cast bar (accept, or plugin).
7. Recruit/disband flow; party-list display per the E3.3 result.
8. Rewards and progress through the existing settlement; persistence through the existing career store.
9. Extend to BLM, then tank and healer allies; then the dungeons with an NPC party.

No bridge code exists yet.

## 8. Not done / open

- **Not yet identified or built:**
  - InitResponse opcode;
  - UpdateRecastTimes (895) layout;
  - the ActorMove layout check;
  - which sheet DataId (category 276) refers to;
  - the meaning of category 277;
  - proof that `0xe3cfc0` is the party-list display.
- **Ally binding gap:**
  - an original BNpcBase/appearance for the allies, e.g. Trust members, is not identified in the TC sheets;
  - the display names are verbatim BNpcName rows used only as test labels.
- **Movement with no input:** E3.1 movement beyond pings needs a human to walk, or a later server-driven ActorSetPos test.

## 9. Sources

- **Kawari d6b7f9b72edcf7acac3075f6df2243f71d08f4b3** (AGPL-3.0, 7.3 era), https://github.com/redstrate/Kawari (archived mirror).
  - Read before stage E3: `src/ipc/zone/{server/common_spawn.rs,server/actor_control.rs,client/client_trigger.rs}`, `src/bin/kawari-world.rs`, `src/world/connection.rs`, `resources/data/opcodes.json`.
  - Fetched for this stage: `src/ipc/zone/{client/action_request.rs,server/action_result.rs,server/npc_spawn.rs,server/actor_move.rs,server/effect_result.rs,server/status_effect.rs,mod.rs}`, `src/world/{actor.rs,lua.rs,chat_handler.rs,custom_ipc_handler.rs}`, `resources/scripts/actions/*.lua`, and the test captures `resources/data/tests/zone/{client/action_request.bin,server/action_result*.bin,server/npc_spawn.bin,server/tiny_mandragora.bin,server/effect_result.bin}`.
  - Local copies: `work/original-client-study/web/kawari_d6b7f9b/`.
- **Kawari HEAD 21c70a5b2aafd7b0becc0d935208718c7dc79d7b**: `party_misc.rs`, `enmity_list.rs`, `hater_list.rs`, `trust_information.rs` (`web/kawari_head/`); `resources/data/opcodes.yml` names (`web/kawari_opcodes.yml`).
- **Sapphire** (AGPL-3.0): `ThreePointThree` `ServerIpcs.h` (slot alignment); `develop` `Ipcs.h` (5.58: DailyQuests comment); develop `ServerZoneDef.h`, `CommonActorControl.h` (the local copy matches tag develop5.58 @ 3c6fccbad0016ca112603323b795935563b56f97). Local: `web/sapphire_*`, `web/sapphire_develop_ServerZoneDef.h`.
- **FFXIVClientStructs 296b9cb04ada288d4b4fc0f0376bc04695d22e3c** (MIT): `Buddy.cs`, `AgentHUD.cs`, `GroupManager.cs`, `PartyMember.cs`, `UIState.cs` (`web/cs/`).
- **Local:**
  - exe copy (static disassembly only);
  - TC sheets BNpcBase, BNpcName, ModelChara, Action, DawnGrowMember, DawnMember (read through `tools/job_audit/build_job_trials.py`);
  - `tools/engine_route/prepare_field_hunts.py` (Western Thanalan resident binding);
  - live log `work/original-client-run/logs/lobby-b-1796489465-c.log`.

No local path, user name or personal detail was sent to any external service. All fetches were plain public GETs.

## 2026-12-06 實機結果（主工作階段執行，全程無輸入）

性質：實機畫面證據，非真人試玩。三次執行皆以 `run_e3.ps1 -AutoLogin`，未使用滑鼠鍵盤控制；畫面由 `capture_window.py`（PrintWindow）擷取。每次只連 `127.0.0.1:54994` 與 `127.0.0.1:54995`；結束後遊戲與伺服器皆已關閉；安裝資料夾 232 檔與使用者文件 77 檔逐檔比對無變動。

1. `-Name auto`（修正前）：三個 E3.0 修補生效，免輸入到選角，但停在「要以 Local Tester 登入嗎？」（`logs/auto-1796520974-09.png`）。修正：`0x4b8080` 改為直接以 kind 3、值 0 呼叫 ReceiveEvent。
2. `-Name load --e3-load quests,daily`（修正後）：免輸入直接進入世界。`LOADWAIT 3.8s`（先前約 50 秒），即任務清單四個封包（398/503/682/698）確為載入等待的原因。紀錄 `logs/lobby-b-1796492630-load.log`。
3. `-Name fight --e3-load all --e3-move --e3-monster --e3-allies --e3-party helpers --e3-combat --e3-hate --e3-script 10:spawn,14:recruit,20:fight,100:disband`：`LOADWAIT 3.5s`；腳本全程執行完畢，用戶端未當機、未斷線。紀錄 `logs/lobby-b-1796492761-fight.log`。
   - 戰鬥中畫面（`evidence/original-client/e3-fight-party-castbar.png`）：左上出現「組隊」清單，第 1 列為玩家且顯示詠唱條「暴雪」（伺服器發起的施法在隊伍清單有詠唱條，與靜態預測「玩家詠唱條大概不會出現」不同；畫面中央的個人詠唱條是否出現未擷取到）；第 2 列為一名隊友（HP 110）。左側敵對清單出現「星點栗鼠」與血條。熱鍵列出現暴雪圖示且有冷卻遮罩。名牌顯示「1 級 阿爾菲諾」「1 級 阿莉塞」。
   - 戰後畫面（`e3-after-fight.png`）：MP 10000→8800（3 次施放 ×400，數字由用戶端依封包顯示）；敵對清單消失；隊伍清單第 2 列為「1 級 阿莉塞」。
   - 伺服器紀錄：3 輪後怪物 HP 0、死亡、3 秒後消失；100 秒時解散。

未確認或有缺口：招募 2 人但隊伍清單只多 1 列；怪物本體、傷害數字、施法動作與特效不在擷取到的鏡頭內（鏡頭朝向乙太之光，擷取間隔 15 秒）；隊友外觀為未著裝人形（外觀綁定未做）；解散後畫面未檢視；手動按技能（E3.5）未測。
