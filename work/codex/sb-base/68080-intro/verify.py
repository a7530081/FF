"""Read only local TC tables, raw quest callbacks and layout archives. R10 supplies leads only."""
import gzip
import importlib.util
import json
import math
import struct
import sys
from hashlib import sha256
from pathlib import Path

HERE=Path(__file__).resolve().parent
W=HERE.parents[1]
H=W/"expansion-handoff"
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location("intro",H/"contact-duty-intro/verify.py")
intro=importlib.util.module_from_spec(spec)
spec.loader.exec_module(intro)
p=intro.prev
local=intro.local
src=p.src
read=src.read
Q,N=68080,68081
# stage, todo index, object, level, listener slot, first branch PC, (base,handler,handler-index) pairs
GROUPS=[
    (1,0,2009011,7021926,7,74,[(7553,853695,1),(7554,853605,1)]),
    (2,1,2009012,7021927,15,146,[(8045,853701,2),(8033,853702,1)]),
    (4,3,2009013,7021928,28,266,[(8040,853705,1),(7568,853620,0)])]
ENEMIES=set(range(7021931,7021937))
LEVELS={6858935:1020645,6992968:1023606,6905897:1020437,6992969:1023607,6905400:1022346,
        7021926:2009011,7021927:2009012,6858973:1020646,7021928:2009013,6865502:2008212,
        6865505:2008215,6858974:1020647,6858976:1020648,6858978:1020650,6859093:1020656}


def hints(levels):
    routes={}
    with gzip.open(p.branch.ROUTES,"rt",encoding="utf8") as f:
        for i,line in enumerate(f,1):
            if i<2545:continue
            if i>2546:break
            r=json.loads(line)
            assert r["quest_id"]==65535+i and r["official_server_progression_verified"] is False
            routes[r["quest_id"]]=r
    out=[]
    points=[6992968,7021926,7021927,6858973,7021928,6865502,None,6858974,6858976,6859093]
    with gzip.open(local.R10,"rt",encoding="utf8") as f:
        for i,line in enumerate(f,1):
            if i<12995:continue
            if i>13004:break
            r=json.loads(line)
            j=i-12995
            n=Q if j<8 else N
            seq=[0,1,2,3,4,5,6,255,0,255][j]
            link=routes[n]["steps"][j if j<8 else j-8]
            step=r["step"]
            kind=step["InteractionType"]
            assert r["runtime_verified"] is False and step["TerritoryId"]==620
            assert (r["quest_id"],r["sequence_value"],link["sequence"],link["interaction"])==(n,seq,seq,kind)
            lv=points[j]
            result=dict(line=i,quest=n,stage=seq,kind=kind,level=lv)
            if lv is None:
                assert kind=="Duty" and step["DutyOptions"]["ContentFinderConditionId"]==242
            else:
                diff=math.dist(intro.xyz(levels[lv]),intro.xyz(step["Position"]))
                assert levels[lv]["Object"]==step["DataId"] and diff<.05
                result["delta"]=round(diff,6)
            if kind=="Combat":
                enemies=next(row[-1] for row in GROUPS if row[0]==seq)
                assert sorted(step["KillEnemyDataIds"])==sorted(b for b,_,_ in enemies)
                assert sorted(link["remaining_consumers"][0]["enemy_ids"])==sorted(step["KillEnemyDataIds"])
                assert step["EnemySpawnType"]=="AfterInteraction"
                result["bases"]=step["KillEnemyDataIds"]
            out.append(result)
    assert [len(routes[n]["steps"]) for n in (Q,N)]==[8,2] and len(out)==10
    pack=W.parents[2]/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/enemies/data"
    assoc={}
    with gzip.open(pack/"enemy_quest_associations.jsonl.gz","rt",encoding="utf8") as f:
        for i,line in enumerate(f,1):
            r=json.loads(line)
            if r["quest_id"]==Q:
                assert r["relation"]=="table_handler_association_not_battle_spawn"
                key=(r["bnpc_base_id"],r["array_event_handler_id"],r["slot"])
                assert key not in assoc
                assoc[key]=i
    assert len(assoc)==6
    with gzip.open(pack/"spawn_candidates.jsonl.gz","rt",encoding="utf8") as f:
        assert not any(json.loads(line)["instance_id"] in ENEMIES for line in f)
    return routes,out,assoc


