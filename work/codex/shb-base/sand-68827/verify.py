from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="5ed553d0"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68827,68833]):
    assert not k["enabled"] and k["requirements"]["previous"]==[68817 if n==68827 else 68832] and k["level"]==70
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    info=ops["getNpcTradeItemInfo"]
    trade,movie,item=(2,5,2002542) if n==68827 else (34,30,2002452)
    assert [(tab[x[3]],info[i+1][2]) for i,x in enumerate(info) if x[3]=="ITEM0"]==[(item,1)]
    assert any(x[3]=="NpcTrade"for x in ops[f"OnScene{trade:05d}"])
    code=ops[f"OnScene{movie:05d}"]
    assert [tab[code[i+1][3]]for i,x in enumerate(code)if x[3]=="PlayCutScene"]==[1969 if n==68827 else 1972]
    if n==68827:
        assert tab["TERRITORYTYPE0"]==815 and ev[8][3]=="BASE_ID_TERRITORY_TYPE"
        assert not any(x[3] in ["SEQ_1","SEQ_2"]for x in ev)
    else:
        assert tab["EVENTACTION0"]==32 and not any(x[3]=="SEQ_7" for x in ev)
        assert [ops["GetEventItems"][i][3]for i in (35,46,57,68)]==["GetQuestUI8BH"]*4
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=819 if n==68827 and stage<3 else 815
        slot={68827:[0,1,2,4,11,18,26],68833:[1,4,8,13,18,24,27,28]}[n][-1 if stage==255 else stage-1]
        a=f"QuestListenerParams[{slot}]."
        actor=t[a+"Listener"]
        kind=t[a+"QuestUInt8A"]
        assert t[a+"ActorSpawnSeq"]==stage
        m=marker[0]
        if kind==15:
            assert actor==5020000 and m==8052042 and levels[m]==dict(Type=51,Object=0,Territory=819)
            level=0
        else:
            assert kind==1 and actor in [z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]
            level=m
            assert levels[m]==dict(Object=actor,Territory=area,Type=45 if actor>=2000000 else 8)
        bit=0 if stage==255 or n==68827 and stage<=3 or n==68833 and stage==7 else 1
        if bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==1 for i,x in enumerate(ev[:-13]))
        rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
        generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["optionalItems"] and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert not fixed
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[]))
    plans.append(f"            {n}=>new Payout({gil},400,[],[]),\n")
assert len(proof)==2
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/cards-68824/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (TableRoundManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (SandStepsManaged(questId)) return Refuse("'+action+'",questId,"sandsteps-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","SandStepsSettlement",body.replace("PaySun","PaySandSteps"))
patch=walking.write_patch(HERE/"sandsteps.patch","EventSandSteps",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/cards-68824/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"sandsteps.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==8 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
