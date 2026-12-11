import sys
sys.path.insert(0,"D:/Download/remake/work/item-data")
from _lib import *
for n in sys.argv[1:]:
    try:
        rows,names=by_src(n)
    except Exception as e:
        print(n,"ERR",e); continue
    print("==",n,len(rows),names)
    for i,(k,v) in enumerate(rows.items()):
        if i>=4: break
        print(k,{names.get(c,c):x for c,x in v.items() if x not in (0,"",False)})
