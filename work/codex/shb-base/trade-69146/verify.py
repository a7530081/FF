from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="d2a10e4e"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69146,69147]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==76
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==69146:
        story=read(WORK.parents[1]/"data/story/msq/quests/69146.json")
        actors={o["id"]:o["name"] for o in story["scriptActors"]}
        sysmsg=story["text"]["system"]
        for i,actor in enumerate((1027918,1027919,1027917)):
            o=story["itemsUsed"][i]
            assert o["eventItemId"]==2002556+i and actors[actor] in sysmsg[i]["text"] and o["name"][2:] in sysmsg[i]["text"]
        assert [o["text"]for o in sysmsg[4:7]]==["索道","飛空艇","鐵軌"]
        code=ops["OnScene00016"]
        assert [code[i][2]for i in (45,66,94,98)]==[95,95,99,18] and code[99][3]=="QuestReward"
        assert [tab[ev[i][3]]for i in (44,50,56,89)]==[1027917,1027918,1027919,1029617]
        assert not any(x[3]=="SEQ_1"for x in ev)
        assert ops["GetTodoArgs"][21][3]=="GetQuestUI8AL" and ops["GetTodoArgs"][24][2]==3
        trade=ops["getNpcTradeItemInfo"]
        assert tab[trade[18][3]]==1029617 and ops["GetNpcTradeItems"][19][2]==3
        for j,i in enumerate((22,39,56)):
            assert tab[trade[i][3]]==2002556+j and trade[i+1][2]==1
            for pc in (19+5*j,40+5*j):
                assert ops["GetEventItems"][pc][3]==trade[i][3]
                assert ops["GetEventItems"][pc+1][3]=="GetQuestUI8"+("BH","BL","CH")[j]
        assert sum("_A1_"in str(x[3])for x in ops["OnScene00016"])==3
    else:
        assert ops["GetTodoArgs"][29][3]=="GetQuestUI8AL" and ops["GetTodoArgs"][32][2]==3
        assert [tab[f"EVENTACTION{i}"]for i in (0,1)]==[21,53]
        assert tab[ev[261][3]]==t["QuestListenerParams[20].ConditionValue"]==8005228
        assert t["QuestListenerParams[20].Listener"]==10882 and t["QuestListenerParams[20].ActorSpawnSeq"]==5
        assert levels[8005228]==dict(Type=9,Object=10882,Territory=815)
        for sc in (25,26):assert any(x[3]=="IsBattleNpcTriggerOwner"for x in ops[f"OnScene{sc:05d}"])
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"

        marker=[i for ar in step["areaRows"]for i in ar["rows"]]
        area=815
        slots={69146:[[2],[3,4,5],[10]],69147:[[3],[7],[10,11,12],[16],[19],[21]]}[n][-1 if stage==255 else stage-1]
        for j,slot in enumerate(slots):
            a=f"QuestListenerParams[{slot}]."
            actor=t[a+"Listener"]
            kind=t[a+"QuestUInt8A"]
            assert t[a+"ActorSpawnSeq"]==stage and kind==1
            m=marker[j]
            assert actor in [z["enpcBaseId"]for z in step["targetEnpc"]]+[z["eobjId"]for z in step["targetEobj"]]
            optionsLv=[i for i,l in levels.items()if l==dict(Type=45 if actor>=2000000 else 8,Object=actor,Territory=area)]
            if actor==1027919:
                assert not optionsLv
                level=0
            else:level,=optionsLv
            if m!=level:assert levels[m]==dict(Type=51,Object=0,Territory=area)
            bit=0 if stage==255 or n==69146 else j+1
            if stage==5:assert tab[ev[248][3]]==actor and ev[251][3]=='GetQuestBitFlag8' and ev[253][2]==1
            elif bit:assert any(tab.get(x[3])==actor and ev[i+11][3]=="GetQuestBitFlag8" and ev[i+13][2]==bit for i,x in enumerate(ev[:-13]))
            rows.append([stage,slot,kind,actor,level,m,bit,scene,area])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    exp=400
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==exp and not k["rewards"]["systemRewards"]
    fixed=k["rewards"]["items"]
    assert [(o["itemId"],o["count"])for o in fixed]==([(26859,1)]if n==69147 else [])
    if fixed:assert t["Reward[0]"]==26859 and t["ItemCountReward[0]"]==1
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed="new(26859,1,false)" if fixed else ""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},{exp},[{fixed}],[{awards}]),\n")
assert len(proof)==2
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"shb-base/aid-69143/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (AidVisitManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (TopicVisitManaged(questId)) return Refuse("'+action+'",questId,"topicvisit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","TopicVisitSettlement",body.replace("PaySun","PayTopicVisit"))
patch=walking.write_patch(HERE/"topicvisit.patch","EventTopicVisit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"shb-base/aid-69143/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"topicvisit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==72 and result["denied"]>480,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
