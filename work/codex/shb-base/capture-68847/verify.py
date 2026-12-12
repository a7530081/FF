from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="b688cdf0"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68847,68850,68851]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==(72 if n==68847 else 73)
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==68847:
        u=ops["IsEventItemUsable"]
        assert [u[i][3] for i in (9,12,15)]==["SEQ_1","ENEMY0","ITEM0"]
        assert (tab["ITEM0"],tab["ITEM1"])==(2002572,2002573)
        assert ops["getNpcTradeItemInfo"][18][3]=="ITEM1" and ops["getNpcTradeItemInfo"][19][2]==1
        assert [tab[ops["OnScene00014"][i][3]] for i in (6,12,18)]==[1990,1991,1992]
        assert ev[60][3]=="GetQuestUI8BL" and ops["GetEventItems"][37][3]=="GetQuestUI8BH"
    if n==68850:
        assert tab["ITEM0"]==2002537 and ev[95][2]==ops["GetTodoArgs"][24][2]==2
        assert ev[96][3]==ops["GetEventItems"][31][3]=="GetQuestUI8BH"
    if n==68851:
        assert [ev[i][3][-2:] for i in (12,33,54)]==["BL","AL","BH"]
        assert ops["GetTodoArgs"][13][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][16][2]==3
        assert not any(x[3]=="SEQ_2" for x in ev)
    else:
        assert sum("_A1_" in str(x[3])for x in ops["OnScene00001" if n==68847 else "OnScene00013"])==3
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=816
        slots={68847:[[4],[10],[14]],68850:[[3],[7],[12]],68851:[[0,1,2],[4],[5],[7],[9]]}[n][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage
            m=marker[j]
            if kind in (8,9):
                assert actor==tab["ENEMY0"] and t[a+"ConditionType"]==1
                level=t[a+"ConditionValue"]
                assert (actor,level)==((10258,8581)if n==68847 else (10255,8578))
            else:
                assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]
                level,=[i for i,l in levels.items()if l==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=area)]
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=0 if stage==255 or kind!=1 or (n,stage)==(68851,2) else j+1
            if bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(z["itemId"],z["count"])for z in fixed]==([(26845,1)] if n==68851 else [])
    if fixed:assert t["Reward[0]"]==26845 and t["ItemCountReward[0]"]==1
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed="new(26845,1,false)" if fixed else ""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/library-68838/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (LibraryRideManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (CaptureRouteManaged(questId)) return Refuse("'+action+'",questId,"captureroute-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","CaptureRouteSettlement",body.replace("PaySun","PayCaptureRoute"))
patch=walking.write_patch(HERE/"captureroute.patch","EventCaptureRoute",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/library-68838/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"captureroute.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==27 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
