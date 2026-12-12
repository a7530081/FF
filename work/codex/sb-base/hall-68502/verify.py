from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="021a8c61"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68502,68558,68559]):
    assert not k["enabled"] and k["requirements"]["previous"]==[68508 if n==68558 else n-1] and k["level"]==70
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==68502:
        assert ops["GetTodoArgs"][29][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][32][2]==2
        assert [ev[i][3] for i in [104,108,115,125,131,137]]==["EOBJECT0","GetQuestUI8BH","GetQuestBitFlag8","ACTOR8","ACTOR3","EOBJECT1"]
        assert not any(x[3]=="SEQ_1" for x in ev)
        assert [tab[z]for z in ("TERRITORYTYPE0","EOBJECT0","ACTOR8","ACTOR3","EOBJECT1")]==[738,2009058,1024118,1024113,2009059]
        assert not any(l["Object"]==1024113 and l["Territory"]==738 for l in levels.values())
        for j in (4,6,16,25):
            code=ops[f"OnScene{j:05d}"]
            assert all(any(x[3]==k0 for x in code)for k0 in ["YesNo","CancelEventScene"])
    if n==68558:
        assert tab["TERRITORYTYPE0"]==639 and tab["CUT_SCENE_N_01"]==1675
        assert any(x[3]=="PlayCutScene" for x in ops["OnScene00005"])
        assert all(any("WARP_YESNO" in str(x[3]) for x in ops[f"OnScene{j:05d}"])for j in [2,7])
    if n in [68558,68559]:
        menu=ops["OnScene00010" if n==68558 else "OnScene00004"]
        assert any(x[3]=="Menu"for x in menu) and sum("_A1_" in str(x[3])for x in menu)==(3 if n==68558 else 2)
    if n==68559:
        assert [ev[i][3]for i in (42,81,102)]==["GetQuestUI8BL","GetQuestUI8AL","GetQuestUI8BH"]
        assert [ev[i][2]for i in (51,90,111)]==[1,2,3] and ops["IsTodoChecked"][12][3]=="GetQuestUI8AH"
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=step["areaRows"][0]["rows"]
        area=(621 if stage in (1,255) else 738) if n==68502 else 639 if n==68558 and stage==2 else 628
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
        if (n,stage)==(68502,3):
            assert marker==[7081707]*2 and targets==[1024118,1024113] and step["targetEobj"][0]["eobjId"]==2009058
            add(10,1,2009058,7080997,marker[0],1)
            add(11,1,1024118,7080996,marker[1],0)
            continue
        if (n,stage)==(68558,2):
            assert marker==[7178338] and targets==[1020463]
            add(3,15,5020000,0,marker[0],0)
            continue
        multi=(n,stage)==(68559,1)
        assert len(targets)==len(marker)==(3 if multi else 1)
        for j,actor in enumerate(targets):
            level,=[i for i,l in levels.items() if l==dict(Type=8,Object=actor,Territory=area)]
            slot,=[i for i in range(64)if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
            bit=0 if stage==255 or (n,stage)==(68502,1) else j+1
            if bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            add(slot,1,actor,level,marker[j],bit)
    exp=20
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and (n==68559 or not k["rewards"]["items"]) and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    if n==68559:
        item,=k["rewards"]["items"]
        assert t["Reward[0]"]==item["itemId"]==9738 and t["ItemCountReward[0]"]==item["count"]==1
        fixed="new(9738,1,false)"
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/gate-68082/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (GateTrailManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (HallInquiryManaged(questId)) return Refuse("'+action+'",questId,"hallinquiry-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","HallInquirySettlement",body.replace("PaySun","PayHallInquiry"))
patch=walking.write_patch(HERE/"hallinquiry.patch","EventHallInquiry",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/gate-68082/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"hallinquiry.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==18 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
