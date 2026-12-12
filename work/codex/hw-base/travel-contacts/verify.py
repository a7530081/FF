from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="fc22d5d0"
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
assert [i for i,x in native.rows("Emote",["Name","UnlockLink"]).items() if x["Name"]=="行禮" and x["UnlockLink"]==0]==[5]
generated=[]
dest={(67166,1):212,(67168,1):351,(67173,1):433,(67191,1):399,(67191,2):478}
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67165,67166,67168,67173,67182,67191,67192]):
    assert not k["enabled"] and k["requirements"]["previous"]==[n-1]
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
        arrival=(n,stage) in dest
        speech=n==67192 and stage==2
        bow=n==67182 and stage==2
        many=n==67166 and stage==3
        if speech:
            assert "「真理已死」" in step["todos"][0]["text"] and "「說話」" in step["todos"][0]["text"]
            assert ops["GetTodoArgs"][24][2]==2
        if bow:assert "「行禮」" in step["todos"][0]["text"]
        if many:assert ops["GetTodoArgs"][29][3]=="GetQuestUI8AL" and ops["GetTodoArgs"][32][2]==3
        actors=step["targetEnpc"]
        assert len(actors)==(0 if arrival else 3 if many else 2 if speech else 1)
        for j,a in enumerate(actors or [None]):
            action=23 if speech else 5 if bow else 0
            bit=0 if arrival or stage==255 or many else j+1
            npc=5020000 if arrival else a["enpcBaseId"]
            kind=15 if arrival else 23 if speech else 2 if bow else 1
            slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==npc and
                t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage and t[f"QuestListenerParams[{i}].QuestUInt8A"]==kind]
            marker=origin=0
            if arrival or a["levelRow"] is None:
                marker=step["areaRows"][0]["rows"][j]
                m=levels[marker]
                assert m["Type"]==51 and m["Object"]==0
                origin=m["Territory"]
            if arrival:
                area=dest[n,stage]
                assert tab[f"TERRITORYTYPE{stage-1}"]==area
                branch,=[i for i,x in enumerate(ev) if x[3]=="BASE_ID_TERRITORY_TYPE" and ev[i-3][3]==f"SEQ_{stage}"]
                assert (ev[5][3]=="SEQ_0")== (n!=67168)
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
                    assert ev[gate+3][2]==(2 if speech else 1) and ev[gate+13][2]==bit
            row=dict(Stage=stage,Npc=npc,Level=level,Area=area,Slot=slot,Marker=marker,Origin=origin,Bit=bit,Action=action,Scene=scene)
            rows.append(row)
            generated.append("        new("+",".join(map(str,[n,*row.values()]))+"),")
    gil=k["rewards"]["gil"]
    assert k["rewards"]["expFactor"]==400 and not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
    options=k["rewards"]["optionalItems"]
    proof.append(dict(Id=n,Issuer=issuer,Gil=gil,Rows=rows,digest=digest,
        Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options],
        movies=[tab[r[i+1][3]]for r in ops.values()for i,x in enumerate(r)if x[3]=="PlayCutScene"]))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==7
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
for line in (WORK/"hw-base/forest-ranges/guard.patch").read_text(encoding="utf8").splitlines():
    if line.startswith("+        if (ForestManaged"):
        action=line.split('Refuse("')[1].split('"')[0]
        a='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
        old=old.replace(a,line[1:]+"\n"+a)
new=old
for action in ("talk","interact","event-enemy-kill","complete"):
    anchor='        if (rules.Catalog.Find(questId) is not { } q) return Refuse("'+action+'", questId, "unknown-quest");'
    assert old.count(anchor)==1
    new=new.replace(anchor,'        if (TravelManaged(questId)) return Refuse("'+action+'",questId,"travel-proof-required");\n'+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=1))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","TravelSettlement",body.replace("PaySun","PayTravel"))
patch=walking.write_patch(HERE/"travel.patch","EventTravel",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__ROWS__","\n".join(generated)))
stack=[WORK/p for p in read(WORK/"hw-base/forest-ranges/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"travel.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==39 and result["high"]==20 and result["denied"]>1000
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
