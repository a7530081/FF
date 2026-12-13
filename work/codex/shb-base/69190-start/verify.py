"""Offline replay, fresh TC evidence; no runtime registration."""
from pathlib import Path
import json,sys,shutil,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/'expansion-handoff'
sys.path.insert(0,str(HAND/'duty-batch'))
import verify as b
from verify import scope,read,driver
BASE='f7e8b8ba'
scope.BASE=scope.full.BASE=BASE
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

sys.path.insert(0,str(WORK/'hw-base/67153-service'))
import walking
patch=walking.write_patch(HERE/'stars.patch','StarsJourney',(HERE/'StarsJourney.cs.in').read_text(encoding='utf8'))
import difflib,tempfile
prior=WORK/'ew-base/70213-service'
stack=[WORK/p for p in read(prior/'verified.json')['patches']]
stack.extend([HAND/'duty-admission/admission.patch',HAND/'duty-paired-evidence/paired-objective.patch',
              WORK/'shb-base/69190-observatory/observatory.patch'])
guard=HERE/'stars-guard.patch'
# Compose only the five guarded sources under this proposal, without using the main index.
changes=[]
with tempfile.TemporaryDirectory(dir=HERE) as tmp:
    root=Path(tmp)
    target=root/'src/Reimagined.Runs'
    target.mkdir(parents=True)
    name='src/Reimagined.Runs/RunService.Quests.cs'
    (root/name).write_bytes(subprocess.check_output(['git','show',BASE+':'+name],cwd=WORK))
    for file in stack:
        if file.name.endswith('-guard.patch') or file.name in ('duty-service.patch','objective-win.patch','admission.patch','paired-objective.patch'):
            subprocess.run(['git','apply','--directory='+root.relative_to(WORK.parents[1]).as_posix(),'--whitespace=error-all','-'],input=file.read_text(encoding='utf8').encode(),check=True,cwd=WORK.parents[1])
    for file in sorted(target.glob('*.cs')):
        path=file.relative_to(root).as_posix()
        old=file.read_text(encoding='utf8')
        new=old
        if path==name:
            for op in ('accept','talk'):
                anchor='        golbezEnabled && questId==70213'
                start=new.index(anchor,new.index('public QuestOutcome Quest'+op.title()+'('))
                new=new[:start]+f'        starsEnabled && questId==69190 ? Refuse("{op}",questId,"stars-proof-required") :\n'+new[start:]
            anchor='        if (golbezEnabled && questId==70213)'
            new=new.replace(anchor,'        if (starsEnabled && questId==69190) return Refuse("complete",questId,"stars-proof-required");\n'+anchor)
        else:
            paired=file.stem in ('PairedAdmission','PairedObjective')
            anchor='        if(!enabled || pairedHost is null)return S.Refused("paired-' if paired else '        if(!enabled) return StoryDuty.Refused("off");'
            assert new.count(anchor)==1,file
            new=new.replace(anchor,'        if(starsEnabled && active?.Quest==69190)return StoryDuty.Refused("stars-proof-required");\n'+anchor)
        assert new!=old
        changes.append(f'diff --git a/{path} b/{path}\n'+''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+path,'b/'+path,n=1)))
assert len(changes)==5
guard.write_bytes(''.join(changes).replace('\n \n','\n\n').encode())
stack.extend([guard,patch])
def setup(tree):
    assert scope.extract(tree)==read(HAND/'duty-service/scope.json')
    shutil.copyfile(WORK/'ew-base/70284-service/BeforeChain.cs.in',tree/'src/Reimagined.Runs/BeforeChain.cs')
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/'contact-settlement').extra())
print(result)
assert result['routes']==6 and result['held']==[9]*6 and result['denied']>150
record=dict(base=BASE,live=False,registered=False,synthetic=True,dispatch='OPEN',secondVictory='OPEN',
    patches=[p.relative_to(WORK).as_posix() for p in stack],guardSha256=hashlib.sha256(guard.read_bytes()).hexdigest(),
    sha256=hashlib.sha256(patch.read_bytes()).hexdigest(),result=result)
(HERE/'verified.json').write_bytes((json.dumps(record,indent=2)+'\n').encode())
