"""67532: static location and scene checks; live activation and credit must come from a host."""
from pathlib import Path
import sys,json,math,struct
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="0d4992b"

def collect():
    source=b.module(HAND/"short-main")
    n,t,k,line,ref,o,tab,seqs,digest=next(source.sources([67532]))
    assert not k["enabled"] and k["requirements"]["previous"]==[67531] and k["requirements"]["previousJoin"]=="all"
    assert (k["level"],t["ExpFactor"],t["GilReward"])==(56,400,496)
    assert not any(k["rewards"][f] for f in ("items","optionalItems","systemRewards"))
    assert [(s["seq"],s["type"]) for s in k["steps"]]==[(0,"accept"),(1,"unresolved"),(255,"report")]
    assert k["steps"][1]["todos"][0]["qty"]==1 and k["steps"][1]["areaRows"][0]["rows"]==[5935449]
    assert o["IsTodoChecked"][12][3]==o["GetTodoArgs"][13][3]=="GetQuestUI8AL"
    assert "IsAcceptEvent" not in o
    sys.path.insert(0,str(WORK/"systems/solo-round2"))
    from native import rows
    full=rows("Level",["Object","Territory","Type"])
    assert [i for i,p in full.items() if p["Object"]==1013340]==[5871986]
    audit=b.module(WORK/"sb-base/68060-intro")
    _,buf,_,_,layers=audit.area_layout(418)
    loc=source.u.native("Level",{5581899,5871986,5876299,5935449})
    marker=loc[5935449]
    assert (marker["Type"],marker["Object"],marker["Territory"])==(51,0,418)
    steps=[];places=[]
    for i,(step,lv,slot,scenes) in enumerate(zip(k["steps"],[5581899,5871986,5876299],[None,0,1],[[0,1],[2],[3]],strict=True)):
        npc=tab[f"ACTOR{i}"]
        a,=step["targetEnpc"]
        assert a["enpcBaseId"]==npc and a["levelRow"]==(None if i==1 else lv)
        p=loc[lv]
        assert (p["Object"],p["Territory"],p["Type"])==(npc,418,8)
        if slot!=None:
            assert [t[f"QuestListenerParams[{slot}].{key}"] for key in ("Listener","ActorSpawnSeq")]==[npc,step["seq"]]
        (layer,at),=[(l["name"],v["at"]) for l in layers for v in l.get("objects",[]) if v["id"]==lv]
        assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(8,npc)
        assert math.dist(struct.unpack_from("<3f",buf,at+12),[p[x] for x in "XYZ"])<.002
        if i==1:
            assert layer=="QST_HeaVna402" and math.dist([p[x] for x in "XYZ"],[marker[x] for x in "XYZ"])<marker["Radius"]
        places.append([layer,at,npc,lv])
        steps.append(dict(Stage=step["seq"],Actor=dict(Npc=npc,Level=lv,Area=418,Slot=slot),Scenes=scenes))
    assert o["OnScene00000"][3][3]=="QuestOffer" and o["OnScene00001"][34][3]=="QuestAccepted"
    r=o["OnScene00002"]
    assert r[15]==("SELF",3,0,"Menu") and r[20]==("CALL",3,6,2)
    assert r[21:23]==[("EQ",0,3,1),("JMP",0,65,0)] and r[65:67]==[("EQ",0,3,2),("JMP",0,79,0)]
    assert r[50][3]=="WalkOut" and r[58][3]=="Transparency" and r[64]==("JMP",0,90,0)
    assert r[76][3]==r[88][3]=="CancelEventScene" and r[78]==("JMP",0,90,0)
    assert [(pc,v[0]) for pc,v in enumerate(r) if v[0] in ("EQ","JMP","RETURN")]==[(21,"EQ"),(22,"JMP"),(64,"JMP"),(65,"EQ"),(66,"JMP"),(78,"JMP"),(90,"RETURN")]
    tc=source.u.native("quest/019/HeaVna409_01996",None)
    for pc,row in zip((16,17,18,19,29,35,73,85),range(53,61),strict=True):
        assert r[pc][3]==tc[row]["Column0"]
    assert "緋色瞳孔" in tc[54]["Column1"] and "紅髮" in tc[55]["Column1"] and tc[56]["Column1"]=="不回答"
    last=o["OnScene00003"]
    assert last[44][3]=="QuestReward" and last[48:50]==[("TEST",3,0,0),("JMP",0,52,0)] and last[50][3]=="QuestCompleted"
    return [dict(Id=n,Steps=steps,Line=line,Sha=digest)],{n:dict(places=places,marker=5935449,answers=[54,55,56],cancel=[76,88])}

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
    patch=walking.write_patch(HERE/"inquiry67532.patch","Inquiry67532Journey",(HERE/"Inquiry67532Journey.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"inquiry67532.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[4,1],result

    assert result["cancelled"]==4 and result["inquiries"]==4,result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["active-QST_HeaVna402-placement","scene-dispatch","counter-timing","host-receipt","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
