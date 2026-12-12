from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="aacc8e33"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68823,68824,68825]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==70
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==68824:
        for i in (7,9):
            r=ops[f"OnScene{i:05d}"]
            assert r[236][3]=="random" and r[469][3]=="Menu"
            assert [r[j][0]for j in (352,355,360,363,365,370)]==["ADD"]*4+["SUB"]*2
            assert [r[j][2]for j in (368,373,375)]==[1,2,3]
            assert r[365][2:]==(29,30) and any(x[3]=="CancelEventScene" for x in r)
        assert [i for i,z in native.rows("Emote",["Name"]).items()if z["Name"]=="跳舞"]==[11]
        assert tab["EVENTRANGE0"]==7929707 and tab[ev[74][3]]==5010000
        assert not any(x[3]in ("SEQ_2","SEQ_3","SEQ_4","SEQ_6") for x in ev)
    if n==68825:
        info=ops["getNpcTradeItemInfo"]
        assert [(tab[info[i][3]],info[i+1][2]) for i in [18,35]]==[(2002576,1),(2002577,1)]
        assert [ops["GetEventItems"][i][3][-2:]for i in [15,20,31,36]]==["BH","BL","BH","BL"]
        assert any(x[3]=="NpcTrade"for x in ops["OnScene00004"])
    for s in {68823:[6,10],68824:[18],68825:[9]}[n]:
        r=ops[f"OnScene{s:05d}"]
        idx,=[i for i,x in enumerate(r)if x[3]=="Menu"]
        assert all("_A" in r[idx+j][3] for j in [2,3])
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=820
        slot={68823:[1,3,7],68824:[1,4,5,6,8,12,13],68825:[0,2,5,8]}[n][-1 if stage==255 else stage-1]
        a=f"QuestListenerParams[{slot}]."
        actor=t[a+"Listener"]
        kind=t[a+"QuestUInt8A"]
        assert t[a+"ActorSpawnSeq"]==stage
        m,=marker
        if kind==2:
            assert actor==5010000 and t[a+"ConditionType"]==4 and t[a+"ConditionValue"]==7929707
            level=7929707
            assert levels[level]==dict(Object=5000000,Territory=820,Type=49)
        else:
            assert kind==1 and actor in [z["enpcBaseId"]for z in step["targetEnpc"]]
            level,=[i for i,l in levels.items()if l==dict(Object=actor,Territory=820,Type=8)]
        if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=820)
        bit=0 if stage==255 or n==68824 and stage not in (1,5) else 1
        if bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==1 for i,x in enumerate(ev[:-13]))
        rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
        generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["optionalItems"] and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(z["itemId"],z["count"])for z in fixed]==([(26829,1)]if n==68823 else [])
    if fixed:assert t["Reward[0]"]==26829 and t["ItemCountReward[0]"]==1
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[x["itemId"]for x in fixed]))
    award="new(26829,1,false)" if fixed else ""
    plans.append(f"            {n}=>new Payout({gil},400,[{award}],[]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/shore-68820/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (ShoreVisitManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (TableRoundManaged(questId)) return Refuse("'+action+'",questId,"tableround-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","TableRoundSettlement",body.replace("PaySun","PayTableRound"))
patch=walking.write_patch(HERE/"tableround.patch","EventTableRound",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/shore-68820/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"tableround.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==24 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
