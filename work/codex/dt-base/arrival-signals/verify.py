"""Only the player territory-change arm is replayed. No relocation or live registration."""
from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="23b93da"
# These are replay conditions, not proof of original server dispatch timing.
routes={70407:[[0,1],[2],[8,9],[15]],70469:[[0,1],[6],[7,8],[9],[10],[11]]}

def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    plans=[]
    evidence={}
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        first=n==70407
        prev,src,dest,slot,marker,pc,scene,film,report,amount=(70400,1185,1187,6,10284568,59,8,3280,15,1001) if first else (70468,1191,1186,5,10413036,53,7,3356,11,1223)
        assert k["requirements"]["previous"]==[prev]==[v for key,v in t.items() if key.startswith("PreviousQuest[") and v]
        assert k["requirements"]["previousJoin"]=="all" and not k["enabled"]
        assert not any(k["rewards"][a] for a in ("systemRewards","items","optionalItems"))
        assert t["GilReward"]==amount==k["rewards"]["gil"] and t["ExpFactor"]==400
        ev=ops["IsAcceptEvent"]
        assert [ev[pc+i][3] for i in (0,3,6,9,11,14)]==["SEQ_2","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType","TERRITORYTYPE0","GetQuestBitFlag8"]
        assert ev[pc+7]==("EQ",0,2,7) and ev[pc+8]==("JMP",0,pc+24,0) and ev[pc+24]==("LOADBOOL",7,1,0)
        assert ev[pc+12]==("EQ",0,7,8) and ev[pc+16][2]==1 and ev[pc+18]==("EQ",1,8,False)
        assert tab["TERRITORYTYPE0"]==dest
        assert ev[pc+27][3]==("ACTOR1" if first else "ACTOR5")
        alt=tab[ev[pc+27][3]]
        assert alt==k["steps"][1]["targetEnpc"][0]["enpcBaseId"]==k["steps"][2]["targetEnpc"][0]["enpcBaseId"]
        assert k["steps"][1]["targetEnpc"][0]["territoryId"]==src
        assert k["steps"][2]["targetEnpc"][0]["levelRow"] is None and k["steps"][2]["type"]=="unresolved"
        def slots(npc,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==npc and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        assert slots(5020000,2)==[slot] and slots(alt,2)==[slot+1]
        assert t["TodoParams[1].ToDoLocation[0]"]==marker and t["TodoParams[1].ToDoQty"]==1
        metadata=read(HAND/"objective-args/sources.json")[str(n)]
        raw=(short.m.ARCH/metadata["raw"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        todo=ops["IsTodoChecked"]
        assert todo[21]==("EQ",0,2,1) and todo[23][3]=="GetQuestUI8AL" and todo[26][0]=="LE"
        assert short.m.registered(raw)["IsTodoChecked"].consts[todo[26][2]-256]==1
        ranges=[tab[f"POPRANGE{i}"] for i in (0,1)]
        for row,l in u.native("Level",{marker,*ranges}).items():
            assert (l["Type"],l["Object"],l["Territory"])==(51 if row==marker else 40,0,dest)
        assert not any(x[3] in ("POPRANGE0","POPRANGE1") for r in ops.values() for x in r)
        movie=ops[f"OnScene{scene:05d}"]
        assert [movie[i][3] for i in (0,8,10,12)]==["DisableSceneSkip","EnableSceneSkip","BeginCutScene","PlayCutScene"]
        assert tab[movie[13][3]]==film and movie[14]==("CALL",3,3,1)
        order=[(i,x[3]) for i,x in enumerate(movie) if x[0]=="SELF" and x[3] in
            ("DisableSceneSkip","EnableSceneSkip","PlayCutScene","EndCutScene")]
        assert order==[(0,"DisableSceneSkip"),(8,"EnableSceneSkip"),(12,"PlayCutScene")]+(
            [(15,"EndCutScene")] if first else [(15,"DisableSceneSkip"),(22,"EnableSceneSkip"),(24,"EndCutScene")])
        assert all(movie[i+1][0]=="CALL" for i,method in order if method!="PlayCutScene")
        tail=ops[f"OnScene{scene+1:05d}"]
        assert tail[0][3]=="FadeOut" and tail[5][3]=="Skip" and tail[-3]==("LOADBOOL",3,1,0)
        pay=ops[f"OnScene{report:05d}"]
        if first:
            assert tab["LOC_QST_KINGMA111"]==70406
            for f,i,truth,jump in [(0,3,False,15),(1,36,True,50),(1,150,False,337)]:
                r=ops[f"OnScene{f:05d}"]
                assert r[i][3]=="IsQuestCompleted" and r[i+1][3]=="LOC_QST_KINGMA111"
                assert r[i+3][3] is truth and r[i+4]==("JMP",0,jump,0)
            assert ops["OnScene00000"][8][3]=="SystemTalk" and ops["OnScene00000"][15][3]=="QuestOffer"
            assert ops["OnScene00001"][156][3]=="BIND_ACTOR_00193" and tab["BIND_ACTOR_00193"]==10318201
            assert pay[1375][2]=="QuestReward" and pay[1376]==("SELF",8,0,10) and pay[1380]==("TEST",8,0,0)
            assert pay[1381]==("JMP",0,1399,0) and pay[1382][2]=="QuestCompleted" and pay[1383]==("SELF",10,0,12)
        else:
            assert pay[2][3]=="PlayCutScene" and tab[pay[3][3]]==3357
            assert pay[19][3]=="QuestReward" and pay[23]==("TEST",3,0,0) and pay[24]==("JMP",0,40,0) and pay[25][3]=="QuestCompleted"
        steps=[]
        for step,scenes in zip(k["steps"],routes[n],strict=True):
            stage=step["seq"]
            a,=step["targetEnpc"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            if stage==2:
                # The marker never acts as an NPC or a spawn.
                actor,level,z=5020000,0,dest
            else:
                loc=u.native("Level",{level})[level]
                assert (loc["Object"],loc["Territory"],loc["Type"])==(actor,z,8)
            idx=slots(actor,stage)
            assert len(idx)==(0 if stage==0 else 1)
            bound=[];made=[];movies=[];calls=[]
            for sc in scenes:
                r=ops[f"OnScene{sc:05d}"]
                for i,x in enumerate(r[:-1]):
                    if x[0]!="SELF":continue
                    method=x[3]
                    if isinstance(method,int) and r[i-1][:2]==("LOADK",method):
                        method=r[i-1][2]
                    if method in ("QuestReward","QuestCompleted","QuestOffer","QuestAccepted","IsQuestCompleted","PlayCutScene"):
                        calls.append([sc,i,method])
                    if method not in ("BindCharacter","CreateCharacter","PlayCutScene"):continue
                    key=tab[r[i+1][3]]
                    if method=="BindCharacter":
                        loc=u.native("Level",{key})[key]
                        assert loc["Type"]==8
                        match=slots(loc["Object"],stage)
                        assert len(match)<=1
                        bound.append(dict(Npc=loc["Object"],Level=key,Area=loc["Territory"],Slot=match[0] if match else None))
                    elif method=="CreateCharacter":made.append(key)
                    else:movies.append(key)
            if stage==0:
                assert [c[2] for c in calls if c[2]!="IsQuestCompleted"]==["QuestOffer","QuestAccepted"]
                if first:assert bound[-1]["Level"]==10318201
            if stage==255:assert [c[2] for c in calls][-2:]==["QuestReward","QuestCompleted"]
            assert movies==([film] if stage==2 else [3357] if not first and stage==255 else [])
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            steps.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=idx[0] if idx else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=any(x[3]==sym for x in ev),Calls=calls))
        plans.append(dict(Id=n,Level=k["level"],Prior=prev,Gil=amount,Source=src,Marker=marker,Alternative=alt,Steps=steps,Line=line,Sha=digest))
        evidence[n]=dict(acceptPC=pc,zonePC=pc+9,flagPC=pc+14,nonPlayerReturnPC=pc+24,alternativePC=pc+27,
             alternativeSlot=slot+1,popCandidates=ranges,conditionalBind=10318201 if first else None,
             previousChecks=[[0,3],[1,36],[1,150]] if first else [],filmPC=12,film=film,skipPC=[0,8] if first else [0,8,15,22],orderedMovieCalls=order,
             reference=[(v["sequence"],v["interaction"]) for v in ref["steps"]])
    return plans,evidence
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
    patch=walking.write_patch(HERE/"arrivalsignal.patch","ArrivalSignalJourney",(HERE/"ArrivalSignalJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"arrivalsignal.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int prior,int level,bool other").replace("log.Completed.Add(prior);","log.Completed.Add(prior); if(other)log.Completed.Add(70406);")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes","guarded","stale","failedRewards")]==[3,2,3,3,3],result
    assert [result[k] for k in ("matchedStale","wrongOrder","alternateNpc")]==[3,12,3],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                assumed=["departure-from-stage-one-zone","before-AL-zero","movie-then-followup","independent-event-issuer"],
                open=["server-scene-dispatch","alternate-npc-arm","non-player-arm","skip-timing","actual-destination-position","travel-unlocks","race-variants","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
