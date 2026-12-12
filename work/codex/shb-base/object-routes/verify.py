"""Verify eleven multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="1eacdea"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 68829:[[0,1],[],[],[],[21,22]],68831:[[0,1],[],[],[],[],[19],[22]],
 68842:[[0,1],[5],[10],[19,20,21]],68843:[[0,1],[],[],[],[9]],
 68846:[[0,1],[2,3],[8],[14,15],[20],[24,25]],
 68852:[[0,1],[2],[],[],[],[11],[13,14]],68855:[[0,1],[],[15,16]],
 68859:[[0,1],[5],[11],[15]],68864:[[0,1],[4],[6],[],[15],[21]],
 68867:[[0,1],[3],[9],[15]],68869:[[0,1],[2],[7],[8]]
}
trades={68829:(2002618,3),68842:(2002533,1),68852:(2002538,6),68855:(2002578,1)}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    lookup=read(HAND/"multi-coverage/verified.json")["objects"]
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==([68843,68844,68845] if n==68846 else [n-1]) and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==400 and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert fixed=={68829:[26827],68842:[26837],68843:[26839],68852:[7569],68864:[26849]}.get(n,[])
        for j,item in enumerate(fixed):assert (t[f"Reward[{j}]"],t[f"ItemCountReward[{j}]"],t[f"Unknown{j}"])==(item,3 if n==68852 else 1,False)
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert not opts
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
        if n in (68829,68843,68864):
            r=ops["IsEventItemUsable"]
            args=[(i,v[3],tab.get(v[3])) for i,v in enumerate(r) if v[0]=="GETTABLE"]
            assert [v for _,name,v in args if name=="ITEM0"]=={68829:[2002717],68843:[2002534]*3,68864:[2002546]}[n]
            assert [v for _,name,v in args if name.startswith(("EOBJECT","ACTOR"))]=={68829:[5010000],68843:[2009819,2009820,2009821],68864:[2009871]}[n]
            extra[n]["itemConditions"]=args
        if n==68829:
            assert ops["OnScene00005"][34]==("EQ",0,4,2) and ops["OnScene00005"][55][3]=="CancelEventScene"
        if n in trades:
            r=ops["getNpcTradeItemInfo"]
            pc,=[i for i,v in enumerate(r) if v[3] in ("ITEM0","ITEM1")]
            item=r[pc][3]
            assert tab[r[pc-4][3]]==t["TargetEnd"] and (tab[item],r[pc+1][2])==trades[n]
            inv=ops["GetEventItems"]
            fields=[(i,inv[i+1][3]) for i,x in enumerate(inv) if x[3]==item]
            assert fields[-1][1]=="GetQuestUI8BH"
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
                assert reader==("GetQuestUI8AH" if n in (68843,68852) else "GetQuestUI8AL")
                extra[n].setdefault("counter",{})[stage]=reader
                place,=[p for p in lookup[str(n)] if p["id"]==actor and p["seq"]==stage]
                (level,z,typ),=place["matches"]
                assert typ==45 and slots(actor,stage)==place["slots"]
                extra[n].setdefault("placements",[]).append(place)
            assert level
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,z,45 if obj else 8)
            indices=slots(actor,stage)
            if n==68843 or (n==68846 and stage in (1,2,3)) or (n==68864 and stage==3):
                if obj:assert indices=={2009819:[0,1],2009820:[2,3],2009821:[4,5],2009827:[6*(stage-1),6*(stage-1)+1],2009871:[7,8]}[actor]
                else:assert len(indices)==(0 if stage==0 else 1)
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
                    if n==68842 and pc==69:
                        assert menu==2 and width==3 and r[26]==("EQ",0,3,1) and r[59][2]==133
                    else:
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
    patch=walking.write_patch(HERE/"duskobject.patch","DuskObjectJourney",(HERE/"DuskObjectJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"duskobject.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[57,11],result

    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["listener-selection","68842-branch","68852-quantity","68829-extra","trade","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
