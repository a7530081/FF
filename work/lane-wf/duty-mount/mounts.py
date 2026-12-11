# mounts.py: recount mount actions straight from the installed TC sheets (read-only). Writes mounts_with_actions.json here.
import sys, json, collections
import sh
sys.stdout.reconfigure(encoding='utf-8')
M = sh.sheet('Mount'); MA = sh.sheet('MountAction'); A = sh.sheet('Action'); B = sh.sheet('BGM'); AC = sh.sheet('ActionCategory')
def cols(s): return sorted(s.columns, key=lambda c: (c['offset'], c.get('type', 0)))
mc = cols(M)
def col(s, off, typ=None, nth=0):
    c = [x for x in cols(s) if x['offset'] == off and (typ is None or x.get('type') == typ)]
    return c[nth]['name']
print('Mount cols @0x54:', [(c['name'], c.get('type')) for c in mc if c['offset'] == 0x54], '@0x55:', [(c['name'], c.get('type')) for c in mc if c['offset'] == 0x55])
name = col(M, 0); mact = col(M, 0x38); bgm = col(M, 0x32); seats = col(M, 0x51); order = col(M, 0x42); model = col(M, 0x1c); flyc = col(M, 0x44)
bits = {c.get('type'): c['name'] for c in mc if c['offset'] == 0x54}   # type 0x19+bit
macols = [c['name'] for c in cols(MA)][:6]
ac = cols(A)
an = col(A, 0); 
def a_at(off, nth=0):
    return [c['name'] for c in ac if c['offset'] == off][nth]
acat = a_at(0x22); 
print('Action cols @0x2c:', [(c['name'], c.get('type')) for c in ac if c['offset'] == 0x2c], '@0x3c:', [(c['name'], c.get('type')) for c in ac if c['offset'] == 0x3c][:9])
out = []; named = 0; elig = 0
for rid, r in sorted(M.rows.items()):
    if not r[name]: continue
    named += 1
    e = r[order] != -1 and r[model] != 0
    elig += e
    row = MA.rows.get(r[mact]) if r[mact] else None
    acts = [row[c] for c in macols if row and row[c]] if row else []
    fl = {('bit%d' % (t - 0x19)): bool(r[n]) for t, n in sorted(bits.items())}
    b = B.rows.get(r[bgm]); bfile = next((v for v in (b or {}).values() if isinstance(v, str) and v.startswith('music/')), '')
    out.append(dict(id=rid, name=r[name], eligible=bool(e), mountAction=r[mact], seats=1 + r[seats], flyingCondition=r[flyc], rideBgm=r[bgm], rideBgmFile=bfile, flags54=fl,
                    actions=[dict(id=a, name=A.rows[a][an], category=A.rows[a][acat], b2c=A.rows[a][a_at(0x2c)]) for a in acts if a in A.rows]))
wa = [m for m in out if m['actions']]
print('named', named, 'eligible', elig, 'with actions', len(wa), 'eligible with actions', sum(m['eligible'] for m in wa), 'rows total', len(M.rows))
print('bit6@0x54 set on named:', [(m['id'], m['name'], [a['id'] for a in m['actions']]) for m in out if m['flags54'].get('bit6')][:40])
print('seat counts:', collections.Counter(m['seats'] for m in out))
print('flyingCondition:', collections.Counter(m['flyingCondition'] for m in out))
json.dump(dict(source='TC sheets Mount/MountAction/Action/BGM (installed named_tables/exd), physical offsets', mounts=wa), open('mounts_with_actions.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for m in wa:
    print('%d\t%s\t%s\tseats %d\tbgm %d\t%s' % (m['id'], m['name'], 'E' if m['eligible'] else '-', m['seats'], m['rideBgm'], '; '.join('%d %s(c%d)' % (a['id'], a['name'], a['category']) for a in m['actions'])))
