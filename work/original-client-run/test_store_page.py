"""Checks for the 商城 page (store_page.py, store_page_cave.py, tools/store/build_store_pages.py). Static only: no client, no sockets.
Run: work/original-client-study/venv/Scripts/python.exe -I -B test_store_page.py [--pages DIR]
Reads the TC sheet export and the exe copy read-only. Pages default: work/lane-store-impl/page/out (lane) or ./store-pages (final place)."""
import json
import os
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
for up in (HERE, HERE / '..' / '..' / '..' / '..' / 'original-client-run'):   # final place / lane drop
    if (up / 'travel_packets.py').exists():
        sys.path.append(str(up.resolve())); break
DROP = HERE.parents[1]                                   # .../drop (lane) or the repo root (final)
sys.path.insert(0, str(DROP / 'tools' / 'store'))
REPO = Path('D:/Download/remake')
sys.path.insert(0, str(REPO / 'work' / 'original-client-study'))

import store_page as sp          # noqa: E402
import store_page_cave as cave   # noqa: E402
import store_flow as stf         # noqa: E402
import event_packets as ep       # noqa: E402
import exdio                     # noqa: E402
import build_store_pages as bsp  # noqa: E402

FAILS = []


def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else ' ' + str(info)))
    if not cond:
        FAILS.append(name)


args = sys.argv[1:]
PAGES = Path(args[args.index('--pages') + 1]) if '--pages' in args else next(
    (p for p in (HERE / 'store-pages', REPO / 'work/lane-store-impl/page/out') if p.is_dir()), HERE / 'store-pages')
MAP = DROP / 'data' / 'original-client' / 'store' / 'store-page-map.json'
CAT = DROP / 'data' / 'original-client' / 'store' / 'catalogue.json'
pm = sp.load_map(MAP)
cat = json.loads(CAT.read_text(encoding='utf-8'))

# ---------------------------------------------------------------- 1. page writer reproduces the TC pages byte for byte
for s in bsp.LANG_PAGES:
    p = bsp.Page(s)
    check('rebuild unchanged %s is byte-identical' % s, p.build() == p.raw)

# ---------------------------------------------------------------- 2. generated pages, re-parsed with the client's header math (0x1f56190)
gen = {}
for meta in pm['pages']:
    f = PAGES / meta['source']
    b = f.read_bytes() if f.is_file() else b''
    gen[meta['sheet']] = (meta, b)
    check('page %s present and hash matches the map' % meta['source'], b and sp._sha(b) == meta['outSha256'])
    if not b:
        continue
    src = (exdio.EXD / meta['source']).read_bytes()
    check('page %s source hash matches the map' % meta['source'], sp._sha(src) == meta['sourceSha256'])
    check('fingerprint %s = first 0x28 bytes of the TC page' % meta['sheet'], src[:0x28].hex() == meta['fingerprintHex'])
    a = {r[0]: r for r in exdio.parse_exd(src)}
    g = {r[0]: r for r in exdio.parse_exd(b)}
    same = all(a[k][3:] == g[k][3:] for k in a if k not in meta['changedRows'])
    check('%s: every untouched row byte-identical' % meta['sheet'], same)
    check('%s: only the listed rows differ/added' % meta['sheet'], set(k for k in g if k not in a or a[k][3:] != g[k][3:]) == set(meta['changedRows']))
    exh = exdio.Exh(meta['sheet'])
    lo, n = exh.pages[0]
    check('%s: all row ids inside the EXH page %d+%d' % (meta['sheet'], lo, n), all(lo <= k < lo + n for k in g))
    check('%s: offset table sorted, record padding follows the TC page' % meta['sheet'],
          list(g) == sorted(g) and all(len(r[4]) % 4 == (2 if exh.variant == 1 else 0) for r in g.values())
          and all(len(r[4]) % 4 == (2 if exh.variant == 1 else 0) for r in a.values()))
    check('%s: header kept except sizes' % meta['sheet'], b[:8] == src[:8] and b[0x10:0x20] == src[0x10:0x20])

