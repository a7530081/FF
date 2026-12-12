"""Verify seven conditional follow-ups against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="0f00908"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 68837:[[0,1],[11],[19],[27],[34,35]],
 68857:[[0,1],[6],[12],[18,19]],
 68877:[[0,1],[8],[11]],
 69158:[[0,1],[7],[9,10]],
 69306:[[0,1],[5,6],[8],[13,14],[23,24],[31,32]],
 69315:[[0,1,2],[8],[10],[12],[14],[16,17],[21]],
 69599:[[0,1],[9,10],[13,15,16],[18],[24,25],[26]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[n-1]
        assert t["ExpFactor"]==(400 if n<69306 else 20) and k["level"]=={68837:71,68857:73,68877:75,69158:77}.get(n,80) and not k["enabled"]
        assert not k["rewards"]["optionalItems"] and not k["rewards"]["systemRewards"]
        opts=[a["itemId"] for a in k["rewards"]["items"]]
        assert opts==([27295] if n==68857 else [])
        if opts:assert (t["Reward[0]"],t["ItemCountReward[0]"])==(27295,1)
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
                pc,zone,mark={69306:(56,819,8260803),69315:(188,820,8371164),69599:(212,351,8692233)}[n]
                assert ev[pc][3]=="BASE_ID_TERRITORY_TYPE" and z==zone and level==mark
            else:
                a,=step["targetEnpc"]
                actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
                if not level:
                    assert (n,stage,actor)==(69315,3,1033865)
                    z,level=815,8371193
                    audit=b.module(WORK/"sb-base/68060-intro")
                    _,buf,_,_,layers=audit.area_layout(z)
                    at,=[o["at"] for layer in layers if layer["name"]=="QST_LucKmi109_001" for o in layer.get("objects",[]) if o["id"]==level]
                    assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(8,actor)
                    assert step["areaRows"][0]["rows"]==[8371195]
                    marker=u.native("Level",{8371195})[8371195]
                    assert (marker["Type"],marker["Object"],marker["Territory"])==(51,0,z)
                    point=u.native("Level",{level})[level]
                    assert math.dist(struct.unpack_from("<3f",buf,at+12),[point[key] for key in "XYZ"])<.002
                    extra[n]=dict(marker=8371195,level=level,offset=at)
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==((0,z,51) if arrival else (actor,z,8))
            indices=slots(actor,stage)
            assert len(indices)==(0 if stage==0 else 1)
            bound=[];made=[];movies=[];calls=[]
            for scene in scenes:
                r=ops[f"OnScene{scene:05d}"]
                for i,v in enumerate(r[:-1]):
                    if v[0]=="GETTABLE" and v[3]=="CancelEventScene":
                        assert r[i+1]==("CALL",v[1],1,1)
                        calls.append([scene,i,v[3]])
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
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            gate=any(c[2]=="YesNo" for c in calls)
            menu=any(c[2]=="Menu" for c in calls)
            count=0
            if menu:
                scene,pc,count={69158:(7,973,3),69306:(14,313,2),69599:(9,49,2)}[n]
                r=ops[f"OnScene{scene:05d}"]
                assert r[pc][3]=="Menu" and r[pc+count+2][0]=="CALL"
                assert all("_A" in r[j][3] for j in range(pc+2,pc+2+count))
            if gate:assert [x[2] for x in calls]==["YesNo","CancelEventScene","QuestReward","QuestCompleted"]
            if n==68857 and stage in (1,2):assert indices==[4 if stage==1 else 10]
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            assert has or (n,stage) ==(69158,255)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,HasBranch=has,Arrival=arrival,Gate=gate,Menu=menu,Choices=count,Calls=calls))
        plans.append(dict(Id=n,Level=k["level"],Factor=t["ExpFactor"],Prior=k["requirements"]["previous"][0],Gil=t["GilReward"],Fixed=opts,Steps=stages,Line=line,Sha=digest))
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
    patch=walking.write_patch(HERE/"duskreturn.patch","DuskReturnJourney",(HERE/"DuskReturnJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==[s["Stage"] for s in p["Steps"]]
        (tree/"duskreturn.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","moves","menus","gates")]==[11,5,7,7],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","seq-0","search","arrival-or-contact","post-completion-films","arrival","gate","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
