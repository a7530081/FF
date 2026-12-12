"""Verify five conditional follow-ups against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="b586f04"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 67692:[[0,1],[2,3],[6],[13],[20]],
 67769:[[0,1],[2,3],[6]],
 67782:[[0,1],[2],[4],[6]],
 67879:[[0,1],[4,5],[7],[8],[9]],
 67882:[[0,1],[4,5],[9],[11],[15],[17],[20]]
}
def collect():
    short=b.module(HAND/"short-main")
    audit=b.module(WORK/"sb-base/68060-intro")
    u=short.u
    extra={}
    for n,z,npc,level,marker in [(67782,418,1012380,5853388,6211189),(67882,180,1017747,6433744,6445616)]:
        name,buf,lvb,sets,layers=audit.area_layout(z)
        layer,obj,at=next((l,o,o["at"]) for l in layers for o in l.get("objects",[]) if o["id"]==level)
        assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(8,npc)
        l=u.native("Level",{level,marker})
        assert (l[marker]["Type"],l[marker]["Object"],l[marker]["Territory"])==(51,0,z)
        assert (l[level]["Type"],l[level]["Object"],l[level]["Territory"])==(8,npc,z)
        pos=struct.unpack_from("<3f",buf,at+12)
        assert math.dist(pos,[l[level][k] for k in "XYZ"])<.002
        extra[n]=dict(level=level,zone=z,marker=marker,npc=npc,layer=layer["name"],offset=at)
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[67205 if n==67692 else n-1]
        assert t["ExpFactor"]==20 and k["level"]==60 and not k["enabled"]
        assert not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
        opts=[a["itemId"] for a in k["rewards"]["optionalItems"]]
        assert opts==([12844,12848,12852,12857] if n==67692 else [])
        for i,item in enumerate(opts):
            assert t[f"OptionalItemReward[{i}]"]==item and t[f"OptionalItemCountReward[{i}]"]==1 and not t[f"OptionalItemIsHQReward[{i}]"]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        for step,scenes in zip(k["steps"],routes[n],strict=True):
            stage=step["seq"]
            arrival=not step["targetEnpc"]
            if arrival:
                actor=5020000
                level=step["areaRows"][0]["rows"][0]
                z=tab["TERRITORYTYPE0"]
                assert any(r[3]=="BASE_ID_TERRITORY_TYPE" for r in ev)
            else:
                a,=step["targetEnpc"]
                actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
                if not level:
                    p=extra[n]
                    assert p["npc"]==actor and step["areaRows"][0]["rows"]==[p["marker"]]
                    level,z=p["level"],p["zone"]
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==((0,z,51) if arrival else (actor,z,8))
            indices=slots(actor,stage)
            assert len(indices)==(0 if stage==0 else 1)
            bound=[];made=[];movies=[];calls=[]
            for scene in scenes:
                r=ops[f"OnScene{scene:05d}"]
                for i,v in enumerate(r[:-1]):
                    if v[0]!="SELF":continue
                    method=v[3]
                    if method in ["QuestReward","QuestCompleted","QuestOffer","QuestAccepted","YesNo","CancelEventScene","Menu"]:
                        calls.append([scene,i,method])
                    if method not in ("BindCharacter","CreateCharacter","PlayCutScene"):continue
                    key=tab[r[i+1][3]]
                    if method=="BindCharacter":
                        bnd=u.native("Level",{key})[key]
                        assert bnd["Type"]==8
                        matches=slots(bnd["Object"],stage)
                        assert len(matches)<=1
                        bound.append(dict(Npc=bnd["Object"],Level=key,Area=bnd["Territory"],Slot=matches[0] if matches else None))
                    elif method=="CreateCharacter":made.append(key)
                    else:movies.append(key)
            if stage==0:assert [x[2] for x in calls]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls]==["QuestReward","QuestCompleted"]
            gate=actor==1011223
            if gate:assert [x[2] for x in calls]==["YesNo","CancelEventScene"]
            menu=(n,stage)==(67879,2)
            if menu:
                assert calls==[[7,866,"Menu"]]
                assert [ops["OnScene00007"][i] for i in (881,938,1028)]==[("EQ",0,7,i) for i in (1,2,3)]
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            assert has or (stage==0 and n in (67692,67769,67782)) or menu
            if menu:
                r=ops["OnScene00007"]
                assert [tab[r[i][3]] for i in (4,11,18)]==[65580,66849,66695]
                assert [r[i][2] for i in (8,15,22,24)]==[3,2,1,0]
                assert not any(v[3]=="SEQ_2" for v in ops["IsAnnounce"])
            if n==67882 and stage==1:
                r=ops["OnScene00005"]
                assert [tab[r[i][3]] for i in (3,9)]==[65580,66850]
                assert r[19:21]==[("MOVE",9,4,0),("MOVE",10,3,0)]
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,HasBranch=has,Arrival=arrival,Gate=gate,Menu=menu,Calls=calls))
        plans.append(dict(Id=n,Prior=k["requirements"]["previous"][0],Gil=t["GilReward"],Options=opts,Steps=stages,Line=line,Sha=digest))
    return plans,extra

def run():
    scope.BASE=scope.full.BASE=BASE
    plans,extra=collect()
    def emit(v):
        if isinstance(v,dict):return "new("+",".join(emit(val) for key,val in v.items() if key not in ("Calls","Line","Sha"))+")"
        if isinstance(v,list):return "["+",".join(map(emit,v))+"]"
        return json.dumps(v)
    rows=",\n        ".join(str(p["Id"])+"=>"+emit(p) for p in plans)+","
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"summit.patch","SummitJourney",(HERE/"SummitJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==[s["Stage"] for s in p["Steps"]]
        (tree/"summit.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","moves","menus","gates")]==[34,29,24,5]
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","seq-0","67879-stage2","arrival","gate","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
