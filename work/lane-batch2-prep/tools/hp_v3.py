import gzip,json,collections,sys
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel
OUT=Path('work/lane-batch2-prep/out/proposed'); OUT.mkdir(parents=True,exist_ok=True)
# --- evidence: base HP per level (continuity cluster)
P='work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/stats_monster_hp_context_groups_community.jsonl.gz'
F=set(range(128,157))|{180}
cnt=collections.defaultdict(collections.Counter)
for l in gzip.open(P,'rt',encoding='utf8'):
    r=json.loads(l)
    if r['fate_id']!='0' or int(r['territory_id']) not in F: continue
    L=int(r['level'])
    if 1<=L<=50: cnt[L][int(r['observed_hp_max'])]+=int(r['observation_record_count'] or 1)
base={};prev=None
for L in range(1,51):
    c=cnt[L]
    if prev is None: cand=[(n,v) for v,n in c.items()]
    else: cand=[(n,v) for v,n in c.items() if prev*1.02<=v<=prev*1.35]
    if not cand: base[L]=round(prev*1.04); src='interpolated'
    else: base[L]=max(cand)[1]; src='mode'
    prev=base[L]
g={L:base[L]/base[1] for L in base}
# rank ratios over the same evidence
ratios=collections.Counter()
for L in range(1,51):
    for v,n in cnt[L].items():
        r=v/base[L]
        ratios[round(r) if r>=1.5 else (1 if r>=0.7 else 0)]+=n
print('base',[base[L] for L in (1,5,10,20,30,40,50)],'ratio hist',sorted(ratios.items())[:15])
# --- player side
lh=json.load(open('data/original-client/level-health.json',encoding='utf8'))
mod=lh['classJobHpModifier']
def php(job,L): return max(1000,round(10*(12+6.625*(L-1))*mod[job]/100))
live1={'THM':10.6,'CNJ':12.7,'GLA':12.2,'PGL':12.0,'ACN':10.1,'MRD':8.9,'ARC':9.6}
HP2=1111
dps1={c:HP2/t for c,t in live1.items()}
def shape(c,L):
    # offline measured cumulative damage@15s ratios (work/e19/pacing/measure/pacing-table.tsv); proxies for unmeasured classes
    tbl={'THM':lambda L:(1080 if L<20 else 1188 if L<35 else 1034 if L<40 else 1222)/1080,
         'CNJ':lambda L:(840 if L<20 else 924 if L<40 else 1092)/840,
         'GLA':lambda L:1.0}
    proxy={'THM':'THM','CNJ':'CNJ','GLA':'GLA','PGL':'GLA','MRD':'GLA','ACN':'THM','ARC':'GLA'}
    return tbl[proxy[c]](L)
def dps(c,L): return dps1[c]*shape(c,L)
TMIN=10.8
def H(L):
    return int(round(TMIN*max(dps(c,L) for c in live1)/10.0))*10
Hs={L:H(L) for L in range(1,51)}
# monotone non-decreasing
m=0
for L in range(1,51): m=max(m,Hs[L]); Hs[L]=m
# level power g for damage gap multiplier
def mult(Lp,Lm): return min(20,max(0.15,g[min(Lp,50)]/g[min(Lm,50)]))
LV=[1,5,10,15,20,30,40,50]
kt={c:{L:Hs[L]/dps(c,L) for L in LV} for c in live1}
# EXP
s=local_excel.read_sheet(Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'),'ParamGrow',None)
orig={L:s.rows[L]['Column0'] for L in range(1,51)}
def K(L,K1=6,beta=0.4): return max(3,round(K1*(orig[L]/orig[1])**beta))
cycle_over=7.0
exp={L:round(100*L/K(L)) for L in range(1,51)}
tot_kills=sum(K(L) for L in range(1,51))
meank=sum(Hs[L]/ (sum(dps(c,L) for c in live1)/7) for L in range(1,51))/50
hours=sum(K(L)*(Hs[L]/(sum(dps(c,L) for c in live1)/7)+cycle_over) for L in range(1,51))/3600
cur_kills=sum(round(100*L/40+0.4999) if False else -(-100*L//40) for L in range(1,51))
cur_hours=sum(-(-100*L//40)*(Hs[L]/(sum(dps(c,L) for c in live1)/7)+cycle_over) for L in range(1,51))/3600
print('K total',tot_kills,'hours',round(hours,1),'current rule kills',cur_kills,'hours at v3 kill time',round(cur_hours,1))
# survival pulls (analytic, calibrated 0.86 against survival-pulls.tsv THM Lv10 n=3)
def loss(c,L,n,scale,k=None):
    k=k or Hs[L]/dps(c,L)
    strike=scale*(12+6.625*(L-1))
    return 0.86*strike*k*n*(n+1)/2/4.8/php(c,L)
surv={}
for c in live1:
    for L in LV:
        surv[f'{c}@{L}']={f'n{n}@{sc}':round(loss(c,L,n,sc),2) for n in (1,2,3) for sc in (0.6,0.4,0.3)}
json.dump(dict(base=base,g={L:round(g[L],3) for L in g},H=Hs,orig=orig,expPerKill=exp,K={L:K(L) for L in range(1,51)}),open(OUT/'hp-v3-tables.json','w'),indent=1)
# markdown fragments
def tab(rows,head): return '\n'.join(['| '+' | '.join(head)+' |','|'+'---|'*len(head)]+['| '+' | '.join(str(x) for x in r)+' |' for r in rows])
print(tab([[L,base[L],round(g[L],2),Hs[L],K(L),exp[L]] for L in range(1,51)],['L','obs base HP','g','HP v3','kills/lv','EXP/kill']))
print(tab([[c]+[f'{kt[c][L]:.1f}' for L in LV] for c in live1],['class']+[f'Lv{L}' for L in LV]))
print(tab([[c]+[f"{loss(c,L,2,0.6):.0%}/{loss(c,L,3,0.6):.0%}→{loss(c,L,2,0.4):.0%}/{loss(c,L,3,0.4):.0%}" for L in LV] for c in ('THM','CNJ','GLA','MRD')],['class (n2/n3 0.6→0.4)']+[f'Lv{L}' for L in LV]))
print('gap multipliers',[(a,b,round(mult(a,b),2)) for a,b in [(35,1),(50,1),(1,1),(1,5),(1,10),(10,15),(20,15)]])
print('Hrange',min(Hs.values()),max(Hs.values()))
