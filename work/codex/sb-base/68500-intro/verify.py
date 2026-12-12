"""Verify two offers, two underwater points and a distinct duty entry. Never execute client bytecode."""
from hashlib import sha256
from pathlib import Path
import gzip
import importlib.util
import json
import math
import struct
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
Q=68500
sys.dont_write_bytecode=True


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


rc=module("receiver",HAND/"duty-receivers/verify.py")
local=module("local",WORK/"hw-base/multi-talk-placements/collect.py")
post=module("post",HAND/"duty-post-talk/collect_post.py")
c=rc.c
u=c.src
read=c.read
tc=c.terms.rows
xyz=lambda v:[v[k] for k in "XYZ"]


from exdio import Exh,load_page,read_col

# LGB placement -> object, layer, byte offset. 6949760 is a handler, not a native Level row.
EXPECTED={621:{6949760:(1023048,134066,25836),7074910:(1024134,137018,58088),
        7074911:(1024135,137018,58176),7074913:(2009052,137018,58264),7074916:(2009053,137018,58332),
        7074927:(2009054,137018,58720),10079265:(1045946,137018,58788),
        7074633:(1024103,136997,59008),7074634:(1024104,136997,59096)}}
MARKERS={7074917,7074918}


def placements(levels):
    files={}
    result={}
    for area,t in tc("TerritoryType",["Bg"],set(EXPECTED)).items():
        base="bg/"+t["Bg"]
        lvb,_=local.archives.read(base+".lvb")
        num=local.u32
        assert lvb[:4]==b"LVB1" and lvb[12:16]==b"SCN1"
        header=20+num(lvb,32)
        first=header+num(lvb,header)
        sets={num(lvb,first+28*i+4):num(lvb,first+28*i+16) for i in range(num(lvb,header+4))}
        expected=EXPECTED[area]
        include=127487
        assert sets[include]==area
        layout=base.rsplit("/",1)[0]+"/planevent.lgb"
        table=20+num(lvb,40)
        assert layout in [local.cstr(lvb,table+num(lvb,table+4*i)) for i in range(num(lvb,44))]
        buf,_=local.archives.read(layout)
        original="raw/lgb/ex2/020201/97e32730_0_00004b123200.lgb"
        assert buf==(c.branch.ARCHIVE/original).read_bytes()
        files[area]=dict(layout=layout,archive=original,lvbSha256=sha256(lvb).hexdigest(),lgbSha256=sha256(buf).hexdigest())
        group,=local.parse(buf,True)["groups"]
        for layer in group["layers"]:
            for v in layer.get("objects",[]):
                k=v["id"]
                assert k not in MARKERS
                if k not in expected:
                    assert v["type"]!=45 or v["next4"] not in (2009052,2009053,2009054)
                    continue
                assert k not in result
                pos=v["at"]
                ref=layer["at"]+num(buf,layer["at"]+20)
                assert struct.unpack_from("<4I",buf,ref)==(1,12,1,include)
                obj,lid,at=expected[k]
                kind=45 if 2009052<=obj<=2009054 else 8
                assert (num(buf,pos),num(buf,pos+4),num(buf,pos+48))==(kind,k,obj)
                assert layer["id"]==lid and pos==at
                assert layer["name"]=={134066:"QST_ENPC_002_HANDLER",137018:"QST_StmBdb103_001",136997:"QST_StmBdb104"}[lid]
                vector=struct.unpack_from("<3f",buf,pos+12)
                if k==6949760:
                    assert k not in levels
                else:
                    assert [levels[k][x] for x in ("Type","Object","Territory")]==[kind,obj,area]
                    assert math.dist(vector,xyz(levels[k]))<.001
                result[k]=dict(object=obj,area=area,kind=kind,level=k if k in levels else None,position=vector,offset=pos,layer=lid,
                               layerName=layer["name"],layerSet=include)
    assert result.keys()==set(EXPECTED[621])
    return dict(files=files,placements=result)


def journal():
    sheet="quest/029/StmBdb103_02964"
    h=Exh(sheet)
    texts={}
    references={}
    for page,_ in h.pages:
        for i,_,_,_,body in load_page(sheet,page)[3]:
            if i not in (1,2,3,4,24,25,26,27):continue
            assert read_col(h,body,0).endswith(f"_TODO_{i-24:02}" if i>=24 else f"_SEQ_{i:02}")
            texts[i]=read_col(h,body,1)
            start=h.dsz+struct.unpack_from(">I",body,h.cols[1][1])[0]
            data=body[start:body.index(0,start)]
            for obj in (2009052,2009053,2009054):
                token=bytes.fromhex("02280cff05454f626af6")+obj.to_bytes(3,"big")+b"\x01\x03"
                if token in data:
                    assert data.count(token)==1 and i not in references
                    references[i]=dict(offset=data.index(token),object=obj)
    assert {i:r["object"] for i,r in references.items()}=={2:2009052,25:2009052,3:2009054,26:2009054}
    assert "阿爾菲諾" in texts[24] and "潛入鹽湖" in texts[2] and "張望" in texts[25] and "調查" in texts[26]
    assert "通道" in texts[3] and "石門" in texts[4] and "斯卡拉遺跡" in texts[27]
    return dict(sheet=sheet,objectOffsets=references,todo=[24,25,26,27])


