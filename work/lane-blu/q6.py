import sys,json,re
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
it=L.read_sheet(R,'Item',None)
tot={}
for i,r in it.rows.items():
    for k,v in r.items():
        if isinstance(v,str) and not k.endswith('RawHex') and '天青圖騰' in v:
            tot[i]=v; print(i,v, {kk:vv for kk,vv in r.items() if not kk.endswith('RawHex') and vv not in (0,False,'') and kk!=k}); break
json.dump(tot,open('work/lane-blu/totem-items.json','w',encoding='utf-8'),ensure_ascii=False)
