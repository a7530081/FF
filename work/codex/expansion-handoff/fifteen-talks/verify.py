"""Verify fifteen three-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="ff057f1"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 69174:[[0,1],[3],[7]],69213:[[0,1],[3,4],[7]],69297:[[0,1],[2,3],[6]],
 69546:[[0,1],[4],[8,9]],69549:[[0,1],[4],[6,7]],69550:[[0,1],[3,4,5],[10,11]],
 69594:[[0,1,2],[3,4],[11]],70136:[[0,1],[6,7],[8,9]],70206:[[0,1],[2],[3]],
 70214:[[0,1],[2,3],[5,6]],70287:[[0,1],[3,4,5],[6]],70480:[[0,1],[2,3],[4]],
 70483:[[0,1,2],[5],[8]],70781:[[0,1],[7,8],[15]],70839:[[0,1],[4],[10]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[{69297:69218,69594:69552,70206:70136}.get(n,n-1)]
        assert t["ExpFactor"]==(400 if n in (69174,70480,70483) else 0 if n>=70781 else 20) and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert not fixed
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert len(opts)=={69213:4,69546:4,69550:3,70136:5,70839:5}.get(n,0)
        for i,item in enumerate(opts):
            assert list(item.values())==[t[f"{f}[{i}]"] for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        if n==69174:
            qb=u.native("QuestBattle",{192})[192]
            assert (qb["Quest"],qb["LevelSync"],qb["TimeLimit"])==(n,78,30)
            r=ops["OnScene00003"]
            assert r[20][3]=="YesNoQuestBattle" and tab[r[21][3]]==192 and r[33][3]=="CancelEventScene"
            extra[n]=dict(battle=192,levelSync=78,timeLimit=30)
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"] if s["seq"]!=255 or a["enpcBaseId"]==t["TargetEnd"]]
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            if not level:
                assert (n,stage,actor)==(69213,255,1031739)
                level,z=8132235,820
                audit=b.module(WORK/"sb-base/68060-intro")
                _,buf,_,_,layers=audit.area_layout(z)
                at,=[o["at"] for layer in layers if layer["name"]=="QST_LucKmg105_002" for o in layer.get("objects",[]) if o["id"]==level]
                assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(8,actor)
                pt=u.native("Level",{level,8132231})
                assert pt[8132231]["Type"]==51 and pt[8132231]["Object"]==0
                assert math.dist(struct.unpack_from("<3f",buf,at+12),[pt[level][key] for key in "XYZ"])<.002
                extra[n]=dict(marker=8132231,instance=level,offset=at)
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
                    menu=2
                    assert r[pc+menu+2][0]=="CALL" and all("_A" in r[j][3] for j in range(pc+2,pc+menu+2))
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            assert has or (n,stage) in [(69213,255),(69297,0),(69594,0),(70136,1),(70136,255),(70206,0),(70206,1),(70214,0),(70214,255),(70287,0),(70287,1),(70480,0),(70480,1)]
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
    patch=walking.write_patch(HERE/"latertalk.patch","LaterTalkJourney",(HERE/"LaterTalkJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"latertalk.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","battles")]==[37,2],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
