"""Verify selected multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="3d40859"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={67989:[[0,1],[],[12,13],[19,20],[21]]}
combat={67989:1}
def encounters(n,t,k,ops,tab,u):
    ev=ops["IsAcceptEvent"]
    seq=combat[n]
    stage=k["steps"][seq]
    assert stage["type"]=="unresolved" and stage["todos"][0]["qty"]==2
    for seq0 in range(1,len(k["steps"])-1):
        assert ops["IsTodoChecked"][seq0*11+1][3]=="GetQuestUI8AL"
    db=read(HAND/"event-layouts/verified.json")["rows"]
    groups=[]
    for idx,obj in enumerate(stage["targetEobj"]):
        actor=obj["eobjId"]
        row,=[a for a in db if a["quest"]==n and a["stage"]==seq and a["id"]==actor]
        loc,=row["found"]
        pc,=[i for i,v in enumerate(ev) if v[3]==f"EOBJECT{idx}"]
        assert tab[ev[pc][3]]==actor
        flag=pc+3 if ev[pc+3][3]=="GetQuestBitFlag8" else pc+11
        assert ev[flag][3]=="GetQuestBitFlag8" and ev[flag+2][2]==idx+1
        groups.append(dict(actor=actor,instance=loc["instance"],area=loc["zone"],slot=row["slots"][0],pc=pc,flag=idx+1,enemies=[]))
    for pc,x in enumerate(ev):
        if not str(x[3]).startswith("ENEMY"):continue
        key=tab[x[3]]
        slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].ConditionValue")==key]
        owner=max((a for a in groups if a["pc"]<pc),key=lambda a:a["pc"])
        assert slot==owner["slot"]+1+len(owner["enemies"])
        v=u.native("Level",{key})[key]
        assert (v["Type"],v["Territory"])==(9,owner["area"])
        assert [t[f"QuestListenerParams[{slot}].{a}"] for a in ("ActorSpawnSeq","ConditionType","Listener")]==[seq,3,v["Object"]]
        assert ev[pc+3][0]=="LOADK" and ev[pc+7][0]=="LT"
        owner["enemies"].append([key,v["Object"],slot,ev[pc+4][3],ev[pc+3][2],pc])
    for group in groups:
        enemies=group["enemies"]
        assert enemies and all(v[4]==len(enemies) and v[3]==enemies[0][3] for v in enemies)
    assert [len(g["enemies"]) for g in groups]==[2]
    return groups
def collect():
    short=b.module(HAND/"short-main")
    u=short.u

    extra={}
    lookup=read(HAND/"object-coverage/verified.json")["unresolved"]
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[{67982:67895,68470:68028,69893:69602,70835:70786}.get(n,n-1)] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==({67771:20,70835:0}.get(n,400)) and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert fixed=={70465:[44101]}.get(n,[])
        if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"],t["Unknown0"])==(fixed[0],2 if n==70465 else 1,False)
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert not (fixed and opts)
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
        qb=u.native("QuestBattle",{159})[159]
        assert (qb["Quest"],qb["LevelSync"],qb["TimeLimit"],qb["QuestBattleScene"])==(67989,62,30,1)
        assert tab["QUESTBATTLE0"]==k["questBattles"][0]["questBattleId"]==159
        assert [tab[f"TERRITORYTYPE{i}"] for i in (0,1)]==[670,612]
        assert [ops["OnScene00012"][i][3] for i in (28,29)]==["YesNoQuestBattle","QUESTBATTLE0"]
        assert any(v[3]=="CancelEventScene" for v in ops["OnScene00012"])
        assert [ops["IsAcceptDirectorResult"][i][3] for i in (6,10)]==["SEQ_2","DIRECTOR_RESULT_ID_QUEST_BATTLE_1"]
        assert ev[152][3]=="BASE_ID_TERRITORY_TYPE" and t["QuestListenerParams[13].Listener"]==5020000
        marker=u.native("Level",{6844522})[6844522]
        assert (marker["Territory"],marker["Type"])==(612,51)
        extra[n].update(battle=159,territories=[670,612],marker=marker,result=ops["IsAcceptDirectorResult"][10][3])
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]+s["targetEobj"]]
        assert not any(s["seq"]==3 for s,a in contacts)
        contacts.insert(3,(k["steps"][3],dict(enpcBaseId=5020000,levelRow=0,territoryId=612)))
        groups=extra[n]["groups"]=encounters(n,t,k,ops,tab,u)
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            obj="eobjId" in a
            actor,level,z=a["eobjId" if obj else "enpcBaseId"],a["levelRow"],a["territoryId"]
            if stage==combat[n]:
                g,=[x for x in groups if x["actor"]==actor]
                assert obj and slots(actor,stage)==[g["slot"]]
                level,z=g["instance"],g["area"]
            if stage!=3:
                l=u.native("Level",{level})[level]
                assert (l["Object"],l["Territory"],l["Type"])==(actor,z,45 if obj else 8)
            indices=slots(actor,stage)
            assert len(indices)==(0 if stage==0 else 1),(n,actor,stage,indices)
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
            menu=0
            for scene,pc,method in calls:
                if method=="Menu":
                    r=ops[f"OnScene{scene:05d}"]
                    width=next(x[2]-3 for x in r[pc:] if x[0]=="CALL")
                    end=next(j for j in range(pc+1,len(r)) if r[j][0]=="CALL")
                    if (n,scene) in ((69917,12),(70780,4)):
                        assert r[end][3]==0 and r[end+1][:3]==("CALL",r[pc][1],0)
                        keys=[v for x in r[:pc] for v in x[2:] if "_A3_" in str(v)]
                        assert len(set(keys))==len(keys)==(3 if n==69917 else 5)
                        extra[n]["dynamic"]=keys
                        width=len(keys)
                    else:
                        assert width in (2,3,4) and r[end][1]==r[pc][1]
                        keys=[str(x[2] if x[0]=="LOADK" else x[3]).split("_") for x in r[pc+1:end]]
                        assert sum(len(a)>3 and a[3].startswith("A") for a in keys)==width,(n,scene,keys)
                    assert not menu
                    menu=width
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls,
                Group=dict(Bit=g["flag"],Field=g["enemies"][0][3][-2:] if g["enemies"] else "AL",Limit=len(g["enemies"]) or 1,
                    Enemies=[dict(Level=e[0],Base=e[1],Slot=e[2]) for e in g["enemies"]]) if stage==combat[n] else None))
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
    patch=walking.write_patch(HERE/"fortproofroute.patch","FortProofRouteJourney",(HERE/"FortProofRouteJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"fortproofroute.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[10,1],result

    assert result["receiptRejects"]==150,result
    record=dict(base=BASE,replaces="sb-base/67989-battle",live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["trusted-current-instance-ledger","receipt-retention-window","active-placement","director-victory","territory-return","enemy-group-assignment","death-attribution","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
