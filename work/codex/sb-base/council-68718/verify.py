from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="73b850f5"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68685,68718]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==70
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    movies={int(f[7:]):[tab[r[i+1][3]]for i,x in enumerate(r)if x[3]=="PlayCutScene"]for f,r in ops.items() if f.startswith("OnScene")and any(x[3]=="PlayCutScene" for x in r)}
    if n==68685:
        assert movies=={2:[1819],12:[1820],20:[1821,1822]}
        assert [tab[ev[i][3]] for i in [98,146]]==[1026249]*2
    else:
        assert movies=={12:[1883],15:[1884],44:[1913]}
        assert tab["TERRITORYTYPE1"]==829 and ev[110][3]=="BASE_ID_TERRITORY_TYPE"
        assert [tab[ev[i][3]] for i in (269,275,281)]==[1026818,1026821,1026817]
        assert ops["GetTodoArgs"][48][2]==3
        for s,j in [(30,1),(32,3),(34,2)]:
            r=ops[f"OnScene{s:05d}"]
            pc,=[i for i,x in enumerate(r)if x[3]=="Menu"]
            assert f"_Q{j}_" in r[pc+1][3] and all(f"_A{j}_" in r[pc+i][3]for i in (2,3))
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=step["areaRows"][0]["rows"]
        area=(128 if stage in [2,3] else 351) if n==68685 else (621 if stage==1 else 829)
        def add(slot,kind,actor,level,m,bit):
            a=f"QuestListenerParams[{slot}]."
            assert [t[a+f]for f in ["ActorSpawnSeq","Listener","QuestUInt8A"]]==[stage,actor,kind]
            if kind in [5,10]:assert t[a+"ConditionType"]==3 and t[a+"ConditionValue"]==level
            typ=45 if kind==1 and actor>=2000000 else {1:8,15:51,5:9,10:49}[kind]
            if level:assert levels[level]==dict(Type=typ,Object=actor,Territory=area)
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
        targets=list(dict.fromkeys([z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]))
        if n==68718 and stage==2:
            assert marker==[7741569]
            add(10,15,5020000,0,marker[0],0)
            continue
        multi=n==68718 and stage==5
        assert len(targets)==len(marker)==(3 if multi else 1)
        for j,actor in enumerate(targets):
            level=marker[j]
            slot,=[i for i in range(64)if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
            bit=0 if stage==255 or multi else 1
            if bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            add(slot,1,actor,level,marker[j],bit)
    exp=20
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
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
for line in (WORK/"sb-base/ship-68607/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (ShipSurveyManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (CouncilVisitManaged(questId)) return Refuse("'+action+'",questId,"councilvisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","CouncilVisitSettlement",body.replace("PaySun","PayCouncilVisit"))
patch=walking.write_patch(HERE/"councilvisit.patch","EventCouncilVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/ship-68607/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"councilvisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==52 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
