"""68610 acceptance to the start of duty 537. Static data, no service or game execution."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=68610
sys.dont_write_bytecode=True
sys.path.insert(0,str(H/"duty-post-talk"))
import collect_post as post
spec=importlib.util.spec_from_file_location("stage_links",H/"duty-stage-links/verify.py")
links=importlib.util.module_from_spec(spec)
spec.loader.exec_module(links)
c=links.c
u=c.src
read=u.read
ARCH=c.branch.ARCHIVE


def registered(raw):
    funcs={f.path:f for f in u.iter_protos(u.parse(raw))}
    reg={}
    for f in funcs.values():
        ops=u.instructions(f)
        assert not any(op[0]=="SETTABLE" and op[2]=="SEQ_0" for op in ops)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[1]==0 and b[3]==a[1]:
                reg[b[2]]=funcs[f"{f.path}.{a[2]}"]
    return reg


def extract():
    data=links.added_json(HERE.parent/"definitions/definitions.patch")
    q,=[e for e in data["quests"] if e["questId"]==Q]
    assert not q["enabled"] and q["nativeId"]=="StmBdd105_03074"
    start=q["steps"][:4]
    assert [(r["seq"],r["type"]) for r in start]==[(0,"accept"),(1,"talk"),(2,"unresolved"),(3,"unresolved")]
    assert [links.targets(s) for s in start]==[[1024999],[1025523],[1025523],[1025523]]
    duty,=[r for r in read(H/"duty-service/scope.json") if r["quest"]==Q]
    assert duty["sha256"]==links.digest(q) and duty["seq"]==3 and duty["cfc"]==537
    assert duty["steps"][0]==dict(seq=3,type="unresolved",todos=[1],npcs=[1025523],
                                  objects=[],kills=0,interactions=0)
    meta=read(H/"objective-args/sources.json")[str(Q)]
    file=(ARCH/meta["raw"]).resolve()
    assert (ARCH/"raw/luac").resolve() in file.parents and file.suffix==".luac"
    raw=file.read_bytes()
    assert sha256(raw).hexdigest()==meta["sha256"]
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as f:
        line,ref=next((i,r) for i,s in enumerate(f,1) if (r:=json.loads(s))["quest_id"]==Q)
    assert line==3075 and meta["sha256"] in ref["callback_source_hashes"]
    assert ref["official_server_progression_verified"] is False
    hints=[r for r in ref["steps"] if r["sequence"]<=3]
    assert [(r["sequence"],r["interaction"]) for r in hints]==[(0,"AcceptQuest"),(1,"Interact"),(3,"Duty")]
    assert [r["remaining_consumers"][0]["actor_id"] for r in hints[:2]]==[1024999,1025523]
    hint=hints[2]["remaining_consumers"][0]["known_step_fields"]
    assert hint["TerritoryId"]==786 and hint["DutyOptions"]==dict(ContentFinderConditionId=537,Enabled=False)
    doc=read(u.ROOT/f"data/story/scenes/{Q}.json")
    scenes={r["scene"]:r["steps"] for r in doc["scenes"]}
    tc=u.native("Quest",{Q})[Q]
    tab=u.params(tc,"QuestParams",50,"ScriptArg")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    ev=u.native("EventSystemDefine",None)
    assert [(ev[i]["Column0"],ev[i]["Column1"]) for i in (428,476)]==[
        ("BASE_ID_TERRITORY_TYPE",5020000),("OBJ_KIND_PC",1)]
    assert seqs["SEQ_OFFER"]==0 and seqs["SEQ_1"]==1 and seqs["SEQ_2"]==2
    assert "SEQ_0" not in seqs and "SEQ_0" not in tab and all(t["Column0"]!="SEQ_0" for t in ev.values())
    assert all(row[2]!="SEQ_0" for row in read(ARCH/"tables/QuestDefineClient.json")["rows"])
    reg=registered(raw)
    events,prompts=links.functions(q,meta)
    table={n:(key,text) for n,key,text in read(ARCH/prompts["textTable"])["rows"]}
    assert table[24][1]==table[25][1]==start[1]["todos"][0]["text"]==start[2]["todos"][0]["text"]
    assert "重返" in table[2][1] and "船夫" in table[2][1]
    assert q["requirements"]["previous"]==[tc["PreviousQuest[0]"]]==[68609]
    assert q["level"]==tc["ClassJobLevel[0]"]==70
    assert q["requirements"]["categoryId"]==tc["ClassJobCategory0"]==142
    assert tc["IssuerStart"]==tab["ACTOR0"]==1024999 and tc["IssuerLocation"]==7227008
    assert not any(tc[f"QuestListenerParams[{j}].Listener"]==1024999 for j in range(64))
    assert tc["QuestListenerParams[0].Listener"]==1024998
    assert tab["ACTOR5"]==1025523
    levels=u.native("Level",{7227008,7343497,7396274,7396261,7394018,7394348,7394351} |
                    {v for k,v in tab.items() if k.endswith(("_KIENKAN","_KAWA"))},{"Type","Object","Territory"})
    for lv,npc,t in [(7227008,1024999,744),(7343497,1025523,614),(7396274,0,786),(7396261,0,778)]:
        assert levels[lv]==dict(Type=8 if npc else 51,Object=npc,Territory=t)
    for j in (1,2,3):
        assert levels[tab[f"POPRANGE{j}"]]==dict(Type=40,Object=0,Territory=786)
    args=c.callbacks.instructions(reg["GetTodoArgs"])
    checked=c.callbacks.instructions(reg["IsTodoChecked"])
    counters=[]
    for i,(lv,counter) in enumerate([(7343497,"AL"),(7396274,"AL"),(7396261,"AH")]):
        pre=f"TodoParams[{i}]."
        step=start[i+1]
        assert tc[pre+"ToDoCompleteSeq"]==i+1 and tc[pre+"ToDoQty"]==1
        assert [v for j in range(8) if (v:=tc[pre+f"ToDoLocation[{j}]"])]==[lv]
        assert step["areaRows"]==[dict(todoIndex=i,rows=[lv])] and step["todos"][0]["qty"]==1
        arm=meta["arms"][str(i)]
        assert arm["pair"]==[counter,0]
        for code,pc in [(args,arm["pc"]),(checked,arm["checkedPc"])]:
            assert code[pc]==("EQ",0,2,i) and code[pc+2]==("SELF",5,1,"GetQuestUI8"+counter)
        counters.append(dict(stage=i+1,level=lv,field=counter,argsPC=arm["pc"],checkedPC=arm["checkedPc"]))
    def actor(stage,key):
        results={}
        for k in ("IsAcceptEvent","IsAnnounce"):
            r=post.branch(reg[k],stage,key,seqs,tab)
            assert r["pc"]==(5 if stage==0 else 53)
            assert r["prior"]==({} if stage==0 else {"SEQ_0":5})
            results[k]=r
        return results
    issuer=actor(0,"ACTOR0")
    boat=actor(1,"ACTOR5")
    assert c.listener(tc,ref,1,1025523)["slot"]==4
    area=c.branch.analyze(Q,reg["IsAcceptEvent"].path,110,meta,tc,seqs)
    old,=[r for r in read(H/"territory-branches/verified.json")["rows"] if r["quest"]==Q and r["stage"]==2]
    assert json.loads(json.dumps(area))=={k:v for k,v in old.items() if k!="r10"}
    assert area["slots"]==[10] and area["guard"]==(107,"SEQ_2",2) and area["needsSeqZero"]
    assert area["territory"]==786 and area["bit"]==1 and area["predicate"]=="territory_and_unset_bit"
    assert c.listener(tc,ref,2,5020000)["slot"]==10
    fallback=links.stage(start[2],"arrival",786,tc,levels,events,tab,seqs)["contacts"]
    rider,=fallback
    assert rider["slot"]==11 and rider["actor"]==1025523 and rider["accept"]["actorPC"]==134
    assert rider["accept"]["result"]=="UI8AL<1" and rider["announce"]["result"]=="false"
    assert c.listener(tc,ref,2,1025523)["slot"]==11
    assert c.listener(tc,ref,3,5010000)["slot"]==12 and c.listener(tc,ref,3,1025523)["slot"]==13

    def scene(n):
        return c.callbacks.instructions(reg[f"OnScene{n:05d}"])
    assert scene(0)[3:14]==[
        ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
        ("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),
        ("JMP",0,14,0),("LOADK",3,0,0),("RETURN",3,2,0)]
    assert scene(1)[153:]==[("SELF",6,0,"QuestAccepted"),("CALL",6,2,1),("RETURN",0,1,0)]
    assert [v["textKey"] for v in scenes[1] if v.get("actor")=="target" and v.get("textKey")]==[
        table[i][0] for i in (53,54)]
    cohorts={}
    for num,stage,zone,slots in [(1,0,744,[0,1,2]),(6,1,614,[9,7,5,8,6])]:
        binds=[v["args"][0]["define"] for v in scenes[num] if v["method"]=="BindCharacter"]
        assert len(binds)==len(slots)
        cohort=[]
        for i,(sym,slot) in enumerate(zip(binds,slots)):
            a=i+3
            assert scene(num)[3*i:3*i+3]==[
                ("SELF",a,0,"BindCharacter"),("GETTABLE",a+2,0,sym),("CALL",a,3,2)]
            lv=tab[sym]
            assert doc["defines"][sym]["value"]==lv
            target=levels[lv]
            assert target["Type"]==8 and target["Territory"]==zone
            npc=target["Object"]
            assert c.listener(tc,ref,stage,npc)["slot"]==slot
            cohort.append(dict(define=sym,pc=i*3,level=lv,actor=npc,slot=slot,zone=zone,type=8))
        cohorts[num]=cohort
    assert [r["actor"] for r in cohorts[6]]==[1025574,1025575,1025524,1025576,1025525]
    assert doc["defines"]["ACTOR0"]["name"]==doc["defines"]["ACTOR6"]["name"]=="飛燕"
    a=scene(6)
    assert a[39]==("SELF",8,2,"Talk") and a[42]==("GETTABLE",12,0,table[60][0])
    assert [v["textKey"] for v in scenes[6] if v.get("actor")=="target" and v.get("textKey")]==[table[60][0]]
    assert a[363]==("SELF",8,0,"FadeOut") and a[-1]==("RETURN",0,1,0)
    assert "YesNo" not in reg["OnScene00006"].consts and "CancelEventScene" not in reg["OnScene00006"].consts
    for num in (14,15):
        ops=scene(num)
        assert ops[12][3]==table[67][0] and ops[15:21]==[
            ("SELF",3,0,"YesNo"),("GETTABLE",5,0,table[68][0]),("LOADNIL",6,7,0),
            ("GETTABLE",8,0,"DEFAULT_NO"),("CALL",3,6,2),("RETURN",3,2,0)]
    assert scene(14)==scene(15)
    for n,pc,method,sym,val in [(12,14,"PlayCutScene","NCUT_01",1700),
                                (13,6,"ScreenImage","LOC_SCREENIMAGE0",600),
                                (13,12,"LogMessageContentOpen","INSTANCEDUNGEON0",20055)]:
        assert scene(n)[pc:pc+3]==[("SELF",3,0,method),("GETTABLE",5,0,sym),("CALL",3,3,1)]
        assert tab[sym]==doc["defines"][sym]["value"]==val
        assert any(v["method"]==method and v["args"][0]["define"]==sym for v in scenes[n])
    assert [k for k,f in reg.items() if k.startswith("OnScene") and "LogMessageContentOpen" in f.consts]==["OnScene00013"]
    assert c.terms.rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],{537})[537]==dict(
        Content=20055,ContentLinkType=1,TerritoryType=778)
    assert c.terms.rows("InstanceContent",["ContentFinderCondition"],{20055})[20055]["ContentFinderCondition"]==537
    places={k:v["PlaceName"] for k,v in c.terms.rows("TerritoryType",["PlaceName"],{744,614,786,778}).items()}
    text={r[0]:r[1] for r in read(ARCH/"tables/PlaceName.json")["rows"] if r[0] in places.values()}
    assert places[786]==2799 and places[778]==2450 and text[2799]==text[2450]=="帝國河畔堡"
    return dict(quest=Q,definitionSha256=duty["sha256"],raw=meta["raw"],sha256=meta["sha256"],
        textTable=prompts["textTable"],r10Line=line,r10StepNumbers=[0,1,3],r10Duty=hint,
        places=places,placeNames=text,todos=counters,sceneBindings=cohorts,
        accept=dict(actor=1024999,zone=744,level=7227008,slot=None,previous=68609,category=142,
            minLevel=70,sceneCandidate=[0,1],offerPC=3,acceptedPC=153,requiresSeqZeroMatch=True,callbacks=issuer),
        boat=dict(actor=1025523,zone=614,level=7343497,slot=4,sceneCandidate=6,firstTalkPC=39,
            textRow=60,fadeOutPC=363,yesNo=False,requiresSeqZeroMismatch=True,callbacks=boat),
        arrival=dict(level=7396274,proof=area,sceneCandidate=[12,13],cutscene=1700,cutscenePC=14,
            screenImage=600,contentMessagePC=12,extraContact=rider,reentryCandidates=[14,15],promptRow=68),
        stopBeforeDuty=dict(stage=3,cfc=537,zone=778,level=7396261,content=20055,listener=12),
        serverSceneSelection="OPEN",seqZero="OPEN",authorityForMutation="OPEN")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions are required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode("utf8"))
    print(Q,result["accept"]["sceneCandidate"],result["boat"]["sceneCandidate"],
          [v["slot"] for v in result["sceneBindings"][6]],result["arrival"]["sceneCandidate"],
          result["stopBeforeDuty"])
