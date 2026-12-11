"""E24: main stat / weapon damage totals of the recommended sets (before = backup, after = data)."""
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
R = 'D:/Download/remake/'
rows = {r['id']: r for r in json.load(open(R + 'data/original-client/items/items.json', encoding='utf-8'))['rows']}
MAIN = {'THM': 4, 'CNJ': 5, 'GLA': 1, 'MRD': 1, 'PGL': 1, 'LNC': 1, 'ARC': 2, 'ACN': 4, 'ROG': 2}
def tot(path, cls):
    d = json.load(open(path, encoding='utf-8'))['classes'][cls]['recommended']
    out = []
    for L in ('10', '20', '30', '40', '50'):
        sl = d[L]['slots']; m = MAIN[cls]
        main = sum(v for s in sl.values() for p, v in rows[s['item']].get('params', []) if p == m)
        w = rows[sl['MainHand']['item']]; wd = w.get('mag', 0) if m in (4, 5) else w.get('phys', 0)
        out.append('%s:%d/%d(%d)' % (L, main, wd, len(sl)))
    return ' '.join(out)
for c in MAIN:
    print(c, 'before', tot(R + 'work/e24/backup-items/starter-and-progression.json', c))
    print(c, 'after ', tot(R + 'data/original-client/items/starter-and-progression.json', c))
d = json.load(open(R + 'data/original-client/items/starter-and-progression.json', encoding='utf-8'))['classes']['THM']['recommended']
for L in ('20', '30', '40'):
    print(L, {k: (v['name'], v['sources']) for k, v in d[L]['slots'].items() if k in ('MainHand', 'OffHand', 'Body')}, [ (b['name'], b['lvEquip']) for b in d[L]['unverifiedBetter']])
