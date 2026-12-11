# Original client: event, shop, aetheryte and quest packets (TC 7.3, static analysis)

Date 2026-12-06. This is read-only static work. Nothing was launched, no port was bound and no existing source was edited. Mounts are out of scope; another agent owns them.

**Exe.** The analysed file is `work/original-client-run/game/ffxiv_dx11.exe`, build `2026.11.05`. It is byte-identical to `work/original-client-study/ffxiv_dx11.exe`, SHA-256 `d0a0673b3869f208b786fdc4741174b8ea27e6604d441df82c6b5fcd2d1ead10`. All addresses are RVAs; add 0x140000000 for a VA. Server opcodes come from `data/original-client/opcodes-tc-7.3.json` (mode 0, not obfuscated).

**Tools.** All scripts are in `work/event-re/`. Run them with `work/original-client-study/venv/Scripts/python.exe -I -B`.

| Script | Purpose |
|---|---|
| `d.py RVA[:len]` | disassembler over the e2_pe loader |
| `sends.py` → `sends.txt` | client event-request builders and their opcode/size immediates |
| `sigscan.py` → `sigscan.txt` | FFXIVClientStructs signatures matched against TC |
| `goid.py`, `spawnscan.py`, `spawnscan2.py` | GameObjectId and NpcSpawn-kind searches. They found nothing conclusive; they are kept so nobody repeats them. |
| `lua_probe.py` → `lua_probe_*.txt` | summarises TC Lua scenes from the existing AST index. Nothing is executed. |
| `sheets_probe.py` → `sheets_probe.txt` | LogMessage rows and handler-sheet row ranges |
| `*.asm` | raw disassembly of the functions cited below |

**Code.** The two files below are new and standalone; nothing imports them yet.

- `work/original-client-run/event_packets.py`: pure encode/decode.
- `work/original-client-run/test_event_packets.py`: 91/91 checks pass with `-I -B`. They include the Kawari sample bins and the exe immediates at 0xb7190a, 0xa1c5ac, all 9 return opcodes in 0xa6c6f0, all 8 yield opcodes in 0xa6cb30, the 0x808210 sizes, and the yield-bit set/test at 0xb41e00 and 0xb67ea0.

These are engineering checks. They do not prove the client accepts any sequence.

**Labels.**

- **MEASURED**: read from TC exe code (address given) or from TC sheets and Lua.
- **REFERENCE**: from Kawari, Sapphire or FFXIVClientStructs (trees under `work/world-evidence-pack/.../repositories/` and `research_arr_followup/arr_server_sources`). These are emulators, not truth.
- **INFERRED**: deduced from slot order or code shape.

## 0. Summary for implementers

1. **An event has three parts: start, scenes and finish.**
   - The server sends EventStart **721**, then one or more EventPlay (**502**-family) scenes, then EventFinish **177**.
   - The client ignores EventPlay unless the current event (EventFramework +0x3ce8) equals the scene's handler. That field is set only by EventStart. MEASURED 0xb67d90.
   - EventFinish must echo the start's handler, type and arg, or the queue entry is not matched. MEASURED 0xb68893–0xb688a3.
2. **When a scene ends, the client sends an EventReturn.**
   - The opcode is **710** for 2 or fewer params, then 486, 702 and so on. Layout: {handler, scene u16, status u8, count u8, params}.
   - The server reads the Lua return values from it, then plays the next scene or finishes.
   - The player stays locked until EventFinish arrives (INFERRED from the current-event field being cleared only in 0xb687b0).
3. **Mid-scene server answers use a yield/resume pair.**
   - When Lua yields, the client sends EventYield (**147** family) and the wrapper 0xb41e00 sets handler+0x90 mask 0x01.
   - The server answers with **399** (the resume family, slots 354–361). 0xb67ea0 accepts it only while mask 0x01 is set, and clears it.
   - The shop is **not** known to use this pair. ExecuteBuy goes through 0xb41dd0, which sets a different bit (mask 0x04) and resumes the Lua scene locally through EventSceneModule 0x16b3e80. What the Lua then sends is untraced (U3). Kawari's reply is an EventPlay, not a resume (REFERENCE).
   - Opcodes 752 and 168 are members of this family. Calling them ResultDialog or DesynthResult elsewhere is a naming guess.
