"""Offline replay, fresh TC evidence; no runtime registration."""
from pathlib import Path
import json,sys,shutil,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/'expansion-handoff'
sys.path.insert(0,str(HAND/'duty-batch'))
import verify as b
from verify import scope,read,driver
BASE='a5fc1f64'
scope.BASE=scope.full.BASE=BASE
import runpy
src=HERE.parent/'70415-contact'
evidence=json.loads(json.dumps(b.module(src).extract()))
assert evidence==read(src/'verified.json')
m=runpy.run_path(str(WORK/'ew-base/70000-follow/verify.py'))
def decode(n):
    row=read(HAND/'objective-args/sources.json')[str(n)]
    buf=(m['c'].branch.ARCHIVE/row['raw']).read_bytes()
    assert hashlib.sha256(buf).hexdigest()==row['sha256']
    return m['registered'](buf)
ops=decode(70415)
after=decode(70416)
native=m['src'].native
quests=native('Quest',{70415,70416})
q=quests[70415]
assert [q[x] for x in ['IssuerStart','IssuerLocation','PreviousQuest[0]','ClassJobLevel[0]','GilReward']]==[1046762,10313816,70414,91,3000]
assert [quests[70416][x] for x in ['IssuerStart','IssuerLocation','PreviousQuest[0]','ClassJobLevel[0]']]==[1046785,10314700,70415,92]
assert ops['OnScene00001'][43][3]=='QuestAccepted' and after['OnScene00001'][249][3]=='QuestAccepted'
tab=m['src'].params(q,'QuestParams',50,'ScriptArg')
def args(fn,table,scene,method):
    ls=fn[f'OnScene{scene:05}']
    return [table[ls[j+1][3]] for j,r in enumerate(ls) if r[3]==method]
assert args(ops,tab,3,'CreateCharacter')==[1047302,1045158]
assert [args(ops,tab,i,'PlayCutScene') for i in (6,20,24)]==[[3285],[3286,3287],[3288,3289]]
levels=native('Level',{10313816,10314350,10314351,10276848,10314674,10756728,10314701,*range(10314691,10314701)},{'Type','Territory','Object'})
assert levels[10314701]==dict(Type=51,Territory=1188,Object=0)
casts=[]
for n,scene,slots in [(70415,3,[1,2]),(70415,5,[8]),(70415,23,[22,23,24,25]),(70415,29,[27,28,29,30]),(70416,1,[3,2,0,1])]:
    t=quests[n]
    ids=args(ops if n==70415 else after,m['src'].params(t,'QuestParams',50,'ScriptArg'),scene,'BindCharacter')
    bound=[]
    for slot,key in zip(slots,ids,strict=True):
        npc=t[f'QuestListenerParams[{slot}].Listener']
        assert levels[key]['Type']==8 and levels[key]['Object']==npc
        bound.append([npc,key,levels[key]['Territory'],slot])
    casts.append(bound)
sys.path.insert(0,str(WORK/'hw-base/67153-service'))
import walking
patch=walking.write_patch(HERE/'pier.patch','PierJourney',(HERE/'PierJourney.cs.in').read_text(encoding='utf8'))
stack=[WORK/p for p in read(HAND/'direct-start/verified.json')['patches']]+[patch]
import subprocess
def reviewed_catalog(tree):
    import shutil
    from hashlib import sha256
    stable=scope.full.stable
    temp=tree/"book"
    temp.mkdir()
    shutil.copyfile(stable.HERE/"stable.patch",tree/"stable.patch")
    stable.HERE=tree
    shared=stable.isolate(temp)
    full=shared.module("full",HAND/"full-named-catalog/verify.py")
    assert full.common is shared
    def compose(ref,name):
        full.BASE=ref
        dst=tree/name
        dst.mkdir()
        book,_,_,report=full.compose(dst)
        return shared.read(book/"catalog.json"),report["sha256"]
    old,original=compose("052d98a7","reviewed")
    assert original in {read(HAND/"multi-talk-audit/verified.json")["fullDigest"],"cb11a72a78e3f95847b7f8e4a7a8a060652ea86fe7dd6581dd216cd0be22dffc"}
    rows,current=compose(BASE,"whole")
    def playable(ref):
        return json.loads(subprocess.check_output(["git","show",ref+":data/original-client/quests/playable.json"],cwd=WORK))
    a,c=playable("052d98a7"),playable(BASE)
    extra=c["quests"][len(a["quests"]):]
    assert [x["questId"] for x in extra]==[66284,66086]
    assert dict(c,quests=c["quests"][:-2])==a
    replaced={x["questId"]:x for x in extra}
    assert len(rows["quests"])==5239 and rows["registered"] is False
    diff=[x["questId"] for x,y in zip(old["quests"],rows["quests"],strict=True) if x!=y]
    print("catalog diff",diff,original,current,flush=True)
    assert set(diff)==set(replaced)
    assert dict(old,quests=[replaced.get(x["questId"],x) for x in old["quests"]])==rows
    (tree/driver.BOOK).mkdir(exist_ok=True,parents=True)
    shared.write(tree/driver.BOOK/"complete.json",rows)
    (HERE/"catalog-check.json").write_text(json.dumps(dict(source="052d98a7",base=BASE,original=original,current=current,changed=diff,unchanged=5239-len(diff)),indent=1)+"\n",encoding="utf8")
scope.full.catalog=reviewed_catalog

def setup(tree):
    assert scope.extract(tree)==read(HAND/'duty-service/scope.json')
    shutil.copyfile(WORK/'ew-base/70284-service/BeforeChain.cs.in',tree/'src/Reimagined.Runs/BeforeChain.cs')
    (tree/'casts.json').write_text(json.dumps(casts),encoding='utf8')
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/'contact-settlement').extra())
print(result)
assert result['paths']==[22] and result['denied']>=65
record=dict(base=BASE,live=False,registered=False,synthetic=True,dispatch='OPEN',casts=casts,
            patches=[p.relative_to(WORK).as_posix() for p in stack],
            sha256=hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest(),result=result)
(HERE/'verified.json').write_bytes((json.dumps(record,indent=2)+'\n').encode())
