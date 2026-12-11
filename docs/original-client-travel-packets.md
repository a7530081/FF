# Original client: travel, mount, zone-line and map-discovery packets (TC 7.3, static analysis)

Date 2026-12-06. Read-only static work. Nothing was launched, no port was bound and no existing source was edited.

**Exe.** `work/original-client-run/game/ffxiv_dx11.exe` and `work/original-client-study/ffxiv_dx11.exe` are byte-identical: SHA-256 `d0a0673b3869f208b786fdc4741174b8ea27e6604d441df82c6b5fcd2d1ead10` for both (re-hashed for this document). All addresses are RVAs. Add 0x140000000 to get a VA.

**Tools.** Scripts are in `work/travel-re/`. Run them with `work/original-client-study/venv/Scripts/python.exe -I -B`.

| Script | Purpose |
|---|---|
| `_pe.py`, `d.py` | loader shim over `work/original-client-study/e2_pe.py`; disassembler (`d.py <rva>[:n]`) |
| `sigscan_all.py` → `sigscan_all.tsv` | all 2537 FFXIVClientStructs signatures matched against the TC exe (1273 unique hits). The class column is the first struct in the source file and can be wrong. |
| `m_psmap.py` → `m_psmap.txt` | PlayerSetup (483) packet offsets → PlayerState/UIState stores (0x9ddf90) |
| `m_ctscan.py` → `m_ctscan.txt`, `m_ct_unres.*` | every ClientTrigger (119) call site and its command immediate |
| `m_sheets.py` → `m_sheet_*.txt`, `m_cols.py` → `m_cols.txt` | GeneralAction/Mount/Aetheryte/TerritoryType/LogMessage/Action rows; EXH physical column offsets |
| `m_scan_range.py`, `m_immcall.py`, `m_ripmap.py` | regex/immediate scans over `.pdata` functions |
| `a_*.py`, `b_*.py` | helper passes: caller graph (`a_vtref.py`), dispatcher case → opcode (`a_case.py`), LogMessage lookups |

Raw dumps are the `*.asm` and `*.txt` files in the same folder (`telepo_teleport.asm`, `m_479.asm`, `m_mountpkt.asm`, `m_unlock.asm`, `m_roulette.asm`, `m_ac_travel.asm`, `b_preparezoning.asm`, `b_initzone*.asm`, `b_zl_*.asm`, `b_zonejump.asm`, `a_677_sociallist.asm`, …).

**Code.** New and standalone. Nothing imports it yet.

- `work/original-client-run/travel_packets.py`: pure encode/decode, stdlib only.
- `work/original-client-run/test_travel_packets.py`: 18 checks, all pass with `-I -B`. They include payloads logged by earlier live bridge sessions (479, 473 and CT 201). One independent check compares every opcode, vtable slot and recorded size against `data/original-client/opcodes-tc-7.3.json`. That table has no recorded size for 614/852, so the 852 wire size stays INFERRED.

The test is an engineering check. It proves layout consistency with the measured reads. It does not prove client acceptance.

**Labels.**

- **MEASURED**: read from TC code, with the address given.
- **REFERENCE**: from Kawari (`work/world-evidence-pack/.../redstrate__Kawari`, a global 7.x tree), FFXIVClientStructs, FFXIVOpcodes, machina or Sapphire. These are reference implementations, not truth for TC.
- **INFERRED**: reasoning that was not observed.
- **Live status**: three client request payloads (479, 473, CT 201) were taken from earlier bridge logs. They count as observed request layouts. No server reply in this document has been accepted by a running client.

Reused existing facts: the opcode table `data/original-client/opcodes-tc-7.3.json`, `zone_c.py` (InitZone 916/112, PrepareZoning 474/16, WeatherChange 233/8, PlayerSetup 483/2848, ACS 522/32), `e3_exp.py` (AC 921/24 scrambled, Effect 872 scrambled, 473 layout) and the AC handler table `e3_acs_live.json`.

---

## 1. Summary for implementers