4. **Talk request: opcode 766, 16 B, {u64 target, u32 handler, u32 0}.**
   - The decision is per **event handler**, not per object. In 0xb71640, rbx = the selector entry's EventHandler (+0x20) and vfunc +0x658 is called on that handler with the target as an argument. When the result has bit 2 set, the client starts the event itself (0xb67ff0) and sends nothing. MEASURED 0xb717e5 / 0xb718ec / 0xb7190a.
   - Two separate questions follow. Is the NPC object client-placed (exists with no spawn packet)? Is its handler client-local (no 766)? Neither is settled; see §8 check 1.
5. **Teleport request:** ClientTrigger **119**, command **202** (0xCA), p1 = aetheryte id, p2 = 1 when using an Aetheryte Ticket (item 7569), p3 = sub-index. MEASURED 0xa1c5ac.
6. **Quest state packets.** Login sync sends 398 (30 active entries), then 503 (751-byte completed bitmask, then 64-byte map-marker bitmask), then 820 (tracker). At runtime the server sends 718 (one slot) and 419 (complete flag).
   - Bit order is MSB-first: `byte = id >> 3`, `mask = 0x80 >> (id & 7)`. MEASURED 0xa8c244.
   - Quest ids on the wire are `row - 0x10000`.

## 1. Dispatch and handler addresses (MEASURED)

| Server opcode(s) | Dispatch case | Handler → processor | Notes |
|---|---|---|---|
| EventPlay 502 / 221 / 647 / 588 / 764 / 349 / 626 / 946 | 0x17c2ee6 | 0xa6d130 → ProcessEventPlay 0xb67d90 | The recorder at 0x808210 gives the sizes. Only buffers the scene: object +0x3d10, scene +0x3d18, flags +0x3d20, params +0x3d28, count +0x4124. |
| EventStart 721 | 0x17c3085 | 0xa6d360 → 0xb67ff0 | Aborts through 0xb75540 in three cases (see §2). |
| EventFinish 177 | 0x17c30ba | 0xa6d3c0 → 0xb687b0 | Clears the current event. Special case: type 0xa with result 0x3c. |
| Resume 399 / 958 / 752 / 168 / 759 / 184 / 879 / 574 (slots 354–361) | 0x17c2f43 | 0xa6d220 (HandleEventYieldPacket) → 0xb67ea0 → vfunc 40 | Requires handler+0x78 == scene and handler+0x90 mask 0x01 (MEASURED 0xb67ec5–0xb67ede). |
| 276 / 439 / 551 / 529 / 112 / 517 / 593 / 779 (slots 345–352) | 0x17c2f29 | 0xa6d1c0 → 0xb67e50 → vfunc 37 | Scene check only. Purpose unknown. |
| 441 (slot 388) | 0x17c2f65 | 0xa6d290 → 0xb67f10 → vfunc 39 | Checks and clears the yield bit. Layout: {handler, scene, u8, string from +7}. INFERRED: the reply to a string yield. |
| ObjectSpawn 786 | (spawn) | 0xa84570 | Matches the ClientStructs HandleSpawnObjectPacket signature. |
| QuestActiveList 398 | 0x17c30e7 | 0xa8bbf0(payload, 30) | |
| UpdateQuest 718 | 0x17c30fa | 0xa8be40 | |
| QuestCompleteList 503 | 0x17c3118 | 0xa8c070(p, 0x2ef) + 0xa8c1b0(p+0x2ef, 0x40) | |
| QuestCompleteFlag 419 | 0x17c313c | 0xa8c220 | |
| QuestTracker 820 | 0x17c3413 | 0xa8ca70(p, 10) | |
| ActorControlSelf cat 203 | 0xa7c27d | Telepo 0xa1cb50(p1, p2, p3) | Meaning is REFERENCE (Kawari TeleportStart {insufficient_gil, aetheryte}). |
| ActorControlSelf cat 509 | 0xa7c0e5 | 0xa4c520(p1, p2 != 0) | Meaning is REFERENCE (Kawari LearnTeleport {id, unlocked}): the attune bit. |

ClientStructs signatures found in TC are listed in `sigscan.txt`. Highlights:

| Function | RVA |
|---|---|
| GetEventHandlerById | 0xb726b0 |
| CheckInteractRange | 0xb709f0 |
| GetEventMapMarkers | 0xb70380 |
| Telepo.Teleport | 0xa1c4b0 |
| UpdateAetheryteList | 0xa1b8d0 |
| ShopEventHandler.ExecuteBuy | 0x163d700 |
| QuestManager.Instance | 0x295a0e0 |
| IsQuestComplete | 0xde800 |
| GetQuestSequence | 0xc6c850 |

## 2. Server → client layouts

All offsets are from the payload start, after the 0x10 IPC header.

