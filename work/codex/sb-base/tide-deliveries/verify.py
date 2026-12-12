from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="d416723e"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68018,68019,68021,68022]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["level"]==(62 if n<68020 else 63)
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    movies=[(int(f[7:]),tab[r[i+1][3]]) for f,r in ops.items() for i,x in enumerate(r) if x[3]=="PlayCutScene"]
    assert movies=={68018:[(12,1412)],68019:[(4,1413)],68021:[(7,1416)],68022:[]}[n]
    if n==68022:
        m=ops["OnScene00001"]
        assert m[243][3]=="Menu" and m[249][0]=="CALL" and all("_A1_" in m[i][3] for i in range(245,249))
        assert tab["ITEM0"]==2002243 and tab["ITEM1"]==2002095 and tab["ACTOR6"]==5010000
        use=ops["IsEventItemUsable"]
        assert [use[i][3] for i in (9,12,15,18)]==["SEQ_2","ACTOR6","ITEM0","GetQuestBitFlag8"] and use[20][2]==1
        assert [ops["GetEventItems"][i][3]for i in (32,42,43,47,48,58,59,63,64)]==["GetQuestUI8BH"]+["ITEM1","GetQuestUI8BH","ITEM0","GetQuestUI8BL"]*2
    if n==68019:
        assert tab["ITEM0"]==2002094 and tab["ENEMY0"]==6638
        assert all(ops["GetEventItems"][i][3]=="GetQuestUI8BH" for i in [25,36])
    if n in [68019,68022]:
        info=ops["getNpcTradeItemInfo"]
        assert info[26][3]==("ITEM0" if n==68019 else "ITEM1") and info[27][2]==1
        assert tab[info[22][3]]==k["steps"][-1]["targetEnpc"][0]["enpcBaseId"]
        assert [int(f[7:])for f,r in ops.items() if any(x[3]=="NpcTrade"for x in r)]==[16 if n==68019 else 19]
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:])for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"
        marker,=step["areaRows"][0]["rows"]
        kind=1
        if (n,stage)==(68018,3):
            actor,kind,level=5000000,10,tab["EVENTRANGE0"]
            assert level==6829506 and levels[level]==dict(Type=49,Object=actor,Territory=613)
        elif (n,stage)==(68019,3):actor,kind,level=6638,9,0
        elif (n,stage)==(68022,2):actor,kind,level=5010000,8,0
        else:
            target,=step["targetEnpc"]+step["targetEobj"]
            actor=target.get("enpcBaseId",target.get("eobjId"))
            level=target["levelRow"]
            spec=dict(Type=8 if actor<2000000 else 45,Object=actor,Territory=613)
            if not level:level,=[i for i,l in levels.items() if l==spec]
            assert levels[level]==spec
        if marker!=level:assert levels[marker]==dict(Type=51,Object=0,Territory=613)
        slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage and t[f"QuestListenerParams[{i}].QuestUInt8A"]==kind]
        if kind!=1:
            assert [t[f"QuestListenerParams[{slot}]."+f]for f in ("ConditionType","ConditionValue")]=={10:[3,6829506],9:[0,0],8:[2,613]}[kind]
        bit=int(stage!=255 and kind!=9)
        if bit and kind!=8:
            idx,=[i for i,x in enumerate(ev) if x[3]==f"SEQ_{stage}"]
            end=next((i for i,x in enumerate(ev)if i>idx and str(x[3]).startswith("SEQ_")),len(ev))
            gate,=[i for i in range(idx+1,end-13) if tab.get(ev[i][3])==(level if kind==10 else actor) and ev[i+11][3]=="GetQuestBitFlag8"]
            assert ev[gate+4][3]=="GetQuestUI8AL" and ev[gate+3][2]==1 and ev[gate+13][2]==bit
        rows.append([stage,slot,kind,actor,level,marker,bit,scene])
        generated.append("        new("+",".join(map(str,[n,*rows[-1]]))+"),")
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==400 and not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==4
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"sb-base/sea-contacts/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (SeaManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (TideManaged(questId)) return Refuse("'+action+'",questId,"tide-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","TideSettlement",body.replace("PaySun","PayTide"))
patch=walking.write_patch(HERE/"tide.patch","EventTide",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/sea-contacts/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"tide.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==80 and result["denied"]>2200,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
