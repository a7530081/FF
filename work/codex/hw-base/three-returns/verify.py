"""Replay three independent follow-ups with host-supplied observations."""
from pathlib import Path
import sys
import json
import shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="46e15c7"

def run():
    scope.BASE=scope.full.BASE=BASE
    short=b.module(HAND/"short-main")
    import math,struct
    audit=b.module(WORK/'sb-base/68060-intro')
    name,buf,lvb,sets,layers=audit.area_layout(400)
    u=short.u
    objects=[]
    lv=u.native("Level",set(range(5858214,5858221)))
    assert (lv[5858220]["Object"],lv[5858220]["Type"])==(0,51)
    eo=u.native("EObj",{2005450,2005451,2005452})
    for layer in layers:
        for obj in layer.get("objects",[]):
            at=obj["at"]
            if audit.local.u32(buf,at)!=45:continue
            oid=audit.local.u32(buf,at+48)
            if oid not in eo:continue
            i=oid-2005450
            assert layer["id"]==114615 and obj["id"]==5858214+i and eo[oid]["Column9"]==67154
            l=lv[obj["id"]]
            assert [l["Type"],l["Object"],l["Territory"]]==[45,oid,400]
            pos=struct.unpack_from("<3f",buf,at+12)
            assert math.dist(pos,[l[k] for k in "XYZ"])<.001
            objects.append(dict(base=oid,level=obj["id"],slot=5+i,offset=at,layer=layer["id"],position=pos))
    assert len(objects)==3
    paths=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67154,67184,67197]):
        assert k["requirements"]["previous"]==[n-1] and t["ExpFactor"]==400
        targets=[]
        for step in k["steps"]:
            if step["type"]=="interact-eobj":continue
            a,=step["targetEnpc"]
            l=u.native("Level",{a["levelRow"]})[a["levelRow"]]
            assert l["Type"]==8 and l["Object"]==a["enpcBaseId"] and l["Territory"]==a["territoryId"]
            slots=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==l["Object"] and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==step["seq"]]
            targets.append([step["seq"],l["Object"],a["levelRow"],l["Territory"],slots])
        calls=[(int(f[-2:]),i,v[3],tab.get(r[i+1][3])) for f,r in ops.items() if f.startswith("OnScene")
            for i,v in enumerate(r[:-1]) if v[0]=="SELF" and v[3] in ("QuestAccepted","QuestCompleted","QuestReward","BindCharacter","CreateCharacter","PlayCutScene")]
        assert [x[3] for x in calls if x[2]=="PlayCutScene"]=={67154:[],67184:[871],67197:[886,887]}[n]
        assert [x[3] for x in calls if x[2]=="BindCharacter"]=={67154:[5857906,5857907,5857907,5858218,5858219],67184:[5931576,5920875],67197:[5860124,5860710]}[n]
        assert [x[3] for x in calls if x[2]=="CreateCharacter"]=={67154:[1012446,1012446],67184:[1011887,1008193,1012494],67197:[1011887,1011889]}[n]
        if n==67154:
            assert tab["EVENT_ACTION_LOOKOUT_MIDDLE"]==50
            assert k["steps"][2]["areaRows"][0]["rows"]==[5858220]*3
            for f in ["IsAcceptEvent","IsAnnounce"]:
                r=ops[f]
                assert not any(v[3]=="SEQ_FINISH" for v in r)
                for i in range(3):
                    assert tab[r[80+21*i][3]]==t[f"QuestListenerParams[{i+5}].Listener"]==2005450+i
                    assert r[84+21*i][3]==["GetQuestUI8BL","GetQuestUI8AL","GetQuestUI8BH"][i]
                    assert r[93+21*i]==("LOADK",12,1+i,0)
            assert ops["GetTodoArgs"][21][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][24][2]==3
        if n==67184:assert t["Reward[0]"]==12048 and t["ItemCountReward[0]"]==1
        paths.append(dict(id=n,line=line,sha=digest,targets=targets,calls=calls))
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"ridge.patch","RidgeJourney",(HERE/"RidgeJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (67154,67184,67197):
            assert not book[n]["enabled"] and not book[n]["rewards"]["systemRewards"]
            assert book[n]["steps"][-1]["seq"]==255
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==8 and result["checks"]>result["denied"]>0 and result["looks"]==18
    record=dict(base=BASE,live=False,registered=False,synthetic=True,priorAssumed=[67153,67183,67196],objects=objects,paths=paths,
                open=["67154-dispatch","SEQ_0","scene-order","zone-change","skip","live-credit"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
