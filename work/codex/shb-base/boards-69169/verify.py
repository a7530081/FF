from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="39760b13"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69169,69173]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==78
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==69169:
        assert [tab["ITEM"+str(j)]for j in range(3)]==[2002635,2002633,2002634]
        assert tab["EVENTACTION0"]==3 and tab[ev[134][3]]==1027441
        assert ops["GetTodoArgs"][29][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][32][2]==3
        for pc,suffix in zip((25,30,35,46,51,56,67,72,77),("CH","CL","DH","BH","BL","CH","BH","BL","CH")):
            assert ops["GetEventItems"][pc][3]=="GetQuestUI8"+suffix
        code=ops["OnScene00031"]
        assert [i for i,x in enumerate(code) if x[3]=="CancelEventScene"]==[46,62,78,214,230,237]
        assert code[81][3]==6 and code[82][2]==201 and code[169][3]=="Menu"
        assert [sum(v in str(x[3])for x in code)for v in ("_A1_","_A2_")]==[9,2]
        story=read(WORK.parents[1]/"data/story/msq/quests/69169.json")
        assert any(o["key"]=="A1_000_006" and o["text"]=="106塊"for o in story["text"]["system"])
    else:
        code=ops["OnScene00005"]
        assert code[370][3]=="IsQuestCompleted" and tab[code[371][3]]==68803 and code[374][2]==654
        assert [i for i,x in enumerate(code)if x[3]=="Menu"]==[375,654,885]
        assert code[502]==("LOADBOOL",6,1,0) and code[809][2]==1130
        for sc,trial in ((12,34),(17,35)):
            code=ops[f"OnScene{sc:05d}"]
            assert tab[code[17][3]]==trial and code[20][3]=="SNIPE_RESULT_SUCCESS" and code[23][3]=="CancelEventScene"
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=814
        slots={69169:[[0],[7],[15,16,17],[26],[35]],69173:[[3],[7],[9],[12],[15]]}[n][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage and kind==1
            m=marker[j]
            assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]
            level,=[i for i,l in levels.items()if l==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=area)]
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=0 if stage==255 or slot==15 and stage==3 else j+1
            if bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(o["itemId"],o["count"])for o in fixed]==([(26872,1)]if n==69173 else [])
    if fixed:assert t["Reward[0]"]==26872 and t["ItemCountReward[0]"]==1
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed="new(26872,1,false)" if fixed else ""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==2
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/road-69166/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (RoadVisitManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (BoardVisitManaged(questId)) return Refuse("'+action+'",questId,"boardvisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","BoardVisitSettlement",body.replace("PaySun","PayBoardVisit"))
patch=walking.write_patch(HERE/"boardvisit.patch","EventBoardVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/road-69166/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"boardvisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==21 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
