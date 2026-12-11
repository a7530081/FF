"""E24 gear audit (b)7: companion look = the corrected recommended set (IC-GEAR-2, data/original-client/items/starter-and-progression.json),
written into data/original-client/progression/<CLASS>.json companionLook[class] (class buckets < 30) and companionLook[job] (all buckets,
equipAs the job from 30). Model packing as items.json modelNote (armour u32 = raw & 0xFFFF | ((raw >> 16) & 0xFF) << 16, INFERRED;
weapons raw u64 48 bits). Usage: venv python -B work/e24/tools/companion_look_from_recommended.py"""
import json, os
ROOT = 'D:/Download/remake'
items = {r['id']: r for r in json.load(open(ROOT + '/data/original-client/items/items.json', encoding='utf-8'))['rows']}
rec = json.load(open(ROOT + '/data/original-client/items/starter-and-progression.json', encoding='utf-8'))['classes']
SLOT = {'Head': 'Head', 'Body': 'Body', 'Hands': 'Hands', 'Legs': 'Legs', 'Feet': 'Feet', 'Ears': 'Ears', 'Neck': 'Neck', 'Wrists': 'Wrists',
        'RingRight': 'RightRing', 'RingLeft': 'LeftRing'}

def u32(raw): raw = int(raw); return (raw & 0xFFFF) | (((raw >> 16) & 0xFF) << 16)

for cls, ent in rec.items():
    path = ROOT + '/data/original-client/progression/%s.json' % cls
    if not os.path.exists(path): continue
    doc = json.load(open(path, encoding='utf-8'))
    looks_cls, looks_job = {}, {}
    for L, lv in ent['recommended'].items():
        slots = lv.get('slots') or {}
        mh = slots.get('MainHand'); oh = slots.get('OffHand')
        if not mh: continue
        main = int(items[mh['item']].get('mainModel', 0)) & 0xFFFFFFFFFFFF
        off = int(items[mh['item']].get('subModel', 0)) & 0xFFFFFFFFFFFF if not oh else int(items[oh['item']].get('mainModel', 0)) & 0xFFFFFFFFFFFF
        gear = {SLOT[s]: u32(items[x['item']].get('mainModel', 0)) for s, x in slots.items() if s in SLOT and items.get(x['item'], {}).get('mainModel')}
        look = {'equipAs': lv.get('equipAs'), 'main': main, 'off': off, 'gear': gear,
                'items': {s: {'item': x['item'], 'name': x['name'], 'ilvl': x['ilvl'], 'lvEquip': x['lvEquip'], 'sources': x.get('sources')} for s, x in slots.items()},
                'rule': 'E24 companion look = recommended set IC-GEAR-2 (starter-and-progression.json)'}
        if int(L) < 30: looks_cls[L] = look
        looks_job[L] = look
    doc['companionLook'][cls] = looks_cls
    doc['companionLook'][ent['job']] = looks_job
    json.dump(doc, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(cls, ent['job'], 'class buckets', sorted(map(int, looks_cls)), 'job buckets', len(looks_job), 'Lv5 gear slots', len(looks_cls.get('5', {}).get('gear', {})))
