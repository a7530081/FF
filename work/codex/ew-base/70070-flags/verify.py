"""Verify 70070 completion flags and the final object against local source rows and the isolated service."""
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
routes={70070:[[0,1],[5],[10],[16]]}
def flags(n,t,k,ops,tab,u):
    assert [x for key,x in t.items() if key.startswith("PreviousQuest[") and x]==[70069]
    assert t["GilReward"]==1044 and k["level"]==90
    assert tab["CUT_SCENE_01"]==2822 and tab["CUT_SCENE_02"]==2823
    assert [ops["OnScene00005"][i][3] for i in (114,128)]==["YesNo","CancelEventScene"]
    assert ops["OnScene00005"][118]==("JMP",0,128,0)
    assert [ops["OnScene00010"][i][3] for i in (5,6)]==["PlayCutScene","CUT_SCENE_01"]
    scene=ops["OnScene00016"]
    native=u.native("Quest",{67930,69165})
    assert [native[i]["Id"] for i in (67930,69165)]==["HeaVny241_02394","LucKbz001_03629"]
    for i,quest in enumerate([67930,69165]):
        key=f"QST_COMP_CHK_{i:02d}"
        assert t[f"QuestParams[{28+i}].ScriptInstruction"]==key and t[f"QuestParams[{28+i}].ScriptArg"]==tab[key]==quest
        pc=2+i*6
        assert scene[i]==("LOADK",3+i,0,0)
        assert list(scene[pc:pc+6])==[("SELF",5,1,"IsQuestCompleted"),("GETTABLE",7,0,key),
            ("CALL",5,3,2),("EQ",0,5,True),("JMP",0,pc+6,0),("LOADK",3+i,1,0)]
    assert list(scene[16:22])==[("SELF",5,0,"PlayCutScene"),("GETTABLE",7,0,"CUT_SCENE_02"),
        ("LOADNIL",8,8,0),("MOVE",9,3,0),("MOVE",10,4,0),("CALL",5,6,1)]
    assert [scene[i][3] for i in (14,22,31,40)]==["BeginCutScene","EndCutScene","QuestReward","QuestCompleted"]
    assert list(scene[34:37])==[("CALL",5,4,3),("TEST",5,0,0),("JMP",0,45,0)]
    assert scene[41]==("CALL",7,2,1) and scene[45]==("MOVE",7,5,0)
    target,=k["steps"][-1]["targetEobj"]
    assert (target["eobjId"],target["levelRow"],target["territoryId"])==(2012837,9162891,1056)
    assert t["TargetEnd"]==t["QuestListenerParams[13].Listener"]==tab["EOBJECT0"]==2012837
    assert t["QuestListenerParams[13].ActorSpawnSeq"]==255 and t["TodoParams[2].ToDoLocation[0]"]==9162891
    assert u.native("EObj",{2012837})[2012837]["Column9"]==n
    assert tab["EVENTACTION0"]==12 and u.native("EventAction",{12})[12]["Column0"]=="等待"
    event=ops["IsAcceptEvent"]
    assert event[149][3]=="SEQ_FINISH" and event[152][3]=="EOBJECT0" and event[155]==("LOADBOOL",7,1,0)
    a=b.module(WORK/"sb-base/68060-intro")
    name,buf,lvb,sets,layers=a.area_layout(1056)
    layer,obj=[(l,o) for l in layers for o in l.get("objects",[]) if o["id"]==9162891][0]
    assert sum(o["id"]==9162891 for l in layers for o in l.get("objects",[]))==1
    assert (layer["name"],layer["id"],obj["at"])==("Qst_AktKmh109",266113,2280)
    at=layer["at"]
    read32=a.local.u32
    head=struct.unpack_from("<6I",buf,at+read32(buf,at+20))
    assert head==(1,12,3,265594,266983,266984) and all(sets[x]==1056 for x in head[3:])
    assert [read32(buf,2280+i) for i in (0,4,48)]==[45,9162891,2012837]
    loc=u.native("Level",{9162891})[9162891]
    assert math.dist(struct.unpack_from("<3f",buf,2292),[loc[x] for x in "XYZ"])<.001
    return dict(scene=16,film=2823,args=[None,67930,69165],queryPC=[2,8],playPC=16,rewardPC=31,
        rewardFailurePC=45,completedPC=40,object=2012837,instance=9162891,slot=13,action=12,territory=1056,
        layer=266113,sets=head[3:],offset=2280,path=name,lgbSha256=hashlib.sha256(buf).hexdigest(),
        lvbSha256=hashlib.sha256(lvb).hexdigest(),combinations=[[x,y] for x in (0,1) for y in (0,1)])
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[n-1] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==20 and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert len(fixed)<=1
        if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"],t["Unknown0"])==(fixed[0],1,False)
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert not fixed and [x['Id'] for x in opts]==list(range(44282,44287)) and all(x['Count']==1 and not x['Hq'] for x in opts)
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
        extra[n]=dict(objects=objects,flags=flags(n,t,k,ops,tab,u),completionChecks=checks)
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]]
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            assert level
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,z,45 if n==70070 and stage==255 else 8)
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
    prior=read(HERE.parent/"multi-talk/verified.json")
    assert "70070-event-object" in prior["open"] and "movie-branches" in prior["open"]
    assert [p for p in prior["plans"] if p["Id"]==70070]==plans
    assert prior["placements"]["70070"]["completionChecks"]==[list(v) for v in extra[70070]["completionChecks"]]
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
    patch=walking.write_patch(HERE/"moon70070.patch","Moon70070Journey",(HERE/"Moon70070Journey.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"moon70070.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int prior,int level,int first,int second").replace("log.Completed.Add(prior);","log.Completed.Add(prior); if(first==1)log.Completed.Add(67930); if(second==1)log.Completed.Add(69165);")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","combinations","routes","failedRewards","flagConflicts")]==[20,4,1,20,40],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["live-object-dispatch","actual-film-content","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
