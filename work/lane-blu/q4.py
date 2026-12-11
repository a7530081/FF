import sys,json,re
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
for n in ['AOZContentBriefingBNpc','AOZContentBriefingObject']:
    try:
        s=L.read_sheet(R,n,None)
    except Exception as e:
        print(n,'ERR',e); continue
    print('==',n,len(s.rows),[ (c.get('type')) for c in s.columns])
    for i,r in list(s.rows.items())[:60]: print(i,{k:v for k,v in r.items() if 'RawHex' not in k})
