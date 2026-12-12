"""Verify two offers, an area objective and a distinct duty entry. Never execute client bytecode."""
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
Q=70278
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

# Instance -> type, object, layer and byte offset. Missing Level rows are never synthesized.
EXPECTED={
    1162:{9906225:(8,1045482,275038,2548),9906226:(8,1045483,275038,2636),9906227:(8,1045484,275038,2724),
          9906228:(8,1045485,275038,2812),9906229:(45,2013357,275038,2900),9906231:(8,1045487,275038,2968),
          9906321:(45,2013365,275038,3056)},
    1159:{9906958:(45,2013364,275058,108),9906905:(8,1045486,275056,328),9927068:(40,0,275056,416),
          10034925:(8,1045856,275056,736),10034926:(45,2013444,275056,824)},
    959:{9906999:(40,0,275059,60616),9907002:(8,1045488,275059,60936),9943301:(8,1045757,275059,61024),
         9943302:(8,1045758,275059,61112),9943303:(8,1045759,275059,61200)}}
LGB_ONLY={9906226,9906227,9906231,9906905}
ARCHIVES={1162:"ex4/020405/55fe3033_0_0000237ef680.lgb",1159:"ex4/020405/53065334_0_00002f331880.lgb",
          959:"ex4/020404/c43d142d_0_00002e4e5d00.lgb"}
SETS={1162:(273863,274901),1159:(273590,),959:(256722,)}


def placements(levels):
    files={}
    result={}
    zones=tc("TerritoryType",["Bg"],set(EXPECTED)|{1140})
    assert zones[1140]["Bg"]==zones[1159]["Bg"]
    for area in EXPECTED:
        t=zones[area]
        base="bg/"+t["Bg"]
        lvb,_=local.archives.read(base+".lvb")
        num=local.u32
        assert lvb[:4]==b"LVB1" and lvb[12:16]==b"SCN1"
        header=20+num(lvb,32)
        first=header+num(lvb,header)
        sets={num(lvb,first+28*i+4):num(lvb,first+28*i+16) for i in range(num(lvb,header+4))}
        if area==1159:
            assert sets[272810]==1140 and sets[273590]==1159 and sets[272924]==1141
        include=SETS[area]
        assert all(sets[j]==area for j in include)
        layout=base.rsplit("/",1)[0]+"/planevent.lgb"
        table=20+num(lvb,40)
        keys=[local.cstr(lvb,table+num(lvb,table+4*i)) for i in range(num(lvb,44))]
        assert layout in keys
        buf,_=local.archives.read(layout)
        original="raw/lgb/"+ARCHIVES[area]
        assert buf==(c.branch.ARCHIVE/original).read_bytes()
        files[area]=dict(layout=layout,archive=original,lvbSha256=sha256(lvb).hexdigest(),lgbSha256=sha256(buf).hexdigest())
        group,=local.parse(buf,True)["groups"]
        for layer in group["layers"]:
            for v in layer.get("objects",[]):
                k=v["id"]
                if k not in EXPECTED[area]:
                    assert k!=9906230 and (v["type"]!=45 or v["next4"]!=2013357)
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
                if k in LGB_ONLY:
                    assert k not in levels
                else:
                    assert [levels[k][x] for x in ("Type","Object","Territory")]==[kind,obj,area]
                    assert math.dist(vector,xyz(levels[k]))<.001
                assert layer["name"]==("QST_MAIN_PUB_640" if lid==275058 else "QST_AktKmk108")
                result[k]=dict(object=obj,area=area,kind=kind,level=k if k in levels else None,position=vector,
                               offset=pos,layer=lid,layerName=layer["name"],layerSets=include)
    assert result.keys()==set().union(*EXPECTED.values())
    return dict(files=files,placements=result)


