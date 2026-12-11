import sys,re
sys.path.insert(0,"D:/Download/remake/work/item-data")
from _lib import *
sys.stdout.reconfigure(encoding="utf-8")
pat=re.compile(sys.argv[1])
for n in sys.argv[2:]:
    try: rows,names=by_src(n)
    except Exception as e: print(n,"ERR",e); continue
    c=0
    for k,v in rows.items():
        for col,x in v.items():
            if isinstance(x,str) and pat.search(x):
                c+=1
                if c<=int(40): print(n,k,col,names.get(col),repr(x[:160]))
    print("--",n,len(rows),"hits",c)
