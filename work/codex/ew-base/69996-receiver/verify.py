"""69996 conditional route. 14 and 26 are isolated side-event observations, not mandatory transitions."""
from pathlib import Path
import sys,json,math,struct
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="a62465d3"

def collect():
    source=b.module(HAND/"short-main")
    n,t,k,line,ref,o,tab,seqs,digest=next(source.sources([69996]))
    previous,=[p for p in b.read(HERE.parent/"object-branches/verified.json")["plans"] if p["Id"]==n]
    assert previous["Sha"]==digest and not k["enabled"] and k["requirements"]["previous"]==[69995] and k["requirements"]["previousJoin"]=="all"
    assert (k["level"],t["ExpFactor"],t["GilReward"])==(90,20,1260)
    assert not any(k["rewards"][f] for f in ("items","optionalItems","systemRewards"))
    assert [(s["seq"],s["type"]) for s in k["steps"]]==[(0,"accept"),(1,"talk"),(2,"interact-eobj"),(3,"talk"),(4,"interact-eobj"),(5,"talk"),(255,"report")]
    assert previous["Steps"][4]["Scenes"]==[18]
    ev=o["IsAcceptEvent"]
    assert [ev[i][3] for i in (119,143,155,158,233,236,242)]==["SEQ_3","ACTOR3","SEQ_4","EOBJECT1","SEQ_FINISH","ACTOR10","EOBJECT2"]
    assert ev[239]==ev[245]==("LOADBOOL",7,1,0)
    assert (tab["ACTOR10"],t["TargetEnd"],tab["EOBJECT2"],tab["POPRANGE0"])==(1041157,1041157,2012796,9064400)
    r=o["OnScene00009"]
    assert r[:3]==[("LOADK",i,0,0) for i in (3,4,5)]
    for i,(pc,prior) in enumerate([(3,30071),(9,68567),(15,68464)]):
        assert r[pc][3]==("IsQuestCompleted" if i else "IsInstanceContentCompleted") and tab[r[pc+1][3]]==prior
        assert r[pc+3:pc+6]==[("EQ",0,6,True),("JMP",0,pc+6,0),("LOADK",3+i,1,0)]
    assert r[23][3]=="PlayCutScene" and tab[r[24][3]]==2718 and r[26:29]==[("MOVE",10+i,3+i,0) for i in range(3)]
    r=o["OnScene00014"]
    assert r[6][3]=="IsQuestCompleted" and tab[r[7][3]]==68692 and r[9:11]==[("EQ",0,3,True),("JMP",0,39,0)]
    assert r[38]==("JMP",0,54,0) and [int(r[i][3][-3:]) for i in (17,23,35,45,51)]==[65,66,67,70,71]
    r=o["OnScene00017"]
    assert r[6][3]=="Snipe" and tab[r[7][3]]==52 and r[10][3]=="SNIPE_RESULT_SUCCESS"
    assert r[11:15]==[("EQ",1,3,4),("JMP",0,15,0),("SELF",4,0,"CancelEventScene"),("CALL",4,2,1)]
    r=o["OnScene00026"]
    text=source.u.native("quest/044/AktKmg111_04460",None)[88]
    assert r[0][3]=="YesNo" and text["Column0"]==r[1][3] and "傳送門" in text["Column1"]
    assert r[3:6]==[("EQ",0,3,False),("JMP",0,7,0),("SELF",4,0,"CancelEventScene")]
    assert r[15][3]=="PlaySE" and tab[r[16][3]]==329 and r[18]==("RETURN",3,2,0)
    assert not any(row[3] in ("QuestReward","QuestCompleted") for f,rows in o.items() if f.startswith("OnScene") for row in rows)
    assert k["steps"][-1]["areaRows"][0]["rows"]==[8979212,9064391]
    r=o["OnScene00025"]
    assert r[1230][3]=="Menu" and r[1235]==("CALL",13,6,2)
    assert (r[1617][2],r[1618][3],r[1624][2],r[1625][3])==("QuestReward",16,"QuestCompleted",18)
    assert r[1622:1624]==[("TEST",14,0,0),("JMP",0,1630,0)]
    audit=b.module(WORK/"sb-base/68060-intro")
    _,buf,_,_,layers=audit.area_layout(960)
    ids={8961162,8961172,8961175,9064391}
    levels=source.u.native("Level",ids|{9064400,8979212})
    offsets={}
    for lv in sorted(ids):
        at,=[v["at"] for l in layers if l["name"]=="QST_AktKmg111" for v in l.get("objects",[]) if v["id"]==lv]
        p=levels[lv]
        assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(p["Type"],p["Object"])
        assert math.dist(struct.unpack_from("<3f",buf,at+12),[p[x] for x in "XYZ"])<.002
        offsets[lv]=at
    assert [levels[x]["Type"] for x in (9064400,8979212)]==[40,51]
    def actor(npc,lv,stage):
        pt=source.u.native("Level",{lv})[lv]
        assert (pt["Object"],pt["Territory"],pt["Type"])==(npc,960,45 if npc>=2000000 else 8)
        slots=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==npc and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        assert len(slots)<=1
        return dict(Npc=npc,Level=lv,Area=960,Slot=slots[0] if slots else None)
    assert actor(1040343,8961162,3)["Slot"]==10 and actor(2012796,9064391,255)["Slot"]==20
    steps=[]
    for step,old,scenes in zip(k["steps"],previous["Steps"],[[0,1],[4],[8,9],[13],[17,18],[22],[25]],strict=True):
        stage=step["seq"]
        a=old["Actor"]
        assert actor(a["Npc"],a["Level"],stage)==a
        assert a["Npc"]==(step["targetEnpc"]+step["targetEobj"])[0].get("enpcBaseId",a["Npc"]) and a["Npc"] in [x.get("enpcBaseId",x.get("eobjId")) for x in step["targetEnpc"]+step["targetEobj"]]
        bound=[];made=[];movies=[]
        for scene in scenes:
            r=o[f"OnScene{scene:05d}"]
            for pc,ins in enumerate(r):
                if ins[0]!="SELF" or ins[3] not in ("BindCharacter","CreateCharacter","PlayCutScene"):continue
                key=tab[r[pc+1][3]]
                if ins[3]=="BindCharacter":bound.append(actor(source.u.native("Level",{key})[key]["Object"],key,stage))
                elif ins[3]=="CreateCharacter":made.append(key)
                else:movies.append(key)
        assert (bound,made,movies)==(old["Bound"],old["Made"],old["Movies"])
        steps.append(dict(Stage=stage,Actor=a,Scenes=scenes,Bound=bound,Made=made,Movies=movies))
    assert steps[-1]["Actor"]==dict(Npc=1041157,Level=8961175,Area=960,Slot=19)
    return [dict(Id=n,Steps=steps,Line=line,Sha=digest)],{n:dict(offsets=offsets,film=[30071,68567,68464],dialogue=68692,portal=[2012796,9064391,20],snipe=52)}

