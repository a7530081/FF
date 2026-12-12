"""Verify mountain pass receipts against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="45a5272"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 68849:[[0,1],[4],[5],[6],[6],[29,30]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[n-1]
        assert t["ExpFactor"]==400 and k["level"]==73 and not k["enabled"]
        assert not any(k["rewards"][x] for x in ("items","optionalItems","systemRewards"))
        opts=[]
        from hashlib import sha256
        m=b.module(WORK/"sb-base/68005-intro")
        raw=(m.ARCH/read(HAND/"objective-args/sources.json")[str(n)]["raw"]).read_bytes()
        assert sha256(raw).hexdigest()==digest
        f=m.registered(raw)
        r=ops["IsEnableEventRange"]
        ranges=[tab[f"EVENTRANGE{i}"] for i in range(9)]
        assert ranges==[7959768,7955774,7955778,7955793,7955811,7955815,7955818,7955819,7955821]
        ls=u.native("Level",set(ranges+[7955843,7955844]))
        assert all((ls[i]["Territory"],ls[i]["Type"],ls[i]["Object"])==(816,49,5000000) for i in ranges)
        assert all((ls[i]["Territory"],ls[i]["Type"],ls[i]["Object"])==(816,51,0) for i in (7955843,7955844))
        assert tab["STATUS0"]==1151 and [r[i][3] for i in (8,11,81,84,87,90,91)]==["EVENTRANGE1","IsMount","EVENTRANGE6","EVENTRANGE7","EVENTRANGE8","IsStatus","STATUS0"]
        assert [r[i][2] for i in (15,95,98)]==[0,0,1]
        for i in (18,39,60):
            assert (r[i+5][2],r[i+11][2])==(2,1) and [r[i+j][2] for j in (15,18)]==[1,0]
        todo=ops["IsTodoChecked"]
        for pc,c in [(45,"GetQuestUI8BH"),(56,"GetQuestUI8AL")]:
            assert todo[pc][3]==c and todo[pc+3]==("LE",1,261,5) and f["IsTodoChecked"].consts[5]==1
        extra[n]=dict(ranges=ranges,status=1151)
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        for step,scenes in zip(k["steps"],routes[n],strict=True):
            stage=step["seq"]
            arrival=False
            a,=step["targetEnpc"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            if stage==4:
                assert tab[ev[284][3]]==actor==1030579 and slots(actor,stage)==[22]
                assert ev[287][3]=="GetQuestUI8AL" and ev[290]==("LT",1,7,260) and f["IsAcceptEvent"].consts[4]==1
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==((0,z,51) if arrival else (actor,z,8))
            indices=slots(actor,stage)
            assert len(indices)==(0 if stage==0 else 1)
            bound=[];made=[];movies=[];calls=[]
            for scene in scenes:
                r=ops[f"OnScene{scene:05d}"]
                for i,v in enumerate(r[:-1]):
                    if v[0]=="GETTABLE" and v[3]=="CancelEventScene":
                        assert r[i+1]==("CALL",v[1],1,1)
                        calls.append([scene,i,v[3]])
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
            count=0
            if menu:
                scene,pc,count=30,804,3
                r=ops[f"OnScene{scene:05d}"]
                assert r[pc][3]=="Menu" and r[pc+count+2][0]=="CALL"
                assert all("_A" in r[j][3] for j in range(pc+2,pc+2+count))
            if gate:assert [x[2] for x in calls]==["YesNo","CancelEventScene","QuestReward","QuestCompleted"]
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            assert has or stage in (1,2)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,HasBranch=has,Arrival=arrival,Gate=gate,Menu=menu,Choices=count,Calls=calls))
        plans.append(dict(Id=n,Level=k["level"],Factor=t["ExpFactor"],Prior=k["requirements"]["previous"][0],Gil=t["GilReward"],Fixed=opts,Steps=stages,Line=line,Sha=digest))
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
    patch=walking.write_patch(HERE/"mountainpass.patch","MountainPassJourney",(HERE/"MountainPassJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==[s["Stage"] for s in p["Steps"]]
        (tree/"mountainpass.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","moves","menus","gates")]==[3,0,3,0],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","seq-0","stage1-2","range-order","status-origin","crossing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
