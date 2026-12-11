import sys,json
sys.path.insert(0,'D:/Download/remake/work/lane-dmg-research/tools')
from gear_compare import *
out=open('D:/Download/remake/work/lane-dmg-research/gear_slots_thm.txt','w',encoding='utf8')
for L in (20,30,40):
    recs=rec['THM']['recommended'][str(L)]['slots']
    b=best(L,'THM',9)
    out.write(f'=== THM Lv{L}\n')
    for s in SLOTN:
        r1=recs.get(s); r2=b.get(s)
        def f(i):
            if i is None: return '-'
            r=rows[i]; return f"{i} {r['name']} il{r['ilvl']} lv{r['lvEquip']} INT{stat(r,4)} VIT{stat(r,3)} wd{r.get('mag',0)} cjc{r.get('cjc')}"
        out.write(f"{s:10} REC {f(r1['item'] if r1 else None)} | BEST {f(r2)}\n")
