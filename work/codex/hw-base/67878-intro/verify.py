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
Q=67878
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

# Instance -> type, object, layer and byte offset.
EXPECTED={
    433:{6432926:(8,1017721,126126,5588),6432927:(8,1017722,126126,5676),6432928:(8,1017720,126126,5764)},
    155:{6432930:(8,1017723,126127,108980),6432931:(8,1017724,126127,109068),
         6432932:(8,1017725,126127,109156),6432933:(8,1017726,126127,109244),6445301:(40,0,126127,109332),
         6445302:(45,2007427,126127,109652),9616932:(8,1044904,126127,109720)}}
ARCHIVES={433:"ex1/020101/f6838cc9_0_00000bfa4a00.lgb",155:"ffxiv/020000/4c17cbf7_2_00004ae0c900.lgb"}
SETS={433:(111382,119936),155:(73777,)}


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
                    assert area!=155 or v["type"]!=8 or v["next4"]!=1017722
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
                assert [levels[k][x] for x in ("Type","Object","Territory")]==[kind,obj,area]
                assert math.dist(vector,xyz(levels[k]))<.001
                assert layer["name"]=={433:"QST_HeaVne101",155:"QST_HeaVne102"}[area]
                result[k]=dict(object=obj,area=area,kind=kind,level=k,position=vector,
                               offset=pos,layer=lid,layerName=layer["name"],layerSets=include)
    assert result.keys()==set().union(*EXPECTED.values())
    return dict(files=files,placements=result)


