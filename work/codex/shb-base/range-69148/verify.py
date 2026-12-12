from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="10974ed5"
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
sys.path.insert(0,str(WORK/"systems/solo-round2"))
import native
levels=native.rows("Level",["Type","Object","Territory"])
generated=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69148,69150]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==76
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==69148:
        for slot,pc,kind,actor,pos in [(7,99,9,11137,8009712),(8,108,49,5000000,7934675),(9,121,9,11138,8009714),(10,134,9,11138,8009716)]:
            a=f"QuestListenerParams[{slot}]."
            assert tab[ev[pc][3]]==t[a+"ConditionValue"]==pos and t[a+"Listener"]==actor
            assert t[a+"ActorSpawnSeq"]==(2 if slot==7 else 3)
            assert levels[pos]==dict(Type=kind,Object=actor,Territory=815)
        assert [ops["GetTodoArgs"][i][2]for i in (29,30)]==[0,0]
        assert not any(x[3]=="SEQ_4"for x in ev)
        for sc in (9,10,13):assert any(x[3]=="IsBattleNpcTriggerOwner"for x in ops[f"OnScene{sc:05d}"])
    else:
        assert tab["EVENTACTION0"]==53 and tab[ev[92][3]]==10347
        assert ops["GetTodoArgs"][21][3]==ev[96][3]=="GetQuestUI8BH" and ops["GetTodoArgs"][24][2]==3
        trade=ops["getNpcTradeItemInfo"]
        assert tab[trade[18][3]]==1029761 and tab[trade[22][3]]==2002560 and trade[23][2]==3
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=815
        slots={69148:[4,6,8,15,16,20,22],69150:[2,7,12]}[n]
        for slot in [slots[-1 if stage==255 else stage-1]]:
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage
            m,=marker
            if kind==10:
                level=t[a+"ConditionValue"]
                assert level==7934675 and m==7934671
            elif kind==9:
                level=t[a+"ConditionValue"]
                assert level==8561 and t[a+"ConditionType"]==1 and actor==10347
            else:
                assert kind==1 and actor in [z["enpcBaseId"]for z in step["targetEnpc"]]
                level=m
                assert levels[m]==dict(Type=8,Object=actor,Territory=area)
            if level!=m:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=int(stage!=255 and kind!=9 and stage!=4)
            if n==69148 and stage in (2,3):
                i=86 if stage==2 else 108
                assert ev[i+3][3]=="GetQuestBitFlag8" and ev[i+5][2]==1
            elif bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert not fixed
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==2
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/trade-69146/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (TopicVisitManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (RangeVisitManaged(questId)) return Refuse("'+action+'",questId,"rangevisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","RangeVisitSettlement",body.replace("PaySun","PayRangeVisit"))
patch=walking.write_patch(HERE/"rangevisit.patch","EventRangeVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/trade-69146/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"rangevisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==6 and result["denied"]>220,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
