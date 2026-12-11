import sys,json,re
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
def dec(h):
    b=bytes.fromhex(h).replace(bytes.fromhex('02100103'),b'\n'); b=re.sub(rb'\x02[^\x03]*\x03',b'',b); return b.decode('utf-8','replace')
for n in ['AOZContent','AOZBoss','AOZReport','AOZReportReward','AOZWeeklyReward','AOZScore']:
    s=L.read_sheet(R,n,None); print('==',n,len(s.rows))
    for i,r in s.rows.items():
        d={}
        for k,v in r.items():
            if k.endswith('RawHex'): continue
            if k+'RawHex' in r: v=dec(r[k+'RawHex'])
            d[k.replace('Column','c')]=v
        print(i,d)
