from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="855b9e0b"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69184,69186]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==79
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==69184:
        assert tab["EVENTACTION0"]==35 and tab[ev[224][3]]==10316
        assert ops["GetTodoArgs"][37][3]=="GetQuestUI8AL" and ops["GetTodoArgs"][40][2]==3
        assert levels[8049639]==dict(Type=40,Object=0,Territory=818)
    else:
        assert native.rows("Emote",["Name"])[30]["Name"]=="激勵"
        assert "「激勵」" in k["steps"][3]["todos"][0]["text"]
        assert [x[3]for x in ev if str(x[3]).startswith("SEQ_")]==["SEQ_2"]
        code=ops["OnScene00009"]
        for i,role in zip((6,11,16,21),(68784,68808,68814,69164)):
            assert code[i][3]=="IsQuestCompleted" and tab[code[i+1][3]]==role and code[i+4][2]==59
        assert [code[i][3]for i in (56,73,78)]==["CancelEventScene","YesNo","CancelEventScene"]
        assert sum("_A1_"in str(x[3])for x in ops["OnScene00002"])==2
        talk=ops["OnScene00007"]
        assert [tab[talk[i][3]]for i in (214,219,224)]==[66241,67747,68614]
        assert [i for i,x in enumerate(talk)if x[3]=="Menu"]==[237,358]
        assert sum("_A2_"in str(x[3])for x in ops["OnScene00007"])==4
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=818
        slots={69184:[5,12,20,23,26],69186:[0,1,4,5]}[n]
        for slot in [slots[-1 if stage==255 else stage-1]]:
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage
            m,=marker
            if kind==5:
                level=t[a+"ConditionValue"]
                assert level==8631 and t[a+"ConditionType"]==1 and actor==10316
            else:
                assert kind==(2 if n==69186 and stage==3 else 1)
                assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]
                level,=[i for i,l in levels.items()if l==dict(Type=8,Object=actor,Territory=area)]
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=int(stage!=255 and kind!=5 and (n==69184 or stage==2))
            if bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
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
for line in (WORK/"shb-base/cargo-69176/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (CargoVisitManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (RoleGateManaged(questId)) return Refuse("'+action+'",questId,"rolegate-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","RoleGateSettlement",body.replace("PaySun","PayRoleGate"))
patch=walking.write_patch(HERE/"rolegate.patch","EventRoleGate",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/cargo-69176/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"rolegate.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
    (tree/"src/Reimagined.Runs/RoleFixture.cs").write_bytes((HERE/"RoleFixture.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==33 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
