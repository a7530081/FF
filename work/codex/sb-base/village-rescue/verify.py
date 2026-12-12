"""Verify three rescue receipts against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="42070d9"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 68026:[[0,1],[],[18,19]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[n-1]
        assert t["ExpFactor"]==400 and k["level"]==63 and not k["enabled"]
        assert not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert [a['Id'] for a in opts]==[18226,18238,18244,5668]
        for i,item in enumerate(opts):
            assert list(item.values())==[t[f"{f}[{i}]"] for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        for step,scenes in zip(k["steps"],routes[n],strict=True):
            stage=step["seq"]
            if stage==1:
                audit=b.module(WORK/"sb-base/68060-intro")
                _,buf,_,_,layers=audit.area_layout(613)
                assert step["type"]=="unresolved"
                team=[]
                for j,(a,lvl) in enumerate(zip(step["targetEnpc"],[6836873,6836876,6836883],strict=True)):
                    npc=1019990+j
                    assert a["enpcBaseId"]==npc and slots(npc,1)==[4+j]
                    l=u.native("Level",{lvl})[lvl]
                    assert (l["Type"],l["Object"],l["Territory"])==(8,npc,613)
                    at,=[o["at"] for layer in layers if layer["name"]=="QST_StmBda314" for o in layer.get("objects",[]) if o["id"]==lvl]
                    assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(8,npc)
                    assert math.dist(struct.unpack_from("<3f",buf,at+12),[l[key] for key in "XYZ"])<.002
                    team.append(dict(Npc=npc,Level=lvl,Area=613,Slot=4+j))
                import hashlib
                m=b.module(WORK/"sb-base/68005-intro")
                raw=(m.ARCH/read(HAND/"objective-args/sources.json")[str(n)]["raw"]).read_bytes()
                assert hashlib.sha256(raw).hexdigest()==digest
                f=m.registered(raw)["IsTodoChecked"]
                r=ops["IsTodoChecked"]
                for pc,method,limit in [(12,"GetQuestUI8BH",2),(23,"GetQuestUI8AL",1)]:
                    assert r[pc][3]==method and r[pc+3][0:2]==("LE",1) and r[pc+3][3]==5
                    index=r[pc+3][2]-256
                    assert index>=0 and f.consts[index]==limit
                    assert r[pc+4:pc+7]==[("JMP",0,pc+6,0),("LOADBOOL",5,0,1),("LOADBOOL",5,1,0)]
                continue
            a,=step["targetEnpc"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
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
            if stage==255:assert [x[2] for x in calls]==["QuestReward","QuestCompleted"]
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            assert any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Calls=calls))
        plans.append(dict(Id=n,Level=k["level"],Prior=k["requirements"]["previous"][0],Gil=t["GilReward"],Options=opts,Team=team,Steps=stages,Line=line,Sha=digest))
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
    patch=walking.write_patch(HERE/"villagerescue.patch","VillageRescueJourney",(HERE/"VillageRescueJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==[0,1,255]
        (tree/"villagerescue.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","rescues")]==[24,24]
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","per-actor-scene","counter-credit","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
