"""E27 c5-sys-glamour: glamour (投影) and dye (染色) DISPLAY fields on the documented inventory packets. Default off (OF_E27_GLAMOUR=1).

This module holds no glamour RULE. It only puts optional appearance fields into packets whose layouts are documented in
docs/original-client-inventory-packets.md section 2.1:
  ItemInfo 416 / UpdateInventorySlot 835  +0x28 glamour item id u32, +0x3b stain u8[2]            (MEASURED layout)
  ModelEquip 420  +0x14 10 x u32 gear (u16 id, u8 variant, u8 stain), +0x3c 10 x u8 second stain,
                  +0 / +8 weapon u64 (id | base<<16 | variant<<32 | dye<<48)                      (MEASURED offsets)
INFERRED (not seen in the client): that the client draws the glamour item's model when 420 carries that item's ModelMain, and that it
uses +0x28 / +0x3b for the tooltip / character window. OPEN: every client REQUEST of the glamour, dye and dispel windows
(PrepareCastGlamour 439 etc. are community names only), so nothing here decodes a client packet.

Inputs are optional keys a future rules host may add to its slot / equipped dicts (they do not exist today, see HOOKS.md "persistence"):
  slot dict      {c, s, item, ..., glamour: item id, stains: [s1, s2]}
  equipped dict  {slot, item, main, sub, ..., glamour: item id, glamourMain: u64 text, glamourSub: u64 text, stains: [s1, s2]}
With the switch off, or with none of those keys present, every function returns exactly what inventory_flow returns.

TEST AID (labelled, control file only, never acceptance play): 'glamtest <equippedSlot> <glamourItemId|0> [stain1 [stain2]]' puts a
display-only overlay on one equipped slot (in memory, cleared at the next login snapshot, dropped when that slot's item changes) and
returns the 835 + 420 the client would get. No prism or dye is consumed and no rule is checked beyond input sanity.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import inventory_packets as ip  # noqa: E402

SWITCH = 'OF_E27_GLAMOUR'
EQUIPPED = 1000
GEAR_ORDER = (2, 3, 4, 6, 7, 8, 9, 10, 11, 12)        # = inventory_flow.GEAR_ORDER (asserted by e27_glamour_test.py)
HQ_OFFSET = 1_000_000                                 # = inventory_flow.HQ_OFFSET
REPO = os.path.dirname(os.path.dirname(HERE))
_overlay = {}          # (container, slot) -> {'base': item id, 'glamour', 'glamourMain', 'glamourSub', 'stains'}   TEST AID only
_last = {'level': 1, 'job': ''}
_items = None


def on():
    return os.environ.get(SWITCH, '0') == '1'


def _stains(v):
    v = list(v or ())[:2]
    v += [0] * (2 - len(v))
    return int(v[0]) & 0xFF, int(v[1]) & 0xFF


def _look(c, s, item, d):
    """The appearance keys of a slot: the dict's own keys first, else a TEST AID overlay whose base item is still in that slot."""
    if d.get('glamour') or d.get('stains'):
        return d
    o = _overlay.get((int(c), int(s)))
    return o if o is not None and int(o['base']) == int(item) else None


# ---------------------------------------------------------------- 416 / 835
def slot_kwargs(slot, kw):
    """ItemInfo kwargs of a rules slot dict, plus glamour (+0x28) and stains (+0x3b) when present. Hook: inventory_flow._wire."""
    if not on():
        return kw
    look = _look(slot.get('c', -1), slot.get('s', slot.get('slot', -1)), slot.get('item', 0), slot)
    if look is None:
        return kw
    kw = dict(kw)
    if int(look.get('glamour') or 0):
        kw['glamour'] = int(look['glamour'])
    if look.get('stains'):
        kw['stains'] = _stains(look['stains'])
    return kw


# ---------------------------------------------------------------- 420 / spawn
def _entry_look(e):
    return _look(EQUIPPED, e['slot'], e.get('item', 0), e) if e else None


def _gear_u32(e):
    if not e:
        return 0
    look = _entry_look(e)
    raw = int(look.get('glamourMain') or e['main']) if look else int(e['main'])
    stain = _stains(look.get('stains'))[0] if look else 0
    return ip.gear_model(raw & 0xFFFF, (raw >> 16) & 0xFF, stain)


def _weapon(e, key):
    """Weapon u64 with the glamour item's model and the first stain in bits 48..55 (INFERRED from the 420 doc's dye<<48)."""
    look = _entry_look(e)
    gkey = 'glamourMain' if key == 'main' else 'glamourSub'
    raw = int(look.get(gkey) or e.get(key, 0)) if look else int(e.get(key, 0))
    if look and look.get('stains') and raw:
        raw = (raw & ~(0xFF << 48)) | (_stains(look['stains'])[0] << 48)
    return raw


