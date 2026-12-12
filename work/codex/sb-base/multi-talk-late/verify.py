"""Verify twelve multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="58bc126"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 68059:[[0,1],[5,6],[10],[12],[13],[22]],
 68063:[[0,1],[5],[11],[23]],68066:[[0,1],[6],[8],[22,23]],
 68087:[[0,1],[6],[14],[22],[27],[37],[39],[41]],
 68503:[[0,1],[4,5],[6],[8],[9],[10,11],[12]],
 68504:[[0,1],[2],[3],[5],[7,8]],68505:[[0,1],[2],[3],[5,6],[7]],
 68506:[[0,1],[2],[7],[12,14],[17],[20,22],[25],[28]],
 68608:[[0,1],[8,9,10],[19,20],[24]],68682:[[0,1],[8,9],[12],[15]],
 68684:[[0,1],[3,4],[6],[8],[16],[24,25],[30]],68716:[[0,1],[3,4],[6],[8]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[n-1] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==(400 if n<68503 else 20) and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert not fixed
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert not (fixed and opts)
        for i,item in enumerate(opts):
            assert list(item.values())==[t[f"{f}[{i}]"] for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        if n==68066:
            assert tab["ACTOR5"]==1022327 and tab["ACTOR1"]==1020573
            assert [ev[i][3] for i in (86,90,97,107,110)]==["ACTOR5","GetQuestUI8AL","GetQuestBitFlag8","ACTOR1","GetQuestUI8AL"]
            assert ev[113]==("LT",1,7,260) and ev[115][2]==0 and ev[116][2]==1
            assert [x["qty"] for x in k["steps"][2]["todos"]]==[1]
            extra[n]=dict(guard=1020573,onlyCandidate=1022327,otherScenes=[9,24])
        if n in (68059,68087):
            todo=ops["IsTodoChecked"]
            index=2 if n==68059 else 4
            counters=["AH"] if n==68059 else ["BL","AL","BH"]
            assert [x[3][11:] for x in todo if x[0]=="SELF" and x[3].startswith("GetQuestUI8")][index-1:]==counters
            group=k["steps"][index]
            assert [x["qty"] for x in group["todos"]]==([3] if n==68059 else [1,1,1])
            assert [x["enpcBaseId"] for x in group["targetEnpc"]]==([1020523,1020521,1020240] if n==68059 else [1021701,1021702,1021703])
            extra[n]=dict(counters=counters,stage=index)
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"] if (s["seq"]!=255 or a["enpcBaseId"]==t["TargetEnd"]) and (n,s["seq"],a["enpcBaseId"])!=(68066,2,1020573)]
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            assert level
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,z,8)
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
                    menu=3 if n==68504 else 2
                    assert r[pc+menu+2][0]=="CALL" and all("_A" in r[j][3] for j in range(pc+2,pc+menu+2))
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            if menu:
                scene,pc,_=next(x for x in calls if x[2]=="Menu")
                assert (n,scene,pc) in [(68059,22,36),(68503,8,47),(68504,2,448),(68506,14,160),(68506,22,192),(68682,1,233)]
                if n==68059:
                    assert r[42]==("EQ",0,3,1) and r[70][2]==99 and r[97][3]=="CancelEventScene" and r[99][3]=="QuestReward"
                    menu=1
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
    patch=walking.write_patch(HERE/"southerntalk.patch","SouthernTalkJourney",(HERE/"SouthernTalkJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"southerntalk.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","orders")]==[97,54],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["guard-routing","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
