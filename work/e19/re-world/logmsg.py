import sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
from local_excel import read_sheet
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
ids={int(x) for x in sys.argv[1:]}
s=read_sheet(EXD,"LogMessage",None,row_ids=ids)
for k in sorted(s.rows):
    r=s.rows[k]
    txt=[bytes.fromhex(v).decode('utf-8','replace') for kk,v in r.items() if kk.endswith('RawHex') and v]
    print(k, txt)
