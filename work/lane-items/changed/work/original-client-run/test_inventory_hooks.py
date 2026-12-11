"""Self-test of the items-lane hooks in bridge_front.BridgeConn (no sockets, no rules host: a fake connection and a fake rules link).
Engineering check only. It needs the PATCHED bridge_front.py (work/lane-items/bridge_front.py.patch); on the unpatched file it reports SKIP.

Run: C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe -I -B test_inventory_hooks.py [dir-with-patched-front]
"""
import os
import struct
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
for extra in reversed([a for a in sys.argv[1:2]] + [HERE]):
    sys.path.insert(0, extra)
LIVE = HERE
while LIVE and not os.path.exists(os.path.join(LIVE, 'work', 'original-client-run', 'e3_exp.py')) and not os.path.exists(os.path.join(LIVE, 'e3_exp.py')):
    parent = os.path.dirname(LIVE)
    if parent == LIVE:
        raise SystemExit('live work/original-client-run not found')
    LIVE = parent
sys.path.append(os.path.join(LIVE, 'work', 'original-client-run') if os.path.isdir(os.path.join(LIVE, 'work')) else LIVE)
import inventory_packets as ip  # noqa: E402
import inventory_flow as flow  # noqa: E402
import bridge_front as bf  # noqa: E402

if not hasattr(bf.BridgeConn, 'r_inv_result'):
    print('SKIP bridge_front.py is not patched')
    sys.exit(0)

results = []


def check(name, cond, detail=''):
    results.append((name, bool(cond), detail))


def u32(p, o): return struct.unpack_from('<I', p, o)[0]
def u16(p, o): return struct.unpack_from('<H', p, o)[0]


class FakeConn:
    actor = 0x10000005

    def __init__(self):
        self.sent = []

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, opcode, payload, src))


class FakeLink:
    def __init__(self):
        self.msgs = []

    def send(self, **m):
        self.msgs.append(m)


def bridge():
    import argparse
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = FakeLink(); b.a = argparse.Namespace(char_class=7)
    b.inv_pending = {}; b.inv_mirror = None; b.inv_alloc = flow.CtxAllocator()
    return b


def modify(ctx, kind, sc, ss, dc, ds, item, qty=1):
    return struct.pack('<IIIIHHIIIIHHII', ctx, kind, 0, sc, ss, 0, qty, item, 0, dc, ds, 0, 0, 0)


def slot(c, s, item, qty=1, primary=False):
    return {'c': c, 's': s, 'item': item, 'qty': qty, 'hq': False, 'cond': 30000, 'primary': primary}


SNAP = {'slots': [slot(3500, 0, 2056), slot(0, 1, 5594, 7)], 'gil': 0, 'itemLevel': 0, 'equipped': [], 'job': 'THM', 'level': 5}

b = bridge()
b._on_inventory_modify(modify(0x10000002, 0x16c, 3500, 0, 1000, 0, 2056))
check('no inventory mirror (rules lane off): the 355 is acked locally, nothing goes to the rules', [n for n, *_ in b.c.sent] == ['InventoryActionAck'] and not b.link.msgs)

b = bridge(); b.set_inventory(SNAP)
b._on_inventory_modify(modify(0x10000002, 0x16c, 3500, 0, 1000, 0, 2056))
check('a move/equip is forwarded to the rules as inv-op and the client op is parked, no packet yet',
      len(b.link.msgs) == 1 and b.link.msgs[0]['type'] == 'inv-op' and b.link.msgs[0]['op'] == 'exchange' and b.link.msgs[0]['ctx'] == 0x10000002 and
      0x10000002 in b.inv_pending and not b.c.sent, str(b.link.msgs))
b.r_inv_result({'ctx': 0x10000002, 'accepted': True, 'changed': [slot(3500, 0, 0, 0, True), slot(1000, 0, 2056, 1, True)], 'equippedChanged': True, 'itemLevel': 1,
                'level': 5, 'job': 'THM', 'equipped': [{'slot': 0, 'item': 2056, 'main': '38655689605', 'sub': '0', 'hq': False}]})
