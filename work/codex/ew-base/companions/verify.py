"""Verify two conditional follow-ups against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="0eedd1e"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 69914:[[0,1],[3],[6],[7],[9],[14],[20,21],[29]],
 69946:[[0,1],[9],[10],[12,14,16],[22],[28,30],[33,34]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[n-1]
        assert t["ExpFactor"]==400 and k["level"]==(81 if n==69914 else 85) and not k["enabled"]
        assert not any(k["rewards"][key] for key in ("items","optionalItems","systemRewards"))
        opts=[];choices=[]
        friend,home,join=(1040255,8933558,2) if n==69914 else (1038997,8951515,1)
        if n==69946:
            import hashlib
            m=b.module(WORK/"sb-base/68005-intro")
            raw=(m.ARCH/read(HAND/"objective-args/sources.json")[str(n)]["raw"]).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==digest
            f=m.registered(raw)["IsTodoChecked"]
            for pc,qty in [(37,3),(59,2)]:
                r=ops["IsTodoChecked"]
                assert r[pc-3][3]=="GetQuestUI8AL" and r[pc][0]=="LE" and f.consts[r[pc][2]-256]==qty
            audit=b.module(WORK/"sb-base/68060-intro")
            _,buf,_,_,layers=audit.area_layout(963)
            extra[n]=[]
            for npc,lv in [(1037314,8861109),(1037315,8861120),(1037316,8861121),(1037317,8861123),(1039001,8951557)]:
                (layer,at),=[(l["name"],o["at"]) for l in layers for o in l.get("objects",[]) if o["id"]==lv]
                assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(8,npc)
                point=u.native("Level",{lv})[lv]
                assert (point["Type"],point["Object"],point["Territory"])==(8,npc,963)
                assert math.dist(struct.unpack_from("<3f",buf,at+12),[point[key] for key in "XYZ"])<.002
                extra[n].append([npc,lv,layer,at])
            loc=u.native("Level",{8951545,8951555})
            assert tab["EVENTRANGE1"]==8951545 and (loc[8951545]["Type"],loc[8951545]["EventId"],loc[8951545]["Territory"])==(49,n,963)
            assert loc[8951555]["Type"]==51
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        for step,scenes in zip(k["steps"],routes[n],strict=True):
            stage=step["seq"]
            a=step["targetEnpc"][0]
            team=[]
            escort=None
            if stage>=join and (n==69946 or stage!=255):
                slot,=slots(friend,stage)
                escort=dict(Npc=friend,Level=home,Area=963,Slot=slot)
            if n==69946 and stage in (3,5):
                for npc,lv,_,_ in (extra[n][:3] if stage==3 else extra[n][3:]):
                    slot,=slots(npc,stage)
                    team.append(dict(Npc=npc,Level=lv,Area=963,Slot=slot))
                assert len(team)==step["todos"][0]["qty"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,z,8)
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
            if escort and stage!=join and not (n==69946 and stage==4):
                assert any(v[3]=="IsQuestEffect" for i in scenes for v in ops[f"OnScene{i:05d}"])
                assert any(v[3]=="CancelEventScene" for i in scenes for v in ops[f"OnScene{i:05d}"])
                assert escort in bound
            if stage==0:assert [x[2] for x in calls]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            gate=any(c[2]=="YesNo" for c in calls)
            menu=any(c[2]=="Menu" for c in calls)
            count=0
            if menu:
                scene,pc,count=34,362,2
                r=ops[f"OnScene{scene:05d}"]
                assert r[pc][3]=="Menu" and r[pc+count+2][0]=="CALL"
                assert all("_A" in r[j][3] for j in range(pc+2,pc+2+count))
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            assert has or stage==join
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,HasBranch=has,Gate=gate,Menu=menu,Choices=count,Friend=escort,Team=team,Calls=calls))
        plans.append(dict(Id=n,Level=k["level"],Factor=t["ExpFactor"],Prior=k["requirements"]["previous"][0],Gil=t["GilReward"],Fixed=opts,Options=choices,Steps=stages,Line=line,Sha=digest))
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
    patch=walking.write_patch(HERE/"travelparty.patch","TravelPartyJourney",(HERE/"TravelPartyJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==[s["Stage"] for s in p["Steps"]]
        (tree/"travelparty.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","menus","gates")]==[25,24,0],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","effect-id","follow","per-contact-scene","partial-credit","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
