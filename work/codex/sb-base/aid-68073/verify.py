from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="7e70b48d"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68073,68074,68079]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==68
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n in [68073,68074]:
        assert tab["EVENTACTION0"]==35
        assert any(x[:1]==("LOADK",) and x[2]==3 for x in ops["GetTodoArgs"])
        start=188 if n==68073 else 110
        assert [tab[ev[i][3]]for i in range(start,start+18,6)]==([1020617,1020618,1020619] if n==68073 else [1020623,1023834,1023835])
        for i in range(start,start+18,6):assert ev[i+3][0]=="LOADBOOL" and ev[i+3][2]==1
    if n==68073:
        assert tab["EVENTACTION1"]==36 and tab["EOBJECT0"]==2008944
        assert [tab[ops["OnScene00036"][i][3]]for i in (3,9)]==[1473,1474]
        for i in [14,27,32,42,49]:
            code=ops[f"OnScene{i:05d}"]
            assert any("AREA_WARP_YESNO" in str(x[3]) for x in code) and any(x[3]=="CancelEventScene" for x in code)
    if n==68079:
        menu=ops["OnScene00008"]
        assert menu[20][3]=="Menu" and [menu[i][3]for i in [26,39,69]]==[1,2,3]
        assert [i for i,x in enumerate(menu)if x[3]=="CancelEventScene"]==[36,79,82]
        assert menu[68][0]=="JMP" and menu[68][2]==84
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=step["areaRows"][0]["rows"]
        area=620
        def add(slot,kind,actor,level,m,bit):
            a=f"QuestListenerParams[{slot}]."
            assert [t[a+f]for f in ["ActorSpawnSeq","Listener","QuestUInt8A"]]==[stage,actor,kind]
            if kind in [5,10]:assert t[a+"ConditionType"]==3 and t[a+"ConditionValue"]==level
            typ=45 if kind==1 and actor>=2000000 else {1:8,15:51,5:9,10:49}[kind]
            assert levels[level]==dict(Type=typ,Object=actor,Territory=area)
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
        targets=[z["enpcBaseId"]for z in step["targetEnpc"]]
        multi=(n,stage) in [(68073,3),(68074,2)]
        if n==68073 and stage!=1:
            assert marker[-1]==6990273 and levels[marker[-1]]==dict(Type=45,Object=2008944,Territory=620)
            marker=marker[:-1]
        if (n,stage)==(68073,3):
            assert not targets and marker==[6858361]*3
            targets=[1020617,1020618,1020619]
        assert len(targets)==len(marker)==(3 if multi else 1)
        for j,actor in enumerate(targets):
            level,=[i for i,l in levels.items() if l==dict(Type=8,Object=actor,Territory=620)]
            slot,=[i for i in range(64)if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
            bit=0 if stage==255 or multi else 1
            if bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            add(slot,1,actor,level,marker[j],bit)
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
for line in (WORK/"sb-base/range-pairs-68065/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (TwinTrailManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (FieldAidManaged(questId)) return Refuse("'+action+'",questId,"fieldaid-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","FieldAidSettlement",body.replace("PaySun","PayFieldAid"))
patch=walking.write_patch(HERE/"fieldaid.patch","EventFieldAid",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/range-pairs-68065/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"fieldaid.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==18 and result["denied"]>850,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