def layout(levels):
    u32=local.u32
    path="bg/"+intro.rows("TerritoryType",["Bg"],{620})[620]["Bg"]
    lvb,_=local.archives.read(path+".lvb")
    table=20+u32(lvb,40)
    keys=[local.cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
    assert len(keys)==6
    placed=[]
    for key in keys:
        data,_=local.archives.read(key)
        assert all(struct.pack("<I",i) not in data for i in ENEMIES)
        if not key.endswith("/planevent.lgb"):continue
        g,=local.parse(data,objects=True)["groups"]
        for layer in g["layers"]:
            for obj in layer.get("objects",[]):
                lv=obj["id"]
                if lv not in LEVELS:continue
                r=levels[lv]
                at=obj["at"]
                assert (r["Territory"],r["Type"],r["Object"])==(620,8 if LEVELS[lv]<2000000 else 45,LEVELS[lv])
                assert (u32(data,at),u32(data,at+4),u32(data,at+48))==(r["Type"],lv,r["Object"])
                assert math.dist(struct.unpack_from("<3f",data,at+12),intro.xyz(r))<.002
                assert layer["id"]=={6858935:132437,6859093:132442}.get(lv,132439)
                placed.append(dict(level=lv,base=r["Object"],layer=layer["id"],offset=at))
    assert sorted(x["level"] for x in placed)==sorted(LEVELS)
    return dict(checked=keys,enemyMatches=0,planevent=placed)


def callbacks(q,meta,ref):
    path=(p.branch.ARCHIVE/meta["raw"]).resolve()
    assert (p.branch.ARCHIVE/"raw/luac").resolve() in path.parents and path.suffix==".luac"
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==meta["sha256"] and meta["sha256"] in ref["callback_source_hashes"]
    tree={f.path:f for f in src.iter_protos(src.parse(raw))}
    fs={}
    consts={}
    for f in tree.values():
        ops=src.instructions(f)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[3]==a[1]:
                fn=tree[f"{f.path}.{a[2]}"]
                assert b[2] not in fs
                fs[b[2]]=src.instructions(fn)
                consts[b[2]]=fn.consts
    key=f"quest/025/StmBda{618+q-Q}_0{q-65536}"
    hdr=intro.Exh(key)
    texts={i:(intro.read_col(hdr,b,0),intro.read_col(hdr,b,1))
           for pg,_ in hdr.pages for i,_,_,_,b in intro.load_page(key,pg)[3]}
    return raw,fs,consts,texts


def listener(row,ref,slot,stage,base,condition=0):
    prefix=f"QuestListenerParams[{slot}]."
    expected=[stage,base,3 if condition else 0,condition]
    assert [row[prefix+c] for c in ("ActorSpawnSeq","Listener","ConditionType","ConditionValue")]==expected
    raw,=[r for r in ref["raw_listeners"] if r["slot"]==slot]
    assert [raw[c] for c in ("actor_spawn_seq","listener_raw","condition_type","condition_value")]==expected


def kill_rows(t,tab,ref,levels,fs,cs,texts,links):
    handlers=src.native("BNpcBase",{b for *_,pair in GROUPS for b,_,_ in pair},{"Column11"})
    array=src.native("ArrayEventHandler",{r["Column11"] for r in handlers.values()})
    checked=fs["IsTodoChecked"]
    balloons=fs["GetBalloonTalkArgs"]
    assert balloons[5:7]==[("SELF",7,2,"GetLayoutId"),("CALL",7,2,2)]
    result=[]
    for i,(stage,todo,obj,level,slot,pc,pair) in enumerate(GROUPS):
        assert tab[f"EOBJECT{i}"]==obj and levels[level]["Object"]==obj
        assert t[f"TodoParams[{todo}].ToDoQty"]==2 and "討伐出現的敵人" in texts[24+todo][1]
        listener(t,ref,slot,stage,obj)
        for name in ("IsAcceptEvent","IsAnnounce"):
            ops=fs[name]
            assert ops[pc-3:pc]==p.callbacks.seq(stage,[143,215,335][i])
            assert ops[pc:pc+13]==[("GETTABLE",7,0,f"EOBJECT{i}"),("EQ",0,3,7),("JMP",0,pc+13,0),
                ("SELF",7,1,"GetQuestBitFlag8"),("MOVE",9,5,0),("LOADK",10,1,0),("CALL",7,4,2),
                ("EQ",1,7,False),("JMP",0,pc+10,0),("LOADBOOL",7,0,1),("LOADBOOL",7,1,0),
                ("RETURN",7,2,0),("JMP",0,len(ops)-3,0)]
        at=15+11*todo
        assert checked[at-5]==("EQ",0,2,todo) and checked[at-3]==("SELF",5,1,"GetQuestUI8AL")
        assert checked[at]==("LE",1,261,5) and cs["IsTodoChecked"][261-256]==2
        assert checked[at+1:at+5]==[("JMP",0,at+3,0),("LOADBOOL",5,0,1),("LOADBOOL",5,1,0),("RETURN",5,2,0)]
        arg=[11,17,31][i]
        assert fs["GetTodoArgs"][arg:arg+5]==[("EQ",0,2,todo),("JMP",0,arg+6,0),
            ("LOADK",5,0,0),("LOADK",6,0,0),("RETURN",5,3,0)]
        members=[]
        for j,(base,handler,hslot) in enumerate(pair):
            ix=2*i+j
            lv=7021931+ix
            key="ENEMY"+str(ix)
            assert tab[key]==lv
            listener(t,ref,slot+1+j,stage,base,lv)
            r=levels[lv]
            assert (r["Territory"],r["Map"],r["Type"],r["Object"])==(620,368,9,base)
            assert handlers[base]["Column11"]==handler and array[handler][f"Column{hslot}"]==Q
            link=links[base,handler,f"Data[{hslot}]"]
            position=pc+13*(1+j)
            for name in ("IsAcceptEvent","IsAnnounce"):
                ops=fs[name]
                assert ops[position:position+13]==[
                    ("GETTABLE",7,0,key),("EQ",0,4,7),("JMP",0,position+13,0),("LOADK",7,2,0),
                    ("SELF",8,1,"GetQuestUI8AL"),("MOVE",10,5,0),("CALL",8,3,2),("LT",1,8,7),
                    ("JMP",0,position+10,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),("RETURN",9,2,0),
                    ("JMP",0,len(ops)-3,0)]
            bp=[13,26,42,55,75,82][ix]
            text=[64,65,68,69,None,73][ix]
            assert balloons[bp:bp+2]==[("GETTABLE",10,0,key),("EQ",0,7,10)]
            assert balloons[bp+3]==("GETTABLE",10,0,"BALLOON_TALK_TIMING_POP")
            if text is None:assert balloons[bp+6]==("JMP",0,110,0)
            else:assert balloons[bp+6]==("GETTABLE",10,0,texts[text][0]) and texts[text][1]
            members.append(dict(enemy=ix,base=base,level=lv,slot=slot+1+j,pc=position,
                xyz=[round(v,4) for v in intro.xyz(r)],handler=handler,handlerSlot=hslot,
                referencedElsewhere=[v for v in array[handler].values() if type(v)==int and v>0 and v!=Q],
                r10Link=link,balloonPC=bp,balloonTextRow=text))
        result.append(dict(stage=stage,todo=todo,quantity=2,slot=slot,obj=obj,level=level,pc=pc,
                           priorBit1=False,enemyALBelow=2,todoALAtLeast=2,todoPC=at,members=members))
    logScenes=[10,12,14,21,23,25,37,39,41]
    for scene in logScenes:
        ops=fs[f"OnScene{scene:05}"]
        assert ops==fs["OnScene00010"] and [a[3] for a in ops if a[0]=="SELF"]==[
            "IsBattleNpcOwner","IsBattleNpcTriggerOwner","LogMessage"]
    return result,logScenes


def collect():
    tc=src.native("Quest",{Q-1,Q,N})
    levels=src.native("Level",set(LEVELS)|ENEMIES|{6870943,10191428})
    assert [levels[i]["Territory"] for i in (6870943,10191428)]==[1145,620]
    assert tc[Q-1]["TargetEnd"]==levels[6858935]["Object"]==1020645
    assert tc[Q-1]["TodoParams[1].ToDoLocation[0]"]==6858935
    routes,steps,links=hints(levels)
    meta=read(H/"objective-args/sources.json")
    data={n:callbacks(n,meta[str(n)],routes[n]) for n in (Q,N)}
    tables={n:src.params(tc[n],"QuestParams",50,"ScriptArg") for n in (Q,N)}
    rows=[]
    for n,giver,issuer,lvs,slots,receiver,end,slot,actor,acceptPC,scene,payPC,gil,items in [
        (Q,1023606,6992968,[6905897,6992969,6905400],[2,5,6],1020647,6858974,46,16,227,57,64,4101,
            [18676,18682,18688,18700,5633]),
        (N,1020648,6858976,[6858974,6858978],[0,1],1020656,6859093,4,5,522,6,20,565,
            [18694,18706,18712,5668])]:
        _,fs,_,texts=data[n]
        t=tc[n]
        tab=tables[n]
        assert [t[k] for k in ("PreviousQuest[0]","ClassJobLevel[0]","ClassJobCategory0","IssuerStart",
               "IssuerLocation","TargetEnd","GilReward")]==[n-1,69,142,giver,issuer,receiver,gil]
        assert tab["ACTOR0"]==giver and tab[f"ACTOR{actor}"]==receiver and levels[end]["Object"]==receiver
        assert not any(t[f"QuestListenerParams[{j}].ActorSpawnSeq"]==0 and
                       t[f"QuestListenerParams[{j}].Listener"]==giver for j in range(64))
        listener(t,routes[n],slot,255,receiver)
        todo=[(t[f"TodoParams[{j}].ToDoCompleteSeq"],t[f"TodoParams[{j}].ToDoLocation[0]"])
              for j in range(8) if t[f"TodoParams[{j}].ToDoCompleteSeq"]]
        assert todo==([(1,7021926),(2,7021927),(3,6858973),(4,7021928),(5,6865502),
                      (6,6870943),(7,10191428)] if n==Q else [])+[(255,end)]
        for name in ("IsAcceptEvent","IsAnnounce"):
            f=fs[name]
            assert f[5:8]==p.callbacks.seq(0,71 if n==Q else 53)
            assert f[8:29]==intro.guard(8,3,"ACTOR0",len(f)-3)
            at=(440 if name=="IsAcceptEvent" else 422) if n==Q else 56
            assert f[at-3:at]==[("GETTABLE",7,0,"SEQ_FINISH"),("EQ",0,6,7),("JMP",0,len(f)-3,0)]
            assert f[at:at+6]==p.callbacks.plain(f"ACTOR{actor}",True,at+6,len(f)-3)
        assert fs["OnScene00000"][3]==("SELF",3,0,"QuestOffer")
        first=fs["OnScene00001"]
        assert [i for i,a in enumerate(first) if a[0] in ("JMP","RETURN")]==[len(first)-1]
        assert first[acceptPC][3]=="QuestAccepted" and first[acceptPC+1][0]=="CALL"
        bound=[]
        for j,(lv,s) in enumerate(zip(lvs,slots,strict=True)):
            pc=j*4
            key=f"BIND_ACTOR_{j+1:02}"
            assert first[pc][3]=="BindCharacter" and first[pc+1][3]==key and first[pc+2][0]=="CALL"
            assert tab[key]==lv
            listener(t,routes[n],s,0,levels[lv]["Object"])
            bound.append(dict(pc=pc,level=lv,actor=levels[lv]["Object"],slot=s))
        last=fs[f"OnScene{scene:05}"]
        assert last[payPC:payPC+8]==[("SELF",3,0,"QuestReward"),("MOVE",5,2,0),("MOVE",6,1,0),
             ("CALL",3,4,3),("TEST",3,0,0),("JMP",0,payPC+8,0),("SELF",5,0,"QuestCompleted"),("CALL",5,2,1)]
        rewards=[(t[f"OptionalItemReward[{j}]"],t[f"OptionalItemCountReward[{j}]"],t[f"OptionalItemIsHQReward[{j}]"])
                 for j in range(5) if t[f"OptionalItemReward[{j}]"]]
        assert rewards==[(x,1,True) for x in items[:-1]]+[(items[-1],3,False)]
        rows.append(dict(id=n,raw=meta[str(n)]["raw"],sha256=meta[str(n)]["sha256"],previous=n-1,
            minimum=69,category=142,issuer=giver,level=issuer,slot=None,acceptPC=acceptPC,bind=bound,
            firstStage=todo[0][0],report=dict(actor=receiver,level=end,slot=slot,scene=scene,rewardPC=payPC,
            completePC=payPC+6,cancelJump=payPC+8,gil=gil,choices=rewards)))
    raw,fs,cs,texts=data[Q]
    t=tc[Q]
    tab=tables[Q]
    groups,ownership=kill_rows(t,tab,routes[Q],levels,fs,cs,texts,links)
    for stage,slot,base in [(3,23,1020646),(5,36,2008212),(6,42,5010000),(7,45,5020000)]:
        listener(t,routes[Q],slot,stage,base)
    for name in ("IsAcceptEvent","IsAnnounce"):
        f=fs[name]
        assert f[218:239]==intro.guard(218,3,"ACTOR12",len(f)-3)
        assert f[338:359]==intro.guard(338,3,"EOBJECT3",len(f)-3)
        assert f[392:398]==p.callbacks.plain("BASE_ID_PLAYER",True,398,len(f)-3)
    assert tab["ACTOR12"]==1020646 and "絲塔克" in texts[26][1]
    assert fs["OnScene00031"][6][3].endswith("STARKWOAD_000_026") and "張望" in texts[28][1]
    e=src.native("EObj",{2009011,2009012,2009013,2008212,2008215},{"Column9"})
    assert all(e[i]["Column9"]==Q for i in (2009011,2009012,2009013,2008212))
    assert e[2008215]["Column9"]==853508
    assert src.native("ArrayEventHandler",{853508},{"Column0"})[853508]["Column0"]==1900690
    assert src.native("InstanceContentGuide",{1900690},{"Column0"})[1900690]["Column0"]==55
    assert intro.rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],{242})[242]==dict(
        Content=55,ContentLinkType=1,TerritoryType=1145)
    opening=fs["OnScene00048"]
    spawn=[j for j,a in enumerate(opening) if a[0]=="SELF" and a[3]=="CreateCharacter"]
    created=[tab[opening[j+1][3]] for j in spawn]
    assert spawn==[19,37,55,73] and created==[1011887,1011887,1019541,1021989]
    assert [opening[i][3] for i in (440,441,448,449)]==["ScreenImage","SCREENIMAGE0","LogMessageContentOpen","INSTANCEDUNGEON0"]
    assert tab["SCREENIMAGE0"]==495 and tab["INSTANCEDUNGEON0"]==55
    seqs={r["Column0"]:r["Column1"] for r in src.native("QuestSystemDefine",None).values()}
    assert all(seqs[f"SEQ_{j}"]==j for j in range(1,8)) and seqs["SEQ_FINISH"]==255
    _,rules=p.director(raw,tab,seqs)
    assert rules=={6:dict(pc=6,constant="INSTANCEDUNGEON0",content=55)}
    ops=fs["IsAcceptEvent"]
    assert [ops[i][3] for i in [410,413,416,419,421,424]]==[
        "SEQ_7","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType","TERRITORYTYPE0","GetQuestBitFlag8"]
    assert tab["TERRITORYTYPE0"]==620 and ops[426]==("LOADK",11,1,0) and ops[428][3] is False
    assert ops[434:436]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    movies=fs["OnScene00056"]
    assert [tab[movies[i+1][3]] for i,a in enumerate(movies) if a[0]=="SELF" and a[3]=="PlayCutScene"]==[1475,1476]
    return dict(base="e9b4c57",registered=False,live=False,quests=rows,stages=groups,ownerLogCandidates=ownership,
        talk=dict(stage=3,level=6858973,actor=1020646,slot=23,scene=31),
        opening=dict(stage=5,level=6865502,actor=2008212,slot=36,scene=48,created=created,image=495),
        duty=dict(stage=6,level=6865505,actor=2008215,handler=853508,index=0,guide=1900690,
                  slot=42,cfc=242,content=55,zone=1145),
        returnArea=dict(stage=7,slot=45,source=5020000,area=620,scene=56,movies=[1475,1476]),
        layout=layout(levels),r10Steps=steps,r10SpawnMatches=0,
        open=["scene-dispatch","actual-spawns","BNpcName","ownership","death-credit","counter-reset",
              "duty-verdict","player-return","payment","live"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    out=collect()
    (HERE/"verified.json").write_text(json.dumps(out,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(dict(pairs=len(out["stages"]),levels=sum(len(g["members"]) for g in out["stages"]),
               layout=len(out["layout"]["planevent"]),cfc=out["duty"]["cfc"],next=out["quests"][1]["firstStage"]))
