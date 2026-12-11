import sys
from pathlib import Path
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
import local_excel
sys.stdout.reconfigure(encoding="utf-8")
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
def show(name, rows):
    sh = local_excel.read_sheet(EXD, name, None, row_ids=set(rows))
    cols = sorted(sh.columns, key=lambda c: c['offset'])
    for r in rows:
        row = sh.rows.get(r)
        print(name, r, '; '.join('%s@%#x=%s' % (c['name'], c['offset'], str(row.get(c['name']))[:70]) for c in cols if row and row.get(c['name']) not in (0,'',False,None)))
show('EventAction', [19])
show('Status', [148, 1140, 43, 44, 418, 2648])
show('Addon', [112, 3787, 0x128b, 0x1521])
show('ActionTimeline', [169, 170, 171, 77])
show('VFX', [110, 111, 112, 113])
show('LogMessage', [560, 0x1e41])
show('Action', [2])
