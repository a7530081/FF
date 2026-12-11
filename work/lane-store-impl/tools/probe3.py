import sys,pickle
sys.path.insert(0,"D:/Download/remake/work/item-data")
from _lib import *
sys.stdout.reconfigure(encoding="utf-8")
it,_=pickle.load(open("D:/Download/remake/work/lane-store/item.pkl","rb"))
for i in (23333,44261,12041,13703,6165,6002): print(i, {k:v for k,v in it[i].items() if v not in (0,False,'')})
orr,_=by_src("Orchestrion",schema=False)
for k,v in orr.items():
    if any(isinstance(x,str) and "白銀凶鳥展翅翱翔" in x for x in v.values()): print("orch",k,v)
try:
    g,gn=by_src("Glasses",schema=False); print("glasses rows",len(g)); 
    for k,v in list(g.items())[:45]: print(k,{c:x for c,x in v.items() if x not in (0,'',False)})
except Exception as e: print("glasses",e)
