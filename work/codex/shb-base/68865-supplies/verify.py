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
routes={68865:[[0,1],[6],[12],[21],[],[31,32],[38],[43,44],[51],[55,56]]}
def inspect(n,t,k,ops,tab,u):
    ev=ops["IsAcceptEvent"]
    checked=ops["IsTodoChecked"]
    use=ops["IsEventItemUsable"]
    cond=ops["GetConditionId"]
    items=ops["GetEventItems"]
    assert all(checked[11*i+1][3]=="GetQuestUI8AL" for i in range(1,9))
    assert [s["todos"][0]["qty"] for s in k["steps"][1:]]==[1,1,1,1,1,1,2,1,1]
    assert not k["questBattles"] and not k["instances"]
    assert [tab[f"ITEM{i}"] for i in range(3)]==[2002547,2002548,2002549]
    assert [cond[i][3] for i in (9,12,15)]==["SEQ_2","EVENTRANGE0","EVENT_STATE_MOUNT_LIGHT"]
    assert tab["EVENTRANGE0"]==t["QuestListenerParams[10].ConditionValue"]==7944315
    area=u.native("Level",{7944315})[7944315]
    assert (area["Type"],area["Object"],area["EventId"],area["Territory"])==(49,5000000,n,817)
    evidence={}
    for stage,seqpc,fields in [(4,25,"01"),(5,41,"01"),(6,57,"012"),(7,78,"012"),(8,99,"12"),(255,115,"2")]:
        assert items[seqpc][3]==("SEQ_FINISH" if stage==255 else f"SEQ_{stage}")
        entries=[]
        for j,symbol in enumerate(fields):
            pc=seqpc+4+5*j
            field=("BH","BL","CH")[j]
            assert items[pc][3]=="ITEM"+symbol and items[pc+1][3]=="GetQuestUI8"+field
            active=items[pc+4][2]
            assert active==int((stage,int(symbol)) in ((5,0),(6,1),(7,0),(8,1)))
            entries.append(dict(item=tab["ITEM"+symbol],field=field,active=bool(active),pc=pc))
        evidence[stage]=entries
    for stage,pc in [(5,9),(6,37),(7,56),(8,93)]:
        assert [use[pc+j][3] for j in (0,3,6,9)]==[f"SEQ_{stage}",f"EOBJECT{stage-1}","ITEM0" if stage in (5,7) else "ITEM1","GetQuestBitFlag8"]
        assert use[pc+11][2]==1
    assert [use[i][3] for i in (28,31,75,78,84,87)]==["ENEMY1","ITEM0","ENEMY2","ITEM0","ENEMY3","ITEM0"]
    for scene,pc in [(31,17),(38,0),(43,17),(51,0)]:
        assert ops[f"OnScene{scene:05d}"][pc][3]=="Inventory"
    for scene in (31,43):
        assert ops[f"OnScene{scene:05d}"][14][3]=="LOG_MSG_EVENT_RECT_ERROR_MESSAGE"
    trade=ops["getNpcTradeItemInfo"]
    assert [trade[i][3] for i in (39,42,46)]==["SEQ_FINISH","ACTOR8","ITEM2"]
    assert trade[47][2]==2 and tab["ACTOR8"]==1029216
    assert ops["OnScene00055"][59][3]=="NpcTrade" and ops["OnScene00056"][36][3]=="CancelNpcTrade"
    db=read(HAND/"event-layouts/verified.json")["rows"]
    groups={}
    for stage,pc,first,keys in [(2,110,11,[123]),(5,271,29,[284]),(7,360,40,[373,386])]:
        assert ev[pc+3][3]=="GetQuestBitFlag8" and ev[pc+5][2]==1
        enemies=[]
        for j,i in enumerate(keys):
            level=tab[ev[i][3]]
            row=u.native("Level",{level})[level]
            assert (row["Type"],row["Territory"])==(9,817)
            assert [t[f"QuestListenerParams[{first+j}].{a}"] for a in ("ActorSpawnSeq","ConditionType","Listener","ConditionValue")]==[stage,3,row["Object"],level]
            assert ev[i+3][2]==len(keys) and ev[i+4][3]=="GetQuestUI8AL"
            enemies.append(dict(Level=level,Base=row["Object"],Slot=first+j))
        groups[stage]=dict(Bit=1,Field="AL",Limit=len(keys),Enemies=enemies)
    sites={}
    for stage,level in [(5,7944351),(7,7944353)]:
        entry,=[v for v in db if v["quest"]==n and v["stage"]==stage]
        found,=entry["found"]
        assert found["zone"]==817 and found["instance"]==level and entry["id"]==tab[f"EOBJECT{stage-1}"]
        sites[stage]=found
    return dict(area=area,sites=sites,items=evidence,groups=groups)
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[68864] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==400 and not k["enabled"] and not k["rewards"]["systemRewards"]
        assert not k["rewards"]["items"] and not k["rewards"]["optionalItems"]
        fixed=[];opts=[]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        extra[n]=inspect(n,t,k,ops,tab,u)
        groups=extra[n]["groups"]
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]+s["targetEobj"]]
        assert not (k["steps"][2]["targetEnpc"] or k["steps"][2]["targetEobj"])
        contacts.insert(2,(k["steps"][2],dict(eobjId=5000000,levelRow=7944315)))
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            actor,level=a.get("eobjId",a.get("enpcBaseId")),a["levelRow"]
            z=817
            indices=slots(actor,stage)
            if stage in (5,7):level=extra[n]["sites"][stage]["instance"]
            loc=u.native("Level",{level})[level]
            assert (loc["Object"],loc["Territory"],loc["Type"])==(actor,z,49 if stage==2 else 45 if "eobjId" in a else 8)
            if 5<=stage<=8:
                assert indices=={5:[27,28],6:[33,34],7:[38,39],8:[44,45]}[stage]
                assert actor==tab[f"EOBJECT{stage-1}"]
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
            if stage==0:assert [x[2] for x in calls if x[2] not in ("Menu","CancelEventScene","YesNo")]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            menu=0
            assert not any(x[2]=="Menu" for x in calls)
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if len(indices)==1 else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls,
                Group=groups.get(stage)))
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
    patch=walking.write_patch(HERE/"hivesupplyroute.patch","HiveSupplyRouteJourney",(HERE/"HiveSupplyRouteJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"hivesupplyroute.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[12,1],result

    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["active-placement","listener-activation","event-item-application","trade-confirmation","item-source","inventory-branch","range-trigger","enemy-group-assignment","death-attribution","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
