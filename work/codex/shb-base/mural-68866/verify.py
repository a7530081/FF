from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="3b0170fb"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68866,68868,68870]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==(75 if n==68870 else 74)
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==68866:
        assert not any(x[3]=="SEQ_3"for x in ev)
        assert [tab[x[3]]for x in ops["OnScene00010"] if str(x[3]).startswith("NCUT_EVENT")]==[2006]
    else:
        pc=34 if n==68868 else 22
        trade=ops["getNpcTradeItemInfo"]
        assert trade[pc][3]=="ITEM0" and trade[pc+1][2]==1 and tab["ITEM0"]==(2002550 if n==68868 else 2002551)
        assert sum("_A1_" in str(x[3])for x in ops["OnScene00001" if n==68868 else "OnScene00021"])==3
        if n==68868:
            assert tab["EVENTACTION0"]==2
            for sc in (5,8,10,13,15):
                assert any(x[3]=="YesNo"for x in ops[f"OnScene{sc:05d}"])
        else:
            assert k["steps"][2]["todos"][0]["qty"]==4
            assert any(x[3]=="GetQuestUI8AH" and ops["GetTodoArgs"][i+3][2]==4 for i,x in enumerate(ops["GetTodoArgs"]))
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
        slots={68866:[[1],[3],[5],[6],[8]],68868:[[2],[3],[5],[8],[11],[14]],68870:[[0],[7,8,9,10],[14]]}[n][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage
            m=marker[j]
            assert kind==1
            ruin=n==68868 and 2<=stage<=5
            if ruin:
                assert actor==tab["EOBJECT"+str([0,1,3,5][stage-2])]
                assert not step["targetEobj"]
            else:
                assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]
            level,=[i for i,l in levels.items()if l==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=area)]
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=int(stage!=255 and (n,stage)not in ((68866,3),(68868,1),(68870,2)))
            if bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==1 for i,x in enumerate(ev[:-13]))
            if (n,stage)==(68870,2):assert tab[ev[68+6*j][3]]==actor
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    reward={68866:26851,68868:26846,68870:26848}[n]
    assert [(o["itemId"],o["count"])for o in fixed]==[(reward,1)]
    assert t["Reward[0]"]==reward and t["ItemCountReward[0]"]==1
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=f"new({reward},1,false)"
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/forest-68861/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (ForestVisitManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (MuralRouteManaged(questId)) return Refuse("'+action+'",questId,"muralroute-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","MuralRouteSettlement",body.replace("PaySun","PayMuralRoute"))
patch=walking.write_patch(HERE/"muralroute.patch","EventMuralRoute",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/forest-68861/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"muralroute.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==76 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
