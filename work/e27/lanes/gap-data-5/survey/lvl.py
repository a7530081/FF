import sys
sys.path.insert(0,'D:/Download/remake/tools/job_audit')
from local_excel import read_sheet
from pathlib import Path
T=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
ids={int(x) for x in sys.argv[1:]}
s=read_sheet(T,'Level',row_ids=ids)
for r in sorted(ids): print(r, s.rows.get(r))
