"""Inventory / equipment packets for the TC 7.3 client (build 2026.11.05), pure encode/decode, no I/O.

Standalone: nothing imports this yet. Every layout below was read from the client's own handlers in the exe copy
(work/original-client-run/game/ffxiv_dx11.exe == work/original-client-study/ffxiv_dx11.exe, SHA-256 d0a0673b...).
Evidence and labels (MEASURED / REFERENCE / INFERRED): docs/original-client-inventory-packets.md.

Builders return raw IPC payloads (no 16-byte IPC header). The caller wraps them, e.g. zone_c `ipc(name, payload,
opcode=...)`. The client does not check payload length in these handlers; WIRE_SIZE is what to send (REFERENCE
Kawari sizes, consistent with the measured read extents; 488/598/466/907/676 and 420 sizes are MEASURED recorder sizes).
"""
import struct

# ---------------------------------------------------------------- opcodes (server -> client), TC 7.3
OP = {
    'ItemInfo': 416,                    # slot 313, handler 0xa852d0 -> batch 0xa8b310, apply 0xa835f0
    'ContainerInfo': 103,               # slot 314, handler 0xa852d0 (closes a batch)
    'InventoryTransactionFinish': 464,  # slot 315, handler 0xa852b0 -> 0xa89a90
    'InventoryTransaction': 596,        # slot 316, handler 0xa852b0 -> 0xa89a90, commit 0x82fc80
    'CurrencyCrystalInfo': 298,         # slot 317, batch 0xa8b310, apply 0xa836e0
    'InventoryActionAck': 836,          # slot 319, handler 0xa83890 -> 0x82fe10
    'UpdateInventorySlot': 835,         # slot 320, handler 0xa833f0 (applies at once, no batch)
    'ItemInfoSymbolic': 920,            # slot 321, batch 0xa8b310, apply 0xa83770 (linked item; unused here)
    'ModelEquip': 420,                  # slot 300, handler 0xa73070 -> 0x86b000 (scrambled family)
    'SystemLogMessage': 488,            # slot 414, 2 params (shared handler 0xa6d640)
    'SystemLogMessage4': 598,           # slot 415, 4 params
    'SystemLogMessage8': 466,           # slot 416, 8 params
    'SystemLogMessage16': 907,          # slot 417, 16 params
    'SystemLogMessage32': 676,          # slot 418, 32 params
    'ActorControlSelf': 522,
    'PlayerStats': 337,
}
WIRE_SIZE = {
    416: 64, 103: 16, 464: 16, 596: 48, 298: 24, 836: 16, 835: 64, 920: 16, 420: 72,
    488: 24, 598: 32, 466: 48, 907: 80, 676: 144,
}
# read extent in the client handler (MEASURED): bytes actually read from the payload
READ_EXTENT = {416: 0x40, 835: 0x3D, 103: 0x10, 298: 0x18, 920: 0x10, 596: 0x30, 464: 0x10, 836: 0x0C, 420: 0x46}

# client -> server
OP_INVENTORY_MODIFY = 355   # 48 B, 25 send sites 0xa6f460..0xa71033
OP_CLIENT_TRIGGER = 119     # 0xa6ed60 builder
OP_ACTION_REQUEST = 473     # item use = action type 2

# ---------------------------------------------------------------- operation kinds (TC numbering)
KIND_BASE = 0x164  # 356. Kawari (global 7.5x) uses 508 for the same base; numbers shift every patch.
KIND = {
    'ContainerRequest': 0x167,  # client->server only: client asks about a container (see doc 3.4)
    'Create': 0x168,            # server txn: writes dst container/slot/qty/item (0x831380)
    'Update': 0x169,            # server txn: writes src container/slot/qty/item (0x831760)
    'Discard': 0x16a,           # client request (DiscardItem 0x82efe0) and server txn clearing src (0x831560)
    'Move': 0x16b,              # client request, MoveItemSlot to empty slot (local copy+clear first, 0x82df00)
    'Exchange': 0x16c,          # client request, swap (local swap first, 0x82e4ce); equip-from-armoury path
    'Split': 0x16d,             # client request from SplitItem (ClientStructs sig, 0x82d7a0)
    'Unk16e': 0x16e,            # client request from 0x82ec2d (unnamed)
    'Merge': 0x16f,             # client request from 0x82d3df (Kawari CombineStack = base+11)
    'Unk176': 0x176,            # server txn: container reload path (Kawari "EquipMannequin" = base+18)
    'TradeMove': 0x181,         # Move involving container 2006 (0x830d39)
    'Unk191': 0x191,            # server txn -> 0x82f490(container, slot)
}
KIND_NAME = {v: k for k, v in KIND.items()}

