from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="fbd21abe"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68838,68839,68840]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==72
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==68838:
        assert tab["TERRITORYTYPE0"]==844 and tab["CUTSCENE0"]==1982
        assert ops["getNpcTradeItemInfo"][26][3]=="ITEM0" and ops["getNpcTradeItemInfo"][27][2]==1
        assert any(x[3]=="NpcTrade" for x in ops["OnScene00018"])
        assert sum("_A1_" in str(x[3])for x in ops["OnScene00023"])==2
    if n==68839:
        assert tab["ACTOR6"]==5010000 and tab["CUTSCENE0"]==1983
        u=ops["IsEventItemUsable"]
        assert [u[i][3]for i in (9,12,15,18)]==["SEQ_4","ACTOR6","ITEM0","GetQuestBitFlag8"] and u[20][2]==1
        assert not any(x[3]=="SEQ_3" for x in ev)
        assert levels[tab["EVENTRANGE0"]]==dict(Type=49,Object=5000000,Territory=819)
        assert tab["EVENTRANGE0"]==7926469
    if n!=68840:
        code=ops["OnScene00019" if n==68838 else "OnScene00009"]
        assert [tab[x[3]]for x in code if x[3] in ("EVENT_PICTURE0","EVENT_PICTURE1")]==([792,793] if n==68838 else [727,728])
        assert tab["ITEM0"]==(2002530 if n==68838 else 2002531)
        assert [ops["GetEventItems"][i][3]for i in (25,36)]==["GetQuestUI8BH"]*2
    else:
        assert tab["MOUNT0"]==198 and [tab[f"EVENTRANGE{i}"]for i in [0,1]]==[7943934,7943955]
        for f,i in [("IsQualified",19),("IsQualified",34),("OnScene00004",3),("OnScene00011",3)]:
            assert ops[f][i][3]=="IsMount" and ops[f][i+1][3]=="MOUNT0"
        assert ops["OnScene00011"][34][3]=="Dismount"
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=813 if n==68840 else 844 if n==68838 and stage==1 else 819
        slots={68838:[[0],[1],[6],[13],[17]],68839:[[2],[6],[9],[10,11],[13]],68840:[[0],[2],[9],[20],[26]]}[n][-1 if stage==255 else stage-1]
        for slot in slots:
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage
            m=marker[0]
            if actor==5010000:
                assert kind in (1,8) and t[a+"ConditionValue"]==0
                level=0
            elif kind==15:
                assert actor==5020000
                level=0
            elif kind==10:
                level=t[a+"ConditionValue"]
                assert level==tab[f"EVENTRANGE{stage-2}"] and levels[level]==dict(Type=49,Object=5000000,Territory=area)
            else:
                assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]
                level,=[i for i,l in levels.items()if l==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=area)]
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=0 if stage==255 or kind==15 or (n,stage)==(68839,3) else 1
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["optionalItems"] and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(z["itemId"],z["count"])for z in fixed]=={68838:[],68839:[(26836,1)],68840:[(26835,1)]}[n]
    if fixed:assert t["Reward[0]"]==fixed[0]["itemId"] and t["ItemCountReward[0]"]==1
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[x["itemId"]for x in fixed]))
    award=",".join("new(%d,1,false)"%x["itemId"]for x in fixed)
    plans.append(f"            {n}=>new Payout({gil},400,[{award}],[]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/sand-68827/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (SandStepsManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (LibraryRideManaged(questId)) return Refuse("'+action+'",questId,"libraryride-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","LibraryRideSettlement",body.replace("PaySun","PayLibraryRide"))
patch=walking.write_patch(HERE/"libraryride.patch","EventLibraryRide",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/sand-68827/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"libraryride.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==24 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
