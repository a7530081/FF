"""Self-test for inventory_packets.py (engineering check only: proves layouts match what the doc says the TC
handlers read, and that Kawari's sample bytes decode with TC offsets; it does not prove the client accepts anything).

Run: ..\\original-client-study\\venv\\Scripts\\python.exe -B test_inventory_packets.py
Optional exe cross-checks run when capstone/pefile and the exe copy are present (read-only).
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import inventory_packets as ip  # noqa: E402

KAWARI = os.path.join(HERE, '..', 'world-evidence-pack', 'v2', 'research_completion', 'combat_stats', 'repositories',
                      'redstrate__Kawari', 'source', 'resources', 'data', 'tests', 'zone')
results = []


def check(name, cond, detail=''):
    results.append((name, bool(cond), detail))


# ---- sizes
check('ItemInfo 64', len(ip.item_info(1, 0, 0, 4426)) == 64)
check('UpdateInventorySlot 64', len(ip.update_inventory_slot(1, 2000, 0, 1, 500)) == 64)
check('ContainerInfo 16', len(ip.container_info(1, 0, 1000)) == 16)
check('CurrencyCrystalInfo 24', len(ip.currency_info(1, 2000, 0, 500, 1)) == 24)
check('InventoryTransaction 48', len(ip.inventory_transaction(1, ip.KIND['Discard'], src_container=0)) == 48)
check('InventoryTransactionFinish 16', len(ip.inventory_transaction_finish(1, 1)) == 16)
check('InventoryActionAck 16', len(ip.inventory_action_ack(0x10000000)) == 16)
check('ModelEquip 72', len(ip.model_equip(0, 0, 7, 1, [0] * 10)) == 72)
for cap, op in ip.LOG_FAMILY:
    o, p = ip.system_log_message(750, [0] * cap)
    check('SystemLogMessage %d params -> op %d %d B' % (cap, op, ip.WIRE_SIZE[op]), o == op and len(p) == ip.WIRE_SIZE[op])
for op, ext in ip.READ_EXTENT.items():
    check('wire size >= read extent op %d' % op, ip.WIRE_SIZE[op] >= ext)

# ---- field offsets as read by the client handlers (MEASURED in the doc)
b = ip.item_info(7, 1000, 11, 4426, 3, crafter=0x1122334455667788, flags=1, condition=30000, spiritbond=55,
                 glamour=999, materia=(1, 2, 3, 4, 5), materia_grades=(6, 7, 8, 9, 10), stains=(11, 12))
check('ItemInfo ctx@0', struct.unpack_from('<I', b, 0)[0] == 7)
check('ItemInfo container@8 slot@a', struct.unpack_from('<HH', b, 8) == (1000, 11))
check('ItemInfo qty@c item@10', struct.unpack_from('<II', b, 0xc) == (3, 4426))
check('ItemInfo crafter@18 flags@20', struct.unpack_from('<QB', b, 0x18) == (0x1122334455667788, 1))
check('ItemInfo condition@22 spiritbond@24', struct.unpack_from('<HH', b, 0x22) == (30000, 55))
check('ItemInfo glamour@28', struct.unpack_from('<I', b, 0x28)[0] == 999)
check('ItemInfo materia@2c', struct.unpack_from('<5H', b, 0x2c) == (1, 2, 3, 4, 5))
check('ItemInfo grades@36 stains@3b', tuple(b[0x36:0x3b]) == (6, 7, 8, 9, 10) and tuple(b[0x3b:0x3d]) == (11, 12))
c = ip.currency_info(9, 2000, 0, 1234, 1)
check('Currency container@4 slot@6 qty@8 item@10', struct.unpack_from('<HHI', c, 4) == (2000, 0, 1234)
      and struct.unpack_from('<I', c, 0x10)[0] == 1)
f = ip.inventory_transaction_finish(5, 1)
check('Finish ctx@0 count@d = 2', struct.unpack_from('<I', f, 0)[0] == 5 and f[0xd] == 2)
check('Finish Kawari compat (u32 0x90 @8, u32 0x200 @c)', struct.unpack_from('<II', f, 8) == (0x90, 0x200))
a = ip.inventory_action_ack(0x10000005)
check('Ack ctx@0 type@4=7', struct.unpack_from('<I', a, 0)[0] == 0x10000005 and a[4] == 7)
t = ip.inventory_transaction(3, ip.KIND['Create'], dst_container=1, dst_slot=4, dst_qty=2, dst_item=5057)
check('Txn Create dst container u32@20 slot@24 qty@28 item@2c',
      struct.unpack_from('<IHHII', t, 0x20) == (1, 4, 0, 2, 5057))
t = ip.inventory_transaction(3, ip.KIND['Discard'], src_container=2, src_slot=7, src_qty=1, src_item=4551)
check('Txn Discard kind@4 src container@c slot@10 qty@14 item@18',
      struct.unpack_from('<II', t, 0)[1] == 0x16a and struct.unpack_from('<IHHII', t, 0xc) == (2, 7, 0, 1, 4551))
m = ip.model_equip(ip.weapon_model(201, 43, 1), 0, 1, 1, [ip.gear_model(84, 2)] * 3 + [0] * 7)
check('ModelEquip main@0 classjob@11 level@12 gear@14',
      struct.unpack_from('<Q', m, 0)[0] == 0x00000001002B00C9 and m[0x11] == 1 and m[0x12] == 1
      and struct.unpack_from('<I', m, 0x14)[0] == 0x00020054)
o, p = ip.system_log_message(751, [4551, 3])
check('Log 488 handler@0 row@4 count@8 params@c', o == 488 and struct.unpack_from('<IIB', p, 0) == (0, 751, 2)
      and struct.unpack_from('<II', p, 0xc) == (4551, 3))

# ---- slots / containers
check('armoury mapping', [ip.armoury_for_equip_slot(s) for s in range(15)] ==
      [3500, 3200, 3201, 3202, 3203, 3204, 3205, 3206, 3207, 3208, 3209, 3300, 3300, 3400, 9999])
check('EquipSlotCategory row 13 (two-hand: Column0=1, Column1=-1) -> slot 0',
      ip.equip_slot_from_category_row([1, -1] + [0] * 12) == 0)
check('EquipSlotCategory row 12 (rings) -> slot 11', ip.equip_slot_from_category_row([0] * 11 + [1, 1, 0]) == 11)
check('74 known containers, armoury and bags inside', len(ip.KNOWN_CONTAINERS) == 74
      and all(x in ip.KNOWN_CONTAINERS for x in ip.ARMOURY + ip.BAGS + (1000, 2000, 2001, 2004)))
check('context id sequence', ip.next_context_id(0x10000000) == 0x10000002 and ip.next_context_id(0x10000005) == 0x10000007 and ip.next_context_id(0x0FFFFFFE) == 0x10000000)

# ---- composite
batch = ip.container_batch(11, 1000, [{'slot': 0, 'item_id': 2055}, {'slot': 3, 'item_id': 4426}])
check('batch = 2 ItemInfo + ContainerInfo(num=2)', [n for n, _, _ in batch] == ['ItemInfo', 'ItemInfo', 'ContainerInfo']
      and struct.unpack_from('<III', batch[-1][2], 0) == (11, 2, 1000))
gil = ip.container_batch(12, 2000, [{'slot': 0, 'item_id': 1, 'quantity': 100}])
check('gil batch uses 298', gil[0][1] == 298 and gil[-1][1] == 103)
try:
    ip.container_batch(1, 5000, [])
    check('unknown container rejected', False)
except ValueError:
    check('unknown container rejected', True)

# ---- Kawari samples (REFERENCE, global 7.5x: kind base 508) decoded with TC offsets
if not os.path.isdir(KAWARI):
    print('SKIP Kawari sample checks: %s missing' % KAWARI)
else:
  mod = open(os.path.join(KAWARI, 'client', 'inventory_modify.bin'), 'rb').read()
  d = ip.decode_item_operation(mod)
  check('Kawari inventory_modify.bin: ctx 0x10000000, src 1000/3 qty 1, dst 3202/0',
        d['ctx'] == 0x10000000 and d['src_container'] == 1000 and d['src_slot'] == 3 and d['src_qty'] == 1
        and d['dst_container'] == 3202 and d['dst_slot'] == 0)
  check('Kawari kind 515 = global Move (508+7); TC Move = 0x164+7',
        d['kind'] == 508 + 7 and ip.KIND['Move'] == ip.KIND_BASE + 7)
  kii = open(os.path.join(KAWARI, 'server', 'item_info.bin'), 'rb').read()
  check('Kawari item_info.bin reads with TC offsets (1000/11, item 4426, condition 30000)',
        struct.unpack_from('<HHII', kii, 8) == (1000, 11, 1, 4426) and struct.unpack_from('<H', kii, 0x22)[0] == 30000)
  check('our ItemInfo equals Kawari sample bytes', ip.item_info(4, 1000, 11, 4426, 1) == kii)
  keq = open(os.path.join(KAWARI, 'server', 'equip.bin'), 'rb').read()
  check('Kawari equip.bin: main 201/43/1, classjob 1, level 1',
        struct.unpack_from('<Q', keq, 0)[0] == ip.weapon_model(201, 43, 1) and keq[0x11] == 1 and keq[0x12] == 1)

# ---- reply sequences
eq = {'ctx': 0x10000003, 'kind': ip.KIND['Exchange'], 'src_container': 3202, 'dst_container': 1000,
      'src_actor': 0, 'src_slot': 0, 'src_qty': 1, 'src_item': 0}
r = ip.reply_to_item_operation(eq, model_equip_payload=m, item_level=5)
check('equip reply = Ack, ModelEquip, ACS 521', [x[1] for x in r] == [836, 420, 522]
      and struct.unpack_from('<I', r[0][2], 0)[0] == 0x10000003)
dc = {'ctx': 0x10000004, 'kind': ip.KIND['Discard'], 'src_container': 0, 'dst_container': 0, 'src_actor': 0,
      'src_slot': 5, 'src_qty': 2, 'src_item': 4551}
r = ip.reply_to_item_operation(dc, server_ctx=0x20000001)
check('discard reply (Kawari order) = Ack(client ctx), 596 Discard(server ctx), 464(server ctx, count 2)',
      [x[1] for x in r] == [836, 596, 464] and struct.unpack_from('<I', r[0][2], 0)[0] == 0x10000004
      and struct.unpack_from('<I', r[1][2], 0)[0] == 0x20000001 and struct.unpack_from('<I', r[2][2], 0)[0] == 0x20000001
      and r[2][2][0xd] == 2)
check('discard 596 dst container/slot = 0xFFFF', struct.unpack_from('<IH', r[1][2], 0x20) == (0xFFFF, 0xFFFF))
check('ack type 7 result byte @5 = 0', r[0][2][4] == 7 and r[0][2][5] == 0)
try:
    ip.reply_to_item_operation(dc)
    check('discard without server_ctx rejected', False)
except ValueError:
    check('discard without server_ctx rejected', True)
try:
    ip.inventory_transaction(1, ip.KIND['Discard'], src_container=5000)
    check('596 Discard with unknown src container rejected', False)
except ValueError:
    check('596 Discard with unknown src container rejected', True)
mv = {'ctx': 0x10000006, 'kind': ip.KIND['Move'], 'src_container': 0, 'dst_container': 1, 'src_actor': 0,
      'src_slot': 2, 'src_qty': 1, 'src_item': 4551}
rf = ip.refuse_item_operation(mv, {'container': 0, 'slot': 2, 'item_id': 4551, 'quantity': 1},
                              {'container': 1, 'slot': 0, 'item_id': 0, 'quantity': 0})
check('refusal = 835 src truth, 835 dst truth, 836 {ctx, 7, 0}',
      [x[1] for x in rf] == [835, 835, 836] and struct.unpack_from('<HHII', rf[0][2], 8) == (0, 2, 1, 4551)
      and struct.unpack_from('<HHII', rf[1][2], 8) == (1, 0, 0, 0)
      and struct.unpack_from('<IBB', rf[2][2], 0) == (0x10000006, 7, 0))
rd = ip.refuse_item_operation(dc, None)
check('discard refusal = 836 {ctx, 7, result 8} only (no 720 log line)',
      [x[1] for x in rd] == [836] and struct.unpack_from('<IBB', rd[0][2], 0) == (0x10000004, 7, 8))
check('ContainerRequest gets no ack', ip.reply_to_item_operation({'kind': 0x167, 'ctx': 1, 'src_container': 3500,
                                                                   'dst_container': 3500}) == [])
lp = ip.loot_packets(0, 0, 4, 4551, 3, 3)
check('loot = 835 + 488(751, [item, 3])', [x[1] for x in lp] == [835, 488]
      and struct.unpack_from('<IIBxxxII', lp[1][2], 0) == (0, 751, 2, 4551, 3))

# ---- optional exe cross-check (read-only)
EXE = os.path.join(HERE, 'game', 'ffxiv_dx11.exe')
try:
    import pefile  # noqa: F401
    import capstone  # noqa: F401
    have = os.path.exists(EXE)
except ImportError:
    have = False
if have:
    sys.path.insert(0, os.path.join(HERE, '..', 'original-client-study'))
    import e2_pe as pe
    # client 355 kind immediates
    for fn, kind in ((0xa6f460, 0x16b), (0xa6f540, 0x16c), (0xa6f700, 0x16d), (0xa6f620, 0x16f), (0xa6fc30, 0x16a),
                     (0xa6fd10, 0x167)):
        txt = pe.fmt(pe.dis(fn, 0x200))
        check('exe builder %#x writes kind %#x' % (fn, kind), ('%#x' % kind) in txt and 'mov dword ptr [rsp + 0x20], 0x163' in txt)
    txt = pe.fmt(pe.dis(0xa89c1b, 0x20))
    check('exe Finish count read = byte [rdi + 0x1d] (payload +0xd)', 'movzx edx, byte ptr [rdi + 0x1d]' in txt)
    txt = pe.fmt(pe.dis(0x82fe10, 0x60))
    check('exe 836 switches on byte [r8 + 4]', 'movzx edx, byte ptr [r8 + 4]' in txt)
    tab = 0x82a2e9 + 0x1829b37
    check('exe container table == KNOWN_CONTAINERS', tuple(pe.u32(tab + 4 * i) for i in range(0x4a)) == ip.KNOWN_CONTAINERS)
    txt = pe.fmt(pe.dis(0x17c0d2c, 0x10))
    check('exe obfuscation gate precedes 420 branch', 'jb 0x1417c1be9' in txt)
    txt = pe.fmt(pe.dis(0x8083d0, 0x90))
    check('exe recorder sizes 488=0x18 598=0x20 466=0x30', all(s in txt for s in ('0x18', '0x20', '0x30', '0x50', '0x90')))
else:
    results.append(('exe cross-check skipped (pefile/capstone or exe missing)', True, ''))

ok = sum(1 for _, g, _ in results if g)
for n, g, dtl in results:
    print(('PASS ' if g else 'FAIL ') + n + (' ' + dtl if dtl else ''))
print('%d/%d' % (ok, len(results)))
sys.exit(0 if ok == len(results) else 1)
