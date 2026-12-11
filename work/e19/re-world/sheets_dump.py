import sys, json
from pathlib import Path
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
from local_excel import read_sheet
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SCH = Path("D:/Download/remake/tools/territory/npcs/schemas_expanded")
for n in ["WeatherRate","Weather","MountSpeed"]:
    sh = read_sheet(EXD, n, None)
    print(n, len(sh.rows), [ (c["name"], c.get("sourceColumn"), c.get("type"), c.get("offset")) for c in sh.columns][:20])
    for rid in list(sh.rows)[:4]: print(" ", rid, sh.rows[rid])
