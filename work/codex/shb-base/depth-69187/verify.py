from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="8c2d4dab"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69187,69188]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==80
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    assert not any(x[3]=="SEQ_1"for x in ev)
    assert tab["TERRITORYTYPE0"]==818
    if n==69187:
        tr=ops["getNpcTradeItemInfo"]
        assert tab[tr[10][3]]==1027757 and tab[tr[14][3]]==2002675 and tr[15][2]==1
        assert levels[7952485]==dict(Type=49,Object=5000000,Territory=818)
        for sc,film in [(4,2061),(40,2062)]:
            assert [tab[x[3]]for x in ops[f"OnScene{sc:05d}"]if str(x[3]).startswith("CUTSCENE")]==[film]
    else:
        assert [tab[ev[i][3]]for i in (128,149,170)]==[1030551,1030552,1030553]
        assert tab["EVENTACTION0"]==54 and ops["GetTodoArgs"][32][2]==3
        for sc in (8,9):assert any(x[3]=="Menu"for x in ops[f"OnScene{sc:05d}"])
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=818
        slots={69187:[[0],[1],[3],[11],[16],[22],[29],[36],[44]],69188:[[5],[6],[13,14,15],[17]]}[n][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            m=marker[j]
            assert t[a+"ActorSpawnSeq"]==stage and kind==(10 if stage==8 else 1)
            if stage==8:
                level=t[a+"ConditionValue"]
                assert level==tab[ev[326][3]]==7952485 and m==7952488
            else:
                if n==69188 and stage==3:assert actor==1030551+j
                else:assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]
                level,=[i for i,l in levels.items()if l==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=area)]
            if level!=m:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=0 if stage in (1,255) else j+1
            if bit:assert any(tab.get(x[3])==(level if stage==8 else actor) and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=20
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    reward=25187 if n==69187 else 25189
    assert [(o["itemId"],o["count"])for o in fixed]==[(reward,2)]
    assert t["Reward[0]"]==reward and t["ItemCountReward[0]"]==2
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=f"new({reward},2,false)"
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==2
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/roles-69184/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (RoleGateManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (DepthVisitManaged(questId)) return Refuse("'+action+'",questId,"depthvisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","DepthVisitSettlement",body.replace("PaySun","PayDepthVisit"))
patch=walking.write_patch(HERE/"depthvisit.patch","EventDepthVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/roles-69184/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"depthvisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==192 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
