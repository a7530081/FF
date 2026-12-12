from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="030d386f"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68561,68562,68565]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==70
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    movies={int(f[7:]):[tab[x[3]]for x in code if str(x[3]).startswith("NCUT")]for f,code in ops.items() if f.startswith("OnScene") and any(x[3]=="PlayCutScene" for x in code)}
    assert movies=={68561:{7:[1679],24:[1680]},68562:{7:[1681],22:[1682]},68565:{2:[1686],23:[1687,1688,1689],24:[1690],29:[1753,1691,1692]}}[n]
    if n==68561:
        assert [tab[ev[i][3]]for i in (56,62,92)]==[1019285,1019286,7327283]
        assert ops["GetTodoArgs"][21][3]=="GetQuestUI8AL" and ops["GetTodoArgs"][24][2]==2
        assert not any(x[3]=="SEQ_1"for x in ev)
    if n==68562:
        assert tab["TERRITORYTYPE0"]==744 and not any(x[3]=="SEQ_5"for x in ev)
        assert sum("_A1_" in str(x[3])for x in ops["OnScene00019"])==2
        assert any(x[3]=="YesNo" for x in ops["OnScene00021"])
    if n==68565:
        assert tab["TERRITORYTYPE1"]==614 and any(x[3]=="YesNo"for x in ops["OnScene00012"])
        assert [ops["OnScene00029"][i][3]for i in (548,554,586,592,598)]==["QuestReward","QuestCompleted"]+["PlayCutScene"]*3
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=step["areaRows"][0]["rows"]
        area=614 if n==68561 else (614 if stage<=3 else 744 if stage in [6,7] else 759) if n==68562 else (759 if stage==1 else 639 if stage==255 else 614)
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
        if (n,stage) in [(68562,6),(68565,2)]:
            assert marker==([7227323] if n==68562 else [7231793])
            add(19,15,5020000,0,marker[0],0)
            continue
        multi=(n,stage)==(68561,2)
        if multi:add(11,10,5000000,7327283,marker[0],0)
        assert len(targets)==len(marker)==(2 if multi else 1)
        for j,actor in enumerate(targets):
            level,=[i for i,l in levels.items() if l==dict(Type=8,Object=actor,Territory=area)]
            slots=[i for i in range(64)if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
            if (n,stage)==(68565,1):
                assert slots==[9,10] and [t[f"QuestListenerParams[{i}].ActorDespawnSeq"]for i in slots]==[0,255]
                slot=9
            else:slot,=slots
            bit=0 if stage==255 or multi or (n,stage) in [(68561,1),(68562,5)] else j+1
            if bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            add(slot,1,actor,level,marker[j],bit)
    exp=20
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and (n==68565 or not k["rewards"]["items"]) and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    if n==68565:
        item,=k["rewards"]["items"]
        assert t["Reward[0]"]==item["itemId"]==22469 and t["ItemCountReward[0]"]==item["count"]==1
        fixed="new(22469,1,false)"
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/hall-68502/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (HallInquiryManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (DomaPassManaged(questId)) return Refuse("'+action+'",questId,"domapass-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","DomaPassSettlement",body.replace("PaySun","PayDomaPass"))
patch=walking.write_patch(HERE/"domapass.patch","EventDomaPass",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/hall-68502/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"domapass.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==12 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
