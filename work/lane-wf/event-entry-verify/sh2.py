import sys, collections
from pathlib import Path
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
import local_excel
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
def S(n): return local_excel.read_sheet(EXD, n, None)
w = S('WebURL')
for i in range(0, 8): print('WebURL', i, {k: v for k, v in w.rows.get(i, {}).items() if 'Raw' not in k})
m = S('MainCommand')
for i in (37, 68, 89, 90, 91): print('MainCommand', i, {k: v for k, v in m.rows.get(i, {}).items() if 'Raw' not in k})
e = S('EObj'); print('EObj cols', [(c['name'], c['type'], c['offset']) for c in e.columns])
for i in (2000088, 2002555): print(i, {k: (hex(v) if isinstance(v, int) else v) for k, v in e.rows.get(i, {}).items() if 'Raw' not in k})
c = collections.Counter()
dcol = [c_['name'] for c_ in e.columns if c_['offset'] == 0][0]
for rid, r in e.rows.items():
    v = r[dcol]
    if v: c[v >> 16] += 1
print('EObj data col', dcol, {hex(k): n for k, n in sorted(c.items())})
print('InnBed users', [rid for rid, r in e.rows.items() if r[dcol] == 0xB0014][:10])
n = S('ENpcBase'); print('ENpcBase first cols', [(c_['name'], c_['type'], c_['offset']) for c_ in n.columns[:36]])
r = n.rows.get(1005244); print('1005244', [hex(v) for k, v in list(r.items())[:32] if v])
users = [rid for rid, r in n.rows.items() if any(isinstance(v, int) and (v >> 16) == 0x3A for v in list(r.values())[:32])]
print('ENpcBase with 0x3A data', len(users), users[:10])
i = S('InclusionShop'); print('InclusionShop rows', len(i.rows), sorted(i.rows)[:5], sorted(i.rows)[-8:]); print(3801100 in i.rows, i.rows.get(3801100), i.rows.get(3801098))
g = S('GilShop'); 
for rid in (262434, 262435, 262668, 263046, 263048): print('GilShop', hex(rid), rid in g.rows, {k: v for k, v in g.rows.get(rid, {}).items() if 'Raw' not in k})