ss_exh = exdio.Exh('SpecialShop')
ssg = {r[0]: r for r in exdio.parse_exd(gen['SpecialShop'][1])} if gen['SpecialShop'][1] else {}
bad = []
for e in pm['entries']:
    r = ssg.get(e['specialShop'])
    if r is None:
        bad.append(('missing', e)); continue
    body = r[4]
    got = (exdio.read_col(ss_exh, body, 1 + e['index']), exdio.read_col(ss_exh, body, 61 + e['index']),
           exdio.read_col(ss_exh, body, 481 + e['index']), exdio.read_col(ss_exh, body, 541 + e['index']))
    if got != (e['item'], 1, 36656, e['price']):
        bad.append((got, e))
check('every map entry decodes from its SpecialShop row (item, 1, 36656, price)', not bad, bad[:3])
ins_exh = exdio.Exh('InclusionShop')
ins = {r[0]: r for r in exdio.parse_exd(gen['InclusionShop'][1])}
row = ins[sp.SHOP_ROW][4]
cats = [exdio.read_col(ins_exh, row, 3 + k) for k in range(30)]
check('InclusionShop 3801100 name 「商城」 and tabs = map tabs', exdio.read_col(ins_exh, row, 2) == '商城'
      and [c for c in cats if c] == [t['category'] for t in pm['tabs']], (cats, exdio.read_col(ins_exh, row, 2)))
check('InclusionShop 3801100 was empty in TC (no name, no category)', all(
    exdio.read_col(ins_exh, {r[0]: r for r in exdio.parse_exd((exdio.EXD / 'InclusionShop_3801088_tc.exd').read_bytes())}[sp.SHOP_ROW][4], c) in (0, '')
    for c in range(33)))
ser = {r[0]: r for r in exdio.parse_exd(gen['InclusionShopSeries'][1])}
okser = all([struct.unpack_from('>HI', ser[t['category']][4], 6 * i)[1] for i in range(ser[t['category']][3])] == t['specialShops'] for t in pm['tabs'])
check('InclusionShopSeries subrows list each tab\'s SpecialShop rows', okser)
check('SpecialShop rows used were free in TC', all(sid not in {r[0] for r in exdio.parse_exd((exdio.EXD / 'SpecialShop_1769472_tc.exd').read_bytes())}
                                                    for t in pm['tabs'] for sid in t['specialShops']))

# ---------------------------------------------------------------- 3. catalogue coverage
sell = {i['item']: i for i in cat['items'] if str(i.get('verdict', '')).startswith('sell') and i.get('onSale') is not False}
got = {}
for e in pm['entries']:
    got.setdefault(e['item'], []).append(e)
check('every on-sale catalogue item appears exactly once (%d)' % len(sell), set(got) == set(sell) and all(len(v) == 1 for v in got.values()),
      (len(got), len(sell)))
check('prices and TC names equal the catalogue', all(got[k][0]['price'] == sell[k]['price'] and got[k][0]['name'] == sell[k]['name'] for k in sell if k in got))
check('held categories (hairstyle, orchestrion) not offered', not any(e['category'] in ('hairstyle', 'orchestrion') for e in pm['entries']))
check('at most 60 entries per SpecialShop row', all(e['index'] < 60 for e in pm['entries']))

# ---------------------------------------------------------------- 4. fingerprints are unique among every exported page
fps = {bytes.fromhex(m['fingerprintHex']): m['source'] for m in pm['pages']}
clash = []
for f in exdio.EXD.glob('*.exd'):
    with open(f, 'rb') as h:
        head = h.read(0x28)
    if head in fps and f.name.split('_')[0] != fps[head].split('_')[0]:
        clash.append((f.name, fps[head]))
check('fingerprints match no page of another sheet', not clash, clash[:5])

# ---------------------------------------------------------------- 5. cave (capstone) and hook site (exe copy)
try:
    from e2_pe import data, rva2off, dis   # exe copy, read-only
    o = rva2off(cave.HOOK_RVA)
    check('hook site 0x1f561bf holds mov rbx,rax; mov [rsp+0x48],rax', data[o:o + 8].hex() == cave.HOOK_ORIG)
    o2 = rva2off(0x1f561b3)
    check('preceding call [rax+0x20] (page bytes) at 0x1f561bc', data[o2:o2 + 12].hex() == '488b024c8be9488bcaff5020')
    check('cave range lies past .text raw data (zero-filled page tail)', rva2off(cave.CAVE_RVA) is None)
except Exception as ex:  # noqa: BLE001
    check('exe copy readable', False, ex)