check('the rules answer releases the op: 836 ack (type 7, ctx echoed), ModelEquip 420 with class job 7, ACS 521',
      [n for n, *_ in b.c.sent] == ['InventoryActionAck', 'ModelEquip', 'ActorControlSelf'] and b.c.sent[0][2][4] == 7 and u32(b.c.sent[0][2], 0) == 0x10000002
      and b.c.sent[1][2][0x11] == 7 and not b.inv_pending, [n for n, *_ in b.c.sent])
check('the mirror follows the accepted change (armoury emptied, item level 1)', (3500, 0) not in b.inv_mirror.slots and b.inv_mirror.slots[(1000, 0)]['item'] == 2056 and b.inv_mirror.item_level == 1)

b = bridge(); b.set_inventory(SNAP)
b._on_inventory_modify(modify(0x10000004, 0x16a, 0, 1, 0, 1, 5594, 7))
b.r_inv_result({'ctx': 0x10000004, 'accepted': True, 'changed': [slot(0, 1, 0, 0, True)], 'equippedChanged': False, 'itemLevel': 0})
names = [n for n, *_ in b.c.sent]
check('discard through the hooks: ack + 596 + 464 with the player actor as source actor', names == ['InventoryActionAck', 'InventoryTransaction', 'InventoryTransactionFinish']
      and u32(b.c.sent[1][2], 8) == FakeConn.actor, names)

b = bridge(); b.set_inventory(SNAP)
b._on_inventory_modify(modify(0x10000006, 0x16b, 0, 1, 0, 2, 5594, 7))
b.r_inv_result({'ctx': 0x10000006, 'accepted': False, 'reason': 'destination-occupied', 'changed': [], 'truth': [slot(0, 1, 5594, 7, True), slot(0, 2, 5594, 1, True)]})
check('a refusal restores both slots, then acks', [n for n, *_ in b.c.sent] == ['UpdateInventorySlot', 'UpdateInventorySlot', 'InventoryActionAck'])

b = bridge(); b.set_inventory(SNAP)
b.r_inv_result({'ctx': 0x10000099, 'accepted': True, 'changed': []})
check('a result for a ctx nobody parked is ignored (no packet, logged)', not b.c.sent and any('unknown ctx' in l for l in b.logs))

b = bridge(); b.set_inventory(SNAP)
b._on_inventory_modify(modify(0x10000008, 0x16e, 0, 1, 0, 2, 5594, 7))
check('an unmodelled kind (0x16e) is acked locally and never reaches the rules', [n for n, *_ in b.c.sent] == ['InventoryActionAck'] and not b.link.msgs)

b = bridge(); b.set_inventory(SNAP)
b._on_inventory_modify(modify(0x1000000a, 0x167, 0, 0, 0, 0, 0, 0))
check('a container request (0x167) gets a container batch, never an ack, nothing to the rules',
      [n for n, *_ in b.c.sent][-1] == 'ContainerInfo' and 'InventoryActionAck' not in [n for n, *_ in b.c.sent] and not b.link.msgs, [n for n, *_ in b.c.sent])
b._on_inventory_modify(modify(0x1000000c, 0x16c, 3500, 0, 1000, 0, 2056)[:20])
check('a truncated 355 is logged and ignored', any('bad 355' in l for l in b.logs))

b = bridge(); b.set_inventory(SNAP)
b.r_inv_loot({'type': 'inv-loot', 'source': 'kill', 'accepted': True, 'drops': [{'item': 4767, 'qty': 1}], 'changed': [slot(0, 2, 4767, 1)], 'itemLevel': 0, 'gil': 0})
check('loot: slot update then the chat line; the mirror has the new item', [n for n, *_ in b.c.sent] == ['UpdateInventorySlot', 'SystemLogMessage'] and b.inv_mirror.slots[(0, 2)]['item'] == 4767)

b = bridge(); b.set_inventory(SNAP)
b.r_inv({'slots': [slot(0, 0, 5594, 2)], 'gil': 5, 'itemLevel': 0, 'equipped': []})
check('a fresh `inv` message replaces the mirror', list(b.inv_mirror.slots) == [(0, 0)])

link = bf.Link(1)
check('Link has request_inventory and an inventory slot', hasattr(link, 'request_inventory') and link.inventory is None)

passed = sum(1 for _, ok, _ in results if ok)
for name, ok, detail in results:
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '   ' + str(detail)))
print('INVENTORY HOOK CHECKS %d/%d' % (passed, len(results)))
sys.exit(0 if passed == len(results) else 1)
