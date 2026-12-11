import sys
from pathlib import Path
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
from local_excel import read_sheet
EXD = Path("D:/Download/FINAL FANTASY XIV TC/\u7d20\u6750\u63d0\u53d6/named_tables/exd")
SCH = Path("D:/Download/remake/tools/territory/npcs/schemas_expanded")
s = read_sheet(EXD, 'ItemAction', SCH, row_ids={1,2,3,56})
for k in sorted(s.rows): print(k, {n:v for n,v in s.rows[k].items() if not n.endswith('RawHex')})
s = read_sheet(EXD, 'ItemFood', SCH, row_ids={1,2,3})
for k in sorted(s.rows): print('food',k, {n:v for n,v in s.rows[k].items() if not n.endswith('RawHex')})
