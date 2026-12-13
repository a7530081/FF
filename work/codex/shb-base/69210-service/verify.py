"""Offline replay, fresh TC evidence; no runtime registration."""
from pathlib import Path
import json,sys,shutil,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/'expansion-handoff'
sys.path.insert(0,str(HAND/'duty-batch'))
import verify as b
from verify import scope,read,driver
BASE='234f34c5'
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
patch=walking.write_patch(HERE/'hermit.patch','HermitJourney',(HERE/'HermitJourney.cs.in').read_text(encoding='utf8'))
stack=[WORK/p for p in read(HAND/'seven-reports/verified.json')['patches']]+[patch]
def setup(tree):
    assert scope.extract(tree)==read(HAND/'duty-service/scope.json')
    seed=(WORK/'ew-base/70284-service/BeforeChain.cs.in').read_text(encoding='utf8')
    seed=seed.replace('int level)','int level,bool extra)').replace('prior,level}', 'prior,level,extra}').replace('log.Completed.Add(prior);','log.Completed.Add(prior); if(extra)log.Completed.Add(68784);')
    (tree/'src/Reimagined.Runs/BeforeChain.cs').write_text(seed,encoding='utf8')
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/'contact-settlement').extra())
print(result)
assert result["denied"]>=60 and result["wins"]==result["returned"]==result["following"]==result["paid"]==2
record=dict(base=BASE,live=False,registered=False,synthetic=True,dispatch='OPEN',patches=[p.relative_to(WORK).as_posix() for p in stack],
            sha256=hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest(),result=result)
(HERE/'verified.json').write_bytes((json.dumps(record,indent=2)+'\n').encode())
