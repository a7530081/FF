"""69178 and 69182. Arrival, activation and actual scene dispatch are host responsibilities."""
from pathlib import Path
import sys,json,math,struct
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="23b93da"
routes={69178:[[0,1],[3],[6],[12]],69182:[[0,1],[2,3],[4],[5,6],[8]]}

def collect():
    source=b.module(HAND/"short-main")
    audit=b.module(WORK/"sb-base/68060-intro")
    sys.path.insert(0,str(WORK/"systems/solo-round2"))
    from native import rows
    full=rows("Level",["Object","Territory","Type"])
    assert [i for i,p in full.items() if p["Object"]==1030293]==[7935270]
    places={};plans=[]
    for n,t,k,line,ref,o,tab,seqs,digest in source.sources(list(routes)):
        search=n==69178
        assert not k["enabled"] and k["requirements"]["previous"]==[n-1] and k["requirements"]["previousJoin"]=="all"
        assert (k["level"],t["ExpFactor"],t["GilReward"])==((78,400,843) if search else (79,400,1197))
        assert not any(k["rewards"][f] for f in ("items","optionalItems","systemRewards"))
        assert [s["type"] for s in k["steps"]]==(["accept","talk","unresolved","report"] if search else ["accept","unresolved","talk","talk","report"])
        assert [s["seq"] for s in k["steps"]]==([0,1,2,255] if search else [0,1,2,3,255])
        tc=source.u.native("quest/036/"+k["nativeId"],None)
        ev=o["IsAcceptEvent"]
        if search:
            assert [ev[i][3] for i in (65,68,72,79,107)]==["SEQ_2","ACTOR2","GetQuestUI8AL","GetQuestBitFlag8","EOBJECT0"]
            assert [tab[x] for x in ("ACTOR2","EVENTACTION0","EOBJECT0","EVENTACTION1","POPRANGE0")]==[1030293,35,2010714,41,7949562]
            actions=source.u.native("EventAction",{35,41})
            assert [actions[i]["Column0"] for i in (35,41)]==["救助","實行"]
            assert k["steps"][2]["areaRows"][0]["rows"]==[7943586] and full[7943586]==dict(Object=0,Type=51,Territory=814)
            assert t["QuestListenerParams[7].Listener"]==2010714 and t["QuestListenerParams[7].ActorSpawnSeq"]==2
            assert o["OnScene00011"][1][3]==tc[58]["Column0"] and "不在這附近" in tc[58]["Column1"]
            assert o["OnScene00013"][2][3]=="PlayCutScene" and tab[o["OnScene00013"][3][3]]==2048
        else:
            assert tab["POPRANGE0"]==7936302 and ev[5][3]=="SEQ_3"
            r=o["OnScene00002"]
            assert r[20][3]=="YesNo" and r[21][3]==tc[50]["Column0"] and "觀星室" in tc[50]["Column1"]
            assert r[23:26]==[("EQ",1,3,True),("JMP",0,27,0),("SELF",4,0,"CancelEventScene")]
            r=o["OnScene00003"]
            assert [tab[r[i][3]] for i in (3,10)]==[66031,66737] and r[2][3]==r[9][3]=="IsQuestCompleted"
            assert r[5:9]==[("TEST",5,0,0),("JMP",0,9,0),("LOADK",3,1,0),("JMP",0,16,0)]
            assert r[12:15]==[("TEST",5,0,0),("JMP",0,16,0),("LOADK",4,1,0)]
            assert r[23:25]==[("MOVE",9,3,0),("MOVE",10,4,0)]
            assert o["OnScene00004"][17][3]=="Menu" and o["OnScene00004"][21]==("CALL",3,5,2)
        assert o["OnScene00000"][0 if search else 3][3]=="QuestOffer" and o["OnScene00001"][46 if search else 43][3]=="QuestAccepted"
        report=o["OnScene00012" if search else "OnScene00008"]
        pc=17 if search else 39
        assert report[pc][3]=="QuestReward" and report[pc+4][0]=="TEST" and report[pc+5][2]==(28 if search else 47) and report[pc+6][3]=="QuestCompleted"
        area=814 if search else 819
        _,buf,_,_,layers=audit.area_layout(area)
        local={}
        for lv in ([7935270,8043471,7949562,7935271] if search else [8049587,7936302]):
            (layer,at),=[(l["name"],v["at"]) for l in layers for v in l.get("objects",[]) if v["id"]==lv]
            point=source.u.native("Level",{lv})[lv]
            assert point["Territory"]==area and layer=="QST_"+k["nativeId"].split("_")[0]
            assert audit.local.u32(buf,at)==point["Type"]
            if point["Type"]!=40:assert audit.local.u32(buf,at+48)==point["Object"]
            assert math.dist(struct.unpack_from("<3f",buf,at+12),[point[x] for x in "XYZ"])<.002
            local[lv]=[layer,at,point["Type"],point["Object"]]
        assert local[tab["POPRANGE0"]][2:]==[40,0]
        if search:assert local[8043471][2:]==[45,2010714]
        steps=[]
        for step,scenes in zip(k["steps"],routes[n],strict=True):
            stage=step["seq"]
            a,=step["targetEnpc"]
            npc=a["enpcBaseId"]
            lv=7935270 if search and stage==2 else a["levelRow"]
            zone=813 if not search and stage==0 else area
            assert full[lv]==dict(Object=npc,Territory=zone,Type=8)
            slots=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==npc and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
            assert len(slots)==(0 if stage==0 else 1)
            movies=[]
            for scene in scenes:
                r=o[f"OnScene{scene:05d}"]
                movies.extend(tab[r[pc+1][3]] for pc,v in enumerate(r) if v[3]=="PlayCutScene")
            steps.append(dict(Stage=stage,Actor=dict(Npc=npc,Level=lv,Area=zone,Slot=slots[0] if slots else None),Scenes=scenes,Movies=movies))
        assert [s["Actor"]["Slot"] for s in steps]==([None,1,3,8] if search else [None,0,1,2,4])
        assert [s["Movies"] for s in steps]==([[],[],[2047],[]] if search else [[],[2056],[],[2057],[]])
        plans.append(dict(Id=n,Prior=n-1,Level=k["level"],Gil=t["GilReward"],Steps=steps,Line=line,Sha=digest))
        places[n]=local
    return plans,places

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
    patch=walking.write_patch(HERE/"crystarrival.patch","CrystariumArrivalJourney",(HERE/"CrystariumArrivalJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"crystarrival.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int prior,int level,int flags").replace("log.Completed.Add(prior);","log.Completed.Add(prior); if((flags&1)!=0)log.Completed.Add(66031);if((flags&2)!=0)log.Completed.Add(66737);")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[9,2],result

    assert result["arrivals"]==9 and result["declined"]==8 and result["filmBranches"]==4,result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["actual-arrival","scene-dispatch","event-action-selection","2010714-role","post-reward-film","host-activation","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
