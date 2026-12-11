import sys; sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
er=local_excel.read_sheet(R,'ENpcResident',None)
for i in (1006657,1034221): print(i, er.rows.get(i))
q=local_excel.read_sheet(R,'Quest',None)
for qid in (66060,70058):
    r=q.rows.get(qid); print(qid,{k:v for k,v in r.items() if v not in (0,'',False,None) and ('1006657' in str(v) or '1034221' in str(v) or k in('Column0',))})
    print([ (k,v) for k,v in r.items() if v in (1006657,1034221)])
