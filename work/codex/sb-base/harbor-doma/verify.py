"""Verify two conditional follow-ups against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="b927b73"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 68006:[[0,1,2],[9],[15]],
 68061:[[0,1],[8],[17],[20],[32],[45]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[n-1]
        assert t["ExpFactor"]==400 and k["level"]==(61 if n==68006 else 67) and not k["enabled"]
        assert not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert [a['Id'] for a in opts]==([] if n==68006 else [18520,18526,18532,18544,5633])
        for i,item in enumerate(opts):
            assert list(item.values())==[t[f"{f}[{i}]"] for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        for step,scenes in zip(k["steps"],routes[n],strict=True):
            stage=step["seq"]
            arrival=(n,stage)==(68061,2)
            if arrival:
                actor=5020000
                level=step["areaRows"][0]["rows"][0]
                z=tab["TERRITORYTYPE0"]
                assert [ev[i][3] for i in (137,140)]==["SEQ_2","BASE_ID_TERRITORY_TYPE"] and level==6992862 and z==682 and slots(actor,stage)==[15]
            else:
                a,=step["targetEnpc"]
                actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
                assert level
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==((0,z,51) if arrival else (actor,z,8))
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
            if n==68061 and stage==0:
                r=ops["OnScene00001"]
                assert r[-4:]==[('LOADK',13,'QuestAccepted',0),('SELF',11,0,13),('CALL',11,2,1),('RETURN',0,1,0)]
                calls.append([1,len(r)-3,"QuestAccepted"])
            if stage==0:assert [x[2] for x in calls]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls]==["QuestReward","QuestCompleted"]
            menu=n==68061 and stage in (1,4)
            if menu:
                scene,pc,cancel=(8,35,85) if stage==1 else (32,27,69)
                r=ops[f"OnScene{scene:05d}"]
                assert calls==[[scene,pc,'Menu'],[scene,cancel,'CancelEventScene']]
                assert r[pc+5]==('EQ',0,3,1) and r[pc+6]==('JMP',0,cancel-17,0)
                assert r[cancel-18]==('JMP',0,cancel+2,0)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            assert any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Arrival=arrival,Menu=menu,Calls=calls))
        plans.append(dict(Id=n,Level=k["level"],Prior=k["requirements"]["previous"][0],Gil=t["GilReward"],Options=opts,Steps=stages,Line=line,Sha=digest))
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
    patch=walking.write_patch(HERE/"harbordoma.patch","HarborDomaJourney",(HERE/"HarborDomaJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==[s["Stage"] for s in p["Steps"]]
        (tree/"harbordoma.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","moves","menus")]==[6,5,10]
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","arrival","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
