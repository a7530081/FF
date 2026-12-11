import sys; sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
s=local_excel.read_sheet(R,'ParamGrow',None)
print([ (c['name'],c['type']) for c in s.columns])
for l in (1,2,5,10,20,30,50,51): print(l,s.rows[l])