def spawn_models(equipped):
    """Same result as inventory_flow.spawn_models (main u64, off u64, [10 gear u32]) plus the appearance keys. Hook: inventory_flow.spawn_models."""
    by = {int(e['slot']): e for e in equipped or []}
    main = _weapon(by[0], 'main') if 0 in by else 0
    if 1 in by:
        off = _weapon(by[1], 'main')
    else:
        off = _weapon(by[0], 'sub') if 0 in by else 0
    return main, off, [_gear_u32(by.get(s)) for s in GEAR_ORDER]


def second_stains(equipped):
    by = {int(e['slot']): e for e in equipped or []}
    out = []
    for s in GEAR_ORDER:
        look = _entry_look(by.get(s))
        out.append(_stains(look.get('stains'))[1] if look else 0)
    return tuple(out)


def model_equip_payload(equipped, class_job, level):
    """ModelEquip 420 with the second stains at +0x3c. Hook: inventory_flow.model_equip_payload."""
    main, off, gear = spawn_models(equipped)
    return ip.model_equip(main, off, class_job, level, gear, second_stains=second_stains(equipped))


# ---------------------------------------------------------------- TEST AID
def remember(inv):
    """Hook: bridge_front.set_inventory (login snapshot). Keeps level / job / equipped models and clears the overlay."""
    _overlay.clear()
    _last.update(level=int(inv.get('level', 1) or 1), job=inv.get('job', ''), equipped=list(inv.get('equipped') or []))


def _item_rows():
    global _items
    if _items is None:
        doc = json.load(open(os.path.join(REPO, 'data/original-client/items/items.json'), encoding='utf-8'))
        _items = {int(r['id']): r for r in doc['rows']}
    return _items


def _glamour_table():
    return json.load(open(os.path.join(REPO, 'data/original-client/e27-sys-glamour/glamour-items.json'), encoding='utf-8'))


def testaid_packets(cmd, mirror_slots, class_job, log=print, rows=None, table=None):
    """'glamtest <slot> <itemId|0> [s1 [s2]]' -> [(name, opcode, payload)] (835 for (1000, slot), then 420). [] on bad input."""
    w = cmd.split()
    try:
        slot, gid = int(w[1]), int(w[2])
        st = _stains([int(x) for x in w[3:5]])
    except (IndexError, ValueError):
        log('GLAMTEST usage: glamtest <equippedSlot> <glamourItemId|0> [stain1 [stain2]]: %r' % cmd)
        return []
    base = (mirror_slots or {}).get((EQUIPPED, slot))
    if not base or not int(base.get('item', 0)):
        log('GLAMTEST equipped slot %d is empty' % slot)
        return []
    rows = rows if rows is not None else _item_rows()
    table = table if table is not None else _glamour_table()
    if gid == 0:
        _overlay.pop((EQUIPPED, slot), None)
    else:
        g = rows.get(gid)
        if g is None or slot not in (g.get('slots') or []):
            log('GLAMTEST item %d is not equipment for slot %d' % (gid, slot))
            return []
        if gid in table.get('notGlamorous', []):
            log('GLAMTEST note: item %d has IsGlamorous=false in the TC sheet (sent anyway: display probe)' % gid)
        _overlay[(EQUIPPED, slot)] = {'base': int(base['item']), 'glamour': gid, 'glamourMain': g.get('mainModel', '0'),
                                      'glamourSub': g.get('subModel', '0'), 'stains': list(st)}
    hq = bool(base.get('hq'))
    kw = {'flags': 1} if hq else {}
    if base.get('cond') not in (None, 0):
        kw['condition'] = int(base['cond'])
    kw = slot_kwargs(dict(base, c=EQUIPPED, s=slot), kw)
    out = [('UpdateInventorySlot', ip.OP['UpdateInventorySlot'],
            ip.update_inventory_slot(0, EQUIPPED, slot, int(base['item']) + (HQ_OFFSET if hq else 0), int(base.get('qty', 1)), **kw))]
    equipped = []
    by_item = {int(e['item']): e for e in _last.get('equipped', [])}
    for (c, s), v in sorted((mirror_slots or {}).items()):
        if c != EQUIPPED or not int(v.get('item', 0)):
            continue
        r = rows.get(int(v['item'])) or {}
        known = by_item.get(int(v['item']), {})
        equipped.append({'slot': s, 'item': int(v['item']), 'main': known.get('main', r.get('mainModel', '0')),
                         'sub': known.get('sub', r.get('subModel', '0'))})
    out.append(('ModelEquip', ip.OP['ModelEquip'], model_equip_payload(equipped, class_job, _last['level'])))
    log('GLAMTEST TESTAID %s -> overlay %s' % (cmd, _overlay.get((EQUIPPED, slot))))
    return out
