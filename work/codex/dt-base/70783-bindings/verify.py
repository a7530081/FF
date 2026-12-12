"""70783 standalone replacement. No registration or live dispatch."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="a5c5cda"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={70783:[[0,1],[8,9],[19,20],[34,35],[49],[55]]}

def client_defs():
    sys.path.insert(0,str(WORK/"systems/solo-round2"))
    import native
    sheet="QuestDefineClient"
    e=native.Exh(sheet)
    assert e.variant==2 and e.cols==[(0,0),(7,4)] and e.dsz==8
    result={}
    for page,_ in e.pages:
        for key,_,_,count,body in native.load_page(sheet,page)[3]:
            if key not in routes:continue
            assert key not in result
            entries=result[key]={}
            for j in range(count):
                sub,offset,target=struct.unpack_from(">HII",body,10*j)
                start=10*count+offset
                assert sub==j and start<len(body)
                name=body[start:body.index(b"\0",start)].decode("ascii")
                assert name and name not in entries
                entries[name]=target
    return result

def collect():
    client=client_defs()[70783]
    assert client=={f"BIND_ACTOR_{i:02d}":lv for i,lv in enumerate(
        [11041664,11041665,11041666,11039884,*range(11039892,11039897),11041671,11041083],9)}
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[n-1]
        assert not set(client).intersection(tab)
        tab={**tab,**client}
        assert not k["enabled"] and (t["ExpFactor"],t["GilReward"])==(0,797)
        assert not any(k["rewards"][key] for key in ("systemRewards","optionalItems","items"))
        pairs=[(2014471,11041629),(2014472,11041631),(2014474,11041635),(2014475,11041636)]
        if pairs:
            audit=b.module(WORK/"sb-base/68060-intro")
            zone=1254
            _,buf,_,_,layers=audit.area_layout(zone)
            extra[n]=[]
            for npc,lv in pairs:
                (layer,at),=[(l["name"],o["at"]) for l in layers for o in l.get("objects",[]) if o["id"]==lv]
                point=u.native("Level",{lv})[lv]
                assert (point["Type"],point["Object"],point["Territory"])==(45,npc,zone)
                assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(point["Type"],npc)
                assert math.dist(struct.unpack_from("<3f",buf,at+12),[point[key] for key in "XYZ"])<.002
                extra[n].append([npc,lv,layer,at])
        r=ops["GetEventItems"]
        assert all(tab[r[i][3]]==2003709 for i in (19,30,41,52))
        assert [r[i][3] for i in (20,31,42,53)]==["GetQuestUI8CH"]+["GetQuestUI8BH"]*3
        assert ops["IsTodoChecked"][23][3]=="GetQuestUI8AH"
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        for pc,key,flag in [(12,"AL",1),(78,"AL",1),(162,"BL",1),(183,"AL",2),(204,"BH",3),(298,"AL",1),(408,"AL",1)]:
            assert ev[pc][3]=="GetQuestUI8"+key and ev[pc+7][3]=="GetQuestBitFlag8"
            assert ev[pc+9][0]=="LOADK" and ev[pc+9][2]==flag
        assert [tab[ev[i][3]] for i in [74,158,179,200,294]]==[2014471,2014472,2014474,2014475,2014473]
        assert ops["OnScene00020"][8:12]==[("SELF",3,0,"ProgressTodo"),("CALL",3,2,1),("SELF",3,0,"SyncWorkOperation"),("CALL",3,2,1)]
        for scene,pc in [(22,42),(24,44)]:
            alt=ops[f"OnScene{scene:05d}"]
            assert alt[pc][3]=="SetFreeWorkBitFlag" and alt[pc+4][3]=="SyncWorkOperation"
            assert all(v[3]!="ProgressTodo" for v in alt)
        assert [slots(1052222,seq) for seq in (1,2,3)]==[[10],[22],[32]]
        stages=[]
        used={}
        for step,scenes in zip(k["steps"],routes[n],strict=True):
            stage=step["seq"]
            if stage in (1,2):
                actor,level=pairs[stage-1];z=zone
            elif step["targetEobj"]:
                a,=step["targetEobj"]
                actor,level,z=a["eobjId"],a["levelRow"],a["territoryId"]
            else:
                a=step["targetEnpc"][0]
                actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,z,45 if stage in (1,2,3) else 8)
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
                    token=r[i+1][3]
                    key=tab[token]
                    if method=="BindCharacter":
                        bnd=u.native("Level",{key})[key]
                        assert bnd["Type"]==8
                        matches=slots(bnd["Object"],stage)
                        assert len(matches)==1
                        if token in client:
                            assert token not in used
                            used[token]=(stage,matches[0])
                        bound.append(dict(Npc=bnd["Object"],Level=key,Area=bnd["Territory"],Slot=matches[0] if matches else None))
                    elif method=="CreateCharacter":made.append(key)
                    else:movies.append(key)
            if stage==0:assert [x[2] for x in calls if x[2]!="Menu"]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            assert not any(c[2] in ("Menu","YesNo") for c in calls)
            assert any(v[3]==("SEQ_FINISH" if stage==255 else f"SEQ_{stage}") for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Calls=calls))
        assert [used[key] for key in client]==[(4,j) for j in range(43,46)]+[(255,j) for j in range(47,54)]+[(3,32)]
        extra["client"]=client
        extra["slots"]=used
        plans.append(dict(Id=n,Level=k["level"],Prior=n-1,Gil=t["GilReward"],Steps=stages,Line=line,Sha=digest))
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
    patch=walking.write_patch(HERE/"key70783.patch","Key70783Journey",(HERE/"Key70783Journey.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==[s["Stage"] for s in p["Steps"]]
        (tree/"key70783.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and result["paid"]==2,result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","host-sync","alternative-objects","key-consumption","partial-credit","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
