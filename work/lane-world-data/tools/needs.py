import sys,glob,json,collections
sys.path.insert(0,'D:/Download/remake/work/lane-world-data/tools')
from common import *
def have_index():
    have=collections.defaultdict(set)   # (territory)->base ids
    for f in glob.glob(str(ROOT/'data/original-client/npcs/*.json'))+glob.glob(str(OUT/'npcs/*.json'))+glob.glob(str(OUT/'npcs-additions/*.json')):
        d=jl(f)
        for n in d['npcs']: have[d['territory']].add(n['enpcBaseId'])
        for n in d.get('levelOnlyNpcs',[]): have[d['territory']].add(n['enpcBaseId'])
    return have
def collect():
    need=collections.OrderedDict()   # (base,territory)->info
    def add(src,base,terr,name,pos=None,lvl=None,q=None):
        if not base: return
        k=(base,terr); e=need.setdefault(k,dict(enpcBaseId=base,territory=terr,name=name,sources=set(),quests=set(),levelRow=lvl,position=pos))
        e['sources'].add(src); 
        if q: e['quests'].add(q)
    p=jl(ROOT/'work/lane-msq/out/msq-2.0-plan.json'); order=set(p['order'])
    def walk(o,q,src):
        if isinstance(o,dict):
            if o.get('kind')=='enpc' and 'id' in o and o.get('territory'): add(src,o['id'],o['territory'],o.get('name'),o.get('position'),o.get('levelRow'),q)
            for v in o.values(): walk(v,q,src)
        elif isinstance(o,list):
            for v in o: walk(v,q,src)
    for q in p['quests']:
        if q['questId'] in order: walk(q,q['questId'],'msq')
    for f in glob.glob(str(ROOT/'work/lane-jobquests/out/jobquests-*.json')):
        d=jl(f)
        def w2(o,q):
            if isinstance(o,dict):
                if 'enpcBaseId' in o and o.get('territoryId'): add('job:'+f.split('jobquests-')[1][:-5],o['enpcBaseId'],o['territoryId'],o.get('name'),o.get('position'),o.get('levelRow'),q)
                for v in o.values(): w2(v,q)
            elif isinstance(o,list):
                for v in o: w2(v,q)
        for q in d['quests']: w2(q,q['questId'])
    lv=jl(ROOT/'work/lane-leves/out/levemetes.json')
    for n in lv['levemetesReferencedByLeves']:
        for t in n['territories']:
            add('leve',n['enpcBaseId'],t['territory'],n['name'])
    return need
if __name__=='__main__':
    need=collect(); have=have_index()
    miss=[e for k,e in need.items() if e['enpcBaseId'] not in have[e['territory']]]
    print(len(need),len(miss))
    by=collections.Counter((e['territory'],tuple(sorted(s.split(':')[0] for s in e['sources']))) for e in miss)
    for k,v in sorted(by.items()): print(k,v)
    for e in miss[:60]: print(e['enpcBaseId'],e['territory'],e['name'],sorted(e['sources']),sorted(e['quests'])[:3],e['levelRow'],e['position'])
