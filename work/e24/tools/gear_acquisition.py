"""E24: recommended gear (IC-GEAR-2) vs. what the route can hand out today. Dungeon-sourced slots (LuminaSupplemental community source)
are checked against the observed coffer loot tables of data/original-client/duties/cfc-*.json (the pools DutyHost awards from) and
whether that duty has a rules combat world (Sastasha cfc 4 only, E24). Writes work/e24/gear-acquisition.tsv."""
import json, glob, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
d = json.load(open(os.path.join(ROOT, 'data/original-client/items/starter-and-progression.json'), encoding='utf-8'))
cof = {}
for f in glob.glob(os.path.join(ROOT, 'data/original-client/duties/cfc-*.json')):
    c = json.load(open(f, encoding='utf-8'))
    for t in (c.get('coffers') or {}).get('observedLootTables', []):
        for i in t.get('itemIds', []): cof.setdefault(i, set()).add(c['duty']['cfc'])
WORLD = {4}
out = ['class\tlevel\tslot\titem\tname\tsources\tcofferCfc\tobtainableNow']
summ = {}
for cls, ent in d['classes'].items():
    for L, lv in ent['recommended'].items():
        for slot, it in (lv.get('slots') or lv).items():
            if not isinstance(it, dict): continue
            srcs = it.get('sources') or []
            dung = [s for s in srcs if str(s).startswith('dungeon')]
            other = [s for s in srcs if not str(s).startswith('dungeon')]
            cf = sorted(cof.get(it.get('item'), []))
            now = 'yes (shop/quest/starter)' if other else ('yes (Sastasha coffer)' if set(cf) & WORLD else ('coffer pool, no combat world' if cf else 'no (boss drop / community source only)'))
            s = summ.setdefault(cls, [0, 0, 0])
            s[0] += 1; s[1] += bool(dung and not other); s[2] += now.startswith('no')
            out.append('\t'.join(map(str, [cls, L, slot, it.get('item'), it.get('name'), ','.join(srcs), ','.join(map(str, cf)), now])))
open(os.path.join(ROOT, 'work/e24/gear-acquisition.tsv'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
for cls, (n, dg, no) in summ.items(): print('%s slots %d dungeon-only %d not-obtainable-now %d' % (cls, n, dg, no))