| Opcode | Name | Size | Layout | Confidence |
|---|---|---|---|---|
| 721 | EventStart | 24 | +0 target u64, +8 handler u32, +0xc event type u8, +0xd flags u8, +0x10 arg u32 | MEASURED reads; type values are REFERENCE |
| 502 / 221 / 647 / 588 / 764 / 349 / 626 / 946 | EventPlay ×2 / 4 / 8 / 16 / 32 / 64 / 128 / 255 params | 40 / 48 / 64 / 96 / 160 / 288 / 544 / 1048 | +0 target u64, +8 handler, +0xc scene u16, +0x10 scene flags u64, +0x18 count u8, +0x1c params u32[] | MEASURED. The 946 size is 1048 in the recorder; Kawari says 1052. |
| 177 | EventFinish | 16 | +0 handler, +4 type u8, +5 result u8, +8 arg u32 | MEASURED |
| 399 / 958 / 752 / 168 / 759 / 184 / 879 / 574 | EventResume ×2…255 (answer to a client yield only) | 16 / 24 / 40 / 72 / 136 / 264 / 520 / ~1032 | +0 handler, +4 scene u16, +6 resume id u8, +7 count u8, +8 params | Layout MEASURED; per-opcode capacity INFERRED from slot order |
| 786 | ObjectSpawn (EObj) | 64 | See the table below | MEASURED reads |

**EventStart behaviour.** Measured in 0xb67ff0:

- It aborts through 0xb75540 in three cases:
  - the handler is not found by 0xb726b0 and the type is not 7;
  - the target equals `0x00000000E0000000`;
  - the target object is not found by the binary search 0x99b4e0. That function searches the object table at objmgr+0x1998 (count +0x4cc8) and compares each object's GetGameObjectId (vfunc +8) with the u64.
- **The target must be an object that the client currently has.**
- The handler lookup 0xb726b0 accepts ids whose sheet row exists (INFERRED). Handler-id types are listed in §4.
- It consumes a matching client pending request (fw+0x3c88 handler, +0x3c90 target, +0x3c98 type, +0x3c9c arg) and sets fw+0x3ce8 = handler.

**ObjectSpawn 786 offsets** (MEASURED from the 0xa84570 reads):

| Offset | Field |
|---|---|
| +0 | spawn index u8 |
| +1 | object kind u8 (0xb takes a separate branch) |
| +2 | targetable u8 |
| +3 | hidden u8 |
| +4 | EObj base id u32 |
| +8 | entity id u32 |
| +0xc | layout id u32 |
| +0x10 | event id (handler) u32 |
| +0x14 | owner id |
| +0x18 | gimmick id |
| +0x1c | radius f32 |
| +0x22 | rotation u16 |
| +0x24 | fate u16 |
| +0x26 | event state u8 |
| +0x2c | arg1 u32 |
| +0x30 | arg2 u32 |
| +0x34 | position (3 × f32) |

The handler also tests whether the event id field equals 1, and base id 0x1e8f31 has a special case. The individual kind branches were not fully read (open item U5).

**Scene flags** (REFERENCE, Kawari):

| Flag | Value |
|---|---|
| NO_DEFAULT_CAMERA | 0x1 |
| CONDITION_CUTSCENE | 0x400 |
| HIDE_UI | 0x800 |
| HIDE_HOTBAR | 0x2000 |
| DISABLE_SKIP | 0x80000 |

Kawari's shop scene uses 0x2001 = 8193.

**Event types** (REFERENCE, Kawari): Talk 1, Emote 2, WithinRange 10, OutsideRange 11, EnterTerritory 15, ActionResult 18, Say 23, TableGame 24. Type 7 is special in TC code (MEASURED: it bypasses the handler-not-found abort).

## 3. Client → server layouts (MEASURED send sites)

The client sends through 0xa6c6f0, 0xa6cb30, 0xa6cef0 and 0xa6d030. These functions send nothing when the global test byte (rip-relative, value 4) is set.

