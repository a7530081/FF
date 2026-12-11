import sys
from pathlib import Path
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
from local_excel import read_sheet
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SCH = Path("D:/Download/remake/tools/territory/npcs/schemas_expanded")
def rd(name, ids=None):
    try:
        return read_sheet(EXD, name, SCH, row_ids=ids)
    except ValueError as e:
        print("schema-fail", name, e)
        return read_sheet(EXD, name, None, row_ids=ids)
