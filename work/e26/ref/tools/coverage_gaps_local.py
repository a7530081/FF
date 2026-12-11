"""Local cross-checks for coverage-gaps topic. Reads project data + local TC sheet export only (read-only)."""
import sys, json, gzip
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
from pathlib import Path
from local_excel import read_sheet
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SCH = Path("D:/Download/remake/tools/territory/npcs/schemas_expanded")
def sheet(name, ids=None, schema=True):
    return read_sheet(EXD, name, SCH if schema else None, row_ids=set(ids) if ids else None)
def top(p):
    d = json.load(open(p, encoding="utf-8-sig"))
    for k, v in d.items():
        print(" ", k, type(v).__name__, len(v) if hasattr(v, "__len__") else v)
    return d
if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "row":
        sh = sheet(sys.argv[2], [int(x) for x in sys.argv[3:]])
        for rid, v in sh.rows.items(): print(rid, json.dumps(v, ensure_ascii=False, default=str)[:1500])
    elif cmd == "rawrow":
        sh = sheet(sys.argv[2], [int(x) for x in sys.argv[3:]], schema=False)
        for rid, v in sh.rows.items(): print(rid, json.dumps(v, ensure_ascii=False, default=str)[:1500])
    elif cmd == "top":
        top(sys.argv[2])
    elif cmd == "levelobj":
        want = {int(x) for x in sys.argv[2:]}
        sh = sheet("Level")
        for rid, v in sh.rows.items():
            if v.get("Object") in want: print(rid, json.dumps(v, ensure_ascii=False))
