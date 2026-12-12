"""67201 standalone proposal. No host destination inferred from POPRANGE0."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="dda6e22"

def collect():
    old=b.module(HERE.parent/"object-routes")
    old.routes={67201:old.routes[67201]}
    plans,extra=old.collect()
    p,=plans
    assert p["Prior"]==[67200] and p["Gil"]==545 and [x["Id"] for x in p["Options"]]==[5682,5717,5722]
    assert [(x["Actor"]["Npc"],x["Actor"]["Slot"],x["Scenes"]) for x in p["Steps"][2:]]==[
        (1012797,12,[15]),(2006363,19,[22]),(1012802,27,[30])]
    short=b.module(HAND/"short-main")
    n,t,k,line,ref,ops,tab,seqs,digest=next(short.sources([67201]))
    u=short.u
    assert digest==p["Sha"]
    assert [tab[key] for key in ("ACTOR7","EOBJECT0","POPRANGE0","CUT_SCENE_N_02")]==[1012797,2006363,5890159,1037]
    assert not any(x[3]=="POPRANGE0" for r in ops.values()for x in r)
    assert [ops["IsAcceptEvent"][i][3]for i in (119,122,126,179,182,186,203)]==[
        "SEQ_2","ACTOR7","GetQuestUI8AL","SEQ_3","EOBJECT0","GetQuestUI8AL","ACTOR7"]
    assert [ops["OnScene00022"][i][3]for i in (2,3,7,10,12)]==["PlayCutScene","CUT_SCENE_N_02","FadeOut","WaitForFade","Skip"]
    assert (t["QuestListenerParams[20].Listener"],t["QuestListenerParams[20].ActorSpawnSeq"])==(1012797,3)
    assert u.native("ENpcBase",{1012797})[1012797]["Column2"]==n
    assert u.native("EObj",{2006363})[2006363]["Column9"]==n
    audit=b.module(WORK/"sb-base/68060-intro")
    _,buf,_,_,layers=audit.area_layout(402)
    rows=u.native("Level",{5867511,5933502,5867513,5890159,5934975})
    evidence=[]
    for lv,typ,target in [(5867511,8,1012797),(5933502,45,2006363),(5867513,8,1012802),(5890159,40,0)]:
        point=rows[lv]
        assert (point["Type"],point["Object"],point["Map"],point["Territory"])==(typ,target,216,402)
        (layer,at),=[(l["name"],o["at"])for l in layers for o in l.get("objects",[])if o["id"]==lv]
        assert layer==("QST_WARP_01" if typ==40 else "QST_HeaVna703")
        assert audit.local.u32(buf,at)==typ
        if target:assert audit.local.u32(buf,at+48)==target
        xyz=[point[i] for i in "XYZ"]
        assert math.dist(xyz,struct.unpack_from("<3f",buf,at+12))<.002
        evidence.append(dict(level=lv,actor=target,layer=layer,offset=at,xyz=xyz,type=typ))
    marker=rows[5934975]
    assert t["TodoParams[1].ToDoLocation[0]"]==5934975 and marker["Type"]==51 and marker["Object"]==0
    assert math.dist([marker[x]for x in "XZ"],[rows[5867511][x]for x in "XZ"])<marker["Radius"]
    extra[n].update(layout=evidence,marker=5934975,candidateOnly=5890159,actualDestination=None)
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
    patch=walking.write_patch(HERE/"travel67201.patch","Travel67201Journey",(HERE/"Travel67201Journey.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"travel67201.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[9,1] and result["travel"]==9 and result["alternate"]==6,result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["active-npc","host-travel","actual-destination","scene-22-dispatch","arrival","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
