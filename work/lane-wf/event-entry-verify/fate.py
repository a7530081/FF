import sys
from pathlib import Path
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
import local_excel
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
f = local_excel.read_sheet(EXD, 'Fate', None)
print([(c['name'], c['type'], c['offset']) for c in f.columns if c['offset'] in (0x18, 0x174, 0x148, 0x16e)])
import collections
n = [c['name'] for c in f.columns if c['offset'] == 0x18]
if n:
    c = collections.Counter(r[n[0]] >> 16 for r in f.rows.values() if isinstance(r[n[0]], int) and r[n[0]])
    print({hex(k): v for k, v in c.items()})
