"""Verify selected multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="b0fb1bd"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={69308:[[0,1],[7],[],[],[],[],[],[],[58,59],[66],[67]]}
def encounters(n,t,k,ops,tab,u,short,digest):
    meta=read(HAND/"objective-args/sources.json")[str(n)]
    raw=(short.m.ARCH/meta["raw"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==digest
    constants=short.m.registered(raw)["IsTodoChecked"].consts
    checked=ops["IsTodoChecked"]
    assert checked[21]==("EQ",0,2,1) and checked[23]==("SELF",5,1,"GetQuestUI8AH")
    assert checked[25]==("CALL",5,3,2) and checked[26]==("LE",1,263,5) and constants[7]==3
    assert checked[27][2]==29 and checked[29][:3]==("LOADBOOL",5,1)
    assert ops["GetTodoArgs"][21][3]=="GetQuestUI8AH"
    assert t["TodoParams[1].ToDoCompleteSeq"]==2 and t["TodoParams[1].ToDoQty"]==k["steps"][2]["todos"][0]["qty"]==3
    assert [t[f"TodoParams[1].ToDoLocation[{i}]"] for i in range(6)]==list(range(8370885,8370891))
    assert (tab["ITEM0"],tab["ITEM1"],tab["EVENTACTION0"])==(2003001,2003002,12)
    assert [ops["GetEventItems"][i][3] for i in [21,25,26,30,31,37,41,42]]==["SEQ_2","ITEM0","GetQuestUI8DL","ITEM1","GetQuestUI8EH","SEQ_3","ITEM1","GetQuestUI8BH"]
    assert [ops["OnScene00059"][i][3] for i in (7,8)]==["GetNumOfItems","ITEM1"]
    ev=ops["IsAcceptEvent"]
    usable=ops["IsEventItemUsable"]
    assert ev[119][3]==usable[9][3]=="SEQ_2"
    db=read(HAND/"event-layouts/verified.json")["rows"]
    levels=u.native("Level",{v for k,v in tab.items() if k.startswith("ENEMY")}|set(range(8370846,8370852)))
    groups={}
    j=0
    for i,(slot,pc,use,field,limit) in enumerate([(12,122,12,"CL",3),(17,174,55,"DH",3),(22,226,98,"AL",2),(26,265,132,"BH",3),(31,317,175,"BL",1),(34,343,200,"CH",1)]):
        actor=2011074+i
        assert ev[pc][3]==usable[use][3]==f"EOBJECT{i}" and tab[f"EOBJECT{i}"]==actor
        assert usable[use+3][3]=="ITEM0" and ev[pc+3][3]==usable[use+6][3]=="GetQuestBitFlag8"
        assert ev[pc+5][2]==usable[use+8][2]==i+1 and ev[pc+7][3] is usable[use+10][3] is False
        site,=[r for r in db if r["quest"]==n and r["stage"]==2 and r["id"]==actor]
        loc,=site["found"]
        level=8370846+i
        assert (loc["instance"],loc["zone"],site["slots"])==(level,813,[slot,slot+1])
        assert [levels[level][a] for a in ("Type","Object","Territory")]==[45,actor,813]
        enemies=[]
        for idx in range(limit):
            p=pc+13*(idx+1)
            assert ev[p][3]==usable[use+16+idx*9][3]==f"ENEMY{j}"
            assert ev[p+3][2]==limit and ev[p+4][3]=="GetQuestUI8"+field and ev[p+7][0]=="LT"
            key=tab[f"ENEMY{j}"]
            base=levels[key]["Object"]
            assert (levels[key]["Type"],levels[key]["Territory"])==(9,813)
            enemy_slot=slot+2+idx
            assert [t[f"QuestListenerParams[{enemy_slot}].{a}"] for a in ("ActorSpawnSeq","ConditionType","Listener","ConditionValue")]==[2,3,base,key]
            enemies.append([key,base,enemy_slot,field,p])
            j+=1
        groups[actor]=dict(instance=level,area=813,slots=site["slots"],pc=pc,use=use,flag=i+1,enemies=enemies)
    assert j==13
    return groups

def collect():
    short=b.module(HAND/"short-main")
    u=short.u

    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[69307] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==20 and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert fixed==[]
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert [o['Id'] for o in opts]==[29503,29498,29500,27994] and all(not o['Hq'] and o['Count']==2 for o in opts)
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
        extra[n]=dict(objects=objects,completionChecks=checks)
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]+s["targetEobj"]]
        groups=extra[n]["groups"]=encounters(n,t,k,ops,tab,u,short,digest)
        extra[n]["todo"]=dict(index=1,field="UI8AH",limit=3,pc=26,constant=7)
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            obj="eobjId" in a
            actor,level,z=a["eobjId" if obj else "enpcBaseId"],a["levelRow"],a["territoryId"]
            indices=slots(actor,stage)
            if stage==2:
                g=groups[actor]
                assert indices==g["slots"]
                level,z=g["instance"],g["area"]
            else:
                loc=u.native("Level",{level})[level]
                assert (loc["Object"],loc["Territory"],loc["Type"])==(actor,z,45 if obj else 8)
                assert len(indices)==(0 if stage==0 else 1)
            bound=[];made=[];movies=[];calls=[]
            for scene in scenes:
                r=ops[f"OnScene{scene:05d}"]
                for i,v in enumerate(r[:-1]):
                    if v[0]!="SELF":continue
                    method=v[3]
                    if isinstance(method,int) and r[i-1][0]=="LOADK" and r[i-1][1]==method:
                        method=r[i-1][2]
                    if method in ["QuestReward","QuestCompleted","QuestOffer","QuestAccepted","YesNo","YesNoQuestBattle","CancelEventScene","Menu"]:
                        calls.append([scene,i,method])
                    if method not in ("BindCharacter","CreateCharacter","PlayCutScene"):continue
                    symbol=r[i+1][3]
                    key=tab[symbol]
                    if method=="BindCharacter":
                        bnd=u.native("Level",{key})[key]
                        assert bnd["Type"]==8
                        matches=slots(bnd["Object"],stage)
                        assert len(matches)<=1
                        bound.append(dict(Npc=bnd["Object"],Level=key,Area=bnd["Territory"],Slot=matches[0] if matches else None))
                    elif method=="CreateCharacter":made.append(key)
                    else:movies.append(key)
            if stage==0:assert [x[2] for x in calls if x[2] not in ("Menu","CancelEventScene","YesNo")]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            assert not any(x[2] in ("Menu","YesNo","YesNoQuestBattle") for x in calls)
            menu=0
            gate=False
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls,
                Group=dict(Bit=g["flag"],Field=g["enemies"][0][3][-2:] if g["enemies"] else "AL",Limit=len(g["enemies"]) or 1,
                    Enemies=[dict(Level=e[0],Base=e[1],Slot=e[2]) for e in g["enemies"]]) if stage==2 else None))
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
    patch=walking.write_patch(HERE/"fang69308route.patch","Fang69308RouteJourney",(HERE/"Fang69308RouteJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"fang69308route.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and result["orders"]==120 and [result[k] for k in ("paid","routes")]==[120,1],result

    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["stage-2-slot","event-item-DL-EH-BH","trade-quantity","stage-4-wait","enemy-group-assignment","death-attribution","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
