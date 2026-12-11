import sys
sys.path.insert(0,'D:/Download/remake/tools/job_audit')
sys.stdout.reconfigure(encoding='utf-8')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
s=L.read_sheet(R,'Action',None)
print(len(s.rows),[(c.get('name'),c.get('type')) for c in s.columns][:12])
for i in (512,513,1218,11414): print(i,{k:v for k,v in list(s.rows[i].items())[:3]} if i in s.rows else None)