ACK_GENERAL = 7     # 836 type 7: release the pending client op with this context id (0x82ff80)
ACK_SET_EQUIPPED_CONTAINER = 3   # 836 type 3: InventoryManager+0x1e10 = u32 @8 (default 1000 from 0x827cfd)
ACK_SHOP = 6

# ---------------------------------------------------------------- containers / slots
# MEASURED: the 74 container ids the TC client knows (table 0x2053e20 used by GetInventoryContainer 0x82a290).
# A 596 for any other id dereferences NULL in 0x831380/0x831560/0x831760 (no null check): never send one.
KNOWN_CONTAINERS = (0, 1, 2, 3, 1000, 2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012,
                    2013, 10000, 10001, 10002, 10003, 10004, 10005, 10006, 11000, 12000, 12001, 12002, 3500, 3200,
                    3201, 3202, 3203, 3204, 3205, 3206, 3207, 3208, 3209, 3300, 3400, 20000, 20001, 20002, 20003,
                    20004, 22000, 22001, 25000, 25001, 25002, 25003, 25004, 25005, 25006, 25007, 25008, 25009, 25010,
                    27000, 27001, 27002, 27003, 27004, 27005, 27006, 27007, 27008, 4000, 4001, 4100, 4101)
BAGS = (0, 1, 2, 3)
EQUIPPED = 1000
GIL_CONTAINER = 2000   # gil = item 1 in slot 0 (REFERENCE Kawari/Sapphire)
CRYSTALS = 2001
KEY_ITEMS = 2004
GIL_ITEM_ID = 1
ARMOURY = (3500, 3200, 3201, 3202, 3203, 3204, 3205, 3206, 3207, 3208, 3209, 3300, 3400)
INVALID_CONTAINER = 9999  # 0x270f, client's "none"

# Equipped slot index = index of the first EquipSlotCategory column equal to 1 (0x833cc0, 14 columns).
EQUIP_SLOT_NAMES = ('MainHand', 'OffHand', 'Head', 'Body', 'Hands', 'Waist', 'Legs', 'Feet',
                    'Ears', 'Neck', 'Wrists', 'RingRight', 'RingLeft', 'SoulCrystal')


def armoury_for_equip_slot(slot):
    """MEASURED 0x833c70: equipped slot -> armoury container (9999 if slot >= 14)."""
    if not 0 <= slot < 14:
        return INVALID_CONTAINER
    if slot == 0:
        return 3500
    if slot in (11, 12):
        return 3300
    if slot == 13:
        return 3400
    return 3199 + slot


def equip_slot_from_category_row(columns):
    """columns = the 14 EquipSlotCategory values (Column0..Column13). Returns 0..13, or 14 if none is 1."""
    for i, v in enumerate(list(columns)[:14]):
        if v == 1:
            return i
    return 14


def next_context_id(n):
    """Client context ids (0x830d84): ((n + 1) mod 0x0fffffff) | 0x10000000. Server must use its own space."""
    return ((n + 1) % 0x0FFFFFFF) | 0x10000000

# ---------------------------------------------------------------- server -> client builders


def item_info(ctx, container, slot, item_id, quantity=1, *, crafter=0, flags=0, condition=30000, spiritbond=0,
              glamour=0, materia=(0, 0, 0, 0, 0), materia_grades=(0, 0, 0, 0, 0), stains=(0, 0)):
    """64-byte ItemInfo / UpdateInventorySlot body. MEASURED field reads 0xa835f0 / 0xa833f0:
    +0 ctx u32, +8 container u16, +0xa slot u16, +0xc qty u32, +0x10 item u32 (SetItemId parses HQ +1000000),
    +0x18 crafter u64, +0x20 flags u8, +0x22 condition u16, +0x24 spiritbond u16, +0x28 glamour u32,
    +0x2c materia u16[5], +0x36 grades u8[5], +0x3b stains u8[2]."""
    b = bytearray(64)
    struct.pack_into('<I', b, 0, ctx)
    struct.pack_into('<HHII', b, 8, container, slot, quantity, item_id)
    struct.pack_into('<QB', b, 0x18, crafter, flags)
    struct.pack_into('<HH', b, 0x22, condition, spiritbond)
    struct.pack_into('<I5H5B2B', b, 0x28, glamour, *materia, *materia_grades, *stains)
    return bytes(b)