1. **Mount.** The client sends ActionRequest 473 `{type 13, id = Mount row}`. Mount Roulette is resolved on the client. The server answers with **Mount 814 (16 B)** from the rider, plus spawn/mode updates. Unlock is a PlayerSetup bitmask indexed by **Mount.Order**, not by row id. Order −1 rows can never be used.
2. **Dismount.** The client sends ClientTrigger 101 `{p1 = sequence}`. The server answers with AC 930 (animation) to the rider and **ACS 915 `{seq, 0}`**. Without 915 the client keeps its pending flag.
3. **Teleport.** The client sends CT 202 `{aetheryte, ticket, sub}`. The server answers **ACS 203 `{0, aetheryte, 0}`**. The client then calls UseAction(1, 5), which sends 473 type 1 id 5 and runs a 5 s cast bar. After the cast time the server sends Effect, PrepareZoning, InitZone and spawn. The client sends CT 201. The server sends ACS 200 ZoneIn.
4. **Zone line.** The client sends 527 once, after walking 10 m into the exit. There is no resend. If nothing answers, the client stays in BetweenAreas. The server replies with PrepareZoning, InitZone and spawn, as in the teleport case.
5. **Map discovery (479).** Answer with **LocationDiscovered 614 `{0xa2, Map}` (8 B)**, or pre-set the discovery arrays in PlayerSetup so the client never sends it. Either stops the 10-second resend.
6. **Weather/time.** Use WeatherChange 233 `{weather, 0, 20.0}`. Time comes from IPC header timestamps that are already written as real time. Eorzea time therefore follows real time. No packet is needed.

---

## 2. Client → server requests

| Opcode | Size | Name | Layout | Sender | Confidence |
|---|---|---|---|---|---|
| 119 | 32 | ClientTrigger | u32 cmd @0, p1..p4 u32 @4..@0x10, u32 @0x14, u64 target @0x18 | 0xa6ed60 (variant 0xa6ee20 takes target in rdx) | MEASURED |
| 473 | 32 | ActionRequest | u8 exec @0, u8 type @1, u32 id @4, u16 seq @8, u16 @0xa, u16 @0xc, u64 target @0x10, u32 arg @0x18 | 0xa709c0 (urgent thunk 0x45c440) | MEASURED; live sample `0001000090000000 4700…2b000040` decodes as type 1, id 144, target 0x4000002b |
| 479 | 16 | NewDiscovery | u32 MapRange layout instance id @0, f32 x,y,z @4 | 0x81d450, called from 0xc863f6 | MEASURED; live sample `5d861f00…` = id 0x1f865d at (86.65, 8.905, −20.25) |
| 527 | 24 | ZoneJump | u32 exit-range layout id @0, f32 x,y,z @4, i32 −1 @0x10, @0x14 unwritten | 0x81f2de–0x81f2ed (state machine 0x81e370) | MEASURED layout. That the id equals the LGB InstanceId in `data/territories/transports/*.json` is INFERRED. |
| 499 | 8 | InitZone ack | — | network loop 0x1bcbdde on receipt of 916 (0x1bcbfa4/0x1bcbff2) | MEASURED; no reply expected |
| 492 | 8 | movement-state bits | u32 controller+0x420 bits @0, @4 uninitialised | 0x5f9f70 / 0x5fa440, sent on change | MEASURED send, meaning INFERRED (Kawari StandardControlsPivot fits); no reply |

### 2.1 ClientTrigger commands used here (all sites MEASURED, `m_ctscan.txt`)

| cmd | Meaning | Params | Site |
|---|---|---|---|
| 101 | Dismount | p1 = u8 sequence from UIState+0x1a21d (never 0), p2 = 0 | 0xa4db30; 0xa4dfa8 path (only when chara+0x678 mount ≠ 0) |
| 102 | Summon minion | p1 = Companion row | 0x89ac90 |
| 103 | Despawn minion | — | 0x89ac90 |
| 201 | Zone loaded / ready for ZoneIn | p2 = the PrepareZoning warp type (MEASURED source). Live sample `c9000000 81000000 01000000 … a8000000`: p1 = 0x81, p2 = 1, +0x14 = 0xa8. The meanings of p1 and +0x14 are unresolved. | zone-line/teleport load completion |
| 202 | Teleport query | p1 aetheryte, p2 use ticket, p3 sub index, p4 0 | 0xa1c5b1, 0xa1c7d0, 0xa1dbe3 (Telepo.Teleport 0xa1c4b0) |
| 204 | Teleport cancel | 0 | after ACS 203 OK if UseAction(1,5) fails (0xa1cc68 path) |
| 209 / 212 | Lalafell-only zone-line variant (exit type 2) | — | 0x81e370 state machine |
| 203, 207, 210, 211 | teleport offer reply / misc / friend estate / other | — | not needed for minimum travel |

`use ticket` is 1 when the Aetheryte Ticket (item 7569) count is above 0 and config 0x3c7 modes 1/4/3 with threshold 0x3c8 allow it (MEASURED in Telepo.Teleport).

