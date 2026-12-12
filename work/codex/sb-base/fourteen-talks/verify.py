"""Verify fourteen three-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="8f68ace"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 67986:[[0,1],[4],[7]],67988:[[0,1],[3],[5,6]],67992:[[0,1],[3],[4]],
 68171:[[0,1],[2],[3],[4],[5],[7,8]],68003:[[0,1],[11],[19]],68020:[[0,1],[4,5],[7]],
 68067:[[0,1],[6],[8]],68071:[[0,1],[10,11],[16]],68075:[[0,1],[9],[13]],
 68077:[[0,1],[12],[22]],68564:[[0,1],[4],[9]],68606:[[0,1],[2,3,4],[9,10,11]],
 68715:[[0,1],[2,3],[6]],68717:[[0,1],[14,15],[30,31]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[{68171:67997,68606:68565,68715:68685}.get(n,n-1)]
        assert t["ExpFactor"]==(400 if n<68564 else 20) and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert fixed==([5718] if n==68003 else [])
        if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"])==(5718,3)
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert len(opts)=={67986:4,67988:4,67992:5,68020:3,68067:4,68071:5,68075:3,68077:5,68606:4}.get(n,0)
        for i,item in enumerate(opts):
            assert list(item.values())==[t[f"{f}[{i}]"] for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        import hashlib
        m=b.module(WORK/"sb-base/68005-intro")
        raw=(m.ARCH/read(HAND/"objective-args/sources.json")[str(n)]["raw"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        f=m.registered(raw)["IsTodoChecked"]
        if n==68171:
            r=ops["IsTodoChecked"]
            assert r[12][3]=="GetQuestUI8AL" and r[15]==("LE",1,261,5) and f.consts[5]==4
            trade=ops["getNpcTradeItemInfo"]
            assert [tab[trade[i][3]] for i in (14,18)]==[1019470,2002076] and trade[19][2]==1
            assert ops["OnScene00007"][37][3]=="NpcTrade" and ops["OnScene00008"][39][3]=="CancelNpcTrade"
            assert ops["GetEventItems"][32][3]=="GetQuestUI8BH"
            extra[n]=dict(items=[2002076],counts=[1],receiver=1019470)
        if n==68020:
            assert t["TargetEnd"]==1019970 and slots(1021614,255)==[6]
            extra[n]=dict(alternate=k["steps"][-1]["targetEnpc"][1])
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"] if s["seq"]!=255 or a["enpcBaseId"]==t["TargetEnd"]]
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            if stage==1 and n==68171:
                tag={1019473:"HROTMAR",1019490:"HUGHOC",1019476:"AHELISSA",1019486:"ORELLA"}[actor]
                assert any(f"_{tag}_" in str(v[3]) for v in ops[f"OnScene{scenes[0]:05d}"])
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
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            menu=0
            for scene,pc,method in calls:
                if method=="Menu":
                    r=ops[f"OnScene{scene:05d}"]
                    menu=3 if n==68564 else 2
                    assert r[pc+menu+2][0]=="CALL" and all("_A" in r[j][3] for j in range(pc+2,pc+menu+2))
            gate=any(x[2]=="YesNo" for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            assert has or (n,stage) in [(67992,1),(68171,0),(68171,255),(68071,255),(68606,0),(68715,0)]
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls))
        plans.append(dict(Id=n,Level=k["level"],Factor=t["ExpFactor"],Fixed=fixed,Prior=k["requirements"]["previous"][0],Gil=t["GilReward"],Options=opts,Steps=stages,Line=line,Sha=digest))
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
    patch=walking.write_patch(HERE/"easternvisits.patch","EasternVisitsJourney",(HERE/"EasternVisitsJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"easternvisits.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","partial")]==[79,72],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
