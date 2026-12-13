"""Offline replay, fresh TC evidence; no runtime registration."""
from pathlib import Path
import json,sys,shutil,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/'expansion-handoff'
sys.path.insert(0,str(HAND/'duty-batch'))
import verify as b
from verify import scope,read,driver
BASE='dffcfbff'
scope.BASE=scope.full.BASE=BASE
src=HERE.parent/'70272-intro'
fresh=json.loads(json.dumps(b.module(src).collect()))
assert fresh==read(src/'verified.json') and fresh['dispatch']=='OPEN'
q=fresh['quests']['70272']
def actor(a):
    return {k:a[k] for k in ('npc','level','area','slot')}
def row(a,scene):
    cast=q['cast'].get(str(scene),dict(bindings=[],created=[],hidden=[]))
    return dict(target=actor(a),scene=scene,bound=list(map(actor,cast['bindings'])),created=cast['created'],
                hidden=[i['instance'] for i in cast['hidden']])
records=[row(dict(q,npc=q['issuer']),q['acceptScene'])]
for c in q['contacts']:
    records.append(row(c,28 if c['stage']==6 else c['sceneHint']))
assert q['duty']['movies']=={'11':3051,'28':3052,'38':3053}
assert q['contacts'][4]['marker']==9842563 and q['duty']['openScene']==29
records.append(row(dict(npc=1045420,level=9837549,area=962,slot=35),39))
q=fresh['quests']['70273']
records.append(row(dict(q,npc=q['issuer']),1))
sys.path.insert(0,str(WORK/'hw-base/67153-service'))
import walking
patch=walking.write_patch(HERE/'completion.patch','DoorCompletion',(HERE/'DoorCompletion.cs.in').read_text(encoding='utf8'))
stack=[WORK/p for p in read(HERE.parent/'70272-service/verified.json')['patches']]+[patch]
def setup(tree):
    assert scope.extract(tree)==read(HAND/'duty-service/scope.json')
    entry,=[r for r in read(tree/driver.BOOK/'complete.json')['quests'] if r['questId']==70272]
    assert not entry['enabled'] and entry['requirements']['previous']==[70271]
    assert [s['type'] for s in entry['steps']]==['accept','talk','unresolved','talk','talk','unresolved','talk','unresolved','unresolved','report']
    shutil.copyfile(WORK/'ew-base/70284-service/BeforeChain.cs.in',tree/'src/Reimagined.Runs/BeforeChain.cs')
    (tree/'observed.json').write_text(json.dumps(records),encoding='utf8')
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/'contact-settlement').extra())
print(result)
assert result['denied']>=100 and result['stages']==list(range(1,8))*4 and result["paid"]==[33917,33921,33928,33929]
record=dict(base=BASE,live=False,registered=False,synthetic=True,dispatch='OPEN',patches=[p.relative_to(WORK).as_posix() for p in stack],
            sha256=hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest(),result=result)
(HERE/'verified.json').write_bytes((json.dumps(record,indent=2)+'\n').encode())