def update_inventory_slot(ctx, container, slot, item_id, quantity=1, **kw):
    """835: same layout as ItemInfo, applied immediately (0xa833f0 never reads +0). item_id 0 / qty 0 = empty."""
    return item_info(ctx, container, slot, item_id, quantity, **kw)


def container_info(ctx, num_items, container):
    """103: +0 ctx, +4 number of 416/298/920 packets with this ctx, +8 container u32, +0xc 0. Commit fires when
    (packets with ctx incl. this one) >= num_items + 1 (0xa852d0)."""
    return struct.pack('<IIII', ctx, num_items, container, 0)


def currency_info(ctx, container, slot, quantity, item_id):
    """298: +0 ctx, +4 container u16, +6 slot u16, +8 qty u32, +0x10 item u32 (0xa836e0); 24 B on the wire."""
    b = bytearray(24)
    struct.pack_into('<IHHI', b, 0, ctx, container, slot, quantity)
    struct.pack_into('<I', b, 0x10, item_id)
    return bytes(b)


def inventory_transaction(ctx, kind, *, src_actor=0, src_container=INVALID_CONTAINER, src_slot=0xFFFF, src_qty=0,
                          src_item=0, dst_actor=0, dst_container=INVALID_CONTAINER, dst_slot=0xFFFF, dst_qty=0,
                          dst_item=0):
    """596, 48 B. Commit 0x82fc80 reads kind @4; Create uses dst @0x20(u32)/0x24/0x28/0x2c, Update and Discard use
    src @0xc(u32)/0x10/0x14/0x18. Containers are read as u32 (Kawari's u16 'dummy' at 0x20 is the low half).
    The handlers dereference the container without a null check, so the container they read must be one of
    KNOWN_CONTAINERS (checked here for the kinds the client acts on)."""
    if kind == KIND['Create'] and dst_container not in KNOWN_CONTAINERS:
        raise ValueError('Create needs a known dst container, got %r' % dst_container)
    if kind in (KIND['Update'], KIND['Discard'], KIND['Unk176'], KIND['Unk191']) and src_container not in KNOWN_CONTAINERS:
        raise ValueError('kind %#x needs a known src container, got %r' % (kind, src_container))
    return struct.pack('<IIIIHHIIIIHHII', ctx, kind, src_actor, src_container, src_slot & 0xFFFF, 0, src_qty, src_item,
                       dst_actor, dst_container, dst_slot & 0xFFFF, 0, dst_qty, dst_item)


def inventory_transaction_finish(ctx, n_transactions):
    """464, 16 B. +0 ctx (MEASURED batch key), +4 ctx again and +8 u32 0x90 (REFERENCE Kawari, not read by the
    commit), +0xd u8 packet count = transactions + 1 (MEASURED 0xa89c26: the batch commits when the number of nodes
    with this ctx, Finish included, reaches this byte; Kawari's u32 0x200 at +0xc is this byte = 2)."""
    total = n_transactions + 1
    if not 1 <= total <= 255:
        raise ValueError('transaction count out of range')
    return struct.pack('<IIIBBH', ctx, ctx, 0x90, 0, total, 0)


def inventory_action_ack(ctx, ack_type=ACK_GENERAL, result=0, container=0):
    """836, 16 B: +0 ctx (client's 355 context id for type 7), +4 type u8, +5 result u8 (type 7 only, MEASURED
    switch 0x8300d8: 0 = success, 8 = finish silently, 21 = client re-runs MoveItemSlot on the recorded pair,
    22 / 2 / 38 / 39 = trade and special paths, anything else = error: client sends ClientTrigger 449(ctx, kind)),
    +8 u32 (type 3 only)."""
    return struct.pack('<IBBHII', ctx, ack_type, result, 0, container, 0)


ACK_RESULT_OK = 0
ACK_RESULT_SILENT = 8  # MEASURED 0x8304f8: generic finish + free, no log line, no ClientTrigger 449
ACK_RESULT_REVERT_MOVE = 21  # MEASURED 0x830263: client calls MoveItemSlot on the recorded pair (revert INFERRED)
ACK_RESULT_ERROR = 1   # any code in the error set; the slot is still released


