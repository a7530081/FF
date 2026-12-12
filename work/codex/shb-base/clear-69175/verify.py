from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="145611e2"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69175]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==78
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    assert tab["STATUS0"]==416 and tab["ITEM0"]==2002610
    use=ops["IsEventItemUsable"]
    assert use[9][3]=="SEQ_3"
    for j,i in enumerate((12,28,44)):
        assert tab[use[i][3]]==1030235+j and use[i+3][3]=="ITEM0"
        assert use[i+6][3]=="GetQuestBitFlag8" and use[i+8][2]==j+1
    for sc in range(12,18):
        assert ops[f"OnScene{sc:05d}"][1][3]=="STATUS0"
    assert ops["GetTodoArgs"][29][3]=="GetQuestUI8AL" and ops["GetTodoArgs"][32][2]==3
    code=ops["OnScene00020"]
    assert sum("_A1_"in str(x[3])for x in ops["OnScene00003"])==2
    assert sum("_A2_"in str(x[3])for x in code)==3
    decoded=read(WORK.parents[1]/"data/story/scenes/69175.json")["scenes"][-1]
    assert decoded["scene"]==20
    methods={x["i"]:x.get("method") for x in decoded["steps"]}
    for pc,i,method in [(1512,330,"QuestReward"),(1519,331,"QuestCompleted")]:
        op,reg,name,_=code[pc]
        assert op=="LOADK" and name==methods[i]==method
        assert code[pc+1][0]=="SELF" and code[pc+1][3]==reg
    assert code[1517][0]=="TEST" and code[1518]==("JMP",0,1525,0)
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=20 if stage==255 else 0
        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=814
        slots=[[1],[6],[11,13,15],[17]][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage and kind==(8 if stage==3 else 1)
            m=marker[j]
            if stage==3:assert actor==1030235+j
            else:assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]
            level,=[i for i,l in levels.items()if l==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=area)]
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=0 if stage==255 else j+1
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
assert len(proof)==1
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/boards-69169/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (BoardVisitManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (ClearVisitManaged(questId)) return Refuse("'+action+'",questId,"clearvisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","ClearVisitSettlement",body.replace("PaySun","PayClearVisit"))
patch=walking.write_patch(HERE/"clearvisit.patch","EventClearVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/boards-69169/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"clearvisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==36 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
