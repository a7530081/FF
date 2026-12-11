# Original client: inventory and equipment packets (TC 7.3, static analysis)

Date 2026-12-06. Read-only static work. Nothing was launched, no port was bound and no existing source was edited.

**Exe.** The analysed file is `work/original-client-run/game/ffxiv_dx11.exe`, build `2026.11.05`. It is byte-identical to `work/original-client-study/ffxiv_dx11.exe` (SHA-256 `d0a0673b3869f208b786fdc4741174b8ea27e6604d441df82c6b5fcd2d1ead10` for both). All addresses are RVAs; add 0x140000000 for a VA.

**Tools.** Scripts are in `work/inventory-re/`:

| Script | Purpose |
|---|---|
| `d.py` | disassembler over the e2_pe loader |
| `b355.py` → `b355_summary.txt` | every 355 send site |
| `sigscan.py` → `sigscan.txt` | FFXIVClientStructs signatures matched against the TC exe |
| `immscan.py` | immediate-value scan |
| `flagscan.py` | pending-op flag scan |
| `sheets_probe.py`, `logmsg_probe.py`, `logmsg_raw.py` | reads TC sheets through `tools/job_audit/local_excel.py` |

Raw dumps are the `*.asm` and `*.txt` files in the same folder. Run with `work/original-client-study/venv/Scripts/python.exe -I -B`.

**Code.** New, standalone, nothing imports it yet:

- `work/original-client-run/inventory_packets.py` (pure encode/decode);
- `work/original-client-run/test_inventory_packets.py` (all checks pass with `-I -B`; Kawari sample checks are skipped if that tree is missing).

The test is an engineering check. It proves layout consistency with the measured reads, with Kawari's sample bytes and with the exe immediates. It does not prove client acceptance.

**Labels.**

- **MEASURED**: read from TC handler code, with the address given.
- **REFERENCE**: from Kawari (commit tree in `work/world-evidence-pack/.../redstrate__Kawari`, a global 7.5x tree), Sapphire, or FFXIVClientStructs. These are reference implementations, not truth.
- **INFERRED**: a reasoned conclusion that has not been checked.
- **LOG**: observed in this project's existing server logs from earlier no-input runs (no new run was made for this document). Nothing in this document has been accepted live in an inventory interaction.

## 0. Summary for implementers

1. **Inventory display.** For each container, send ItemInfo 416 (one per occupied slot), then ContainerInfo 103 with the same context id. Items in such a batch are applied only when the batch closes.
   - "Same context id" means that ContainerInfo `+4` is the number of item packets carrying that context.
   - When the batch closes, the client clears the container and fills it.
   - Gil and crystals use CurrencyCrystalInfo 298 instead of 416.
   - Single-slot changes (loot, gil, stack counts) use UpdateInventorySlot 835. It is applied immediately, with no batch.
2. **Equip, move, swap, split and merge are client-first.** The client changes its own containers before it sends InventoryModify 355 (MEASURED for Move and Exchange). The server must answer with **InventoryActionAck 836, type 7, echoing the 355 context id**. That ack releases the pending operation (the slot lock).
   - InventoryTransaction 596 with Move/Exchange is ignored by the TC client. The Kawari-style "596 + 835 for both slots" is not what unlocks the slot.
   - This corrects `original-client-features.md` Stage 1 step 3: the minimum reply is the 836 ack.
   - For an equip, also send ModelEquip 420 (from the player actor), PlayerStats 337 and ActorControlSelf 521 (item level).
3. **Discard is server-first.** The client does not remove the item (MEASURED `0x82f0c8`). In Kawari's order (REFERENCE): the 836 type-7 ack with the client ctx, then 596 kind Discard under a fresh server ctx with dst 0xFFFF/0xFFFF, then 464 Finish (count byte 2) under that server ctx (§4.4).
4. **Refusing an operation.** For Move/Exchange/Split/Merge the client already moved locally: send 835 for each affected slot with the server's contents, then 836 `{C, 7, result 0}`. For Discard send only 836 `{C, 7, result 8}` (§4.6). Untested live.
5. **ModelEquip 420 is in the scrambled family.** Only its 10 gear-model u32s (payload `+0x14..+0x3b`) are XORed. That happens only behind the same opcode-independent InitZone-mode gate that already lets PlayerSpawn 159, NpcSpawn 198 and ActorControl 921 through unscrambled.
   - The current `zone_c.ipc()` path (InitZone mode 0, scrambled opcodes refused before InitZone) handles 420 unchanged.
   - Send it with segment source = the player's actor id.
6. **"Obtained" chat line.** Send SystemLogMessage 488 (2 params, 24 B) with handler id 0, LogMessage row 750 (`獲得了「item」`) or 751 (`…×n`), and params `[item_id, qty]`.
   - The generic print path is MEASURED. The param order and the on-screen result are INFERRED, so this is on the owner-capture list.

## 1. How the client receives inventory packets (MEASURED)

### 1.1 Dispatch