| Opcode(s) | Name | Size | Layout | Send site | Confidence |
|---|---|---|---|---|---|
| 766 | Talk / start request | 16 | u64 target, u32 handler, u32 0 | 0xb718ec (InteractWithHandlerFromSelector 0xb71640), opcode at 0xb7190a | MEASURED. Type 1 is chosen there. |
| 994 | Emote start? | 16 | u64 target, u32 handler, u16 | 0xb6387a | MEASURED layout; meaning INFERRED (`r9b = 2`) |
| 434 / 364 | WithinRange? / OutsideRange? | 24 | u32 arg, u32 handler, f32 x, y, z | 0xb64540 / 0xb64df4 | MEASURED layout; meaning INFERRED |
| 506 | EnterTerritory? | 8 | u32 handler | 0xb6559f | MEASURED layout; meaning INFERRED |
| 280 | ? | 8 | u32 handler, u8 | 0xb65c06 | MEASURED layout |
| 953 | ActionResult? | 24 | u64 target, handler, u32, u8 | 0xb65fa5 | MEASURED layout; meaning INFERRED |
| 246 | Say? | 16 | u64 target, handler, u32 | 0xb66fa9 | MEASURED layout; meaning INFERRED |
| 710 / 486 / 702 / 921 / 522 / 791 / 589 / 872 | EventReturn ×2 / 4 / 8 / 16 / 32 / 64 / 128 / 255 | 16 / 24 / 40 / 72 / 136 / 264 / 520 / 1032 | handler, scene u16, u8 status (handler +0x94), u8 count, params | 0xa6c6f0, called from scene end 0xb3f100 and 0xb7496b | MEASURED |
| 512 | EventReturn + 32-byte block | 72 | as above with ≤8 params at +8, block at +0x28 | 0xa6c6f0 | MEASURED. Nothing is sent when count > 8. |
| 147 / 335 / 175 / 619 / 186 / 737 / 438 / 385 | EventYield ×2…255 | 16 / 24 / 40 / 72 / 136 / 264 / 520 / 1032 | handler, scene u16, u8 yield id, u8 count, params | 0xa6cb30 via the wrappers at 0xb41e00 | MEASURED |
| 895 / 775 / 454 | String yield ≤8 / 16 / 32 chars | 16 / 24 / 40 | handler, scene, u8 yield id, string from +7 | 0xa6cef0 (wrapper 0xb41e40) | MEASURED |
| 639 | String yield + u64 | 48 | handler, scene, u8, u64 at +8, 32-byte string at +0x10 | 0xa6d030 (wrapper 0xb41e80) | MEASURED |
| 119 cmd 202 | Teleport | 32 | cmd 0xCA, p1 aetheryte, p2 ticket flag, p3 sub-index, p4 0 | 0xa1c5ac / 0xa1c7cb via 0xa6ed60 | MEASURED. Ticket item 0x1d91 = 7569. |

Client-local events (handler +0x6c bit 2) are finished locally through 0xb687b0 and never send an EventReturn. Each event-start sender also has a client-local branch that calls 0xb67ff0 directly.

Several of the client opcode numbers above also appear in the json's server "obfuscated_opcodes" list. Mode 0 is in use, so this was only noted.

## 4. Handler-id ranges

The ranges are MEASURED from TC sheet row ids, which already include the type prefix for every sheet except Aetheryte. The Aetheryte prefix 0x50000 is REFERENCE (Kawari and ClientStructs); the Aetheryte sheet rows are 0..238 and no exe site was cited.

| Type | Sheet | Row range | Count |
|---|---|---|---|
| 0x01 | Quest | 65536..70952 | 5417 |
| 0x02 | Warp | 131072..131613 | |
| 0x04 | GilShop | 262144..263290 | 1107 |
| 0x05 | Aetheryte | 0x50000 \| 0..238 (prefix REFERENCE) | 239 |
| 0x06 | GuildleveAssignment | 393216..393252 | |
| 0x09 | DefaultTalk | 589824..601131 | |
| 0x0B | CustomTalk | 720896..721854 | |
| 0x1B | SpecialShop | 1769472..1770977 | |

Handler id = `(type << 16) | row`, read at EventHandler +0x20 (the type also sits at +0x64).

**Target ids.** A GameObjectId is a u64: the low u32 is the object id and byte 4 is the type (REFERENCE ClientStructs).

- Server-spawned actors use (entity id, 0).
- Client-local ENpcs (EntityId 0xE0000000, BaseId ≠ 0) use (ENpcBase id, type 1).

So 766 from a client-placed ENpc carries the ENpcBase id with type 1 (INFERRED from ClientStructs plus the 0x99b4e0 compare).

## 4a. Actor kinds: ENpc vs BNpc, EObj and aetherytes

**ObjectKind numbering** (REFERENCE: FFXIVClientStructs `GameObject.cs` enum; Kawari `common_spawn.rs` uses the same numbers):

