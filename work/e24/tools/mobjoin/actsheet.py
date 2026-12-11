import sys
sys.path.insert(0,'D:/Download/remake/tools/job_audit')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
def read_actions(ids):
    s=L.read_sheet(R,'Action',Path('D:/Download/remake/tools/job_audit/schemas'),row_ids=set(ids))
    return s
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    s=read_actions([351,870,9,1000,722,834,556,555,835])
    print(s.adaptation, s.sources[:1])
    for i,r in s.rows.items(): print(i,{k:v for k,v in r.items() if v not in (0,False,'',None)})
