from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="4f1717d6"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68024,68027,68029]):
    assert not k["enabled"] and k["requirements"]["previous"]==[68470 if n==68029 else n-1] and k["level"]==(64 if n==68029 else 63)
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    area=613 if n==68024 else 614
    if n==68027:
        code=ops["OnScene00004"]
        assert [tab[code[i+1][3]]for i,x in enumerate(code)if x[3]=="PlayCutScene"]==[1422,1423]
        assert tab["TERRITORYTYPE0"]==614 and ev[5][3]=="SEQ_0"
    else:
        code=ops["OnScene00001" if n==68024 else "OnScene00010"]
        pc=88 if n==68024 else 23
        assert code[pc][3]=="Menu" and code[pc+4][0]=="CALL" and all("_A1_" in code[i][3] for i in [pc+2,pc+3])
        if n==68024:assert tab[ops["OnScene00020"][3][3]]==1417
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:])for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"
        else:
            idx,=[i for i,x in enumerate(ev) if x[3]==f"SEQ_{stage}"]
            end=next((i for i,x in enumerate(ev)if i>idx and str(x[3]).startswith("SEQ_")),len(ev))
        def add(slot,kind,actor,level,marker,bit=0):
            a=f"QuestListenerParams[{slot}]."
            assert [t[a+f]for f in ["ActorSpawnSeq","Listener","QuestUInt8A"]]==[stage,actor,kind]
            if kind in [5,10]:assert t[a+"ConditionType"]==3 and t[a+"ConditionValue"]==level
            if level:assert levels[level]==dict(Type={1:8,5:9,10:49}[kind],Object=actor,Territory=area)
            if marker!=level:assert levels[marker]==dict(Type=51,Object=0,Territory=area)
            rows.append([stage,slot,kind,actor,level,marker,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
        markers=step["areaRows"][0]["rows"]
        if n==68024 and stage in (2,3):
            slot=4 if stage==2 else 8
            add(slot,10,5000000,tab[f"EVENTRANGE{stage-2}"],markers[0])
            qty=step["todos"][0]["qty"]
            assert qty==(2 if stage==2 else 4)
            for j in range(qty):
                key=f"ENEMY{2*(stage-2)+j}"
                pc,=[i for i in range(idx,end) if ev[i][3]==key]
                assert ev[pc+3][2]==qty and ev[pc+4][3]=="GetQuestUI8AL"
                level=tab[key]
                add(slot+j+1,5,levels[level]["Object"],level,markers[0])
        elif n==68027 and stage==1:
            assert ev[idx+3][3]=="BASE_ID_TERRITORY_TYPE"
            add(2,15,5020000,0,markers[0])
        else:
            many=n==68029 and stage==2
            assert len(step["targetEnpc"])==(4 if many else 1)
            for j,a in enumerate(step["targetEnpc"]):
                actor=a["enpcBaseId"]
                level=a["levelRow"]
                if not level:level,=[i for i,l in levels.items()if l==dict(Type=8,Object=actor,Territory=area)]
                slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
                if many:
                    assert any(tab.get(x[3])==actor for x in ev[idx:end])
                    assert ops["GetTodoArgs"][21][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][24][2]==4
                elif stage!=255:
                    pc,=[i for i in range(idx,end-13) if tab.get(ev[i][3])==actor and ev[i+11][3]=="GetQuestBitFlag8"]
                    assert ev[pc+4][3]=="GetQuestUI8AL" and ev[pc+3][2]==ev[pc+13][2]==1
                add(slot,1,actor,level,markers[j],int(not many and stage!=255))
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==400 and not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/tide-deliveries/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (TideManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (CliffManaged(questId)) return Refuse("'+action+'",questId,"cliff-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","CliffSettlement",body.replace("PaySun","PayCliff"))
patch=walking.write_patch(HERE/"cliff.patch","EventCliff",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/tide-deliveries/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"cliff.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==73 and result["denied"]>4200,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
