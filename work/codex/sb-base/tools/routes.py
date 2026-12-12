"""Generate a per-expansion roadmap using only local TC EXD and the matching project quest projection."""
from pathlib import Path
import argparse,hashlib,json,re,sys
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
CODEX=ROOT/'work/codex'
DIRS={2:'sb-base',3:'shb-base',4:'ew-base',5:'dt-base'}
sys.path.insert(0,str(ROOT/'tools/store'))
from exdio import EXD,Exh,load_page,read_col
def scan(name,cols):
    h=Exh(name)
    for start,_ in h.pages:
        for key,_,_,_,body in load_page(name,start)[3]:
            yield key,[read_col(h,body,i) for i in cols]
def dump(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
def read(p):return json.loads(p.read_bytes())
def build(version):
    out=CODEX/DIRS[version]/'routes'
    out.mkdir(parents=True,exist_ok=True)
    tree=dict(scan('ScenarioTree',[4,6]))
    cfcs=dict(scan('ContentFinderCondition',[1,2,3,17,43,45]))
    named=dict(scan('ExVersion',[0]))
    rows=[]
    duty=[]
    excluded=[]
    allq=0
    jobs={}
    for f in sorted((ROOT/'data/story/jobquests').glob('*.json')):
        for r in read(f).get('chain',[]):jobs.setdefault(r['id'],[]).append(f.stem)
    jobRows=[]
    # Quest native expansion, three previous-quest columns, journal genre and fifty script pairs.
    for q,v in scan('Quest',[0,1,2,1514]+list(range(50,150))+[8,9,11,12]):
        name,script,ex,genre=v[:4]
        if ex!=version or not name:continue
        allq+=1
        if q in jobs:jobRows.append(dict(id=q,name=name,chains=jobs[q]))
        if q not in tree:continue
        image,order=tree[q]
        match=re.search(r'VER(\d{3})',image)
        if not match or int(match[1])>(version+2)*100+99 or int(match[1])<(version+2)*100:
            excluded.append(dict(id=q,name=name,image=image,reason='image-version-unresolved'));continue
        if version==5 and int(match[1])>730:
            excluded.append(dict(id=q,name=name,image=image,reason='after-7.3'));continue
        raw=read(ROOT/f'data/story/quests/quests/{q}.json')
        assert raw['name']==name and raw['nativeId']==script and raw['scenarioTree']['orderKey']==order and raw['scenarioTree']['imageKey']==image
        if raw['inMsq'] is not True:raise ValueError((q,'not MSQ'))
        req=raw['requirements']
        assert [x for x in v[-3:] if x]==[p['id'] for p in req['previousQuests']] and v[-4]==req['previousQuestJoin']
        rows.append(dict(id=q,name=name,nativeId=script,order=order,image=image,version=int(match[1]),journal=raw['journal']['genre'],genre=genre,level=req['classJobLevel'],branch=raw['scenarioTree']['branch'],previousJoin=req['previousQuestJoinMeaning'],previous=[p['id'] for p in req['previousQuests']]))
        links={k:arg for k,arg in zip(v[4:54],v[54:]) if k.startswith('INSTANCEDUNGEON')}
        for c in raw['content']['instanceContent']:
            field=c['instruction']
            z,typ,ic,l,n,ltype=cfcs[c['cfcId']]
            assert (z,typ,ic,l,n)==(c['territoryId'],1,c['instanceContentId'],c['levelRequired'],c['name'])
            assert links.pop(field)==ic
            duty.append(dict(quest=q,order=order,instruction=field,cfc=c['cfcId'],territory=z,instance=ic,name=n,type=ltype))
        if links:raise ValueError((q,links))
    rows.sort(key=lambda x:(x['order'],x['id']))
    ids={r['id'] for r in rows}
    seq={r['id']:r['order'] for r in rows}
    for r in rows:
        if any(p in ids and seq[p]>=r['order'] for p in r['previous']):raise ValueError(r)
    by=Counter(r['version'] for r in rows)
    summary=dict(expansion=named[version][0],msq=len(rows),sourceNamedQuests=allq,versions=dict(sorted(by.items())),duties=len(duty),uniqueCfc=len({r['cfc'] for r in duty}),internalEdges=sum(p in ids for r in rows for p in r['previous']),externalPrerequisites=sorted({p for r in rows for p in r['previous'] if p not in ids}),branchJoins=[r for r in rows if len(r['previous'])>1],first=rows[0],last=rows[-1],excluded=excluded,jobChainRows=len(jobRows),nativeHeaders={s:hashlib.sha256((EXD/(s+'.exh')).read_bytes()).hexdigest() for s in ('Quest','ScenarioTree','ContentFinderCondition','ExVersion')})
    for f,obj in [('main',rows),('duties',sorted(duty,key=lambda x:(x['order'],x['instruction']))),('job-quests',jobRows),('summary',summary)]:dump(out/(f+'.json'),obj)
    print(version,len(rows),len(duty),by,summary['externalPrerequisites'],len(excluded),str(rows[0])[:120])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('version',type=int,choices=DIRS)
    build(p.parse_args().version)
