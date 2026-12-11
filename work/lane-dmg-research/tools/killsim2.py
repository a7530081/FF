import sys,random,math
sys.stdout.reconfigure(encoding='utf8')
sys.path.insert(0,'D:/Download/remake/work/lane-dmg-research/tools')
from killsim import *
random.seed(7)
def kill_seq(L,k,hp,opener):
    """opener 'F3': Fire III first (290,3.5s); 'F1': Fire I first (180) then AF3 Fire; Firestarter 40% from Lv42 (instant Fire III 290*1.8, 2.5s GCD)."""
    n=0;t=0.0;tot=0.0;proc=False
    first=True
    while True:
        n+=1
        if L<35:
            p,s=seq(L)[n-1]
        else:
            if first:
                p,s=((290,3.5) if opener=='F3' else (180,2.5)); first=False
                aspect_first=True
            elif proc:
                p,s=(290*1.8,2.5); proc=False
            else:
                p,s=(180*1.8,2.5)
                if L>=42 and random.random()<0.4: proc=True
        tot+=p*k*(1.0)
        t+=s
        if tot>=hp: return n,t
def mc(L,k,hp,opener,N=4000):
    ns=[];ts=[]
    for _ in range(N):
        n,t=kill_seq(L,k,hp,opener); ns.append(n);ts.append(t)
    return sum(ns)/N,sum(ts)/N
for L in (30,40,50):
  for nm,mode in (('rec','rec'),('best','best')):
    gm,wd=gear_totals(L,mode); jm=105 if L<30 else 115
    k,_,_=k_of(L,gm,wd,jm)
    if L<35: print(L,nm,'n/a'); continue
    for op in ('F3','F1'):
        n,t=mc(L,k,HP[L],op); print(f'Lv{L} {nm:4s} k={k:.3f} opener={op}: mean casts {n:.2f} mean {t:.1f}s')
# decomposition at Lv20/30/40
print('--- decomposition (Fire-first, F3 opener at >=35, no firestarter)')
for L in (20,30,40):
    gm_r,wd_r=gear_totals(L,'rec'); gm_b,wd_b=gear_totals(L,'best'); jm=105 if L<30 else 115
    for nm,(gm,wd) in {'rec':(gm_r,wd_r),'+weapon only':(gm_r,wd_b),'+armour INT only':(gm_b,wd_r),'both (best)':(gm_b,wd_b)}.items():
        k,fa,fw=k_of(L,gm,wd,jm); n,t=kill(L,k,HP[L]); print(f'Lv{L} {nm:18s} INT{gm:3d} WD{wd:2d} k={k:.3f} -> {n} casts {t:.1f}s')
