from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="392eb3d1"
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
import subprocess,difflib
plans=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67148,67150]):
    stage,item,need,slot,trade,pc,npc,level,scene,gil,threshold=(
        (2,2001580,3,3,6,22,1012629,5856606,7,560,48) if n==67148 else
        (3,2001579,1,15,27,26,1011931,5802670,35,479,147))
    assert k["requirements"]["previous"]==[n-1] and not k["enabled"]
    assert k["steps"][stage]["todos"][0]["qty"]==need
    ev=ops["IsAcceptEvent"]
    assert ev[threshold][3]=="GetQuestUI8BH" and ev[threshold-1][2]==need and ev[threshold+3][0]=="LT"
    assert tab["ENEMY0"]==4467==t[f"QuestListenerParams[{slot}].Listener"]
    assert t[f"QuestListenerParams[{slot}].ConditionValue"]==0
    r=ops["getNpcTradeItemInfo"]
    assert tab[r[pc-4][3]]==npc and r[pc][3]=="ITEM0" and tab["ITEM0"]==item and r[pc+1][2]==need
    assert ops[f"OnScene{trade:05d}"][37][3]=="NpcTrade"
    seq=ops[f"OnScene{scene:05d}"]
    reward,=[i for i,x in enumerate(seq) if x[3]=="QuestReward"]
    assert seq[reward+6][3]=="QuestCompleted"
    inv=ops["GetEventItems"]
    assert [inv[i+1][3] for i,x in enumerate(inv) if x[3]=="ITEM0"]==["GetQuestUI8BH"]*2
    levels=short.u.native("Level",{level,5856638,5802613,5802616,5802668,5887779})
    assert (levels[level]["Object"],levels[level]["Territory"],levels[level]["Type"])==(npc,398,8)
    assert levels[5856638]["Type"]==51 and levels[5856638]["Territory"]==398
    if n==67150:
        assert ops["GetTodoArgs"][13][3]=="GetQuestUI8AL" and ops["GetTodoArgs"][16][2]==3
        for i,pos in enumerate([5802613,5802616,5802668]):
            assert levels[pos]["Object"]==1011928+i==t[f"QuestListenerParams[{2+i}].Listener"]
        assert levels[5887779]["Object"]==1013582
    assert k["rewards"]["gil"]==gil and k["rewards"]["expFactor"]==400 and not k["rewards"]["items"]
    options=k["rewards"]["optionalItems"]
    assert len(options)==(4 if n==67148 else 0)
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    proof.append(dict(id=n,stage=stage,item=item,need=need,npc=npc,level=level,trade=trade,scene=scene,pc=pc,digest=digest))
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[],[{awards}]),\n")
assert len(proof)==2
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
anchor='        if (rules.CompleteBlock(log, q, npc) is { } why) return Refuse("complete", questId, why);'
assert old.count(anchor)==1
new=old.replace(anchor,anchor+"""
        if (questId is 67148 or 67150 && log.Active.TryGetValue(questId,out var foothill) &&
            foothill.Credited?.Any(key=>key<0)==true)
            return Refuse("complete",questId,"pending-event-item-transfer");""")
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","FoothillSettlement",body.replace("PaySun","PayFoothill"))
patch=walking.write_patch(HERE/"foothill.patch","EventFoothill",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==10 and result["high"]==3 and result["denied"]>300
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
