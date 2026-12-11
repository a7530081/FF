import sys,json,re
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
c=L.read_sheet(R,'ContentFinderCondition',None)
for i in (610,635,695,699,754,948):
    r=c.rows[i]; print(i,{k:v for k,v in r.items() if 'RawHex' not in k and v not in (False,0,'') and k not in('Column0',)})
