import gzip,json,collections,sys
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
bb=local_excel.read_sheet(R,'BNpcBase',None)
P='work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/stats_monster_hp_context_groups_community.jsonl.gz'
F=set(range(128,157))|{180}
rows=[json.loads(l) for l in gzip.open(P,'rt',encoding='utf8')]
# modal base per level (loose)
cnt=collections.defaultdict(collections.Counter)
for r in rows:
    if r['fate_id']=='0' and int(r['territory_id']) in F and 1<=int(r['level'])<=50: cnt[int(r['level'])][int(r['observed_hp_max'])]+=1
base={}
prev=None
for L in range(1,51):
    c=cnt[L]; cand=[(n,v) for v,n in c.items() if prev is None or 0.9*prev<=v<=1.4*prev]
    base[L]=max(cand)[1] if cand else round(prev*1.04); prev=base[L]
def rk(v,L):
    r=v/base[L]; return 1 if r<1.5 else round(r)
byrank=collections.defaultdict(set)
for r in rows:
    if r['fate_id']=='0' and int(r['territory_id']) in F and 1<=int(r['level'])<=50:
        byrank[rk(int(r['observed_hp_max']),int(r['level']))].add((int(r['bnpc_base_id']),int(r['level'])))
cols=[c['name'] for c in bb.columns]
print(len(cols),[ (c['name'],c['type']) for c in bb.columns])
for k in sorted(byrank):
    if k in (1,2,5,9,10): 
        bases={b for b,_ in byrank[k]}
        print('rank',k,'n groups',len(byrank[k]),'bases',len(bases))
        for ci,c in enumerate(cols):
            vals=collections.Counter(bb.rows[b][c] for b in bases if b in bb.rows)
            print('  ',c,dict(vals.most_common(6)))
