"""E27 c5-sys-glamour offline replay test (no socket, no client, no server). Writes only into a temporary directory.

  python -I -B -X utf8 work/original-client-run/e27_glamour_test.py [--applied] [--rebuild]  (optional TC_EXD=<named_tables/exd>: also rebuild-compares the data)

1. Switch off / no appearance keys: e27_glamour_wire returns byte-identical 416/835/420 to inventory_flow.
2. With keys: the documented offsets carry the values (835 +0x28 glamour, +0x3b stains; 420 gear u32 stain byte, +0x3c second stain,
   weapon u64 bits 48..55), every other byte is unchanged.
3. TEST AID overlay: applied, dropped when the slot's item changes, cleared by 'glamtest <slot> 0' and by a new login snapshot.
4. The actual inventory hooks vs a scratch baseline without those hooks. --applied also checks the three bridge sites statically.
5. glamour-items.json: structure, ids are items.json equipment, constant names verbatim, probe rows; with TC_EXD a full rebuild compare.
"""
import importlib.util
from pathlib import Path
import json
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
os.environ.pop('OF_E27_GLAMOUR', None)
import inventory_packets as ip  # noqa: E402
import inventory_flow as hooked  # noqa: E402
import e27_glamour_wire as g  # noqa: E402

N = [0, 0]


def check(name, ok):
    N[0 if ok else 1] += 1
    print(('ok   ' if ok else 'FAIL ') + name)


ROWS = {int(r['id']): r for r in json.load(open(os.path.join(REPO, 'data/original-client/items/items.json'), encoding='utf-8'))['rows']}
TABLE = json.load(open(os.path.join(REPO, 'data/original-client/e27-sys-glamour/glamour-items.json'), encoding='utf-8'))


def eq(slot, item):
    r = ROWS[item]
    return {'slot': slot, 'item': item, 'main': r.get('mainModel', '0'), 'sub': r.get('subModel', '0'), 'hq': False}


# THM Lv1 start (bridge_front.py comment: Item 2055 風化咒杖, 2983/3520/3296/3750)
BASE = [eq(0, 2055), eq(3, 2983), eq(4, 3520), eq(6, 3296), eq(7, 3750)]
SLOT = {'c': 1000, 's': 3, 'item': 2983, 'qty': 1, 'hq': False, 'cond': 30000}

HOOKS = [
    ("import inventory_packets as ip  # noqa: E402  (same directory in the live tree)", 'after',
     "import e27_glamour_wire as e27g  # noqa: E402  (E27 c5-sys-glamour, inert unless OF_E27_GLAMOUR=1)"),
    ("    return int(slot['item']) + (HQ_OFFSET if hq else 0), kw", 'before',
     "    kw = e27g.slot_kwargs(slot, kw)   # E27 c5-sys-glamour (returns kw unchanged when off)"),
    ('    charamake record uses: chara_lobby gear_off = starter weapon ModelSub)."""', 'after',
     "    if e27g.on(): return e27g.spawn_models(equipped)   # E27 c5-sys-glamour"),
    ('    """ModelEquip 420, 72 B (inventory_packets.model_equip). Send with segment source = the player actor."""', 'after',
     "    if e27g.on(): return e27g.model_equip_payload(equipped, class_job, level)   # E27 c5-sys-glamour"),
]

# Reject absent, duplicated or misplaced hooks. Never insert them into the code under test.
source = (Path(HERE) / 'inventory_flow.py').read_text('utf-8').splitlines()
for anchor, where, line in HOOKS:
    if source.count(anchor) != 1 or source.count(line) != 1 or source.index(line) - source.index(anchor) != (1 if where == 'after' else -1):
        raise SystemExit('FAIL missing, duplicate or misplaced inventory hook: ' + line)
    source.remove(line)
with tempfile.TemporaryDirectory(prefix='e27glam-') as temp:
    path = Path(temp) / 'inventory_flow_baseline.py'
    path.write_text('\n'.join(source) + '\n', 'utf-8')
    spec = importlib.util.spec_from_file_location('inventory_flow_baseline', path)
    flow = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(flow)
check('inventory: actual module loaded with all four hooks', hooked.e27g is g)
if '--applied' in sys.argv:
    bridge = (Path(HERE) / 'bridge_front.py').read_text('utf-8')
    compile(bridge, 'bridge_front.py', 'exec')  # syntax only, no import or service startup
    for needle in ('import e27_glamour_wire as e27g', 'if e27g.on(): e27g.remember(inv)',
                   "== 'glamtest' and e27g.on(): self._inv_send(e27g.testaid_packets("):
        check('bridge static hook: ' + needle, bridge.count(needle) == 1)