def journal():
    sheet="quest/047/AktKmk108_04742"
    h=Exh(sheet)
    texts={}
    for page,_ in h.pages:
        for i,_,_,_,body in load_page(sheet,page)[3]:
            if i not in (1,2,3,4,24,25,26,27,57,58):continue
            label=read_col(h,body,0)
            if i<57:
                assert label.endswith(f"_TODO_{i-24:02}" if i>=24 else f"_SEQ_{i:02}")
            else:
                assert label.endswith("_SYSTEM_000_"+("030" if i==57 else "035"))
            texts[i]=read_col(h,body,1)
            start=h.dsz+struct.unpack_from(">I",body,h.cols[1][1])[0]
            assert b"EObj" not in body[start:body.index(0,start)]
    for k,w in [(1,"紅月"),(24,"高貝扎的線索"),(25,"打倒高貝扎"),(3,"返回紅月"),(4,"嘆息海"),
                (27,"和零對話"),(57,"閃光"),(58,"立方魔法陣")]:
        assert w in texts[k]
    return dict(sheet=sheet,todo=[24,25,26,27],system=[57,58],hasObjectToken=False)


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
        start=post.branch(fn,0,"ACTOR0",seqs,tab)
        assert (start["pc"],start["actorPC"],start["prior"])==(5,8,{})
        gates[key]=dict(issuer=start,selectorPC=labels)
        if k==Q:
            assert labels=={"SEQ_0":5,"SEQ_1":47,"SEQ_2":95,"SEQ_3":122,"SEQ_FINISH":167 if accept else 149}
            gate=post.branch(fn,1,"EOBJECT0",seqs,tab)
            assert (gate["pc"],gate["actorPC"],gate["prior"])==(47,50,{"SEQ_0":5})
            gates[key]["investigation"]=gate
            assert rc.endpoint(fn,seqs,tab,"ACTOR8")==receiver["events"][key]
            # EOBJECT1 is announced at stage 2 but not stage 3. The side actors are not announcements.
            checks=[(71,"ACTOR0",77),(77,"ACTOR1",83),(83,"ACTOR2",89),(89,"ACTOR3",end),
                    (104,"ACTOR5",110),(110,"ACTOR6",116),(116,"EOBJECT1",end)]
            offset=149 if accept else 131
            checks += [(offset,"ACTOR7",offset+6),(offset+6,"EOBJECT1",offset+12),(offset+12,"EOBJECT2",end)]
            for pc,symbol,after in checks:
                assert c.old.selector(ops,pc,3)==(symbol,after)
                assert ops[pc+3:pc+5]==[("LOADBOOL",7,int(accept or pc==116),0),("RETURN",7,2,0)]
            assert c.old.selector(ops,125,3)==("BASE_ID_TERRITORY_TYPE",offset)
            if accept:
                assert c.old.selector(ops,128,2)==("OBJ_KIND_PC",146)
                assert ops[131:149]==[
                    ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE1"),
                    ("EQ",0,7,8),("JMP",0,193,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
                    ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,143,0),
                    ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,193,0),
                    ("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,193,0)]
            else:
                assert ops[128:131]==[("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,175,0)]
        else:
            assert labels=={"SEQ_0":5,"SEQ_1":47,"SEQ_2":95}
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
    doc=read(u.ROOT/f"data/story/scenes/{k}.json")
    projected={s["scene"]:s["steps"] for s in doc["scenes"]}
    if k==Q:
        assert not binds and not any(calls(ops,m) for ops in scenes.values() for m in ("BindCharacter","CreateCharacter"))
        assert "TEXT_AKTKMK108_04742_SYSTEM_000_030" in reg["OnScene00005"].consts
        assert calls(scenes[5],"SystemTalk")==[0]
        assert calls(scenes[6],"ContinueEventBGMUntilWarp")==[0]
        labels=[f"NCUT_AKTKMK108{i}0" for i in range(1,5)]
        assert [tab[s] for s in labels]==[3068,3069,3070,3071]
        early=arguments(6,"PlayCutScene",[[s] for s in labels[:3]])
        late,=arguments(15,"PlayCutScene",[[labels[3]]])
        for n,pcs in [(6,early),(15,[late])]:
            assert calls(scenes[n],"BeginCutScene")[0]<min(pcs)<=max(pcs)<calls(scenes[n],"EndCutScene")[0]
        assert arguments(7,"ScreenImage",[["SCREEN_IMAGE_UNLOCK_ID_GOLBEZA_NORMAL"]])==[16]
        assert arguments(7,"LogMessageContentOpen",[["INSTANCEDUNGEON0"]])==[24]
        prior,=[x for x in read(HAND/"duty-open-messages/verified.json")["rows"] if x["quest"]==Q]
        assert prior["sha256"]==digest and prior["message"]["scene"]==7 and prior["message"]["displayCfc"]==949
        assert prior["routeEnabled"] is False
        assert (tab["SCREEN_IMAGE_UNLOCK_ID_GOLBEZA_NORMAL"],tab["INSTANCEDUNGEON0"])==(1174,20089)
        assert scenes[12]==scenes[13]==[("RETURN",0,1,0)]
        assert scenes[14][:5]==[("SELF",3,0,"YesNo"),("GETTABLE",5,0,"TEXT_AKTKMK108_04742_SYSTEM_000_035"),
                              ("CALL",3,3,2),("EQ",0,3,True),("JMP",0,16,0)]
        assert scenes[14][3][3] is True and scenes[14][16:]==[("RETURN",3,2,0),("RETURN",0,1,0)]
        assert all(scenes[n]==[("LOADBOOL",3,1,0),("RETURN",3,2,0),("RETURN",0,1,0)] for n in (16,17,18))
        _,admission=c.director(data,tab,seqs)
        assert list(admission)==[2] and admission[2]["content"]==20089
        _,detail=rc.script(data)
        assert all(receiver[x]==y for x,y in detail.items()) and receiver["sha256"]==digest
        assert (detail["scene"],detail["rewardPC"],detail["completePC"],detail["skipPC"])==(19,18,24,26)
        assert scenes[19][26:29]==[("MOVE",5,3,0),("MOVE",6,4,0),("RETURN",5,3,0)]
        evidence.update(investigationScenes=[5,6,7],earlyPlayPCs=early,content=20089,image=1174,
                        question=14,empty=[12,13],constantTrue=[16,17,18],returnSceneCandidate=15,
                        cutscene=3071,playPC=late,admission=admission[2],reward=detail)
    else:
        symbols=["BIND_ACTOR_OFFER_MYST","BIND_ACTOR_OFFER_ESTI","BIND_ACTOR_OFFER_VRIT"]
        assert [tab[s] for s in symbols]==[9943301,9943303,9907002]
        assert arguments(1,"BindCharacter",[[s] for s in symbols])==[38,41,44]
        a=scenes[1]
        assert calls(a,"CreateCharacter")==[47] and tab["LOC_ACTOR_MYST"]==1042980
        assert a[47:53]==[("SELF",9,0,"CreateCharacter"),("GETTABLE",11,0,"LOC_ACTOR_MYST"),("MOVE",12,2,0),
                          ("GETTABLE",13,0,"ARRANGE_TYPE_BASE_FRONT"),("LOADK",14,.5,0),("CALL",9,6,2)]
        assert all(0<=x[2]<=38 for x in a[:38] if x[0]=="JMP")
        assert projected[1][3]["args"]==[dict(define="LOC_ACTOR_MYST"),dict(param=2),dict(define="ARRANGE_TYPE_BASE_FRONT"),.5]
        evidence.update(created=dict(pc=47,npc=1042980,anchor=2,arrangement="BASE_FRONT",distance=.5))
    return evidence


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_OFFER"]==0 and seqs["SEQ_1"]==1 and seqs["SEQ_2"]==2
    assert not any(r["Column0"]=="SEQ_0" for r in u.native("EventSystemDefine",None).values())
    assert not any(r[2]=="SEQ_0" for r in read(c.branch.ARCHIVE/"tables/QuestDefineClient.json")["rows"])
    wanted={Q:(1045482,9906225,1162),Q+1:(1045758,9943302,959)}
    quests=u.native("Quest",set(wanted))
    keys=set().union(*EXPECTED.values())|{9906230,9906952,9907000}
    levels=u.native("Level",keys,{"Type","Object","Territory","X","Y","Z","Radius"})
    assert levels.keys()==keys-LGB_ONLY
    layout=placements(levels)
    ids={obj for zone in EXPECTED.values() for kind,obj,_,_ in zone.values() if kind==8}
    data=tc("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],ids)
    handlers={k:sorted(i for i in row.values() if i) for k,row in data.items()}
    for k in ids:
        assert handlers[k]==([Q,Q+1] if k in (1045488,1045757,1045758,1045759) else [Q])
    source,=[x for x in read(HAND/"remaining-intros/verified.json")["quests"] if x["quest"]==Q]
    assert source["stages"][0]["matched"]==[] and source["stages"][0]["markers"][0]["id"]==9906230
    unique={}
    for lid,(kind,obj) in rc.scan("Level",[5,6]):
        if kind==45 and obj in (2013357,2013364,2013365,2013444):
            assert obj not in unique
            unique[obj]=lid
    assert unique=={2013357:9906229,2013364:9906958,2013365:9906321,2013444:10034926}
    marker=levels[9906230]
    assert [marker[k] for k in ("Type","Object","Territory","Radius")]==[51,0,1162,606]
    distances={k:math.dist(xyz(marker),xyz(levels[k])) for k in (9906229,9906321)}
    assert all(0<v<marker["Radius"] for v in distances.values())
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
            "PreviousQuest[1]","PreviousQuest[2]","ClassJobLevel[0]","ClassJobCategory0")]==[npc,level,1,k-1,0,0,90,142]
        old=source["start" if k==Q else "next"]
        assert old["previous"]==[k-1] and old["actor"]==npc and old["level"]==level and old["zone"]==area
        assert tab["ACTOR0"]==npc
        rows=[q[f"QuestListenerParams[{i}].Listener"] for i in range(64)]
        assert [i for i,x in enumerate(rows) if x==npc]==([4] if k==Q else [5])
        assert [i for i,x in enumerate(rows) if x and q[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0]==[0,1,2]
        proof=callbacks(k,index[str(k)],ref,tab,seqs,receiver)
        bound=[]
        if k==Q+1:
            for j,lid in enumerate([9943301,9943303,9907002]):
                who=levels[lid]["Object"]
                assert tab[f"ACTOR{j+1}"]==who
                entry=c.listener(q,ref,0,who)
                assert entry["slot"]==j and entry["condition"]
                bound.append(dict(npc=who,level=lid,slot=j))
            assert c.listener(q,ref,1,npc)["slot"]==5
        issuers.append(dict(quest=k,npc=npc,level=level,area=area,prev=k-1,minimum=90,category=142,slot=None,
                            offerScene=0,acceptedScene=1,bound=bound,callbacks=proof,r10Line=line,
                            definitionHash=old["definitionHash"]))
    q=quests[Q]
    ref=refs[Q][1]
    tab=u.params(q,"QuestParams",50,"ScriptArg")
    assert [tab[k] for k in ("EOBJECT0","EOBJECT1","EOBJECT2","POPRANGE0","POPRANGE1","TERRITORYTYPE0","TERRITORYTYPE1")]==[
        2013357,2013365,2013444,9927068,9906999,1159,959]
    actors=[1045482,1045483,1045484,1045485,5010000,1045486,1045487,1045856,1045757,1045758,1045759,1045488]
    assert [tab[f"ACTOR{i}"] for i in range(12)]==actors
    marks=[(q[f"TodoParams[{j}].ToDoCompleteSeq"],q[f"TodoParams[{j}].ToDoLocation[0]"]) for j in range(4)]
    assert marks==[(1,9906230),(2,9906952),(3,9907000),(255,9943301)]
    assert [(levels[x]["Type"],levels[x]["Territory"]) for x in (9906952,9907000,9927068,9906999)]==[
        (51,1140),(51,959),(40,1159),(40,959)]
    events={}
    by_actor={v["object"]:(i,v) for i,v in layout["placements"].items() if v["kind"] in (8,45)}
    for stage,start,entities in [(0,0,actors[1:4]),(1,3,[2013357]+actors[:4]),(2,8,actors[4:7]+[2013365]),
                                 (3,12,[5020000,1045856,2013365,2013444]),(255,16,actors[8:])]:
        for slot,obj in enumerate(entities,start):
            entry=c.listener(q,ref,stage,obj)
            assert entry["slot"]==slot and entry["condition"] and not entry["accept"]
            events[slot]=dict(stage=stage,object=obj,**entry)
            if obj not in (5010000,5020000):
                instance,where=by_actor[obj]
                events[slot].update(instance=instance,level=where["level"],area=where["area"])
    assert [events[i]["area"] for i in (9,10,11,13,14,15)]==[1159,1162,1162,1159,1162,1159]
    assert not any(q[f"QuestListenerParams[{i}].Listener"] for i in range(20,64))
    assert q["QuestListenerParams[3].VisibleBool"] and q["QuestListenerParams[3].Listener"]==tab["EOBJECT0"]
    cuts=u.native("Cutscene",set(range(3068,3072)))
    for i in range(4):
        assert cuts[3068+i]["Column0"]==f"ex4/aktkmk/aktkmk108{i+1}0/aktkmk108{i+1}0"
    names=u.native("EObjName",set(unique))
    handlers_obj=u.native("EObj",set(unique))
    assert [names[k]["Column0"] for k in sorted(unique)]==["探索地點","進入點","移動到立方魔法陣","移動到紅月"]
    assert [handlers_obj[k]["Column9"] for k in sorted(unique)]==[Q,854676,Q,Q]
    step,=[s for s in ref["steps"] if s["sequence"]==1]
    assert step["interaction"]=="Interact" and step["remaining_consumers"][0]["actor_id"]==2013357
    assert "actual scene number" in step["remaining_consumers"][0]["needs"]
    duty,=[s["remaining_consumers"][0]["known_step_fields"] for s in ref["steps"] if s["sequence"]==2 and s["interaction"]=="Duty"]
    assert duty["TerritoryId"]==1159 and duty["DutyOptions"]["ContentFinderConditionId"]==949
    assert duty["DutyOptions"]["Enabled"] is False and not any(s["sequence"]==3 for s in ref["steps"])
    chain,=[r for r in read(HAND/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==Q]
    fields=["stage","slot","eobj","level","handler","guide","zone","instanceZone","cfc","content"]
    assert [chain[x] for x in fields]==[2,8,2013364,9906958,854676,1900832,1159,1140,949,20089]
    result,=[r for r in read(HAND/"duty-return/verified.json")["bindings"] if r["quest"]==Q]
    trigger,=[r for r in read(HAND/"territory-branches/verified.json")["rows"] if r["quest"]==Q]
    assert result["sha256"]==trigger["sha256"]==receiver["sha256"]
    assert result["area"]==dict(stage=3,territory=959,pc=125,bit=1,needsSeqZero=True,
                                listener=dict(slot=12,end=2,condition=True,accept=False))
    assert trigger["predicate"]=="territory_and_unset_bit" and trigger["slots"]==[12]
    assert trigger["guard"]==[122,"SEQ_3",3] and trigger["priorMismatch"]==[
        [5,"SEQ_0",47],[47,"SEQ_1",95],[95,"SEQ_2",122]]
    assert q["TargetEnd"]==receiver["npc"]==1045757 and receiver["level"]==9943301 and receiver["slot"]==16
    assert q["GilReward"]==receiver["gil"]==4063 and q["OtherReward"]==receiver["extra"]==0
    assert receiver["mandatoryCount"]==0 and receiver["optionalCount"]==3
    item,=[x for x in read(HAND/"quest-reward-quality-audit/verified.json")["rows"] if x["id"]==Q]
    assert item["definitionHash"]==receiver["definitionHash"] and not item["issues"] and not item["items"]
    choices=item["optionalItems"]
    assert len(choices)==3
    for i,row in enumerate(choices):
        assert [row[k] for k in ("slot","item","count","hq","stain","canHq")]==[i,33918+i,1,False,0,False]
        assert [q[f"{k}[{i}]"] for k in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward",
            "OptionalItemStainReward")]==[33918+i,1,False,0]
    report=dict(issuers=issuers,layout=layout,handlers=handlers,markers=marks,journal=journal(),listeners=events,
        first=dict(eobj=2013357,level=9906229,area=1162,slot=3,sceneCandidates=[5,6,7],marker=9906230,
                   radius=606,distances=distances),
        transport=dict(toCube=dict(eobj=2013365,level=9906321,area=1162,slots=[11,14],announce=[True,False],
                                     questionCandidate=14),toMoon=dict(eobj=2013444,level=10034926,area=1159,slot=15,announce=False)),
        duty={x:chain[x] for x in fields},r10DutyEnabled=False,entryPop=9927068,
        returnEvent=dict(**result["area"],playerOnly=True,base=5020000,sceneCandidate=15,cutscene=3071,
                         pop=9906999,marker=9907000,announceChecksArea=False),
        report=dict(npc=1045757,level=9943301,slot=16,scene=19,gil=4063,choices=choices),
        open=["SEQ_0","active-placement","eligibility","travel","duty-mechanics","scene-dispatch",
              "return-order","scene-success","progression"],live=False,registered=False)
    (HERE/"verified.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    print(Q,[r["callbacks"]["acceptedPC"] for r in issuers],len(events),distances,report["returnEvent"],report["open"])


if __name__=="__main__":
    main()
