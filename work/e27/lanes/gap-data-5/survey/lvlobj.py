import sys
sys.path.insert(0,'D:/Download/remake/tools/job_audit')
from local_excel import read_sheet
from pathlib import Path
T=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
objs={int(x) for x in sys.argv[1:]}
s=read_sheet(T,'Level')
print('rows',len(s.rows))
for r,v in s.rows.items():
    if v['Column5'] in objs: print(r,v)
