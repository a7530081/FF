from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="b2c00ddc"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67155,67157,67158]):
    issuer,npc,level,slot,scene,gil,prior={
        67155:(1012664,1012077,5814707,11,15,1923,67154),
        67157:(1012080,1012080,5814710,8,10,545,67155),
        67158:(1012083,1012083,5814718,12,18,485,67155)}[n]
    assert not k["enabled"] and k["requirements"]["previous"]==[prior]
    assert k["receiver"]["enpcBaseId"]==npc==t[f"QuestListenerParams[{slot}].Listener"]
    assert tab["ACTOR0"]==issuer
    ev=ops["IsAcceptEvent"]
    seq=ops[f"OnScene{scene:05d}"]
    pc,=[i for i,x in enumerate(seq) if x[3]=="QuestReward"]
    assert seq[pc+6][3]=="QuestCompleted"
    def check(i,obj,kind=8,area=400):
        l=short.u.native("Level",{i})[i]
        assert (l["Object"],l["Type"],l["Territory"])==(obj,kind,area)
    check(level,npc)
    if n==67155:
        check(3854439,1000460,8,133)
        check(5858242,1012846,8,133)
        check(5858228,1012667)
        assert ev[38][3]=="ACTOR3" and tab["ACTOR3"]==1000460
        for i in (12,42,78,114):
            assert ev[i][3]=="GetQuestUI8AL" and ev[i+7][3]=="GetQuestBitFlag8" and ev[i+9][2]==1
        assert ops["OnScene00004"][15][3]=="YesNo" and ops["OnScene00004"][24][3]=="CancelEventScene"
        assert tab[ops["OnScene00005"][3][3]]==821 and tab[ops["OnScene00012"][3][3]]==822
    elif n==67157:
        check(5864420,5000000,49)
        assert ev[11][3]=="GetQuestBitFlag8" and ev[13][2]==1
        for j,(obj,pos) in enumerate([(4483,5864425),(4483,5864426),(5053,5937954)]):
            check(pos,obj,9)
            assert tab[f"ENEMY{j}"]==pos==t[f"QuestListenerParams[{j+1}].ConditionValue"]
            i=25+j*13
            assert ev[i][3]=="GetQuestUI8AL" and ev[i-1][2]==3 and ev[i+3][0]=="LT"
    else:
        for i,(obj,pos) in enumerate([(1015174,5939787),(1012079,5814709),(1012081,5814711)],1):
            check(pos,obj)
            assert t[f"QuestListenerParams[{i}].Listener"]==obj
        check(5858373,2005456,45)
        assert tab["EVENT_ACTION_SEARCH"]==1 and tab["EOBJECT0"]==2005456
        assert ops["GetTodoArgs"][13][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][16][2]==3
        assert [ev[i][3]for i in (42,84,120)]==["GetQuestUI8BL","GetQuestUI8AL","GetQuestUI8AL"]
        assert ops["OnScene00017"][34][3]=="NpcTrade" and tab["ITEM0"]==2001583
        assert ops["getNpcTradeItemInfo"][26][3]=="ITEM0" and ops["getNpcTradeItemInfo"][27][2]==1
        assert all(ops["GetEventItems"][i][3]=="GetQuestUI8BH" for i in (25,36))
    siblings=[tab[seq[i+1][3]]for i,x in enumerate(seq)if x[3]=="IsQuestCompleted"]
    assert siblings=={67155:[],67157:[67156,67158],67158:[67156,67157]}[n]
    assert k["rewards"]["gil"]==gil and k["rewards"]["expFactor"]==400
    options=k["rewards"]["optionalItems"]
    assert len(options)==5
    proof.append(dict(Id=n,Issuer=issuer,Npc=npc,Level=level,Slot=slot,Scene=scene,Gil=gil,
        Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options],digest=digest,pc=pc,siblings=siblings))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (BranchManaged(questId)) return Refuse("'+action+'",questId,"branch-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","BranchSettlement",body.replace("PaySun","PayBranch"))
patch=walking.write_patch(HERE/"branch.patch","EventBranch",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"branch.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==36 and result["chains"]==12 and result["high"]==30 and result["denied"]>1000
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