### 2.2 ActionRequest (473) travel cases

| Action | type | id | Client behaviour | Confidence |
|---|---|---|---|---|
| Mount | 13 | Mount row | `GetSpellIdForAction(13,x)` → Action 4 "坐騎" (Cast100ms 10 = 1.0 s) at 0x896f98. The client runs a 1 s cast. Correction to an earlier note: the `test [r13+0x3b],2` at 0x8a1ea0/0x8a1f3a in GetActionStatus 0x8a0f20 tests the **Action** row (r13 = 0x7f2c60(spell id), 0x8a0f7a), not TerritoryType. Where the client checks TerritoryType.Mount was not traced. | mapping MEASURED; territory gate open |
| Mount Roulette (GeneralAction 9) | resolved locally | — | 0x89b4a0 collects unlocked mounts (favourites first if ≥2, else rows 1..0x1c2 via 0x89b200: Order ≠ −1, ModelChara ≠ 0, IsMountUnlocked), RNG 0x958af0, then `UseAction(13, mount)` at 0x89b52b. The server only ever sees type 13. | MEASURED |
| Sprint (GeneralAction 4) | 1 | 3 | Action 3: instant, recast 60 s, group 56. Status 50 衝刺. Kawari grants status 50 with 30 % for 20 s. | Sheet MEASURED; packet type REFERENCE/INFERRED |
| Teleport | 1 | 5 | Sent by the client after ACS 203 OK. Cast 5.0 s. | MEASURED (0xa1cc68 UseAction(1,5,target = local player, extra = aetheryte)) |
| Return (GeneralAction 8) | 1 | 6 | Cast 5.0 s, recast 900 s, group 57. Destination = home point (PlayerState+0x2c4). | Sheet MEASURED; packet INFERRED |

---

## 3. Server → client packets

| Opcode | Size | Name | Layout | Handler | Confidence |
|---|---|---|---|---|---|
| **814** | 16 | Mount | u16 mount @0, u8 @2 (2nd arg; Kawari sends 1), u8 @3 (stain-like), u32 ×3 @4/@8/@0xc (buddy equipment top/body/legs via 0x86db60). Source actor = rider. | slot 403, case 0x17c3f84, 0xa87690 → MountContainer.CreateAndSetupMount 0x866880 (chara+0x660). Skipped when a global flag tested with mask 0x4 is set (probably replay). | MEASURED |
| **614** | 8 | LocationDiscovered | u8 region @0 (0xa2 = all regions of the map), u32 Map row @4 | slot 438, case 0x17c34da, 0xa84ef0 → 0x81d170: resets the cooldown, sets region byte(s), may print LogMessage 88 「拓展開了未知的土地！」 | MEASURED |
| **852** | 512? | Discovery maps | u16[160] @0 (16-region maps), u32[47] @0x140 (32-region maps); read extent 0x1fc | slot 439, case 0x17c34eb, 0xa84f10 → 0x81d040 | MEASURED extent; 512 wire size INFERRED |
| 233 | 8 | WeatherChange | u8 weather @0, u8 @1 bit0 clears forced weather, f32 transition seconds @4 | 0xa84ed0 → 0xc85610 | MEASURED |
| 474 | 16 | PrepareZoning | u32 LogMessage @0, u16 territory @4, u16 VFX @6, u16 loading VFX @8, u8 warp type @0xa (echoed in CT 201 p2), u8 hide character @0xb, u8 fade delay @0xc (0xFF none), u8 flags @0xd (bit3 keep companion) | 0xa87e40 → 0x81dca0 | MEASURED |
| 916 | 112 | InitZone | u16 territory @2, u16 instance @4 (if flags&0x80), u16 CFC @6, u32 PopRange @0xc, u8 weather @0x10, u16 flags @0x12 (0x1 login/warp, 0x2 login blacklist, 0x4 reset queue, 0x10 flying (name REFERENCE), 0x80 instanced, 0x200 forced weather), festivals @0x2e/@0x36, f32 pos @0x50 | 0xa842e0 → 0x81fdf0; the handler itself makes the client send 866 | MEASURED |
| 872 | 120 | Effect, mount entry | action type 13, entry kind 0x27 {param 1, value = mount id} | 0x8b9220 | REFERENCE (Kawari). Whether TC needs it is open (§7). |

### 3.1 ActorControl / ActorControlSelf categories (handler 0xa73d80, table 0xa811a4)

