"""Aggregate Mappy-lineage HP observations by level. args: hp_obs.jsonl.gz spawnsdir out.json"""
import gzip,json,sys,glob,statistics as S,collections
from pathlib import Path
obs,spawns,out=sys.argv[1],Path(sys.argv[2]),sys.argv[3]
fields=set()
for f in glob.glob(str(spawns/'[0-9]*.json')):
    fields.add(int(Path(f).stem))
by=collections.defaultdict(list);byf=collections.defaultdict(list)
n=0
with gzip.open(obs,'rt',encoding='utf-8') as fh:
    for l in fh:
        r=json.loads(l);n+=1
        try: lv=int(r['level']);hp=int(r['observed_max_hp']);fate=int(r['fate_id'] or 0)
        except: continue
        if lv>50 or hp<=0: continue
        by[lv].append((hp,fate,int(r['territory_id']),r['bnpc_base_id'],r['bnpc_name_id']))
def summ(v):
    h=sorted(x[0] for x in v)
    q=lambda p:h[min(len(h)-1,int(p*(len(h)-1)+0.5))]
    return {'n':len(h),'min':h[0],'p25':q(.25),'median':h[len(h)//2],'p75':q(.75),'max':h[-1],'mode':collections.Counter(h).most_common(1)[0][0]}
res={}
for lv in sorted(by):
    v=by[lv]
    res[lv]={'all':summ(v),'nonFate':summ([x for x in v if x[1]==0] or v),'projectFieldTerritories':summ([x for x in v if x[2] in fields and x[1]==0] or v) if any(x[2] in fields and x[1]==0 for x in v) else None}
json.dump({'rowsRead':n,'tier':'community Mappy observation (same lineage as project table; NOT Gamer Escape, not independent)','byLevel':res},open(out,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
for lv in (1,5,10,15,20,25,30,35,40,45,50):
    if lv in res: print(lv,res[lv]['nonFate'],res[lv]['projectFieldTerritories'])
