"""Offline replay, fresh TC evidence; no runtime registration."""
from pathlib import Path
import json,sys,shutil,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/'expansion-handoff'
sys.path.insert(0,str(HAND/'duty-batch'))
import verify as b
from verify import scope,read,driver
BASE='d1f78b00'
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
patch=walking.write_patch(HERE/'golbez.patch','GolbezJourney',(HERE/'GolbezJourney.cs.in').read_text(encoding='utf8'))
import difflib
out=WORK/"ew-base/outpost-proof"
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (OutpostProofManaged(questId)) return Refuse("'+action+'",questId,"outpostproof-proof-required");\n'+anchor)
for op,ids in (("Accept","69934 or 69935"),("Talk","69934")):
    header=f'    public QuestOutcome Quest{op}(Operation operation, int questId, int npc) => '
    assert new.count(header)==1
    new=new.replace(header,header.rstrip()+f'''
        heroEnabled && questId is {ids}
            ? Refuse("{op.lower()}",questId,"hero-proof-required")
            : HeroChecked{op}(operation,questId,npc);

    private QuestOutcome HeroChecked{op}(Operation operation, int questId, int npc) => ''')
anchor='        if (OutpostProofManaged(questId)) return Refuse("complete"'
assert new.count(anchor)==1
new=new.replace(anchor,'        if (heroEnabled && questId==69934) return Refuse("complete",questId,"hero-proof-required");\n'+anchor)
previous=WORK/"ew-base/69934-service"
old=new
new=old.replace('        heroEnabled && questId is 69934','        birdEnabled && questId==69973 || heroEnabled && questId is 69934')
new=new.replace('questId,"hero-proof-required")','questId,questId==69973?"bird-proof-required":"hero-proof-required")')
assert new.count("birdEnabled")==2
anchor='        if (heroEnabled && questId==69934) return Refuse("complete"'
assert new.count(anchor)==1
new=new.replace(anchor,'        if (birdEnabled && questId==69973) return Refuse("complete",questId,"bird-proof-required");\n'+anchor)
previous=WORK/"ew-base/69973-service"
old=new
new=old.replace('        birdEnabled && questId==69973','        childrenEnabled && questId==69985 || birdEnabled && questId==69973')
new=new.replace('questId,questId==69973?', 'questId,questId==69985?"children-proof-required":questId==69973?')
assert new.count("childrenEnabled")==2
anchor='        if (birdEnabled && questId==69973) return Refuse("complete"'
assert new.count(anchor)==1
new=new.replace(anchor,'        if (childrenEnabled && questId==69985) return Refuse("complete",questId,"children-proof-required");\n'+anchor)
previous=WORK/"ew-base/69985-service"
old=new
new=old.replace('        childrenEnabled && questId==69985','        golbezEnabled && questId==70213 || childrenEnabled && questId==69985')
new=new.replace('questId,questId==69985?', 'questId,questId==70213?"golbez-proof-required":questId==69985?')
assert new.count("golbezEnabled")==2
anchor='        if (childrenEnabled && questId==69985) return Refuse("complete"'
assert new.count(anchor)==1
new=new.replace(anchor,'        if (golbezEnabled && questId==70213) return Refuse("complete",questId,"golbez-proof-required");\n'+anchor)
supply=WORK/'ew-base/supplies-proof'
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (OutpostProofManaged(questId)) return Refuse("'+action+'",questId,"outpostproof-proof-required");'
    assert new.count(anchor)==1
    new=new.replace(anchor,anchor+'\n'+anchor.replace('Outpost','Supplies').replace('outpostproof','suppliesproof'))
guard=HERE/'golbez-guard.patch'
guard.write_bytes((f'diff --git a/{path} b/{path}\n'+''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+path,'b/'+path,n=1))).replace('\n \n','\n\n').encode())
stack=[WORK/p for p in read(previous/'verified.json')['patches']]
later=HAND/'fifteen-talks'
stack.extend([later/'latertalk.patch',supply/'pay.patch',supply/'suppliesproof.patch',guard,patch])
def setup(tree):
    plans=[p for p in read(later/'verified.json')['plans'] if p['Id']==70214]
    assert len(plans)==1 and plans[0]['Prior']==70213
    (tree/'talk.json').write_bytes(json.dumps(plans[0]).encode())
    (tree/'suppliesproof.json').write_bytes(json.dumps(read(supply/'verified.json')['proof']).encode())
    assert scope.extract(tree)==read(HAND/'duty-service/scope.json')
    shutil.copyfile(WORK/'ew-base/70284-service/BeforeChain.cs.in',tree/'src/Reimagined.Runs/BeforeChain.cs')
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/'contact-settlement').extra())
print(result)
assert result['paid']==300 and result['first']==60 and result['last']==75 and result['denied']>5000
record=dict(base=BASE,live=False,registered=False,synthetic=True,dispatch='OPEN',patches=[p.relative_to(WORK).as_posix() for p in stack],
            guardSha256=hashlib.sha256(guard.read_bytes()).hexdigest(),sha256=hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest(),result=result)
(HERE/'verified.json').write_bytes((json.dumps(record,indent=2)+'\n').encode())