The category handlers are MEASURED. Sending each one as ACS 522 (player) or AC 921 follows Kawari (REFERENCE). If an ACS is ignored live, retry the same arguments as AC 921 from the player actor.

| Cat | Via | Args | Client effect | Confidence |
|---|---|---|---|---|
| 200 ZoneIn | ACS | p1 1 = fade in, p2 ≠ 0 raise animation, p3 timeline (INFERRED), p4 VFX (110 after teleport, REFERENCE) | 0x820cb0 | handler MEASURED, values REFERENCE |
| 203 TeleportReply | ACS | p1 result, p2 aetheryte, p3 party-offer flag | 0xa1cb50. Result 0 = OK. 2 → LogMessage 1669 (not enough gil), 4 → 1661, 5 → 1663 (not attuned), 6 → 1665 (teleport in progress), other → 1661. If p3 ≠ 0 the client prints 1662 before casting. On OK it calls UseAction(1, 5). | MEASURED |
| 271 | ACS | p1 Companion row, p2 unlocked | 0xa4d9c0 sets the minion bit | MEASURED |
| 507 | ACS | p1 aetheryte (low byte) | sets home point PlayerState+0x2c4 (0xa7c048) | MEASURED |
| 508 | ACS | p1 slot, p2 aetheryte (u8) | 0x9e2e80 favourite slot | MEASURED |
| 509 | ACS | p1 aetheryte (<240), p2 unlocked | 0xa4c520 attune bit | MEASURED |
| 702 | ACS | PopRange-related | in-zone warp (0xa7bb5b) | dispatch MEASURED, args INFERRED |
| 903 | ACS | p1 Mount.Order (<0x148), p2 unlocked, p3 Mount row | 0x9e30d0 sets the mount bit | MEASURED |
| 915 | ACS | p1 seq echo (u8), p2 mode | 0xa7e748. Mode 0 = release. 1 = Conditions call 0xc87540 plus EventFramework calls, then release. 2 = LogMessage 850 (cannot dismount while flying), then release. Release (0xa4e2b0) clears UIState+0x1a21d/+0x1a222 only if p1 equals the pending sequence. | MEASURED |
| 930 | AC (rider) | p1..p4 (Kawari uses 0) | 0x867cf0(MountContainer, …) dismount animation | call MEASURED, args REFERENCE |

### 3.2 Optional list replies (opcodes left unanswered in earlier logs)

| Client opcode | Request | Reply opcode / size | Minimal reply | Confidence |
|---|---|---|---|---|
| 677 (16 B) | u64 community @0, u16 next index @8, u8 type @0xa (1 party, 2 friends), u8 seq @0xb, u8 flag @0xc; senders 0x915670/0x920b10/0x912970 | **509 / 1136** (0x10 header + 10×112), handler 0x18c2690 (case 0x17c29c3) | echo type @0xc, seq @0xd (checked at 0x912999), flag @0xe; next index @8 = 0 | MEASURED, high |
| 386 (8 B) | u8 0 @0, u8 seq @1; 0x91f400 sets +0x19f6 bit4 pending | **471 / 968** (20×48 entries), handler 0x18c4490 → 0x91f4e0 (case 0x17c2abe) | @0x3c0 next 0, @0x3c1 0, @0x3c2 seq echo. Finish 0x9202e0 sets the "loaded" bit (alternative to InitZone flag 0x0002). | MEASURED |
| 580 (8 B) | zero; sets +0x1e2 pending | **376 / 448** (8×56), handler 0x18c5390 → 0x91c350 (case 0x17c2b02) | all zero; clears +0x1e2 | MEASURED |
| 510 (8 B) | own search info; 0x9264f0 | **646 / 216** (size REFERENCE), handler 0x18c2930 (case 0x17c29f6) | result u32 @0x10. 0 prints LogMessage 80 「個人資訊已更新。」. Use 0xFFFFFFFF to stay silent (INFERRED). Optional. | MEASURED handler |
| 646 (8 B) | u16 kind 1; 0x92e470 sets +0x6c3 | **119 / 80** FreeCompanyInfo (size REFERENCE), handler 0x18ca520 → 0x92ab20 (case 0x17c2c3f) | zeros; clears +0x6c3 | MEASURED handler |
| 499 (8 B) | InitZone ack | none | — | MEASURED. Server opcode 499 is PingReply, which is unrelated. |
| 492 (8 B) | movement-state bits | none | — | MEASURED send |

The login refresh 0x90f9f0 issues the 677/386/580/510/646 burst once. Only 479 is ever resent.