def weapon_model(model_id, base, variant, dye=0):
    """u64 weapon model as in Item.ModelMain: id | base<<16 | variant<<32 | dye<<48."""
    return (model_id & 0xFFFF) | (base & 0xFFFF) << 16 | (variant & 0xFFFF) << 32 | (dye & 0xFF) << 48


def gear_model(model_id, variant, stain=0):
    """u32 equipment model: u16 id, u8 variant, u8 stain (0x86b0bb unpacks it this way)."""
    return (model_id & 0xFFFF) | (variant & 0xFF) << 16 | (stain & 0xFF) << 24


def model_equip(main_weapon, sub_weapon, classjob, level, models, second_stains=(0,) * 10, crest=0, unk13=0):
    """420, 72 B (MEASURED 0x86b000): +0 main u64, +8 sub u64, +0x10 crest u8, +0x11 classjob u8, +0x12 level u8,
    +0x13 u8, +0x14 10 x u32 gear (head, body, hands, legs, feet, ears, neck, wrists, ring R, ring L = Kawari order,
    REFERENCE), +0x3c 10 x u8 second stain. Scrambled family: only the 10 gear u32s are XORed, and only when InitZone
    mode == 0xFA; with mode 0 it is sent plain (same gate as PlayerSpawn 159). Send with segment source = actor."""
    models = list(models)
    if len(models) != 10 or len(second_stains) != 10:
        raise ValueError('need 10 gear models and 10 second stains')
    return struct.pack('<QQBBBB10I10B2x', main_weapon, sub_weapon, crest, classjob, level, unk13, *models,
                       *second_stains)


LOG_FAMILY = ((2, 488), (4, 598), (8, 466), (16, 907), (32, 676))


def system_log_message(log_message_id, params=(), handler_id=0):
    """(opcode, payload) for the SystemLogMessage family (shared handler 0xa6d640 -> 0xb68d10).
    +0 handler/event id u32 (0 = no event: the generic path prints LogMessage row directly), +4 LogMessage row u32,
    +8 param count u8, +0xc params u32[]. Smallest member that fits is chosen; sizes are the recorder sizes."""
    params = list(params)
    for cap, op in LOG_FAMILY:
        if len(params) <= cap:
            size = WIRE_SIZE[op]
            b = bytearray(size)
            struct.pack_into('<IIB', b, 0, handler_id, log_message_id, len(params))
            for i, p in enumerate(params):
                struct.pack_into('<I', b, 0xc + 4 * i, p & 0xFFFFFFFF)
            return op, bytes(b)
    raise ValueError('too many log params')


def actor_control_self(category, p1=0, p2=0, p3=0, p4=0, p5=0, p6=0):
    """522, 32 B: u16 category @0, p1..p6 u32 @4..0x18 (docs/original-client-e3.md)."""
    return struct.pack('<HHIIIIIII', category, 0, p1, p2, p3, p4, p5, p6, 0)


ACS_SET_ITEM_LEVEL = 521   # p1 = item level, stored as u16 global (0xa7dd72)

# LogMessage rows (TC sheet, text verified in the local export): params are [item_id, quantity] (INFERRED from the
# SeString: Item name = IntegerParameter(1), quantity = IntegerParameter(2)); subject comes from the player param.
LOG_OBTAINED_ITEM = 750         # "<you>獲得了「<item>」。"
LOG_OBTAINED_ITEM_QTY = 751     # "<you>獲得了「<item>」×<n>。"
# E24 (owner: a coffer gives fewer chat lines than the original): TC LogMessage 1254 「獲得了新的戰利品<item>×<n>。」 (category 57,
# item = IntegerParameter(1), count = IntegerParameter(2) from the SeString bytes, MEASURED-static) is the line for a new treasure
# item; 1798 「獲得了<n>Gil。」 for gil. Which lines a Duty Support (NPC party, no roll) coffer prints is not in local evidence: INFERRED.
LOG_NEW_LOOT = 1254
LOG_OBTAINED_GIL = 1798

# ---------------------------------------------------------------- composite sequences


