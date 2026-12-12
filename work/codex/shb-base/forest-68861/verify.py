from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="9ded9100"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68861,68862,68863]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==74
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    assert sum("_A1_" in str(x[3]) for x in ops["OnScene00001"])==2
    if n==68861:
        assert native.rows("Emote",["Name"])[19]["Name"]=="下跪"
        assert "「下跪」" in k["steps"][3]["todos"][0]["text"]
        todo=k["steps"][4]["todos"][0]
        assert "「說話」" in todo["text"] and "「阿金托塔」" in todo["text"] and todo["qty"]==3
        say=ops["IsAcceptSayEvent"]
        for j,i in enumerate((10,34,58)):
            assert [say[i+v][3]for v in [0,3,5,6,10]]==[f"ACTOR{5+j}","CompareString","TEXT_LUCKMC104_03325_SYSTEM_000_110","COMPARE_STRING_INCLUDE","GetQuestBitFlag8"]
            assert say[i+12][2]==j+1
    elif n==68862:
        assert (tab["STATUS0"],tab["CARRY0"])==(404,7)
        for j,i in enumerate((16,42)):
            assert [ops["IsQualified"][i+v][3]for v in [0,4,10,12]]==[f"EOBJECT{j}","STATUS0","STATUS0","CARRY0"]
        assert not any(x[3] in ("SEQ_1","SEQ_3") for x in ev)
    else:
        assert [tab[f"EVENTACTION{i}"]for i in range(3)]==[50,22,21]
        assert tab["ITEM0"]==2002545 and sum("_A2_" in str(x[3])for x in ops["OnScene00004"])==3
        trade=ops["getNpcTradeItemInfo"]
        for i,target in ((30,1029207),(56,1029197)):
            assert tab[trade[i-4][3]]==target and trade[i][3]=="ITEM0" and trade[i+1][2]==1
        assert tab[ev[80][3]]==t["QuestListenerParams[5].ConditionValue"]==7944200
        assert levels[7944200]==dict(Type=49,Object=5000000,Territory=817)
        assert any(x[3]=="IsBattleNpcTriggerOwner"for x in ops["OnScene00008"])
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=817
        slots={68861:[[1],[4],[7],[10,12,14],[16]],68862:[[1],[2],[4],[5],[7]],68863:[[1],[6],[9],[11],[16],[18]]}[n][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage
            m=marker[j]
            assert kind=={(68861,3):2,(68861,4):23,(68863,2):5}.get((n,stage),1)
            if kind==5:
                level=t[a+"ConditionValue"]
                assert level==tab[ev[93][3]]==8005177 and actor==10878
                assert levels[level]==dict(Type=9,Object=actor,Territory=area)
            else:
                assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]
                level,=[i for i,l in levels.items()if l==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=area)]
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=0 if stage==255 or kind==5 or n==68862 and stage in (1,3) else j+1
            if kind==23:assert tab[say[10+j*24][3]]==actor
            elif bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==1 for i,x in enumerate(ev[:-13]))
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
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/arrival-68858/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (ArrivalGateManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (ForestVisitManaged(questId)) return Refuse("'+action+'",questId,"forestvisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","ForestVisitSettlement",body.replace("PaySun","PayForestVisit"))
patch=walking.write_patch(HERE/"forestvisit.patch","EventForestVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/arrival-68858/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"forestvisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==72 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
