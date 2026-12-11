import sys, json, collections
from pathlib import Path
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
from local_excel import read_sheet
ROOT = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
sys.stdout.reconfigure(encoding='utf-8')
S = lambda n: read_sheet(ROOT, n, None)
M, MA, A, E = S('Mount'), S('MountAction'), S('Action'), S('Emote')
def cs(s, off): return [(c['name'], c['type']) for c in s.columns if c['offset'] == off]
for off in (0, 0x1c, 0x32, 0x38, 0x42, 0x44, 0x51, 0x54, 0x55): print('Mount +%#x' % off, cs(M, off))
print('MountAction cols', [(c['name'], c['type'], c['offset']) for c in MA.columns])
for off in (0, 0x22, 0x2c): print('Action +%#x' % off, cs(A, off))
for off in (0, 0x14, 0x26): print('Emote +%#x' % off, cs(E, off))
def one(s, off, typ=None):
    c = [n for n, t in cs(s, off) if typ is None or t == typ]; assert len(c) == 1, (off, c); return c[0]
nm, model, bgm, mact, order, fly, seats = one(M, 0), one(M, 0x1c), one(M, 0x32), one(M, 0x38), one(M, 0x42), one(M, 0x44), one(M, 0x51)
b54 = {t - 0x19: n for n, t in cs(M, 0x54)}
an, acat = one(A, 0), one(A, 0x22)
mac = [c['name'] for c in MA.columns]
named = [(i, r) for i, r in sorted(M.rows.items()) if r[nm]]
elig = [(i, r) for i, r in named if r[order] != -1 and r[model] != 0]
def acts(r):
    row = MA.rows.get(r[mact]) if r[mact] else None
    return [row[c] for c in mac if row[c]] if row else []
wa = [(i, r) for i, r in named if acts(r)]
print('rows', len(M.rows), 'named', len(named), 'elig', len(elig), 'named with mact row!=0', sum(1 for i, r in named if r[mact]), 'named w/ actions', len(wa), 'elig w/ actions', sum(1 for i, r in wa if r[order] != -1 and r[model] != 0))
print('seats', collections.Counter(1 + r[seats] for i, r in named), [(i, r[nm], 1 + r[seats]) for i, r in named if r[seats] >= 1])
print('fly', collections.Counter(r[fly] for i, r in named), [(i, r[nm], r[fly]) for i, r in named if r[fly] != 1])
print('bit6 rows', [(i, r[nm]) for i, r in M.rows.items() if r[b54[6]]])
noem = [(i, r[nm]) for i, r in named if not r[b54[1]]]
print('no-emote', len(noem), noem)
eb = {t - 0x19: n for n, t in cs(E, 0x26)}; en = one(E, 0); etl = cs(E, 0x14)
ne = [(i, r) for i, r in E.rows.items() if r[en]]
print('emote named', len(ne), 'bit0', sum(1 for i, r in ne if r[eb[0]]), 'bit0+tl', sum(1 for i, r in ne if r[eb[0]] and r[etl[0][0]]))
out = [dict(id=i, name=r[nm], eligible=bool(r[order] != -1 and r[model] != 0), seats=1 + r[seats], bgm=r[bgm], actions=[[a, A.rows[a][an], A.rows[a][acat]] for a in acts(r)]) for i, r in wa]
json.dump(out, open('D:/Download/remake/work/lane-wf/duty-mount-verify/mine.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
for m in out: print(m['id'], m['name'], 'E' if m['eligible'] else '-', m['seats'], m['bgm'], m['actions'])
