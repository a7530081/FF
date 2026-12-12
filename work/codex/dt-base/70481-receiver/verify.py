"""70481 inspection, receiver, and the distinct 70482 offer. Static data, no service or game execution."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=70481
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
    book=links.added_json(HERE.parent/"definitions/definitions.patch")["quests"]
    q,=[e for e in book if e["questId"]==Q]
    nxt,=[e for e in book if Q in (e.get("requirements",{}).get("previous") or [])]
    assert nxt["questId"]==70482 and not q["enabled"] and not nxt["enabled"]
    assert q["nativeId"]=="KinGme114_04945" and nxt["nativeId"]=="KinGmf101_04946"
    steps={s["seq"]:s for s in q["steps"]}
    assert list(steps)==[0,1,2,3,4,5,6,7,255]
    assert [steps[i]["type"] for i in (0,1,6,7,255)]==["accept","talk","talk","unresolved","report"]
    native=u.native("Quest",{Q,Q+1})
    tc,nt=native[Q],native[Q+1]
    tab=u.params(tc,"QuestParams",50,"ScriptArg")
    ntab=u.params(nt,"QuestParams",50,"ScriptArg")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    index=read(H/"objective-args/sources.json")
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as data:
        refs={r["quest_id"]:(i,r) for i,line in enumerate(data,1) if (r:=json.loads(line))["quest_id"] in native}
    def resolve(quest,definition):
        meta=index[str(quest)]
        path=(ARCH/meta["raw"]).resolve()
        assert (ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        line,ref=refs[quest]
        assert sha256(raw).hexdigest()==meta["sha256"] and meta["sha256"] in ref["callback_source_hashes"]
        assert ref["official_server_progression_verified"] is False
        assert native[quest]["Expansion"]==5 and native[quest]["ClassJobLevel[0]"]==definition["level"]==99
        assert native[quest]["ClassJobCategory0"]==definition["requirements"]["categoryId"]==142
        assert [native[quest]["PreviousQuest[0]"]]==definition["requirements"]["previous"]==[quest-1]
        return registered(raw),dict(sha256=meta["sha256"],raw=meta["raw"],r10Line=line,
                                    definitionSha256=links.digest(definition))
    reg,proof=resolve(Q,q)
    nreg,nproof=resolve(Q+1,nxt)
    ref=refs[Q][1]
    for s,kind,npc in [(0,"AcceptQuest",1048135),(1,"Interact",1048140),(6,"Interact",1048183),
                       (7,"Interact",1048156),(255,"CompleteQuest",1048158)]:
        assert links.targets(steps[s])==[npc]
        assert any(st["sequence"]==s and st["interaction"]==kind and
                   any(v.get("actor_id")==npc for v in st["remaining_consumers"]) for st in ref["steps"])
    assert any(s["sequence"]==1 and s["interaction"]=="WalkTo" for s in ref["steps"])
    assert not any(s["sequence"] in (3,5) for s in ref["steps"])
    old,=[x for x in read(H/"duty-post-talk/verified.json")["rows"] if x["quest"]==Q]
    assert old["sha256"]==proof["sha256"] and old["nextStage"]==7 and old["scene"]["number"]==32
    returns=read(HERE.parent/"70907-return/verified.json")["quests"][str(Q)]
    assert returns["areaSlots"]==[17,29] and returns["territory"]==1220 and returns["source"]==1048145
    entrance=[x for x in read(H/"duty-dawn-bindings/verified.json")["chains"] if x["quest"]==Q]
    assert [(r["stage"],r["zone"],r["level"],r["eobj"],r["content"],r["cfc"]) for r in entrance]==[
        (2,1191,10573924,2013848,93,825),(4,1220,10574233,2013849,20096,995)]
    defs={k:v for base,j,k,v in read(ARCH/"tables/QuestDefineClient.json")["rows"] if base==Q}
    sym={**tab,**defs}
    doc=read(u.ROOT/f"data/story/scenes/{Q}.json")
    scenes={s["scene"]:s["steps"] for s in doc["scenes"]}
    table="tables/quest/049/KinGme114_04945.json"
    words={j:(key,text) for j,key,text in read(ARCH/table)["rows"]}
    assert "調查" in words[30][1] and "卡赫奇瓦" in words[30][1] and "後室" in words[31][1]
    assert "後室" in words[8][1] and "其魯薩" in words[7][1]
    levels=u.native("Level",{10415982,10416110,10416306,10416259,10412238,10494572,10392620} |
                    {v for k,v in sym.items() if k.startswith("LEVEL_BIND_")},{"Type","Object","Territory"})
    names={r[0]:r[1] for r in read(ARCH/"tables/ENpcResident.json")["rows"]}
    assert {names[v] for v in (1048135,1048140,1048156,1051089)}=={"卡赫奇瓦"}
    assert levels[10494572]==dict(Type=40,Object=0,Territory=1207) and tab["POPRANGE3"]==10494572
    assert tc["IssuerStart"]==1048135 and tc["IssuerLocation"]==10415982
    assert levels[10415982]==dict(Type=8,Object=1048135,Territory=1191)
    assert not any(tc[f"QuestListenerParams[{j}].Listener"]==1048135 for j in range(64))
    def actor(r,values,stage,key):
        return {k:post.branch(r[k],stage,key,seqs,values) for k in ("IsAcceptEvent","IsAnnounce")}
    proposal=[]
    for stage,npc,key,lv,zone,slot,sceneID in [
            (0,1048135,"ACTOR0",10415982,1191,None,1),(1,1048140,"ACTOR5",10416110,1191,4,6),
            (6,1048183,"ACTOR20",10416306,1220,31,32),(7,1048156,"ACTOR29",10416259,1220,42,45),
            (255,1048158,"ACTOR30",10412238,1207,53,56)]:
        assert levels[lv]==dict(Type=8,Object=npc,Territory=zone) and tab[key]==npc
        if stage:
            assert c.listener(tc,ref,stage,npc)["slot"]==slot
            idx=7 if stage==255 else stage-1
            step=steps[stage]
            assert step["areaRows"]==[dict(todoIndex=idx,rows=[lv])]
            assert tc[f"TodoParams[{idx}].ToDoLocation[0]"]==lv
            assert tc[f"TodoParams[{idx}].ToDoCompleteSeq"]==stage and tc[f"TodoParams[{idx}].ToDoQty"]==1
            assert index[str(Q)]["arms"][str(idx)]["pair"]==["AL",0]
        if stage!=255:
            predicates=actor(reg,tab,stage,key)
            assert predicates["IsAcceptEvent"]["pc"]=={0:5,1:53,6:299,7:389}[stage]
        else:
            predicates={}
            for name,pc in [("IsAcceptEvent",479),("IsAnnounce",413)]:
                a=c.callbacks.instructions(reg[name])
                assert c.old.selector(a,pc,6)[0]=="SEQ_FINISH"
                assert c.old.selector(a,pc+3,3)[0]=="ACTOR30"
                assert a[pc+6:pc+8]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]
                predicates[name]=dict(pc=pc,actorPC=pc+3,result=True)
        proposal.append(dict(stage=stage,npc=npc,name=names[npc],level=lv,zone=zone,slot=slot,
                             scene=sceneID,predicates=predicates))
    assert c.listener(tc,ref,6,1048156)["slot"]==41 and c.listener(tc,ref,7,1048145)["slot"]==43
    assert c.listener(tc,ref,7,1048183)["slot"]==51
    ops=c.callbacks.instructions(reg["IsAcceptEvent"])
    assert c.old.selector(ops,383,3)[0]=="ACTOR29"
    assert ops[386:388]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    assert tab["EVENTACTION0"]==16 and u.native("EventAction",{16})[16]["Column0"]=="實行"
    assert not any("EVENTACTION0" in f.consts for f in reg.values())
    def scene(i):
        return c.callbacks.instructions(reg[f"OnScene{i:05d}"])
    cohorts={}
    for num,stage,first,zone,slots in [(1,0,0,1191,[0,3,1,2]),(6,1,88,1191,[5,6,7,8,9]),
        (45,7,6,1220,[52,49,50,44,45,46,51,47,48]),(56,255,0,1207,[None,54])]:
        ops=scene(num)
        binds=[v["args"][0]["define"] for v in scenes[num] if v["method"]=="BindCharacter"]
        assert len(binds)==len(slots)
        cohort=[]
        for j,(key,slot) in enumerate(zip(binds,slots)):
            pc=first+3*j
            a=ops[pc][1]
            assert ops[pc:pc+3]==[("SELF",a,0,"BindCharacter"),("GETTABLE",a+2,0,key),("CALL",a,3,2)]
            lv=sym[key]
            npc=levels[lv]["Object"]
            assert levels[lv]["Type"]==8 and levels[lv]["Territory"]==zone
            if slot is None:
                assert npc==1048161 and not any(tc[f"QuestListenerParams[{i}].Listener"]==npc for i in range(64))
            else:
                assert c.listener(tc,ref,stage,npc)["slot"]==slot
            if num==45:
                assert key.endswith("_SEQ7")
            cohort.append(dict(key=key,pc=pc,npc=npc,name=names[npc],level=lv,zone=zone,type=8,slot=slot))
        cohorts[num]=cohort
    assert scene(0)[3:14]==c.callbacks.instructions(nreg["OnScene00000"])[3:14]==[
        ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),("TEST",3,0,0),
        ("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,14,0),("LOADK",3,0,0),("RETURN",3,2,0)]
    assert scene(1)[52:54]==[("SELF",7,0,"QuestAccepted"),("CALL",7,2,1)]
    for num,regno,pc,i,content,image in [(6,17,869,0,93,1253),(19,3,17,1,20096,1260)]:
        for pos,method,key,expected in [(pc-8,"ScreenImage",f"SCREENIMAGE_{i}",image),
                                      (pc,"LogMessageContentOpen",f"INSTANCEDUNGEON{i}",content)]:
            assert scene(num)[pos:pos+3]==[("SELF",regno,0,method),("GETTABLE",regno+2,0,key),("CALL",regno,3,1)]
            assert sym[key]==expected
    for i,pos in enumerate((2,10,18)):
        k=f"CUT_SCENE_0{i+1}"
        assert scene(18)[pos:pos+3]==[("SELF",3,0,"PlayCutScene"),("GETTABLE",5,0,k),("CALL",3,3,1)]
        assert defs[k]==3375+i
    assert scene(21)==scene(33)==scene(46)
    assert scene(46)[18][3]=="YesNo" and scene(46)[19][3]==words[83][0]
    assert words[103][1]==words[109][1] and words[103][0]!=words[109][0]
    for num,row in ((42,103),(44,109)):
        assert scene(num)==[("SELF",3,0,"SystemTalk"),("GETTABLE",5,0,words[row][0]),
                            ("LOADBOOL",6,1,0),("CALL",3,4,1),("RETURN",0,1,0)]
    assert scene(43)==[("RETURN",0,1,0)]
    assert scene(45)[190:196]==[("SELF",15,0,"CreateCharacter"),("GETTABLE",17,0,"LOC_ACTOR1"),
        ("MOVE",18,6,0),("GETTABLE",19,0,"ARRANGE_TYPE_FRONT"),("LOADK",20,0,0),("CALL",15,6,2)]
    assert sym["LOC_ACTOR1"]==1051089
    assert scene(45)[3797:3800]==[("LOADK",20,"ContinueEventBGMUntilWarp",0),
                                    ("SELF",18,0,20),("CALL",18,2,1)]
    assert tc["TargetEnd"]==q["receiver"]["enpcBaseId"]==1048158
    assert q["receiver"]["levelRow"]==nt["IssuerLocation"]==nxt["issuer"]["levelRow"]==10412238
    assert nt["IssuerStart"]==nxt["issuer"]["enpcBaseId"]==1048158
    assert ntab["ACTOR0"]==1048158 and ntab["EOBJECT0"]==2013767
    assert {k for k,f in reg.items() if "QuestReward" in f.consts}=={"OnScene00056"}
    assert scene(56)[55:66]==[
        ("SELF",5,0,"QuestReward"),("MOVE",7,2,0),("MOVE",8,1,0),("CALL",5,4,3),
        ("TEST",5,0,0),("JMP",0,63,0),("SELF",7,0,"QuestCompleted"),("CALL",7,2,1),
        ("MOVE",7,5,0),("MOVE",8,6,0),("RETURN",7,3,0)]
    quote=read(H/"quest-reward-items/quotes.json")[str(Q)]
    assert quote["fixed"]==[] and quote["type"]==1 and len(quote["optional"])==5
    assert tc["GilReward"]==q["rewards"]["gil"]==8711 and tc["ExpFactor"]==q["rewards"]["expFactor"]==400
    for j,num in enumerate([44104,44098,44087,44090,44096]):
        item=quote["optional"][j]
        assert item["itemId"]==q["rewards"]["optionalItems"][j]["itemId"]==tc[f"OptionalItemReward[{j}]"]==num
        assert item["count"]==tc[f"OptionalItemCountReward[{j}]"]==2 and item["hq"] is False
        assert tc[f"OptionalItemIsHQReward[{j}]"] is False
    assert c.callbacks.instructions(nreg["OnScene00001"])[1590:1593]==[
        ("LOADK",13,"QuestAccepted",0),("SELF",11,0,13),("CALL",11,2,1)]
    assert nxt["steps"][1]["type"]=="interact-eobj" and links.targets(nxt["steps"][1])==[2013767]
    assert nt["TodoParams[0].ToDoLocation[0]"]==10392620
    assert levels[10392620]==dict(Type=45,Object=2013767,Territory=1185)
    assert c.listener(nt,refs[Q+1][1],1,2013767)["slot"]==1
    assert not any(nt[f"QuestListenerParams[{j}].Listener"]==1048158 for j in range(64))
    assert tc["QuestListenerParams[53].ConditionBool"] and not tc["QuestListenerParams[53].AcceptBool"]
    nops=c.callbacks.instructions(nreg["OnScene00001"])
    assert nops[74:82]==[
        ("SELF",7,0,"BindCharacter"),("GETTABLE",9,0,"BIND_ACTOR_01"),("CALL",7,3,2),
        ("SELF",8,0,"BindCharacter"),("GETTABLE",10,0,"BIND_ACTOR_02"),("CALL",8,3,2),
        ("SELF",9,0,"CreateCharacter"),("GETTABLE",11,0,"LOC_ACTOR_01")]
    assert ntab["LOC_ACTOR_01"]==1047302 and names[1047302]==names[1048158]
    assert all(k not in nreg["OnScene00001"].consts for k in ("YesNo","CancelEventScene"))
    laterBinds=[]
    for j,(npc,stage,slot) in enumerate([(1048159,0,0),(1048161,1,2)]):
        level=ntab[f"BIND_ACTOR_0{j+1}"]
        assert level==cohorts[56][1-j]["level"] and levels[level]["Object"]==npc
        assert c.listener(nt,refs[Q+1][1],stage,npc)["slot"]==slot
        laterBinds.append(dict(npc=npc,level=level,zone=1207,pc=74+3*j,listenerStage=stage,slot=slot))
    follow=dict(quest=70482,name=nxt["name"],previous=70481,minLevel=99,category=142,
        actor=1048158,level=10412238,zone=1207,offerScene=0,offerPC=3,acceptScene=1,acceptPC=1590,
        bindings=laterBinds,localActor=1047302,slot=None,callbacks=actor(nreg,ntab,0,"ACTOR0"),firstAction=dict(stage=1,type=45,object=2013767,
        level=10392620,zone=1185,slot=1),source=nproof)
    return dict(quest=Q,source=proof,steps=proposal,sceneBindings=cohorts,table=table,
        entrances=entrance,firstUnlock=dict(scene=6,openPC=869,image=1253,content=93),
        secondUnlock=dict(movieScene=18,cutscenes=[3375,3376,3377],scene=19,openPC=17,image=1260,content=20096),
        inspect=dict(sameActorPreviousSlot=41,previousPC=383,investigateSlot=42,actionCandidate=16,
            reentrySlot=43,reentryNpc=1048145,duplicateTextRows=[103,109],promptScenes=[42,44],
            emptyScene=43,mainCandidate=45,createdActor=1051089,createPC=190,musicUntilWarpPC=3797,
            popRangeCandidate=10494572,stageChange="OPEN",actionDispatch="OPEN"),
        finish=dict(scene=56,pc=55,successPC=61,returnPC=65,gil=8711,expFactor=400,choices=quote["optional"]),
        nextQuest=follow,automaticNextAccept=False,seqZero="OPEN",serverSceneSelection="OPEN")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode("utf8"))
    print(Q,[(r["stage"],r["scene"]) for r in result["steps"]],
          [v["slot"] for v in result["sceneBindings"][45]],len(result["finish"]["choices"]),
          result["nextQuest"]["quest"],result["nextQuest"]["firstAction"])
