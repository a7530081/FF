from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="667a2860"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68015,68016,68489]):
    assert not k["enabled"] and k["requirements"]["previous"]==[{68015:68014,68016:68015,68489:68016}[n]] and k["level"]==62
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==68015:
        assert [tab[ops[f"OnScene{i:05d}"][9][3]] for i in [12,18]]==[1611,1410]
    if n!=68489:
        menu=ops["OnScene00010" if n==68015 else "OnScene00024"]
        start=23 if n==68015 else 179
        assert menu[start][3]=="Menu" and menu[start+4][0]=="CALL" and all("_A1_" in menu[start+i][3] for i in [2,3])
    else:
        assert [tab["ITEM0"],tab["ITEM1"]]==[2002387,2002388] and ops["OnScene00019"][46][3]=="NpcTrade"
        assert [ops["GetEventItems"][i][3]for i in [20,31,36,47,52]]==["GetQuestUI8BH","GetQuestUI8BH","GetQuestUI8BL","GetQuestUI8BH","GetQuestUI8BL"]
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"
        def add(slot,kind,actor,level,bit=0):
            a=f"QuestListenerParams[{slot}]."
            assert [t[a+f]for f in ["ActorSpawnSeq","Listener","QuestUInt8A"]]==[stage,actor,kind]
            if kind in [5,10]:assert t[a+"ConditionType"]==3 and t[a+"ConditionValue"]==level
            assert levels[level]==dict(Type=9 if kind==5 else 49 if kind==10 else 45 if actor>=2000000 else 8,Object=actor,Territory=613)
            rows.append([stage,slot,kind,actor,level,bit,scene])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
        if (n,stage) in [(68015,6),(68489,1)]:
            slot=26 if n==68015 else 0
            add(slot,10,5000000,tab["EVENTRANGE0"])
            qty=step["todos"][0]["qty"]
            assert qty==(2 if n==68015 else 1)
            for j in range(qty):add(slot+j+1,5,8029,tab[f"ENEMY{j}"])
            continue
        mixed=n==68016 and stage==4
        if mixed:assert ops["GetTodoArgs"][37][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][40][2]==3
        targets=step["targetEobj"]+step["targetEnpc"]
        assert len(targets)==(3 if mixed else 1)
        for j,target in enumerate(targets):
            actor=target.get("enpcBaseId",target.get("eobjId"))
            slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
            level=target["levelRow"]
            if mixed:
                level,=[i for i,l in levels.items() if l["Object"]==actor and l["Territory"]==613 and l["Type"] in (8,45)]
            bit=0 if stage==255 else j+1
            if bit:
                idx,=[i for i,x in enumerate(ev)if x[3]==f"SEQ_{stage}"]
                end=next((i for i,x in enumerate(ev)if i>idx and str(x[3]).startswith("SEQ_")),len(ev))
                gate,=[i for i in range(idx+1,end-13)if tab.get(ev[i][3])==actor and ev[i+11][3]=="GetQuestBitFlag8"]
                assert ev[gate+4][3]==(["GetQuestUI8BL","GetQuestUI8BH","GetQuestUI8AL"][j]if mixed else "GetQuestUI8AL")
                assert ev[gate+3][2]==1 and ev[gate+13][2]==bit
            add(slot,1,actor,level,bit)
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==400 and not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/room-arrivals/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (RoomManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (SeaManaged(questId)) return Refuse("'+action+'",questId,"sea-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","SeaSettlement",body.replace("PaySun","PaySea"))
patch=walking.write_patch(HERE/"sea.patch","EventSea",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/room-arrivals/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"sea.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==36 and result["denied"]>1200,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
