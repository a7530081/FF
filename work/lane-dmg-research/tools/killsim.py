"""Kill-time model for THM/BLM single target, formula T3 Akh Morning (Lv1-50 slope 75), inputs T1 local sheets.
Fire-first opener (best single-kill order); Thunder DoT ignored; GCD 2.5 s (cast 2.0 hidden), Fire III cast 3.5 s."""
import sys,json,math
sys.stdout.reconfigure(encoding='utf8')
sys.path.insert(0,'D:/Download/remake/work/lane-dmg-research/tools')
from gear_compare import *
MAIN={10:35,20:60,30:97,40:144,50:202}
HP={10:190,20:420,30:780,40:1600,50:2590}
fl=math.floor
def gear_totals(L,mode):
    if mode=='rec':
        ids=[v['item'] for v in rec['THM']['recommended'][str(L)]['slots'].values()]
    else:
        ids=list(best(L,'THM',9).values())
    s=summarize(ids,'THM'); return s['main'],s['wd']
def k_of(L,gmain,wd,jobmod,tribe_int=3,slope=75,trait=None):
    m=MAIN[L]
    base=fl(m*105/100)+tribe_int   # THM INT modifier 105 (TC ClassJob); BLM (L>=30 job) 115
    if L>=30: base=fl(m*115/100)+tribe_int
    ap=base+gmain
    fatk=fl(slope*(ap-m)/m)+100
    fwd=fl(m*jobmod/1000+wd)
    t=trait if trait is not None else (1.0 if L<20 else 1.1 if L<40 else 1.3)
    return fatk/100*fwd/100*t, fatk, fwd
def seq(L):
    """list of (potency_after_aspect, seconds)"""
    if L<20: stack=[1.0]+[1.4]*20; return [(180*x,2.5) for x in stack]
    if L<35: stack=[1.0,1.4]+[1.6]*20; return [(180*x,2.5) for x in stack]
    # Fire III opener then Fire in AF3 (x1.8)
    return [(290*1.0,3.5)]+[(180*1.8,2.5)]*20
def kill(L,k,hp):
    tot=0;t=0;n=0
    for p,sec in seq(L):
        n+=1;t+=sec;tot+=p*k
        if tot>=hp: return n,t
    return n,t
if __name__=='__main__':
    rows_out=[]
    for L in (10,20,30,40,50):
        for name,mode,jm in (('rec,jobmod115(current)','rec',115),('rec,jobmod=TC ClassJob','rec',105 if L<30 else 115),('best-any-source,jobmod=TC','best',105 if L<30 else 115)):
            gm,wd=gear_totals(L,mode)
            k,fa,fw=k_of(L,gm,wd,jm)
            hp=HP[L]
            n,t=kill(L,k,hp)
            line=f'Lv{L} {name:28s} gearINT={gm:3d} WD={wd:2d} fATK={fa} fWD={fw} k(with trait)={k:.3f}  HP{hp}: {n} casts {t:.1f}s'
            if L==50:
                n2,t2=kill(L,k,2778); line+=f' | HP2778: {n2} casts {t2:.1f}s'
            print(line)
