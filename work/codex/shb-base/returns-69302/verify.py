from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="2c359115"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69302,69318,69545]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==80
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    films={69302:{17:[2241],22:[2242]},69318:{12:list(range(2334,2339))},69545:{12:[2427],35:[2428,2429]}}[n]
    for sc,ids in films.items():
        assert [tab[x[3]]for x in ops[f"OnScene{sc:05d}"]if str(x[3]).startswith("NCUT_")]==ids
    if n==69318:
        assert tab[ev[118][3]]==351 and ev[116][3]=="GetCurrentTerritoryType" and ev[121][3]=="GetQuestBitFlag8"
        for sc in (3,10,13,20,24):assert any(x[3]=="YesNo"for x in ops[f"OnScene{sc:05d}"])
        assert any(x[3]=="CancelEventScene"for x in ops["OnScene00003"])
    else:
        tr=ops["getNpcTradeItemInfo"]
        for pc,actor,item in ([(22,1032513,2002970)]if n==69302 else [(26,1014578,2003057),(52,1035363,2003057)]):
            assert tab[tr[pc-4][3]]==actor and tab[tr[pc][3]]==item and tr[pc+1][2]==1
        for sc,pc,id_ in ([(22,2,69328)]if n==69302 else [(25,4,67248),(35,3,68693),(35,9,69372)]):
            code=ops[f"OnScene{sc:05d}"]
            assert code[pc-1][3]=="IsQuestCompleted" and tab[code[pc][3]]==id_
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        slots={69302:[3,8,13,18],69318:[1,10,20],69545:[2,7,13,20,27]}[n]
        for slot in [slots[-1 if stage==255 else stage-1]]:
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            m,=marker
            area=levels[m]["Territory"]
            assert t[a+"ActorSpawnSeq"]==stage
            if kind==15:
                assert (n,stage,actor,area)==(69318,2,5020000,351)
                assert levels[m]["Type"]==51
                level=0
            else:
                assert kind==1 and actor in [z["enpcBaseId"] for z in step["targetEnpc"]]+[z["eobjId"] for z in step["targetEobj"]]
                assert levels[m]==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=area)
                level=m
            bit=int(stage!=255)
            if bit and kind==1:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=20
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
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/patients-69211/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (PatientVisitManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (ReturnVisitManaged(questId)) return Refuse("'+action+'",questId,"returnvisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","ReturnVisitSettlement",body.replace("PaySun","PayReturnVisit"))
patch=walking.write_patch(HERE/"returnvisit.patch","EventReturnVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/patients-69211/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"returnvisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
    (tree/"src/Reimagined.Runs/StoryFixture.cs").write_bytes((HERE/"StoryFixture.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==21 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
