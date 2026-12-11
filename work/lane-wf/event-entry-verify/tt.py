import sys, collections
from pathlib import Path
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
import local_excel
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
s = local_excel.read_sheet(EXD, 'TerritoryType', None)
print(s.columns[:12])
r = next(iter(s.rows.values())); print(list(r.items())[:14])
# find the column holding 0xD008E
for rid, row in s.rows.items():
    for k, v in row.items():
        if v == 0xD008E: print('row', rid, 'col', k)
c = collections.Counter(); ex = {}
for rid, row in s.rows.items():
    v = row['Column2']
    if v: c[v >> 16] += 1; ex.setdefault(v >> 16, []).append((rid, hex(v)))
print('nonzero', sum(c.values()), 'of', len(s.rows), {hex(k): n for k, n in c.items()})
for k, v in ex.items(): print(hex(k), v[:8])
for rid in (128,129,130,132,133,148,177,178,179,1185): print(rid, hex(s.rows[rid]['Column2']) if rid in s.rows else None)
