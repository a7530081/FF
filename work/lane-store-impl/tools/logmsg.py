import sys
sys.path.insert(0,"D:/Download/remake/work/item-data")
from _lib import *
sys.stdout.reconfigure(encoding="utf-8")
rows,names=by_src("LogMessage",schema=False)
def txt(v):
    for k,x in v.items():
        if isinstance(x,str) and x: return x
    return ""
for rid in (610,):
    print(rid, rows[rid])
pats=sys.argv[1:]
for rid,v in sorted(rows.items()):
    t=txt(v)
    if any(p in t for p in pats): print(rid, t[:120])
