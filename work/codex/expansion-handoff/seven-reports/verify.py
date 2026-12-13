"""Independent observation contract, no runtime registration."""
from pathlib import Path
import sys, json, hashlib, shutil, difflib
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
sys.path.insert(0,str(HAND/'duty-batch'))
import verify as b
from verify import scope,read,driver
BASE="72ebec8f"
scope.BASE=scope.full.BASE=BASE
if not __debug__:raise RuntimeError("assertions required")
audit=b.module(HAND/'final-dispatch')
rec=json.loads(json.dumps(audit.extract()))
assert rec==read(HAND/'final-dispatch/verified.json')
ids=set(rec['open'])
assert ids=={67170,68043,69210,69934,69973,69985,70213}
sys.path.insert(0,str(WORK/'systems/solo-round2'))
from native import rows
qs=audit.u.native("Quest",ids)
currents={v['Quest']:k for k,v in rows('AetherCurrent',['Quest']).items() if v['Quest'] in ids}
assert currents=={67170:2818093,69973:2818369}
items=rows('Item',['Name','CanBeHq'],{12073,20555,18362,18368,18374,18386,5668,33918,33919,33920})
data=[]
code=[]
def lines(xs):
    return '['+','.join(f'new({i},{count},{str(high).lower()})' for i,count,high in xs)+']'
for r in rec['details']:
    n=r['quest']
    if n not in ids:continue
    q=qs[n]
    assert r['ifInvokedWithTargetEndAt255'] is False and r['spawn255Count']==1 and r['group']=='fallthrough'
    assert q['OtherReward']==(2 if n in currents else 0) and q['ItemRewardType']==1
    fixed=[];picks=[]
    for i in range(7):
        item=q[f'Reward[{i}]']
        if item:
            assert not items[item]['CanBeHq'] and not q[f'RewardStain[{i}]']
            fixed.append([item,q[f'ItemCountReward[{i}]'],False])
    for i in range(5):
        item=q[f'OptionalItemReward[{i}]']
        if item:
            high=q[f'OptionalItemIsHQReward[{i}]']
            assert len(picks)==i and not q[f'OptionalItemStainReward[{i}]'] and (not high or items[item]['CanBeHq'])
            picks.append([item,q[f'OptionalItemCountReward[{i}]'],high])
    scene=r['scene']['scene']
    if n==68043:
        raw=(audit.c.branch.ARCHIVE/r['raw']).read_bytes()
        ops=audit.u.instructions(audit.registered(raw)['OnScene00009'])
        t=audit.u.params(q,'QuestParams',50,'ScriptArg')
        assert [t[ops[j+1][3]] for j,v in enumerate(ops) if v[3]=='CreateCharacter']==[1019571,1019571,1019544,1019710]
        assert [t[ops[j][3]] for j in [7,10,14,19]]==[1045261,1045262,6980376,6980404]
    who=[r[k] for k in ('receiver','level','zone','slot')]
    gil=q['GilReward'];exp=q['ExpFactor']
    data.append(dict(id=n,target=who,scene=scene,gil=gil,exp=exp,fixed=fixed,picks=picks,wind=currents.get(n)))
    code.append(f'        [{n}]=new(new({",".join(map(str,who))}),{scene},new({gil},{exp},{lines(fixed)},{lines(picks)})),')
assert len(data)==7
patch=driver.patch(HERE,'reports.patch','SingleSlotReports.cs.in',code)
quality=HAND/'duty-reward-quality/quality.patch'
old='\n'.join(line[1:] for line in quality.read_text(encoding='utf8').splitlines()[5:] if line.startswith('+'))+'\n'
needle='        var rules=QRules();\n        if(!DutyPayouts.TryGetValue(id,out var plan) || rules.Catalog.Find(id) is not { } q ||'
assert old.count(needle)==1
new=old.replace(needle,"""        if(!DutyPayouts.TryGetValue(id,out var plan))return Refuse("complete",id,"no-pending-report");
        return PayCheckedDuty(c,id,npc,choice,plan);
    }
    private QuestOutcome PayCheckedDuty(Career c,int id,int npc,int choice,Payout plan)
    {
        var rules=QRules();
        if(rules.Catalog.Find(id) is not { } q ||""")
dest='src/Reimagined.Runs/QualityDuty.cs'
helper=HERE/'payout.patch'
delta=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+dest,'b/'+dest,n=2))
helper.write_bytes((f'diff --git a/{dest} b/{dest}\n'+delta).encode())
stack=[WORK/p for p in read(HAND/'direct-start/verified.json')['patches']]+[helper,patch]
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
    assert (tree/dest).read_text(encoding='utf8')==new
    for f in (HAND/'duty-finish/Fixture.cs.in',HAND/'duty-reward-quality/Blocked.cs.in'):
        shutil.copyfile(f,tree/'src/Reimagined.Runs'/f.stem)
    (tree/'reports.json').write_text(json.dumps(data),encoding='utf8')
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/'contact-settlement').extra())
print(result)
assert result['paid']==13 and result['full']==9 and result['hq']==4
record=dict(base=BASE,registered=False,live=False,synthetic=True,dispatch="OPEN",data=data,items=items,
    patches=[p.relative_to(WORK).as_posix() for p in stack],sha256LF={p.name:hashlib.sha256(p.read_text(encoding='utf8').encode()).hexdigest() for p in [helper,patch]},result=result)
(HERE/'verified.json').write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode())
