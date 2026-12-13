"""Inventory flow for the TC 7.3 client: pure functions between the rules host's JSON messages and inventory_packets.

Nothing here opens a socket or touches a file. The front (bridge_front.py / zone_c.py) feeds it the messages of the rules host
(RunService.Items.cs through InventoryHost.cs) and sends what it returns. Every function returns lists of
(name, opcode, payload) tuples ready for `zone_c.ZoneConn.ipc(name, payload, opcode=opcode)`; the builders are the ones of
inventory_packets.py (not duplicated). Evidence labels and the measured layouts: docs/original-client-inventory-packets.md.
Engineering check only: nothing here was accepted by the client.

Rules host messages (documented in work/lane-items/PATCH.md):
  inv         {"slots":[{c,s,item,qty,hq,cond}], "gil", "itemLevel", "equipped":[{slot,item,main,sub,hq}], "job", "level"}
  inv-result  {"ctx", "op", "accepted", "reason", "changed":[slot+primary], "truth":[slot], "equippedChanged", "itemLevel", "equipped":[...], ...}
  inv-loot    {"source": kill|grant|gil, "accepted", "drops":[{item,qty}], "changed":[slot], "itemLevel", "gil"}
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import inventory_packets as ip  # noqa: E402  (same directory in the live tree)
import e27_glamour_wire as e27g  # noqa: E402  (E27 c5-sys-glamour, inert unless OF_E27_GLAMOUR=1)

# ---------------------------------------------------------------- constants
HQ_OFFSET = 1_000_000          # ItemInfo +0x10: HQ items carry item id + 1,000,000 (REFERENCE ClientStructs; INFERRED for TC)
FLAG_HQ = 1                    # ItemInfo +0x20 flags bit (REFERENCE)
# implementation_choice: the smallest container sizes any known client version uses, so a slot index we send is always inside the
# client's container. Must equal InvContainers in ClientInventory.cs.
# E14: the client's own sizes, MEASURED container init 0x8270e0 (+0x14): armoury 35, main hand 3500 / rings 3300 50, soul crystal 3400 25
# (the earlier 25 for every armoury container refused the last two rows of the 5 x 7 armoury grid: owner bug, e14-t2 log)
BAG_SIZE, ARMOURY_SIZE, EQUIPPED_SLOTS, CRYSTAL_SLOTS = 35, 35, 14, 18
ARMOURY_SIZE_BY_CONTAINER = {3500: 50, 3300: 50, 3400: 25}

# the rules vocabulary of a client InventoryModify kind (TC numbering, inventory_packets.KIND)
KIND_TO_RULES_OP = {ip.KIND['Discard']: 'discard', ip.KIND['Move']: 'move', ip.KIND['Exchange']: 'exchange',
                    ip.KIND['Split']: 'split', 0x16f: 'merge'}
# documented login order (doc 4.1): bags, equipped, gil, crystals, key items, then the armoury containers; the rest after
LOGIN_FIRST = (0, 1, 2, 3, 1000, 2000, 2001, 2004) + ip.ARMOURY
# equipped slots -> the 10 gear u32 of ModelEquip 420 / CommonSpawn (head, body, hands, legs, feet, ears, neck, wrists, ring R, ring L; no waist)
GEAR_ORDER = (2, 3, 4, 6, 7, 8, 9, 10, 11, 12)
SERVER_CTX_BASE = 0x20000000   # client ids are 0x10000000.., login batches use 0..; server transactions live here


def capacity(container):
    """Slots the front may address in a container (0 = never send)."""
    if container in ip.BAGS:
        return BAG_SIZE
    if container in ip.ARMOURY:
        return ARMOURY_SIZE_BY_CONTAINER.get(container, ARMOURY_SIZE)
    if container == ip.EQUIPPED:
        return EQUIPPED_SLOTS
    if container == ip.CRYSTALS:
        return CRYSTAL_SLOTS
    if container == ip.GIL_CONTAINER:
        return 1
    return 0


class CtxAllocator:
    """Fresh context ids for server-originated batches (596/464 pairs). Never equal to a client 355 id or a login batch id."""

    def __init__(self, start=SERVER_CTX_BASE):
        self.n = start

    def next(self):
        v = self.n
        self.n = SERVER_CTX_BASE | ((self.n + 1) & 0x0FFFFFFF)
        return v


def _log(log, text):
    if log:
        log(text)


def _usable(c, s, log=None, what=''):
    """A slot the client may be sent: known container (an unknown id in 596 crashes the client) and a slot inside it."""
    if c not in ip.KNOWN_CONTAINERS:
        _log(log, 'inventory: %s skipped: container %s is not in the client table' % (what, c))
        return False
    cap = capacity(c)
    if not 0 <= s < max(cap, 1) or cap == 0:
        _log(log, 'inventory: %s skipped: slot %s outside container %s (capacity %s)' % (what, s, c, cap))
        return False
    return True


def _wire(slot):
    """(item id on the wire, ItemInfo kwargs) of a rules slot dict {item, qty, hq, cond}."""
    hq = bool(slot.get('hq'))
    kw = {}
    if hq:
        kw['flags'] = FLAG_HQ
    if slot.get('cond') not in (None, 0):
        kw['condition'] = int(slot['cond'])
    kw = e27g.slot_kwargs(slot, kw)   # E27 c5-sys-glamour (returns kw unchanged when off)
    return int(slot['item']) + (HQ_OFFSET if hq else 0), kw


# ---------------------------------------------------------------- (a) login
def login_batches(snapshot, containers=(), ctx_start=0, log=None):
    """The full inventory as the login packet batches: per container the 416 (298 for gil/crystals) of each occupied slot followed by
    its 103 with the same fresh context id. `containers` = the containers the front already sent empty (zone_c.CONTAINERS): they are
    all sent, filled or empty, so nothing the client expected goes missing. Order: LOGIN_FIRST, then the rest in the given order.
    Unknown containers and out-of-range slots are skipped and logged. The gil slot (2000, 0) is always present."""
    by = {}
    for s in snapshot.get('slots', []):
        if int(s.get('item', 0)) == 0 or int(s.get('qty', 0)) < 0:
            continue
        c, n = int(s['c']), int(s['s'])
        if not _usable(c, n, log, 'login slot %s/%s' % (c, n)):
            continue
        by.setdefault(c, {})[n] = s
    if 0 not in by.get(ip.GIL_CONTAINER, {}):
        by.setdefault(ip.GIL_CONTAINER, {})[0] = {'item': ip.GIL_ITEM_ID, 'qty': int(snapshot.get('gil', 0)), 'hq': False}
    order = []
    for c in list(LOGIN_FIRST) + list(containers) + sorted(by):
        if c in ip.KNOWN_CONTAINERS and c not in order and (c in by or c in containers or c in LOGIN_FIRST[:8]):
            order.append(c)
    out, ctx = [], ctx_start
    for c in order:
        items = []
        for n, s in sorted(by.get(c, {}).items()):
            wire_item, kw = _wire(s)
            if c in (ip.GIL_CONTAINER, ip.CRYSTALS):
                items.append(dict(slot=n, item_id=int(s['item']), quantity=int(s['qty'])))
            else:
                items.append(dict(slot=n, item_id=wire_item, quantity=int(s['qty']), **kw))
        out.extend(ip.container_batch(ctx, c, items))
        ctx += 1
    return out


def item_level_packets(snapshot_or_result):
    """ActorControlSelf 521 (SetItemLevel) from a snapshot or an inv-result."""
    return [('ActorControlSelf', ip.OP['ActorControlSelf'],
             ip.actor_control_self(ip.ACS_SET_ITEM_LEVEL, int(snapshot_or_result.get('itemLevel', 0))))]


# ---------------------------------------------------------------- models (ModelEquip 420 and PlayerSpawn)
def _by_slot(equipped):
    return {int(e['slot']): e for e in equipped or []}


def _gear_u32(entry):
    """MEASURED 0x86b0bb: u16 set id, u8 variant, u8 stain. INFERRED from the doc: id = raw & 0xFFFF, variant = (raw >> 16) & 0xFF."""
    if not entry:
        return 0
    raw = int(entry['main'])
    return ip.gear_model(raw & 0xFFFF, (raw >> 16) & 0xFF)


def spawn_models(equipped):
    """(main u64, off u64, [10 gear u32]) for the CommonSpawn equipment fields (bridge_front.dress) and ModelEquip 420.
    implementation_choice: the sub weapon is the equipped off hand item's ModelMain, else the main hand item's ModelSub (the same rule the
    charamake record uses: chara_lobby gear_off = starter weapon ModelSub)."""
    if e27g.on(): return e27g.spawn_models(equipped)   # E27 c5-sys-glamour
    by = _by_slot(equipped)
    main = int(by[0]['main']) if 0 in by else 0
    if 1 in by:
        off = int(by[1]['main'])
    else:
        off = int(by[0].get('sub', 0)) if 0 in by else 0
    return main, off, [_gear_u32(by.get(s)) for s in GEAR_ORDER]


def model_equip_payload(equipped, class_job, level):
    """ModelEquip 420, 72 B (inventory_packets.model_equip). Send with segment source = the player actor."""
    if e27g.on(): return e27g.model_equip_payload(equipped, class_job, level)   # E27 c5-sys-glamour
    main, off, gear = spawn_models(equipped)
    return ip.model_equip(main, off, class_job, level, gear)


# ---------------------------------------------------------------- client request -> rules
def rules_message(op):
    """The `inv-op` JSON message for a decoded client 355 (inventory_packets.decode_item_operation), or None when the kind is not one the
    rules handle (the caller then acks it locally: see reply_without_rules)."""
    name = KIND_TO_RULES_OP.get(op['kind'])
    if name is None:
        return None
    return {'type': 'inv-op', 'ctx': op['ctx'], 'op': name, 'kind': op['kind'],
            'srcC': op['src_container'], 'srcS': op['src_slot'], 'srcQ': op['src_qty'], 'srcItem': op['src_item'],
            'dstC': op['dst_container'], 'dstS': op['dst_slot'], 'dstQ': op['dst_qty'], 'dstItem': op['dst_item']}


def _ack(op, result=ip.ACK_RESULT_OK):
    return ('InventoryActionAck', ip.OP['InventoryActionAck'], ip.inventory_action_ack(op['ctx'], ip.ACK_GENERAL, result))


def reply_without_rules(op, log=None):
    """No rules answer is available (kind the rules do not model, link down): release the client's pending operation and nothing else.
    Never ack a ContainerRequest (kind 0x167): that makes the client send ClientTrigger 449; it gets no reply here at all.
    Result 8 (finish silently) is used for a Discard (no log line), result 0 for the rest, so no slot stays locked."""
    if op['kind'] == ip.KIND['ContainerRequest']:
        return []
    if op['kind'] not in KIND_TO_RULES_OP:
        _log(log, 'inventory: unhandled InventoryModify kind %#x acked and ignored (ctx %#x)' % (op['kind'], op['ctx']))
    return [_ack(op, ip.ACK_RESULT_SILENT if op['kind'] == ip.KIND['Discard'] else ip.ACK_RESULT_OK)]


def _slot_args(s):
    wire_item, kw = _wire(s)
    return wire_item, kw


def reply_to_result(op, result, *, player_actor, ctx_alloc, class_job=0, log=None):
    """The reply sequence to a client 355 once the rules answered (`inv-result`).

    Accepted: 835 for every changed slot that is not the request's own src/dst (the client did not make those changes locally:
    a displaced off hand, a moved replaced item), then the 836 type-7 ack echoing the client ctx (+ 596/464 under a fresh server ctx for a
    Discard, via reply_to_item_operation), then, when an equipped slot changed, ModelEquip 420 and ACS 521 item level.
    Refused: the server's truth of src/dst by 835, then the ack (result 0); a refused Discard gets only 836 result 8.
    A request that names a container the client does not know is only released with result 8 (an unknown container in 596 crashes)."""
    kind = op['kind']
    if kind == ip.KIND['ContainerRequest']:
        return []
    names = [op['src_container']] if kind == ip.KIND['Discard'] else [op['src_container'], op['dst_container']]
    if kind not in KIND_TO_RULES_OP or any(c not in ip.KNOWN_CONTAINERS for c in names):
        _log(log, 'inventory: kind %#x / containers %s not handled by the front: released silently' % (kind, names))
        return [_ack(op, ip.ACK_RESULT_SILENT)]
    wire_op = dict(op, src_actor=player_actor)
    if not result.get('accepted'):
        truth = {(int(t['c']), int(t['s'])): t for t in result.get('truth', [])}

        def t(c, s):
            slot = truth.get((c, s))
            if slot is None or not _usable(c, s, log, 'truth'):
                return None
            wire_item, kw = _slot_args(slot)
            return dict(container=c, slot=s, item_id=wire_item if int(slot['item']) else 0, quantity=int(slot['qty']), **kw)
        src = t(op['src_container'], op['src_slot'])
        dst = t(op['dst_container'], op['dst_slot']) if kind != ip.KIND['Discard'] else None
        if src is None and dst is None and kind != ip.KIND['Discard']:
            return [_ack(op)]
        return ip.refuse_item_operation(wire_op, src, dst)
    out = []
    for c in result.get('changed', []):
        if c.get('primary') or not _usable(int(c['c']), int(c['s']), log, 'side effect'):
            continue
        wire_item, kw = _slot_args(c)
        out.append(('UpdateInventorySlot', ip.OP['UpdateInventorySlot'],
                    ip.update_inventory_slot(0, int(c['c']), int(c['s']), wire_item if int(c['item']) else 0, int(c['qty']), **kw)))
    equipped_change = bool(result.get('equippedChanged'))
    server_ctx = ctx_alloc.next() if kind == ip.KIND['Discard'] else None
    out.extend(ip.reply_to_item_operation(
        wire_op, server_ctx=server_ctx,
        model_equip_payload=model_equip_payload(result.get('equipped', []), class_job, int(result.get('level', 1))) if equipped_change else None,
        item_level=int(result.get('itemLevel', 0)) if equipped_change else None))
    return out


def reply_to_server_change(result, *, class_job=0, log=None):
    """E13 TEST AID path (`invtest` front command, labelled): the rules applied an inventory operation the CLIENT never requested, so
    the client changed nothing locally. Send 835 for EVERY changed slot (primary included) and, when an equipped slot changed, ModelEquip 420
    and ACS 521. No 836 ack (there is no client ctx to release). A refused operation sends nothing."""
    if not result.get('accepted'):
        _log(log, 'inventory: server-side change refused: %s' % result.get('reason'))
        return []
    out = []
    for c in result.get('changed', []):
        if not _usable(int(c['c']), int(c['s']), log, 'server change'):
            continue
        wire_item, kw = _slot_args(c)
        out.append(('UpdateInventorySlot', ip.OP['UpdateInventorySlot'],
                    ip.update_inventory_slot(0, int(c['c']), int(c['s']), wire_item if int(c['item']) else 0, int(c['qty']), **kw)))
    if result.get('equippedChanged'):
        out.append(('ModelEquip', ip.OP['ModelEquip'], model_equip_payload(result.get('equipped', []), class_job, int(result.get('level', 1)))))
        out.append(('ActorControlSelf', ip.OP['ActorControlSelf'], ip.actor_control_self(ip.ACS_SET_ITEM_LEVEL, int(result.get('itemLevel', 0)))))
    return out


# ---------------------------------------------------------------- (c) loot / grants
def loot_packets_from(msg, log=None):
    """A server-side gain (`inv-loot`): 835 for each changed slot (applied at once), then one chat line per dropped item (SystemLogMessage 488,
    LogMessage row 750 / 751; param order INFERRED, doc 4.5). Gil changes give the slot update only."""
    if not msg.get('accepted', True):
        _log(log, 'inventory: gain refused: %s' % msg.get('reason'))
        return []
    out = []
    for c in msg.get('changed', []):
        if not _usable(int(c['c']), int(c['s']), log, 'gain slot'):
            continue
        wire_item, kw = _slot_args(c)
        out.append(('UpdateInventorySlot', ip.OP['UpdateInventorySlot'],
                    ip.update_inventory_slot(0, int(c['c']), int(c['s']), wire_item if int(c['item']) else 0, int(c['qty']), **kw)))
    if msg.get('source') != 'gil':
        for d in msg.get('drops', []):
            if msg.get('source') == 'coffer' and os.environ.get('OF_COFFER_LOOT_LINE', '0') == '1':   # candidate only (no Duty Support source): off by default
                op, payload = ip.system_log_message(ip.LOG_NEW_LOOT, [int(d['item']), int(d['qty'])])
                out.append(('SystemLogMessage', op, payload))
            row, params = (ip.LOG_OBTAINED_ITEM, [int(d['item'])]) if int(d['qty']) == 1 else (ip.LOG_OBTAINED_ITEM_QTY, [int(d['item']), int(d['qty'])])
            op, payload = ip.system_log_message(row, params)
            out.append(('SystemLogMessage', op, payload))
    return out


# ---------------------------------------------------------------- the front's copy of the inventory (for ContainerRequest 0x167)
class InventoryMirror:
    """The last inventory the front knows (login snapshot + every inv-result / inv-loot), so a client container request (355 kind 0x167)
    can be answered with a full batch of that container. The rules host stays authoritative."""

    def __init__(self, snapshot):
        self.slots = {}
        self.gil = int(snapshot.get('gil', 0))
        for s in snapshot.get('slots', []):
            if int(s.get('item', 0)):
                self.slots[(int(s['c']), int(s['s']))] = dict(s)
        self.item_level = int(snapshot.get('itemLevel', 0))

    def apply(self, changed, item_level=None):
        for c in changed:
            key = (int(c['c']), int(c['s']))
            if int(c.get('item', 0)) == 0:
                self.slots.pop(key, None)
            else:
                self.slots[key] = dict(c)
            if key == (ip.GIL_CONTAINER, 0):
                self.gil = int(c.get('qty', 0))
        if item_level is not None:
            self.item_level = int(item_level)

    def container_slots(self, container):
        return [dict(s, slot=k[1]) for k, s in sorted(self.slots.items()) if k[0] == container]


def reply_to_container_request(container, mirror, ctx_alloc, log=None):
    """355 kind 0x167: no pending operation exists, so no ack. Answer with the whole container as a fresh batch."""
    if container not in ip.KNOWN_CONTAINERS or capacity(container) == 0:
        _log(log, 'inventory: container request for %s ignored (not in the client table or no model)' % container)
        return []
    items = []
    for s in mirror.container_slots(container):
        if not _usable(container, s['slot'], log, 'container request'):
            continue
        wire_item, kw = _wire(s)
        if container in (ip.GIL_CONTAINER, ip.CRYSTALS):
            items.append(dict(slot=s['slot'], item_id=int(s['item']), quantity=int(s['qty'])))
        else:
            items.append(dict(slot=s['slot'], item_id=wire_item, quantity=int(s['qty']), **kw))
    return ip.container_batch(ctx_alloc.next(), container, items)
