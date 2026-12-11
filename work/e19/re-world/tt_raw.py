import sys
from pathlib import Path
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
from local_excel import read_sheet
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
tt = read_sheet(EXD, "TerritoryType", None, row_ids={128,132,140,141,148,152,156})
print([(c["sourceColumn"], c["type"], c["offset"]) for c in sorted(tt.columns, key=lambda c:c["sourceColumn"])])
for rid, r in tt.rows.items():
    m = {c["sourceColumn"]: r[c["name"]] for c in tt.columns}
    print(rid, [m[i] for i in range(44)])