reg = json.loads((Path(REPO) / 'data/original-client/e27-sys-glamour/register.json').read_text('utf-8'))
check('content remains closed', reg.get('readers') == [] and reg.get('contentClosed') is True)
check('switch defaults off', reg['switch']['name'] == g.SWITCH == 'OF_E27_GLAMOUR' and reg['switch']['default'] == '0' and not g.on())
for disabled in ('true', '2', ' 1'):
    os.environ[g.SWITCH] = disabled
    check('strict switch off ' + disabled, not g.on())

# ---- 0. constants shared with inventory_flow
check('GEAR_ORDER equals inventory_flow', g.GEAR_ORDER == flow.GEAR_ORDER)
check('HQ_OFFSET equals inventory_flow', g.HQ_OFFSET == flow.HQ_OFFSET)

# ---- 1. off / no keys = identical
for label, env in (('off', '0'), ('on, no keys', '1')):
    os.environ['OF_E27_GLAMOUR'] = env
    wid, kw = flow._wire(SLOT)
    check('%s: 835 identical' % label, ip.update_inventory_slot(0, 1000, 3, wid, 1, **g.slot_kwargs(SLOT, kw)) ==
          ip.update_inventory_slot(0, 1000, 3, wid, 1, **kw))
    check('%s: spawn_models identical' % label, g.spawn_models(BASE) == flow.spawn_models(BASE))
    check('%s: 420 identical' % label, g.model_equip_payload(BASE, 7, 1) == flow.model_equip_payload(BASE, 7, 1))
os.environ['OF_E27_GLAMOUR'] = '0'
check('off: keys present are ignored', g.slot_kwargs(dict(SLOT, glamour=2984, stains=[5, 6]), {}) == {})

# ---- 2. keys -> documented offsets
os.environ['OF_E27_GLAMOUR'] = '1'
GL = 3028 if 3028 in ROWS and 3 in (ROWS[3028].get('slots') or []) else next(i for i, r in sorted(ROWS.items()) if r.get('slots') == [3] and i != 2983)
plain = ip.update_inventory_slot(0, 1000, 3, 2983, 1, condition=30000)
wid, kw = flow._wire(SLOT)
b = ip.update_inventory_slot(0, 1000, 3, wid, 1, **g.slot_kwargs(dict(SLOT, glamour=GL, stains=[5, 101]), kw))
check('835 +0x28 = glamour item id', struct.unpack_from('<I', b, 0x28)[0] == GL)
check('835 +0x3b..0x3c = stains', tuple(b[0x3b:0x3d]) == (5, 101))
check('835 other bytes unchanged', b[:0x28] == plain[:0x28] and b[0x2c:0x3b] == plain[0x2c:0x3b] and b[0x3d:] == plain[0x3d:])

look = [dict(e) for e in BASE]
look[1].update(glamour=GL, glamourMain=ROWS[GL]['mainModel'], stains=[5, 101])
look[0].update(glamour=2055, stains=[9])
p0, p1 = flow.model_equip_payload(BASE, 7, 1), g.model_equip_payload(look, 7, 1)
raw = int(ROWS[GL]['mainModel'])
body = struct.unpack_from('<I', p1, 0x14 + 4 * g.GEAR_ORDER.index(3))[0]
check('420 body u32 = glamour model id/variant', body & 0xFFFF == raw & 0xFFFF and (body >> 16) & 0xFF == (raw >> 16) & 0xFF)
check('420 body u32 stain byte = stain 1', body >> 24 == 5)
check('420 +0x3c second stain of body', p1[0x3c + g.GEAR_ORDER.index(3)] == 101)
check('420 main weapon u64 bits 48..55 = stain 1', (struct.unpack_from('<Q', p1, 0)[0] >> 48) & 0xFF == 9)
check('420 main weapon low 48 bits unchanged', struct.unpack_from('<Q', p1, 0)[0] & ((1 << 48) - 1) == struct.unpack_from('<Q', p0, 0)[0] & ((1 << 48) - 1))
check('420 empty sub weapon stays 0 (no stain on a missing model)', struct.unpack_from('<Q', p0, 8)[0] != 0 or struct.unpack_from('<Q', p1, 8)[0] == 0)
same = [i for i in range(len(p0)) if p0[i] == p1[i]]
changed = set(range(len(p0))) - set(same)
allowed = set(range(0x14 + 4 * g.GEAR_ORDER.index(3), 0x18 + 4 * g.GEAR_ORDER.index(3))) | {0x3c + g.GEAR_ORDER.index(3), 6}
check('420 only the documented bytes changed', changed <= allowed)
check('420 length unchanged (72)', len(p1) == len(p0) == 72)