All of these use the main receive dispatcher `0x17c0bc0` (jump table `0x17c4f4c`). Forwarder slots are in `data/original-client/opcodes-tc-7.3.json`.

| Opcode | Slot | Dispatcher case | Handler | Gets |
|---|---|---|---|---|
| 416 ItemInfo, 103 ContainerInfo, 298 CurrencyCrystalInfo, 920 (symbolic item) | 313, 314, 317, 321 | `0x17c27da` | `0xa852d0(actor, ipc_header*)` switches on opcode | header + payload |
| 596 InventoryTransaction, 464 InventoryTransactionFinish | 316, 315 | `0x17c27ea` | `0xa852b0` → `0xa89a90(mgr, actor, ipc_header*)` | header + payload |
| 835 UpdateInventorySlot | 320 | `0x17c27c9` | `0xa833f0(actor, payload*)` | payload |
| 836 InventoryActionAck | 319 | `0x17c27b8` | `0xa83890` → `0x82fe10(InventoryManager, actor, payload*)` | payload |
| 577 (slot 318, unnamed neighbour) | 318 | `0x17c27a7` | `0xa83870` → `0x83b9d0` | not analysed |
| 420 ModelEquip | 300 | `0x17c26b2` | recorder `0x808b60`, then (unless replay flag) `0xa73070(actor, payload*)` → character lookup `0x998b40` → `0x86b000(chara+0x6e8 DrawDataContainer, payload*)` | payload |
| 488/598/466/907/676 SystemLogMessage family | 414..418 | `0x17c3459` | recorder `0x8083d0`, then `0xa6d640(handler_id, log_row, count, params*)` | payload |

None of these handlers checks the payload length. The sizes below are split into "read extent" (MEASURED: the highest byte the client reads) and "wire size" (what to send).

Signature cross-check (`sigscan.py`, every match unique): the FFXIVClientStructs (REFERENCE) signatures land exactly on the functions identified above.

| ClientStructs name | TC address |
|---|---|
| `HandleInventoryItemPacket` | `0xa835f0` |
| `HandleInventoryItemCurrencyPacket` | `0xa836e0` |
| `HandleInventoryItemSymbolicPacket` | `0xa83770` |
| `HandleInventoryItemUpdatePacket` | `0xa833f0` |
| `InventoryManager.GetInventoryContainer` | `0x82a290` |
| `InventoryManager.SplitItem` | `0x82d7a0` |
| `InventoryManager.DiscardItem` | `0x82efe0` |
| `InventoryManager.MoveItemSlot` | `0x82b5a0` |

### 1.2 The batch manager (one pool, keyed by payload `+0`)

`0xa8b310` (for 416/298/920), `0xa852d0`'s 103 branch and `0xa89a90` (for 596/464) share one manager. The manager object is `0x2728a50` (computed from both `lea rcx` sites, `0xa852b5` and `0xa8530d`).

- **Record lookup.** The record is looked up by **payload u32 `+0` (context id)**. If none exists, `0xa8b480` creates one with `expected = -1` and `count = 0`.
  - The pool is finite. If it is empty, `0xa8b480` returns 0 and the packet is silently dropped (`0xa8b49c`).
- **Node storage.** Each packet is appended as a node holding the opcode plus a copy of up to 0x50 payload bytes:
  - 416 copies 0x40 bytes;
  - 298 copies 0x18;
  - 920, 103 and 464 copy 0x10;
  - 596 copies 0x30.
- **What sets `expected`.**
  - ContainerInfo sets `expected = payload u32 +4 + 1` (`0xa8536e`).
  - InventoryTransactionFinish sets `expected = payload u8 +0xd` (`0xa89c26`, `movzx edx, byte [rdi+0x1d]`).
  - Both then add their own node.
- **Commit.** When `count >= expected`, the list is committed and the record is freed (`0xa8b5c0`):
  - container lists go to `0x82ac40`;
  - transaction lists go to `0x82fc80`.

Consequences:

- Context ids must be unique among open batches, and 416/298 and 103 for one container must share one context id.
- ContainerInfo `+4` must equal the number of 416/298/920 packets sent with that context id.
- An unfinished batch is never applied.
- This already works live: the current login sends 23 ContainerInfo with `num_items = 0` and contexts 0..22. Each commits immediately.

### 1.3 Container commit `0x82ac40`

For the ContainerInfo node, the container id is read as **u32 at payload `+8`**. Unless the container is 2009 Examine (a trade/examine special path), the client does the following:

1. Gets the container with `0x82a290`.
2. Clears it (`0x8274e0`, MEASURED: calls Clear on every slot of the container).
3. Applies every item node:
   - 416 → `0xa835f0`;
   - 298 → `0xa836e0`;
   - 920 → `0xa83770`.
4. Marks the container loaded (`0x82b490(mgr, container, 1)`; the store is `mov [rax+0x18],bl` at `0x82b4a8`).

On the first commit of container 1000 it also notifies a UI module (`0x82b05d`, flag `mgr+0x248b`).

Other container ids get special handling:

