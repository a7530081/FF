"""Read the local TC table, LGB, cutb and registered Lua callbacks. Never execute game code."""
from hashlib import sha256
import gzip
import importlib.util
import json
import math
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
W=HERE.parents[1]
H=W/"expansion-handoff"
Q,N=67890,67891
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location("intro",H/"contact-duty-intro/verify.py")
intro=importlib.util.module_from_spec(spec)
spec.loader.exec_module(intro)
from exdio import Exh,load_page,read_col
p=intro.prev
src=p.src
read=src.read
rows=p.terms.rows
plain=p.callbacks.plain
PATH=[6449998,4498853,6472078,6471088,6471041,6487403,6487393,6471034,6471038,4498853,6472113]
LAYOUT={156:[6449998,6449999,4498853],152:[6471034,6471038,6471041,6471088,6487393,6487403,6487409,6495212,6647699],
        351:[6472078,6572669,6472113,4498659]}
STEPS=[(0,1018020,6449998,None,[0,1]),(1,5020000,6487638,1,[3]),(2,1018022,6472078,2,[4]),
       (3,1018023,6471088,9,[11]),(4,1018024,6471041,16,[18,19]),(5,1018025,6487403,18,[21,22]),
       (255,1018026,6471034,26,[29])]
BIND=[(0,1,0,1,6449999,1018021,0),(5,21,3,2,6495212,1018010,20)]
CREATE=[(Q,3,[18,32,46,60,77,86,103,115,127],[2,3,4,0,1,5,6,7,0]),
        (Q,11,[36,59,79,99,119,136],[7,6,4,1,0,0]),(Q,18,[16],[5]),
        (Q,29,[30,50,70,87,107],[4,8,9,5,1]),(N,7,[16,34,58,79,100],[0,3,1,2,4])]


def hints(levels):
    refs={}
    with gzip.open(p.branch.ROUTES,"rt",encoding="utf8") as f:
        for n,line in enumerate(f,1):
            if n<2355:continue
            if n>2356:break
            x=json.loads(line)
            assert x["quest_id"]==65535+n and x["official_server_progression_verified"] is False
            refs[x["quest_id"]]=x
    assert [s["sequence"] for s in refs[Q]["steps"]]==[0,1,2,3,4,5,6,255]
    assert [s["sequence"] for s in refs[N]["steps"]]==[0,255,255]
    records=[]
    with gzip.open(intro.local.R10,"rt",encoding="utf8") as f:
        for n,line in enumerate(f,1):
            if n<11927:continue
            if n>11937:break
            j=n-11927
            r=json.loads(line)
            q=Q if j<8 else N
            step=r["step"]
            lv=PATH[j]
            kind=["AcceptQuest","Interact","Interact","Interact","Interact","Interact","Duty","CompleteQuest","AcceptQuest","Interact","CompleteQuest"][j]
            seq=[0,1,2,3,4,5,6,255,0,255,255][j]
            assert (r["quest_id"],r["sequence_value"],step["InteractionType"])==(q,seq,kind)
            assert r["runtime_verified"] is False and step["TerritoryId"]==levels[lv]["Territory"]
            link=refs[q]["steps"][j if j<8 else j-8]
            assert (link["sequence"],link["interaction"])==(seq,kind)
            v=dict(line=n,quest=q,seq=seq,kind=kind)
            if kind=="Duty":
                assert step["DutyOptions"]["ContentFinderConditionId"]==219
                assert step["DutyOptions"]["Enabled"] is True
            else:
                distance=math.dist(intro.xyz(levels[lv]),intro.xyz(step["Position"]))
                assert distance<.05 and levels[lv]["Object"]==step["DataId"]
                v.update(level=lv,delta=round(distance,6))
            if lv==4498853:assert step["TargetTerritoryId"]==351
            records.append(v)
    assert len(records)==11
    return refs,records


