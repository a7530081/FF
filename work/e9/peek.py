import sys; sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
from pathlib import Path
from local_excel import read_sheet
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SCH = Path("D:/Download/remake/tools/job_audit/schemas")
name=sys.argv[1]; ids=set(int(x) for x in sys.argv[2].split(','))
try: s=read_sheet(EXD,name,SCH,row_ids=ids)
except Exception as e:
    print('schema fail',e); s=read_sheet(EXD,name,None,row_ids=ids)
for i in sorted(s.rows):
    r={k:v for k,v in s.rows[i].items() if not k.endswith('RawHex') and v not in (0,False,'')}
    print(i, r)
