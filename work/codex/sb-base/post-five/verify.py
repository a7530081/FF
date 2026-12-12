"""Verify five conditional follow-ups against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="ac0ee45"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 68498:[[0,1],[2],[3,4]],
 68501:[[0,1],[3,4],[5,6],[12,13]],
 68611:[[0,1],[4,5],[8,9,10],[16,17]],
 68681:[[0,1],[5,6],[7,8],[13,14],[20,21,22]],
 68720:[[0,1],[3],[8]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[68089 if n==68498 else n-1]
        assert t["ExpFactor"]==20 and k["level"]==70 and not k["enabled"]
        assert not k["rewards"]["optionalItems"] and not k["rewards"]["systemRewards"]
        opts=[a["itemId"] for a in k["rewards"]["items"]]
        assert opts==([21317] if n==68501 else [])
        if opts:assert (t["Reward[0]"],t["ItemCountReward[0]"])==(21317,1)
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        for step,scenes in zip(k["steps"],routes[n],strict=True):
            stage=step["seq"]
            arrival=(n,stage)==(68681,1)
            if arrival:
                actor=5020000
                level=step["areaRows"][0]["rows"][0]
                z=tab["TERRITORYTYPE0"]
                assert ev[56][3]=="BASE_ID_TERRITORY_TYPE" and z==744 and level==7603486
            else:
                a,=step["targetEnpc"]
                actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
                assert level
            waiting=(n,stage)==(68498,255)
            if waiting:
                assert tab["EOBJECT0"]==actor==2009050 and ev[8][3]=="EOBJECT0" and tab["ACTOR2"]==1020419
                assert step["targetEobj"][0]["levelRow"]==level==7074867
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==((0,z,51) if arrival else (actor,z,45 if waiting else 8))
            indices=slots(actor,stage)
            assert len(indices)==(0 if stage==0 else 1)
            bound=[];made=[];movies=[];calls=[]
            for scene in scenes:
                r=ops[f"OnScene{scene:05d}"]
                for i,v in enumerate(r[:-1]):
                    if v[0]!="SELF":continue
                    method=v[3]
                    if method in ["QuestReward","QuestCompleted","QuestOffer","QuestAccepted","YesNo","CancelEventScene","Menu"]:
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
            if stage==0:assert [x[2] for x in calls]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            gate=any(c[2]=="YesNo" for c in calls)
            menu=any(c[2]=="Menu" for c in calls)
            if menu:
                scene,pc,cmp=(5,500,505) if n==68611 else (14,284,292)
                r=ops[f"OnScene{scene:05d}"]
                assert r[pc][3]=="Menu" and r[cmp][0]=="EQ" and r[cmp][3]==1
                assert [r[i][3][-3:] for i in (pc+2,pc+3)]==["001","002"]
            if n==68501 and stage==255:assert calls[:2]==[[12,23,"YesNo"],[12,30,"CancelEventScene"]]
            if n==68611 and stage==255:
                r=ops["OnScene00017"]
                assert [r[i][3] for i in (368,374,406,412)]==["QuestReward","QuestCompleted","PlayCutScene","PlayCutScene"]
                assert r[373]==('JMP',0,426,0)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            assert has or (n,stage) in [(68498,0),(68498,1),(68720,0)]
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,HasBranch=has,Arrival=arrival,Gate=gate,Menu=menu,Waiting=waiting,Calls=calls))
        plans.append(dict(Id=n,Prior=k["requirements"]["previous"][0],Gil=t["GilReward"],Fixed=opts,Steps=stages,Line=line,Sha=digest))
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
    patch=walking.write_patch(HERE/"tide.patch","TideJourney",(HERE/"TideJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==[s["Stage"] for s in p["Steps"]]
        (tree/"tide.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","moves","menus","gates")]==[7,2,4,9],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","seq-0","wait-object","alternate-actor","post-completion-films","arrival","gate","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
