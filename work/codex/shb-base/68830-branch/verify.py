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
routes={68830:[[0,1],[4],[9],[13],[],[21],[22,23]]}

def check_menu(u,ops):
    r=ops["OnScene00023"]
    assert r[13]==("SELF",4,1,"GetClassJob") and r[14]==("CALL",4,2,2)
    assert not any(x[1]==4 for x in r[15:463])
    special={24:("WHITE","WHM","White Mage"),28:("SCHOLAR","SCH","Scholar"),
             33:("ASTROLOGIAN","AST","Astrologian"),6:("CONJURER","CNJ","Conjurer"),26:("ARCANIST","ACN","Arcanist")}
    jobs=u.native("ClassJob",set(special)|{1,40})
    for i,(key,(symbol,abbr,english)) in enumerate(special.items()):
        assert (jobs[key]["Column1"],jobs[key]["Column30"])==(abbr,english)
        pc=463+i*3
        assert r[pc][3]=="CLASS_JOB_"+symbol
        assert r[pc+1]==("EQ",int(i!=4),4,22)
        assert r[pc+2][0]=="JMP" and r[pc+2][2]==(478 if i!=4 else 486)
    assert jobs[1]["Column1"]=="GLA" and jobs[40]["Column1"]=="SGE"
    assert [i for i,x in enumerate(r) if x[3]=="Menu"]==[478,486]
    for pc,count in [(478,3),(486,2)]:
        assert r[pc+count+2]==("CALL",22,count+3,2)
        assert [x[3].split("_")[3] for x in r[pc+1:pc+count+2]]==["Q1"]+["A1"]*count
    assert r[479:482]==r[487:490] and r[485][2]==492
    assert r[638][3]=="QuestReward" and r[644][3]=="QuestCompleted"
    return dict(three=[v[1] for v in special.values()],twoExamples=["GLA","SGE"],branches=[478,486])

def encounters(n,t,k,ops,tab,u):
    ev=ops["IsAcceptEvent"]
    assert [ops["IsTodoChecked"][i][3] for i in (12,23,34,45,56)]==["GetQuestUI8AL"]*5
    assert [ops["GetConditionId"][i][3] for i in (9,12,15)]==["SEQ_2","EVENTRANGE0","EVENT_STATE_MOUNT_LIGHT"]
    assert k["steps"][2]["todos"][0]["qty"]==1 and k["steps"][4]["todos"][0]["qty"]==2
    db=read(HAND/"event-layouts/verified.json")["rows"]
    site,=[v for v in db if v["quest"]==n and v["id"]==2009848 and v["stage"]==4]
    loc,=site["found"]
    assert loc["zone"]==815 and loc["instance"]==7925897
    levels=u.native("Level",{7925885,7925897,7926371,7961195})
    area=levels[7925885]
    assert (area["Object"],area["Type"],area["EventId"],area["Territory"])==(5000000,49,n,815)
    assert tab["EVENTRANGE0"]==t["QuestListenerParams[5].ConditionValue"]==7925885
    groups={}
    for stage,slot,pc,key,actor,level,marker,pcs in [(2,5,80,"EVENTRANGE0",5000000,7925885,7926371,[93]),(4,12,133,"EOBJECT1",2009848,7925897,7961195,[146,159])]:
        assert ev[pc][3]==key and ev[pc+3][3]=="GetQuestBitFlag8" and ev[pc+5][2]==1
        assert tab[key]==(level if stage==2 else actor)
        assert levels[marker]["Type"]==51 and levels[marker]["Territory"]==815
        assert levels[level]["Type"]==(49 if stage==2 else 45) and levels[level]["Object"]==actor
        assert levels[level]["Territory"]==815 and marker in k["steps"][stage]["areaRows"][0]["rows"]
        assert math.dist([levels[level][a] for a in "XYZ"],[levels[marker][a] for a in "XYZ"])<levels[marker]["Radius"]
        enemies=[]
        for j,i in enumerate(pcs):
            enemy=tab[ev[i][3]]
            v=u.native("Level",{enemy})[enemy]
            assert (v["Type"],v["Territory"])==(9,815)
            assert [t[f"QuestListenerParams[{slot+j+1}].{a}"] for a in ("ActorSpawnSeq","ConditionType","Listener","ConditionValue")]==[stage,3,v["Object"],enemy]
            assert ev[i+3][2]==len(pcs) and ev[i+4][3]=="GetQuestUI8AL"
            enemies.append([enemy,v["Object"],slot+j+1,"GetQuestUI8AL",len(pcs),i])
        groups[stage]=dict(actor=actor,instance=level,area=815,slot=slot,pc=pc,flag=1,enemies=enemies)
    return groups
def collect():
    short=b.module(HAND/"short-main")
    u=short.u

    extra={}
    lookup=read(HAND/"object-coverage/verified.json")["unresolved"]
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[68829] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==400 and k["level"]==70 and not k["enabled"]
        assert not any(k["rewards"][kind] for kind in ("systemRewards","items","optionalItems"))
        assert t["GilReward"]==k["rewards"]["gil"]==934
        fixed=[];opts=[]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        objects={name:dict(id=value,slots=[(i,t[f"QuestListenerParams[{i}].ActorSpawnSeq"]) for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==value],
                   callbacks=[f for f,r in ops.items() if any(x[3]==name for x in r)])
                   for name,value in tab.items() if name.startswith("EOBJECT")}
        checks=[(name,i,tab[r[i+1][3]]) for name,r in ops.items() for i,x in enumerate(r) if x[3]=="IsQuestCompleted"]
        extra[n]=dict(menu=check_menu(u,ops),objects=objects,completionChecks=checks)
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]+s["targetEobj"]]
        assert not (k["steps"][2]["targetEnpc"] or k["steps"][2]["targetEobj"])
        contacts.insert(2,(k["steps"][2],dict(eobjId=5000000,levelRow=7925885,territoryId=815)))
        groups=extra[n]["groups"]=encounters(n,t,k,ops,tab,u)
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            obj="eobjId" in a
            actor,level,z=a["eobjId" if obj else "enpcBaseId"],a["levelRow"],a["territoryId"]
            if stage in groups:
                g=groups[stage]
                assert g["actor"]==actor and slots(actor,stage)==[g["slot"]]
                level,z=g["instance"],g["area"]
            else:
                loc=u.native("Level",{level})[level]
                assert (loc["Object"],loc["Territory"],loc["Type"])==(actor,z,8)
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
            menu=3 if stage==255 else 0  # maximum only, exact width checked at payment
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls,
                Group=dict(Bit=g["flag"],Field=g["enemies"][0][3][-2:] if g["enemies"] else "AL",Limit=len(g["enemies"]) or 1,
                    Enemies=[dict(Level=e[0],Base=e[1],Slot=e[2]) for e in g["enemies"]]) if stage in groups else None))
        assert len(stages[-1]["Made"])==16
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
    patch=walking.write_patch(HERE/"amber68830route.patch","Amber68830RouteJourney",(HERE/"Amber68830RouteJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"amber68830route.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[16,1],result

    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["active-placement","active-classjob","range-trigger","enemy-group-assignment","death-attribution","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