| Kind | Value |
|---|---|
| Pc | 1 |
| BattleNpc | 2 |
| EventNpc (ENpc) | 3 |
| Treasure | 4 |
| Aetheryte | 5 |
| GatheringPoint | 6 |
| EventObj (EObj) | 7 |
| AreaObject | 11 (0xb) |

**NpcSpawn (server opcode 198, 656 B)**, layout as in `work/original-client-run/e3_exp.py p_npc_spawn`:

- kind byte at packet +0x81 and subkind at +0x82 (zone_c.py uses 1/4 for players and the existing BNpc path uses kind 2);
- base id at common +0x30 and name id at common +0x34;
- common +0x40 is written as 0 by our code. ClientStructs names it EventId (REFERENCE). For an ENpc it would carry the handler id that 766 later quotes.

Whether TC accepts kind 3 (ENpc) through NpcSpawn is not measured. The TC handlers 0xa8a2f0 and 0xa8a420 only queue the packet as a deferred record type 2, and the consumer was not found. Kawari spawns EventNpc through NpcSpawn (kind 3) only for its "dropin" layers. Label: REFERENCE.

**EObj and aetherytes.**

- ObjectSpawn 786 carries the kind byte at +1 (§2). The TC handler 0xa84570 takes a separate branch for kind 0xb, which is AreaObject in the enum above (branch MEASURED, name REFERENCE).
- Kawari spawns EObjs through 786 with kind 7 (EventObj) and only when EObj PopType == 1 (REFERENCE).
- Retail aetherytes have ObjectKind 5 (Aetheryte) in ClientStructs. In layout files they are EObj entries with the Aetheryte handler (REFERENCE). Whether TC creates the Ul'dah aetheryte locally or needs a 786 is open (U1, §8 check 1).
- If a server spawn is needed, use kind 5 with event id 0x50000 | id (INFERRED).

## 5. Quest packets (MEASURED handler reads)

QuestManager is at 0x295a0e0. Fields:

- +0x10: QuestWork[30] × 0x18;
- +0x2E0: completed bitmask, 751 bytes;
- +0x5CF: unlocked map markers, 64 bytes;
- +0x708: tracker.

| Opcode | Name | Sent / read size | Layout |
|---|---|---|---|
| 398 | QuestActiveList | 480 | 30 × 16-byte entries (see below). 0xb69140 is called per entry. Kawari's layout differs: bitflags at +5. |
| 718 | UpdateQuest | 24 (read to 0x14) | +0 u8 slot (<30), +4 one 16-byte entry. See the rules below. |
| 503 | QuestCompleteList | 816 (815 read) | 751-byte completed bitmask + 64-byte marker bitmask, both MSB-first |
| 419 | QuestCompleteFlag | 8 | +0 quest u16, +2 u8 (≠0 sets the completed bit, 0 clears it), +3 u8 (passed to 0xb69520, notification), +4 / +6 marker ids to set or clear. Sapphire sends 1, 1. |
| 820 | QuestTracker | 24 (20 read) | 10 × {u8 active/type, u8 index into the active list} |

Each 398 entry:

| Offset | Field |
|---|---|
| +0 | quest u16 (row − 0x10000) |
| +2 | sequence u8 |
| +3 | flags u8 |
| +4 | AcceptClassJob u8 (stored at client +0xa) |
| +6 / +8 | map-marker ids u16; set or clear bits in +0x5CF |
| +0xa..+0xf | 6 UI8 variable bytes (UI8AL/AH/BL/BH… used by the Lua GetTodoArgs and GetEventItems) |

UpdateQuest 718 rules:

- Quest id 0 clears the slot.
- A different id on an occupied slot is ignored; clear the slot first.
- Sapphire removes a quest with id 0 and sequence 0xFF (REFERENCE).

Slot 367 (opcode 956) also touches the marker bitmask; it was not analysed.

## 6. Minimal sequences

Every sequence below is a design assembled from the MEASURED layouts plus REFERENCE behaviour. **None has been seen working on the TC client.**

### 6a. DefaultTalk

- **Server branch** (the target is a server-spawned BNpc/ENpc, or its entry is not client-local):
  1. C→S 766 {target, handler 0x9xxxx}.
  2. S→C 721 {target, handler, type 1, flags 0, arg 0}.
  3. S→C EventPlay 502 {target, handler, scene 0, flags 0, params []}.
  4. The client plays the DefaultTalk Lua and sends 710 {handler, scene 0, status, results}.
  5. S→C 177 {handler, type 1, result 1, arg 0}. The player is unlocked.
- **Client-local branch:** nothing reaches the server. This is what "ENpc talk works with no server code" would look like.