def container_batch(ctx, container, items):
    """Full contents of one container: ItemInfo/CurrencyCrystalInfo per occupied slot, then ContainerInfo.
    items = iterable of dicts {slot, item_id, quantity, ...item_info kwargs}. Returns [(name, opcode, payload)].
    The client clears the container (0x8274e0) and applies the items when the batch closes (0x82ac40)."""
    if container not in KNOWN_CONTAINERS:
        raise ValueError('container %d unknown to the TC client' % container)
    out = []
    currency = container in (GIL_CONTAINER, CRYSTALS)
    for it in items:
        it = dict(it)
        slot, item_id, qty = it.pop('slot'), it.pop('item_id'), it.pop('quantity', 1)
        if currency:
            out.append(('CurrencyCrystalInfo', OP['CurrencyCrystalInfo'], currency_info(ctx, container, slot, qty, item_id)))
        else:
            out.append(('ItemInfo', OP['ItemInfo'], item_info(ctx, container, slot, item_id, qty, **it)))
    out.append(('ContainerInfo', OP['ContainerInfo'], container_info(ctx, len(out), container)))
    return out


def reply_to_item_operation(op, *, server_ctx=None, model_equip_payload=None, item_level=None,
                            player_stats_payload=None):
    """Server reply to a client 355 (decoded by decode_item_operation). Returns [(name, opcode, payload)].

    Move/Exchange/Split/Merge: the client already changed its own containers before sending (MEASURED for Move and
    Exchange); the server updates its model and releases the pending op with 836 type 7 (ctx echoed, result 0).
    Discard: the client did NOT clear the slot (MEASURED 0x82f0c8). Order follows Kawari (REFERENCE): 836 ack
    {client ctx, 7, 0} first, then 596 Discard under a fresh server ctx T (server_ctx, required) with src = the
    discarded slot and dst container/slot 0xFFFF, then 464 Finish(T, 1). The 596+464 pair goes through the batch
    manager keyed by T and is committed by 0x82fc80 kind 0x16a (MEASURED: clears src).
    If equipped container 1000 is involved, the caller should pass the ModelEquip / item level / PlayerStats
    payloads for the player (send ModelEquip with segment source = player actor).
    ContainerRequest (0x167) carries no pending op: answering it with an ack makes the client send
    ClientTrigger 449; reply with a fresh container_batch() of that container instead (caller's job)."""
    k = op['kind']
    out = []
    if k == KIND['ContainerRequest']:
        return out
    out.append(('InventoryActionAck', OP['InventoryActionAck'],
                inventory_action_ack(op['ctx'], ACK_GENERAL, ACK_RESULT_OK)))
    if k == KIND['Discard']:
        if server_ctx is None:
            raise ValueError('Discard reply needs a fresh server_ctx for the 596/464 batch')
        t = inventory_transaction(server_ctx, KIND['Discard'], src_actor=op['src_actor'],
                                  src_container=op['src_container'], src_slot=op['src_slot'],
                                  src_qty=op['src_qty'], src_item=op['src_item'],
                                  dst_container=0xFFFF, dst_slot=0xFFFF)
        out.append(('InventoryTransaction', OP['InventoryTransaction'], t))
        out.append(('InventoryTransactionFinish', OP['InventoryTransactionFinish'],
                    inventory_transaction_finish(server_ctx, 1)))
    if EQUIPPED in (op['src_container'], op['dst_container']):
        if model_equip_payload is not None:
            out.append(('ModelEquip', OP['ModelEquip'], model_equip_payload))
        if player_stats_payload is not None:
            out.append(('PlayerStats', OP['PlayerStats'], player_stats_payload))
        if item_level is not None:
            out.append(('ActorControlSelf', OP['ActorControlSelf'], actor_control_self(ACS_SET_ITEM_LEVEL, item_level)))
    return out


