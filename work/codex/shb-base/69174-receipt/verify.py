"""Verify QB192 both acceptance choices against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="ba05409"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={69174:[[0,1],[3],[7]]}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[69173] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==400 and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        for i,x in enumerate(fixed):assert (t[f"Reward[{i}]"],t[f"ItemCountReward[{i}]"])==(x,1)
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert not (fixed and opts)
        for i,item in enumerate(opts):
            assert list(item.values())==[t[f"{f}[{i}]"] for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        if n==69174:
            battle,scene,pc,sync=192,3,20,78
            qb=u.native("QuestBattle",{battle})[battle]
            assert (qb["Quest"],qb["LevelSync"],qb["TimeLimit"])==(n,sync,30)
            r=ops[f"OnScene{scene:05d}"]
            assert r[pc][3]=="YesNoQuestBattle" and tab[r[pc+1][3]]==battle
            seq,area,target=1,864,814
            assert [x["questBattleId"] for x in k["questBattles"]]==[battle]
            assert qb["QuestBattleScene"]==1 and (tab["QUESTBATTLE0"],tab["TERRITORYTYPE0"])==(battle,area)
            director=ops["IsAcceptDirectorResult"]
            assert director[6][3]==f"SEQ_{seq}" and director[10][3]=="DIRECTOR_RESULT_ID_QUEST_BATTLE_1"
            assert director[13:17]==[("LOADBOOL",9,1,0),("RETURN",9,2,0),("LOADBOOL",8,0,0),("RETURN",8,2,0)]
            assert k["steps"][seq]["type"]=="talk" and k["steps"][seq+1]["targetEnpc"][0]["territoryId"]==target
            assert not opts and not fixed and t["GilReward"]==1944
            assert r[24]==("JMP",0,33,0) and r[33][3]=="CancelEventScene"
            assert [ev[j][3] for j in (35,38,42,59,77)]==["SEQ_1","ACTOR2","GetQuestUI8AL","EOBJECT0","SEQ_FINISH"]
            assert tab["EOBJECT0"]==2010096 and slots(2010096,1)==[2]
            assert ops["OnScene00007"][25][3]=="QuestReward" and ops["OnScene00007"][31][3]=="QuestCompleted"
            extra[n]=dict(battle=battle,levelSync=sync,timeLimit=30,stage=seq,area=area,nextArea=target,director=director[10][3])
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"] if s["seq"]!=255 or a["enpcBaseId"]==t["TargetEnd"]]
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
            if stage==0:
                assert [x[:2]for x in calls if x[2]=="Menu"]==[[1,674]]
                dialogue=ops["OnScene00001"]
                assert dialogue[678]==("CALL",6,5,2) and all(dialogue[675+j][3].endswith(f"A1_000_{j:03}") for j in (1,2))
                menu=2
            else:assert not any(x[2]=="Menu" for x in calls)
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls))
        assert [(s["Stage"],s["Gate"],s["Actor"]["Npc"],s["Actor"]["Level"],s["Actor"]["Slot"])for s in stages]==[
            (0,False,1027296,7790419,None),(1,True,1030239,7943557,1),(255,False,1030233,7935126,5)]
        assert all(s["Actor"]["Area"]==814 for s in stages)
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
    patch=walking.write_patch(HERE/"crystal69174talk.patch","Crystal69174TalkJourney",(HERE/"Crystal69174TalkJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"crystal69174talk.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","battles")]==[2,2],result
    assert result["receiptRejects"]==70 and result["returns"]==2,result
    record=dict(base=BASE,replaces="expansion-handoff/fifteen-talks/69174",live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["EOBJECT0-dispatch","battle-instance-host","arrival-host","return-landing","receipt-retention","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
