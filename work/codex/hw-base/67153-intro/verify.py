"""Verify two offers, the wait point and a distinct duty entry. Never execute client bytecode."""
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
Q=67153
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

# Level id -> object, layer and file offset. The wait area and both move positions are not actor rows.
EXPECTED={
    398:{5915557:(2006201,116819,27756),5911058:(1014545,114560,34248),
         5857895:(1012657,114600,34448),5857899:(2005448,114600,34800),5857900:(2005449,114600,34868),
         5887960:(1013584,114600,34936),5899419:(1014104,114600,35024),5899423:(1014106,114600,35112),
         5899424:(1014105,114600,35200),5905908:(1014201,114600,35288)},
    400:{5857905:(1012661,114601,24376),5857906:(1012662,114601,24464),5857907:(1012663,114601,24552)}}
MARKERS={5857996,5905865,5901636}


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
        include={398:105220,400:105230}[area]
        assert sets[include]==area
        layout=base.rsplit("/",1)[0]+"/planevent.lgb"
        table=20+num(lvb,40)
        assert layout in [local.cstr(lvb,table+num(lvb,table+4*i)) for i in range(num(lvb,44))]
        buf,_=local.archives.read(layout)
        original="raw/lgb/ex1/020102/"+{398:"7435c037_0_00003c81ef80.lgb",400:"90f1c14a_0_00005b4d7000.lgb"}[area]
        assert buf==(c.branch.ARCHIVE/original).read_bytes()
        files[area]=dict(layout=layout,archive=original,lvbSha256=sha256(lvb).hexdigest(),lgbSha256=sha256(buf).hexdigest())
        group,=local.parse(buf,True)["groups"]
        for layer in group["layers"]:
            for v in layer.get("objects",[]):
                k=v["id"]
                assert k not in MARKERS
                if k not in expected:
                    assert v["type"]!=45 or v["next4"]!=2005448
                    continue
                assert k not in result
                pos=v["at"]
                ref=layer["at"]+num(buf,layer["at"]+20)
                assert struct.unpack_from("<4I",buf,ref)==(1,12,1,include)
                obj,lid,at=expected[k]
                assert (num(buf,pos),num(buf,pos+4),num(buf,pos+48))==(levels[k]["Type"],k,obj)
                assert levels[k]["Object"]==obj and levels[k]["Territory"]==area
                assert layer["id"]==lid and pos==at
                if lid in (114600,114601):
                    assert layer["name"]=="QST_HeaVna316"
                vector=struct.unpack_from("<3f",buf,pos+12)
                assert math.dist(vector,xyz(levels[k]))<.001
                result[k]=dict(object=obj,area=area,kind=levels[k]["Type"],position=vector,offset=pos,layer=lid,
                               layerName=layer["name"],layerSet=include)
    assert result.keys()==set(EXPECTED[398])|set(EXPECTED[400])
    return dict(files=files,placements=result)


def journal():
    sheet="quest/016/HeaVna316_01617"
    h=Exh(sheet)
    texts={}
    references={}
    token=bytes.fromhex("02280cff05454f626af6")+int(2005448).to_bytes(3,"big")+b"\x01\x03"
    for page,_ in h.pages:
        for i,_,_,_,body in load_page(sheet,page)[3]:
            if i not in (1,2,3,24,25,26):continue
            assert read_col(h,body,0).endswith(f"_TODO_{i-24:02}" if i>=24 else f"_SEQ_{i:02}")
            texts[i]=read_col(h,body,1)
            start=h.dsz+struct.unpack_from(">I",body,h.cols[1][1])[0]
            data=body[start:body.index(0,start)]
            if token in data:
                assert data.count(token)==1
                references[i]=data.index(token)
    assert references.keys()=={2,25}
    assert "維德弗尼爾" in texts[24] and "等待" in texts[25] and "索姆阿爾靈峰" in texts[26]
    return dict(sheet=sheet,object=2005448,bodyOffsets=references,todo=[24,25,26])


def calls(ops,name):
    return [i for i,x in enumerate(ops) if x[0]=="SELF" and x[3]==name]


