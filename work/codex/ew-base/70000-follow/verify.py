"""Read native TC data and R10 route hints; exercise only the offline, opt-in proposal."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import importlib.util
import json
import os
import subprocess
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parents[1]/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-return"))
import collect_pairs as c

read=c.read
native=c.terms.rows
src=c.src
Q=70000


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    return m


def registered(raw):
    fs={f.path:f for f in src.iter_protos(src.parse(raw))}
    result={}
    for f in fs.values():
        ops=src.instructions(f)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b==("SETTABLE",0,b[2],a[1]):
                result[b[2]]=c.callbacks.instructions(fs[f"{f.path}.{a[2]}"])
    return result


def evidence():
    prev,=[r for r in read(HAND/"duty-return/verified.json")["bindings"] if r["quest"]==Q and r["sequence"]==3]
    assert (prev["cfc"],prev["content"],prev["area"]["stage"],prev["area"]["territory"])==(796,20079,4,1026)
    srcmeta=read(HAND/"objective-args/sources.json")[str(Q)]
    path=(c.branch.ARCHIVE/srcmeta["raw"]).resolve()
    assert (c.branch.ARCHIVE/"raw/luac").resolve() in path.parents
    raw=path.read_bytes()
    digest=sha256(raw).hexdigest()
    assert digest==prev["sha256"]==srcmeta["sha256"]
    quest=src.native("Quest",{Q})[Q]
    table=src.params(quest,"QuestParams",50,"ScriptArg")
    assert [table[s] for s in ["ACTOR9","ACTOR10","QUESTBATTLE0","TERRITORYTYPE1","TERRITORYTYPE2","TERRITORYTYPE3"]]==[
        1041180,1041179,5047,1026,1013,351]
    seqs={r["Column0"]:r["Column1"] for r in src.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and not any(f"SEQ_{i}" in table for i in range(7))
    assert all(seqs[f"SEQ_{i}"]==i for i in range(1,7))
    levels=src.native("Level",{8961298,8961301,8962247,8961365},{"Object","Type","Territory","X","Y","Z"})
    for lid,expected in [(8961298,(1041180,8,960)),(8961301,(1041179,8,1026)),
                         (8962247,(0,51,1026)),(8961365,(0,51,351))]:
        assert tuple(levels[lid][k] for k in ("Object","Type","Territory"))==expected
    for i,seq,lid in [(3,4,8962247),(4,5,8961301),(5,6,8961365)]:
        key=f"TodoParams[{i}]."
        assert (quest[key+"ToDoCompleteSeq"],quest[key+"ToDoQty"],quest[key+"ToDoLocation[0]"])==(seq,1,lid)
    assert quest["TodoParams[6].ToDoCompleteSeq"]==7 and quest["TodoParams[6].ToDoQty"]==8
    texts={i:(key,value) for i,key,value in read(c.branch.ARCHIVE/"tables/quest/044/AktKmg115_04464.json")["rows"]}
    assert texts[28][1]==texts[29][1]=="打倒芝諾斯" and "90" in texts[96][1]
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as f:
        line,ref=next((i,v) for i,s in enumerate(f,1) if (v:=json.loads(s))["quest_id"]==Q)
    assert line==prev["r10Line"] and ref["official_server_progression_verified"] is False
    assert digest in ref["callback_source_hashes"]
    bird,solo=[s["remaining_consumers"] for s in ref["steps"] if s["sequence"]==5]
    assert any(r.get("actor_id")==1041180 for r in bird)
    assert any(r.get("field")=="TargetTerritoryId" and r["value"]==1026 for r in bird)
    assert any(r.get("field")=="DialogueChoices" and r["value"][0]["Prompt"]==texts[95][0] for r in bird)
    duty=solo[0]["known_step_fields"]
    assert (duty["DataId"],duty["TerritoryId"],duty["InteractionType"])==(1041179,1026,"SinglePlayerDuty")
    assert not any(s["sequence"] in (4,6) for s in ref["steps"])
    listeners=[c.listener(quest,ref,seq,actor) for seq,actor in [
        (4,5020000),(4,1041180),(5,1041179),(5,1041180),(6,5020000)]]
    assert [s["slot"] for s in listeners]==[13,14,15,16,17] and listeners[-1]["condition"] is False
    ops=registered(raw)
    history={}
    for name,start,end in [("IsAcceptEvent",179,349),("IsAnnounce",131,403)]:
        code=ops[name]
        assert code[:5]==c.old.HEADER and code[end:]==c.old.FALSE_END
        pc=5
        skipped=[]
        for seq in range(5):
            label,next_pc=c.old.selector(code,pc,6)
            assert label==f"SEQ_{seq}"
            skipped.append(pc)
            pc=next_pc
        assert pc==start
        assert code[pc:pc+3]==c.callbacks.seq(5,pc+30)
        assert code[pc+3:pc+24]==[
            ("GETTABLE",7,0,"ACTOR10"),("EQ",0,3,7),("JMP",0,pc+24,0),("LOADK",7,1,0),
            ("SELF",8,1,"GetQuestUI8AL"),("MOVE",10,5,0),("CALL",8,3,2),("LE",0,7,8),
            ("JMP",0,pc+14,0),("LOADBOOL",9,0,0),("RETURN",9,2,0),("SELF",9,1,"GetQuestBitFlag8"),
            ("MOVE",11,5,0),("LOADK",12,1,0),("CALL",9,4,2),("EQ",1,9,False),("JMP",0,pc+21,0),
            ("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),("RETURN",9,2,0),("JMP",0,end,0)]
        assert code[pc+18][3] is False
        assert code[pc+24:pc+30]==c.callbacks.plain("ACTOR9",name=="IsAcceptEvent",end,end)
        history[name]=dict(skipped=skipped,stagePC=pc,actor10=pc+3,actor9=pc+24)
    accept=ops["IsAcceptEvent"]
    assert accept[167:179]==[
        ("GETTABLE",7,0,"ACTOR9"),("EQ",0,3,7),("JMP",0,349,0),("SELF",7,1,"GetQuestUI8AL"),
        ("MOVE",9,5,0),("CALL",7,3,2),("LT",1,7,1),("JMP",0,176,0),("LOADBOOL",7,0,1),
        ("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,349,0)]
    assert ops["IsAnnounce"][125:131]==c.callbacks.plain("ACTOR9",False,403,403)
    assert c.old.selector(accept,143,3)==(c.old.BASE,167)
    assert c.old.selector(accept,209,6)==("SEQ_6",236)
    assert c.old.selector(accept,212,3)==(c.old.BASE,349)
    for pc,zone in [(146,1026),(215,351)]:
        condition=c.old.player_condition(accept,pc,349,table)
        assert (condition["territory"],condition["bit"])==(zone,1)
    assert ops["IsAnnounce"][164:170]==c.callbacks.plain(c.old.BASE,True,403,403)
    warp=ops["OnScene00015"]
    assert warp[0]==("SELF",3,0,"YesNo") and warp[1]==("GETTABLE",5,0,texts[95][0])
    assert ("SELF",3,0,"YesNoQuestBattle") not in warp and any(v[3]=="CancelEventScene" for v in warp)
    scene=ops["OnScene00016"]
    assert [v[3] for v in scene if v[0]=="SELF"]==[
        "GetClassJob","GetClassLevel","SystemTalk","CancelEventScene","YesNoQuestBattle","CancelEventScene"]
    assert scene[:14]==[
        ("SELF",3,1,"GetClassJob"),("CALL",3,2,2),("LOADK",4,90,0),
        ("SELF",5,1,"GetClassLevel"),("MOVE",7,3,0),("CALL",5,3,2),
        ("LT",0,5,4),("JMP",0,14,0),("SELF",5,0,"SystemTalk"),
        ("GETTABLE",7,0,texts[96][0]),("LOADBOOL",8,1,0),("CALL",5,4,1),
        ("SELF",5,0,"CancelEventScene"),("CALL",5,2,1)]
    assert scene[14]==("SELF",5,0,"YesNoQuestBattle")
    audit=load("prior_prompt",HAND/"solo-prompts/verify.py")
    prompt=audit.audit(dict(quest=Q,content=5047,cfc=798),table)
    assert prompt==next(x for x in read(HAND/"solo-prompts/evidence.json") if x["quest"]==Q)
    assert prompt["scene"]==16 and prompt["no"]=="cancel-scene" and prompt["yesTrace"]["returnCount"]==0
    name,rules=c.director(raw,table,seqs)
    assert set(rules)=={1,3}
    assert ops["IsAcceptDirectorResult"][50:53]==c.callbacks.seq(5,63,8)
    assert ops["IsAcceptDirectorResult"][58]==("GETTABLE",10,0,"QUESTBATTLE0")
    fieldnames=["Content","ContentLinkType","TerritoryType","AcceptClassJobCategory","ClassJobLevelRequired","ContentMemberType"]
    cf=native("ContentFinderCondition",fieldnames,{798})[798]
    assert [cf[k] for k in fieldnames]==[5047,1,1013,142,90,1]
    assert native("InstanceContent",["ContentFinderCondition"],{5047})[5047]["ContentFinderCondition"]==798
    objectives,=[r for r in read(HAND/"solo-objectives/evidence.json")["instances"] if r["quest"]==Q]
    assert objectives["objectiveRange"]==[31200,31215] and not objectives["objectives"]
    return dict(quest=Q,raw=srcmeta["raw"],sha256=digest,r10Line=line,levels=levels,listeners=listeners,
                triggers=history,travelQuestion=15,soloPrompt=16,sourceActor=1041179,sourceLevel=8961301,
                sourceTerritory=1026,resultFunction=name,soloCondition=cf,returnStage=6,returnZone=351,
                terminalKillVerified=False,officialProgress=False,live=False)


def export():
    p="tools/quest-duty-return/solo_70000.py"
    lines=(HERE/"rule.py").read_text(encoding="utf8").rstrip().splitlines()
    patch=HERE/"source.patch"
    patch.write_text("\n".join([f"diff --git a/{p} b/{p}","new file mode 100644","--- /dev/null","+++ b/"+p,
                                f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]])+"\n",encoding="utf8",newline="\n")
    return patch


def check(m):
    jobs={k:v["Abbreviation"] for k,v in native("ClassJob",["Abbreviation"]).items() if v["Abbreviation"]}
    cat=native("ClassJobCategory",list(jobs.values()),{142})[142]
    assert m.JOBS=={k for k,v in jobs.items() if cat[v]}
    p=m.Prompt(10,23,41,1041179,8961301,1026,15,16,True,True,19,90,0,0,False)
    checks=0
    def test(actual,want):
        nonlocal checks
        assert actual==want,(actual,want)
        checks+=1
    args=(10,23,41,Q,5)
    test(m.request(*args,p),None)
    test(m.request(*args,p,enabled=True),True)
    for job,abbr in jobs.items():
        for lvl in (89,90,91):
            test(m.request(*args,replace(p,class_job=job,class_level=lvl),enabled=True),bool(lvl>=90 and cat[abbr]))
    for field,value in [("actor",1041180),("territory",960),("level_row",8961298),("slot",16),("scene",15),
                        ("attempt",24),("interaction",45),("owner",11),("answer",False),("ui8al",1),("flag1",True)]:
        test(m.request(*args,replace(p,**{field:value}),enabled=True),False)
    for field,value in [("seq_zero",5),("seq_zero",None),("seq_zero",True),("flag1",None),("ui8al",False),
                        ("answer",1),("dispatched",False),("class_level",True)]:
        test(m.request(*args,replace(p,**{field:value}),enabled=True),None)
    for n in (0,1,255):
        test(m.contact(Q,4,1041180,0,n,enabled=True),(n<1,False))
        test(m.contact(Q,5,1041180,0,n,enabled=True),(True,False))
        for flag in (True,False):
            allowed=n==0 and not flag
            test(m.contact(Q,5,1041179,0,n,flag,enabled=True),(allowed,allowed))
    return checks


def main():
    proof=evidence()
    with TemporaryDirectory(dir=HERE) as tmp:
        patch=export()
        for flags in (["--check"],[]):
            subprocess.run(["git","apply","--no-index",*flags,str(patch)],cwd=tmp,check=True,
                           env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        mod=load("published",Path(tmp)/"tools/quest-duty-return/solo_70000.py")
        proof["syntheticChecks"]=check(mod)
    (HERE/"verified.json").write_text(json.dumps(proof,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print("70000",proof["syntheticChecks"],"checks. Victory and progression OPEN.")


if __name__=="__main__":
    main()
