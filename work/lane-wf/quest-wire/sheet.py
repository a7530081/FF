# sheet.py <Sheet> <row> [row...] : print rows of an installed TC sheet (read-only)
import sys
from pathlib import Path
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
import local_excel
sys.stdout.reconfigure(encoding='utf-8')
name = sys.argv[1]
sh = local_excel.read_sheet(Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'), name, None)
rows = sh.rows
if rows is None:
    print(type(sh)); print(str(sh)[:500]); sys.exit()
for a in sys.argv[2:]:
    r = rows.get(int(a))
    print(a, r if r is None else (r if not isinstance(r, (list, tuple)) else [x for x in r]))
