"""Verify eleven multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="f9fe77d"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 68491:[[0,1],[2],[],[10,11]],67995:[[0,1],[],[13,14],[16]],
 68172:[[0,1],[2],[],[],[],[],[14,15]],68174:[[0,1],[],[5,6]],
 68001:[[0,1],[7],[],[],[],[37,38]],68014:[[0,1],[7],[18],[21]],
 68215:[[0,1],[],[13],[15]],68028:[[0,1],[5],[9],[13],[16]],
 68483:[[0,1]]+[[] for _ in range(11)]+[[40,41]],
 68083:[[0,1],[8,9],[16],[22]],68507:[[0,1],[4],[8],[11]]
}
trades={68491:(2002393,1),68172:(2002077,6),68174:(2002334,1),68001:(2002110,3),68483:(2002177,15)}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    lookup=read(HAND/"multi-coverage/verified.json")["objects"]
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior=={68491:[67992],68172:[67997],68174:[68171,68172,68173],68215:[68016],68483:[68057]}.get(n,[n-1]) and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==(400 if n<68507 else 20) and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert fixed==([21278,26891] if n==68507 else [])
        for j,item in enumerate(fixed):assert (t[f"Reward[{j}]"],t[f"ItemCountReward[{j}]"],t[f"Unknown{j}"])==(item,1,False)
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
        if n==68483:
            r=ops["IsEventItemUsable"]
            assert [(i,v[3]) for i,v in enumerate(r) if v[0]=="GETTABLE"]==[(9,"SEQ_1"),(12,"EOBJECT0"),(15,"ITEM0"),(28,"SEQ_3"),(31,"EOBJECT4"),(34,"ITEM0")]
            assert [tab[x] for x in ("EOBJECT0","EOBJECT4","ITEM0")]==[2007926,2007927,2002176]
            extra[n]["useItem"]=2002176
        if n in trades:
            r=ops["getNpcTradeItemInfo"]
            pc,=[i for i,v in enumerate(r) if v[3] in ("ITEM0","ITEM1")]
            item=r[pc][3]
            assert tab[r[pc-4][3]]==t["TargetEnd"] and (tab[item],r[pc+1][2])==trades[n]
            inv=ops["GetEventItems"]
            fields=[(i,inv[i+1][3]) for i,x in enumerate(inv) if x[3]==item]
            assert fields[-1][1]==("GetQuestUI8BL" if n==68483 else "GetQuestUI8BH")
            assert any(x[3]=="NpcTrade" for x in ops[f"OnScene{routes[n][-1][0]:05d}"])
            extra[n].update(trade=trades[n],tradePc=pc,fields=fields)
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]+s["targetEobj"]]
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            obj="eobjId" in a
            actor,level,z=a["eobjId" if obj else "enpcBaseId"],a["levelRow"],a["territoryId"]
            if obj:
                assert step["type"]=="interact-eobj" and [x["qty"] for x in step["todos"]]==[len(step["targetEobj"])]
                todo=step["todos"][0]
                reader=ops["IsTodoChecked"][12+11*todo["index"]][3]
                assert reader==("GetQuestUI8AH" if n==68483 and stage in (2,4) else "GetQuestUI8AL")
                extra[n].setdefault("counter",{})[stage]=reader
                place,=[p for p in lookup[str(n)] if p["id"]==actor and p["seq"]==stage]
                (level,z,typ),=place["matches"]
                assert typ==45 and slots(actor,stage)==place["slots"]
                extra[n].setdefault("placements",[]).append(place)
            if actor==1023650 and not level:
                assert (n,stage)==(68014,255)
                level,z=7010345,613
            assert level
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,z,45 if obj else 8)
            indices=slots(actor,stage)
            if n==68483 and stage in (1,3):
                assert indices==([4,5] if stage==1 else [15,16])
                assert [t[f"QuestListenerParams[{i}].QuestUInt8A"] for i in indices]==[1,8]
                assert [t[f"QuestListenerParams[{i}].ActorDespawnSeq"] for i in indices]==[255,0 if stage==1 else 2]
            else:assert len(indices)==(0 if stage==0 else 1)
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
            if stage==0:assert [x[2] for x in calls if x[2]!="Menu"]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            menu=0
            for scene,pc,method in calls:
                if method=="Menu":
                    r=ops[f"OnScene{scene:05d}"]
                    width=next(x[2]-3 for x in r[pc:] if x[0]=="CALL")
                    end=next(j for j in range(pc+1,len(r)) if r[j][0]=="CALL")
                    assert width in (2,3,4) and r[end][1]==r[pc][1]
                    assert sum("_A" in str(x[2] if x[0]=="LOADK" else x[3]) for x in r[pc+1:end])==width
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
    patch=walking.write_patch(HERE/"easternobject.patch","EasternObjectJourney",(HERE/"EasternObjectJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"easternobject.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[83,11],result
    assert result["orders"]==720
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["68483-slots","68014-location","68172-quantity","trade","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
