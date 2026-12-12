"""Read the TC tables and registered callback instructions only. No game code is executed."""
from hashlib import sha256
import importlib.util
from pathlib import Path
import gzip
import json
import struct
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
H=WORK/"expansion-handoff"
A,B=69210,69211
NPC=1032451
LID=8227883


def module(name,path):
    s=importlib.util.spec_from_file_location(name,WORK/path)
    m=importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


x=module("sources","sb-base/68005-intro/verify.py")
local=module("placement","hw-base/multi-talk-placements/collect.py")
c,u,read=x.c,x.u,x.read
GATES=("IsAcceptEvent","IsAnnounce")


def placement(tab,t,ops,levels,r10):
    names={r[0]:r[1] for r in read(x.ARCH/"tables/ENpcResident.json")["rows"]}
    assert {names[n] for n in (1029566,1031727,1026568,NPC)}=={"阿爾菲諾"}
    assert tab["ACTOR10"]==NPC and tab["LOC_ACTOR_ALPHINAUD"]==1026568
    excluded=[]
    for stage,slot,a,npc,lid,zone,scene,pc in [(0,0,1,1029566,8153168,844,1,0),(1,5,6,1031727,8132063,813,6,6)]:
        sc=ops[f"OnScene{scene:05d}"]
        assert tab[f"ACTOR{a}"]==npc and x.c.listener(t,r10,stage,npc)["slot"]==slot
        assert sc[pc][3]=="BindCharacter" and tab[sc[pc+1][3]]==lid
        assert [levels[lid][k] for k in ("Type","Object","Territory")]==[8,npc,zone]
        excluded.append(dict(npc=npc,stage=stage,slot=slot,level=lid,zone=zone,scene=scene,pc=pc))
    assert not any(v[3] in {"LOC_ACTOR_ALPHINAUD","ACTOR10","POPRANGE0"} for ops1 in ops.values() for v in ops1)
    base=u.native("ENpcBase",{NPC})[NPC]
    assert (base["Column2"],base["Column3"])==(A,B)
    assert tab["POPRANGE0"]==8136667
    bg="bg/"+c.terms.rows("TerritoryType",["Bg"],{813})[813]["Bg"]
    path=bg.rsplit("/",1)[0]+"/planevent.lgb"
    lvb,_=local.archives.read(bg+".lvb")
    buf,_=local.archives.read(path)
    n=local.u32
    head=20+n(lvb,32)
    first=head+n(lvb,head)
    sets={n(lvb,first+28*i+4):n(lvb,first+28*i+16) for i in range(n(lvb,head+4))}
    assert sets[154372]==813
    table=20+n(lvb,40)
    assert path in [local.cstr(lvb,table+n(lvb,table+4*i)) for i in range(n(lvb,44))]
    found=[]
    for group in local.parse(buf,True)["groups"]:
        for layer in group["layers"]:
            for v in layer.get("objects",[]):
                if v["type"]==8 and n(buf,v["at"]+48)==NPC:assert v["id"]==LID
                if v["id"] not in (8136667,LID):continue
                at,kind=(81176,8) if v["id"]==LID else (80856,40)
                assert (v["at"],v["type"],layer["id"])==(at,kind,250494)
                ref=layer["at"]+n(buf,layer["at"]+20)
                assert struct.unpack_from("<4I",buf,ref)==(1,12,1,154372)
                if kind==8:assert n(buf,at+48)==NPC
                xyz=struct.unpack_from("<3f",buf,at+12)
                assert max(abs(levels[v["id"]][k]-z) for k,z in zip("XYZ",xyz))<0.01
                found.append(dict(level=v["id"],type=kind,offset=at,layer=250494))
    assert sorted(v["level"] for v in found)==[8136667,LID]
    return dict(file=path,sha256=sha256(buf).hexdigest(),objects=found,layerSet=154372,
                enpcColumns={"2":A,"3":B},earlierActors=excluded,otherLocalActor=1026568)


