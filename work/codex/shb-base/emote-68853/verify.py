from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="36cd6423"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68853,68854]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==73
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==68853:
        assert tab["EMOTE0"]==105 and [ev[i][3]for i in (110,158,212)]==["ACTOR5","ACTOR10","ACTOR3"]
        assert [ev[i][3]for i in (114,162,216)]==["GetQuestUI8AL"]*3
        assert sum("_A1_" in str(x[3])for x in ops["OnScene00006"])==3
    else:
        assert [sum(token in str(x[3])for x in ops["OnScene00004"])for token in ("_A1_","_A2_")]==[2,3]
        assert ev[128][3]=="ACTOR4" and ev[131][3]=="GetQuestBitFlag8"
        for i in range(7):
            a=f"QuestListenerParams[{i+11}]."
            pos=t[a+"ConditionValue"]
            enemy=t[a+"Listener"]
            assert [t[a+y]for y in ("ActorSpawnSeq","QuestUInt8A","ConditionType")]==[3,5,3]
            assert pos==tab[ev[141+13*i][3]]==[7948094,7948095,7948096,7948097,7948100,7948101,7948105][i]
            assert levels[pos]==dict(Type=9,Object=enemy,Territory=816)
            assert any(x[3]=="IsBattleNpcTriggerOwner"for x in ops[f"OnScene{i+13:05d}"])
            generated.append(f"        new({n},3,{11+i},5,{enemy},{pos},8010851,0,{13+i},816),")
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
        slots={68853:[[1],[3],[8],[14],[21],[28]],68854:[[2],[6],[10],[21],[25]]}[n][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage
            m=marker[j]
            assert kind==(2 if n==68853 and stage in (3,4,5) else 1)
            assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]
            level,=[i for i,l in levels.items()if l==dict(Type=8,Object=actor,Territory=area)]
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=int(stage!=255)
            if bit:
                i=next(i for i,x in enumerate(ev) if x[3]==f"SEQ_{stage}")+3
                assert tab[ev[i][3]]==actor
                pc=i+(3 if (n,stage)==(68854,3) else 11)
                assert ev[pc][3]=="GetQuestBitFlag8" and ev[pc+2][2]==bit
            if (n,stage)==(68854,3):scene=12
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
for line in (WORK/"shb-base/capture-68847/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (CaptureRouteManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (EmoteRouteManaged(questId)) return Refuse("'+action+'",questId,"emoteroute-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","EmoteRouteSettlement",body.replace("PaySun","PayEmoteRoute"))
patch=walking.write_patch(HERE/"emoteroute.patch","EventEmoteRoute",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/capture-68847/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"emoteroute.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==36 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