### 6b. Gil shop (handler 0x4xxxx)

1. **Open.**
   1. C→S 766.
   2. S→C 721.
   3. S→C EventPlay scene 0 (greeting), then scene 10 with flags 0x2001 and params = buyback list or `[0]`. The scene numbers are REFERENCE (Kawari).
2. **Buy.** The client's ExecuteBuy (0x163d700) builds `[1, index, count]` and resumes the Lua scene locally through 0xb41dd0 (sets handler+0x90 mask 0x04, then EventSceneModule 0x16b3e80); MEASURED. **The wire carrier is not traced (U3)**. REFERENCE (Kawari): a client packet arrives with results [mode 1 buy or 2 sell, index, qty], and the server answers with the packets below, ending in a new EventPlay, not a resume. Server reply, in Kawari order (all REFERENCE):
   1. 835 gil slot update;
   2. 836 {ctx 0xFFFFFFFF, type 6};
   3. 835 item slot;
   4. SystemLog 488-family, row **1687** "以Gil的價格買入了「」×", params [item, qty, qty × price], handler = shop id (row text MEASURED from the TC sheet; params REFERENCE);
   5. resume or EventPlay scene 10, flags 8193, params [1, 100].
   - Layouts for 835/836/488 are in `docs/original-client-inventory-packets.md`.
3. **Sell.** Kawari order:
   1. 835 gil;
   2. 835 emptied slot;
   3. 596 Update gil;
   4. 596 Discard (dst 0xFFFF);
   5. 464 finish;
   6. log **1688**;
   7. scene 10 with params[0] = 2, params[1] = 0.
   - Buyback uses log row 1689.
4. **Close.** The client returns from scene 10 (710). S→C scene 255 or directly 177.

### 6c. Aetheryte (handler 0x50000 | aetheryte row)

1. **Attune** (first talk). C→S 766. If the aetheryte is not attuned:
   1. S→C ActorControlSelf 509 (aetheryte id, 1). This sets the attune bit through 0xa4c520; meaning REFERENCE.
   2. 721, then EventPlay. The TC Lua `transport/aetheryte.luab` OnScene00003 contains the attune presentation (SystemTalk, LogMessage, PlayVfx, HowTo); MEASURED from the AST. Kawari instead plays scene 0.
2. **Menu.** S→C EventPlay scene 0 with flags 0x2000 and params `[0]`.
   - OnScene00000 is the menu (YesNoAddon, Menu, favourites) and returns up to 14 values (MEASURED AST).
   - The client returns [menu option, decision] (REFERENCE).
   - S→C 177.
3. **Teleport** (from the menu or the Teleport window).
   1. C→S ClientTrigger 119 {202, aetheryte, ticket, sub-index}.
   2. S→C ActorControlSelf 203 (insufficient-gil flag, aetheryte) (REFERENCE TeleportStart).
   3. The client casts action 5 (Teleport) (REFERENCE).
   4. The server changes zone with the existing zone-change path.
   - The Teleport window list comes from the attune bits plus UpdateAetheryteList 0xa1b8d0. Its data source packet is not traced (U6).
- **Aetheryte objects are EObjs.** Kawari spawns EObjs only for PopType 1 and treats planevent objects as client-placed, so it is INFERRED that the Ul'dah aetheryte is client-local in TC. The `c1` frames show an aetheryte rendered with no server ObjectSpawn, but that evidence is not conclusive (§8 check 1). For a server-spawned EObj, use 786 with event id = 0x50000 | id.

### 6d. Quest (example SubWil000 = row 65685, handler 65685)

1. **Login sync**, after the zone-in packets:
   1. 398 with all active entries;
   2. 503 with the completed and marker bitmasks;
   3. 820 tracker.
   - Before this was written, other code sent 398/503 empty and 682/698 zeroed (see `original-client-features.md`).
2. **Accept.**
   1. C→S 766 on the quest-giver with handler 65685. The quest appears in that NPC's event list through ENpcBase ENpcData.
   2. S→C 721, then EventPlay scene 0.
      - The Lua OnScene00000 runs QuestOffer + QuestAccepted and returns 1 value (MEASURED AST).
      - The ClsThm001 scene 0 uses YesNo + IsQuestAcceptQualified.
   3. C→S 710 [1 = accepted] (Sapphire: result[0] == 1).
   4. S→C 718 {slot, entry (quest 149, seq 1 or SeqFinish 0xFF, variables)}, then 820 tracker, then 177.