- 2010, 2014, 26000 and 26001 are redirected to 2010 (Reclaim) (`0x82ac99`..`0x82ad09`).
- 12002, 25000, 25001, 25003..25010, 27000..27008 and 4101 have extra UI side effects.

**Container table (MEASURED).** `GetInventoryContainer 0x82a290` only knows the 74 ids in the table at `0x2053e20` (`work/inventory-re/container_table.txt`). For any other id it returns NULL:

```
0 1 2 3 1000 2000-2013 10000-10006 11000 12000 12001 12002
3500 3200-3209 3300 3400 20000-20004 22000 22001 25000-25010 27000-27008 4000 4001 4100 4101
```

TC 7.3 has **no 5000/5001** (Cosmopouch, present in ClientStructs/Kawari). The transaction handlers `0x831380`, `0x831560` and `0x831760` dereference the container without a null check. **A 596 naming an unknown container is a crash path.**

## 2. Server → client packets

### 2.1 Table

| Opcode | Name | Wire size (source) | Read extent (MEASURED) | Layout | Confidence |
|---|---|---|---|---|---|
| **416** | ItemInfo | 64 (REFERENCE Kawari; == read extent 0x40) | 0x3d via `0xa835f0` | `+0` ctx u32; `+8` container u16; `+0xa` slot u16; `+0xc` qty u32 (SetQuantity); `+0x10` item id u32 (SetItemId with HQ parsing, so HQ = +1,000,000, REFERENCE); `+0x18` crafter content id u64; `+0x20` flags u8 (HQ 1, crest 2, relic 4, collectable 8: REFERENCE ClientStructs); `+0x22` condition u16 (30000 = 100%); `+0x24` spiritbond/collectability u16; `+0x28` glamour item id u32; `+0x2c` materia u16[5]; `+0x36` materia grade u8[5]; `+0x3b` stain u8[2] | MEASURED layout and opcode; slot 313 matches TW name |
| **103** | ContainerInfo | 16 (LOG: the current 16-byte layout was sent 23 times per login over 36 logged runs with no client error; MEASURED read extent 0x10) | 0x10 | `+0` ctx; `+4` number of item packets in the batch; `+8` container **u32**; `+0xc` 0 (not read) | MEASURED; confirms the existing `zone_c.p_container_info` layout |
| **298** | CurrencyCrystalInfo | 24 (MEASURED: copies 0x18) | 0x14 via `0xa836e0` | `+0` ctx; `+4` container u16; `+6` slot u16; `+8` qty u32; `+0x10` item id u32 | MEASURED |
| **835** | UpdateInventorySlot | 64 (REFERENCE) | 0x3d via `0xa833f0` | **Same as 416**, but applied immediately; `+0` is never read. After the write it calls `0x829a20(container, slot)` (slot notify) and `0x7f4790(item)`. | MEASURED |
| **596** | InventoryTransaction | 48 (MEASURED: copies 0x30) | 0x30 | `+0` ctx (batch key); `+4` kind u32; `+8` src actor; `+0xc` src container **u32**; `+0x10` src slot u16; `+0x14` src qty; `+0x18` src item; `+0x1c` dst actor; `+0x20` dst container **u32**; `+0x24` dst slot u16; `+0x28` dst qty; `+0x2c` dst item. Kawari's "dummy u16 + dst u16" at `+0x20` must be written as one u32 container. | MEASURED |
| **464** | InventoryTransactionFinish | 16 (MEASURED: copies 0x10) | `+0`, `+0xd` | `+0` ctx; `+0xd` u8 = number of packets in the batch **including this Finish** (1 transaction → 2). `+4` ctx again and `+8` u32 0x90 are REFERENCE (Kawari) and not read by the commit. | MEASURED |
| **836** | InventoryActionAck | 16 (REFERENCE) | `+0`, `+4`, `+5`, `+8` | `+0` ctx u32; `+4` type u8; `+5` result u8 (type 7, see 2.2); `+8` u32 (type 3 only) | MEASURED (`0x82fe10`, `0x82ff80`) |
| **920** | (symbolic item, ClientStructs "Symbolic") | 16 (MEASURED: copies 0x10) | 0x10 | `+0` ctx; `+4` container u16; `+6` slot u16; `+8` qty; `+0xc` target container u16; `+0xe` target slot u16 | MEASURED; not needed |
| **420** | ModelEquip | **72 (MEASURED recorder)** | 0x46 | `+0` main weapon u64 (id \| base<<16 \| variant<<32 \| dye<<48 = Item.ModelMain); `+8` sub weapon u64; `+0x10` crest u8 (→ draw data `+0x260`); `+0x11` ClassJob u8 (`0x85a040`); `+0x12` level u8 (→ chara `+0x1cb`); `+0x13` u8; `+0x14` 10 × u32 gear (u16 id, u8 variant, u8 stain, unpacked at `0x86b0bb`); `+0x3c` 10 × u8 second stain | MEASURED offsets; slot order of the 10 gear entries (head, body, hands, legs, feet, ears, neck, wrists, ring R, ring L) is REFERENCE (Kawari) |
| **488** | SystemLogMessage (2 params) | **24 (MEASURED recorder `0x8083d0`)** | `+0..+0xc+4n` | `+0` handler/event id; `+4` LogMessage row; `+8` u8 count; `+0xc` u32 params | MEASURED |
| 598 / 466 / 907 / 676 | same family, 4 / 8 / 16 / 32 params | 32 / 48 / 80 / 144 (MEASURED recorder) | | same | MEASURED sizes; capacity = (size − 16)/4 is INFERRED |
| 522 ACS 521 | SetItemLevel | 32 | p1 | p1 → stored as u16 global and refreshes agent 0xd (`0xa7dd72`) | MEASURED (category exists, p1 stored) |

