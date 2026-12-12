"""70907 acceptance and the two duty entrances. Static data, no service or game execution."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=70907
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


def entrances(levels,tc,tab,seqs,events,ref,scene,table,trace):
    # Independent links: support table, physical level and entrance sequence.
    dawn=u.native("DawnContent",{34,35})
    obj=u.native("EObj",{2014845,2014846})
    handlers=u.native("ArrayEventHandler",{855023,855024})
    guides=u.native("InstanceContentGuide",{1900873,1900874})
    custom=u.native("CustomTalk",{721668},{"Column2"})[721668]["Column2"]
    assert custom=="CmnDefSdsEntrance_00772"
    cf=c.terms.rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],{1028,1061})
    instance=c.terms.rows("InstanceContent",["ContentFinderCondition"],{102,20104})
    titles={row[0]:row[1] for row in read(ARCH/"tables/EObjName.json")["rows"] if row[0] in obj}
    names={r[0]:r[1] for r in read(ARCH/"tables/ENpcResident.json")["rows"]}
    speaker={"ORIGINALSPHENE":"斯菲茵","YSHTOLA":"雅・修朵拉","KRILE":"可露兒","ALPHINAUD":"阿爾菲諾",
             "ALISAIE":"阿莉塞","GRAHATIA":"古・拉哈・提亞","WUKLAMAT":"烏克・拉瑪特"}
    menus=dict(trace["dawnUI"])
    assert set(menus)==set(range(15,22))|set(range(24,31))
    output=[]
    for i,(s,zone,level,content,cfc,inst,first,row) in enumerate([
        (2,1192,11860628,102,1028,1292,15,90),(4,1312,11941516,20104,1061,1295,24,113)]):
        d=dawn[34+i]
        eobj=d["Column10"]
        assert (d["Column0"],d["Column8"],d["Column9"],eobj)==(cfc,Q,s,2014845+i)
        assert levels[level]==dict(Type=45,Object=eobj,Territory=zone)
        assert titles[eobj]=="進入點"
        handler=obj[eobj]["Column9"]
        assert handler==855023+i and handlers[handler]["Column1"]==721668
        guide=handlers[handler]["Column0"]
        assert guide==1900873+i and guides[guide]["Column0"]==tab[f"INSTANCEDUNGEON{i}"]==content
        assert instance[content]["ContentFinderCondition"]==cfc
        assert cf[cfc]==dict(Content=content,ContentLinkType=1,TerritoryType=inst)
        # The support menu is optional. Its actor-to-scene order is inferred, not a server dispatch.
        positions={d[f"Column{j}"]:j for j in range(12,19)}
        assert set(positions)==set(range(1054583+i*7,1054590+i*7))
        assert [table[k][1] for k in range(row-1,row+2)]==["對話","編成小隊","取消"]
        team=[]
        for j in range(7):
            slot=(14 if s==2 else 24)+j
            actor=tc[f"QuestListenerParams[{slot}].Listener"]
            assert c.listener(tc,ref,s,actor)["slot"]==slot
            assert actor in positions
            use=links.path_for(events,"IsAcceptEvent",s,actor,tab,seqs)
            mark=links.path_for(events,"IsAnnounce",s,actor,tab,seqs)
            assert use["result"]=="true" and mark["result"]=="false"
            num=first+j
            ops=scene(num)
            pc=menus[num]
            assert ops[3]==("SELF",3,0,"Menu")
            assert ops[4:8]==[("GETTABLE",5+n,0,table[row-2+n][0]) for n in range(4)]
            assert ops[8:11]==[("CALL",3,6,2),("EQ",0,3,1),("JMP",0,pc-5,0)]
            assert ops[pc-5:pc+2]==[("EQ",0,3,2),("JMP",0,pc+3,0),("SELF",4,0,"Wait"),
                                    ("LOADK",6,10,0),("CALL",4,3,1),("SELF",4,0,"OpenDawnUI"),("CALL",4,2,1)]
            text=next(x[3] for x in ops[11:] if x[0]=="GETTABLE" and isinstance(x[3],str) and x[3].startswith("TEXT_"))
            tag=text.split("_")[3]
            assert speaker[tag]==names[actor]
            team.append(dict(actor=actor,name=names[actor],slot=slot,dawnColumn=positions[actor],
                             acceptPC=use["actorPC"],announcePC=mark["actorPC"],candidateScene=num,
                             text=text,openPC=pc))
        assert len({x["actor"] for x in team})==7
        output.append(dict(dawnRow=34+i,stage=s,zone=zone,level=level,eobj=eobj,handler=handler,
                           instanceGuide=guide,sharedCustomTalk=721668,customTalkName=custom,content=content,
                           cfc=cfc,instanceZone=inst,menuRow=row,team=team))
    return output


def extract():
    book=links.added_json(HERE.parent/"definitions/definitions.patch")
    q,=[e for e in book["quests"] if e["questId"]==Q]
    assert not q["enabled"] and q["nativeId"]=="KinGmi108_05371"
    steps=q["steps"][:5]
    assert [e["seq"] for e in steps]==[0,1,2,3,4]
    assert [e["type"] for e in steps]==["accept","talk","unresolved","unresolved","unresolved"]
    assert [links.targets(e) for e in steps]==[[1054569],[1054576],[],[2014847],[2014847]]
    prior=read(HERE.parent/"70907-return/verified.json")["quests"][str(Q)]
    scope=[r for r in read(H/"duty-service/scope.json") if r["quest"]==Q]
    assert [r["seq"] for r in scope]==[2,4] and all(r["sha256"]==links.digest(q) for r in scope)
    assert scope[0]["steps"][-1]==scope[1]["steps"][0]
    meta=read(H/"objective-args/sources.json")[str(Q)]
    file=(ARCH/meta["raw"]).resolve()
    assert (ARCH/"raw/luac").resolve() in file.parents and file.suffix==".luac"
    raw=file.read_bytes()
    assert sha256(raw).hexdigest()==meta["sha256"]==prior["sha256"]
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as f:
        line,ref=next((i,r) for i,s in enumerate(f,1) if (r:=json.loads(s))["quest_id"]==Q)
    assert line==5372 and meta["sha256"] in ref["callback_source_hashes"]
    assert ref["official_server_progression_verified"] is False
    hints=[r for r in ref["steps"] if r["sequence"]<=4]
    assert [(r["sequence"],r["interaction"]) for r in hints]==[(0,"AcceptQuest"),(1,"Interact"),(2,"Duty"),(4,"Duty")]
    assert [r["remaining_consumers"][0]["actor_id"] for r in hints[:2]]==[1054569,1054576]
    hintRows=[h["remaining_consumers"][0]["known_step_fields"] for h in hints[2:]]
    for h,(zone,cfc) in zip(hintRows,[(1192,1028),(1312,1061)]):
        assert h["TerritoryId"]==zone and h["DutyOptions"]==dict(ContentFinderConditionId=cfc,Enabled=True)
    doc=read(u.ROOT/f"data/story/scenes/{Q}.json")
    scenes={r["scene"]:r["steps"] for r in doc["scenes"]}
    tc=u.native("Quest",{Q})[Q]
    tab=u.params(tc,"QuestParams",50,"ScriptArg")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_OFFER"]==0 and "SEQ_0" not in seqs and "SEQ_0" not in tab
    defs={key:v for quest,j,key,v in read(ARCH/"tables/QuestDefineClient.json")["rows"] if quest==Q}
    assert "SEQ_0" not in defs
    reg=registered(raw)
    events,prompts=links.functions(q,meta)
    table={n:(key,text) for n,key,text in read(ARCH/prompts["textTable"])["rows"]}
    assert table[25][1]==table[26][1] and table[27][1]==table[28][1]
    assert q["requirements"]["previous"]==[tc["PreviousQuest[0]"]]==[70906]
    assert q["level"]==tc["ClassJobLevel[0]"]==100
    assert q["requirements"]["categoryId"]==tc["ClassJobCategory0"]==142
    assert tc["IssuerStart"]==tab["ACTOR0"]==1054569 and tc["IssuerLocation"]==11860609
    assert not any(tc[f"QuestListenerParams[{j}].Listener"]==1054569 for j in range(64))
    assert tc["QuestListenerParams[0].Listener"]==1054570 and tab["ACTOR7"]==1054576
    levels=u.native("Level",{11860609,11860618,11860920,11860775,11860918,11860628,11941516,11860629,11860774}|
                    {defs[f"BIND_ACTOR_{i:02d}"] for i in range(1,13)},{"Type","Object","Territory"})
    for lv,npc in [(11860609,1054569),(11860618,1054576)]:
        assert levels[lv]==dict(Type=8,Object=npc,Territory=1192)
    for i,(lv,zone) in enumerate([(11860618,1192),(11860920,1292),(11860775,1312),(11860918,1295)]):
        pre=f"TodoParams[{i}]."
        step=steps[i+1]
        assert tc[pre+"ToDoCompleteSeq"]==i+1 and tc[pre+"ToDoQty"]==1
        assert [v for j in range(8) if (v:=tc[pre+f"ToDoLocation[{j}]"])]==[lv]
        assert step["areaRows"]==[dict(todoIndex=i,rows=[lv])] and step["todos"][0]["qty"]==1
        assert not any(step[k] for k in ("scenes","interactions","kills"))
        assert meta["arms"][str(i)]["pair"]==["AL",0]
        if i:
            assert levels[lv]==dict(Type=51,Object=0,Territory=zone)
    def actor(stage,key):
        results={}
        for k in ("IsAcceptEvent","IsAnnounce"):
            r=post.branch(reg[k],stage,key,seqs,tab)
            assert r["pc"]==(5 if stage==0 else 65)
            assert r["prior"]==({} if stage==0 else {"SEQ_0":5})
            results[k]=r
        return results
    issuer=actor(0,"ACTOR0")
    target=actor(1,"ACTOR7")
    assert c.listener(tc,ref,1,1054576)["slot"]==6
    def scene(n):
        return c.callbacks.instructions(reg[f"OnScene{n:05d}"])
    assert scene(0)[3:14]==[
        ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
        ("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),
        ("JMP",0,14,0),("LOADK",3,0,0),("RETURN",3,2,0)]
    assert scene(1)[200:202]==[("SELF",9,0,"QuestAccepted"),("CALL",9,2,1)]
    assert [v["textKey"] for v in scenes[1] if v.get("actor")=="target" and v.get("textKey")]==[
        table[i][0] for i in (54,55)]
    cohorts={}
    for num,stage,first,base,firstNPC,firstLevel,firstSlot in [
        (1,0,0,3,1054570,11860610,0),(8,1,78,7,1054577,11860619,7)]:
        binds=[v["args"][0]["define"] for v in scenes[num] if v["method"]=="BindCharacter"]
        assert binds==[f"BIND_ACTOR_{j+stage*6+1:02d}" for j in range(6)]
        cohort=[]
        for j,sym in enumerate(binds):
            a=base+j
            pc=first+j*3
            assert scene(num)[pc:pc+3]==[
                ("SELF",a,0,"BindCharacter"),("GETTABLE",a+2,0,sym),("CALL",a,3,2)]
            lv=defs[sym]
            assert lv==firstLevel+j and levels[lv]==dict(Type=8,Object=firstNPC+j,Territory=1192)
            assert c.listener(tc,ref,stage,firstNPC+j)["slot"]==firstSlot+j
            cohort.append(dict(define=sym,pc=pc,level=lv,actor=firstNPC+j,slot=firstSlot+j,zone=1192,type=8))
        cohorts[num]=cohort
    names={n:v for n,v,*_ in read(ARCH/"tables/ENpcResident.json")["rows"]}
    assert names[1054571]==names[1054576]=="烏克・拉瑪特" and names[1054569]==names[1054578]=="雅・修朵拉"
    assert names[defs["LOC_ACTOR_01"]]==names[1054577]=="斯菲茵" and defs["LOC_ACTOR_01"]==1054043
    first=scene(8)
    assert first[96:98]==[("SELF",13,0,"CreateCharacter"),("GETTABLE",15,0,"LOC_ACTOR_01")]
    assert first[206]==("SELF",14,2,"Talk") and first[209]==("GETTABLE",18,0,table[65][0])
    assert "YesNo" not in reg["OnScene00008"].consts and "CancelEventScene" not in reg["OnScene00008"].consts
    assert first[1373:1380]==[
        ("LOADK",17,"InstanceDungeonOpenDisplay",0),("SELF",15,0,17),
        ("LOADK",17,"INSTANCEDUNGEON0",0),("GETTABLE",17,0,17),
        ("LOADK",18,"UNLOCK_IMAGE_01",0),("GETTABLE",18,0,18),("CALL",15,4,1)]
    assert defs["UNLOCK_IMAGE_01"]==1467 and defs["UNLOCK_IMAGE_02"]==1468
    assert {k for k,v in reg.items() if k.startswith("OnScene") and "InstanceDungeonOpenDisplay" in v.consts}=={
        "OnScene00008","OnScene00022"}
    for j,num in enumerate([8,22]):
        command,=[v for v in scenes[num] if v["method"]=="InstanceDungeonOpenDisplay"]
        assert command["args"]==[{"define":f"INSTANCEDUNGEON{j}"},{"define":f"UNLOCK_IMAGE_0{j+1}"}]
    assert prior["areaSlots"]==[21,32] and prior["source"]==2014847 and prior["territory"]==1312
    assert levels[11860629]==dict(Type=45,Object=2014847,Territory=1192)
    assert tab["POPRANGE0"]==11860774 and levels[11860774]==dict(Type=40,Object=0,Territory=1312)
    assert prior["sceneHints"]["secondDutyDisplay"]==22
    area=c.branch.analyze(Q,reg["IsAcceptEvent"].path,179,meta,tc,seqs)
    assert area["slots"]==[21] and area["guard"]==(176,"SEQ_3",3) and area["needsSeqZero"]
    assert area["territory"]==1312 and area["bit"]==1 and area["predicate"]=="territory_and_unset_bit"
    assert c.listener(tc,ref,3,5020000)["slot"]==21 and c.listener(tc,ref,3,2014847)["slot"]==22
    mid=scene(22)
    for i,pc in enumerate([6,14,22]):
        key=f"NCUT_EVENT_KINGMI108_0{i+1}"
        assert mid[pc:pc+3]==[("SELF",3,0,"PlayCutScene"),("GETTABLE",5,0,key),("CALL",3,3,1)]
        assert defs[key]==3683+i
    assert mid[48:52]==[("SELF",3,0,"InstanceDungeonOpenDisplay"),("GETTABLE",5,0,"INSTANCEDUNGEON1"),
                       ("GETTABLE",6,0,"UNLOCK_IMAGE_02"),("CALL",3,4,1)]
    assert mid[54:58]==[("SELF",3,0,"SystemTalk"),("GETTABLE",5,0,table[109][0]),
                       ("LOADBOOL",6,1,0),("CALL",3,4,1)]
    assert "劇情輔助器" in table[109][1]
    assert scene(23)[-3:]==[("LOADBOOL",3,1,0),("RETURN",3,2,0),("RETURN",0,1,0)]
    assert {op[3] for op in scene(23) if op[0]=="SELF"}=={"FadeOut","WaitForFade","Skip"}
    ports=entrances(levels,tc,tab,seqs,events,ref,scene,table,prompts)
    for row,slot in zip(ports,[13,23]):
        assert c.listener(tc,ref,row["stage"],5010000)["slot"]==slot
        row["resultSlot"]=slot
    return dict(quest=Q,base="4ddda22",raw=meta["raw"],sha256=meta["sha256"],
        definitionSha256=links.digest(q),textTable=prompts["textTable"],r10Line=line,r10Duties=hintRows,
        accept=dict(actor=1054569,level=11860609,zone=1192,slot=None,previous=70906,minLevel=100,category=142,
            scenes=[0,1],offerPC=3,acceptedPC=200,requiresSeqZeroMatch=True,callbacks=issuer),
        firstTalk=dict(actor=1054576,level=11860618,zone=1192,slot=6,scene=8,firstTalkPC=206,
            speakerTextRow=65,localActor=1054043,requiresSeqZeroMismatch=True,callbacks=target),
        bindings=cohorts,entrances=ports,opens=[dict(scene=8,pc=1373,callPC=1379,content=102,image=1467),
            dict(scene=22,pc=48,callPC=51,content=20104,image=1468,systemText=109)],
        between=dict(area=area,marker=11860775,cutscenes=[3683,3684,3685],fadeOnly=23,
            reentry=2014847,reentryLevel=11860629,reentryZone=1192,choiceCandidate=31),
        serverSceneSelection="OPEN",seqZero="OPEN",hostDispatch="OPEN",partyUiRequired=False)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions are required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode("utf8"))
    print(Q,result["accept"]["scenes"],result["firstTalk"]["scene"],
          [(r["level"],r["eobj"],r["instanceGuide"],r["cfc"],len(r["team"])) for r in result["entrances"]],
          result["between"]["cutscenes"])
