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
routes={69149:[[0,1],[7],[10],[15],[],[],[],[35],[38]]}
def inspect(n,t,k,ops,tab,u):
    ev=ops["IsAcceptEvent"]
    checked=ops["IsTodoChecked"]
    use=ops["IsEventItemUsable"]
    cond=ops["GetConditionId"]
    items=ops["GetEventItems"]
    assert [checked[i][3] for i in (12,23,34,45,56)]==["GetQuestUI8AL"]*3+["GetQuestUI8AH","GetQuestUI8AL"]
    assert tab["ITEM0"]==2002559 and tab["ACTOR6"]==5010000
    assert [items[i][3] for i in (14,25,36,47,58,69)]==["ITEM0"]*6
    assert [items[i][3] for i in (15,26,37,48,59,70)]==["GetQuestUI8BH"]*3+["GetQuestUI8CH"]+["GetQuestUI8BH"]*2
    assert not k["questBattles"] and not k["instances"]
    assert [s["todos"][0]["qty"] for s in k["steps"][1:]]==[1,1,1,3,1,1]
    areas=[8030748,8030753]
    loc=u.native("Level",{*areas,7934699,8030745,8031150,8031154})
    def near(marker,target):
        x,y=loc[marker],loc[target]
        assert (x["Type"],x["Territory"])==(51,815)
        return math.dist([x[a] for a in "XYZ"],[y[a] for a in "XYZ"])<x["Radius"]
    assert k["steps"][1]["areaRows"][0]["rows"]==[8030745] and near(8030745,7934699)
    ranges={}
    for j,stage in enumerate((2,3)):
        row=areas[j]
        assert tab[f"EVENTRANGE{j}"]==row
        assert [loc[row][a] for a in ("Object","Type","EventId","Territory")]==[5000000,49,n,815]
        marker,=k["steps"][stage]["areaRows"][0]["rows"]
        assert near(marker,row) and not near(marker,areas[1-j])
        pc=9+j*19
        assert [use[pc+i][3] for i in (0,3,6,9)]==[f"SEQ_{stage}","ACTOR6","ITEM0","GetQuestBitFlag8"]
        assert use[pc+11][2]==1
        assert [cond[i+j*11][3] for i in (9,14,17)]==[f"SEQ_{stage}","ACTOR6","EVENT_STATE_MOUNT_NORMAL"]
        assert ev[98+27*j][3]=="ACTOR6"
        slots=[8+5*j,9+5*j]
        for slot in slots:
            assert [t[f"QuestListenerParams[{slot}].{a}"] for a in ("Listener","ActorSpawnSeq","ConditionValue")]==[5010000,stage,0]
        ranges[stage]=dict(marker=marker,range=row,slots=slots,candidate=True)
    assert not any(x[3] in ("EVENTRANGE0","EVENTRANGE1") for r in ops.values() for x in r)
    db=read(HAND/"event-layouts/verified.json")["rows"]
    groups={}
    for i,(slot,pc,field) in enumerate([(18,152,"BL"),(20,178,"AL"),(22,204,"BH")]):
        actor=tab[f"EOBJECT{i}"]
        site,=[v for v in db if v["quest"]==n and v["id"]==actor and v["stage"]==4]
        candidate,=site["found"]
        assert site["slots"]==[slot] and candidate["zone"]==815
        assert ev[pc][3]==f"EOBJECT{i}" and ev[pc+3][3]=="GetQuestBitFlag8" and ev[pc+5][2]==i+1
        assert ev[pc+13][3]==f"ENEMY{i}" and ev[pc+16][2]==1 and ev[pc+17][3]=="GetQuestUI8"+field
        enemy=tab[f"ENEMY{i}"]
        v=u.native("Level",{enemy})[enemy]
        assert (v["Type"],v["Territory"],v["Object"])==(9,815,10883)
        assert [t[f"QuestListenerParams[{slot+1}].{a}"] for a in ("ActorSpawnSeq","ConditionType","Listener","ConditionValue")]==[4,3,10883,enemy]
        groups[actor]=dict(instance=candidate["instance"],slot=slot,pc=pc,flag=i+1,field=field,enemy=enemy)
    return dict(ranges=ranges,groups=groups)
def collect():
    short=b.module(HAND/"short-main")
    u=short.u

    extra={}

    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[69148] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==400 and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert fixed==[26861] and not k["rewards"]["optionalItems"]
        assert (t["Reward[0]"],t["ItemCountReward[0]"],t["Unknown0"])==(26861,1,False)
        opts=[]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        extra[n]=inspect(n,t,k,ops,tab,u)
        groups=extra[n]["groups"]
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]+s["targetEobj"]]
        for stage in (2,3):
            step=k["steps"][stage]
            assert not (step["targetEnpc"] or step["targetEobj"])
            # 5010000 is the callback actor. Never treat the candidate range as its instance.
            contacts.insert(stage,(step,dict(enpcBaseId=5010000,levelRow=0,territoryId=815)))
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            actor,level=a.get("eobjId",a.get("enpcBaseId")),a["levelRow"]
            z=815
            indices=slots(actor,stage)
            if stage==4:
                g=groups[actor]
                assert indices==[g["slot"]]
                level=g["instance"]
            elif stage in (2,3):
                assert indices==extra[n]["ranges"][stage]["slots"]
            else:
                if stage==1:level=7934699
                loc=u.native("Level",{level})[level]
                assert (loc["Object"],loc["Territory"],loc["Type"])==(actor,z,8)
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
            menu=0
            for scene,pc,method in calls:
                if method=="Menu":
                    r=ops[f"OnScene{scene:05d}"]
                    width=next(x[2]-3 for x in r[pc:] if x[0]=="CALL")
                    end=next(j for j in range(pc+1,len(r)) if r[j][0]=="CALL")
                    assert width==3 and stage in (2,3) and r[end][1]==r[pc][1]
                    assert sum(f"_A{stage-1}_" in str(x[3]) for x in r[pc+1:end])==width
                    menu=width
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if len(indices)==1 else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls,
                Group=dict(Bit=g["flag"],Field=g["field"],Limit=1,
                    Enemies=[dict(Level=g["enemy"],Base=10883,Slot=g["slot"]+1)]) if stage==4 else None))
        assert [s["Menu"] for s in stages]==[0,0,3,3,0,0,0,0,0]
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
    patch=walking.write_patch(HERE/"jerykroute.patch","JerykRouteJourney",(HERE/"JerykRouteJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"jerykroute.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[54,1],result

    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["active-placement","listener-activation","event-item-application","menu-branches","range-trigger","enemy-group-assignment","death-attribution","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
