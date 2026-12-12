from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="6c00708c"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68009]):
    assert not k["enabled"] and k["requirements"]["previous"]==[68008] and k["level"]==61
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    assert tab["ITEM0"]==2002099 and tab["ACTOR6"]==5010000
    use=ops["IsEventItemUsable"]
    assert [use[i][3] for i in (9,12,15,18)]==["SEQ_2","ACTOR6","ITEM0","GetQuestBitFlag8"] and use[20][2]==1
    assert tab["EVENTRANGE0"]==7005899 and levels[7005899]==dict(Type=49,Object=5000000,Territory=628)
    assert k["steps"][2]["areaRows"][0]["rows"]==[6958869] and levels[6958869]==dict(Type=51,Object=0,Territory=628)
    assert [ops["GetEventItems"][i][3] for i in (15,26,37,48,59,70)]==["GetQuestUI8BH"]*4+["GetQuestUI8CH","GetQuestUI8BH"]
    assert ops["GetTodoArgs"][45][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][48][2]==3
    info=ops["getNpcTradeItemInfo"]
    assert [int(f[7:])for f,r in sorted(ops.items()) if any(x[3]=="NpcTrade" for x in r)]==[14,20,25,28,31]
    assert ops["OnScene00037"][24][3]=="QuestReward" and ops["OnScene00037"][30][3]=="QuestCompleted"
    rows=[]
    for stage,slot,scene in [(1,4,0),(2,8,0),(3,12,14),(4,17,20),(5,21,25),(5,22,28),(5,23,31),(255,27,37)]:
        step=next(s for s in k["steps"] if s["seq"]==stage)
        j=slot-21 if stage==5 else 0
        a=f"QuestListenerParams[{slot}]."
        actor=t[a+"Listener"]
        assert t[a+"ActorSpawnSeq"]==stage and t[a+"QuestUInt8A"]==(8 if stage==2 else 1)
        if stage==2:
            assert actor==5010000
            level=6958869
        else:
            npc=step["targetEnpc"][j]
            assert actor==npc["enpcBaseId"]
            level=npc["levelRow"]
            if stage==5:
                assert step["areaRows"][0]["rows"][j]==6843847 and levels[6843847]==dict(Type=51,Object=0,Territory=628)
                level,=[i for i,l in levels.items()if l==dict(Type=8,Object=actor,Territory=628)]
            assert levels[level]==dict(Type=8,Object=actor,Territory=628)
        if stage in (3,4,5):
            pc=[18,44,70,92,114][len(rows)-2]
            assert tab[info[pc][3]]==actor and info[pc+4][3]=="ITEM0" and info[pc+5][2]==1
        rows.append([stage,slot,actor,level,scene])
        generated.append("        new("+",".join(map(str,rows[-1]))+"),")
    gil=k["rewards"]["gil"]
    assert gil==885 and k["rewards"]["expFactor"]==400 and not k["rewards"]["optionalItems"] and not k["rewards"]["systemRewards"]
    item,=k["rewards"]["items"]
    assert item["itemId"]==t["Reward[0]"]==20306 and item["count"]==t["ItemCountReward[0]"]==1
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest))
    plans.append("            68009=>new Payout(885,400,[new(20306,1,false)],[]),\n")
assert len(proof)==1
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/recruit-contacts/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (RecruitManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (PortManaged(questId)) return Refuse("'+action+'",questId,"port-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","PortSettlement",body.replace("PaySun","PayPort"))
patch=walking.write_patch(HERE/"port.patch","EventPort",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/recruit-contacts/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"port.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==12 and result["denied"]>650,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
