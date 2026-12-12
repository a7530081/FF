from pathlib import Path
import json
import sys
import runpy
from tempfile import TemporaryDirectory
import subprocess
HERE=Path(__file__).resolve().parent
HW=HERE.parent
ROOT=HW.parents[2]
def read(path):return json.loads(path.read_bytes())
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def add(path,txt):
    lines=txt.splitlines()
    return f'diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(lines)} @@\n'+''.join('+'+s+'\n' for s in lines)
def main():
    jobs=[]
    for tag in ('MCH','DRK','AST'):
        detail=read(ROOT/f'data/story/jobquests/{tag}.json')
        j=detail['classJob'];unlock=j['unlockQuestId']
        chain=[r for r in read(HW/'routes/jobs.json') if tag in r['jobFiles']]
        rows=[]
        for r in chain:
            q=read(ROOT/f"data/story/quests/quests/{r['id']}.json")
            req=q['requirements']
            rows.append(dict(id=q['id'],name=q['name'],level=req['classJobLevel'],previous=[p['id'] for p in req['previousQuests']],join=req['previousQuestJoinMeaning'],
                        issuer=q['issuer']['id'],receiver=q['target']['id'],category=req['classJobCategory'],rewardItems=q['rewards']['items']))
        by={r['id']:r for r in rows}
        assert j['soulCrystalItemId'] in {i['itemId'] for i in by[unlock]['rewardItems']}
        jobs.append(dict(enabled=False,job=j['id'],abbr=tag,name=j['name'],unlockQuest=unlock,crystal=j['soulCrystalItemId'],previous=by[unlock]['previous'],chain=rows))
    flight=[dict(enabled=False,**r) for r in read(HW/'flight.json')['territories']]
    systems={}
    for q in read(HW/'routes/side.json'):
        if q['journal'] in ('各族盟友：蒼天之章','日常任務','聖靈武器','死者宮殿','亞歷山大','上古眾神','瑪哈之影','重建伊修加爾德：劇情任務','重建伊修加爾德：支線任務'):
            systems.setdefault(q['journal'],[]).append(dict(id=q['id'],name=q['name'],previous=[p['id'] for p in q['previous']]))
    save(HERE/'systems-index.json',systems)
    payload=dict(jobs=jobs,flight=flight)
    target='tools/hw-jobs-and-flight/'
    patch=HERE/'jobs-flight.patch'
    patch.write_text(add(target+'rules.py',(HERE/'rules.py').read_text(encoding='utf-8-sig'))+add(target+'catalog.json',json.dumps(payload,ensure_ascii=False,indent=1)),encoding='utf-8',newline='\n')
    G=['git','-c','safe.directory='+ROOT.as_posix()]
    with TemporaryDirectory(dir=HERE) as tmp:
        repo=Path(tmp)/'private'
        subprocess.run(G+['clone','--quiet','--shared','--no-checkout',ROOT,repo],check=True)
        git=G+['-C',str(repo)]
        base=subprocess.check_output(git+['rev-parse',sys.argv[1]]).decode().strip()
        subprocess.run(git+['read-tree',base],check=True);subprocess.run(git+['apply','--cached',patch],check=True)
        code=subprocess.check_output(git+['show',':'+target+'rules.py'])
        cat=json.loads(subprocess.check_output(git+['show',':'+target+'catalog.json']))
        m={};exec(compile(code,'<HW isolated rules>','exec'),m)
        for r in cat['jobs']:
            q=r['unlockQuest']; done={q,*r['previous']};g=m['grant_job']
            assert g(r,q,done,set()) is None
            r['enabled']=True
            assert g(r,q,done,set())==(r['job'],r['crystal']) and g(r,q,done,{r['job']}) is None
            assert g(r,q,done-{q},set()) is None and g(r,q,set([q]),set()) is None
        for r in cat['flight']:
            tid=r['territory']; fly=m['may_fly'];collect=m['ground_current']
            a={s['id'] for s in r['slots'] if s['kind']=='ground'}
            q={s['questId'] for s in r['slots'] if s['kind']=='quest'}
            assert not fly(r,tid,q,a)
            r['enabled']=True
            assert fly(r,tid,q,a) and not fly(r,tid+1000,q,a)
            for id in a:assert not fly(r,tid,q,a-{id})
            for id in q:assert not fly(r,tid,q-{id},a)
            for s in r['slots']:
                if s['kind']=='ground':
                    assert collect(r,tid,s['eObjId'],s['levelId'],set())==s['id']
                    assert collect(r,tid,s['eObjId'],s['levelId']+10000,set()) is None and collect(r,tid,s['eObjId'],s['levelId'],a) is None
    result=dict(base=base,jobs={j['abbr']:len(j['chain']) for j in jobs},flightSets=len(flight),sideCategories={k:len(v) for k,v in systems.items()})
    save(HERE/'verified.json',result);print(result)
if __name__=='__main__':main()
