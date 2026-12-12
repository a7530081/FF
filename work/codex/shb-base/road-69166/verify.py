from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="6a975180"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69166,69168]):
    assert not k["enabled"] and k["requirements"]["previous"]==[69158 if n==69166 else 69167] and k["level"]==77
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==69166:
        assert tab["TERRITORYTYPE0"]==844 and tab["CUTSCENE0"]==2038
        assert ev[8][3]=="BASE_ID_TERRITORY_TYPE"
        assert [tab[ev[i][3]]for i in (65,71,122)]==[1030169,1030167,1030170]
        assert ev[74][3]=="GetQuestBitFlag8" and ev[76][2]==2
        assert ops["GetTodoArgs"][29][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][32][2]==3
        for j,i in enumerate((84,97)):
            assert tab[ev[i][3]]==t[f"QuestListenerParams[{j+8}].ConditionValue"]==7943593+j
            assert levels[7943593+j]==dict(Type=9,Object=10860+j,Territory=814)
            assert ev[i+4][3]=="GetQuestUI8BL"
        for token in ("_A1_","_A2_"):assert sum(token in str(x[3])for x in ops["OnScene00006"])==2
        for sc in (11,12,13):assert any(x[3]=="IsBattleNpcTriggerOwner" for x in ops[f"OnScene{sc:05d}"])
    else:
        assert tab["CUTSCENE0"]==2043 and tab["ITEM0"]==2002609
        assert sum("_A1_"in str(x[3])for x in ops["OnScene00058"])==2
        use=ops["IsEventItemUsable"]
        for j,i in enumerate((9,28,47)):
            assert use[i][3]==f"SEQ_{2*j+2}" and use[i+6][3]=="ITEM0"
            assert tab[use[i+3][3]]==[1030190,1030191,1030193][j]
    assert any(x[3]=="CUTSCENE0"for x in ops["OnScene00002" if n==69166 else "OnScene00059"])
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=(844 if stage==1 else 814) if n==69166 else 820
        slots={69166:[[0],[1],[6,7,11],[14]],69168:[[6],[14],[21],[31],[39],[49],[56]]}[n][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage and kind==(15 if area==844 else 8 if n==69168 and stage%2==0 else 1)
            m=marker[j]
            if kind==15:
                assert actor==5020000
                level=0
            else:
                assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]
                level,=[i for i,l in levels.items()if l==dict(Type=8,Object=actor,Territory=area)]
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=0 if stage==255 or kind==15 else 1
            if n==69166 and stage==3:bit=2 if slot==7 else 0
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
for line in (WORK/"shb-base/night-69152/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (NightSearchManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (RoadVisitManaged(questId)) return Refuse("'+action+'",questId,"roadvisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","RoadVisitSettlement",body.replace("PaySun","PayRoadVisit"))
patch=walking.write_patch(HERE/"roadvisit.patch","EventRoadVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/night-69152/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"roadvisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==122 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
