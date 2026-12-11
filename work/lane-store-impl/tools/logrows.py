import sys
sys.path.insert(0,"D:/Download/remake/work/item-data")
from _lib import *
sys.stdout.reconfigure(encoding="utf-8")
ids={int(x,0) for x in sys.argv[1:]}
rows,names=by_src("LogMessage",schema=False,ids=ids)
for r in sorted(rows): print(r, [x for x in rows[r].values() if isinstance(x,str)])
