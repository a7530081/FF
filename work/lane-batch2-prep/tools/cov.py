import json,glob,os,collections
def load(p): return json.load(open(p,encoding='utf8'))
plan=load('work/lane-msq/out/msq-2.0-plan.json'); byid={q['questId']:q for q in plan['quests']}
jq=[]
for f in sorted(glob.glob('work/lane-jobquests/out/jobquests-*.json')): jq+=load(f)['quests']
l1=[q for q in jq if q['level']<=1]
msq=[]
for c in ('limsa','gridania','uldah'): msq+=plan['cityRoutes'][c][:10]
msqids=list(dict.fromkeys(msq)); print(len(msqids),'msq ids; l1',len(l1))
def idx(globpat,key=lambda d:d['territory']):
    out=collections.defaultdict(dict)
    for f in glob.glob(globpat):
        d=load(f)
        for n in d['npcs']: out[d['territory']][(n['enpcBaseId'])]=out[d['territory']].get(n['enpcBaseId'],0)+1
    return out
A=idx('data/original-client/npcs/*.json'); B=idx('work/lane-world-data/out/npcs/*.json'); C=idx('work/lane-world-data/out/npcs-additions/*.json')
need=set()
for qid in msqids:
    q=byid[qid]
    refs=[q['issuer'],q['receiver']]+[t for s in q['steps'] for t in s['targets']]
    for r in refs:
        if r and r.get('kind')=='enpc': need.add((r['territory'],r['id'],r['name']))
for q in l1:
    refs=[q['issuer'],q['receiver']]+[t for s in q['steps'] for t in s.get('targetEnpc',[])]
    for r in refs:
        if r and r.get('enpcBaseId'): need.add((r['territoryId'],r['enpcBaseId'],r['name']))
miss=[]
for t,i,n in sorted(need):
    where=''.join(k for k,S in (('A',A),('B',B),('C',C)) if i in S.get(t,{}))
    if 'A' not in where: miss.append((t,i,n,where))
print(len(need),'refs; not in data:',len(miss))
for m in miss: print(m)
