import sys,json,re
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
ach=L.read_sheet(R,'Achievement',None)
res=[]
for i,r in ach.rows.items():
    t=(r['Column0'] or '')+(r['Column1'] or '')
    if re.search('青魔|假面狂歡|青魔道士|青魔法|學會.*青|天青',t): 
        print(i,r['Column0'],'|',r['Column1'],'| c2',r.get('Column2'),'c3',r['Column3'],'c4',r['Column4'],'c5',r.get('Column5'),'titleish c? ',[ (k,v) for k,v in r.items() if k in('Column5','Column6','Column7','Column8','Column9','Column10','Column11','Column12','Column16','Column17') and v])
