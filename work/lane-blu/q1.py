import sys
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
for n in ['AozAction','AozActionTransient','AOZContent','AOZBoss','AOZReport','AOZReportReward','AOZWeeklyReward','AOZScore','AOZArrangement']:
    try:
        s=L.read_sheet(R,n,None)
        print(n,len(s.rows),[ (c.get('name'),c.get('type')) for c in s.columns][:20])
        k=list(s.rows)[:2]
        for i in k: print(i,s.rows[i])
    except Exception as e: print(n,'ERR',e)
