from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="91405f07"
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(WORK/"hw-base/67153-service"))
import walking
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
scope.BASE=scope.full.BASE=BASE
proof=[]
short=b.module(HAND/"short-main")
plans=[]
import subprocess,difflib
groves=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67161,67162,67164]):
    issuer,npc,level,slot,scene,gil,sets={
        67161:(1012682,1013202,5864464,15,17,605,[(1,3,50,2),(2,9,128,3)]),
        67162:(1013202,1012757,5862296,17,21,605,[(2,7,92,1),(2,9,118,1)]),
        67164:(1012694,1012698,5859101,19,22,755,[(1,1,38,2),(2,7,116,2),(3,13,194,3)])}[n]
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1]
    assert k["receiver"]["enpcBaseId"]==npc==t[f"QuestListenerParams[{slot}].Listener"]
    assert k["steps"][0]["targetEnpc"][0]["enpcBaseId"]==issuer
    ev=ops["IsAcceptEvent"]
    seq=ops[f"OnScene{scene:05d}"]
    pc,=[i for i,x in enumerate(seq) if x[3]=="QuestReward"]
    assert seq[pc+6][3]=="QuestCompleted"
    def check(i,obj,kind):
        l=short.u.native("Level",{i})[i]
        assert (l["Object"],l["Type"],l["Territory"])==(obj,kind,400),(i,obj,l)
    check(level,npc,8)
    if n==67162:
        assert t["QuestListenerParams[3].Listener"]==1012759 and ev[54][3]=="GetQuestUI8AL"
        check(5862292,1012759,8)
        assert ops["GetTodoArgs"][21][3]=="GetQuestUI8BH" and ops["GetTodoArgs"][29][3]=="GetQuestUI8AL"
    groups=[]
    idx=0
    for u,(stage,s,at,count) in enumerate(sets):
        area=tab[f"EVENTRANGE{u}"]
        assert k["steps"][stage]["todos"][u if n==67162 else 0]["qty"]==count
        assert ev[at][3]==f"EVENTRANGE{u}" and ev[at+3][3]=="GetQuestBitFlag8"
        bit=ev[at+5][2]
        field="UI8BH" if n==67162 and u==0 else "UI8AL"
        assert bit==(u+1 if n==67162 else 1)
        assert t[f"QuestListenerParams[{s}].ConditionValue"]==area
        check(area,5000000,49)
        points=[]
        for j in range(count):
            a=at+13*(j+1)
            assert ev[a][3]==f"ENEMY{idx}" and ev[a+3][2]==count and ev[a+4][3]=="GetQuest"+field
            assert ev[a+7][0]=="LT"
            pre=f"QuestListenerParams[{s+j+1}]."
            assert t[pre+"ActorSpawnSeq"]==stage
            obj=t[pre+"Listener"]
            pos=t[pre+"ConditionValue"]
            assert pos==tab[f"ENEMY{idx}"]
            check(pos,obj,9)
            points.append([obj,pos]);idx+=1
        groups.append(dict(Stage=stage,Range=area,Slot=s,Bit=bit,Field=field,Points=points))
        values=",".join(f"({x},{y})"for x,y in points)
        groves.append(f'        new({n},{stage},{area},{s},{bit},"{field}",[{values}]),')
    assert k["rewards"]["gil"]==gil and k["rewards"]["expFactor"]==400
    options=k["rewards"]["optionalItems"]
    assert len(options)==(5 if n==67161 else 4)
    proof.append(dict(Id=n,Issuer=issuer,Npc=npc,Level=level,Slot=slot,Scene=scene,Gil=gil,
        Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options],digest=digest,pc=pc,Groups=groups))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"hw-base/branch-contacts/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (BranchManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (ForestManaged(questId)) return Refuse("'+action+'",questId,"forest-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","ForestSettlement",body.replace("PaySun","PayForest"))
patch=walking.write_patch(HERE/"forest.patch","EventForest",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__GROVES__","\n".join(groves)).replace("__TALK__","3"))
stack=[WORK/p for p in read(WORK/"hw-base/branch-contacts/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"forest.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==48 and result["phases"]==108 and result["high"]==37 and result["denied"]>1000
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
