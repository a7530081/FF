"""Verify selected multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="eb86389"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={69932:[[0,1],[9],[19],[21],[25],[26],[29]]}
travel={69932:[2,8951710,1024,959,16,8951713]}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    lookup=read(HAND/"object-coverage/verified.json")["unresolved"]
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[{67982:67895,68470:68028,69893:69602,70835:70786}.get(n,n-1)] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==({70286:20,70835:0}.get(n,400)) and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert fixed=={69145:[26858],69183:[27882],69893:[35666],69917:[35678]}.get(n,[])
        if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"],t["Unknown0"])==(fixed[0],2 if n==69183 else 1,False)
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
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]+s["targetEobj"]]
        row,=[x for x in read(HAND/"event-layouts/verified.json")["rows"] if x["quest"]==n and x["stage"]==2]
        assert row["status"]=="transfer" and row["found"][0]["instance"]==8951710
        assert ev[149][3]=="OBJ_KIND_PC" and ev[157][3]=="GetQuestBitFlag8" and ev[159][2]==1
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            obj="eobjId" in a
            actor,level,z=a["eobjId" if obj else "enpcBaseId"],a["levelRow"],a["territoryId"]
            if stage==2:level,z=8951710,1024
            if stage==255:level,z=9064004,959
            if stage==3:
                assert step["todos"][0]["qty"]==3 and ops["IsTodoChecked"][34][3]=="GetQuestUI8AL"
                assert ev[185][3]=="ACTOR8" and tab["ACTOR8"]==actor and ev[188][3]=="GetQuestBitFlag8" and ev[190][2]==1
                entries=[]
                for j in range(3):
                    pc=198+13*j
                    assert ev[pc][3]==f"ENEMY{j}" and ev[pc+3][2]==3 and ev[pc+4][3]=="GetQuestUI8AL"
                    key=tab[ev[pc][3]]
                    l=u.native("Level",{key})[key]
                    assert (l["Type"],l["Territory"],l["Object"],key)==(9,959,14077,8951718+j)
                    assert [t[f"QuestListenerParams[{19+j}].{a}"] for a in ("ActorSpawnSeq","ConditionType","ConditionValue","Listener")]==[3,3,key,14077]
                    entries.append([pc,19+j,key,14077])
                extra[n]["enemies"]=entries
            if n in travel:
                seq,location,src,dst,slot,marker=travel[n]
                if level is None:
                    assert lookup[str(n)][0]["npcs"][str(actor)]==[[location,src]]
                    level,z=location,src
                if stage==seq:
                    assert step["type"]=="unresolved" and tab["TERRITORYTYPE0"]==dst
                    assert slots(5020000,stage)==[slot] and slots(actor,stage)==[17]
                    pc,=[i for i,v in enumerate(ev) if v[3]=="BASE_ID_TERRITORY_TYPE"]
                    assert ev[pc-3][3]==f"SEQ_{stage}" and (tab.get(ev[pc+6][3])==actor or (ev[pc+6][3]=="GetCurrentTerritoryType" and ev[pc+8][3]=="TERRITORYTYPE0"))
                    assert marker in [v for a,v in tab.items() if a.startswith("POPRANGE")]
                    mark=u.native("Level",{marker})[marker]
                    assert (mark["Territory"],mark["Type"])==(dst,40) and (level,z)==(location,src)
                    extra[n]["travel"]=[pc,src,dst,slot,level,marker]
            assert level
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,z,45 if obj or (n==69312 and stage==0) else 8)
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
    patch=walking.write_patch(HERE/"moonarrival.patch","MoonArrivalJourney",(HERE/"MoonArrivalJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"moonarrival.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[6,1],result

    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["arrival-dispatch","repeat-npc","active-source","trade","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
