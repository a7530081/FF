"""Verify two conditional follow-ups against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="81fbe5a"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 70129:[[0,1],[4,6,8,10],[15,16],[24,25],[29]],
 70211:[[0,1],[6],[13,14],[26,27],[40,41],[44,45],[48]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[n-1]
        assert t["ExpFactor"]==20 and k["level"]==90 and not k["enabled"] and not k["rewards"]["systemRewards"]
        assert not k["rewards"]["items"]
        opts=[]
        choices=[a["itemId"] for a in k["rewards"]["optionalItems"]]
        assert choices==([36075,36068,36071,36073,5825] if n==70129 else [44278,44279,44280,44281])
        counts=[3,3,3,3,2] if n==70129 else [1]*4
        for i,item in enumerate(choices):
            assert (t[f"OptionalItemReward[{i}]"],t[f"OptionalItemCountReward[{i}]"],t[f"OptionalItemIsHQReward[{i}]"])==(item,counts[i],False)
        audit=b.module(WORK/"sb-base/68060-intro")
        area=1089 if n==70129 else 1119
        _,buf,_,_,layers=audit.area_layout(area)
        extra[n]=[]
        if n==70129:
            pairs=[(1043796,9329906)]
            rng=u.native("Level",{9329905})[9329905]
            assert (rng["Type"],rng["Object"],rng["Territory"])==(49,5000000,area)
            assert tab["EVENTRANGE0"]==9329905 and ops["IsTodoChecked"][34][3]=="GetQuestUI8AH"
            assert k["steps"][1]["todos"][0]["qty"]==4
        else:
            pairs=list(zip([2013232,2013236,2013237,2013238],[9563586,9563587,9563588,9563590]))
            assert [a["eobjId"] for a in k["steps"][2]["targetEobj"]]==[a for a,_ in pairs]
            r=ops["GetEventItems"]
            assert [tab[r[i][3]] for i in (19,30,35,46)]==[2003445,2003445,2003446,2003446]
            assert [r[i][3] for i in (20,31,36,47)]==["GetQuestUI8BH","GetQuestUI8BH","GetQuestUI8BL","GetQuestUI8BH"]
        for npc,lv in pairs:
            (layer,at),=[(l["name"],o["at"]) for l in layers for o in l.get("objects",[]) if o["id"]==lv]
            point=u.native("Level",{lv})[lv]
            assert (point["Type"],point["Object"],point["Territory"])==(8 if n==70129 else 45,npc,area)
            assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(point["Type"],npc)
            assert math.dist(struct.unpack_from("<3f",buf,at+12),[point[key] for key in "XYZ"])<.002
            extra[n].append([npc,lv,layer,at])
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        for step,scenes in zip(k["steps"],routes[n],strict=True):
            stage=step["seq"]
            team=[]
            if (n,stage)==(70129,1):
                for a in step["targetEnpc"]:
                    npc,lv=a["enpcBaseId"],a["levelRow"]
                    slot,=slots(npc,stage)
                    point=u.native("Level",{lv})[lv]
                    assert (point["Object"],point["Territory"],point["Type"])==(npc,area,8)
                    team.append(dict(Npc=npc,Level=lv,Area=area,Slot=slot))
                assert len(team)==4
            if (n,stage) in [(70129,3),(70211,2)]:
                actor,level=pairs[0];z=area
            elif step["targetEobj"]:
                a,=step["targetEobj"]
                actor,level,z=a["eobjId"],a["levelRow"],a["territoryId"]
            else:
                a=step["targetEnpc"][0]
                actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,z,45 if step["targetEobj"] else 8)
            indices=slots(actor,stage)
            assert len(indices)==(0 if stage==0 else 1)
            missing=[];bound=[];made=[];movies=[];calls=[]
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
                    token=r[i+1][3]
                    if token not in tab:
                        assert n==70211 and token in ("LOC_ACTOR_01","BIND_ACTOR12","BIND_ACTOR13")
                        missing.append(f"{scene}/{i}/{method}/{token}")
                        continue
                    key=tab[token]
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
            assert not menu and not gate
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            assert has
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,HasBranch=has,Gate=gate,Menu=menu,Choices=count,Team=team,Missing=missing,Calls=calls))
        plans.append(dict(Id=n,Level=k["level"],Factor=t["ExpFactor"],Prior=k["requirements"]["previous"][0],Gil=t["GilReward"],Fixed=opts,Options=choices,Counts=counts,Steps=stages,Line=line,Sha=digest))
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
    patch=walking.write_patch(HERE/"lunarobject.patch","LunarObjectJourney",(HERE/"LunarObjectJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==[s["Stage"] for s in p["Steps"]]
        (tree/"lunarobject.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","menus","gates")]==[28,0,0],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","actor-symbols","container-success","counter-timing","item-consumption","search-event","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