import capstone  # noqa: E402
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
TVA = 0x7ff612340000
cb = cave.cave_bytes(TVA)
ins = list(md.disasm(cb, 0x140000000 + cave.CAVE_RVA))
check('cave decodes completely (%d bytes)' % len(cb), sum(i.size for i in ins) == len(cb))
last = ins[-1]
check('cave ends with jmp 0x1f561c7', last.mnemonic == 'jmp' and int(last.op_str, 16) == 0x140000000 + cave.RESUME_RVA)
check('cave loads the table address', ins[0].mnemonic == 'movabs' and int(ins[0].op_str.split(',')[1], 16) == TVA)
cmp = [i for i in ins if i.mnemonic == 'cmp']
check('cave compares 5 qwords', len(cmp) == 5 and all('r10' in i.op_str for i in cmp))
done = [i for i in ins if i.mnemonic == 'mov' and i.op_str == 'rbx, rax'][0].address
jt = [int(i.op_str, 16) for i in ins if i.mnemonic in ('je', 'jmp') and i is not last]
check('je/jmp exits land on the replayed original instructions', done in jt)
hk = list(md.disasm(cave.hook_bytes(), 0x140000000 + cave.HOOK_RVA))
check('hook = jmp cave + 3 nop', hk[0].mnemonic == 'jmp' and int(hk[0].op_str, 16) == 0x140000000 + cave.CAVE_RVA and len(cave.hook_bytes()) == 8)
RESERVED = [(0x1fcdbb0, 0x1fcdc0e), (0x1fcdc20, 0x1fcdc76), (0x1fcdc80, 0x1fcdd1b), (0x1fcdd40, 0x1fcde12)]
check('cave does not overlap E4/E5/E10/store caves', all(cave.CAVE_RVA >= hi or cave.CAVE_RVA + len(cb) <= lo for lo, hi in RESERVED))
check('cave fits below the .text page end', cave.CAVE_RVA + len(cb) <= 0x1fce000)

# python model of the cave's table walk on the block layout
pages = sp.launcher_pages(MAP, PAGES)
check('launcher_pages verified all %d pages' % len(pm['pages']), len(pages) == len(pm['pages']))
BA = 0x20000000000
blk = cave.block_bytes(BA, pages)
n = struct.unpack_from('<Q', blk, 0)[0]
okb = n == len(pages)
for k, (fp, pg) in enumerate(pages):
    e = 8 + 0x30 * k
    va = struct.unpack_from('<Q', blk, e + 0x28)[0]
    okb &= blk[e:e + 0x28] == fp and blk[va - BA: va - BA + len(pg)] == pg and va % 16 == 0
check('block: table entries point at the right 16-aligned pages', okb)
for k, (o, a_, b_) in enumerate(cave.patches(TVA)):
    check('patch %d orig/new same length' % k, len(a_) == len(b_))

# tamper: the launcher must refuse
import tempfile, shutil  # noqa: E401,E402
with tempfile.TemporaryDirectory() as td:
    for m in pm['pages']:
        shutil.copy(PAGES / m['source'], Path(td) / m['source'])
    f = Path(td) / pm['pages'][0]['source']
    b = bytearray(f.read_bytes()); b[-1] ^= 1; f.write_bytes(bytes(b))
    check('changed page -> no substitution', sp.launcher_pages(MAP, td) == [])

# ---------------------------------------------------------------- 6. front flow
check('switches default OFF', not sp.enabled('OF_STORE_PAGE', {}) and not sp.enabled('OF_STORE_PAGE_MENU', {}))
check('handler id = InclusionShop type 0x3A, row 3801100', sp.SHOP_HANDLER >> 16 == 0x3A and sp.SHOP_HANDLER == 3801100)
PLAYER = ep.game_object_id(0x10000001)
fl = sp.StorePageFlow(PLAYER, pm, mail_fallback=True)
st = fl.start()
d0 = ep.decode_event_start(st[0].payload); d1 = ep.decode_event_play(st[1].payload)
check('open = EventStart(player, 0x3A000C, Talk) + EventPlay scene 1 HIDE_HOTBAR',
      d0['target'] == PLAYER and d0['handler'] == sp.SHOP_HANDLER and d0['type'] == 1
      and d1['scene'] == 1 and d1['flags'] == ep.SCENE_FLAGS['HIDE_HOTBAR'], (d0, d1))
