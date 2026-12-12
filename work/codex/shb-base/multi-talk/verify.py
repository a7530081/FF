"""Verify sixteen multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="b523442"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 68826:[[0,1],[2,3],[6],[10],[14]],68828:[[0,1],[2],[4,6],[9]],
 68835:[[0,1],[3],[12],[15]],69151:[[0,1],[7,8],[12],[16]],
 69172:[[0,1],[10],[13,14,15],[18]],69180:[[0,1],[2],[3],[5],[8,9]],
 69209:[[0,1],[2],[3],[8,9]],69217:[[0,1],[12,13],[21],[26]],
 69299:[[0,1],[6],[12,13],[19,20],[27]],
 69300:[[0,1],[7,8],[13],[15],[17],[19],[21],[26]],
 69317:[[0,1],[7,8],[15],[17],[22],[31]],69543:[[0,1],[2,3],[6],[9]],
 69552:[[0,1],[7],[13],[18,19]],69595:[[0,1],[4],[9],[15],[20]],
 69600:[[0,1],[2,3],[12],[17],[20]],69601:[[0,1],[4],[9],[13],[15,16],[21]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[{69209:69190,69543:69318}.get(n,n-1)] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==(400 if n<69209 else 20) and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert len(fixed)<=1
        if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"],t["Unknown0"])==(fixed[0],1,False)
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert not (fixed and opts) or n==69209
        for i,item in enumerate(opts):
            assert list(item.values())==[t[f"{f}[{i}]"] for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        if n==68828:
            r=ops["GetEventItems"]
            assert tab["ITEM0"]==2002543 and all(r[i][3]=="ITEM0" and r[i+1][3]=="GetQuestUI8BH" for i in (14,25,36))
            extra[n]=dict(item=2002543,count="BH",menuWidths=[4,2])
        if n==69151:
            nxt=u.native("Quest",{69152})[69152]
            assert t["TargetEnd"]==nxt["IssuerStart"]==1029755 and nxt["IssuerLocation"]==7935016 and slots(1029755,255)==[13]
            assert nxt["PreviousQuest[0]"]==69151
            extra[n]=dict(candidate=7935016,source=69152,active=False)
        if n==69172:
            assert ops["OnScene00014"][191][3]=="CancelEventScene"
            extra[n]=dict(questionPCs=[451,571,710,827,969],alternateScene=19,solved=False)
        if n==69300:
            r=ops["IsTodoChecked"]
            assert r[23][3]=="GetQuestUI8AL" and r[26]==("LE",1,262,5)
            assert [x["qty"] for x in k["steps"][2]["todos"]]==[5]
            assert [x["enpcBaseId"] for x in k["steps"][2]["targetEnpc"]]==[1027224,1027248,1027226,1027232,1027322]
            extra[n]=dict(counter="AL",target=5)
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]]
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            if n==69151 and stage==255:
                assert level is None and z is None
                level,z=7935016,815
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
                    if n==69600 and scene==1 and i==1750:
                        assert r[i-1]==("LOADK",18,"QuestAccepted",0) and v[3]==18 and r[i+1]==("CALL",16,2,1)
                        method="QuestAccepted"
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
                    width=next(x[2]-3 for x in r[pc:] if x[0]=="CALL")
                    assert width in (2,3,4) and r[pc+width+2][0]=="CALL"
                    if n==69172:
                        assert pc in extra[n]["questionPCs"] and width==3
                    elif n==68828:
                        assert (pc,width) in [(83,4),(539,2)]
                        menu=4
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
    patch=walking.write_patch(HERE/"firstlighttalk.patch","FirstLightTalkJourney",(HERE/"FirstLightTalkJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"firstlighttalk.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","orders")]==[205,120],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["BH","quiz","69151-location","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