def calls(ops,name):
    return [i for i,x in enumerate(ops) if x[0]=="SELF" and x[3]==name]


def callbacks(k,info,ref,tab,seqs,receiver):
    raw=(c.branch.ARCHIVE/info["raw"]).resolve()
    assert (c.branch.ARCHIVE/"raw/luac").resolve() in raw.parents
    data=raw.read_bytes()
    digest=sha256(data).hexdigest()
    assert digest==info["sha256"] and digest in ref["callback_source_hashes"]
    fs={f.path:f for f in u.iter_protos(u.parse(data))}
    reg={}
    for fn in fs.values():
        ops=u.instructions(fn)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[1]==0 and b[3]==a[1]:
                if b[2] in ("IsAcceptEvent","IsAnnounce") or str(b[2]).startswith("OnScene"):
                    assert b[2] not in reg
                    reg[b[2]]=fs[f"{fn.path}.{a[2]}"]
    gates={}
    assert "SEQ_0" not in tab
    for key in ("IsAcceptEvent","IsAnnounce"):
        fn=reg[key]
        start=post.branch(fn,0,"ACTOR0",seqs,tab)
        assert (start["pc"],start["actorPC"],start["prior"])==(5,8,{})
        gates[key]=dict(issuer=start)
        if k==Q:
            gate=post.branch(fn,1,"ACTOR2",seqs,tab)
            assert (gate["pc"],gate["actorPC"],gate["prior"])==(35,38,{"SEQ_0":5})
            ops=u.instructions(fn)
            end=len(ops)-3
            accept=key=="IsAcceptEvent"
            assert c.old.selector(ops,59,3)==("ACTOR3",end)
            assert ops[62:64]==[("LOADBOOL",7,int(accept),0),("RETURN",7,2,0)]
            # Walk every equality branch, not just the constants used in the file.
            labels={}
            pc=5
            while pair:=c.old.selector(ops,pc,6):
                name,after=pair
                assert pc<after<=end and name not in labels
                labels[name]=pc
                pc=after
            assert pc==end and ops[end:]==c.old.FALSE_END
            assert labels=={"SEQ_0":5,"SEQ_1":35,"SEQ_4":65,"SEQ_5":74,"SEQ_FINISH":101 if accept else 83}
            assert not {"SEQ_2","SEQ_3","EOBJECT0","EOBJECT1"}&set(fn.consts)
            assert rc.endpoint(fn,seqs,tab,"ACTOR0")==receiver["events"][key]
            gates[key].update(first=gate,selectorPC=labels,missing=[2,3])
    scenes={int(n[7:]):u.instructions(f) for n,f in reg.items() if n.startswith("OnScene")}
    pc=3
    assert [(n,i) for n,ops in scenes.items() for i in calls(ops,"QuestOffer")]==[(0,pc)]
    assert scenes[0][pc:pc+11]==[
        ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
        ("TEST",3,0,0),("JMP",0,pc+9,0),("LOADK",3,1,0),("RETURN",3,2,0),
        ("JMP",0,pc+11,0),("LOADK",3,0,0),("RETURN",3,2,0)]
    (scene,accepted),=[(n,i) for n,ops in scenes.items() for i in calls(ops,"QuestAccepted")]
    assert scene==1
    slot=scenes[1][accepted][1]
    assert scenes[1][accepted:accepted+2]==[("SELF",slot,0,"QuestAccepted"),("CALL",slot,2,1)]
    binds=calls(scenes[1],"BindCharacter")
    evidence=dict(raw=info["raw"],sha256=digest,gates=gates,offerPC=pc,acceptedPC=accepted,bindPCs=binds)
    def arguments(n,method,labels):
        ops=scenes[n]
        pcs=calls(ops,method)
        assert len(pcs)==len(labels)
        for i,keys in zip(pcs,labels):
            r=ops[i][1]
            assert ops[i][2]==0
            assert ops[i+1:i+1+len(keys)]==[("GETTABLE",r+2+j,0,s) for j,s in enumerate(keys)]
            assert ops[i+1+len(keys)]==("CALL",r,2+len(keys),2 if method in ("CreateCharacter","BindCharacter") else 1)
        return pcs
    assert not calls(scenes[1],"CreateCharacter")
    assert tab["BIND_ACTOR_90"]==10079265
    if k==Q:
        assert not any({"EVENTACTION0","EVENTACTION1"}&set(f.consts) for f in fs.values())
        assert tab["BIND_ACTOR_01"]==7074633 and tab["LOC_ACTOR_02"]==1019537
        assert arguments(1,"BindCharacter",[["BIND_ACTOR_01"]])==[0]
        assert not calls(scenes[3],"BindCharacter")
        create=calls(scenes[3],"CreateCharacter")
        assert len(create)==2
        for p,distance in zip(create,(.3476868,0)):
            a=scenes[3]
            assert a[p:p+4]==[("SELF",7,0,"CreateCharacter"),("GETTABLE",9,0,"LOC_ACTOR_02"),
                              ("MOVE",10,2,0),("GETTABLE",11,0,"ARRANGE_TYPE_BASE_FRONT")]
            assert a[p+4][:2]==("LOADK",12) and abs(a[p+4][2]-distance)<1e-6 and a[p+5]==("CALL",7,6,2)
        doc=read(u.ROOT/"data/story/scenes/68500.json")
        speech,=[s["steps"] for s in doc["scenes"] if s["scene"]==3]
        for speaker,name,count in (("target","ALPHINAUD",7),("$4 (LOC_ACTOR_02)","ARENVALD",2)):
            keys=[s["textKey"] for s in speech if s["method"]=="Talk" and s["actor"]==speaker]
            assert len(keys)==count and all("_"+name+"_" in t and t in reg["OnScene00003"].consts for t in keys)
        assert scenes[5]==scenes[7]==[("RETURN",0,1,0)]
        textrows={r[1]:r for r in read(c.branch.ARCHIVE/"tables/quest/029/StmBdb103_02964.json")["rows"]}
        messages={}
        for n,word,j in [(6,"通道",30),(8,"石門",40)]:
            token=f"TEXT_STMBDB103_02964_SYSTEM_000_{j:03}"
            assert token in reg[f"OnScene{n:05}"].consts and word in textrows[token][2]
            assert calls(scenes[n],"SystemTalk")==[0]
            messages[n]=textrows[token][0]
        assert arguments(8,"ScreenImage",[["SCREENIMAGE_01"]])==[61]
        assert arguments(8,"LogMessageContentOpen",[["INSTANCEDUNGEON0"]])==[67]
        play,=arguments(9,"PlayCutScene",[["NCUT_EVENT_STMBDB103_01"]])
        assert calls(scenes[9],"BeginCutScene")[0]<play<calls(scenes[9],"EndCutScene")[0]
        assert arguments(10,"BindCharacter",[["BIND_ACTOR_01"],["BIND_ACTOR_90"]])==[0,3]
        assert scenes[10][6]==("SELF",5,4,"LookAt")
        prior,=[x for x in read(HAND/"duty-open-messages/verified.json")["rows"] if x["quest"]==Q]
        assert prior["sha256"]==digest and prior["message"]["scene"]==8 and prior["message"]["displayCfc"]==279
        assert [tab[n] for n in ("NCUT_EVENT_STMBDB103_01","SCREENIMAGE_01","INSTANCEDUNGEON0","EVENTACTION0","EVENTACTION1")]==[1619,544,58,50,32]
        _,detail=rc.script(data)
        assert all(receiver[x]==y for x,y in detail.items()) and receiver["sha256"]==digest
        assert (detail["scene"],detail["rewardPC"],detail["completePC"],detail["skipPC"])==(10,158,164,166)
        evidence.update(talkScene=3,createPCs=create,createdNpc=1019537,emptyScenes=[5,7],messageTextRows=messages,
                        contentHintScene=8,content=58,image=544,returnSceneCandidate=9,playPC=play,reward=detail)
    else:
        assert tab["BIND_ACTOR_0"]==7074634
        assert arguments(1,"BindCharacter",[["BIND_ACTOR_0"],["BIND_ACTOR_90"]])==[0,3]
        assert any(x[0]=="SELF" and x[2:]==(4,"LookAt") for x in scenes[1][:accepted])
    return evidence


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_OFFER"]==0 and seqs["SEQ_1"]==1 and seqs["SEQ_2"]==2
    assert not any(r["Column0"]=="SEQ_0" for r in u.native("EventSystemDefine",None).values())
    assert not any(r[2]=="SEQ_0" for r in read(c.branch.ARCHIVE/"tables/QuestDefineClient.json")["rows"])
    wanted={Q:(1024104,7074634,621),Q+1:(1024103,7074633,621)}
    quests=u.native("Quest",set(wanted))
    keys=(set(EXPECTED[621])-{6949760})|MARKERS|{7074930,7074921,7074920}
    levels=u.native("Level",keys,{"Type","Object","Territory","X","Y","Z","Radius"})
    layout=placements(levels)
    unique={}
    for lid,(kind,obj) in rc.scan("Level",[5,6]):
        assert lid!=6949760 and (kind,obj)!=(8,1023048)
        if kind==45 and obj in (2009052,2009053,2009054):
            assert obj not in unique
            unique[obj]=lid
    assert unique=={2009052:7074913,2009053:7074916,2009054:7074927}
    distances={}
    for key in sorted(MARKERS):
        marker=levels[key]
        assert [marker[k] for k in ("Type","Object","Territory","Radius")]==[51,0,621,203]
        distances[key]={k:math.dist(xyz(marker),xyz(levels[k])) for k in unique.values()}
        assert all(0<v<marker["Radius"] for v in distances[key].values())
    assert min(distances[7074918],key=distances[7074918].get)==7074916
    data=tc("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],{1023048,1024103,1024104,1024134,1024135,1045946})
    handlers={k:sorted(i for i in row.values() if i) for k,row in data.items()}
    assert handlers[1024103]==handlers[1024104]==[Q-1,Q,Q+1]
    assert handlers[1024134]==handlers[1024135]==[Q]
    assert handlers[1023048]==[131259,1704004] and handlers[1045946]==[721702,1704171]
    source,=[x for x in read(HAND/"remaining-intros/verified.json")["quests"] if x["quest"]==Q]
    assert [(x["markers"][0]["id"],x["matched"]) for x in source["stages"]]==[(7074910,[7074910]),(7074917,[]),(7074918,[])]
    receiver,=[r for r in read(HAND/"duty-receivers/verified.json")["rows"] if r["quest"]==Q]
    assert receiver["definitionHash"]==source["start"]["definitionHash"]
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as f:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(f,1) if (r:=json.loads(s))["quest_id"] in wanted}
    index=read(HAND/"objective-args/sources.json")
    issuers=[]
    for k,(npc,level,area) in wanted.items():
        line,ref=refs[k]
        assert line==k-65535 and ref["official_server_progression_verified"] is False
        offer,=[s for s in ref["steps"] if s["sequence"]==0 and s["interaction"]=="AcceptQuest"]
        assert offer["remaining_consumers"][0]["actor_id"]==npc
        q=quests[k]
        tab=u.params(q,"QuestParams",50,"ScriptArg")
        assert [q[key] for key in ("IssuerStart","IssuerLocation","PreviousQuestJoin","PreviousQuest[0]",
            "PreviousQuest[1]","PreviousQuest[2]","ClassJobLevel[0]","ClassJobCategory0")]==[npc,level,1,k-1,0,0,70,142]
        old=source["start" if k==Q else "next"]
        assert old["previous"]==[k-1] and old["actor"]==npc and old["level"]==level and old["zone"]==area
        assert tab["ACTOR0"]==npc
        rows=[q[f"QuestListenerParams[{i}].Listener"] for i in range(64)]
        assert 1023048 not in rows and 1045946 not in rows
        assert [i for i,x in enumerate(rows) if x==npc]==([7] if k==Q else [])
        assert [i for i,x in enumerate(rows) if x and q[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0]==[0]
        proof=callbacks(k,index[str(k)],ref,tab,seqs,receiver)
        helper=1024103 if k==Q else 1024104
        entry=c.listener(q,ref,0,helper)
        assert tab["ACTOR1"]==helper and entry["slot"]==0 and entry["condition"]
        bound=[dict(npc=helper,level=7074633 if k==Q else 7074634,slot=0)]
        if k==Q+1:bound.append(dict(npc=1045946,level=10079265,slot=None))
        issuers.append(dict(quest=k,npc=npc,level=level,area=area,prev=k-1,minimum=70,category=142,slot=None,
                            offerScene=0,acceptedScene=1,bound=bound,callbacks=proof,r10Line=line,
                            definitionHash=old["definitionHash"]))
    q=quests[Q]
    ref=refs[Q][1]
    tab=u.params(q,"QuestParams",50,"ScriptArg")
    assert [tab[k] for k in ("ACTOR2","ACTOR3","EOBJECT0","EOBJECT1","POPRANGE0","TERRITORYTYPE0")]==[
        1024134,1024135,2009052,2009054,7074920,621]
    marks=[(q[f"TodoParams[{j}].ToDoCompleteSeq"],q[f"TodoParams[{j}].ToDoLocation[0]"]) for j in range(6)]
    assert marks==[(1,7074910),(2,7074917),(3,7074918),(4,7074930),(5,7074921),(255,7074634)]
    assert [(levels[x]["Type"],levels[x]["Territory"]) for x in (7074930,7074921,7074920)]==[(51,1172),(51,621),(40,621)]
    events={}
    for stage,obj,slot in [(1,1024134,1),(1,1024135,2),(2,2009052,3),(3,2009054,4),(4,5010000,5),
                           (5,5020000,6),(255,1024104,7),(255,1024103,8)]:
        entry=c.listener(q,ref,stage,obj)
        assert entry["slot"]==slot
        visible=q[f"QuestListenerParams[{slot}].VisibleBool"]
        if slot in (3,4):
            assert not any((entry["condition"],entry["accept"],visible))
            assert not any(q[f"QuestListenerParams[{slot}].{key}Bool"] for key in ("Announce","CanTarget","Qualified"))
        events[slot]=dict(stage=stage,object=obj,visible=visible,**entry)
    actions=u.native("EventAction",{50,32})
    assert (actions[50]["Column0"],actions[32]["Column0"])==("張望","實行")
    assert u.native("Cutscene",{1619})[1619]["Column0"]=="ex2/stmbdb/stmbdb10310/stmbdb10310"
    assert [v["Column0"] for _,v in sorted(u.native("EObjName",set(unique)).items())]==["指定地點","進入點","指定地點"]
    objects=u.native("EObj",set(unique))
    assert [objects[k]["Column9"] for k in sorted(unique)]==[Q,853726,Q]
    assert [(s["sequence"],s["remaining_consumers"][0]["actor_id"]) for s in ref["steps"] if s["interaction"]=="Interact"]==[
        (1,1023048),(1,1024134),(2,2009052),(3,2009054)]
    handler=[s for s in ref["steps"] if s["sequence"]==1][0]
    assert any(z["field"]=="TargetTerritoryId" and z["value"]==621 for z in handler["remaining_consumers"])
    for s in ref["steps"]:
        if s["interaction"]=="Interact" and s["sequence"] in (2,3):
            assert "actual scene number" in s["remaining_consumers"][0]["needs"]
    dive,=[s["remaining_consumers"][0]["known_step_fields"] for s in ref["steps"] if s["sequence"]==2 and s["interaction"]=="Dive"]
    assert dive["TerritoryId"]==621
    duty,=[s["remaining_consumers"][0]["known_step_fields"] for s in ref["steps"] if s["sequence"]==4 and s["interaction"]=="Duty"]
    assert duty["TerritoryId"]==621 and duty["DutyOptions"]["ContentFinderConditionId"]==279
    chain,=[r for r in read(HAND/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==Q]
    fields=["stage","slot","eobj","level","handler","guide","zone","instanceZone","cfc","content"]
    assert [chain[x] for x in fields]==[4,5,2009053,7074916,853726,1900698,621,1172,279,58]
    assert q["TargetEnd"]==receiver["npc"]==1024104 and receiver["level"]==7074634 and receiver["slot"]==7
    assert q["GilReward"]==receiver["gil"]==4325 and q["OtherReward"]==receiver["extra"]==0
    assert receiver["mandatoryCount"]==receiver["optionalCount"]==0
    report=dict(issuers=issuers,layout=layout,handlers=handlers,markers=marks,journal=journal(),listeners=events,
        talk=dict(npc=1024134,level=7074910,area=621,slot=1,sceneCandidate=3,createdActor=1019537),
        submerged=[dict(stage=2,eobj=2009052,level=7074913,slot=3,marker=7074917,actionParam=50,sceneCandidate=6),
                   dict(stage=3,eobj=2009054,level=7074927,slot=4,marker=7074918,actionParam=32,sceneCandidate=8)],
        radius=203,markerDistances=distances,duty={x:chain[x] for x in fields},
        report=dict(npc=1024104,level=7074634,slot=7,scene=10,binds=[
            dict(npc=1024103,level=7074633,slot=8),dict(npc=1045946,level=10079265,slot=None)]),
        open=["SEQ_0","active-placement","eligibility","dive-point","stage-2-3-acceptance","action-success",
              "scene-dispatch","scene-success","progression"],live=False,registered=False)
    (HERE/"verified.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    print(Q,[r["callbacks"]["acceptedPC"] for r in issuers],unique,report["journal"],distances,report["open"])


if __name__=="__main__":
    main()
