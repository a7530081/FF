"""Verify selected multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="eee76df"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={68030:[[0,1],[3,6],[12],[],[18,19],[21],[22]]}
def encounters(n,t,k,ops,tab,u):
    ev=ops["IsAcceptEvent"]
    checked=ops["IsTodoChecked"]
    assert [checked[i][3] for i in (12,23,34,42,53)]==["GetQuestUI8AL"]*2+["GetQuestBitFlag8"]+["GetQuestUI8AL"]*2
    assert checked[36][2]==1
    assert tab["ITEM0"]==2002067 and tab["ACTOR2"]==1020018
    trade=ops["getNpcTradeItemInfo"]
    assert [trade[i][3] for i in (19,22,26)]==["SEQ_4","ACTOR2","ITEM0"] and trade[27][2]==1
    assert ops["OnScene00018"][30][3]=="NpcTrade" and [ops["GetEventItems"][i][3] for i in (24,25,35,36)]==["ITEM0","GetQuestUI8BH"]*2
    db=read(HAND/"event-layouts/verified.json")["rows"]
    site,=[v for v in db if v["quest"]==n and v["id"]==2007836 and v["stage"]==3]
    loc,=site["found"]
    assert loc["zone"]==614 and loc["instance"]==6790719
    area=u.native("Level",{6793562})[6793562]
    assert (area["Object"],area["Type"],area["EventId"],area["Territory"])==(5000000,49,n,614)
    assert tab["EVENTRANGE0"]==t["QuestListenerParams[1].ConditionValue"]==6793562
    groups={}
    for stage,slot,pc,key,actor,level,pcs in [(1,1,38,"EVENTRANGE0",5000000,6793562,[51,64]),(3,9,104,"EOBJECT1",2007836,6790719,[117])]:
        assert ev[pc][3]==key and ev[pc+3][3]=="GetQuestBitFlag8" and ev[pc+5][2]==1
        assert tab[key]==(level if stage==1 else actor)
        enemies=[]
        for j,i in enumerate(pcs):
            enemy=tab[ev[i][3]]
            v=u.native("Level",{enemy})[enemy]
            assert (v["Type"],v["Territory"])==(9,614)
            assert [t[f"QuestListenerParams[{slot+j+1}].{a}"] for a in ("ActorSpawnSeq","ConditionType","Listener","ConditionValue")]==[stage,3,v["Object"],enemy]
            assert ev[i+3][2]==len(pcs) and ev[i+4][3]=="GetQuestUI8AL"
            enemies.append([enemy,v["Object"],slot+j+1,"GetQuestUI8AL",len(pcs),i])
        groups[stage]=dict(actor=actor,instance=level,area=614,slot=slot,pc=pc,flag=1,enemies=enemies)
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
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]+s["targetEobj"]]
        assert not (k["steps"][1]["targetEnpc"] or k["steps"][1]["targetEobj"])
        contacts.insert(1,(k["steps"][1],dict(eobjId=5000000,levelRow=6793562,territoryId=614)))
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
                    Enemies=[dict(Level=e[0],Base=e[1],Slot=e[2]) for e in g["enemies"]]) if stage in groups else None))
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
    patch=walking.write_patch(HERE/"rescuereceiptroute.patch","RescueReceiptRouteJourney",(HERE/"RescueReceiptRouteJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"rescuereceiptroute.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[20,1],result

    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["active-placement","authoritative-inventory-receipt","range-trigger","enemy-group-assignment","death-attribution","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