### 2.2 InventoryActionAck 836 types (`0x82fe10`, MEASURED)

| Type | Effect |
|---|---|
| 1 | clears container 2002 (MailEdit) |
| 2 | refreshes container `[mgr+0x1e10]` and sends a 355 kind 0x167 for it |
| 3 | `mgr+0x1e10` (EquippedItemsInventoryType) = payload u32 `+8`. The default 1000 is set at init (`0x827d1c`), so the login does not need it (INFERRED). |
| 6 | shop path (`0x3f6a10(…, 0x12, 1)`) |
| **7** | `0x82ff80`. Finds the pending operation whose ctx = payload `+0`, then runs the kind-specific finish (0x170/0x171 → `0x830920`; 0x172..0x175 UI; 0x17a, 0x180, 0x185 special). Then the generic finish (equipped/armoury refresh `0x82b260` if pending flags `+0x36`/`+0x37` are set; ClientTrigger 420 slot notifications if `+0x34`/`+0x35`). Finally it frees the entry (`0x828ed0`). **If no pending entry matches, the client sends ClientTrigger 449 (p1 0, p2 0x163 = 355)** (`0x830014`). |

Type 7 result byte `+5` (MEASURED: switch at `0x8300d8`, jump table `0x830834` indexed through byte table `0x830814`; `work/inventory-re/ack7_resultcode_table.txt`):