import subprocess
def reviewed_catalog(tree):
    import shutil
    from hashlib import sha256
    stable=scope.full.stable
    temp=tree/"book"
    temp.mkdir()
    shutil.copyfile(stable.HERE/"stable.patch",tree/"stable.patch")
    stable.HERE=tree
    shared=stable.isolate(temp)
    full=shared.module("full",HAND/"full-named-catalog/verify.py")
    assert full.common is shared
    def compose(ref,name):
        full.BASE=ref
        dst=tree/name
        dst.mkdir()
        book,_,_,report=full.compose(dst)
        return shared.read(book/"catalog.json"),report["sha256"]
    old,original=compose("052d98a7","reviewed")
    assert original in {read(HAND/"multi-talk-audit/verified.json")["fullDigest"],"cb11a72a78e3f95847b7f8e4a7a8a060652ea86fe7dd6581dd216cd0be22dffc"}
    rows,current=compose(BASE,"whole")
    def playable(ref):
        return json.loads(subprocess.check_output(["git","show",ref+":data/original-client/quests/playable.json"],cwd=WORK))
    a,c=playable("052d98a7"),playable(BASE)
    extra=c["quests"][len(a["quests"]):]
    assert [x["questId"] for x in extra]==[66284,66086]
    assert dict(c,quests=c["quests"][:-2])==a
    replaced={x["questId"]:x for x in extra}
    assert len(rows["quests"])==5239 and rows["registered"] is False
    diff=[x["questId"] for x,y in zip(old["quests"],rows["quests"],strict=True) if x!=y]
    print("catalog diff",diff,original,current,flush=True)
    assert set(diff)==set(replaced)
    assert dict(old,quests=[replaced.get(x["questId"],x) for x in old["quests"]])==rows
    (tree/driver.BOOK).mkdir(exist_ok=True,parents=True)
    shared.write(tree/driver.BOOK/"complete.json",rows)
    (HERE/"catalog-check.json").write_text(json.dumps(dict(source="052d98a7",base=BASE,original=original,current=current,changed=diff,unchanged=5239-len(diff)),indent=1)+"\n",encoding="utf8")
scope.full.catalog=reviewed_catalog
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
    patch=walking.write_patch(HERE/"omega69996.patch","Omega69996Journey",(HERE/"Omega69996Journey.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"omega69996.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int prior,int level,int flags").replace("log.Completed.Add(prior);","log.Completed.Add(prior); if((flags&1)!=0)log.Completed.Add(68567);if((flags&2)!=0)log.Completed.Add(68464);if((flags&4)!=0)log.Completed.Add(68692);")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[144,1],result

    assert result["side"]==192 and result["portals"]==48 and result["snipe"]==144,result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["scene-dispatch","scene14-listener","scene17-order","portal-dispatch","warp-landing","receiver-activation","content-history","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
