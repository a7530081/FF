from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="d3c0624c"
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
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67877,67880,67883,67884]):
    assert not k["enabled"] and k["requirements"]["previous"]==[67783 if n==67877 else n-1]
    if n==67877:
        menu=ops["OnScene00001"]
        assert menu[156][3]=="Menu" and all("_A1_" in menu[i][3] for i in range(158,161))
    if n==67883:assert ops["GetTodoArgs"][13][3]=="GetQuestUI8AL" and ops["GetTodoArgs"][16][2]==3
    if n==67884:
        assert [tab[x] for x in ["ITEM0","RITEM0","RITEM1"]]==[2001354,2995,3306]
        assert [x[3] for x in ops["IsQualified"][23:26]]==["IsItemsEquipped","RITEM0","RITEM1"]
        assert ops["OnScene00005"][34][3]=="NpcTrade" and ops["GetEventItems"][10][3]=="GetQuestUI8BH"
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
        arrival=n==67877 and stage==2
        many=n==67883 and stage==1
        actors=step["targetEnpc"]
        if n==67884 and stage in [2,3]:
            assert [a["enpcBaseId"] for a in actors]==[1017758+stage,1006224]
            actors=actors[:1]
        assert len(actors)==(0 if arrival else 3 if many else 1)
        for j,a in enumerate(actors or [None]):
            action=2001354 if n==67884 and stage==1 else 0
            if action:scene=5
            bit=0 if arrival or stage==255 or many else 1
            npc=5020000 if arrival else a["enpcBaseId"]
            kind=15 if arrival else 1
            slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==npc and
                t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage and t[f"QuestListenerParams[{i}].QuestUInt8A"]==kind]
            marker=origin=0
            if arrival or a["levelRow"] is None:
                marker=step["areaRows"][0]["rows"][j]
                m=levels[marker]
                assert m["Type"]==51 and m["Object"]==0
                origin=m["Territory"]
            if arrival:
                area=433
                assert tab[f"TERRITORYTYPE0"]==area
                branch,=[i for i,x in enumerate(ev) if x[3]=="BASE_ID_TERRITORY_TYPE" and ev[i-3][3]==f"SEQ_{stage}"]
                assert (ev[5][3]=="SEQ_0")== False
                level=0
            else:
                level=a["levelRow"]
                if level is None:
                    level,=[i for i,l in levels.items() if l==dict(Type=8,Object=npc,Territory=origin)]
                area=levels[level]["Territory"]
                assert levels[level]==dict(Type=8,Object=npc,Territory=area) and area==(origin or a["territoryId"])
                if bit:
                    idx,=[i for i,x in enumerate(ev)if x[3]==f"SEQ_{stage}"]
                    gate,=[i for i,x in enumerate(ev) if i>idx and tab.get(x[3])==npc and i+11<len(ev) and ev[i+4][3]=="GetQuestUI8AL" and ev[i+11][3]=="GetQuestBitFlag8"]
                    assert ev[gate+3][2]==1 and ev[gate+13][2]==bit
            row=dict(Stage=stage,Npc=npc,Level=level,Area=area,Slot=slot,Marker=marker,Origin=origin,Bit=bit,Action=action,Scene=scene)
            rows.append(row)
            generated.append("        new("+",".join(map(str,[n,*row.values()]))+"),")
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==20 and not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]

    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options]))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},20,[{fixed}],[{awards}]),\n")
assert len(proof)==4
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"hw-base/hall-visits/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (HallManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (DesertManaged(questId)) return Refuse("'+action+'",questId,"desert-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","DesertSettlement",body.replace("PaySun","PayDesert"))
patch=walking.write_patch(HERE/"desert.patch","EventDesert",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"hw-base/hall-visits/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"desert.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==25 and result["high"]==0 and result["denied"]>500,result
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
