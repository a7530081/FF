from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="2e4707bd"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68874,68875]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==75
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    use=ops["IsEventItemUsable"]
    assert [use[i][3]for i in (9,15,18)]==["SEQ_2","ITEM0","GetQuestBitFlag8"] and use[20][2]==1
    assert (tab[use[12][3]],tab["ITEM0"],tab["EVENTACTION0"],tab["POPRANGE0"])==((1029250,2002553,72,8047946) if n==68874 else (5010000,2002554,30,7928432))
    assert levels[tab["POPRANGE0"]]==dict(Type=40,Object=0,Territory=817)
    if n==68875:
        assert tab[ev[104][3]]==5010000
        assert sum("_A1_"in str(x[3])for x in ops["OnScene00032"])==2
        for sc,film in ((2,2012),(23,2013)):
            assert [tab[x[3]]for x in ops[f"OnScene{sc:05d}"] if str(x[3]).startswith("NCUT_EVENT")]==[film]
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=817
        slots={68874:[[4],[7],[9],[11],[13]],68875:[[1],[10],[19],[28],[38]]}[n][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage
            m=marker[j]
            assert kind==(8 if stage==2 else 1)
            if stage==2:assert tab[use[12][3]]==actor
            if actor==5010000:
                assert t[a+"ConditionValue"]==817
                level=0
                assert levels[m]==dict(Type=51,Object=0,Territory=817)
            else:
                assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]
                level=m
                assert levels[m]==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=817)
            bit=int(stage!=255)
            if bit and stage!=2:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==1 for i,x in enumerate(ev[:-13]))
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
for line in (WORK/"shb-base/four-items-68871/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (FourItemsManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (CareVisitManaged(questId)) return Refuse("'+action+'",questId,"carevisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","CareVisitSettlement",body.replace("PaySun","PayCareVisit"))
patch=walking.write_patch(HERE/"carevisit.patch","EventCareVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/four-items-68871/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"carevisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==16 and result["denied"]>450,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