def callbacks(t,fs,ops,seqs,tab,r10):
    slots=[i for i in range(64) if t[f"QuestListenerParams[{i}].Listener"] and
           t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==255]
    assert slots==[15] and c.listener(t,r10,255,NPC)["slot"]==15
    prefix="QuestListenerParams[15]."
    assert not any(t[prefix+key] for key in ("Behavior","VisibleBool","ConditionBool","AnnounceBool",
                                               "AcceptBool","QualifiedBool","CanTargetBool"))
    previous=read(H/"final-dispatch/verified.json")
    row,=[r for r in previous["details"] if r["quest"]==A]
    assert A in previous["open"] and row["group"]=="fallthrough"
    assert [row[k] for k in ("receiver","level","zone","slot","actor")]==[NPC,LID,813,15,"ACTOR10"]
    for k,end in zip(GATES,(160,142)):
        a=ops[k]
        assert a[:5]==c.old.HEADER and a[end:]==c.old.FALSE_END
        assert not {"SEQ_FINISH","ACTOR10"}.intersection(fs[k].consts)
        pos=5
        labels=[]
        while pair:=c.old.selector(a,pos,6):
            label,pos=pair
            labels.append(label)
        assert labels==["SEQ_0","SEQ_1","SEQ_2","SEQ_3"] and pos==end
        assert [seqs[s] for s in labels[1:]]==[1,2,3]
        assert [tab[a[i][3]] for i in (8,29,35,41,47)]==[1032121,1029566,1029567,1032218,1032219]
        assert c.old.selector(a,134,6)==("SEQ_3",end)
        entry=x.rc.endpoint(fs[k],seqs,tab,"ACTOR10")
        assert entry["needsZero"] and entry["stagePC"] is None and entry["receiverPC"] is None
    assert [k for k,f in fs.items() if "SEQ_FINISH" in f.consts]==["GetGimmickState"]
    assert ops["GetGimmickState"][21:25]==[("GETTABLE",7,0,"SEQ_FINISH"),("EQ",0,4,7),
                                             ("JMP",0,24,0),("SELF",7,0,"IsBattleNpcTriggerOwner")]
    assert ops["IsTodoChecked"][43:47]==[("EQ",0,2,3),("JMP",0,47,0),("LOADBOOL",5,0,0),("RETURN",5,2,0)]
    assert ops["GetTodoArgs"][35]==("EQ",0,2,3) and ops["GetTodoArgs"][37][3]=="GetQuestUI8AL"
    return dict(npc=NPC,stage=255,slot=15,level=LID,area=813,acceptFalsePC=160,announceFalsePC=142,
                evidence="fallthrough",defaultDispatch="OPEN")


def before(t,ops,tab,r10):
    for stage,npc,slot in [(1,1031726,4),(2,5010000,9),(3,5020000,14)]:
        assert c.listener(t,r10,stage,npc)["slot"]==slot
    assert [t[f"TodoParams[{i}].ToDoLocation[0]"] for i in range(4)]==[8132062,8132178,8136666,LID]
    assert tab["TERRITORYTYPE0"]==813
    assert ops["IsAcceptEvent"][137:157]==[
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,160,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,158,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0"),
        ("EQ",0,7,8),("JMP",0,160,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,155,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0)]
    assert not any(s["sequence"]==3 for s in r10["steps"])
    sc=ops["OnScene00006"]
    assert sc[916][3]=="LogMessageContentOpen" and tab[sc[917][3]]==73
    role,=[v for v in read(H/"duty-objective-roles/verified.json")["rows"] if v["cfc"]==692]
    assert role["ic"]==73 and role["mode"]=="noTodo" and role["candidate"] is None
    movie=ops["OnScene00015"]
    assert tab["QST_CHK_00"]==68784 and tab["CUTSCENE0"]==2187
    assert movie[6:13]==[("LOADK",3,0,0),("SELF",4,1,"IsQuestCompleted"),("GETTABLE",6,0,"QST_CHK_00"),
                         ("CALL",4,3,2),("EQ",0,4,True),("JMP",0,13,0),("LOADK",3,1,0)]
    assert movie[15:20]==[("SELF",4,0,"PlayCutScene"),("GETTABLE",6,0,"CUTSCENE0"),("LOADNIL",7,7,0),
                          ("MOVE",8,3,0),("CALL",4,5,1)]
    return dict(cfc=692,content=73,instanceZone=884,slot=9,noTerminalObjective=True,
                returnZone=813,stage=3,returnSlot=14,range=8136666,bitClear=1,r10Step=False,
                sceneHint=15,movie=2187,parameterQuest=68784)


def rewards(t,d,raw,ops,scene):
    existing,=[r for r in read(H/"duty-receivers/verified.json")["open"] if r["quest"]==A]
    assert existing["reason"]=="no-finish-predicate" and existing["sha256"]==sha256(raw).hexdigest()
    _,paid=x.rc.script(raw)
    assert [paid[k] for k in ("scene","rewardPC","completePC","skipPC")]==[16,33,39,51]
    assert all(existing[k]==v for k,v in paid.items())
    sc=ops["OnScene00016"]
    assert not any(v[3] in ("BindCharacter","CreateCharacter","CancelEventScene","YesNo","Menu") for v in sc)
    assert [sc[i][3].split("_03674_")[1] for i in (15,24,30)]==[
        "ALPHINAUD_000_150","ALPHINAUD_100_150","ALPHINAUD_000_151"]
    assert [(i,v[2]) for i,v in enumerate(sc) if v[0]=="JMP"]==[(38,51)]
    assert sc[44:48]==[("SELF",5,0,"SystemTalk"),("GETTABLE",7,0,"TEXT_LUCKMG102_03674_SYSTEM_000_180"),
                       ("LOADBOOL",8,1,0),("CALL",5,4,1)]
    assert sc[51:54]==[("MOVE",5,3,0),("MOVE",6,4,0),("RETURN",5,3,0)]
    assert t["GilReward"]==d["rewards"]["gil"]==4800 and t["OtherReward"]==0
    assert all(not d["rewards"][k] for k in ("items","optionalItems","systemRewards"))
    assert scene["speakers"]["ALPHINAUD"]["basis"]=="R3 QuestReward scene -> quest target"
    steps,=[s["steps"] for s in scene["scenes"] if s["scene"]==16]
    assert [steps[i]["kind"] for i in (8,9,11)]==["quest_reward","quest_completed","system_talk"]
    assert [steps[i]["condition"] for i in (9,11)]==["ret#8","ret#8"]
    return dict(**paid,successOnlyHint="SYSTEM_000_180",methodPC=44,keyPC=45,gil=4800,
                speakerDerivedFromTarget=True,transaction="OPEN")


