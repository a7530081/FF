import sys, collections, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from pathlib import Path
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
import local_excel
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
a = local_excel.read_sheet(EXD, 'ArrayEventHandler', None)
print(len(a.rows), min(a.rows), max(a.rows), [(c['type'], c['offset']) for c in a.columns])
c = collections.Counter(); hit = []
for rid, r in a.rows.items():
    for k, v in r.items():
        if isinstance(v, int) and v:
            c[v >> 16] += 1
            if (v >> 16) in (0x3A, 0x4, 0x1B): hit.append((hex(rid), hex(v)))
print({hex(k): n for k, n in sorted(c.items())}); print(hit[:40])
for rid in (0xD0024, 0xD006E, 0xD006F, 0xD0779, 0xD008E, 0xD08C3, 0xD0075): print(hex(rid), [hex(v) for v in a.rows.get(rid, {}).values() if isinstance(v, int) and v])
