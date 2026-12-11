# Read given Level rows from the local TC EXD with the project's reader (read-only). usage: python -I -B eobj-area_level.py <rowId> [...]
import sys, json
from pathlib import Path
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
from local_excel import read_sheet
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SCH = Path("D:/Download/remake/tools/territory/npcs/schemas_expanded")
ids = {int(x) for x in sys.argv[1:]}
try:
    rows = read_sheet(EXD, 'Level', SCH, row_ids=ids).rows
except ValueError as e:
    print('schema-fail', e); rows = read_sheet(EXD, 'Level', None, row_ids=ids).rows
for i in sorted(ids):
    r = rows.get(i)
    print(i, None if r is None else json.dumps({k: v for k, v in r.items() if 'RawHex' not in k}, ensure_ascii=False))
