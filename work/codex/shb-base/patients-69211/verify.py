from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="00a9ebf8"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69211,69214,69215]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==80
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==69211:
        assert tab["TERRITORYTYPE0"]==844 and tab["CUTSCENE0"]==2188 and tab["ITEM0"]==2002904
        assert k["steps"][0]["targetEnpc"][0]["territoryId"]==813
        use=ops["IsEventItemUsable"]
        assert use[9][3]=="SEQ_4" and ops["GetTodoArgs"][40][2]==3
        for j,i in enumerate((12,28,44)):
            assert tab[use[i][3]]==[1027939,1027910,1027909][j] and use[i+3][3]=="ITEM0"
            assert use[i+6][3]=="GetQuestBitFlag8" and use[i+8][2]==j+1
    elif n==69214:
        q=read(WORK.parents[1]/"data/story/msq/quests/69214.json")
        names={o["id"]:o["name"]for o in q["scriptActors"]}
        tr=ops["getNpcTradeItemInfo"]
        assert tab[tr[14][3]]==1031746
        for j,i in enumerate((18,35,52)):
            actor=tab[ev[(38,68,74)[j]][3]]
            item=q["itemsUsed"][j]
            msg=q["text"]["system"][j+1]["text"]
            assert names[actor] in msg and item["name"][2:] in msg
            assert actor==[1027544,1029990,1027602][j]
            assert item["eventItemId"]==tab[tr[i][3]]==2002917+j and tr[i+1][2]==1
        assert [ops["GetEventItems"][i][3][-2:]for i in (15,20,25,36,41,46)]==["CH","CL","DH","BH","BL","CH"]
    else:
        assert not any(x[3]=="SEQ_3"for x in ev)
        assert ops["OnScene00009"][582][3]=="Menu" and ops["OnScene00009"][587][3]==1
        assert tab["CUTSCENE0"]==2191
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=(844 if stage<3 else 815) if n==69211 else (820 if n==69214 else 814)
        slots={69211:[[0],[1],[6],[13,15,17],[24]],69214:[[1,6,7],[8]],69215:[[1],[4],[7],[8],[12],[14]]}[n][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            m=marker[j]
            assert t[a+"ActorSpawnSeq"]==stage and kind==({(69211,1):15,(69211,4):8}.get((n,stage),1))
            if kind==15:
                assert actor==5020000 and ev[8][3]=="BASE_ID_TERRITORY_TYPE"
                level=0
            else:
                assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]
                matches=[i for i,l in levels.items()if l==dict(Type=8,Object=actor,Territory=area)]
                if actor==1027602:
                    assert not matches
                    level=0
                else:level,=matches
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=0 if stage==255 or n==69214 or kind==15 or (n,stage)==(69215,3) else j+1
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
for line in (WORK/"shb-base/desks-69189/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (DeskVisitManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (PatientVisitManaged(questId)) return Refuse("'+action+'",questId,"patientvisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","PatientVisitSettlement",body.replace("PaySun","PayPatientVisit"))
patch=walking.write_patch(HERE/"patientvisit.patch","EventPatientVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/desks-69189/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"patientvisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==144 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