e = pm['entries'][5]
msg, steps = fl.on_yield(1, 0, [0, 0, e['specialShop'], 0, e['index']], ctx=77)
check('yield -> store-op buy of the mapped item via page', msg == dict(type='store-op', ctx=77, op='buy', entry=e['item'], piece=0, via='page', mail=False) and steps == [], msg)
retry, steps = fl.on_result(dict(type='store-result', ctx=77, op='buy', accepted=False, reason='bag-full', log=1780), lambda: 78)
check('bag full + mail fallback -> same buy with mail=true and a FRESH ctx', retry and retry['mail'] is True and retry['entry'] == e['item']
      and retry['ctx'] == 78 and steps == [])
check('result for the old ctx after the retry ignored', fl.on_result(dict(ctx=77, accepted=True)) == (None, []))
retry, steps = fl.on_result(dict(type='store-result', ctx=78, op='buy', accepted=True, reason=None, changed=[], bought=[dict(item=e['item'], price=e['price'])]))
names = [s.name for s in steps]
check('accepted -> receipt log + EventPlay scene 2', retry is None and 'EventPlay' == names[-1] and ep.decode_event_play(steps[-1].payload)['scene'] == 2
      and any(s.name == 'LogMessage' or 'Log' in s.name for s in steps), names)
fl2 = sp.StorePageFlow(PLAYER, pm, mail_fallback=False); fl2.start()
fl2.on_yield(1, 0, [0, 0, e['specialShop'], 0, e['index']], ctx=5)
retry, steps = fl2.on_result(dict(type='store-result', ctx=5, op='buy', accepted=False, reason='bag-full', log=1780))
check('bag full without mail -> 1780 refusal + scene 2 (window resumes)', retry is None and len(steps) == 2 and steps[-1].name == 'EventPlay')
for why, log in (('not-enough-currency', 5282), ('already-owned', 1268), ('already-unlocked', 1269), ('cannot-equip', 4523)):
    fl2.on_yield(1, 0, [0, 0, e['specialShop'], 0, e['index']], ctx=9)
    retry, steps = fl2.on_result(dict(type='store-result', ctx=9, op='buy', accepted=False, reason=why, log=log))
    check('refusal %s -> log %d + scene 2' % (why, log), retry is None and steps[0].name != 'EventPlay' and steps[-1].name == 'EventPlay')
msg, steps = fl2.on_yield(1, 0, [0, 0, 1769472, 0, 59], ctx=10)
check('unknown slot -> no store-op, 4523 + scene 2', msg is None and len(steps) == 2)
msg, steps = fl2.on_yield(1, 0, [0, 0], ctx=11)
check('short yield -> refusal, no store-op', msg is None and steps)
check('result for another ctx ignored', fl2.on_result(dict(ctx=999, accepted=True)) == (None, []))
check('scene 2 return keeps the window (no EventFinish)', fl2.on_return(2, []) == [] and fl2.open)
fin = fl2.on_return(1, [])
fd = struct.unpack_from('<IBBxxI', fin[0].payload, 0)
check('close -> EventFinish echoing handler/type', fin[0].name == 'EventFinish' and fd[0] == sp.SHOP_HANDLER and fd[1] == 1)
check('yield after close refused', fl2.on_yield(1, 0, [0, 0, e['specialShop'], 0, e['index']])[0] is None)
import tempfile as _tf  # noqa: E402
with _tf.TemporaryDirectory() as td:
    mk = Path(td) / 'm.json'
    check('pages_ready false without the launcher marker', not sp.pages_ready(MAP, PAGES, mk))
    sp.write_marker('0' * 64, 1, mk)
    check('pages_ready false for a marker of another map', not sp.pages_ready(MAP, PAGES, mk))
    sp.write_marker(pm['mapSha256'], 1, mk)
    check('pages_ready true for the injected map', sp.pages_ready(MAP, PAGES, mk))
check('chat open keywords', sp.parse_open('商城') and sp.parse_open('store open') and not sp.parse_open('store buy 1'))
check('MainCommand trigger 0xF101 recognised', sp.is_open_trigger({'cmd': 0xF101}) and not sp.is_open_trigger({'cmd': 0xF100}))
bad_map = dict(pm); bad_map['entries'] = pm['entries'][:-1]
check('map digest detects edits', sp.map_digest(bad_map) != pm['mapSha256'])

print('%d failed' % len(FAILS) if FAILS else 'ALL PASS')
sys.exit(1 if FAILS else 0)