def placement(levels):
    u32=intro.local.u32
    bg=rows("TerritoryType",["Bg"],set(LAYOUT))
    points=[]
    for zone,need in LAYOUT.items():
        path="bg/"+bg[zone]["Bg"]
        lvb,_=intro.local.archives.read(path+".lvb")
        head=20+u32(lvb,32)
        first=head+u32(lvb,head)
        sets={u32(lvb,first+28*i+4):u32(lvb,first+28*i+16) for i in range(u32(lvb,head+4))}
        key=path.rsplit("/",1)[0]+"/planevent.lgb"
        table=20+u32(lvb,40)
        assert key in [intro.local.cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
        data,_=intro.local.archives.read(key)
        group,=intro.local.parse(data,objects=True)["groups"]
        for layer in group["layers"]:
            for obj in layer.get("objects",[]):
                i=obj["id"]
                if i not in need:continue
                at=obj["at"]
                base=layer["at"]
                ref=base+u32(data,base+20)
                kind,offset,count=struct.unpack_from("<3I",data,ref)
                assert (kind,offset)==(1,12)
                ids=list(struct.unpack_from(f"<{count}I",data,ref+offset))
                if zone==351:
                    if i==4498659:
                        assert (count,layer["id"],at,u32(data,at),u32(data,at+4))==(51,96703,1512,40,i)
                        assert {126171,96651}<=set(ids) and {sets[x] for x in ids}=={351} and i not in levels
                        pos=struct.unpack_from("<3f",data,at+12)
                        assert math.dist(pos,(0,2,22.5))<.001
                        points.append(dict(level=None,layout=i,kind=40,zone=zone,path=key,offset=at,layer=layer["id"],
                                           sets=count,position=pos))
                        continue
                    assert set(ids)=={126171,96651} and count==2
                else:assert ids==([67909] if zone==152 else [73541])
                assert {sets[x] for x in ids}=={zone}
                level=levels[i]
                assert (u32(data,at),u32(data,at+4))==(level["Type"],i) and level["Territory"]==zone
                if level["Type"] in (8,45):assert u32(data,at+48)==level["Object"]
                assert math.dist(struct.unpack_from("<3f",data,at+12),intro.xyz(level))<.002
                points.append(dict(level=i,actor=level["Object"],zone=zone,path=key,offset=at,layer=layer["id"],sets=ids))
    assert sorted(x["level"] or x["layout"] for x in points)==sorted(set().union(*LAYOUT.values()))
    return points


def callbacks(q,ref,meta):
    f=(p.branch.ARCHIVE/meta["raw"]).resolve()
    assert (p.branch.ARCHIVE/"raw/luac").resolve() in f.parents and f.suffix==".luac"
    raw=f.read_bytes()
    assert sha256(raw).hexdigest()==meta["sha256"] and meta["sha256"] in ref["callback_source_hashes"]
    files={fn.path:fn for fn in src.iter_protos(src.parse(raw))}
    fs={}
    for fn in files.values():
        ops=src.instructions(fn)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[3]==a[1]:
                assert b[2] not in fs
                fs[b[2]]=src.instructions(files[f"{fn.path}.{a[2]}"])
    pc=3
    assert fs["OnScene00000"][pc:pc+11]==[
        ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
        ("TEST",3,0,0),("JMP",0,pc+9,0),("LOADK",3,1,0),("RETURN",3,2,0),
        ("JMP",0,pc+11,0),("LOADK",3,0,0),("RETURN",3,2,0)]
    for name in ("IsAcceptEvent","IsAnnounce"):
        ops=fs[name]
        end=len(ops)-3
        assert ops[:5]==p.old.HEADER and ops[5:8]==p.callbacks.seq(0,35 if q==Q else 59)
        assert ops[8:29]==intro.guard(8,3,"ACTOR0",end) and ops[23][3] is False
        for j in range(1 if q==Q else 5):
            at=29+6*j
            assert ops[at:at+6]==plain(f"ACTOR{1+j}",name=="IsAcceptEvent",at+6 if q==N and j<4 else end,end)
    first=fs["OnScene00001"]
    assert [i for i,o in enumerate(first) if o[0] in ("JMP","RETURN")]==[len(first)-1]
    assert not any(o[0]=="SELF" and o[3] in ("Menu","YesNo","CancelEventScene") for o in first)
    key=f"quest/023/HeaVnf{104+q-Q}_0{q-65536}"
    h=Exh(key)
    texts={i:(read_col(h,b,0),read_col(h,b,1)) for pg,_ in h.pages for i,_,_,_,b in load_page(key,pg)[3]}
    return raw,fs,texts


def area(ops,pc):
    end=len(ops)-3
    assert ops[pc:pc+24]==[
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,end if pc==38 else pc+24,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,pc+21,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0" if pc==38 else "TERRITORYTYPE1"),
        ("EQ",0,7,8),("JMP",0,end,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,pc+18,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,end,0),
        ("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,end,0)]
    assert ops[pc+15][3] is False


def doorway(tc,levels):
    assert all(tc[q][f"QuestListenerParams[{i}].Listener"]!=2002881 for q in (Q,N) for i in range(64))
    assert src.native("EObjName",{2002881},{"Column0"})[2002881]["Column0"]=="進入石之家"
    assert src.native("EObj",{2002881},{"Column9"})[2002881]["Column9"]==852392
    links=src.native("ArrayEventHandler",{852392})[852392]
    assert [links[f"Column{i}"] for i in range(16)]==[1703951,1703938,131144]+[0]*13
    story=src.native("Story",{1703951,1703938,1703968})
    assert set(story)=={1703951,1703938,1703968}
    assert [story[1703968][f"Column{i}"] for i in (1861,773,774,335,336)]==[351,Q,Q,Q,N]
    warp=src.native("Warp",{131144})[131144]
    assert (warp["Column0"],warp["Column1"],warp["Column11"])==(4498659,351,"要進入石之家嗎？")
    assert [(levels[k]["Object"],levels[k]["Type"],levels[k]["Territory"]) for k in
            (4498853,6487638,6572669,6487636)]==[(2002881,45,156),(0,51,351),(0,40,351),(0,5,351)]
    assert 4498659 not in levels
    return dict(source=156,level=4498853,eobj=2002881,handler=852392,stories=[1703951,1703938],
                warpIndex=2,warp=131144,target=351,destinationLayout=4498659,destinationLevel=None,
                todo=6487638,range=6572669,scenePosition=6487636,required="OPEN",actualArrival="OPEN")


def predicates(fs,nfs):
    for name in ("IsAcceptEvent","IsAnnounce"):
        ops=fs[name]
        accept=name=="IsAcceptEvent"
        end=len(ops)-3
        def branches(pc,actors):
            for j,key in enumerate(actors):
                at=pc+6*j
                assert ops[at:at+6]==plain("ACTOR"+str(key),accept,at+6 if j<len(actors)-1 else end,end)
        assert ops[35:38]==p.callbacks.seq(1,62 if accept else 44)
        if accept:area(ops,38)
        else:assert ops[38:44]==plain("BASE_ID_TERRITORY_TYPE",True,end,end)
        shift=0 if accept else 18
        for stage,pos,key,side,after in [(2,62,2,[3,4,5,6,7,8],122),(3,122,9,[3,4,5,6,7,8],182),
                                        (4,182,10,[3],212),(5,212,11,[3,12],248)]:
            pc=pos-shift
            assert ops[pc:pc+3]==p.callbacks.seq(stage,after-shift)
            assert ops[pc+3:pc+24]==intro.guard(pc+3,3,f"ACTOR{key}",end) and ops[pc+18][3] is False
            branches(pc+24,side)
        assert ops[248-shift:251-shift]==p.callbacks.seq(6,269-shift)
        assert ops[251-shift:257-shift]==plain("BASE_ID_PLAYER",True,257-shift,end)
        branches(257-shift,[3,12])
        finish=302 if accept else 266
        assert ops[269-shift:272-shift]==p.callbacks.seq(7,finish)
        if accept:area(ops,272)
        else:assert ops[254:260]==plain("BASE_ID_TERRITORY_TYPE",True,260,end)
        branches(finish-6,[3])
        for body,pc,keys in [(ops,finish,[14,15,16,17,18,19,3]),(nfs[name],59,[6,7,1,2,3,0,4,5])]:
            last=len(body)-3
            assert body[pc:pc+3]==[("GETTABLE",7,0,"SEQ_FINISH"),("EQ",0,6,7),("JMP",0,last,0)]
            for j,key in enumerate(keys):
                at=pc+3+j*6
                assert body[at:min(at+6,last)]==plain(f"ACTOR{key}",accept or j==0,
                                                     at+6 if j<len(keys)-1 else last,last)[:min(6,last-at)]


def cuts(fs,tab):
    out=[]
    bg=rows("TerritoryType",["Bg"],{152,1114})
    for j,(n,pc,z) in enumerate([(19,8,152),(19,14,1114),(27,4,1114),(27,13,1114),(27,22,1114)]):
        body=fs[f"OnScene{n:05}"]
        key=f"CUT_SCENE_N_0{j+1}"
        k=1300+j
        assert body[pc:pc+3]==[("SELF",3,0,"PlayCutScene"),("GETTABLE",5,0,key),("CALL",3,3,1)]
        assert tab[key]==k
        cut=read(src.ROOT/f"data/story/cutscenes/{k}.json")
        assert cut["playedByQuests"]==[Q] and cut["cutb"]=="cut/"+src.native("Cutscene",{k})[k]["Column0"]+".cutb"
        path=(p.branch.ARCHIVE/cut["raw"]).resolve()
        assert (p.branch.ARCHIVE/"raw/cutb").resolve() in path.parents
        raw=path.read_bytes()
        assert len(raw)==cut["bytes"] and cut["level"]==[bg[z]["Bg"]]
        assert all(l["key"].encode() in raw for l in cut["lines"])
        item=dict(quest=Q,scene=n,cut=k,pc=pc,bgMatch=z,lines=len(cut["lines"]),raw=cut["raw"],sha256=sha256(raw).hexdigest())
        if k==1304:
            menu=[l["key"] for l in cut["lines"] if "_Q4_" in l["key"] or "_A4_" in l["key"]]
            assert menu==[f"TEXT_VOICEMAN_03500_{prefix}4_000_00{i}_NONE_VOICE" for prefix,i in (("Q",1),("A",1),("A",2))]
            offsets=[raw.index(key.encode()) for key in menu]
            assert offsets==[679922,679964,680006]
            item.update(voiceMenu="03500/Q4",offsets=offsets,requiredAnswer="OPEN")
        out.append(item)
    return out


def scenes(fs,t,tab,nfs,nt,ntab):
    scene=lambda n:fs[f"OnScene{n:05}"]
    assert scene(1)[80:82]==[("SELF",4,0,"QuestAccepted"),("CALL",4,2,1)]
    assert nfs["OnScene00001"][39:41]==[("SELF",3,0,"QuestAccepted"),("CALL",3,2,1)]
    assert tab["LOC_MARKER_01"]==6487636
    assert scene(3)[9:13]==[("SELF",3,1,"Position"),("GETTABLE",5,0,"LOC_MARKER_01"),
                            ("GETTABLE",6,0,"POSITION_WAIT_COLLISION_ON"),("CALL",3,4,1)]
    for stage,n,pc,key,lv,actor,slot in BIND:
        ops=scene(n)
        method=ops[pc]
        assert method[0]=="SELF" and method[3]=="BindCharacter"
        assert ops[pc+1]==("GETTABLE",method[1]+2,0,f"BIND_ACTOR_{key}") and tab[f"BIND_ACTOR_{key}"]==lv
        assert ops[pc+2]==("CALL",method[1],3,2)
    for q,body in [(Q,fs),(N,nfs)]:
        assert sorted((int(k[-5:]),i) for k,b in body.items() for i,o in enumerate(b)
                      if o[0]=="SELF" and o[3]=="BindCharacter")==([(1,0),(21,3)] if q==Q else [])
        assert sorted((int(k[-5:]),i) for k,b in body.items() for i,o in enumerate(b)
                      if o[0]=="SELF" and o[3]=="CreateCharacter")==[(n,pc) for a,n,pcs,_ in CREATE if a==q for pc in pcs]
        assert not any(o[0]=="SELF" and o[3] in ("Menu","YesNo","CancelEventScene") for b in body.values() for o in b)
    creation=[]
    for q,n,pcs,keys in CREATE:
        ops=(fs if q==Q else nfs)[f"OnScene{n:05}"]
        actors=[]
        for pc,i in zip(pcs,keys,strict=True):
            assert ops[pc+1][3]==f"LOC_ACTOR{i}" and ops[pc+5]==("CALL",ops[pc][1],6,2)
            actors.append((tab if q==Q else ntab)[f"LOC_ACTOR{i}"])
        creation.append(dict(quest=q,scene=n,pc=pcs,actors=actors))
    assert [x["actors"] for x in creation]==[
        [1016758,1015833,1015842,1017687,1011896,1011887,1008178,1008179,1017687],
        [1008179,1008178,1015842,1011896,1017687,1017687],[1011887],
        [1015842,1011895,1011278,1011887,1011896],[1011887,1008180,1011889,1015833,1012189]]
    for n,pc,role in [(1,25,"ALISAIE"),(3,331,"YSHTOLA"),(4,15,"ALPHINAUD"),(11,219,"ALPHINAUD"),
                      (18,102,"SERPENTSCOUT"),(21,148,"ALPHINAUD"),(29,202,"YDA")]:
        assert f"_{role}_" in scene(n)[pc][3] and scene(n)[pc][3] in {v[0] for v in t.values()}
    for n,pc,role in [(1,12,"ALPHINAUD"),(7,324,"ALISAIE")]:
        key=nfs[f"OnScene{n:05}"][pc][3]
        assert f"_{role}_" in key and key in {v[0] for v in nt.values()}
    for pc,method,key,value in [(30,"ScreenImage","SCREENIMAGE0",470),(36,"LogMessageContentOpen","INSTANCEDUNGEON0",48)]:
        assert scene(22)[pc:pc+3]==[("SELF",3,0,method),("GETTABLE",5,0,key),("CALL",3,3,1)] and tab[key]==value
    for body,at,reg,fail in [(scene(29),990,9,1001),(nfs["OnScene00007"],1051,8,1065)]:
        assert body[at:at+8]==[("SELF",reg,0,"QuestReward"),("MOVE",reg+2,2,0),("MOVE",reg+3,1,0),
                   ("CALL",reg,4,3),("TEST",reg,0,0),("JMP",0,fail,0),("SELF",reg+2,0,"QuestCompleted"),("CALL",reg+2,2,1)]
    return creation


def collect():
    tc=src.native("Quest",{Q-1,Q,N})
    assert tc[Q-1]["TargetEnd"]==1018020 and tc[Q-1]["TodoParams[2].ToDoLocation[0]"]==6449998
    levels=src.native("Level",set().union(*LAYOUT.values(),{6487636,6487638,6740372,10181408}))
    assert [(levels[k]["Object"],levels[k]["Type"],levels[k]["Territory"]) for k in
            (6740372,10181408,6487393,6472113,6471038)]==[
        (0,51,1114),(0,51,152),(2007503,45,152),(1018033,8,351),(1018029,8,152)]
    refs,r10=hints(levels)
    index=read(H/"objective-args/sources.json")
    seqs={r["Column0"]:r["Column1"] for r in src.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_FINISH"]==255 and all(seqs[f"SEQ_{k}"]==k for k in range(1,8))
    data={}
    records={}
    for q,actor,level,zone in ((Q,1018020,6449998,156),(N,1018029,6471038,152)):
        sheet=tc[q]
        assert [sheet[k] for k in ("PreviousQuest[0]","PreviousQuest[1]","PreviousQuest[2]","PreviousQuestJoin",
               "ClassJobLevel[0]","ClassJobCategory0","IssuerStart","IssuerLocation")]==[q-1,0,0,1,60,142,actor,level]
        tab=src.params(sheet,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==actor and "SEQ_0" not in tab
        raw,fs,t=callbacks(q,refs[q],index[str(q)])
        data[q]=(raw,fs,t,tab)
        zero=[sheet[f"QuestListenerParams[{i}].Listener"] for i in range(64)
              if sheet[f"QuestListenerParams[{i}].Listener"] and sheet[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0]
        assert zero==([1018021] if q==Q else [1018026,1018027,1018028,1018030,1018031]) and actor not in zero
        for r in refs[q]["raw_listeners"]:
            assert p.listener(sheet,refs[q],r["actor_spawn_seq"],r["listener_raw"])["slot"]==r["slot"]
        records[q]=dict(name=sheet["Name"],previous=q-1,minimum=60,category=142,issuer=actor,location=level,
                        zone=zone,slot=None,offerScene=0,offerPC=3,acceptedScene=1,acceptedPC=80 if q==Q else 39,
                        seqZero="OPEN",ui8al=0,priorBit1=False,raw=index[str(q)]["raw"],sha256=sha256(raw).hexdigest())
    raw,fs,t,tab=data[Q]
    _,nfs,nt,ntab=data[N]
    assert tc[Q]["TargetEnd"]==1018026 and tab["TERRITORYTYPE0"]==351 and tab["TERRITORYTYPE1"]==152
    assert tc[N]["TargetEnd"]==ntab["ACTOR6"]==1018033
    assert (tc[N]["TodoParams[0].ToDoCompleteSeq"],tc[N]["TodoParams[0].ToDoLocation[0]"])==(255,6472113)
    assert p.listener(tc[N],refs[N],255,1018033)["slot"]==5
    assert [tab[f"POPRANGE{i}"] for i in range(3)]==[6572669,6647699,6487409]
    assert [tc[Q][f"TodoParams[{i}].ToDoCompleteSeq"] for i in range(8)]==[1,2,3,4,5,6,7,255]
    assert [tc[Q][f"TodoParams[{i}].ToDoLocation[0]"] for i in range(8)]==[
         6487638,6472078,6471088,6471041,6487403,6740372,10181408,6471034]
    assert t[24][1]=="進入石之家" and t[29][1]==t[30][1] and "巴埃薩長城" in t[30][1]
    assert tc[Q]["ClientBehavior"]==30025
    assert [i for i in range(64) if tc[Q][f"QuestListenerParams[{i}].Behavior"]==30025]==[2,3,7,9,16,18]
    assert p.listener(tc[Q],refs[Q],1,5020000)==dict(slot=1,end=0,condition=False,accept=False)
    assert tc[Q]["QuestListenerParams[1].VisibleBool"] is False
    for q,gil,item in [(Q,5000,17635),(N,848,17631)]:
        assert {k:v for k,v in tc[q].items() if "Reward" in k and v}=={
            "GilReward":gil,"Reward[0]":item,"ItemRewardType":1,"ItemCountReward[0]":1}
    items=rows("Item",["Name"],{17635,17631})
    assert [items[i]["Name"] for i in (17635,17631)]==["管弦樂琴樂譜：另一塊磚","管弦樂琴樂譜：永遠的離別"]
    names=rows("ENpcResident",["Singular"],{1018022,1018023,1018025,1018029,1011887,1018024,1018010,1018026,1008178})
    assert all(names[n]["Singular"]=="阿爾菲諾" for n in (1018022,1018023,1018025,1018029,1011887))
    assert names[1018024]==names[1018010] and names[1018026]==names[1008178]
    for (stage,npc,level,slot,sc),symbol in zip(STEPS,[0,None,2,9,10,11,14],strict=True):
        if symbol is not None:assert tab[f"ACTOR{symbol}"]==levels[level]["Object"]==npc and levels[level]["Type"]==8
        if slot is not None:assert p.listener(tc[Q],refs[Q],stage,npc)["slot"]==slot
        if stage in (2,3,4,5,255):assert names[npc]["Singular"] in t[31 if stage==255 else 23+stage][1]
    for stage,n,pc,key,lv,actor,slot in BIND:
        assert levels[lv]["Object"]==actor and levels[lv]["Type"]==8
        assert p.listener(tc[Q],refs[Q],stage,actor)["slot"]==slot
    predicates(fs,nfs)
    assert p.listener(tc[Q],refs[Q],7,5020000)["slot"]==24
    fn,rules=p.director(raw,tab,seqs)
    assert fn=="0.1.5" and rules=={6:dict(pc=6,constant="INSTANCEDUNGEON0",content=48)}
    assert p.listener(tc[Q],refs[Q],6,5010000)["slot"]==21
    assert src.native("EObj",{2007503},{"Column9"})[2007503]["Column9"]==853348
    assert src.native("ArrayEventHandler",{853348},{"Column0"})[853348]["Column0"]==1900675
    assert src.native("InstanceContentGuide",{1900675},{"Column0"})[1900675]["Column0"]==48
    assert rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],{219})[219]==dict(
        Content=48,ContentLinkType=1,TerritoryType=1114)
    assert rows("InstanceContent",["ContentFinderCondition"],{48})[48]["ContentFinderCondition"]==219
    scope,=[r for r in read(H/"duty-service/scope.json") if r["quest"]==Q]
    assert scope["cfc"]==219 and [(s["seq"],s["type"]) for s in scope["steps"]]==[
            (6,"unresolved"),(7,"unresolved"),(255,"report")]
    return dict(registered=False,live=False,dispatch="OPEN",quests=records,layout=placement(levels),r10=r10,
        stages=[dict(stage=a,actor=b,level=c,slot=d,scenes=e) for a,b,c,d,e in STEPS],
        bind=[dict(stage=a,scene=b,pc=c,level=e,actor=f,slot=g) for a,b,c,d,e,f,g in BIND],
        create=scenes(fs,t,tab,nfs,nt,ntab),cuts=cuts(fs,tab),door=doorway(tc,levels),
        firstArea=dict(stage=1,slot=1,source=5020000,zone=351,nonPlayerTruePC=59,listenerCondition=False,
                       actualDispatch="OPEN",priorBit1=False,positionPC=9),
        duty=dict(stage=6,source=5010000,slot=21,cfc=219,content=48,zone=1114,entrance=152,level=6487393,
                  object=2007503,handler=853348,index=0,guide=1900675),
        returnArea=dict(stage=7,slot=24,zone=152,source=5020000,nonPlayerTruePC=293,priorBit1=False,sceneCandidate=27),
        report=dict(scene=29,rewardPC=990,cancelJump=1001,completePC=996,gil=5000,item=17635,qty=1),
        nextReport=dict(stage=255,actor=1018033,zone=351,level=6472113,slot=5,scene=7,
                        rewardPC=1051,cancelJump=1065,completePC=1057,gil=848,item=17631,qty=1))


if __name__=="__main__":
    result=collect()
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(dict(quests=list(result["quests"]),placed=len(result["layout"]),bind=len(result["bind"]),
               create=[len(r["actors"]) for r in result["create"]],cuts=[r["cut"] for r in result["cuts"]],
               warp=result["door"]["warp"],destination=result["door"]["destinationLayout"],
               first=result["firstArea"]["zone"],items=[result["report"]["item"],result["nextReport"]["item"]]))
