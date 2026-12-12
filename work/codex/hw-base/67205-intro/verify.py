"""67205 actor changes, conditional prompts and 67692. Static data, no service or game execution."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=67205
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


A,B=67205,67692
spec=importlib.util.spec_from_file_location("receivers",H/"duty-receivers/verify.py")
rc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


from math import dist


def extract():
    prior=read(HERE.parent/"67205-route/verified.json")
    defs={q["questId"]:q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
          for q in links.added_json(fp)["quests"] if q["questId"] in (A,B)}
    tc=u.native("Quest",{A,B})
    meta=read(H/"objective-args/sources.json")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as stream:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(stream,1) if (r:=json.loads(s))["quest_id"] in tc}
    places={5867844,5867850,5889758,5932940,5963443,5872357,5868100,5941509,5912493,5912494,
            5820725,6080405,5853051,6080492,5859640,5886373,5963435,5886375,10145718}
    levels=u.native("Level",places|{p["level"] for p in prior["points"]},{"Type","Object","Territory","X","Y","Z"})
    def check(lid,base,zone,kind=8):
        row=levels[lid]
        assert (row["Object"],row["Territory"],row["Type"])==(base,zone,kind)
    sources={}
    tables={}
    scripts={}
    code={}
    texts={}
    for q,prev,issuer,location,start,receiver,end,finish,slot,key,accepted,reward in [
        (A,67204,1012848,5867844,402,1012857,5912493,433,18,"ACTOR4",48,19),
        (B,A,1012857,5912493,433,1015978,6080405,418,17,"ACTOR4",365,20)]:
        t,d=tc[q],defs[q]
        assert not d["enabled"] and t["Expansion"]==1 and t["ClassJobLevel[0]"]==d["level"]==60
        assert t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142 and t["PreviousQuestJoin"]==1
        assert [t[f"PreviousQuest[{i}]"] for i in range(3)]==[prev,0,0] and d["requirements"]["previous"]==[prev]
        assert (t["IssuerStart"],t["IssuerLocation"],t["TargetEnd"])==(issuer,location,receiver)
        assert links.targets(d["steps"][0])==[issuer] and links.targets(d["steps"][-1])==[receiver]
        assert t["GilReward"]==d["rewards"]["gil"]==(10000 if q==A else 745)
        check(location,issuer,start)
        check(end,receiver,finish)
        tab=tables[q]=u.params(t,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==issuer and tab[key]==receiver
        assert all(t[f"QuestListenerParams[{i}].ActorSpawnSeq"]!=0 for i in range(64) if t[f"QuestListenerParams[{i}].Listener"])
        line,ref=refs[q]
        assert not ref["official_server_progression_verified"] and c.listener(t,ref,255,receiver)["slot"]==slot
        for s,npc,action in [(0,issuer,"AcceptQuest"),(255,receiver,"CompleteQuest")]:
            assert any(step["sequence"]==s and step["interaction"]==action and
                       any(x.get("actor_id")==npc for x in step["remaining_consumers"]) for step in ref["steps"])
        src=meta[str(q)]
        path=(ARCH/src["raw"]).resolve()
        assert (ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        _,trace=links.functions(d,src)
        texts[q]={k:v for i,k,v in read(ARCH/trace["textTable"])["rows"]}
        fs=scripts[q]=registered(raw)
        ops=code[q]={k:u.instructions(v) for k,v in fs.items()}
        paths={}
        for name in ("IsAcceptEvent","IsAnnounce"):
            a=ops[name]
            assert a[:5]==c.old.HEADER and a[-3:]==c.old.FALSE_END
            pc=5
            chain=[]
            while pc<len(a)-3:
                label,nxt=c.old.selector(a,pc,6)
                assert label not in tab and pc<nxt<=len(a)-3 and seqs[label]!=0
                chain.append([pc,seqs[label],nxt])
                pc=nxt
            if q==A:
                assert chain==prior["paths"][name] and 2 not in {v[1] for v in chain}
            else:
                assert [v[1] for v in chain]==[1,2,3,255]
            paths[name]=dict(selectors=chain,defaultFalsePC=pc,finish=rc.endpoint(fs[name],seqs,tab,key))
        assert ops["OnScene00000"][3:14]==[
            ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
            ("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,14,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        assert ops["OnScene00001"][accepted][3]=="QuestAccepted"
        assert [k for k,f in fs.items() if "YesNo" in f.consts]==["OnScene00015" if q==A else "OnScene00002"]
        assert not any("CreateCharacter" in f.consts for f in fs.values())
        _,result=rc.script(raw)
        assert result["scene"]==reward
        sources[q]=dict(raw=src["raw"],sha256=src["sha256"],r10Line=line,issuer=issuer,level=location,
                        acceptedPC=accepted,receiver=receiver,end=end,slot=slot,reward=result,branches=paths)
        if q==A:
            assert src["sha256"]==prior["sha256"]
            _,pairs=c.director(raw,tab,seqs)
            assert [(s,v["content"]) for s,v in pairs.items()]==[(3,38),(5,20035)]
    names={r[0]:r[1] for r in read(ARCH/"tables/ENpcResident.json")["rows"]}
    assert {names[n] for n in [1012848,1012850,1013604]}=={"導航系統"}
    assert names[1012858]==names[1012326]=="塔塔露"
    assert names[1012857]==names[1015979]=="阿爾菲諾"
    actors=[]
    for q,n,key,lid,npc,area in [(A,19,"LOC_ACTOR0",5912494,1012858,433),(B,1,"LOC_ACTOR0",5912494,1012858,433),
                                 (B,6,"LOC_ACTOR1",6080492,1015979,418),(B,13,"LOC_ACTOR2",5859640,1013128,418)]:
        a=code[q][f"OnScene{n:05d}"]
        assert a[:3]==[("SELF",3,0,"BindCharacter"),("GETTABLE",5,0,key),("CALL",3,3,2)]
        assert tables[q][key]==lid
        check(lid,npc,area)
        actors.append([q,n,key,lid,npc])
    return dict(quests=sources,actors=actors,
                intro=intro(prior,tc[A],tables[A],code[A],refs[A][1],texts[A],levels,check),
                travel=travel(tc[A],tables[A],code[A],refs[A][1],texts[A],check),
                next=follow(tc[B],tables[B],scripts[B],code[B],refs[B][1],texts[B],seqs,check),
                dispatch="OPEN",enabled=False)


def intro(previous,t,tab,ops,ref,text,levels,check):
    assert c.listener(t,ref,1,1012850)["slot"]==0 and c.listener(t,ref,2,1012850)["slot"]==8
    assert c.listener(t,ref,1,2006358)["slot"]==7
    assert all(not t[f"QuestListenerParams[8].{key}"] for key in ("VisibleBool","ConditionBool"))
    check(5867850,1012850,402)
    check(5889758,1013604,402)
    check(5932940,2006358,402,45)
    check(5872357,0,402,51)
    def pos(i):
        return [levels[i][k] for k in "XYZ"]
    gaps={i:round(dist(pos(5867850),pos(i)),6) for i in [5867844,5889758,5932940]}
    assert gaps[5867844]>250 and gaps[5889758]<0.0001 and gaps[5932940]<0.05
    assert t["TodoParams[0].ToDoQty"]==6 and len(previous["points"])==6
    for v in previous["points"]:
        j=v["slot"]
        assert t[f"QuestListenerParams[{j}].ConditionValue"]==tab[f"ENEMY{j-1}"]==v["level"]
        assert t[f"QuestListenerParams[{j}].Listener"]==v["base"]
        check(v["level"],v["base"],402,9)
    combat,=[s for s in ref["steps"] if s["sequence"]==1 and s["interaction"]=="Combat"]
    assert set(combat["remaining_consumers"][0]["enemy_ids"])=={v["base"] for v in previous["points"]}
    assert combat["remaining_consumers"][1]["value"]=="AfterInteraction"
    a=ops["OnScene00002"]
    b=ops["OnScene00003"]
    assert all(ops[f"OnScene{n:05d}"]==b for n in range(3,9))
    for scene in (a,b):
        assert scene[:5]==[("SELF",3,0,"IsBattleNpcOwner"),("MOVE",5,1,0),("LOADBOOL",6,1,0),("CALL",3,4,2),("EQ",1,3,True)]
        assert scene[6:12]==[("SELF",3,0,"IsBattleNpcTriggerOwner"),("MOVE",5,1,0),("MOVE",6,2,0),
                            ("LOADBOOL",7,0,0),("CALL",3,5,2),("EQ",0,3,True)]
        assert scene[4][3] is True and scene[11][3] is True
    assert (a[5][2],a[12][2],a[16][2])==(13,17,35) and a[14][3]=="EVENT_NOT_TALK"
    assert a[26][2:4]==(2,"Talk") and "入侵者" in text[a[29][3]] and a[33][3]=="LOG_MSG_EVENT_POP_MESSAGE"
    assert (b[5][2],b[12][2],b[13][2])==(17,14,17) and b[15][3]=="LOG_MSG_EVENT_POP_MESSAGE"
    assert ops["OnScene00009"]==[("RETURN",0,1,0)]
    a=ops["OnScene00010"]
    assert "入侵者已被排除" in text[a[65][3]] and "入口大門" in text[a[65][3]]
    assert [(i,x[2]) for i,x in enumerate(a) if x[0]=="SELF" and x[3]=="Talk"]==[(i,2) for i in (62,68,104,110,116)]
    for key in ("IsAcceptEvent","IsAnnounce"):
        v=ops[key]
        assert v[8][3]=="ACTOR1" and v[11][3]=="GetQuestBitFlag8" and v[13]==("LOADK",10,1,0)
        assert v[99][3]=="EOBJECT0" and v[102][2]==int(key=="IsAcceptEvent")
    return dict(points=previous["points"],distanceFrom5867850=gaps,emptyScene=9,
                entryTalk=2,identicalScenes=list(range(3,9)),defeatSceneHint=10,stage2Gate="OPEN")


def travel(t,tab,ops,ref,text,check):
    entries=[e for e in read(H/"duty-dawn-bindings/verified.json")["chains"] if e["quest"]==A]
    assert sorted((e["cfc"],e["level"],e["eobj"],e["zone"],e["guide"]) for e in entries)==[
        (38,5868100,2005549,402,1900622),(90,5868100,2005549,402,1900627),(90,5941509,2005566,507,1900627)]
    for e in entries:
        check(e["level"],e["eobj"],e["zone"],45)
    returns=sorted([e for e in read(H/"duty-return/verified.json")["bindings"] if e["quest"]==A],
                   key=lambda e:e["sequence"])
    assert [(r["sequence"],r["instanceZone"],r["area"]["territory"],r["area"]["pc"]) for r in returns]==[
        (3,1110,507,123),(5,437,433,177)]
    for s,slot,base,lid,zone in [(3,9,5010000,5886373,1110),(4,11,5020000,5963435,507),
                                  (5,14,5010000,5886375,437),(6,16,5020000,10145718,433)]:
        assert c.listener(t,ref,s,base)["slot"]==slot and t[f"TodoParams[{s-1}].ToDoLocation[0]"]==lid
        check(lid,0,zone,51)
    for s,i in [(3,10),(4,12),(5,15),(6,17)]:
        assert c.listener(t,ref,s,1013604)["slot"]==i
    assert c.listener(t,ref,4,2006458)["slot"]==13
    check(5963443,2006458,402,45)
    eobjs=u.native("EObj",{2006358,2006458})
    assert eobjs[2006358]["Column9"]==eobjs[2006458]["Column9"]==A
    name,=[r[1] for r in read(ARCH/"tables/EObjName.json")["rows"] if r[0]==2006458]
    assert name=="移動到魔大陸中樞"
    a,b=ops["IsAcceptEvent"],ops["IsAnnounce"]
    assert a[153:159]==c.callbacks.plain("EOBJECT1",True,281,281)
    assert b[135:141]==[("GETTABLE",7,0,"EOBJECT1"),("EQ",0,3,7),("JMP",0,246,0),
                        ("LOADBOOL",7,1,0),("LOADBOOL",8,1,0),("RETURN",7,3,0)]
    prompt=ops["OnScene00015"]
    assert prompt[0][3]=="YesNo" and "魔大陸中樞" in text[prompt[1][3]]
    assert prompt[4][3]=="DEFAULT_NO" and prompt[6]==("RETURN",3,2,0)
    options=[step["remaining_consumers"][0]["known_step_fields"]["DutyOptions"] for step in ref["steps"]
             if step["interaction"]=="Duty"]
    assert [(o["ContentFinderConditionId"],o["Enabled"]) for o in options]==[(38,True),(90,False)]
    openings=[]
    for n,i,key,img,content in [(10,166,"LOC_SCREENIMAGE0",311,38),(13,10,"LOC_SCREENIMAGE_A",316,20035)]:
        s=ops[f"OnScene{n:05d}"]
        assert s[i][3]=="ScreenImage" and s[i+1][3]==key and tab[key]==img
        assert s[i+6][3]=="LogMessageContentOpen" and tab[s[i+7][3]]==content
        openings.append(dict(scene=n,image=img,content=content))
    assert all(ops[f"OnScene{n:05d}"]==ops["OnScene00011"] for n in (14,16,18))
    cuts=[]
    for n in (12,17):
        s=ops[f"OnScene{n:05d}"]
        cuts.extend([n,i,tab[s[i+1][3]]] for i,x in enumerate(s) if x[0]=="SELF" and x[3]=="PlayCutScene")
    assert [x[2] for x in cuts]==[902,977,904,905,906,907,860,910,908,909,970]
    assert ops["OnScene00017"][46:49]==[("SELF",3,0,"PlayStaffRoll"),("LOADK",5,2,0),("CALL",3,3,1)]
    return dict(entries=entries,returns=returns,openings=openings,cuts=cuts,staffRollPC=46,
                alternative=dict(scene=15,npc=2006458,zone=402,level=5963443,prompt=prompt[1][3],
                                 announce=[True,True],selection="OPEN"))


def follow(t,tab,fs,ops,ref,text,seqs,check):
    nextSteps=[]
    for s,key,npc,slot,lid in [(1,"ACTOR1",1011223,0,5820725),(2,"ACTOR4",1015978,3,6080405),
                               (3,"ACTOR2",1012326,10,5853051)]:
        assert tab[key]==npc and c.listener(t,ref,s,npc)["slot"]==slot
        check(lid,npc,418)
        assert t[f"TodoParams[{s-1}].ToDoLocation[0]"]==lid
        event,=[r for r in ref["steps"] if r["sequence"]==s and r["interaction"]=="Interact"]
        assert event["remaining_consumers"][0]["actor_id"]==npc
        gates={k:post.branch(fs[k],s,key,seqs,tab) for k in ("IsAcceptEvent","IsAnnounce")}
        nextSteps.append(dict(stage=s,actor=npc,slot=slot,level=lid,branches=gates))
    a=ops["OnScene00002"]
    assert a[15][3]=="YesNo" and "神殿騎士團總騎士長室" in text[a[16][3]] and a[19][3]=="DEFAULT_NO"
    assert a[21:26]==[("EQ",0,3,False),("JMP",0,25,0),("SELF",4,0,"CancelEventScene"),
                        ("CALL",4,2,1),("RETURN",0,1,0)] and a[21][3] is False
    choice,=[v for step in ref["steps"] if step["sequence"]==1 for v in step["remaining_consumers"]
             if v["field"]=="DialogueChoices"]
    assert choice["value"]==[dict(Prompt=a[16][3],Type="YesNo",Yes=True)]
    assert [tab[ops["OnScene00003"][i][3]] for i in (3,9,15)]==[1044,1045,1046]
    assert ops["OnScene00001"][367][3]=="WalkOut"
    options=[(t[f"OptionalItemReward[{i}]"],t[f"OptionalItemCountReward[{i}]"]) for i in range(4)]
    assert options==[(12844,1),(12848,1),(12852,1),(12857,1)]
    return dict(steps=nextSteps,prompt=a[16][3],scene=2,cancelPC=23,options=options)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(list(result["quests"]),result["intro"]["distanceFrom5867850"],result["travel"]["openings"],
          result["next"]["cancelPC"],result["dispatch"])
