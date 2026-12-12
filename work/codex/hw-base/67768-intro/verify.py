"""Verify two offers, two conversations and a distinct duty entry. Never execute client bytecode."""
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
Q=67768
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

# Instance -> type, base object if applicable, layer and byte offset. 5851087 has no Level row.
EXPECTED={
    351:{6184283:(8,1016534,121525,55960),6184223:(8,1016535,121525,56048)},
    478:{6184368:(8,1016558,121540,26840),6080649:(8,1015987,119851,26344),6184373:(8,1016559,121540,26928)},
    399:{5822037:(45,2005336,113778,38044)},
    463:{5851082:(8,1012138,114316,636),6184557:(8,1016560,121541,2868),6184541:(40,0,121541,3044),
         6184381:(45,2006859,120020,4380),5851087:(40,None,114317,4612)}}
ARCHIVES={351:"ffxiv/020000/3fa4aeb9_1_000044d6eb80.lgb",478:"ex1/020102/84a75ed3_0_000065073580.lgb",
          399:"ex1/020102/0f2b42d4_0_00004f26d480.lgb",463:"ex1/020102/40eb7b08_0_0000364e5c80.lgb"}
SETS={351:(96651,121502,115171),478:(114826,),399:(105225,),463:(114261,)}


def borders(area,base,keys):
    path=base.rsplit("/",1)[0]+"/planmap.lgb"
    assert path in keys
    data,_=local.archives.read(path)
    original={478:"b92517f9_0_000065076b00.lgb",399:"c5a4aed5_0_00004f273580.lgb"}[area]
    assert data==(c.branch.ARCHIVE/"raw/lgb/ex1/020102"/original).read_bytes()
    ids={478:{5865672,5865668,5865671,5865666},399:{5865600,5865605,5865604,5865598}}[area]
    group,=local.parse(data,True)["groups"]
    points={}
    for layer in group["layers"]:
        for obj in layer.get("objects",[]):
            i=obj["id"]
            if i not in ids:continue
            assert i not in points and layer["id"]=={478:114944,399:114940}[area]
            p=obj["at"]
            row=dict(type=obj["type"],layer=layer["id"],offset=p,position=struct.unpack_from("<3f",data,p+12))
            if obj["type"]==41:
                # Territory ID at +66, followed by destination and return instances at +72/+76.
                target,dest,back=struct.unpack_from("<H4xII",data,p+66)
                assert target=={478:399,399:478}[area]
                row.update(target=target,dest=dest,back=back)
            else:
                assert obj["type"]==40
            points[i]=row
    assert points.keys()==ids
    return dict(path=path,sha256=sha256(data).hexdigest(),points=points)


def placements(levels):
    files={}
    maps={}
    result={}
    for area,t in tc("TerritoryType",["Bg"],set(EXPECTED)).items():
        base="bg/"+t["Bg"]
        lvb,_=local.archives.read(base+".lvb")
        num=local.u32
        assert lvb[:4]==b"LVB1" and lvb[12:16]==b"SCN1"
        header=20+num(lvb,32)
        first=header+num(lvb,header)
        sets={num(lvb,first+28*i+4):num(lvb,first+28*i+16) for i in range(num(lvb,header+4))}
        include=SETS[area]
        assert all(sets[j]==area for j in include)
        layout=base.rsplit("/",1)[0]+"/planevent.lgb"
        table=20+num(lvb,40)
        keys=[local.cstr(lvb,table+num(lvb,table+4*i)) for i in range(num(lvb,44))]
        assert layout in keys
        if area in (478,399):maps[area]=borders(area,base,keys)
        buf,_=local.archives.read(layout)
        original="raw/lgb/"+ARCHIVES[area]
        assert buf==(c.branch.ARCHIVE/original).read_bytes()
        files[area]=dict(layout=layout,archive=original,lvbSha256=sha256(lvb).hexdigest(),lgbSha256=sha256(buf).hexdigest())
        group,=local.parse(buf,True)["groups"]
        for layer in group["layers"]:
            for v in layer.get("objects",[]):
                k=v["id"]
                if k not in EXPECTED[area]:
                    assert area!=478 or v["type"]!=8 or v["next4"]!=1016535
                    continue
                assert k not in result
                pos=v["at"]
                ref=layer["at"]+num(buf,layer["at"]+20)
                assert struct.unpack_from("<3I",buf,ref)==(1,12,len(include))
                assert tuple(num(buf,ref+12+4*j) for j in range(len(include)))==include
                kind,obj,lid,at=EXPECTED[area][k]
                assert (num(buf,pos),num(buf,pos+4))==(kind,k)
                if kind in (8,45):assert num(buf,pos+48)==obj
                assert layer["id"]==lid and pos==at
                vector=struct.unpack_from("<3f",buf,pos+12)
                if k==5851087:
                    assert k not in levels
                else:
                    assert [levels[k][x] for x in ("Type","Object","Territory")]==[kind,obj,area]
                    assert math.dist(vector,xyz(levels[k]))<.001
                result[k]=dict(object=obj,area=area,kind=kind,level=k if k in levels else None,position=vector,
                               offset=pos,layer=lid,layerName=layer["name"],layerSets=include)
    assert result.keys()==set().union(*EXPECTED.values())
    a,b=maps[478]["points"],maps[399]["points"]
    for out,dest,back,reverse in ((5865672,5865604,5865671,5865605),(5865668,5865598,5865666,5865600)):
        assert (a[out]["dest"],a[out]["back"])==(dest,back)
        assert (b[reverse]["dest"],b[reverse]["back"])==(back,dest)
        assert a[back]["type"]==b[dest]["type"]==40
    return dict(files=files,placements=result,borders=maps)


