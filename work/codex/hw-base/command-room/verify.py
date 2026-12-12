"""Static and synthetic checks for two distinct command-room visits."""
from pathlib import Path
import sys,json,struct,math,hashlib
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="ba05409"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={67139:[[0,1],[4,5],[8,9],[12]],67169:[[0,1],[3],[8],[12,13],[17]]}

def door(n,t,k,ops,tab,u,ref,short,digest):
    stage,slot,pc,actor,prompt,film,pop,reward,skip=(2,5,80,"ACTOR5",8,805,5862870,12,38) if n==67139 else (3,10,128,"ACTOR6",12,836,5827491,17,35)
    assert t[f"QuestListenerParams[{slot}].Listener"]==tab[actor]==1011223
    assert t[f"QuestListenerParams[{slot}].ActorSpawnSeq"]==stage
    assert t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==5820725
    assert t[f"TodoParams[{stage-1}].ToDoQty"]==1 and t[f"TodoParams[{stage-1}].ToDoCompleteSeq"]==stage
    assert k["steps"][stage]["type"]=="unresolved"
    assert [s["slot"] for s in ref["raw_listeners"] if s["listener_raw"]==1011223]==[slot]
    cues=[(s["sequence"],x["actor_id"]) for s in ref["steps"] if s["interaction"]=="Interact"
          for x in s["remaining_consumers"] if "actor_id" in x]
    assert (stage,1011223) in cues
    for key in ("IsAcceptEvent","IsAnnounce"):
        r=ops[key]
        assert r[pc-3][3]==f"SEQ_{stage}" and r[pc][3]==actor
        assert r[pc+3][:3]==("LOADK",7,1) and r[pc+4][3]=="GetQuestUI8AL" and r[pc+7]==("LE",0,7,8)
        assert r[pc+11][3]=="GetQuestBitFlag8" and r[pc+13][2]==1 and r[pc+15]==("EQ",1,9,False)
    meta=read(HAND/"objective-args/sources.json")[str(n)]
    raw=(short.m.ARCH/meta["raw"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==digest
    checked=ops["IsTodoChecked"]
    pos=12+11*(stage-1)
    assert checked[pos-2]==("EQ",0,2,stage-1) and checked[pos][3]=="GetQuestUI8AH"
    assert checked[pos+3]==("LE",1,261,5) and short.m.registered(raw)["IsTodoChecked"].consts[5]==1
    assert ops["GetTodoArgs"][13+8*(stage-1)][3]=="GetQuestUI8AH"
    _,trace=short.m.links.functions(k,meta)
    tx={key:(idx,val) for idx,key,val in read(short.m.ARCH/trace["textTable"])["rows"]}
    ask=ops[f"OnScene{prompt:05d}"]
    text=[tx[ask[i][3]] for i in (16,17,18)]
    assert "總騎士長室" in text[0][1] and [v[1] for v in text[1:]]==["是","否"]
    assert ask[15][3]=="YesNo" and ask[19][3]=="DEFAULT_NO" and list(ask[20:25])==[
        ("CALL",3,6,2),("EQ",0,3,False),("JMP",0,25,0),("SELF",4,0,"CancelEventScene"),("CALL",4,2,1)]
    films={}
    for name,code in ops.items():
        for i,x in enumerate(code):
            if x[0]=="SELF" and x[3]=="PlayCutScene":
                assert i==2 and code[0][3]=="BeginCutScene" and code[5][3]=="EndCutScene"
                films[int(name[-5:])]=tab[code[i+1][3]]
    assert films==({4:804,9:805,13:806} if n==67139 else {13:836})
    assert films[prompt+1]==film
    report=ops[f"OnScene{reward:05d}"]
    assert report[27][3]=="QuestReward" and report[31]==("TEST",3,0,0) and report[32]==("JMP",0,skip,0)
    assert report[33][3]=="QuestCompleted" and report[34][0]=="CALL"
    assert tab["POPRANGE0"]==pop and not any(x[3]=="POPRANGE0" for r in ops.values() for x in r)
    levels=u.native("Level",{5820725,pop})
    a=b.module(WORK/"sb-base/68060-intro")
    name,buf,lvb,sets,layers=a.area_layout(418)
    evidence=[]
    for row,kind,npc in [(5820725,8,1011223),(pop,40,0)]:
        level=levels[row]
        assert (level["Type"],level["Object"],level["Territory"])==(kind,npc,418)
        (l,obj),=[(l,o) for l in layers for o in l.get("objects",[]) if o["id"]==row]
        at=obj["at"]
        p=l["at"]
        num=a.local.u32
        assert struct.unpack_from("<4I",buf,p+num(buf,p+20))==(1,12,1,108858) and sets[108858]==418
        assert num(buf,at)==kind and num(buf,at+4)==row
        if npc:assert num(buf,at+48)==npc and l["id"]==110584 and at==15560
        assert math.dist(struct.unpack_from("<3f",buf,at+12),[level[x] for x in "XYZ"])<.001
        evidence.append(dict(instance=row,layer=l["name"],layerId=l["id"],offset=at,kind=kind))
    return dict(stage=stage,slot=slot,acceptPC=pc,precondition="AL<1 and flag1=false",todo="AH>=1",
        checkedPC=pos,prompt=prompt,promptRows=[v[0] for v in text],yesNoPC=15,cancelPC=23,
        movieScene=prompt+1,roomFilm=film,allFilms=films,unassigned=[806] if n==67139 else [],
        report=reward,rewardFailurePC=skip,layout=name,sha256=hashlib.sha256(buf).hexdigest(),
        placements=evidence,referenceInteractions=cues)

def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[n-1] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==400 and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert len(fixed)<=1
        if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"],t["Unknown0"])==(fixed[0],1,False)
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert not fixed and not opts and t["GilReward"]==k["rewards"]["gil"]==(610 if n==67139 else 1013)
        for i,item in enumerate(opts):
            assert list(item.values())==[t[f"{f}[{i}]"] for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        objects={name:dict(id=value,slots=[(i,t[f"QuestListenerParams[{i}].ActorSpawnSeq"]) for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==value],
                   callbacks=[f for f,r in ops.items() if any(x[3]==name for x in r)])
                   for name,value in tab.items() if name.startswith("EOBJECT")}
        checks=[(name,i,tab[r[i+1][3]]) for name,r in ops.items() for i,x in enumerate(r) if x[3]=="IsQuestCompleted"]
        extra[n]=dict(objects=objects,door=door(n,t,k,ops,tab,u,ref,short,digest),completionChecks=checks)
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]]
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            assert level
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,z,8)
            indices=slots(actor,stage)
            assert len(indices)==(0 if stage==0 else 1)
            bound=[];made=[];movies=[];calls=[]
            for scene in scenes:
                r=ops[f"OnScene{scene:05d}"]
                for i,v in enumerate(r[:-1]):
                    if v[0]!="SELF":continue
                    method=v[3]
                    if method in ["QuestReward","QuestCompleted","QuestOffer","QuestAccepted","YesNo","YesNoQuestBattle","CancelEventScene","Menu"]:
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
            if stage==0:assert [x[2] for x in calls if x[2]!="Menu"]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            menu=0
            for scene,pc,method in calls:
                if method=="Menu":
                    r=ops[f"OnScene{scene:05d}"]
                    width=next(x[2]-3 for x in r[pc:] if x[0]=="CALL")
                    assert width in (2,3,4) and r[pc+width+2][0]=="CALL"
                    assert not menu
                    menu=width
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls))
        plans.append(dict(Id=n,Level=k["level"],Factor=t["ExpFactor"],Fixed=fixed,Prior=prior,Gil=t["GilReward"],Options=opts,Steps=stages,Line=line,Sha=digest))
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
    patch=walking.write_patch(HERE/"commandroom.patch","CommandRoomJourney",(HERE/"CommandRoomJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"commandroom.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes","guarded","stale","failedRewards")]==[2,2,2,2,2],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["entry-transfer","arrival-point","67139-scene-13-film-806","scene-order","reference-travel-interactions","host-ledger","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
