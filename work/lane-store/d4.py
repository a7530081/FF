import sys
sys.path.insert(0,"D:/Download/remake/work/item-data")
from _lib import *
sys.stdout.reconfigure(encoding="utf-8")
n=sys.argv[1]; lo,hi=int(sys.argv[2]),int(sys.argv[3])
rows,names=by_src(n)
for k in sorted(rows):
    if lo<=k<=hi:
        print(k,{c:(x[:200] if isinstance(x,str) else x) for c,x in rows[k].items() if x not in ("",0,False)})
