import sys
from pathlib import Path
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
from local_excel import read_sheet
EXD = Path("D:/Download/FINAL FANTASY XIV TC/\u7d20\u6750\u63d0\u53d6/named_tables/exd")
SCH = Path("D:/Download/remake/tools/territory/npcs/schemas_expanded")
def show(name, ids, sch=True):
    try:
        s = read_sheet(EXD, name, SCH if sch else None, row_ids=set(ids))
    except Exception as e:
        print('fail', name, e); s = read_sheet(EXD, name, None, row_ids=set(ids))
    for k in sorted(s.rows):
        r = s.rows[k]
        out = {n: (bytes.fromhex(r[n + "RawHex"]).decode("utf-8", "replace") if n + "RawHex" in r else v) for n, v in r.items() if not n.endswith("RawHex") and v not in (0, "", False, None)}
        print(name, k, out)
show('Achievement', [3811, 3818])
show('LogMessage', [538])
show('Item', [4551, 4552, 4553, 4554, 4650])
