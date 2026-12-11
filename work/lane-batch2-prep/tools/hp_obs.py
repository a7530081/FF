import gzip,json,statistics as st,collections,sys
P='work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/stats_monster_hp_context_groups_community.jsonl.gz'
rows=[json.loads(l) for l in gzip.open(P,'rt',encoding='utf8')]
by=collections.defaultdict(list)
for r in rows:
    if r['fate_id']!='0': continue
    L=int(r['level']); 
    if not 1<=L<=50: continue
    t=int(r['territory_id'])
    if t>=400: continue   # ARR open fields / cities only (<400 are ARR zones)
    hp=int(r['observed_hp_max'])
    by[L].append((hp,r['bnpc_name_id'],t))
out={}
for L in range(1,51):
    v=sorted(h for h,_,_ in by[L])
    if not v: out[L]=None; continue
    out[L]=dict(n=len(v),min=v[0],p25=v[len(v)//4],med=int(st.median(v)),p75=v[3*len(v)//4],p90=v[int(len(v)*.9)],max=v[-1])
json.dump(out,open('work/lane-batch2-prep/out/hp-obs-by-level.json','w'),indent=1)
for L in (1,2,3,5,8,10,15,20,25,30,35,40,45,50): print(L,out[L])
print([L for L in out if out[L] is None])
