"""Offline replay, fresh TC evidence; no runtime registration."""
from pathlib import Path
import json,sys,shutil,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/'expansion-handoff'
sys.path.insert(0,str(HAND/'duty-batch'))
import verify as b
from verify import scope,read,driver
BASE='b665388c'
scope.BASE=scope.full.BASE=BASE
import tempfile,runpy
src=HERE.parent/'67176-contact'
audit=b.module(src)
with tempfile.TemporaryDirectory(dir=HERE) as tmp:
    audit.HERE=Path(tmp)
    audit.main()
    assert read(Path(tmp)/'verified.json')==read(src/'verified.json')
m=runpy.run_path(str(WORK/'ew-base/70000-follow/verify.py'))
def decoded(n):
    meta=read(HAND/'objective-args/sources.json')[str(n)]
    data=(audit.archive/meta['raw']).read_bytes()
    assert hashlib.sha256(data).hexdigest()==meta['sha256']
    return m['registered'](data)
ops=decoded(67176)
after=decoded(67177)
quests=audit.u.native('Quest',{67176,67177})
q=quests[67176]
t=audit.u.params(q,'QuestParams',50,'ScriptArg')
locs=[t[f'LOC_ACTOR{i}'] for i in range(7)]
levels=audit.u.native('Level',set(locs+[5852706,10181226]),{'Object','Type','Territory'})
assert locs==[5864726,5864729,5864731,5864732,5864734,5864735,5864736]
assert levels[10181226]==dict(Object=0,Type=51,Territory=419)
assert q['TodoParams[3].ToDoLocation[0]']==10181226
assert q['IssuerLocation']==locs[4] and q['TodoParams[0].ToDoLocation[0]']==locs[2]
for i,l in enumerate(locs):
    assert levels[l]==dict(Object=1012776+i,Type=8,Territory=418)
assert (q['GilReward'],q['ClassJobLevel[0]'],q['PreviousQuest[0]'])==(5000,57,67175)
assert ops['OnScene00000'][3][3]=='QuestOffer' and ops['OnScene00001'][536][3]=='QuestAccepted'
def bound(scene,slot):
    a=ops[f'OnScene{scene:05}']
    result=[]
    for pc,op in enumerate(a):
        if op[3]!='BindCharacter':continue
        l=t[a[pc+1][3]]
        npc=levels[l]['Object']
        assert q[f'QuestListenerParams[{slot}].Listener']==npc
        result.append([npc,l,418,slot])
        slot+=1
    return result
casts=[bound(1,0),bound(8,7)]
assert [len(x) for x in casts]==[6,6]
assert ops['OnScene00019'][3][3]=='CUT_SCENE_N_01' and ops['OnScene00023'][3][3]=='CUT_SCENE_N_02'
assert (t['CUT_SCENE_N_01'],t['CUT_SCENE_N_02'])==(856,857)
n=quests[67177]
assert n['TodoParams[0].ToDoCompleteSeq']==255 and n['TodoParams[0].ToDoLocation[0]']==5861241
assert (n['PreviousQuest[0]'],n['IssuerStart'],n['IssuerLocation'],n['QuestListenerParams[0].Listener'])==(67176,1013227,5865011,1012580)
assert audit.u.params(n,'QuestParams',50,'ScriptArg')['LOC_ACTOR0']==5852706
assert levels[5852706]==dict(Object=1012580,Type=8,Territory=419)
assert after['OnScene00000'][3][3]=='QuestOffer' and after['OnScene00001'][81][3]=='QuestAccepted'
assert after['OnScene00001'][1][3]=='LOC_ACTOR0'
sys.path.insert(0,str(WORK/'hw-base/67153-service'))
import walking
patch=walking.write_patch(HERE/'ally.patch','AllyJourney',(HERE/'AllyJourney.cs.in').read_text(encoding='utf8'))
stack=[WORK/p for p in read(HAND/'direct-start/verified.json')['patches']]+[patch]
def setup(tree):
    assert scope.extract(tree)==read(HAND/'duty-service/scope.json')
    book={r['questId']:r for r in read(tree/driver.BOOK/'complete.json')['quests']}
    assert [(r['seq'],r['type']) for r in book[67177]['steps']]==[(0,'accept'),(255,'report')]
    shutil.copyfile(WORK/'ew-base/70284-service/BeforeChain.cs.in',tree/'src/Reimagined.Runs/BeforeChain.cs')
    (tree/'casts.json').write_text(json.dumps(casts),encoding='utf8')
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/'contact-settlement').extra())
print(result)
assert result['paths']==[21,24] and result['denied']>=90
record=dict(base=BASE,live=False,registered=False,synthetic=True,dispatch='OPEN',casts=casts,
            patches=[p.relative_to(WORK).as_posix() for p in stack],
            sha256=hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest(),result=result)
(HERE/'verified.json').write_bytes((json.dumps(record,indent=2)+'\n').encode())
