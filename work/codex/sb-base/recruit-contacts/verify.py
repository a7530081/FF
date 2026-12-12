from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="4a98a65d"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67996,68173,68000]):
    assert not k["enabled"] and k["requirements"]["previous"]==[{67996:67995,68173:67997,68000:67999}[n]]
    if n==68000:
        assert tab["ITEM0"]==2002109 and ops["OnScene00020"][36][3]=="NpcTrade"
        assert [ops["GetEventItems"][i][3] for i in (14,15,25,26)]==["ITEM0","GetQuestUI8BH"]*2
    if n==68173:assert k["steps"][1]["todos"][0]["qty"]==5
    assert k["level"]==(61 if n==68000 else 60)
    issuer=k["steps"][0]["targetEnpc"][0]["enpcBaseId"]
    ev=ops["IsAcceptEvent"]
    rows=[]
    for step in k["steps"][1:]:
        stage=step["seq"]
        scene=0
        if stage==255:
            scene,=[int(f[7:]) for f,r in ops.items()if f.startswith("OnScene") and any(x[3]=="QuestReward" for x in r)]
            code=ops[f"OnScene{scene:05d}"]
            pc,=[i for i,x in enumerate(code) if x[3]=="QuestReward"]
            assert code[pc+6][3]=="QuestCompleted"
        actors=step["targetEnpc"]
        assert len(actors)==(5 if n==68173 and stage==1 else 1)
        for j,a in enumerate(actors):
            action=2002109 if n==68000 and stage==1 else 0
            bit=0 if stage==255 else j+1
            npc=a["enpcBaseId"]
            kind=1
            slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==npc and
                t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage and t[f"QuestListenerParams[{i}].QuestUInt8A"]==kind]
            marker=origin=0
            if a["levelRow"] is None:
                marker=step["areaRows"][0]["rows"][j]
                m=levels[marker]
                assert m["Type"]==51 and m["Object"]==0
                origin=m["Territory"]
            level=a["levelRow"]
            if level is None:
                level,=[i for i,l in levels.items() if l==dict(Type=8,Object=npc,Territory=origin)]
            area=levels[level]["Territory"]
            assert levels[level]==dict(Type=8,Object=npc,Territory=area) and area==(origin or a["territoryId"])
            if n==67996 and stage==1:
                assert not any(x[3]=="SEQ_1" for x in ev) and slot==1 and npc==1020841
                assert ops["GetGimmickState"][9][3]=="SEQ_1" and ops["OnScene00001"][83][3]=="QuestAccepted"
                bit=0
            if bit:
                idx,=[i for i,x in enumerate(ev)if x[3]==f"SEQ_{stage}"]
                end=next((i for i,x in enumerate(ev) if i>idx and str(x[3]).startswith("SEQ_")),len(ev))
                gate,=[i for i,x in enumerate(ev) if i>idx and tab.get(x[3])==npc and i+13<end and ev[i+4][3]=="GetQuestUI8AL" and ev[i+11][3]=="GetQuestBitFlag8"]
                assert ev[gate+3][2]==len(actors) and ev[gate+13][2]==bit
            row=dict(Stage=stage,Npc=npc,Level=level,Area=area,Slot=slot,Marker=marker,Origin=origin,Bit=bit,Action=action,Scene=scene)
            rows.append(row)
            generated.append("        new("+",".join(map(str,[n,*row.values()]))+"),")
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
for line in (WORK/"sb-base/spire-events/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (SpireManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (RecruitManaged(questId)) return Refuse("'+action+'",questId,"recruit-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","RecruitSettlement",body.replace("PaySun","PayRecruit"))
patch=walking.write_patch(HERE/"recruit.patch","EventRecruit",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"sb-base/spire-events/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"recruit.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==126 and result["high"]==4 and result["phases"]==136 and result["denied"]>5000,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
