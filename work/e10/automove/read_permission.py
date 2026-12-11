# automove: bounded read-only read of TC sheet Permission (root.exl id 330 = exe sheet 0x14a) rows used by the
# movement checks (0x62 walk, 0x63 turn, 0x60 both) and Condition names. usage: read_permission.py <repo root>
import sys
from pathlib import Path
root = Path(sys.argv[1])
sys.path.insert(0, str(root / 'tools' / 'job_audit'))
from local_excel import read_sheet
exd = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
rows = {0x60, 0x61, 0x62, 0x63, 0x66, 0x67}
p = read_sheet(exd, 'Permission', row_ids=rows)
for k in sorted(p.rows):
    vals = list(p.rows[k].values())
    print('Permission', k, len(vals), ''.join('1' if v else '0' for v in vals))
c = read_sheet(exd, 'Condition', row_ids=set(range(0, 104)))
for k in sorted(c.rows):
    print('Condition', k, {n: v for n, v in c.rows[k].items() if v not in (0, '', False, None)})