def journal():
    sheet="quest/022/HeaVnc102_02232"
    h=Exh(sheet)
    texts={}
    for page,_ in h.pages:
        for i,_,_,_,body in load_page(sheet,page)[3]:
            if i not in (1,2,3,4,24,25,26,27,28):continue
            assert read_col(h,body,0).endswith(f"_TODO_{i-24:02}" if i>=24 else f"_SEQ_{i:02}")
            texts[i]=read_col(h,body,1)
    for k,w in [(24,"可露兒"),(25,"瑪托雅的洞穴"),(26,"顛倒塔"),(28,"阿爾菲諾"),(4,"瑪托雅的洞穴")]:
        assert w in texts[k]
    return dict(sheet=sheet,todo=[24,25,26,27,28])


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
        ops=u.instructions(fn)
        end=len(ops)-3
        accept=key=="IsAcceptEvent"
        labels={}
        pc=5
        while pair:=c.old.selector(ops,pc,6):
            name,after=pair
            assert pc<after<=end and name not in labels
            labels[name]=pc
            pc=after
        assert pc==end and ops[end:]==c.old.FALSE_END
        if k==Q:
            start=post.branch(fn,0,"ACTOR0",seqs,tab)
            assert (start["pc"],start["actorPC"],start["prior"])==(5,8,{})
            gate=post.branch(fn,1,"ACTOR2",seqs,tab)
            assert (gate["pc"],gate["actorPC"],gate["prior"])==(35,38,{"SEQ_0":5})
            assert labels=={"SEQ_0":5,"SEQ_1":35,"SEQ_3":77,"SEQ_4":116,"SEQ_FINISH":143 if accept else 125}
            assert "SEQ_2" not in fn.consts
            assert c.old.selector(ops,110,3)==("ACTOR5",end)
            assert ops[113:115]==[("LOADBOOL",7,int(accept),0),("RETURN",7,2,0)]
            assert rc.endpoint(fn,seqs,tab,"ACTOR7")==receiver["events"][key]
            gates[key]=dict(issuer=start,first=gate,selectorPC=labels,missing=[2])
        else:
            first=post.branch(fn,1,"ACTOR1",seqs,tab)
            assert first["pc"]==5 and not first["prior"]
            assert labels=={"SEQ_1":5,"SEQ_FINISH":41} and "SEQ_0" not in fn.consts
            assert c.old.selector(ops,35,3)==("ACTOR0",end)
            assert ops[38:40]==[("LOADBOOL",7,int(accept),0),("RETURN",7,2,0)]
            gates[key]=dict(issuer=None,first=first,selectorPC=labels,missing=[0])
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
    if k==Q:
        assert tab["LOC_ACTOR0"]==6184223 and arguments(1,"BindCharacter",[["LOC_ACTOR0"]])==[0]
        assert (tab["LOC_ACTOR11"],tab["LOC_ACTOR12"])==(6080649,6184373)
        assert arguments(3,"BindCharacter",[["LOC_ACTOR11"],["LOC_ACTOR12"]])==[6,9]
        assert not calls(scenes[7],"BindCharacter")
        generated={}
        for n,plan in [(3,[(10,1,"FRONT",0),(22,2,"BACK",.1)]),
                      (7,[(10,1,"FRONT",0),(20,1,"FRONT",0),(21,1,"FRONT",0),(22,1,"FRONT",0),
                          (10,2,"FRONT",2.15),(10,2,"FRONT",6.3)])]:
            a=scenes[n]
            pcs=calls(a,"CreateCharacter")
            assert len(pcs)==len(plan)
            generated[n]=[]
            for p,(index,anchor,arrange,distance) in zip(pcs,plan):
                regid=a[p][1]
                code=f"LOC_ACTOR{index}"
                assert tab[code]=={10:1011887,20:1011889,21:1015842,22:1015833}[index]
                assert a[p:p+4]==[("SELF",regid,0,"CreateCharacter"),("GETTABLE",regid+2,0,code),
                                  ("MOVE",regid+3,anchor,0),("GETTABLE",regid+4,0,"ARRANGE_TYPE_"+arrange)]
                assert a[p+4][:2]==("LOADK",regid+5) and abs(a[p+4][2]-distance)<1e-6 and a[p+5]==("CALL",regid,6,2)
                generated[n].append(dict(pc=p,npc=tab[code],anchor=anchor,arrangement=arrange,distance=distance))
        doc=read(u.ROOT/"data/story/scenes/67768.json")
        for n,name,count in ((3,"KRILE",6),(7,"MATOYA",10),(14,"ALPHINAUD",7)):
            steps,=[s["steps"] for s in doc["scenes"] if s["scene"]==n]
            keys=[s["textKey"] for s in steps if s["method"]=="Talk" and s["actor"]=="target"]
            assert len(keys)==count and all("_"+name+"_" in t and t in reg[f"OnScene{n:05}"].consts for t in keys)
        assert arguments(7,"ScreenImage",[["LOC_SCREENIMAGE0"]])==[938]
        assert arguments(7,"LogMessageContentOpen",[["INSTANCEDUNGEON0"]])==[944]
        prior,=[x for x in read(HAND/"duty-open-messages/verified.json")["rows"] if x["quest"]==Q]
        assert prior["sha256"]==digest and prior["message"]["scene"]==7 and prior["message"]["displayCfc"]==141
        assert (tab["LOC_SCREENIMAGE0"],tab["INSTANCEDUNGEON0"])==(371,43)
        labels=["CUT_SCENE_N_01","CUT_SCENE_N_02","CUT_SCENE_N_02_1","CUT_SCENE_N_03"]
        cuts=[tab[x] for x in labels]
        assert cuts==[1141,1142,3003,1143]
        play=arguments(13,"PlayCutScene",[[x] for x in labels])
        assert calls(scenes[13],"BeginCutScene")[0]<play[0]<play[-1]<calls(scenes[13],"EndCutScene")[0]
        assert not calls(scenes[14],"BindCharacter") and not calls(scenes[14],"CreateCharacter")
        menu,=calls(scenes[14],"Menu")
        a=scenes[14]
        assert [x[3] for x in a[menu+1:menu+5]]==["TEXT_HEAVNC102_02232_"+x for x in
                      ("Q1_000_121","A1_000_122","A1_000_123","A1_000_124")]
        assert a[menu+5]==("CALL",3,6,2)
        assert [x[2] for x in a[menu:72] if x[0]=="JMP"]==[39,72,57,72]
        _,detail=rc.script(data)
        assert all(receiver[x]==y for x,y in detail.items()) and receiver["sha256"]==digest
        assert (detail["scene"],detail["rewardPC"],detail["completePC"],detail["skipPC"])==(14,72,78,80)
        evidence.update(talkScenes=[3,7],created=generated,content=43,image=371,returnSceneCandidate=13,
                        cutscenes=cuts,playPCs=play,menuPC=menu,reward=detail)
    else:
        assert not binds
    return evidence


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_OFFER"]==0 and seqs["SEQ_1"]==1 and seqs["SEQ_2"]==2
    assert not any(r["Column0"]=="SEQ_0" for r in u.native("EventSystemDefine",None).values())
    assert not any(r[2]=="SEQ_0" for r in read(c.branch.ARCHIVE/"tables/QuestDefineClient.json")["rows"])
    wanted={Q:(1016534,6184283,351),Q+1:(1016560,6184557,463)}
    quests=u.native("Quest",set(wanted))
    keys=set().union(*EXPECTED.values())|{6096574,6197368}
    levels=u.native("Level",keys,{"Type","Object","Territory","X","Y","Z","Radius"})
    assert levels.keys()==keys-{5851087}
    layout=placements(levels)
    data=tc("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],{1016534,1016535,1016558,1012138,1016560})
    handlers={k:sorted(i for i in row.values() if i) for k,row in data.items()}
    assert handlers[1016534]==handlers[1016535]==[Q-1,Q] and handlers[1016558]==[Q]
    assert Q in handlers[1012138] and len(handlers[1012138])>1 and handlers[1016560]==[Q,Q+1,1704171]
    source,=[x for x in read(HAND/"remaining-intros/verified.json")["quests"] if x["quest"]==Q]
    assert [x["matched"] for x in source["stages"]]==[[6184368],[5851082]]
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
            "PreviousQuest[1]","PreviousQuest[2]","ClassJobLevel[0]","ClassJobCategory0")]==[npc,level,1,k-1,0,0,60,142]
        old=source["start" if k==Q else "next"]
        assert old["previous"]==[k-1] and old["actor"]==npc and old["level"]==level and old["zone"]==area
        assert tab["ACTOR0"]==npc
        rows=[q[f"QuestListenerParams[{i}].Listener"] for i in range(64)]
        assert [i for i,x in enumerate(rows) if x==npc]==([] if k==Q else [2])
        assert [i for i,x in enumerate(rows) if x and q[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0]==([0] if k==Q else [])
        proof=callbacks(k,index[str(k)],ref,tab,seqs,receiver)
        if k==Q+1:
            assert c.listener(q,ref,1,1016560)["slot"]==2
        issuers.append(dict(quest=k,npc=npc,level=level,area=area,prev=k-1,minimum=60,category=142,slot=None,
                            offerScene=0,acceptedScene=1,bound=[6184223] if k==Q else [],callbacks=proof,r10Line=line,
                            definitionHash=old["definitionHash"]))
    q=quests[Q]
    ref=refs[Q][1]
    tab=u.params(q,"QuestParams",50,"ScriptArg")
    assert [tab[k] for k in ("ACTOR1","ACTOR2","ACTOR3","ACTOR4","ACTOR5","ACTOR7","POPRANGE0","TERRITORYTYPE0")]==[
        1016535,1016558,1015987,1016559,1012138,1016560,6184541,463]
    marks=[(q[f"TodoParams[{j}].ToDoCompleteSeq"],q[f"TodoParams[{j}].ToDoLocation[0]"]) for j in range(5)]
    assert marks==[(1,6184368),(2,5851082),(3,6197368),(4,6096574),(255,6184557)]
    assert [(levels[x]["Type"],levels[x]["Territory"]) for x in (6197368,6096574,6184541)]==[(51,1111),(51,463),(40,463)]
    events={}
    for stage,obj,slot in [(0,1016535,0),(1,1016558,1),(1,1015987,2),(1,1016559,3),(1,1016535,4),
                           (2,1012138,5),(3,5010000,6),(3,1016560,7),(3,1012138,11),
                           (4,5020000,12),(255,1016560,13),(255,1012138,14)]:
        entry=c.listener(q,ref,stage,obj)
        assert entry["slot"]==slot
        visible=q[f"QuestListenerParams[{slot}].VisibleBool"]
        if slot==5:
            assert not any((entry["condition"],entry["accept"],visible))
            assert not any(q[f"QuestListenerParams[{slot}].{key}Bool"] for key in ("Announce","CanTarget","Qualified"))
        events[slot]=dict(stage=stage,object=obj,visible=visible,**entry)
    assert not any(q[f"QuestListenerParams[{i}].Listener"] in (2005336,2006859) for i in range(64))
    cuts=u.native("Cutscene",{1141,1142,3003,1143})
    for i,j in [(1141,10),(1142,20),(3003,25),(1143,30)]:
        assert cuts[i]["Column0"]==f"ex1/heavnc/heavnc102{j}/heavnc102{j}"
    names=u.native("EObjName",{2005336,2006859})
    assert (names[2005336]["Column0"],names[2006859]["Column0"])==("進入瑪托雅的洞穴","進入點")
    objects=u.native("EObj",{2005336,2006859})
    assert [objects[k]["Column9"] for k in (2005336,2006859)]==[852842,853239]
    array=u.native("ArrayEventHandler",{852842})[852842]
    assert (array["Column0"],array["Column1"])==(1703951,131201)
    warp=u.native("Warp",{131201})[131201]
    assert warp["Column0"]==5851087 and warp["Column1"]==463 and "進入瑪托雅的洞穴" in warp["Column11"]
    old,=[x for x in read(WORK/"hw-base/67196-intro/verified.json")["travel"]["warps"] if x["eobj"]==2005336]
    assert old["rawDestination"]==5851087 and old["destinationLevel"]=="OPEN"
    assert [(s["sequence"],s["remaining_consumers"][0]["actor_id"]) for s in ref["steps"] if s["interaction"]=="Interact"]==[
        (1,1016558),(2,2005336),(2,1012138)]
    steps=[s for s in ref["steps"] if s["sequence"]==2]
    assert [s["interaction"] for s in steps]==["WalkTo","Interact","Interact"]
    walk=steps[0]["remaining_consumers"][0]["known_step_fields"]
    assert (walk["TerritoryId"],walk["TargetTerritoryId"])==(478,399)
    assert any(x["field"]=="TargetTerritoryId" and x["value"]==463 for x in steps[1]["remaining_consumers"])
    assert "actual scene number" in steps[2]["remaining_consumers"][0]["needs"]
    borders=layout["borders"][478]["points"]
    distances={k:math.dist(xyz(walk["Position"]),xyz0["position"]) for k,xyz0 in borders.items() if xyz0["type"]==41}
    assert len(distances)==2 and min(distances.values())>1
    duty,=[s["remaining_consumers"][0]["known_step_fields"] for s in ref["steps"] if s["sequence"]==3 and s["interaction"]=="Duty"]
    assert duty["TerritoryId"]==463 and duty["DutyOptions"]["ContentFinderConditionId"]==141
    chain,=[r for r in read(HAND/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==Q]
    fields=["stage","slot","eobj","level","handler","guide","zone","instanceZone","cfc","content"]
    assert [chain[x] for x in fields]==[3,6,2006859,6184381,853239,1900644,463,1111,141,43]
    assert q["TargetEnd"]==receiver["npc"]==1016560 and receiver["level"]==6184557 and receiver["slot"]==13
    assert q["GilReward"]==receiver["gil"]==4500 and q["OtherReward"]==receiver["extra"]==0
    assert receiver["mandatoryCount"]==1 and receiver["optionalCount"]==0
    item,=[x for x in read(HAND/"quest-reward-quality-audit/verified.json")["rows"] if x["id"]==Q]
    assert item["definitionHash"]==receiver["definitionHash"] and not item["issues"] and not item["optionalItems"]
    fixed,=item["items"]
    assert [fixed[k] for k in ("slot","item","count","hq","stain","canHq")]==[0,14101,1,False,0,False]
    assert (q["Reward[0]"],q["ItemCountReward[0]"],q["RewardStain[0]"])==(14101,1,0)
    report=dict(issuers=issuers,layout=layout,handlers=handlers,markers=marks,journal=journal(),listeners=events,
        first=dict(npc=1016558,level=6184368,area=478,slot=1,sceneCandidate=3,binds=[6080649,6184373]),
        cave=dict(eobj=2005336,area=399,level=5822037,handler=852842,warp=131201,target=463,instance=5851087,
                  targetLevel=None,r10WalkToExitDistances=distances),
        second=dict(npc=1012138,level=5851082,area=463,slot=5,sceneCandidate=7,binds=[]),
        duty={x:chain[x] for x in fields},report=dict(npc=1016560,level=6184557,slot=13,scene=14,gil=4500,item=fixed),
        open=["SEQ_0","active-placement","eligibility","travel-selection","stage-2-acceptance","next-offer-acceptance",
              "scene-dispatch","scene-success","progression"],live=False,registered=False)
    (HERE/"verified.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    print(Q,[r["callbacks"]["acceptedPC"] for r in issuers],layout["placements"][5851087],distances,report["open"])


if __name__=="__main__":
    main()