3. **Progress.**
   - Each step sends 718 with a new sequence and variable bytes.
   - SubWil000 scene 1 is an NpcTrade returning 4 values.
   - The UI8 bytes at +0xa feed GetTodoArgs and GetEventItems.
4. **Complete.**
   1. C→S 766 on the turn-in NPC.
   2. S→C 721, then scene 100. OnScene00100 runs QuestReward + QuestCompleted and returns 2 values: [1 = complete, optional reward index].
   3. S→C:
      1. 718 {slot, id 0} to clear the slot;
      2. 419 {149, 1, 1, markers};
      3. reward packets (exp, gil 835/596, items, in the inventory doc);
      4. 820;
      5. 177.
   - Order REFERENCE (Sapphire QuestMgr).
5. **Map markers.**
   - Per quest: the +6 / +8 marker ids in each 398/718 entry.
   - Globally: the 64-byte marker bitmask in 503.
   - GetEventMapMarkers is at 0xb70380 (not read).

### 6e. Cutscenes

A cutscene is an EventPlay whose Lua scene calls PlayCutScene or BeginCutScene / EndCutScene. The TC Lua has 2995 PlayCutScene calls and about 2338 BeginCutScene / EndCutScene calls (MEASURED AST).

- The server sends EventPlay with CONDITION_CUTSCENE | HIDE_UI | NO_DEFAULT_CAMERA (REFERENCE flag meanings).
- It waits for the 710 return, then continues.
- Opening cutscenes run under the opening director (EventStart type 15 EnterTerritory, as in Kawari's `event_start.bin`, handler 0x130003).
- No TC-specific cutscene packet beyond the EventPlay family was found.

## 7. Open unknowns

| # | Unknown | What was tried | Label |
|---|---|---|---|
| U1 | Whether retail-placed ENpcs and EObjs (planevent / planmap layers) are created by the client with no server spawn. If they are, NpcSpawn for ENpcs and ObjectSpawn for aetherytes are unnecessary, and sending them may duplicate actors. | The NpcSpawn handlers 0xa8a2f0 and 0xa8a420 only queue the 0x290-byte packet (deferred record type 2); the consumer was not found (scans `spawnscan*.py`). Kawari spawns ENpcs only for "dropin" layers and EObjs only for PopType 1. | REFERENCE / INFERRED |
| U2 | NpcSpawn kind 3 (ENpc) acceptance and the meaning of common +0x40 (ClientStructs: EventId) | as above | REFERENCE |
| U3 | Wire carrier for shop buy and sell: yield 147-family vs return 710-family, and whether the reply must be a resume or an EventPlay | ExecuteBuy → 0xb41dd0 (mask 0x04, distinct from the yield mask 0x01) → EventSceneModule 0x16b3e80 not traced to 0xa6cb30 / 0xa6c6f0 | REFERENCE (Kawari: client yield, server EventPlay) |
| U4 | EventFinish tail after 0xb68a03; how the result byte and the type 0xa / result 0x3c special case affect the unlock | partial read | MEASURED in part |
| U5 | ObjectSpawn kind branches (0xb and others) and the base 0x1e8f31 special case | partial read | MEASURED in part |
| U6 | The packet that fills the Teleport window list (fees, favourites); the meaning of p3 sub-index | UpdateAetheryteList 0xa1b8d0 found, not read | open |
| U7 | Purpose of slots 345–352 (276…779), slot 388 (441) and slot 367 (956) | dispatch traced only | open |
| U8 | EventPlay ×255 exact size (1048 vs 1052) and the per-opcode capacity of the resume family | recorder read; slot order | MEASURED / INFERRED |
| U9 | Meaning of client opcodes 280, 953, 246, 994, 434, 364, 506 | send sites only | INFERRED |
| U10 | Whether the server must also send Condition / ActorControl to lock movement during events (Kawari sends a Conditions packet only after walk-in) | not traced | REFERENCE |

## 8. Owner checks: only a real session can settle these

Each check is run by the owner, who launches the local route as in `docs/original-client-play.md`. Record the bridge log (opcodes in both directions) and a screenshot.

1. **Are the aetheryte and townspeople client-placed, and are their handlers client-local?** Record two separate outcomes: (a) the object exists and is targetable with no spawn packet from us; (b) Interact does or does not send 766.
   - Zone into Ul'dah – Steps of Nald with the current server, which sends no ObjectSpawn.
   - Stand at the Aetheryte Plaza and target the aetheryte with Tab or a click.
     - If it targets and shows its name, it is client-local.
     - Then press Interact. If the bridge log shows C→S **766** with handler 0x5xxxx and target type 1, the server branch works; otherwise the event is local.
   - Do the same with any named townsperson (an ENpc with a DefaultTalk) and note the 766 handler (0x9xxxx), or that nothing was sent.
2. **Talk round trip.** Implement 6a, talk to an NPC that sent 766, and confirm the dialogue appears and the player can move after the 177. Also send the 177 with a wrong arg and confirm the player stays locked (this validates the echo rule).
3. **Shop.** Implement 6b on the Ul'dah gil shop NPC. Buy 1 item and log which opcode family carries [1, index, qty] (settles U3). Confirm log 1687 shows.
4. **Teleport.** Open the Teleport window and choose an attuned aetheryte. Confirm ClientTrigger 119 cmd 202 arrives with the aetheryte id. Reply 203 and confirm the cast starts. Note what fills the list (U6).
5. **Quest.** Send 398 / 503 / 820 at login with one active quest and one completed quest. Confirm the Journal shows them, the duty list shows the tracker, and the map marker appears. Then accept SubWil000 through 6d and confirm 710 returns [1].

## 8a. E13 live measurements (2026-12-06, no human input)

Details and run names in `docs/original-client-play.md` E13; frames in `evidence/original-client/e13-*`. Quest steps below were driven by labelled server-side TEST AIDs (`questop`, `OF_QUEST_TEST_AID=1`), not by a Talk click.

| # | Answer | Label |
|---|---|---|
| U1 | **The client places standing ENpcs itself.** With no NpcSpawn at all (e13-n1, 130 THM guild) the frame shows 雅雅羅庫, 瑪瑪涅, 伊拉斯馬斯 «行會接待員» and the client's own gold「!」quest markers. | MEASURED, confirmed in frame (`e13-n1-no-server-npc-spawn-thm-guild-client-placed-npcs-quest-marker.png`) |
| U2 | **NpcSpawn kind 3 is accepted and rendered**, so sending it duplicates the client-placed NPC. With `OF_NPC_TEST_OFFSET=1.5` the copies of 可可巴尼 and 可可比格 stand 1.5 m beside the originals (e13-q3). Without the offset (e13-n2, 60 spawns) they overlap exactly and nothing changes visibly. +0x40 meaning still open. | MEASURED, confirmed in frame (`e13-q3-u2-server-spawned-npc-copies-offset-1.5m-crop.png`) |
| decision | the front no longer sends ENpc NpcSpawn by default; `OF_NPC_SPAWN=1` turns the batch back on (for ENpcs the client does not place, e.g. dropin layers — none verified yet) | code (`bridge_front._events_spawn`) |
| G7 | 398 / 503 / 820 sent **after** PlayerSpawn on a re-login with an active quest are accepted: tracker 0/3 ×3 at +1.9 s | MEASURED, confirmed in frame (`e13-q2-tracker-strip-relogin-0of3-progress-report.png`) |
| 718 / 820 / 419 without an open event | accepted; tracker moves accept → 「和可可比格對話」 → kill counters → 「向咒術士行會的可可布奇報告」 → gone on 419 | confirmed in frame (e13-n2, q2, q3) |
| kill credit | 9 UpdateQuest from kills in 141 (大黃蜂, 星點栗鼠, 猛烈鼩鼱); tracker 1/3, 1/3, 2/3 … done | MEASURED + confirmed in frame |
| turn-in reward | 718 clear, 419, 835 ×2, 488 ×2, 820: chat 「獲得了「葡萄乾」×5」「獲得了「楓木方盾」」; save `completed [65881]`, items in bag | confirmed in frame + MEASURED save |
| G8 (new) | no quest-EXP packet is sent at turn-in; the client shows no EXP line for the quest | INFERRED from the packet list |
| 766 Talk to client-placed NPCs | not exercised (needs a click); whether the 766 target ids resolve to our handlers is still owner check 1–2 | open |

U3–U6, U8–U10 unchanged.

## 9. Relation to existing documents

- `docs/original-client-features.md` Stage 2 says "no ENpc is spawned, the server must send them". **That is not established.** Per U1, retail ENpcs and EObjs are likely client-placed (INFERRED). Owner check 1 decides it.
- Opcodes 752 and 168 are members of the EventResume family (slots 354–361, handler 0xa6d220), not standalone "ResultDialog" or "DesynthResult" packets (MEASURED dispatch). This correction is recorded only here; no existing file was edited.
- Shop gil and item updates reuse `docs/original-client-inventory-packets.md` (835, 836 type 6, 596, 464, 488 family).
