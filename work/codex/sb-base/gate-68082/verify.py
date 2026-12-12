from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="e4d559b4"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68082,68084,68499]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==(70 if n==68499 else 69)
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==68082:
        assert tab[ev[200][3]]==1020657 and ev[203][3]=="GetQuestBitFlag8" and ev[205][2]==1
        for i,l in zip([213,226,239],[7005952,7021942,7005954]):
            assert tab[ev[i][3]]==l and ev[i+3][2]==3 and ev[i+4][3]=="GetQuestUI8AL" and ev[i+7][0]=="LT"
    if n==68084:
        assert tab["TERRITORYTYPE0"]==621 and ev[101][3]=="SEQ_3"
    if n!=68499:
        code=ops["OnScene00002" if n==68082 else "OnScene00008"]
        assert tab["CUT_SCENE_N_01"]==(1477 if n==68082 else 1479)
        assert all(any(x[3]==key for x in code)for key in ["CUT_SCENE_N_01","PlayCutScene"])
    else:
        menu=ops["OnScene00013"]
        assert menu[513][3]=="Menu" and all("_A1_" in menu[i][3] for i in (515,516))
        assert [tab[menu[i][3]]for i in (1,801)]==[561,562] and menu[1234][3]=="QuestReward"
        assert menu[558][0]=="EQ" and menu[558][2:]==(8,1) and menu[559][2]==572 and menu[571][2]==583
        assert not any(x[0]=="RETURN" or x[3]=="CancelEventScene" for x in menu[513:1234])
        assert ops["GetTodoArgs"][13][3]=="GetQuestUI8AL" and ops["GetTodoArgs"][16][2]==3
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=step["areaRows"][0]["rows"]
        area=620 if n==68082 else 635 if n==68084 and stage==1 else 620 if n==68084 and stage==2 else 621
        def add(slot,kind,actor,level,m,bit):
            a=f"QuestListenerParams[{slot}]."
            assert [t[a+f]for f in ["ActorSpawnSeq","Listener","QuestUInt8A"]]==[stage,actor,kind]
            if kind in [5,10]:assert t[a+"ConditionType"]==3 and t[a+"ConditionValue"]==level
            typ=45 if kind==1 and actor>=2000000 else {1:8,15:51,5:9,10:49}[kind]
            if kind!=15:assert levels[level]==dict(Type=typ,Object=actor,Territory=area)
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
        targets=[z["enpcBaseId"]for z in step["targetEnpc"]]
        multi=(n,stage)==(68499,1)
        if (n,stage)==(68084,3):
            assert not targets and marker==[6872405]
            add(6,15,5020000,0,marker[0],0)
            continue
        assert len(targets)==len(marker)==(3 if multi else 1)
        for j,actor in enumerate(targets):
            level,=[i for i,l in levels.items() if l==dict(Type=8,Object=actor,Territory=area)]
            slot,=[i for i in range(64)if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
            bit=0 if stage==255 or multi else 1
            if bit and (n,stage)!=(68082,4):assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            add(slot,1,actor,level,marker[j],bit)
        if (n,stage)==(68082,4):
            assert slot==19 and actor==1020657
            for i,base in enumerate([7565,7494,7536]):add(20+i,5,base,tab[f"ENEMY{i}"],marker[0],0)
    exp=20 if n==68499 else 400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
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
for line in (WORK/"sb-base/aid-68073/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (FieldAidManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (GateTrailManaged(questId)) return Refuse("'+action+'",questId,"gatetrail-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","GateTrailSettlement",body.replace("PaySun","PayGateTrail"))
patch=walking.write_patch(HERE/"gatetrail.patch","EventGateTrail",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/aid-68073/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"gatetrail.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==18 and result["denied"]>850,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
