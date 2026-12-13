"""Offline replay, fresh TC evidence; no runtime registration."""
from pathlib import Path
import json,sys,shutil,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/'expansion-handoff'
sys.path.insert(0,str(HAND/'duty-batch'))
import verify as b
from verify import scope,read,driver
BASE='03223dbd'
scope.BASE=scope.full.BASE=BASE
src=HERE.parent/'69931-intro'
audit=b.module(src)
fresh=json.loads(json.dumps(audit.collect()))
assert fresh==read(src/'verified.json') and fresh['dispatch']=='OPEN'
q=fresh['quests']['69931']
raw=(audit.x.ARCH/q['raw']).read_bytes()
assert hashlib.sha256(raw).hexdigest()==q['sha256']
fs=audit.x.registered(raw)
for scene in (17,45):
    ops=audit.u.instructions(fs[f'OnScene{scene:05d}'])
    assert not any(op[3] in ('BindCharacter','CreateCharacter','PlayCutScene') for op in ops)
def actor(a):
    return {k:a[k] for k in ('npc','level','area','slot')}
def row(a,scene):
    cast=q.get('casts',{}).get(str(scene),dict(bindings=[],created=[],hidden=[]))
    return dict(target=actor(a),scene=scene,bound=[actor(dict(x,area=958)) for x in cast['bindings']],created=[x['npc'] for x in cast['created']],
                hidden=[])
records=[row(dict(q,npc=q['issuer']),q['acceptScene'])]
for c in q['contacts']:
    records.append(row(dict(c,npc=c['target'],area=958),c['sceneHint']))
assert q['guidance']['waitAction']==12 and q['duty']['entry']['cfc']==785
records.append(row(q['duty']['report'],q['duty']['report']['reward']['scene']))
q=fresh['quests']['69932']
records.append(row(dict(q,npc=q['issuer']),1))
sys.path.insert(0,str(WORK/'hw-base/67153-service'))
import walking
patch=walking.write_patch(HERE/'completion.patch','MoonGateJourney',(HERE/'MoonGateJourney.cs.in').read_text(encoding='utf8'))
stack=[WORK/p for p in read(HAND/'direct-start/verified.json')['patches']]+[patch]
def setup(tree):
    assert scope.extract(tree)==read(HAND/'duty-service/scope.json')
    entry,=[r for r in read(tree/driver.BOOK/'complete.json')['quests'] if r['questId']==69931]
    assert not entry['enabled'] and entry['requirements']['previous']==[69930]
    assert [s['type'] for s in entry['steps']]==['accept','talk','talk','unresolved','unresolved','unresolved','report']
    shutil.copyfile(WORK/'ew-base/70284-service/BeforeChain.cs.in',tree/'src/Reimagined.Runs/BeforeChain.cs')
    (tree/'observed.json').write_text(json.dumps(records),encoding='utf8')
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/'contact-settlement').extra())
print(result)
assert result['checks']==250 and result['denied']==214 and result['stages']==list(range(1,5))*2 and result["paid"]==[0,1]
record=dict(base=BASE,live=False,registered=False,synthetic=True,dispatch='OPEN',patches=[p.relative_to(WORK).as_posix() for p in stack],
            sha256=hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest(),result=result)
(HERE/'verified.json').write_bytes((json.dumps(record,indent=2)+'\n').encode())
