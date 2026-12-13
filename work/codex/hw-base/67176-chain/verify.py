"""Use existing probes in a single unregistered isolated service. No stage injection after 67175."""
from pathlib import Path
from hashlib import sha256
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/'expansion-handoff'
sys.path.insert(0,str(HAND/'duty-batch'))
import verify as b
from verify import scope,read,driver
BASE='447d8e6e'
scope.BASE=scope.full.BASE=BASE
a=HERE.parent/'67176-service'
z=HERE.parent/'67177-service'
before=read(a/'verified.json')
after=read(z/'verified.json')
assert before['patches'][:-1]==after['patches'][:-1]
stack=[WORK/p for p in before['patches']+[after['patches'][-1]]]
assert len(stack)==len(set(stack))==11
def source(path):return path.read_text(encoding='utf8')
def digest(path):return sha256(source(path).encode()).hexdigest()
assert digest(stack[-2])==before['sha256']
def once(text,anchor,replacement):
    assert text.count(anchor)==1,anchor
    return text.replace(anchor,replacement)
first=source(a/'Probe.cs')
follow=source(z/'Probe.cs')
head,tail=first.split('foreach(int scene in new[]{21,24}){')
tail=tail.split('Console.WriteLine(')[0].rstrip()
assert tail.endswith('}')
tail=once(tail[:-1],'$"ally-{scene}.json"','file')
prefix=follow.split('    R.RouteLedger? host=null;')[1].split('    long start;')[0]
prefix=once(prefix,'$"change67177-{i}.json"','file')
body=follow.split('    foreach(bool a in new[]{true,false}){')[1].split('Console.WriteLine(')[0].rstrip()
assert body.endswith('}')
body=once(body[:-1],'a?67177:67178,i+1','a?67177:67178,a?500:501')
body=once(body,'        using(var svc=Open()){\n            trace=offer with','        if(!a)using(var svc=Open()){\n            trace=offer with')
probe=head+"""
int paid=0;
int?[] answers=[1,2,3,0,null];
void First(string file,int scene){
"""+tail+"""
}
void Later(string file,int i){
    R.RouteLedger? host=null;
"""+prefix+"""
    long start;
    using(var svc=Open()){
        var log=svc.GetQuestSnapshot(Op());
        Check(log.Completed.Contains(67176) && log.Active.Single().Quest==67177 && log.Active.Single().Seq==255,"handoff");
        start=svc.GetInventorySnapshot(Op()).Gil;
    }
    foreach(bool a in new[]{true,false}){
"""+body+"""
    using(var svc=Open()){
        var log=svc.GetQuestSnapshot(Op());
        Check(!log.Active.Any() && log.Completed.Order().SequenceEqual(new[]{67175,67176,67177,67178}),"complete");
        Check(svc.GetInventorySnapshot(Op()).Gil==start+1222,"total");
    }
}
foreach(int scene in new[]{21,24})for(int i=0;i<answers.Length;i++){
    var file=$"ally-{scene}-{i}.json";
    First(file,scene);
    Later(file,i);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paths,answers,paid}));
"""
assert probe.count('BeforeContactChain(')==probe.count('CreateCharacter(')==1 and 'BeforeContactChain(Op(),67175,57)' in probe
assert 'AtLastDuty' not in probe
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
    (tree/'casts.json').write_text(json.dumps(before['casts']),encoding='utf8')
(HERE/'Probe.cs').write_bytes(probe.encode())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/'contact-settlement').extra())
assert result['paths']==[21]*5+[24]*5 and result['answers']==[1,2,3,0,None] and result['paid']==20
print(result)
report=dict(base=BASE,live=False,registered=False,synthetic=True,dispatch='OPEN',prior=67175,
    hashesLF={p.relative_to(WORK).as_posix():digest(p) for p in stack+[a/'Probe.cs',z/'Probe.cs']},
    probeSHA256=sha256(probe.encode()).hexdigest(),result=result)
(HERE/'verified.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