---

## 4. PlayerSetup (483) fields for travel (payload offsets; copy routine 0x9ddf90, all MEASURED)

| Packet offset | Size | Destination | Meaning |
|---|---|---|---|
| 0x8c | u16 | PlayerState+0x2c4 | home aetheryte (Return destination) |
| 0x96 | u8 | PlayerState+0x2c6 | favourite count |
| 0x2cc | 41 B | PlayerState+0x2ed | mount bits, index = **Mount.Order**, LSB-first |
| 0x363 | 92 B | UIState+0x19e2c | unlock bitmask (general) |
| 0x3bf | 30 B | UIState+0x19e88 | aetheryte attune bits, index = Aetheryte row (240 bits) |
| 0x3de | 4×u16 | PlayerState+0x2c8 | favourite aetherytes |
| 0x3e6, 0x3e8 | u16 each | PlayerState+0x2d0/+0x2d2 | free-teleport aetherytes (TC has two) |
| 0x3ea | u16[160] | discovery (via 0x9df457) | 16-region map discovery |
| 0x52a | u32[47] | discovery | 32-region map discovery |
| 0x60b | 71 B | UIState+0x19ecb | minion bits, index = Companion row (0x9deeb8 also counts them) |

These do not overlap the name @0x323 or the flag byte @0x866. The test checks this.

**Gates (MEASURED).**

- IsMountUnlocked 0x9e3060 requires Mount.ModelChara (+0x1c) ≠ 0 and Mount.Order (i16 @+0x42) ≤ 0x147. Examples: Mount 4 → Order 1, 5 → 2, 6 → 3, 55 → 38. Rows 2 and 3 have Order −1.
- UpdateAetheryteList 0xa1b8d0 lists a row only if Aetheryte +0x37 bit0 (IsAetheryte) is set, Order (+0x36) ≠ 0 and the attune bit is set. The gil cost comes from **GetTeleportCost 0xa1d390 on the client**. The formula was not traced (§7).
- Map discovery: Map.DiscoveryIndex at +0x18. Map +0x21 bit0 selects the 16-region array (index < 0xa0) or the 32-region array (index < 0x2f).

Sheet column offsets (MEASURED from EXH, `m_cols.txt`):

- Mount: +0x1c ModelChara, +0x38 MountAction, +0x42 Order.
- Aetheryte: +0x14..+0x20 Level[0..3], +0x28 PlaceName, +0x2a AethernetName, +0x2c Territory, +0x2e Map, +0x35 AethernetGroup, +0x36 Order, +0x37 flags.
- Map: +0x18 DiscoveryIndex, +0x21 bit0.
- TerritoryType: +0x14 Aetheryte, +0x18 FixedTime, +0x22 Map, +0x32 WeatherRate, +0x38 MountSpeed, +0x39 IndividualWeather, +0x3b packed bools. EXH column types 0x1c/0x1d put the schema names Stealth and Mount at bit3/bit4 of +0x3b. The names are REFERENCE (EXDSchema). The data pattern fits them: Column32/33 are set in the fields 134–156 and clear in the city-states 128–133, where mounting is refused.

---

## 5. Minimal sequences

Server-side rules already exist in `src/Reimagined.Server/TerritoryTravel.cs` (TravelAetheryte, TravelBook, fee rule `teleport-fee-v1`), `Territories.cs` and `FieldWorld.cs`. Data already exists in `data/territories/travel-index.json` and `data/territories/transports/<bg>.json` (`exitRanges[]` with `instanceId`, `exitType`, `destTerritoryType`, `destPopRange`). Each step below is labelled. Step order beyond the MEASURED handlers is INFERRED/REFERENCE.

### 5.1 Mount
1. Login: PlayerSetup with the mount bit set at 0x2cc by Order (or ACS 903 `{Order, 1, row}` later). MEASURED
2. Client: 473 `{type 13, id row}` and a 1 s local cast. The mapping to Action 4 (1.0 s) is MEASURED. The send timing is INFERRED from the working THM pipeline: `e3_exp.py` `_honour` receives 473 at cast start and sends the Effect only after the cast time, because the client runs its own cast bar. The server should do the same here.
3. Server checks TerritoryType.Mount (+0x3b bit4, §4) and the unlock. It sends Effect 872 (type 13, entry kind 0x27 value = row, animation action 4) to the player. REFERENCE; optional? see §7
4. Server: **814 Mount `{row, 1, 0, 0,0,0}`** from the player actor. MEASURED handler
5. Server: Conditions "Mounted" and spawn/mode updates for other viewers (CommonSpawn +0x64 current mount, mode +0x6f = 4). REFERENCE. Not needed for a solo player's own view (INFERRED).

