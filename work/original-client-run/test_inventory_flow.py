"""Self-test for inventory_flow.py (engineering check only: packet sequences and field values against the layouts of
docs/original-client-inventory-packets.md; nothing here was accepted by the client).

Run: C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe -I -B test_inventory_flow.py
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if not os.path.exists(os.path.join(HERE, 'inventory_packets.py')):      # run from work/lane-items/changed: use the live tree's builders
    d = HERE
    while d and not os.path.exists(os.path.join(d, 'work', 'original-client-run', 'inventory_packets.py')):
        nd = os.path.dirname(d)
        if nd == d:
            raise SystemExit('inventory_packets.py not found above ' + HERE)
        d = nd
    sys.path.insert(0, os.path.join(d, 'work', 'original-client-run'))
import inventory_packets as ip  # noqa: E402
import inventory_flow as fl  # noqa: E402

results = []


def check(name, cond, detail=''):
    results.append((name, bool(cond), detail))


def u32(p, o): return struct.unpack_from('<I', p, o)[0]
def u16(p, o): return struct.unpack_from('<H', p, o)[0]


def names(seq): return [n for n, _, _ in seq]


def slot(c, s, item, qty=1, hq=False, primary=False):
    return {'c': c, 's': s, 'item': item, 'qty': qty, 'hq': hq, 'cond': 30000, 'primary': primary}


EQUIPPED = [{'slot': 0, 'item': 2055, 'main': '38655689605', 'sub': '0', 'hq': False},
            {'slot': 3, 'item': 2983, 'main': '131156', 'sub': '0', 'hq': False},
            {'slot': 4, 'item': 3520, 'main': '131156', 'sub': '0', 'hq': False},
            {'slot': 6, 'item': 3296, 'main': '131156', 'sub': '0', 'hq': False},
            {'slot': 7, 'item': 3750, 'main': '131156', 'sub': '0', 'hq': False}]
SNAP = {'slots': [slot(1000, 0, 2055), slot(1000, 3, 2983), slot(1000, 4, 3520), slot(1000, 6, 3296), slot(1000, 7, 3750),
                  slot(0, 2, 5594, 30), slot(0, 3, 5594, 1, hq=True), slot(3500, 0, 2056), slot(2001, 0, 2, 12), slot(2000, 0, 1, 700)],
        'gil': 700, 'itemLevel': 2, 'equipped': EQUIPPED, 'job': 'THM', 'level': 1}
ZONE_CONTAINERS = [0, 1, 2, 3, 1000, 2000, 2001, 2003, 2004, 2005, 2007, 3200, 3201, 3202, 3203, 3205, 3206, 3207, 3208, 3209, 3300, 3400, 3500]
PLAYER = 0x10000005

# ---- (a) login batches
seq = fl.login_batches(SNAP, ZONE_CONTAINERS)
infos = [(n, op, p) for n, op, p in seq if n == 'ContainerInfo']
check('one ContainerInfo per container sent, all 23 of the current login', len(infos) == len(ZONE_CONTAINERS), len(infos))
check('sizes 416:64 298:24 103:16', all(len(p) == ip.WIRE_SIZE[op] for _, op, p in seq))
order = [u32(p, 8) for _, _, p in infos]
check('documented order first: 0 1 2 3 1000 2000 2001 2004 then armoury', order[:8] == [0, 1, 2, 3, 1000, 2000, 2001, 2004] and order[8:11] == [3500, 3200, 3201], order[:12])
check('every requested container is sent (filled or empty)', set(ZONE_CONTAINERS) <= set(order))
# each batch: the packets with ctx N, ContainerInfo count = number of item packets, ctx unique
ok_batches, seen_ctx = True, set()
i = 0
while i < len(seq):
    j = i
    while seq[j][0] != 'ContainerInfo':
        j += 1
    ctx = u32(seq[j][2], 0)
    n_items = u32(seq[j][2], 4)
    ok_batches &= (j - i == n_items) and all(u32(p, 0) == ctx for _, _, p in seq[i:j + 1]) and ctx not in seen_ctx
    seen_ctx.add(ctx)
    i = j + 1
check('each batch: items carry the batch ctx, ContainerInfo num_items = their count, ctx never reused', ok_batches)
equipped_items = [(u16(p, 0xa), u32(p, 0x10)) for n, op, p in seq if n == 'ItemInfo' and u16(p, 8) == 1000]
check('equipped container carries the 5 starter pieces by slot', equipped_items == [(0, 2055), (3, 2983), (4, 3520), (6, 3296), (7, 3750)], equipped_items)
bag = {u16(p, 0xa): (u32(p, 0xc), u32(p, 0x10), p[0x20]) for n, op, p in seq if n == 'ItemInfo' and u16(p, 8) == 0}
check('bag slots: stack quantity and HQ encoding (id + 1,000,000, flags 1)', bag == {2: (30, 5594, 0), 3: (1, 5594 + 1_000_000, 1)}, bag)
cur = [(op, u16(p, 4), u16(p, 6), u32(p, 8), u32(p, 0x10)) for n, op, p in seq if n == 'CurrencyCrystalInfo']
check('gil and crystals go through CurrencyCrystalInfo 298', cur == [(298, 2000, 0, 700, 1), (298, 2001, 0, 12, 2)], cur)
check('the 5 equipped + 2 bag + 1 armoury + gil + crystal item packets and nothing else', sum(1 for n, _, _ in seq if n in ('ItemInfo', 'CurrencyCrystalInfo')) == 10)
logs = []
bad = dict(SNAP, slots=SNAP['slots'] + [slot(9999, 0, 5594), slot(12345, 1, 5594), slot(0, 99, 5594), slot(3500, 50, 2056)])   # E14: 3500 holds 50 (MEASURED), was slot 25
seq2 = fl.login_batches(bad, ZONE_CONTAINERS, log=logs.append)
check('unknown container and out-of-range slots are skipped and logged, nothing raised', len(logs) == 4 and len(seq2) == len(seq), logs)
check('an empty snapshot still sends the gil slot (qty 0)', any(n == 'CurrencyCrystalInfo' and u32(p, 8) == 0 for n, _, p in fl.login_batches({'slots': [], 'gil': 0}, [])))
check('item level packet: ACS 521', fl.item_level_packets(SNAP)[0][1] == 522 and u16(fl.item_level_packets(SNAP)[0][2], 0) == 521 and u32(fl.item_level_packets(SNAP)[0][2], 4) == 2)

# ---- models
main, off, gear = fl.spawn_models(EQUIPPED)
check('spawn models equal the values the bridge hard-codes for the THM start (weapon 38655689605, body/hands/legs/feet 131156)',
      main == 38655689605 and off == 0 and gear == [0, 131156, 131156, 131156, 131156, 0, 0, 0, 0, 0], (main, off, gear))
try:
    sys.path.insert(0, os.path.join(HERE))
    import bridge_front as bf  # noqa: E402
    check('same as bridge_front.PLAYER_MAIN / PLAYER_GEAR', main == bf.PLAYER_MAIN and gear[1:5] == [bf.PLAYER_GEAR[s] for s in ('Body', 'Hands', 'Legs', 'Feet')])
except ImportError:
    pass
m, o, g = fl.spawn_models([{'slot': 0, 'item': 1, 'main': '10', 'sub': '77'}, {'slot': 1, 'item': 2, 'main': '55', 'sub': '0'}])
check('off hand item wins; without one the main hand ModelSub is the sub weapon', o == 55 and fl.spawn_models([{'slot': 0, 'item': 1, 'main': '10', 'sub': '77'}])[1] == 77)
me = fl.model_equip_payload(EQUIPPED, 7, 1)
check('ModelEquip 72 B with weapon u64, classjob, level and gear at +0x14', len(me) == 72 and struct.unpack_from('<Q', me, 0)[0] == 38655689605 and me[0x11] == 7 and me[0x12] == 1 and u32(me, 0x14 + 4) == 131156)
check('gear id/variant split: raw 65673 = set 137 variant 1', fl._gear_u32({'main': '65673'}) == 137 | (1 << 16))

# ---- request -> rules
def op_of(kind, ctx=0x10000002, sc=3500, ss=0, dc=1000, ds=0, si=2055, sq=1):
    return ip.decode_item_operation(struct.pack('<IIIIHHIIIIHHII', ctx, kind, 0, sc, ss, 0, sq, si, 0, dc, ds, 0, 0, 0))

mv = fl.rules_message(op_of(ip.KIND['Exchange']))
check('rules message of an Exchange', mv == {'type': 'inv-op', 'ctx': 0x10000002, 'op': 'exchange', 'kind': 0x16c, 'srcC': 3500, 'srcS': 0, 'srcQ': 1, 'srcItem': 2055,
                                              'dstC': 1000, 'dstS': 0, 'dstQ': 0, 'dstItem': 0}, mv)
check('kinds map: 0x16a discard 0x16b move 0x16d split 0x16f merge', [fl.rules_message(op_of(k))['op'] for k in (0x16a, 0x16b, 0x16d, 0x16f)] == ['discard', 'move', 'split', 'merge'])
check('0x167, 0x16e and unknown kinds have no rules message', all(fl.rules_message(op_of(k)) is None for k in (0x167, 0x16e, 0x199)))
logs = []
r = fl.reply_without_rules(op_of(0x16e), logs.append)
check('unknown kind is acked (never left locked) and logged', len(r) == 1 and r[0][1] == 836 and r[0][2][4] == 7 and r[0][2][5] == 0 and logs)
check('ContainerRequest 0x167 is never acked', fl.reply_without_rules(op_of(0x167)) == [] and fl.reply_to_result(op_of(0x167), {'accepted': True}, player_actor=PLAYER, ctx_alloc=fl.CtxAllocator()) == [])
check('rules unavailable: discard released silently (result 8), move result 0',
      fl.reply_without_rules(op_of(0x16a))[0][2][5] == 8 and fl.reply_without_rules(op_of(0x16b))[0][2][5] == 0)

# ---- (b) accepted replies
alloc = fl.CtxAllocator()
equip_result = {'accepted': True, 'reason': None, 'equippedChanged': True, 'itemLevel': 3, 'level': 1, 'job': 'THM', 'equipped': EQUIPPED,
                'changed': [slot(3500, 0, 0, 0, primary=True), slot(1000, 0, 2055, primary=True), slot(3200, 0, 2219, primary=False)]}
rep = fl.reply_to_result(op_of(0x16c), equip_result, player_actor=PLAYER, ctx_alloc=alloc, class_job=7)
check('equip: side-effect 835 first, then 836 ack(type 7, result 0, ctx echoed), then 420, ACS 521',
      names(rep) == ['UpdateInventorySlot', 'InventoryActionAck', 'ModelEquip', 'ActorControlSelf'], names(rep))
ack = rep[1][2]
check('ack echoes the client ctx with type 7 result 0', u32(ack, 0) == 0x10000002 and ack[4] == 7 and ack[5] == 0)
side = rep[0][2]
check('side effect 835 = the displaced slot (3200 slot 0 item 2219)', u16(side, 8) == 3200 and u16(side, 0xa) == 0 and u32(side, 0x10) == 2219 and u32(side, 0xc) == 1)
check('420 carries class job 7 and 521 carries the new item level', rep[2][2][0x11] == 7 and u16(rep[3][2], 0) == 521 and u32(rep[3][2], 4) == 3)
plain = fl.reply_to_result(op_of(0x16b, sc=0, ss=1, dc=0, ds=2, si=5594), {'accepted': True, 'equippedChanged': False, 'itemLevel': 2,
                           'changed': [slot(0, 1, 0, 0, primary=True), slot(0, 2, 5594, 3, primary=True)]}, player_actor=PLAYER, ctx_alloc=alloc)
check('bag move: only the ack (the client already moved locally)', names(plain) == ['InventoryActionAck'], names(plain))
dis = fl.reply_to_result(op_of(0x16a, sc=0, ss=1, dc=0, ds=1, si=5594, sq=3), {'accepted': True, 'changed': [slot(0, 1, 0, 0, primary=True)]},
                         player_actor=PLAYER, ctx_alloc=alloc)
check('discard: ack, 596 Discard, 464 Finish', names(dis) == ['InventoryActionAck', 'InventoryTransaction', 'InventoryTransactionFinish'], names(dis))
t = dis[1][2]
check('596: fresh server ctx (not the client ctx), kind 0x16a, src actor = player, src container/slot/qty/item, dst 0xFFFF',
      u32(t, 0) >= fl.SERVER_CTX_BASE and u32(t, 0) != 0x10000002 and u32(t, 4) == 0x16a and u32(t, 8) == PLAYER and u32(t, 0xc) == 0 and u16(t, 0x10) == 1
      and u32(t, 0x14) == 3 and u32(t, 0x18) == 5594 and u32(t, 0x20) == 0xFFFF)
check('464 uses the same server ctx and packet count 2', u32(dis[2][2], 0) == u32(t, 0) and dis[2][2][0xd] == 2)
check('server ctx ids never repeat', len({alloc.next() for _ in range(1000)}) == 1000)

# ---- unknown container guard
logs = []
unk = fl.reply_to_result(op_of(0x16a, sc=7777, ss=0, dc=7777, ds=0), {'accepted': True, 'changed': []}, player_actor=PLAYER, ctx_alloc=alloc, log=logs.append)
check('discard naming an unknown container: released with result 8, no 596 (would crash the client), no exception', names(unk) == ['InventoryActionAck'] and unk[0][2][5] == 8 and logs)
unk2 = fl.reply_to_result(op_of(0x16b, sc=0, ss=0, dc=4242, ds=0), {'accepted': True, 'changed': []}, player_actor=PLAYER, ctx_alloc=alloc)
check('move to an unknown container: released with result 8', names(unk2) == ['InventoryActionAck'] and unk2[0][2][5] == 8)
check('no 596 is ever built for a container outside the client table',
      all(not (n == 'InventoryTransaction' and u32(p, 0xc) not in ip.KNOWN_CONTAINERS) for n, _, p in dis + rep))

# ---- refusals
refused = {'accepted': False, 'reason': 'destination-occupied', 'changed': [], 'truth': [slot(0, 1, 5594, 7, primary=True), slot(0, 2, 5594, 3, primary=True)]}
rf = fl.reply_to_result(op_of(0x16b, sc=0, ss=1, dc=0, ds=2, si=5594), refused, player_actor=PLAYER, ctx_alloc=alloc)
check('refused move: 835 for src and dst with the server truth, then the ack (result 0)', names(rf) == ['UpdateInventorySlot', 'UpdateInventorySlot', 'InventoryActionAck'] and rf[2][2][5] == 0, names(rf))
check('the 835s carry the server quantities', u32(rf[0][2], 0xc) == 7 and u32(rf[1][2], 0xc) == 3 and u16(rf[1][2], 0xa) == 2)
empty_truth = fl.reply_to_result(op_of(0x16b, sc=0, ss=4, dc=0, ds=5, si=5594), {'accepted': False, 'reason': 'source-empty', 'changed': [],
                                'truth': [slot(0, 4, 0, 0, primary=True), slot(0, 5, 0, 0, primary=True)]}, player_actor=PLAYER, ctx_alloc=alloc)
check('an empty server slot is restored as item 0 qty 0', u32(empty_truth[0][2], 0x10) == 0 and u32(empty_truth[0][2], 0xc) == 0)
rd = fl.reply_to_result(op_of(0x16a, sc=3400, ss=0, dc=3400, ds=0, si=4548), {'accepted': False, 'reason': 'item-indisposable', 'changed': [],
                        'truth': [slot(3400, 0, 4548, 1, primary=True)]}, player_actor=PLAYER, ctx_alloc=alloc)
check('refused discard: only 836 result 8 (no 835, no log line)', names(rd) == ['InventoryActionAck'] and rd[0][2][5] == 8)
nt = fl.reply_to_result(op_of(0x16b), {'accepted': False, 'reason': 'x', 'changed': []}, player_actor=PLAYER, ctx_alloc=alloc)
check('refusal without any truth still releases the op', names(nt) == ['InventoryActionAck'])

# ---- (c) loot
kill = {'type': 'inv-loot', 'source': 'kill', 'accepted': True, 'drops': [{'item': 4767, 'qty': 1}], 'changed': [slot(0, 4, 4767, 1)], 'itemLevel': 2, 'gil': 700}
lp = fl.loot_packets_from(kill)
check('loot: 835 for the slot, then SystemLogMessage 488 row 750 with [item]', names(lp) == ['UpdateInventorySlot', 'SystemLogMessage'] and lp[1][1] == 488
      and u32(lp[1][2], 4) == 750 and lp[1][2][8] == 1 and u32(lp[1][2], 0xc) == 4767 and u32(lp[0][2], 0x10) == 4767 and u16(lp[0][2], 8) == 0 and u16(lp[0][2], 0xa) == 4, lp)
many = fl.loot_packets_from({'source': 'grant', 'accepted': True, 'drops': [{'item': 5594, 'qty': 3}], 'changed': [slot(0, 0, 5594, 3)]})
check('loot of several: row 751 with [item, qty]', u32(many[1][2], 4) == 751 and many[1][2][8] == 2 and u32(many[1][2], 0xc) == 5594 and u32(many[1][2], 0x10) == 3)
gil = fl.loot_packets_from({'source': 'gil', 'accepted': True, 'drops': [], 'changed': [slot(2000, 0, 1, 1200)]})
check('gil: only the slot update on container 2000 slot 0 item 1', names(gil) == ['UpdateInventorySlot'] and u16(gil[0][2], 8) == 2000 and u32(gil[0][2], 0x10) == 1 and u32(gil[0][2], 0xc) == 1200)
check('a refused gain sends nothing', fl.loot_packets_from({'source': 'kill', 'accepted': False, 'reason': 'bag-full', 'drops': [], 'changed': []}) == [])
logs = []
check('a gain naming an unknown container is skipped', fl.loot_packets_from({'source': 'kill', 'accepted': True, 'drops': [], 'changed': [slot(8888, 0, 1, 1)]}, logs.append) == [] and logs)

# ---- container request 0x167 and mirror
mirror = fl.InventoryMirror(SNAP)
mirror.apply(equip_result['changed'] + kill['changed'], item_level=3)
cr = fl.reply_to_container_request(0, mirror, alloc)
check('container request: a fresh batch of that container (items of the mirror + ContainerInfo), no ack',
      names(cr) == ['ItemInfo', 'ItemInfo', 'ItemInfo', 'ContainerInfo'] and u32(cr[-1][2], 4) == 3 and u32(cr[-1][2], 0) >= fl.SERVER_CTX_BASE, names(cr))
cr3500 = fl.reply_to_container_request(3500, mirror, alloc)
check('mirror applied the equip change: armoury 3500 is now empty', names(cr3500) == ['ContainerInfo'] and u32(cr3500[0][2], 4) == 0)
check('container request for an unknown container is ignored', fl.reply_to_container_request(31337, mirror, alloc) == [])
check('mirror keeps gil from slot (2000,0)', (mirror.apply([slot(2000, 0, 1, 900)]) or mirror.gil) == 900)

# E14 owner bug (last two rows): capacities are the client's (MEASURED 0x8270e0) and a refused move into ANY client slot is answered with
# the server truth of BOTH slots (835 src, 835 dst) and the ack, so an optimistic client move never leaves a ghost copy.
check('E14 capacities: bags 35, armoury 35, 3500/3300 50, 3400 25', [fl.capacity(c) for c in (0, 3, 3200, 3209, 3500, 3300, 3400)] == [35, 35, 35, 35, 50, 50, 25])
ghost_ok = True
for dc, cap in ((0, 35), (3205, 35), (3500, 50)):
    for ds in range(cap):
        o = op_of(0x16b, sc=0, ss=6, dc=dc, ds=ds, si=3296)
        rep = fl.reply_to_result(o, {'accepted': False, 'reason': 'x', 'truth': [{'c': 0, 's': 6, 'item': 3296, 'qty': 1, 'primary': True},
                                                                              {'c': dc, 's': ds, 'item': 0, 'qty': 0, 'primary': True}]},
                                 player_actor=PLAYER, ctx_alloc=fl.CtxAllocator())
        names = [n for n, _, _ in rep]
        if names.count('UpdateInventorySlot') != 2 or names[-1] != 'InventoryActionAck':
            ghost_ok = False; print('ghost', dc, ds, names); break
check('E14 every refused move into every slot of bag 0, armoury 3205 and 3500 resends src and dst truth then acks', ghost_ok)
passed = sum(1 for _, ok, _ in results if ok)
for name, ok, detail in results:
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '   ' + str(detail)))
print('INVENTORY FLOW CHECKS %d/%d' % (passed, len(results)))
sys.exit(0 if passed == len(results) else 1)