| Result | Target | Effect |
|---|---|---|
| **0** | `0x830111` | success: kind-specific finish, then generic finish and free. For Discard (0x16a) this prints LogMessage 720 `捨棄了「item」×n` (MEASURED row id) |
| 8 | `0x8304f8` | finish silently |
| 21 | `0x830263` | calls MoveItemSlot `0x82b5a0` on the recorded src/dst pair (INFERRED: the client's revert of a local move) |
| 22 | `0x83028a` | trade path, container 2005 |
| 2 | `0x8303bf` | only for kind 0x180 |
| 38, 39 | `0x830365` | LogMessage 1400 for kinds 0x170..0x177 |
| anything else | `0x830484` | error: the client sends ClientTrigger 449 (p1 = ctx, p2 = kind), then the generic finish frees the entry |

Every listed target jumps to (or falls into) `0x8304f8`, which runs the generic finish and then the free at `0x8306e6` (MEASURED by reading each branch in `ack7_82ff80.asm`), so any result unlocks. Use 0 for accepted operations and for refusals that were corrected with 835 (§4.6).

Pending-operation table (MEASURED, matches ClientStructs `InventoryOperation`): 128 entries × 0x3c at InventoryManager `+0`.

| Offset | Field |
|---|---|
| `+0` | free flag (1 = free) |
| `+4` | ctx |
| `+8` | kind |
| `+0x10` | src container |
| `+0x14` | src slot |
| `+0x18` | src qty |
| `+0x1c` | src item |
| `+0x24` | dst container |
| `+0x28` | dst slot |
| `+0x2c` | dst qty |
| `+0x30` | dst item |
| `+0x34..+0x37` | flags |

The only byte writers of the flags found in `0x820000..0x850000` are the free/reset (`0x82901d`, writes 0). The Move, Exchange and Discard wrappers leave them 0, so for a normal equip the type-7 ack just frees the entry. This is INFERRED: struct copies (`movups`) were not excluded.

Context ids (MEASURED `0x830d84`): `next = ((n + 1) mod 0x0FFFFFFF) | 0x10000000`. Because bit 28 is included in `n`, live ids step by 2. The start value was not read statically; the Kawari sample's first id 0x10000000 is REFERENCE. The server only echoes them.

### 2.3 Transaction kinds the commit `0x82fc80` acts on (MEASURED)

| Kind | Handler | Uses | Effect |
|---|---|---|---|
| 0x168 Create | `0x831380` | dst container `+0x20`, slot `+0x24`, qty `+0x28`, item `+0x2c` | sets the slot. If the container is not loaded, the client sends a 355 kind 0x167 for it instead. |
| 0x169 Update | `0x831760` | src container `+0xc`, slot `+0x10`, qty `+0x14`, item `+0x18` | sets the slot |
| 0x16a Discard | `0x831560` | src container `+0xc`, slot `+0x10` | clears the slot |
| 0x176 | `0x82fd14` | src container `+0xc` | reload/refresh path; sends 355/0x167 when the container is not loaded |
| 0x191 | `0x82f490(container +0xc, slot +0x10)` and `0x829a20` | | not analysed |

Every other kind is ignored, including **0x16b Move and 0x16c Exchange**. After the list, `0x8445f0` runs (UI refresh).

## 3. Client → server

### 3.1 InventoryModify 355, 48 bytes (MEASURED, 25 send sites; `b355_summary.txt`)

Layout written by every builder (payload at builder stack `+0x40`, opcode 0x163 at `+0x20`, total IPC size 0x40). This equals Kawari `ItemOperation`, and Kawari's `inventory_modify.bin` decodes with it.

| Offset | Field |
|---|---|
| `+0` | ctx u32 (client context id, see 2.2) |
| `+4` | kind u32 (TC numbering below) |
| `+8` | src actor u32 (0 in client requests) |
| `+0xc` | src container u32 |
| `+0x10` | src slot u16 |
| `+0x14` | src qty u32 |
| `+0x18` | src item u32 |
| `+0x1c` | dst actor u32 |
| `+0x20` | dst container u32 |
| `+0x24` | dst slot u16 |
| `+0x28` | dst qty u32 |
| `+0x2c` | dst item u32 |

**TC kind base is 0x164 (356).** Kawari's global base is 508; numbers shift per patch. The table is MEASURED where a caller/role is given, otherwise REFERENCE by Kawari's base offsets.

| Kind | Builder | Caller (role) | Name / evidence |
|---|---|---|---|
| 0x167 (359) | `0xa6fd10` | called from the server-transaction handlers when the target container is not loaded (`0x831405`, `0x8315e2`, `0x8317e2`, `0x82fd69`), from ack type 2 (`0x82fed6`), from `0x82aace`, and from `0x82b260` for each *loaded* armoury container 3500, 3200.. after an equipped-container change | **container request**: only ctx (a fresh client id) and container (`+0xc`, `+0x20`). No pending entry is created, so **do not ack it** (an ack makes the client send ClientTrigger 449). Best reply (INFERRED): resend that container as a full 416/103 batch. |
| 0x16a (362) Discard | `0xa6fc30` | DiscardItem `0x82efe0` (sig) → `0x82f0c8`; also `0x8312ba` | src = dst = (container, slot, qty, item). The client does **not** clear the slot. |
| 0x16b (363) Move | `0xa6f460` | `0x830cc0` ← MoveItemSlot paths (`0x82df00`, …). In `0x82df00` the client copies the src item into dst (`vfunc+8` Copy) and clears src (`vfunc+0x20`) **before** sending. | MEASURED. If container 2006 is involved the pending kind becomes 0x181 (trade). |
| 0x16c (364) Exchange | `0xa6f540` | `0x830dd0` ← `0x82e4ce` (equip path: reads EquipSlotCategory `0x7f4cf0` and slot→armoury `0x833c70`), `0x82f9b0`, `0x835c06`. Local swap with two Copy calls before the send (`0x82e63f`/`0x82e64c`). | MEASURED |
| 0x16d (365) Split | `0xa6f700` | `0x831010` ← SplitItem `0x82d7a0` (sig) chunk `0x82d90d`, and `0x82e855` | MEASURED by signature |
| 0x16e (366) | `0xa6f7e0` | `0x831110` ← `0x82ec2d` | unnamed (Kawari base+10 has no name) |
| 0x16f (367) Merge | `0xa6f620` | `0x830ef0` ← `0x82d3df` | REFERENCE (Kawari CombineStack = base+11) |
| 0x170..0x175, 0x176, 0x178..0x17e, 0x182, 0x183, 0x187, 0x194 | see `b355_summary.txt` | retainer, market, gearset, armoury and housing code paths (`0x83a249`.., `0x83db66`.., `0x840490`..) | not named; outside Stage 1 |

**Container ids (TC 7.3, MEASURED table 1.3)**

| Container | Id |
|---|---|
| Bag pages | 0..3 |
| Equipped | 1000 |
| Gil | 2000 (item 1, slot 0, REFERENCE) |
| Crystals | 2001 |
| Key items | 2004 |
| Armoury main hand | 3500 |
| Armoury off hand .. wrists | 3200..3209 |
| Armoury rings | 3300 |
| Armoury soul crystal | 3400 |
| Saddlebag | 4000/4001 and 4100/4101 |
| Retainer | 10000.. |

**Equipped slot numbering (MEASURED).**

- `0x833cc0`: the slot is the index of the first of the 14 EquipSlotCategory columns equal to 1. The TC sheet export confirms the column order: row 1 = Column0 main hand, row 3 = Column2 head, row 12 = Columns 11+12 rings, row 13 = two-hand (Column0 = 1, Column1 = −1), row 17 = Column13 soul crystal.
- The slots are therefore: 0 MainHand, 1 OffHand, 2 Head, 3 Body, 4 Hands, 5 Waist, 6 Legs, 7 Feet, 8 Ears, 9 Neck, 10 Wrists, 11 RingRight, 12 RingLeft, 13 SoulCrystal.
- The names of 11/12 are REFERENCE.
- `0x833c70` maps an equipped slot to its armoury container: 0→3500, 1..10→3200..3209, 11/12→3300, 13→3400.

### 3.2 Item use

ActionRequest 473 with action type byte `+1` = 2 (Item; the value 2 is REFERENCE ClientStructs ActionType, not read in the TC exe). The layout is MEASURED in `original-client-e3.md` (builder `0xa709c0`): action id `+4` = item id, sequence `+8`, target `+0x10`, `+0x18` arg = UseAction extraParam.

- REFERENCE (ClientStructs): extraParam for items is the source slot (bag id high byte, slot low byte), or 0xFFFF from the hotbar.
- Expected reply (REFERENCE Kawari/Sapphire): the normal action result (Effect / ActorCast as for actions), then UpdateInventorySlot 835 with the reduced stack (qty 0 = gone).
- Not verified for TC.

### 3.3 ClientTrigger 119 from the item code (MEASURED builder `0xa6ed60`)

The builder layout is u32 cmd `+0`, p1..p4 `+4..+0x10`. Inventory code emits:

| Command | When |
|---|---|
| 449 | p1 0, p2 355: type-7 ack for an unknown ctx; p1 ctx, p2 kind: type-7 ack with an error result |
| 445 | container 2013 paths |
| 420 | (container, slot), after a pending op with flags `+0x34`/`+0x35` |

The server may ignore all three. 449 is a useful "bad ack" diagnostic.

## 4. Reply sequences

### 4.1 Login, so the Character window, bags and Armoury Chest show items

1. For each container (bags 0..3, 1000, 2000, 2001, 2004, the 13 armoury containers, and the rest of the current 23), send one batch: 416 per occupied slot (298 for 2000/2001), then 103 with `num_items` = count, all with one fresh context id. Context ids must not repeat while a batch is open.
2. PlayerStats 337 computed from the equipped gear, and ActorControlSelf 521 p1 = average item level.
3. **Gear sets are client-local:** `userdata/FFXIV_CHR0040000000000001/GEARSET.DAT` exists in the copied user folder, as do `ITEMODR.DAT` (bag display order) and `ITEMFDR.DAT`. No gear-set packet is needed at login (INFERRED). `ITEMODR.DAT` may reorder how bag slots are displayed. It does not change slot ids in packets (INFERRED).
4. No 836 type 3 is needed: InventoryManager initialises its equipped-container field to 1000 (`0x827d1c`).

### 4.2 Equip swap (armoury ↔ equipped, by double-click or drag)

Client side (MEASURED):

1. The client swaps (Exchange) or moves (Move) the items in its own containers.
2. It fires its local item-changed events (`0x843ea0`/`0x844340`).
3. It records a pending op with ctx C.
4. It sends 355 `{C, 0x16c or 0x16b, src (3202, k), dst (1000, 3)}`.

Server reply, in this order:

| # | Packet | Contents | Basis |
|---|---|---|---|
| 1 | 836 | `{C, type 7, result 0}` | releases the pending op (MEASURED `0x82ff80`); without it the entry stays occupied (pending table of 128) |
| 2 | 420 ModelEquip | segment source = player actor; weapons, ClassJob, level and 10 gear models from the server's equipped container | MEASURED offsets; the gear order should be the same order as the PlayerSpawn 159 model array the server already renders live (INFERRED tie; the order itself is REFERENCE Kawari) |
| 3 | 337 PlayerStats | recomputed | REFERENCE (Kawari `update_equip`) |
| 4 | 522 ACS 521 | p1 = new item level | MEASURED category |
| 5 | 126 UpdateClassInfo | only when a weapon or soul-crystal change changes the job | REFERENCE Kawari; the project's rules must approve it |

Notes on step 2:

- The scramble gate is passed because InitZone mode is 0 (MEASURED `0x17c0d2f` precedes the 420 branch at `0x17c0d7a`).
- Whether the client also refreshes its own model from container 1000 without 420 is INFERRED. `0x82b260` calls `0x86a3f0` on the local player's draw data in one path, so 420 may be redundant for self. Send it anyway: it is cheap and is what Kawari sends.

Optional: 835 for the two slots with the server's truth. It is harmless (immediate overwrite) and protects against desync, but it is not required for the unlock.

Weapon change (REFERENCE Kawari): when the main weapon changes class, the client locally unequips incompatible armour and the soul crystal without sending a 355 for them. The server's model must apply the same stripping before it sends any "server truth" 835 or ModelEquip, or it will put the stripped items back on screen. Not checked in the TC exe.

The armoury-refresh burst of 355/0x167 from `0x82b260` happens only when pending flags `+0x36`/`+0x37` are set. These were found 0 for normal equips (INFERRED, 2.2). If 0x167 requests do arrive, reply with a full batch for that container and never with an ack.

### 4.3 Move or swap inside the bags, split, merge

These follow the same pattern: 836 `{C, 7, result 0}`. Optionally send 835 for the affected slots with the server's values.

### 4.4 Discard

Server reply to 355 `{C, 0x16a, src (c, s, qty, item)}`, in Kawari's order (REFERENCE, `main.rs` ItemOperation; tested on global, not on TC):

1. 836 `{C, 7, result 0}`. MEASURED: this frees the pending op and prints LogMessage 720 (`捨棄了…`).
2. 596 `{T, 0x16a, src_actor = player, src container c (u32) / slot s / qty / item, dst container 0xFFFF / slot 0xFFFF}` with a fresh server ctx T (not C). c must be in the client's container table (§1.3).
3. 464 `{T, T, 0x90, +0xd = 2}`.

The slot is only cleared by the 596 commit (MEASURED `0x831560`). The 596+464 batch does not depend on the pending op, so it is also valid in the other order (INFERRED). `inventory_packets.reply_to_item_operation(op, server_ctx=T)` produces this sequence.

### 4.5 Loot, rewards and gil

1. 835 `{any ctx, container, slot, item, new total qty}`. This is immediate (MEASURED). For gil: container 2000, slot 0, item 1.
2. Chat line: 488 `{handler 0, row 750, [item_id]}` or `{0, row 751, [item_id, qty]}`.
   - MEASURED: with no event registered for the handler id, `0xb68d10` takes the generic branch (`0xb68d6e` → `0x96d5b0`/`0x96d220` with the row id), which prints the LogMessage row.
   - INFERRED: param order. The SeString of rows 750/751 reads the item name from `IntegerParameter(1)` → Item sheet and the quantity from `IntegerParameter(2)`; the subject comes from a player parameter.
   - Rows 1232/1233/1259 are variants (anti-addiction / event item) and are not needed.
3. No "item toast" category was found. Sapphire's ActorControlSelf 132 ItemObtainIcon does not exist in the TC switch (the 626-category table lacks 132). ACS 854 (Kawari "sent in shops") prints LogMessage 657/658 (currency `獲得了…枚`), so it is not the item toast.

Alternative, same visible result (INFERRED): a 596 Create (0x168, dst fields) + 464 batch. Not needed when 835 is used.

### 4.6 Refusing an operation

**Move, Exchange, Split, Merge.** The client has already changed its own containers (MEASURED for Move `0x82df00` and Exchange `0x82e4ce`; INFERRED for Split/Merge), so a refusal must restore them:

1. 835 for the src slot with the server's contents (item 0 / qty 0 for empty).
2. 835 for the dst slot likewise. Both apply immediately (MEASURED `0xa833f0`).
3. 836 `{C, 7, result 0}` to free the pending op.

**Discard.** The client never cleared the slot, so no 835 is needed. Result 0 would print LogMessage 720 "discarded" (MEASURED `0x830111`). Send only 836 `{C, 7, result 8}`: target `0x8304f8` is the generic finish and free, with no log line and no ClientTrigger (MEASURED path; INFERRED as a correct refusal).

An error result also frees the op, but makes the client send ClientTrigger 449 (ctx, kind) (MEASURED `0x830484`). Result 21 makes the client call MoveItemSlot `0x82b5a0` on the recorded pair, which may be its own revert (INFERRED, untested). `inventory_packets.refuse_item_operation(op, src_truth, dst_truth)` produces both forms. Neither has been tested live (I10).

## 5. Open unknowns, and what one owner session settles

### 5.1 Unknowns

| # | Unknown | Status |
|---|---|---|
| I1 | Display of the bag, Character window and Armoury after the login batches (item icons, item level, no error) | needs a live run; a no-input frame capture can show the Character window only if it is opened, so this is an owner step |
| I2 | Whether the 836 type-7 ack fully clears the "…" slot lock in the UI, and whether anything else is expected after an equip; see also I10 and I11 | owner steps 2 and 5 |
| I3 | Whether 420 is needed for the local player's own model (`0x86a3f0` path) | owner, or a no-input run that sends 420 with a different body model and checks the frame |
| I4 | Param order of LogMessage 750/751 and whether the line prints with handler id 0 | no-input run (send 488 after spawn, look at the chat log in the frame) |
| I5 | Item-use `+0x18` arg encoding and the server reply | owner uses a potion from the bag and from the hotbar |
| I6 | Kinds 0x16e, 0x170..0x175, 0x178..0x17e, 0x182, 0x183, 0x187, 0x194 | not needed for Stage 1 |
| I7 | Whether 355/0x167 arrives after equips in practice, and what reply silences it | owner |
| I8 | Gear-set equip (client 355 bursts with gearset kinds, or another opcode) | owner, after I1–I2 work |
| I9 | Batch-pool size (how many container batches can be open at once) | only matters if batches are interleaved; send them sequentially |
| I10 | Refusal sequences (§4.6): whether 835+835+836(0) restores a refused move without a visual glitch, and whether 836(8) leaves a refused discard intact with no message | no owner-specific action: during the same owner session, the server forces a refusal for one move and one discard (for example a debug flag), and the owner reports what the bag shows |
| I11 | Discard sequence on TC (§4.4): ack-first order, fresh server ctx, dst 0xFFFF, and whether log line 720 appears once | owner session step 4 |

### 5.2 Owner session script (after the login batches are implemented)

The server must log every client IPC with hex; it already does. Context ids and kinds come straight from the log, so no extra tooling is needed.

1. Log in. Open the Character window (C) and the Armoury Chest. Screenshot both, and note whether gear and item level show. → I1
2. Double-click an armoury body piece to equip it, then double-click the equipped piece to unequip. Wait 5 s after each. Note whether a "…" lock stays, and whether the character model changes. → I2, I3, I7
3. Drag one bag item to an empty bag slot, then onto an occupied slot. Split a stack (Shift-drag). Merge it back. → kinds 0x16b, 0x16c, 0x16d, 0x16f, and 0x16e if it shows up
4. Discard one item (right-click → Discard → confirm). Note whether the item disappears and the chat shows one "捨棄了" line. → 0x16a, I11
5. With the server's forced-refusal flag on, repeat one bag move and one discard. Note what the bag shows and whether a "…" stays. → I10, I2
6. Use a potion from the bag, then from the hotbar. → I5
7. Kill one monster with loot enabled. Note the chat line and whether the bag count changed. → I4
8. Save a gear set and switch to it. → I8

### 5.3 E13 live measurements (2026-12-06, no human input; details in `docs/original-client-play.md` E13)

Frames are PrintWindow captures in `evidence/original-client/e13-*`. TEST AID marks server-side helpers (control-file `grant`, `gil`, `invtest`), never acceptance play.

| Item | Result | Label |
|---|---|---|
| Login batches (103/416 for equipped 0/3/4/6/7, armoury, bag, gil 2000) | client loads and stays alive, no error lines; LOADWAIT 3.8–6.0 s in town | MEASURED (e13-i1b, i2) |
| I1 bag / Character / Armoury windows | not opened (no input) | still owner step 1 |
| I3 420 for the local player's own model | the model follows 420: bare torso → starter body 2983 → hands 3520 → legs 3296, and the 陸行鳥套裝 body that blocks hands/legs | confirmed in frame (`e13-i3-testaid-server-equip-sequence-strip.png`) |
| Server-initiated equip change (no client 355) | `inventory_flow.reply_to_server_change`: 835 for every changed slot, then 420 + ACS 521 when equipped changed; **no 836** (there is no client ctx). The client accepts it; nothing is locked in the frame. A refused change sends nothing and the client stays alive | MEASURED / confirmed in frame (TEST AID `invtest`) |
| I4 LogMessage param order | 751 `[item, qty]` prints 「Mira Ember獲得了「葡萄乾」×5。」; 750 `[item]` prints 「獲得了「楓木方盾」。」; handler id 0 is fine | confirmed in frame (`e13-i2-grant-testaid-chat-obtained-raisin-x5.png`, `e13-q3-reward-chat-crop.png`) |
| Monster loot (835 + 488) | after the E13 fix (the kill hook looked the corpse up in `v.Monsters`, which drops monsters killed this tick → 0 drops in 25 kills, e13-l2; now `Defeated()` also reads `RecentKills`): 16 drop messages in 24 kills of 星點栗鼠, chat 「獲得了「栗鼠肉」」「柔軟的粗皮」 | MEASURED + confirmed in frame (`e13-l3-kill-loot-chat-squirrel-meat-soft-hide.png`) |
| Re-login persistence | equipped 陸行鳥套裝 and gil 500 shown after re-login (the HUD gil) | confirmed in frame (`e13-i2b-relogin-persisted-chocobo-body-gil500-no-guide-icon.png`) |
| Migration of the owner save | the legacy `Career.Inventory` items (4758 ×16, 5291 ×26) appear in bag ItemInfo at the first login | MEASURED (e13-l1 log) |
| Gap | the legacy `FieldWorld.Reward` still also adds kill loot to `Career.Inventory` (a second, client-invisible store) | MEASURED in the save; not fixed |
| 596 unknown-container crash | not seen: every container id sent is a TC container | MEASURED (all E13 runs) |

Still open: I1, I2, I5–I11 (all need the owner's clicks; client 355 never arrived because no run had input).

## 6. Relation to existing code and docs

- `zone_c.py` already sends ContainerInfo with the measured layout, and its `SCRAMBLED` guard covers 420. A future hook needs only:
  - `ipc(name, payload, opcode=OP[...])` for each tuple returned by `inventory_packets`;
  - `src = player actor` for 420;
  - a decoder call for client opcode 355.
- The rules side needs a container/slot/stack model (features §Stage 1 step 1) before anything is shown.
- `original-client-features.md` §2.2 records that 355 was never seen in a logged run, because all runs were no-input. Stage 1 step 3 there should read: "reply 836 type 7 with the 355 ctx; 596/835 are not what unlocks". U5 and U6 there are answered here statically only (sizes and the 420 path). Live acceptance of every sequence in §4 is still open; U4 still needs the owner capture above.