# ---- 3. TEST AID overlay
logs = []
g.remember({'level': 1, 'job': 'THM', 'equipped': BASE})
mirror = {(1000, 3): dict(SLOT), (1000, 0): {'c': 1000, 's': 0, 'item': 2055, 'qty': 1}, (1000, 4): {'c': 1000, 's': 4, 'item': 3520, 'qty': 1}}
seq = g.testaid_packets('glamtest 3 %d 5 101' % GL, mirror, 7, logs.append, ROWS, TABLE)
check('testaid: 835 then 420', [n for n, _, _ in seq] == ['UpdateInventorySlot', 'ModelEquip'])
check('testaid: 835 carries glamour and stains', struct.unpack_from('<I', seq[0][2], 0x28)[0] == GL and tuple(seq[0][2][0x3b:0x3d]) == (5, 101))
check('testaid: overlay also reaches inventory_flow-style login slot', g.slot_kwargs(dict(SLOT), {}).get('glamour') == GL)
check('testaid: overlay dropped when the slot item changes', g.slot_kwargs(dict(SLOT, item=2984), {}) == {})
check('testaid: wrong slot refused', g.testaid_packets('glamtest 4 %d' % GL, mirror, 7, logs.append, ROWS, TABLE) == [])
check('testaid: empty slot refused', g.testaid_packets('glamtest 6 %d' % GL, mirror, 7, logs.append, ROWS, TABLE) == [])
check('testaid: bad input refused', g.testaid_packets('glamtest x', mirror, 7, logs.append, ROWS, TABLE) == [])
clear = g.testaid_packets('glamtest 3 0', mirror, 7, logs.append, ROWS, TABLE)
check('testaid: glamtest <slot> 0 clears (835 +0x28 = 0)', struct.unpack_from('<I', clear[0][2], 0x28)[0] == 0 and g.slot_kwargs(dict(SLOT), {}) == {})
g.testaid_packets('glamtest 3 %d' % GL, mirror, 7, logs.append, ROWS, TABLE)
g.remember({'level': 1, 'equipped': BASE})
check('testaid: a new login snapshot clears the overlay', g.slot_kwargs(dict(SLOT), {}) == {})

# ---- 4. Exercise the real inventory path against a baseline with the four hooks removed.
for env in ('0', '1'):
    os.environ['OF_E27_GLAMOUR'] = env
    g.remember({'level': 1, 'equipped': BASE})
    check('hooked (%s), no keys: 420 identical' % env, hooked.model_equip_payload(BASE, 7, 1) == flow.model_equip_payload(BASE, 7, 1))
    check('hooked (%s), no keys: _wire identical' % env, hooked._wire(SLOT) == flow._wire(SLOT))
    snap = {'slots': [SLOT], 'gil': 0}
    check('hooked (%s): login batches identical' % env, hooked.login_batches(snap) == flow.login_batches(snap))
os.environ['OF_E27_GLAMOUR'] = '0'
check('hooked off: keys ignored', hooked.model_equip_payload(look, 7, 1) == flow.model_equip_payload(BASE, 7, 1))
os.environ['OF_E27_GLAMOUR'] = '1'
check('hooked on: keys reach 420', hooked.model_equip_payload(look, 7, 1) == p1)
check('hooked on: keys reach 835 kwargs', hooked._wire(dict(SLOT, glamour=GL, stains=[5, 101]))[1].get('glamour') == GL)
check('hooked on: appearance reaches spawn models', hooked.spawn_models(look) == g.spawn_models(look))
os.environ.pop('OF_E27_GLAMOUR', None)

# ---- 5. data
equip = {i for i, r in ROWS.items() if r.get('slots')}
lists = TABLE['dyeCount1'], TABLE['dyeCount2'], TABLE['notGlamorous']
check('data: ids are items.json equipment', all(set(x) <= equip for x in lists) and set(map(int, TABLE['itemGlamourOther'])) <= equip)
check('data: dye lists disjoint and sorted', not set(lists[0]) & set(lists[1]) and all(list(x) == sorted(x) for x in lists))
check('data: equipmentRows = items.json equipment', TABLE['equipmentRows'] == len(equip))
check('data: constant names verbatim (items.json)', all(ROWS[int(k)]['name'] == v for k, v in TABLE['constants']['names'].items()))
check('data: probe rows 2983 dye 2, 3520 dye 1 (sheet read 2026-12-12)', 2983 in lists[1] and 3520 in lists[0])
check('data: prism constant = 幻象棱晶', TABLE['constants']['names'][str(TABLE['constants']['prism'])] == '幻象棱晶')
if os.environ.get('TC_EXD'):
    r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', os.path.join(HERE, 'e27_glamour_build.py'), '--check'],
                       env=dict(os.environ, REPO_ROOT=REPO, GLAMOUR_OUT=os.path.join(REPO, 'data/original-client/e27-sys-glamour/glamour-items.json')), capture_output=True, encoding='utf-8')
    check('data: rebuild from TC_EXD identical', r.returncode == 0)
else:
    print('OPEN data rebuild (TC_EXD not set)')
    if '--rebuild' in sys.argv:
        check('requested rebuild requires TC_EXD', False)

print('e27_glamour_test: %d ok, %d failed' % tuple(N))
sys.exit(1 if N[1] else 0)
