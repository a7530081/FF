"""Verify eleven three-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="0eb1294"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 67125:[[0,1],[5],[9]],67136:[[0,1],[3],[8]],67149:[[0,1],[4],[8]],
 67167:[[0,1],[4],[7]],67186:[[0,1],[7],[16]],67189:[[0,1],[4],[9],[11,12,13]],
 67190:[[0,1],[4],[7]],67194:[[0,1],[4],[7]],67770:[[0,1],[10],[12],[14],[23]],
 67779:[[0,1,2],[3,4],[7]],67892:[[0,1,2],[3,4],[6]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[n-1]
        assert t["ExpFactor"]==(400 if n<67770 else 20) and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert fixed==([17629] if n==67892 else [])
        if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"])==(17629,1)
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert len(opts)=={67125:3,67149:5,67194:5,67779:5}.get(n,0)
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
        if n in (67189,67770):
            r=ops["IsTodoChecked"]
            assert r[15]==("LE",1,261,5) and f.consts[5]==(1 if n==67189 else 3)
            if n==67189:
                assert r[12][3]=="GetQuestUI8BH" and r[23][3]=="GetQuestUI8AL" and r[26]==r[15]
                assert [tab[ev[i][3]] for i in (44,68)]==[1000691,1000692]
                trade=ops["getNpcTradeItemInfo"]
                assert [tab[trade[i][3]] for i in (14,18,35)]==[1012398,2001798,2001799]
                assert [trade[i][2] for i in (19,36)]==[1,1]
                assert ops["OnScene00011"][37][3]=="NpcTrade" and ops["OnScene00012"][52][3]=="CancelNpcTrade"
                assert [ops["GetEventItems"][i][3] for i in (31,36)]==["GetQuestUI8BH","GetQuestUI8BL"]
                extra[n]=dict(items=[2001798,2001799],counts=[1,1],receiver=1012398)
            else:assert r[12][3]=="GetQuestUI8AH"
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]]
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            if stage==1 and n in (67189,67770):
                tag={1000691:"GEVA",1000692:"ESUMIYAN",1011231:"REDWALD",1011236:"ROTHE",1016568:"CITIZENA02233"}[actor]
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
            if stage==255:assert [x[2] for x in calls]==["QuestReward","QuestCompleted"]
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            assert has or (n,stage) in [(67167,255),(67892,0)]
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Calls=calls))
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
    patch=walking.write_patch(HERE/"ishgardvisits.patch","IshgardVisitsJourney",(HERE/"IshgardVisitsJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"ishgardvisits.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","partial")]==[31,14],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
