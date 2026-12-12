from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="46e47800"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67121,67144]):
    stage,item,need,enemy,cond,npc,level,scene,slot,pc,gil=(
        (2,2001572,3,4803,3471,1011241,5787644,5,2,22,545) if n==67121 else
        (1,2001584,2,3988,3479,1012670,5856207,7,3,18,867))
    assert k["requirements"]["previous"]==[n-1] and not k["enabled"]
    s=k["steps"][stage]
    assert s["type"]=="unresolved" and s["todos"][0]["qty"]==need
    assert tab["ENEMY0"]==enemy==t[f"QuestListenerParams[{slot}].Listener"]
    assert t[f"QuestListenerParams[{slot}].ConditionType"]==1 and t[f"QuestListenerParams[{slot}].ConditionValue"]==cond
    r=ops["getNpcTradeItemInfo"]
    assert tab[r[pc-4][3]]==npc and r[pc][3]=="ITEM0" and tab["ITEM0"]==item and r[pc+1][2]==need
    assert ops[f"OnScene{scene:05d}"][37][3]=="NpcTrade"
    assert ops["GetTodoArgs"][21 if n==67121 else 13][3]=="GetQuestUI8BH"
    inv=ops["GetEventItems"]
    assert [inv[i+1][3] for i,x in enumerate(inv) if x[3]=="ITEM0"]==["GetQuestUI8BH"]*2
    l=short.u.native("Level",{level})[level]
    assert (l["Object"],l["Territory"],l["Type"])==(npc,397,8)
    assert k["rewards"]["gil"]==gil and k["rewards"]["expFactor"]==400 and not k["rewards"]["items"]
    options=k["rewards"]["optionalItems"]
    assert len(options)==(4 if n==67121 else 0)
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    proof.append(dict(id=n,stage=stage,item=item,need=need,base=enemy,condition=cond,npc=npc,level=level,scene=scene,pc=pc,digest=digest))
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[],[{awards}]),\n")
assert len(proof)==2
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
anchor='        if (IsGuildJoin(q)) return GuildJoin(career, rules, q, npc);'
assert old.count(anchor)==1
new=old.replace(anchor,anchor+"""
        if (questId is 67121 or 67144 && log.Active.TryGetValue(questId,out var parcel) &&
            parcel.Credited?.Any(key=>key<0)==true)
            return Refuse("complete",questId,"pending-event-item-transfer");""")
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=2))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","ParcelSettlement",body.replace("PaySun","PayParcel"))
patch=walking.write_patch(HERE/"parcel.patch","EventParcel",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==10 and result["high"]==6 and result["denied"]>300
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