def refuse_item_operation(op, src_truth, dst_truth=None):
    """Refuse a client 355 whose local change the server does not accept. The client already moved/swapped locally
    (MEASURED 0x82df00 / 0x82e4ce), so the server overwrites both slots with its own contents via 835 (applied at
    once, MEASURED 0xa833f0), then releases the pending op with 836 {ctx, 7, result 0}. Result 0 is chosen over an
    error code because any code outside the switch also unlocks but makes the client send ClientTrigger 449(ctx,
    kind) (MEASURED 0x830484); result 21 would make the client re-run MoveItemSlot on the recorded pair (INFERRED
    revert, untested). src_truth / dst_truth: dict(container, slot, item_id, quantity, **item_info kwargs); item_id 0
    and quantity 0 mean an empty slot. Untested live (owner session I2).

    Discard refusal is different: the client never cleared the slot, so no 835 is needed, and result 0 would print
    LogMessage 720 "discarded" (MEASURED 0x830111). Send only 836 {ctx, 7, result 8}: 0x8304f8 is the generic
    finish and free without the log line or ClientTrigger 449 (MEASURED path; INFERRED as a refusal, untested)."""
    if op['kind'] == KIND['Discard']:
        return [('InventoryActionAck', OP['InventoryActionAck'],
                 inventory_action_ack(op['ctx'], ACK_GENERAL, ACK_RESULT_SILENT))]
    out = []
    for truth in (src_truth, dst_truth):
        if truth is None:
            continue
        t = dict(truth)
        c, s, i, q = t.pop('container'), t.pop('slot'), t.pop('item_id'), t.pop('quantity')
        if c not in KNOWN_CONTAINERS:
            raise ValueError('container %d is not in the client table' % c)
        out.append(('UpdateInventorySlot', OP['UpdateInventorySlot'], update_inventory_slot(0, c, s, i, q, **t)))
    out.append(('InventoryActionAck', OP['InventoryActionAck'],
                inventory_action_ack(op['ctx'], ACK_GENERAL, ACK_RESULT_OK)))
    return out


def loot_packets(ctx, container, slot, item_id, new_quantity, gained, *, hq=False):
    """Server-originated gain (loot, reward, gil): 835 sets the slot to its new total at once, then the chat line.
    For gil use container 2000 slot 0 item 1 (no log line here; row choice for gil is open, see doc)."""
    iid = item_id + (1000000 if hq else 0)
    out = [('UpdateInventorySlot', OP['UpdateInventorySlot'],
            update_inventory_slot(ctx, container, slot, item_id, new_quantity, flags=1 if hq else 0))]
    if container != GIL_CONTAINER:
        row, params = (LOG_OBTAINED_ITEM, [iid]) if gained == 1 else (LOG_OBTAINED_ITEM_QTY, [iid, gained])
        lop, payload = system_log_message(row, params)
        out.append(('SystemLogMessage', lop, payload))
    return out

# ---------------------------------------------------------------- client -> server decoders


def decode_item_operation(p):
    """355 InventoryModify, 48 B (MEASURED builders 0xa6f460...): +0 ctx, +4 kind u32, +8 src actor, +0xc src
    container u32, +0x10 src slot u16, +0x14 src qty, +0x18 src item, +0x1c dst actor, +0x20 dst container u32,
    +0x24 dst slot u16, +0x28 dst qty, +0x2c dst item."""
    if len(p) < 48:
        raise ValueError('InventoryModify payload %d < 48' % len(p))
    (ctx, kind, sa, sc, ss, _, sq, si, da, dc, ds, _, dq, di) = struct.unpack_from('<IIIIHHIIIIHHII', p, 0)
    return {'ctx': ctx, 'kind': kind, 'kind_name': KIND_NAME.get(kind, 'unknown_%#x' % kind),
            'src_actor': sa, 'src_container': sc, 'src_slot': ss, 'src_qty': sq, 'src_item': si,
            'dst_actor': da, 'dst_container': dc, 'dst_slot': ds, 'dst_qty': dq, 'dst_item': di}


def decode_client_trigger(p):
    """119 ClientTrigger built by 0xa6ed60: u32 cmd @0, p1..p4 @4..0x10, u64 @0x18. Inventory-related commands seen
    in the item code: 449 (p2 = 355: ack for an unknown context), 445 (container 2013), 420 (slot refresh)."""
    cmd, p1, p2, p3, p4 = struct.unpack_from('<IIIII', p, 0)
    return {'cmd': cmd, 'p1': p1, 'p2': p2, 'p3': p3, 'p4': p4}


def decode_item_use(p):
    """473 ActionRequest with type 2 = item use (layout docs/original-client-e3.md): u8 @0, type u8 @1, item id
    u32 @4 (HQ +1000000, REFERENCE), seq u16 @8, target u64 @0x10, arg u32 @0x18 (ClientStructs: container<<8|slot
    style 'bag id high byte, slot low byte' or 0xFFFF from the hotbar; REFERENCE, owner capture needed)."""
    t = p[1]
    action, = struct.unpack_from('<I', p, 4)
    seq, = struct.unpack_from('<H', p, 8)
    target, arg = struct.unpack_from('<QI', p, 0x10)
    return {'type': t, 'is_item': t == 2, 'item_id': action, 'seq': seq, 'target': target, 'arg': arg}