def callbacks(k,info,ref,tab,seqs):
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
            for stage,symbol,pc in ((1,"ACTOR3",41),(2,"EOBJECT0",83)):
                gate=post.branch(fn,stage,symbol,seqs,tab)
                assert (gate["pc"],gate["actorPC"])==(pc,pc+3)
                assert gate["prior"]==({"SEQ_0":5} if stage==1 else {"SEQ_0":5,"SEQ_1":41})
                gates[key][symbol]=gate
            ops=u.instructions(fn)
            end=len(ops)-3
            assert c.old.selector(ops,107,3)==("ACTOR3",end)
            assert ops[110:112]==[("LOADBOOL",7,int(key=="IsAcceptEvent"),0),("RETURN",7,2,0)]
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
    if k==Q:
        assert not any("EVENT_ACTION_WAITING2_MIDDLE" in f.consts for f in fs.values())
        assert not calls(scenes[1],"CreateCharacter") and not calls(scenes[4],"CreateCharacter")
        assert arguments(1,"BindCharacter",[["LOC_ACTOR10"],["LOC_ACTOR11"]])==[0,3]
        assert arguments(4,"BindCharacter",[[f"LOC_ACTOR{i}"] for i in range(3)])==[0,3,6]
        doc=read(u.ROOT/"data/story/scenes/67153.json")
        speech,=[s["steps"] for s in doc["scenes"] if s["scene"]==4]
        for speaker,name in (("target","VIDOFNIR"),("$2","ICEHEART")):
            keys=[s["textKey"] for s in speech if s["method"]=="Talk" and s["actor"]==speaker]
            assert len(keys)==4 and all("_"+name+"_" in t and t in reg["OnScene00004"].consts for t in keys)
        assert scenes[8]==[("RETURN",0,1,0)]
        play,=arguments(9,"PlayCutScene",[["CUT_SCENE_N_01"]])
        assert calls(scenes[9],"BeginCutScene")[0]<play<calls(scenes[9],"EndCutScene")[0]
        assert arguments(10,"ScreenImage",[["LOC_SCREENIMAGE0"]])==[8]
        assert arguments(10,"LogMessageContentOpen",[["INSTANCEDUNGEON0"]])==[16]
        prior,=[x for x in read(HAND/"duty-open-messages/verified.json")["rows"] if x["quest"]==Q]
        assert prior["sha256"]==digest and prior["message"]["scene"]==10 and prior["message"]["displayCfc"]==37
        assert [tab[n] for n in ("CUT_SCENE_N_01","LOC_SCREENIMAGE0","INSTANCEDUNGEON0","EVENT_ACTION_WAITING2_MIDDLE")]==[817,306,37,12]
        evidence.update(talkScene=4,talkBinds=[0,3,6],emptyScene=8,cutSceneCandidate=9,playPC=play,
                        contentHintScene=10,content=37,image=306,waitActionParam=12,waitActionReferenced=False)
    else:
        assert arguments(1,"LoadMovePosition",[["LOC_MAKER_SKY","LOC_MAKER_SKY_SHUPA"]])==[0]
        spawn=arguments(1,"CreateCharacter",[["LOC_ACTOR0","LOC_MAKER_SKY_SHUPA"],["LOC_ACTOR0","LOC_MAKER_SKY"]])
        assert arguments(1,"BindCharacter",[["LOC_ACTOR1"],["LOC_ACTOR2"]])==binds
        assert spawn[1]<binds[0]<binds[1]<accepted
        assert [tab[s] for s in ("LOC_ACTOR0","LOC_MAKER_SKY_SHUPA","LOC_MAKER_SKY")]==[1012446,5905865,5901636]
        assert scenes[1][spawn[1]][1]==scenes[1][binds[0]][1]==5
        evidence.update(createdNpc=1012446,createPCs=spawn,createMarkers=[5905865,5901636])
    return evidence


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_OFFER"]==0 and seqs["SEQ_1"]==1 and seqs["SEQ_2"]==2
    assert not any(r["Column0"]=="SEQ_0" for r in u.native("EventSystemDefine",None).values())
    assert not any(r[2]=="SEQ_0" for r in read(c.branch.ARCHIVE/"tables/QuestDefineClient.json")["rows"])
    wanted={Q:(1013584,5887960,398),Q+1:(1012661,5857905,400)}
    quests=u.native("Quest",set(wanted))
    keys=set(EXPECTED[398])|set(EXPECTED[400])|MARKERS|{5883640,10181189,5858014}
    levels=u.native("Level",keys,{"Type","Object","Territory","X","Y","Z","Radius"})
    layout=placements(levels)
    assert all((levels[k]["Type"],levels[k]["Object"],levels[k]["Territory"])==(5,0,400) for k in (5905865,5901636))
    unique=[k for k,(kind,obj) in rc.scan("Level",[5,6]) if kind==45 and obj==2005448]
    assert unique==[5857899]
    marker=levels[5857996]
    assert [marker[k] for k in ("Type","Object","Territory","Radius")]==[51,0,398,304]
    distances={k:math.dist(xyz(marker),xyz(levels[k])) for k in (5857899,5857900)}
    assert all(0<v<marker["Radius"] for v in distances.values())
    data=tc("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],{1012446,1013584,1012657,1012661})
    handlers={k:sorted(i for i in row.values() if i) for k,row in data.items()}
    assert handlers[1012657]==handlers[1013584]==[Q] and handlers[1012661]==[Q,Q+1] and handlers[1012446]==[]
    source,=[x for x in read(HAND/"remaining-intros/verified.json")["quests"] if x["quest"]==Q]
    assert source["stages"][1]["matched"]==[] and source["stages"][1]["markers"][0]["id"]==5857996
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
            "PreviousQuest[1]","PreviousQuest[2]","ClassJobLevel[0]","ClassJobCategory0")]==[npc,level,1,k-1,0,0,53,142]
        old=source["start" if k==Q else "next"]
        assert old["previous"]==[k-1] and old["actor"]==npc and old["level"]==level and old["zone"]==area
        assert tab["ACTOR0"]==npc and not any(q[f"QuestListenerParams[{i}].Listener"]==npc for i in range(64))
        proof=callbacks(k,index[str(k)],ref,tab,seqs)
        def bindings(rows,stage):
            out=[]
            for slot,actor,symbol,place in rows:
                obj=tab[f"ACTOR{actor}"]
                assert tab[f"LOC_ACTOR{symbol}"]==place and levels[place]["Object"]==obj
                entry=c.listener(q,ref,stage,obj)
                assert entry["slot"]==slot and entry["condition"] and not entry["accept"]
                out.append(dict(npc=obj,level=place,**entry))
            return out
        bound=bindings([(0,1,10,5911058),(1,2,11,5905908)] if k==Q else [(0,1,1,5857906),(1,2,2,5857907)],0)
        if k==Q:
            talkBinds=bindings([(3,4,0,5899419),(4,5,1,5899424),(5,6,2,5899423)],1)
        issuers.append(dict(quest=k,npc=npc,level=level,area=area,prev=k-1,minimum=53,category=142,slot=None,
                            offerScene=0,acceptedScene=1,bound=bound,callbacks=proof,r10Line=line,
                            definitionHash=old["definitionHash"]))
    q=quests[Q]
    ref=refs[Q][1]
    tab=u.params(q,"QuestParams",50,"ScriptArg")
    assert [tab[k] for k in ("ACTOR3","EOBJECT0","POPRANGE0","TERRITORYTYPE0")]==[1012657,2005448,5858014,400]
    marks=[(q[f"TodoParams[{j}].ToDoCompleteSeq"],q[f"TodoParams[{j}].ToDoLocation[0]"]) for j in range(5)]
    assert marks==[(1,5857895),(2,5857996),(3,5883640),(4,10181189),(255,5857905)]
    events={}
    for stage,obj,slot in [(1,1012657,2),(2,2005448,6),(2,1012657,7),(3,5010000,8),(4,5020000,12),(255,1012661,13)]:
        entry=c.listener(q,ref,stage,obj)
        assert entry["slot"]==slot
        events[slot]=dict(stage=stage,object=obj,**entry)
    assert events[6]["condition"] and not events[6]["accept"] and q["QuestListenerParams[6].VisibleBool"]
    assert u.native("EventAction",{12})[12]["Column0"]=="等待"
    assert u.native("Cutscene",{817})[817]["Column0"]=="ex1/heavna/heavna31610/heavna31610"
    assert [v["Column0"] for _,v in sorted(u.native("EObjName",{2005448,2005449}).items())]==["指定地點","進入點"]
    objects=u.native("EObj",{2005448,2005449,2006201})
    assert [objects[k]["Column9"] for k in (2005448,2005449,2006201)]==[Q,852813,2818074]
    assert [(s["sequence"],s["remaining_consumers"][0]["actor_id"]) for s in ref["steps"] if s["interaction"]=="Interact"]==[
        (1,1012657),(2,2005448)]
    extra=[s for s in ref["steps"] if s["sequence"]==2]
    assert [s["interaction"] for s in extra]==["AttuneAetherCurrent","WalkTo","Interact"]
    assert "actual scene number" in extra[-1]["remaining_consumers"][0]["needs"]
    wind=extra[0]["remaining_consumers"][0]["known_step_fields"]
    assert [wind[k] for k in ("DataId","TerritoryId","AetherCurrentId")]==[2006201,398,2818074]
    delta=math.dist(xyz(wind["Position"]),xyz(levels[5915557]))
    assert 0<delta<.05
    currents=tc("AetherCurrent",["Quest"])
    assert currents[2818074]["Quest"]==0 and [k for k,r in currents.items() if r["Quest"]==Q]==[2818063]
    chain,=[r for r in read(HAND/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==Q]
    assert [chain[x] for x in ("stage","slot","eobj","level","handler","guide","zone","instanceZone","cfc","content")]==[
        3,8,2005449,5857900,852813,1900617,398,1064,37,37]
    receiver,=[r for r in read(HAND/"duty-receivers/verified.json")["rows"] if r["quest"]==Q]
    assert q["TargetEnd"]==receiver["npc"]==1012661 and receiver["level"]==5857905 and receiver["scene"]==16
    report=dict(issuers=issuers,layout=layout,handlers=handlers,markers=marks,journal=journal(),listeners=events,
        talk=dict(npc=1012657,level=5857895,area=398,slot=2,sceneCandidate=4,bound=talkBinds),
        wait=dict(eobj=2005448,level=5857899,area=398,slot=6,marker=5857996,radius=304,markerDistances=distances,
                  actionParameter=12,cutscene=817,sceneCandidates=[9,10],handler=Q),
        dynamicPositions={k:levels[k] for k in (5905865,5901636)},duty=chain,
        wind=dict(field=2818074,fieldLevel=5915557,r10Offset=delta,questReward=2818063),
        open=["SEQ_0","active-placement","eligibility","wait-success","scene-dispatch","scene-success","progression"],
        live=False,registered=False)
    (HERE/"verified.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    print(Q,[r["callbacks"]["acceptedPC"] for r in issuers],unique,report["journal"],distances,report["open"])


if __name__=="__main__":
    main()
