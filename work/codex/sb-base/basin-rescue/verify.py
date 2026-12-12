from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="27d51380"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68045,68046,68047,68052]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==66
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    if n==68045:
        assert tab["ITEM0"]==2002207 and ops["getNpcTradeItemInfo"][26][3]=="ITEM0" and ops["getNpcTradeItemInfo"][27][2]==8
        assert ops["OnScene00024"][42][3]=="NpcTrade"
        assert ops["OnScene00006"][18][3]==ops["OnScene00023"][0][3]=="YesNo"
        assert ops["GetTodoArgs"][29][3]=="GetQuestUI8AL" and ops["GetTodoArgs"][32][2]==8
        assert all(ops["GetEventItems"][i][3]=="GetQuestUI8BH" for i in [25,36])
        assert not any(x[3] in ["SEQ_1","SEQ_2","SEQ_4"]for x in ev)
    if n==68046:
        assert ops["OnScene00016"][414][3]=="Menu" and ops["OnScene00016"][418][0]=="CALL"
        assert ops["GetTodoArgs"][21][3]=="GetQuestUI8AL" and ops["GetTodoArgs"][24][2]==4
    if n==68047:
        assert [i for i,x in native.rows("Emote",["Name"]).items() if x["Name"]=="張望"]==[22]
        assert "「張望」" in k["steps"][2]["todos"][0]["text"]
        assert ev[159][3]=="ACTOR9" and tab["ACTOR9"]==1021608 and ev[162][3]=="GetQuestBitFlag8" and ev[164][2]==1
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"
        def add(slot,kind,actor,level,marker,bit=0):
            a=f"QuestListenerParams[{slot}]."
            assert [t[a+f]for f in ["ActorSpawnSeq","Listener","QuestUInt8A"]]==[stage,actor,kind]
            if kind in [2,5,10]:
                assert t[a+"ConditionType"]==(4 if kind==2 else 3) and t[a+"ConditionValue"]==level
            typ=45 if kind==1 and actor>=2000000 else {1:8,2:49,5:9,10:49}[kind]
            assert levels[level]==dict(Type=typ,Object=5000000 if kind==2 else actor,Territory=622)
            if marker!=level:assert levels[marker]==dict(Type=51,Object=0,Territory=622)
            rows.append([stage,slot,kind,actor,level,marker,bit,scene])
            generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
        markers=step["areaRows"][0]["rows"]
        if n==68052 and stage==3:
            assert [i for i,x in native.rows("Emote",["Name"]).items() if x["Name"]=="歡呼勝利"]==[tab["EMOTE0"]]==[122]
            assert "「歡呼勝利」" in step["todos"][0]["text"] and tab["ACTOR18"]==5010000
            assert ev[260][3]=="ACTOR18" and ev[271][3]=="GetQuestBitFlag8" and ev[273][2]==1
            add(33,2,5010000,tab["EVENTRANGE0"],markers[0],1)
        elif n==68047 and stage==2:
            add(8,2,5010000,tab["EVENTRANGE0"],markers[0],1)
            assert ev[92][3]=="ACTOR7" and ev[103][3]=="GetQuestBitFlag8" and ev[105][2]==1
        elif n==68047 and stage==3:
            add(14,10,5000000,tab["EVENTRANGE1"],markers[0])
            assert step["todos"][0]["qty"]==3
            for j in range(3):
                pc=172+13*j
                assert ev[pc][3]==f"ENEMY{j}" and ev[pc+3][2]==3 and ev[pc+4][3]=="GetQuestUI8AL"
                add(16+j,5,7563,tab[f"ENEMY{j}"],markers[0])
            assert t["QuestListenerParams[15].Listener"]==t["QuestListenerParams[19].Listener"]==1021608
            add(15,1,1021608,6865907,markers[0],1)
        else:
            gather=n==68045 and stage==3
            targets=step["targetEobj"] if gather else step["targetEnpc"]
            assert len(targets)==(8 if gather else 4 if n==68046 and stage==2 else 1)
            for j,target in enumerate(targets):
                actor=target.get("enpcBaseId",target.get("eobjId"))
                level=target["levelRow"]
                if not level:level,=[i for i,l in levels.items()if l==dict(Type=45 if gather else 8,Object=actor,Territory=622)]
                candidates=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
                if (n,stage)==(68052,1):
                    assert candidates==[8,18] and [t[f"QuestListenerParams[{s}].ActorDespawnSeq"] for s in candidates]==[0,255]
                    slot=8  # provisional only
                else:slot,=candidates
                bit=0 if stage==255 or (n==68045 and not gather) else j+1
                if bit:
                    idx,=[i for i,x in enumerate(ev) if x[3]==f"SEQ_{stage}"]
                    end=next((i for i,x in enumerate(ev)if i>idx and str(x[3]).startswith("SEQ_")),len(ev))
                    gate,=[i for i in range(idx+1,end-13) if tab.get(ev[i][3])==actor and ev[i+11][3]=="GetQuestBitFlag8"]
                    assert ev[gate+4][3]=="GetQuestUI8AL" and ev[gate+3][2]==len(targets) and ev[gate+13][2]==bit
                add(slot,1,actor,level,markers[j],bit)
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==400 and (n==68052 or not k["rewards"]["items"]) and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    if n==68052:
        item,=k["rewards"]["items"]
        assert item["itemId"]==t["Reward[0]"]==20307 and item["count"]==t["ItemCountReward[0]"]==1
        fixed="new(20307,1,false)"
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==4
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/plain-interviews/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (PlainManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (BasinManaged(questId)) return Refuse("'+action+'",questId,"basin-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","BasinSettlement",body.replace("PaySun","PayBasin"))
patch=walking.write_patch(HERE/"basin.patch","EventBasin",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/plain-interviews/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"basin.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==73 and result["denied"]>4600,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