### 5.2 Dismount
1. Client: CT 101 `{seq, 0}`. MEASURED
2. Server: AC 930 `{0,0,0,0}` from the player (animation). Call MEASURED, args REFERENCE
3. Server: Conditions reset / RidePillion clear. REFERENCE (Kawari order)
4. Server: **ACS 915 `{seq, 0}`**. MEASURED. Without it the next dismount is blocked by the pending sequence.

### 5.3 Teleport (aetheryte)
1. Login: attune bits at 0x3bf (and home/favourites). MEASURED
2. Client: CT 202 `{aetheryte, ticket, sub, 0}`. MEASURED
3. Server: check attune/gil/state, then **ACS 203 `{0, aetheryte, 0}`**, or `{2|4|5|6, …}` to refuse with the client's own message. MEASURED
4. Client: UseAction(1, 5) (MEASURED 0xa1cc68), so 473 `{type 1, id 5}` plus a 5 s cast bar. As in the cast-time THM pipeline (`e3_exp.py` `_honour`), 473 is expected at cast start and the server waits 5 s before step 5 (INFERRED; owner check §7 #11). Return is the same with Action 6.
5. Server: Effect for Action 5, then **PrepareZoning 474** `{territory = Aetheryte.Territory (+0x2c), warp type 1, fade 1}`. MEASURED layout; values REFERENCE
6. Server: **InitZone 916** `{territory, weather, PopRange = Aetheryte.Level[k], pos}`, then PlayerSpawn at that position plus actors. MEASURED layout; destination choice REFERENCE
7. Client: 866 + 499, later CT 201. MEASURED
8. Server: **ACS 200 `{1, 0, 0, 110}`**. Handler MEASURED; 110 REFERENCE

If UseAction fails after step 3, the client sends CT 204 and the server must drop the pending teleport. Return is steps 4–8 with Action 6 and the home aetheryte.

### 5.4 Zone line
1. Client enters an exit range (LGB type, exit type @+0x80, destination TerritoryType @+0x86, PopRange @+0x90). The client sets Condition 45 BetweenAreas, walks 10 m, then sends **527 once**. MEASURED
2. Server: map `exit_id` to `exitRanges[].instanceId` (INFERRED equality; `Program.cs ZoneJump(exitId)` already assumes it). Then PrepareZoning `{dest territory, warp type 1 (or 3), fade 1}`. MEASURED layout
3. Server: InitZone `{dest, weather, destPopRange, pos, flags 0}`. Do not set 0x0002 here.
4. Client: 866 + 499. Server: PlayerSpawn at the PopRange plus actors.
5. Client: CT 201. Server: ACS 200 `{1, 0, 0, 0}`.

The client does not resend. If there is no PrepareZoning/InitZone, the player stays faded in BetweenAreas (INFERRED from the state machine).

### 5.5 Map discovery
- On 479: send **614 `{0xa2, TerritoryType.Map}`**. This resets the cooldown and the region gate. Or set the arrays at PlayerSetup 0x3ea/0x52a (`ps_discover_all`) so 479 never fires. MEASURED gate, live INFERRED

### 5.6 Weather and time
- InitZone @0x10 sets current and next weather (20 s default transition, 0xc85260). WeatherChange 233 changes it later. TerritoryType.FixedTime (+0x18) ≤ 2399 fixes the hour. MEASURED
- Framework.GetServerTime 0xd9b70 reads the time set by the receive loop from the IPC header +0xC timestamp of the first zone packet, corrected by PingReply 499 RTT. `lobby_b.build_ipc` already writes `time.time()`, so Eorzea time = unix × 3600 / 175 (REFERENCE formula). No time packet is needed.

---

## 6. Other findings

- Aethernet is event-driven (REFERENCE Kawari `AethernetShard.lua`/`Aetheryte.lua`: event scene, EventReturn destination, then the aetheryte warp path). It depends on the event/ENpc stage, not on new packets.
- Minions: CT 102/103 and AC 271 unlock are MEASURED. Spawning a companion actor is REFERENCE (AC 270 MinionSpawnControl).
- The flying dismount check is UIState.GetIsAirDismountable 0xa4dfd0.
- Map discovery state machine (MEASURED): the 479 sender is gated by IsDiscoveryEnabledForMap 0x81dae0, a cooldown float at mgr+0xfe0 (set to 10.0 after a send and decremented per frame at 0x81d5d0), and IsRegionDiscovered 0x81d6d0. The region index is the MapRange layout object +0x94. The discovery manager is at 0x292b390.

---

## 7. Open unknowns (need a real owner session)

| # | Question | Why static work cannot settle it | Owner action |
|---|---|---|---|
| 1 | Does 814 alone put the player on the mount, or is Effect 872 (kind 0x27) / a Conditions packet also needed? Which animation action id? | the client-side cast and condition flow cross several systems; the Conditions packet opcode was not identified | Stand in a field (e.g. territory 140 or 141, where TerritoryType +0x3b bit4 is set), not in a city-state (128–133). Mount once from the hotbar with mount row 4 (Order 1) or 55 (Order 38) unlocked in PlayerSetup, with the server sending only 814. Report whether the rider appears, whether movement works and whether the mount icon/hotbar changes. If not, retry with Effect kind 0x27 added. |
| 2 | Is the 527 `exit_id` equal to the LGB InstanceId stored in `transports/*.json`? | the value comes from the loaded layout | Walk one Ul'dah zone line (e.g. toward territory 141). Bring back the logged 527 hex and whether loading completes. |
| 3 | Meaning of CT 201 p1 (0x81 observed) and +0x14 (0xa8) | One sample (`logs/e11-cm2-1796575221-stdout.log`). p1 = 129 is **not** that session's territory (130). It arrived 46 s after login in a burst of other CTs (0x3f3, 0x132, 0x3ea, 0x330), so its link to zoning is unconfirmed. | Keep logging CT 201 after each zoning type (login, teleport, zone line). |
| 4 | Teleport gil: the client computes cost with GetTeleportCost 0xa1d390. The project rule `teleport-fee-v1` may differ. | formula not traced | Open the Teleport window and compare the displayed cost with `TerritoryTravel` for 2–3 destinations. |
| 5 | Is Sprint sent as 473 type 1 id 3 or as type 5 GeneralAction 4? | REFERENCE only | Press Sprint once and report the logged 473 hex. `classify_action_request` accepts both. |
| 6 | Does 614 `{0xa2, Map}` stop the 479 resend without side effects (LogMessage 88 shows)? | live | Stand in Ul'dah 10 s with 614 enabled. Confirm 479 appears once and then stops. |
| 7 | Size of 852 on the wire (read extent 508 B) | recorder did not see it | Not needed if PlayerSetup arrays are used. |
| 8 | ACS 200 p3/p4 values and teleport VFX 110 | REFERENCE | Teleport once and watch the arrival effect. |
| 9 | 492 meaning | live correlation | Optional. Log it while walking/jumping/swimming. |
| 11 | Does 473 for Mount/Teleport/Return arrive at cast start (server must wait 1/5/5 s) or at cast end? | send timing not traced for these actions | Compare the log timestamp of 473 with the end of the client cast bar. |
| 12 | Where does the client check TerritoryType.Mount? | the earlier `+0x3b` gate was on the Action row | Covered by #1 (try mounting in a city-state and a field). |
| 10 | Spawn mount fields for other actors (+0x64/+0x6f/+0x7b..) | REFERENCE offsets, consistent with zone_c | Only needed if NPCs or party members ride. |

None of these rows is accepted. No travel behaviour has been seen in the client yet.

---

## 8. E14 live corrections (2026-12-07; runs `work/original-client-run/logs/*e14-*`, frames `evidence/original-client/e14-*`)

Labels as above, plus **confirmed in frame** (PrintWindow capture). Every step below was driven by labelled TESTAID control lines (`travel …`) unless the row says otherwise; none is accepted play.

| Item | Before E14 | E14 result | Level |
|---|---|---|---|
| §7 #2 527 `exit_id` = LGB InstanceId | INFERRED | e14-t3: a client MoveTo (TESTAID `travel walkto`) across the Ul'dah gate made the client send 527 itself with exit 2369965; the existing `ZoneJump` resolved it and the client loaded 130 at the Nanamo gate. e14-z2: server zone lines 2376981→141, 2372269→130, 2377075→140 by the same ids. **Resolved: equal.** | MEASURED + confirmed in frame |
| §5.4 PrepareZoning / InitZone values (U-Z1) | REFERENCE | PrepareZoning `00000000 8d00 0000 0000 01 01 01 08 0000` (warp 1, hide 1, fade 1, flags 8) and InitZone flags 0 were both accepted; 3 zone lines and 3 teleports loaded | MEASURED |
| §5.4 step 5 / §5.5 arrival | INFERRED | after CT 201 the server sends ACS 200 `{1,0,0,0}` and 614 `{0xa2, Map}`; the client shows 「拓展開了未知的土地！」 and does not resend 479 during the run | MEASURED + confirmed in frame |
| Zone change during a client cast | not covered | e14-z2: a zone change 1.3 s into the client's Fire left the next 12 requests refused with 579 「目前狀態無法使用。」. Fix: send ACS 700 (cancel cast) before PrepareZoning. e14-t2: 6 requests after the zone change, 0 refusals (one sample) | MEASURED |
| §7 #1 814 alone mounts the player | open | e14-t1: Mount 814 `{1,1,0,…}` alone put the player on the Company Chocobo (head visible; the client's guide added 「專屬陸行鳥的下鳥方法」). Mount 151 (Regalia) also shown. No Effect 872 and no Conditions packet were sent. | confirmed in frame |
| §5.2 dismount | Call MEASURED | AC 930 + ACS 915 removed the mount | confirmed in frame |
| Pillion (U-P1) | REFERENCE | AC 89 / AC 400 were sent for 3 recruited companions on mount 151. Whether they sit on the seats cannot be told from the frame. | inconclusive |
| §5.3 step 3 refusal | MEASURED | ACS 203 code 2 → the client's own 「無法發動傳送，所持Gil不足。」 | confirmed in frame |
| §5.3 step 4 (client cast) | INFERRED | **The client needs Teleport (Action 5) learned.** A server ACS 203 code 0 made the client try UseAction(1,5), fail with 「該技能還沒有學會。」 and answer CT 204 within 15 ms (e14-t2 frame 17). No 473 and no cast bar. Teleport arrival was verified only through a TESTAID server-side commit (e14-t4: 黑塵驛站 141, Ul'dah 乙太之光 130, Horizon 140). The unlock (a PlayerSetup unlock bit or quest completion) is not traced. | MEASURED + confirmed in frame |
| Teleport fee display | — | the rules took the fee but the client kept showing 3,000 gil (e14-t4). `ArriveIfMoved` now sends the gil slot (835 for container 2000); e14-b2 shows 2,000 → 1,782 after one teleport. | confirmed in frame (`e14-b2-TESTAID-teleport-fee-*`) |
| §6 Aethernet | REFERENCE | e14-t3 (the owner, not a TESTAID, clicked the shard 咒術士行會前 in the game window): 766 `{target 0x1003f9ac0, handler 0x50022}`. The menu scene 0 (flags 0x2000, params [0]) opened the client's 「都市傳送網」 window. Its EventReturn 710 values were `[4, 0]`, `[]` (closed) and `[4, 9]` (乙太之光廣場 = Aetheryte 9). The server only finished the event. The client then sent no UpdatePosition for the remaining 55 s while the camera kept moving, consistent with the owner's "cannot move" report (INFERRED: the client waits for the warp after `[4, x]`, as Kawari's AethernetShard.lua comment says). E14 fix: on `[4, dest]` finish first, then `travel-op aethernet {from, to}`, then the normal zone message. On `[1]` set home. Caveat: the returns `[4, 0]` and `[]` were also followed by no position update, so the warp wait does not explain the whole stall (or the operator simply did not move). e14-b2 (TESTAID, no click): `travel-op aethernet 34→9` and `9→34` arrive in the same territory (frames `e14-b2-TESTAID-aethernet-*`); 34→35 refused `not-attuned`. | MEASURED (packets, frames) / click path not live |
| Client event starts other than 766 | never answered | every decoded start (994/434/364/506/280/953/246, INFERRED opcodes) is now answered with EventStart + EventFinish and logged `unhandled-event handler …`. A 766 in a territory with no event flow gets the same treatment. A session still waiting for the rules host after 5 s is finished. e14-b2: the same start+finish pair (TESTAID `travel evpair`) left the client free; the following MoveTo produced 37 position reports. Not triggered in e14-b1/r1/s152 (0 `unhandled-event`). | MEASURED (pair) / code only (other kinds) |

Still open after E14: flight and diving (no test), the Teleport action unlock, U-P1 pillion seats, the arrival VFX value (§7 #8), movement after closing or cancelling the aetheryte menu, a refused aethernet after the menu (the event is already finished and nothing reaches the client), and the aethernet click path itself (needs a click in the client).