def next_quest(t,ops,tab,d):
    assert (t["IssuerStart"],t["IssuerLocation"],tab["ACTOR0"])==(NPC,LID,NPC)
    assert x.links.targets(d["steps"][0])==[NPC]
    assert not any(t[f"QuestListenerParams[{i}].Listener"]==NPC for i in range(64))
    for k in GATES:
        assert ops[k][5][3]=="SEQ_1" and not any(v[3] in ("SEQ_0","ACTOR0") for v in ops[k])
    assert ops["OnScene00000"][3][3]=="QuestOffer"
    sc=ops["OnScene00001"]
    assert [sc[i][3] for i in (27,35,41)]==["WalkOut","Transparency","QuestAccepted"]
    assert not any(v[3] in ("BindCharacter","CreateCharacter","Menu","CancelEventScene") for v in sc)
    return dict(issuer=NPC,level=LID,area=813,slot=None,firstEventStage=1,offerPC=3,acceptScene=1,
                walkOutPC=27,fadePC=35,acceptedPC=41,eligibility="OPEN")


def collect():
    defs={q["questId"]:q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
          for q in x.links.added_json(fp)["quests"] if q["questId"] in (A,B)}
    meta=read(H/"objective-args/sources.json")
    tc=u.native("Quest",{A,B})
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as fd:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(fd,1) if (r:=json.loads(s))["quest_id"] in tc}
    levels=u.native("Level",{8132062,8132063,8132178,8136666,8136667,8153168,LID},
                    {"Type","Object","Territory","X","Y","Z"})
    for lid,typeId,npc,zone in [(8132062,8,1031726,813),(8132178,51,0,884),(8136666,51,0,813),
                                 (8136667,40,0,813),(LID,8,NPC,813)]:
        assert [levels[lid][k] for k in ("Type","Object","Territory")]==[typeId,npc,zone]
    out={}
    for q in (A,B):
        t,d=tc[q],defs[q]
        assert not d["enabled"] and d["requirements"]["previous"]==[q-1]
        assert t["PreviousQuest[0]"]==q-1 and not t["PreviousQuest[1]"]
        assert t["ClassJobLevel[0]"]==d["level"]==80 and t["ClassJobCategory0"]==142
        src=meta[str(q)]
        path=(x.ARCH/src["raw"]).resolve()
        assert (x.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        line,ref=refs[q]
        assert line==q-65535 and not ref["official_server_progression_verified"]
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        assert any(r["sequence"]==(255 if q==A else 0) and r["interaction"]==("CompleteQuest" if q==A else "AcceptQuest")
                   and r["remaining_consumers"][0]["actor_id"]==NPC for r in ref["steps"])
        fs=x.registered(raw)
        ops={k:u.instructions(f) for k,f in fs.items()}
        tab=u.params(t,"QuestParams",50,"ScriptArg")
        rec=out[q]=dict(raw=src["raw"],sha256=src["sha256"],r10Line=line,previous=q-1)
        if q==A:
            assert t["TargetEnd"]==NPC
            assert [(r["seq"],r["type"]) for r in d["steps"]]==[
                (0,"accept"),(1,"talk"),(2,"unresolved"),(3,"unresolved"),(255,"report")]
            assert x.links.targets(d["steps"][-1])==[NPC] and d["steps"][-1]["areaRows"][0]["rows"]==[LID]
            rec["placement"]=placement(tab,t,ops,levels,ref)
            rec["callbacks"]=callbacks(t,fs,ops,seqs,tab,ref)
            rec["before"]=before(t,ops,tab,ref)
            rec["report"]=rewards(t,d,raw,ops,read(WORK.parents[1]/f"data/story/scenes/{q}.json"))
        else:
            rec["offer"]=next_quest(t,ops,tab,d)
    return dict(live=False,enabled=False,dispatch="OPEN",quests=out)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    data=collect()
    (HERE/"verified.json").write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())
    a=data["quests"][A]
    print(list(data["quests"]),a["callbacks"]["slot"],a["before"]["movie"],a["report"]["successOnlyHint"],
          data["quests"][B]["offer"]["acceptedPC"],data["dispatch"])