def journal():
    sheet="quest/023/HeaVne102_02342"
    h=Exh(sheet)
    texts={}
    for page,_ in h.pages:
        for i,_,_,_,body in load_page(sheet,page)[3]:
            if i not in (1,2,3,4,24,25,26,27,28):continue
            assert read_col(h,body,0).endswith(f"_TODO_{i-24:02}" if i>=24 else f"_SEQ_{i:02}")
            texts[i]=read_col(h,body,1)
    for k,w in [(24,"巨龍首營地"),(25,"耿直的騎兵"),(26,"塞爾法特爾溪谷"),(28,"阿爾菲諾"),(4,"庫爾札斯中央高地")]:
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
        start=post.branch(fn,0,"ACTOR0",seqs,tab)
        assert (start["pc"],start["actorPC"],start["prior"])==(5,8,{})
        gates[key]=dict(issuer=start,selectorPC=labels)
        if k==Q:
            assert labels=={"SEQ_0":5,"SEQ_1":41,"SEQ_2":71,"SEQ_3":107,"SEQ_4":134,"SEQ_FINISH":179 if accept else 161}
            for stage,symbol,addr in [(1,"ACTOR3",41),(2,"ACTOR4",71)]:
                gate=post.branch(fn,stage,symbol,seqs,tab)
                assert (gate["pc"],gate["actorPC"])==(addr,addr+3)
                assert gate["prior"]=={"SEQ_"+str(i):labels["SEQ_"+str(i)] for i in range(stage)}
                gates[key][symbol]=gate
            assert rc.endpoint(fn,seqs,tab,"ACTOR5")==receiver["events"][key]
            # Side actors answer events but are not the announced objective.
            for pc,symbol,after in [(65,"ACTOR2",end),(95,"ACTOR5",101),(101,"ACTOR6",end),
                                    (116,"ACTOR5",122),(122,"ACTOR4",128),(128,"ACTOR6",end)]:
                assert c.old.selector(ops,pc,3)==(symbol,after)
                assert ops[pc+3:pc+5]==[("LOADBOOL",7,int(accept),0),("RETURN",7,2,0)]
            assert c.old.selector(ops,137,3)==("BASE_ID_TERRITORY_TYPE",161 if accept else 143)
            if accept:
                assert c.old.selector(ops,140,2)==("OBJ_KIND_PC",158)
                assert ops[143:161]==[
                    ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0"),
                    ("EQ",0,7,8),("JMP",0,199,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
                    ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,155,0),
                    ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,199,0),
                    ("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,199,0)]
            else:
                assert ops[140:143]==[("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,181,0)]
            for pc,symbol,last in [(161 if accept else 143,"ACTOR5",False),(167 if accept else 149,"ACTOR4",False),
                                   (173 if accept else 155,"ACTOR6",True),(188 if accept else 170,"ACTOR4",False),
                                   (194 if accept else 176,"ACTOR6",True)]:
                assert c.old.selector(ops,pc,3)==(symbol,end if last else pc+6)
                assert ops[pc+3:pc+5]==[("LOADBOOL",7,int(accept),0),("RETURN",7,2,0)]
        else:
            assert labels=={"SEQ_0":5,"SEQ_1":41,"SEQ_3":71,"SEQ_FINISH":80}
    scenes={int(n[7:]):u.instructions(f) for n,f in reg.items() if n.startswith("OnScene")}
    pc=0 if k==Q else 3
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
        assert [tab[f"LOC_ACTOR{i}"] for i in range(4)]==[6432928,6432927,6432931,1017696]
        assert arguments(1,"BindCharacter",[["LOC_ACTOR0"],["LOC_ACTOR1"]])==[2,6]
        a=scenes[1]
        assert a[5]==("MOVE",3,8,0) and a[9]==("MOVE",4,8,0)
        created=[]
        assert calls(a,"CreateCharacter")==[10,20]
        for i,(p,anchor,direction,dist) in enumerate([(10,3,"BASE_BACK",5),(20,4,"BASE_RIGHT",.4)]):
            sym="ARRANGE_TYPE_"+direction
            assert a[p:p+4]==[("SELF",8,0,"CreateCharacter"),("GETTABLE",10,0,"LOC_ACTOR3"),
                              ("MOVE",11,anchor,0),("GETTABLE",12,0,sym)]
            assert a[p+4][:2]==("LOADK",13) and abs(a[p+4][2]-dist)<1e-6
            assert a[p+5:p+10]==[("CALL",8,6,2),("MOVE",5+i,8,0),("SELF",8,5+i,"Visible"),
                                  ("GETTABLE",10,0,"VISIBLE_HIDE"),("CALL",8,3,1)]
            refstep=projected[1][2+i*2]
            assert refstep["args"]==[dict(define="LOC_ACTOR3"),dict(result=1+i),dict(define=sym),dist]
            assert projected[1][i]["id"]==i+1 and projected[1][i]["method"]=="BindCharacter"
            created.append(dict(pc=p,npc=1017696,anchorLevel=tab[f"LOC_ACTOR{i}"],arrangement=direction,distance=dist,hidden=True))
        assert arguments(6,"BindCharacter",[["LOC_ACTOR2"]])==[0] and scenes[6][3]==("MOVE",3,4,0)
        for n in (4,6,12,16):
            assert not calls(scenes[n],"CreateCharacter")
            if n!=6:assert not calls(scenes[n],"BindCharacter")
        for n,who,name,count in [(1,"target","ALPHINAUD",8),(4,"target","ALPHINAUD",4),
                                (6,"target","CAVALRYA02342",3),(6,"$0","ALPHINAUD",2),(16,"target","ALPHINAUD",3)]:
            texts=[s["textKey"] for s in projected[n] if s["method"]=="Talk" and s["actor"]==who]
            assert len(texts)==count and all("_"+name+"_" in t and t in reg[f"OnScene{n:05}"].consts for t in texts)
        assert arguments(6,"ScreenImage",[["LOC_SCREENIMAGE0"]])==[89]
        assert arguments(6,"LogMessageContentOpen",[["INSTANCEDUNGEON0"]])==[95]
        prior,=[x for x in read(HAND/"duty-open-messages/verified.json")["rows"] if x["quest"]==Q]
        assert prior["sha256"]==digest and prior["message"]["scene"]==6 and prior["message"]["displayCfc"]==182
        assert prior["routeEnabled"] is False
        assert (tab["LOC_SCREENIMAGE0"],tab["INSTANCEDUNGEON0"],tab["CUT_SCENE_N_01"])==(442,46,1256)
        play,=arguments(12,"PlayCutScene",[["CUT_SCENE_N_01"]])
        assert calls(scenes[12],"BeginCutScene")[0]<play<calls(scenes[12],"EndCutScene")[0]
        _,admission=c.director(data,tab,seqs)
        assert list(admission)==[3] and admission[3]["content"]==46
        _,detail=rc.script(data)
        assert all(receiver[x]==y for x,y in detail.items()) and receiver["sha256"]==digest
        assert (detail["scene"],detail["rewardPC"],detail["completePC"],detail["skipPC"])==(16,48,54,56)
        assert not {"Menu","YesNo","CancelEventScene"}&set(reg["OnScene00016"].consts)
        evidence.update(talkScenes=[4,6],created=created,content=46,image=442,returnSceneCandidate=12,
                        cutscene=1256,playPC=play,admission=admission[3],reward=detail)
    else:
        symbols=["LOC_ACTOR3","LOC_ACTOR4","BIND_ACTOR01"]
        assert [tab[s] for s in symbols]==[6432932,6432933,9616932]
        assert arguments(1,"BindCharacter",[[s] for s in symbols])==[0,4,8]
        assert not calls(scenes[1],"CreateCharacter") and not calls(scenes[1],"IsQuestCompleted")
        for j,(pc,look) in enumerate(((3,19),(7,26),(11,33))):
            assert scenes[1][pc]==("MOVE",j+3,6,0) and scenes[1][look]==("SELF",6,j+3,"LookAt")
            assert projected[1][j]["args"]==[dict(define=symbols[j])]
    return evidence


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_OFFER"]==0 and seqs["SEQ_1"]==1 and seqs["SEQ_2"]==2
    assert not any(r["Column0"]=="SEQ_0" for r in u.native("EventSystemDefine",None).values())
    assert not any(r[2]=="SEQ_0" for r in read(c.branch.ARCHIVE/"tables/QuestDefineClient.json")["rows"])
    wanted={Q:(1017721,6432926,433),Q+1:(1017724,6432931,155)}
    quests=u.native("Quest",set(wanted))
    keys=set().union(*EXPECTED.values())|{6445578,6445303}
    levels=u.native("Level",keys,{"Type","Object","Territory","X","Y","Z","Radius"})
    assert levels.keys()==keys
    layout=placements(levels)
    data=tc("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],{1017720,1017721,1017722,1017723,1017724,1017725,1017726,1044904})
    handlers={k:sorted(i for i in row.values() if i) for k,row in data.items()}
    assert handlers[1017720]==handlers[1017721]==handlers[1017722]==[Q-1,Q]
    assert handlers[1017723]==[Q] and handlers[1017724]==handlers[1017725]==handlers[1017726]==[Q,Q+1]
    assert handlers[1044904]==[721702,1704171]
    source,=[x for x in read(HAND/"remaining-intros/verified.json")["quests"] if x["quest"]==Q]
    assert [x["matched"] for x in source["stages"]]==[[6432930],[6432932]]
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
        assert npc not in rows and 1044904 not in rows and 1017696 not in rows
        assert [i for i,x in enumerate(rows) if x and q[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0]==[0,1]
        proof=callbacks(k,index[str(k)],ref,tab,seqs,receiver)
        bound=[]
        for j,lid in enumerate([6432928,6432927] if k==Q else [6432932,6432933]):
            who=levels[lid]["Object"]
            assert tab[f"ACTOR{j+1}"]==who
            entry=c.listener(q,ref,0,who)
            assert entry["slot"]==j and entry["condition"]
            bound.append(dict(npc=who,level=lid,slot=j))
        if k==Q+1:bound.append(dict(npc=1044904,level=9616932,slot=None))
        issuers.append(dict(quest=k,npc=npc,level=level,area=area,prev=k-1,minimum=60,category=142,slot=None,
                            offerScene=0,acceptedScene=1,bound=bound,callbacks=proof,r10Line=line,
                            definitionHash=old["definitionHash"]))
    q=quests[Q]
    ref=refs[Q][1]
    tab=u.params(q,"QuestParams",50,"ScriptArg")
    assert [tab[k] for k in ("ACTOR3","ACTOR4","ACTOR5","ACTOR6","ACTOR7","POPRANGE0","TERRITORYTYPE0")]==[
        1017723,1017725,1017724,1017726,5010000,6445301,155]
    marks=[(q[f"TodoParams[{j}].ToDoCompleteSeq"],q[f"TodoParams[{j}].ToDoLocation[0]"]) for j in range(5)]
    assert marks==[(1,6432930),(2,6432932),(3,6445578),(4,6445303),(255,6432931)]
    assert [(levels[x]["Type"],levels[x]["Territory"]) for x in (6445578,6445303,6445301)]==[(51,1113),(51,155),(40,155)]
    events={}
    for stage,start,entities in [(0,0,[1017720,1017722]),(1,2,[1017723,1017722]),(2,4,[1017725,1017724,1017726]),
                                 (3,7,[5010000,1017724,1017725,1017726]),(4,11,[5020000,1017724,1017725,1017726]),
                                 (255,15,[1017724,1017725,1017726])]:
        for slot,obj in enumerate(entities,start):
            entry=c.listener(q,ref,stage,obj)
            assert entry["slot"]==slot and entry["condition"] and not entry["accept"]
            behavior=q[f"QuestListenerParams[{slot}].Behavior"]
            assert behavior==(30025 if slot in (2,4,15) else 0)
            events[slot]=dict(stage=stage,object=obj,behavior=behavior,**entry)
    assert not any(q[f"QuestListenerParams[{i}].Listener"] for i in range(18,64))
    assert u.native("Cutscene",{1256})[1256]["Column0"]=="ex1/heavne/heavne10210/heavne10210"
    assert u.native("EObjName",{2007427})[2007427]["Column0"]=="進入點"
    assert u.native("EObj",{2007427})[2007427]["Column9"]==853314
    assert [(s["sequence"],s["remaining_consumers"][0]["actor_id"]) for s in ref["steps"] if s["interaction"]=="Interact"]==[
        (1,1017723),(2,1017725)]
    duty,=[s["remaining_consumers"][0]["known_step_fields"] for s in ref["steps"] if s["sequence"]==3 and s["interaction"]=="Duty"]
    assert duty["TerritoryId"]==155 and duty["DutyOptions"]["ContentFinderConditionId"]==182
    assert duty["DutyOptions"]["Enabled"] is False and not any(s["sequence"]==4 for s in ref["steps"])
    chain,=[r for r in read(HAND/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==Q]
    fields=["stage","slot","eobj","level","handler","guide","zone","instanceZone","cfc","content"]
    assert [chain[x] for x in fields]==[3,7,2007427,6445302,853314,1900660,155,1113,182,46]
    result,=[r for r in read(HAND/"duty-return/verified.json")["bindings"] if r["quest"]==Q]
    trigger,=[r for r in read(HAND/"territory-branches/verified.json")["rows"] if r["quest"]==Q]
    assert result["sha256"]==trigger["sha256"]==receiver["sha256"]
    assert result["area"]==dict(stage=4,territory=155,pc=137,bit=1,needsSeqZero=True,
                                listener=dict(slot=11,end=3,condition=True,accept=False))
    assert trigger["predicate"]=="territory_and_unset_bit" and trigger["slots"]==[11]
    assert trigger["guard"]==[134,"SEQ_4",4] and trigger["priorMismatch"]==[
        [5,"SEQ_0",41],[41,"SEQ_1",71],[71,"SEQ_2",107],[107,"SEQ_3",134]]
    assert q["TargetEnd"]==receiver["npc"]==1017724 and receiver["level"]==6432931 and receiver["slot"]==15
    assert q["GilReward"]==receiver["gil"]==5000 and q["OtherReward"]==receiver["extra"]==0
    assert receiver["mandatoryCount"]==1 and receiver["optionalCount"]==0
    item,=[x for x in read(HAND/"quest-reward-quality-audit/verified.json")["rows"] if x["id"]==Q]
    assert item["definitionHash"]==receiver["definitionHash"] and not item["issues"] and not item["optionalItems"]
    fixed,=item["items"]
    assert [fixed[k] for k in ("slot","item","count","hq","stain","canHq")]==[0,16818,1,False,0,False]
    assert (q["Reward[0]"],q["ItemCountReward[0]"],q["RewardStain[0]"])==(16818,1,0)
    report=dict(issuers=issuers,layout=layout,handlers=handlers,markers=marks,journal=journal(),listeners=events,
        first=dict(npc=1017723,level=6432930,area=155,slot=2,sceneCandidate=4,binds=[]),
        second=dict(npc=1017725,level=6432932,area=155,slot=4,sceneCandidate=6,binds=[6432931]),
        duty={x:chain[x] for x in fields},r10DutyEnabled=False,
        returnEvent=dict(**result["area"],playerOnly=True,base=5020000,sceneCandidate=12,cutscene=1256,
                         pop=6445301,marker=6445303,announceChecksArea=False),
        report=dict(npc=1017724,level=6432931,slot=15,scene=16,gil=5000,item=fixed),
        open=["SEQ_0","active-placement","eligibility","travel","duty-mechanics","scene-dispatch",
              "scene-success","progression"],live=False,registered=False)
    (HERE/"verified.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    print(Q,[r["callbacks"]["acceptedPC"] for r in issuers],len(events),report["returnEvent"],report["open"])


if __name__=="__main__":
    main()
