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
Q,N=67780,67781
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
PATH=[6273681,6211065,6211393,6211082,6211069,6275905,6276424,6211082,6349133]
LAYOUT={398:[6273681,6211059],400:[6211065,6211393,6211082,6211069,6275905,6276424,6275933,6253216,6211086],
        569:[6349133,6349138]}
STEPS=[(0,1016819,6273681,None,[0,1]),(1,1016811,6211065,1,[3]),(2,2006956,6211393,3,[5]),
       (3,1016813,6211082,7,[9]),(4,1016812,6211069,9,[11]),(255,1017011,6276424,18,[19,20,21])]
BIND=[(0,1,0,4,6211059,1016810,0),(1,3,21,0,6275933,1016822,2),
      (3,9,0,5,6276424,1017011,8),(255,19,31,2,6211082,1016813,19)]
CREATE=[(3,[47,68,86,99,109],[1,1,1,1,1]),(19,[54,78,99,120],[1,3,1,1])]
DUTIES=[(Q,5,12,171,44,1112,400,6275905,2006982,853292,1900653),
        (N,2,4,169,20039,559,569,6349133,2007241,853294,1900654)]


def hints(levels):
    refs={}
    with gzip.open(p.branch.ROUTES,"rt",encoding="utf8") as f:
        for n,line in enumerate(f,1):
            if n<2245:continue
            if n>2246:break
            x=json.loads(line)
            assert x["quest_id"]==65535+n and x["official_server_progression_verified"] is False
            refs[x["quest_id"]]=x
    assert [s["sequence"] for s in refs[Q]["steps"]]==[0,1,2,3,4,5,255]
    assert [s["sequence"] for s in refs[N]["steps"]]==[0,2,255]
    records=[]
    with gzip.open(intro.local.R10,"rt",encoding="utf8") as f:
        for n,line in enumerate(f,1):
            if n<11238:continue
            if n>11246:break
            j=n-11238
            r=json.loads(line)
            q=Q if j<7 else N
            step=r["step"]
            lv=PATH[j]
            kind=["AcceptQuest","Interact","Interact","Interact","Interact","Duty","CompleteQuest","AcceptQuest","Duty"][j]
            seq=[0,1,2,3,4,5,255,0,2][j]
            assert (r["quest_id"],r["sequence_value"],step["InteractionType"])==(q,seq,kind)
            assert r["runtime_verified"] is False and step["TerritoryId"]==levels[lv]["Territory"]
            link=refs[q]["steps"][j if j<7 else j-7]
            assert (link["sequence"],link["interaction"])==(seq,kind)
            v=dict(line=n,quest=q,seq=seq,kind=kind)
            if kind=="Duty":
                assert step["DutyOptions"]["ContentFinderConditionId"]==(171 if q==Q else 169)
                assert step["DutyOptions"]["Enabled"] is False
            else:
                distance=math.dist(intro.xyz(levels[lv]),intro.xyz(step["Position"]))
                assert distance<.05 and levels[lv]["Object"]==step["DataId"]
                v.update(level=lv,delta=round(distance,6))
            records.append(v)
    assert len(records)==9
    return refs,records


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
    pc=0 if q==Q else 3
    assert fs["OnScene00000"][pc:pc+11]==[
        ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
        ("TEST",3,0,0),("JMP",0,pc+9,0),("LOADK",3,1,0),("RETURN",3,2,0),
        ("JMP",0,pc+11,0),("LOADK",3,0,0),("RETURN",3,2,0)]
    for name in ("IsAcceptEvent","IsAnnounce"):
        ops=fs[name]
        end=len(ops)-3
        assert ops[:5]==p.old.HEADER and ops[5:8]==p.callbacks.seq(0,35)
        assert ops[8:29]==intro.guard(8,3,"ACTOR0",end) and ops[23][3] is False
        assert ops[29:35]==plain("ACTOR1",name=="IsAcceptEvent",end,end)
    first=fs["OnScene00001"]
    assert [i for i,o in enumerate(first) if o[0] in ("JMP","RETURN")]==[len(first)-1]
    assert not any(o[0]=="SELF" and o[3] in ("Menu","YesNo","CancelEventScene") for o in first)
    key=f"quest/022/HeaVnd{103+q-Q}_0{q-65536}"
    h=Exh(key)
    texts={i:(read_col(h,b,0),read_col(h,b,1)) for pg,_ in h.pages for i,_,_,_,b in load_page(key,pg)[3]}
    if q==Q:
        token=bytes.fromhex("02280cff05454f626af6")+int(2006956).to_bytes(3,"big")+b"\x01\x03"
        found={}
        for pg,_ in h.pages:
            for i,_,_,_,b in load_page(key,pg)[3]:
                if i in (2,3,25):
                    start=h.dsz+struct.unpack_from(">I",b,h.cols[1][1])[0]
                    data=b[start:b.index(0,start)]
                    assert data.count(token)==1
                    found[i]=data.index(token)
        assert found=={2:129,3:3,25:3} and "吹響喇叭" in texts[25][1]
    else:
        actor,=[v for v in files.values() if src.instructions(v)==fs["IsAcceptEvent"]]
        assert actor.consts[4]==1
    return raw,fs,texts


def area(ops,pc):
    end=len(ops)-3
    assert ops[pc:pc+24]==[
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,pc+24,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,pc+21,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0"),
        ("EQ",0,7,8),("JMP",0,end,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,pc+18,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,end,0),
        ("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,end,0)]
    assert ops[pc+15][3] is False


def predicates(fs,nfs):
    for name in ("IsAcceptEvent","IsAnnounce"):
        ops=fs[name]
        accept=name=="IsAcceptEvent"
        end=len(ops)-3
        def branches(pc,actors):
            for j,key in enumerate(actors):
                at=pc+6*j
                assert ops[at:at+6]==plain("ACTOR"+str(key),accept,at+6 if j<len(actors)-1 else end,end)
        for stage,pc,key,side,after in [(1,35,"ACTOR2",[3],65),(2,65,"EOBJECT0",[4,5,6],107),
                                          (3,107,"ACTOR7",[8],137),(4,137,"ACTOR9",[10,11],173)]:
            assert ops[pc:pc+3]==p.callbacks.seq(stage,after)
            assert ops[pc+3:pc+24]==intro.guard(pc+3,3,key,end) and ops[pc+18][3] is False
            branches(pc+24,side)
        assert ops[173:176]==p.callbacks.seq(5,200)
        assert ops[176:182]==plain("BASE_ID_PLAYER",True,182,end)
        branches(182,[9,10,11])
        finish=233 if accept else 215
        assert ops[200:203]==p.callbacks.seq(6,finish)
        if accept:area(ops,203)
        else:assert ops[203:209]==plain("BASE_ID_TERRITORY_TYPE",True,209,end)
        branches(finish-6,[9])
        assert ops[finish:finish+3]==[("GETTABLE",7,0,"SEQ_FINISH"),("EQ",0,6,7),("JMP",0,end,0)]
        for j,key in enumerate([8,7,9]):
            pc=finish+3+j*6
            assert ops[pc:min(pc+6,end)]==plain(f"ACTOR{key}",accept or j==0,pc+6 if j<2 else end,end)[:min(6,end-pc)]
        nxt=nfs[name]
        end=len(nxt)-3
        assert nxt[35:38]==p.callbacks.seq(1,80 if accept else 56)
        if accept:
            area(nxt,38)
            assert nxt[62:74]==[("GETTABLE",7,0,"ACTOR0"),("EQ",0,3,7),("JMP",0,74,0),
                ("SELF",7,1,"GetQuestUI8AL"),("MOVE",9,5,0),("CALL",7,3,2),("LT",1,7,260),
                ("JMP",0,71,0),("LOADBOOL",7,0,1),("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,end,0)]
            assert nxt[74:80]==plain("ACTOR1",True,end,end)
        else:
            assert nxt[38:44]==plain("BASE_ID_TERRITORY_TYPE",True,44,end)
            assert nxt[44:50]==plain("ACTOR0",False,50,end) and nxt[50:56]==plain("ACTOR1",False,end,end)
    g=fs["GetGimmickState"]
    assert g[13:17]==[("GETTABLE",7,0,"SEQ_2"),("EQ",0,4,7),("JMP",0,17,0),("JMP",0,36,0)]
    assert g[36]==("SELF",7,0,"IsBattleNpcTriggerOwner") and len(g)==44


def cuts(fs,tab,nfs,ntab):
    out=[]
    bg=rows("TerritoryType",["Bg"],{400,1112,569})
    for q,n,pcs,ids,zones in [(Q,5,[2],[1174],[400]),(Q,17,[26],[1175],[1112]),(Q,20,[11],[1176],[400]),
                              (N,3,[7,13,19,25,31],[1199,1177,1178,1200,1201],[400,569,569,569,569])]:
        body=(fs if q==Q else nfs)[f"OnScene{n:05}"]
        params=tab if q==Q else ntab
        assert [i for i,o in enumerate(body) if o[0]=="SELF" and o[3]=="PlayCutScene"]==pcs
        for pc,k,z in zip(pcs,ids,zones,strict=True):
            key=body[pc+1][3]
            assert body[pc+1][0]=="GETTABLE" and key.startswith("CUT_SCENE_N_") and params[key]==k
            assert body[pc+2]==("CALL",3,3,1) or (q,n)==(Q,17)
            cut=read(src.ROOT/f"data/story/cutscenes/{k}.json")
            assert cut["playedByQuests"]==[q] and cut["cutb"]=="cut/"+src.native("Cutscene",{k})[k]["Column0"]+".cutb"
            path=(p.branch.ARCHIVE/cut["raw"]).resolve()
            assert (p.branch.ARCHIVE/"raw/cutb").resolve() in path.parents
            raw=path.read_bytes()
            assert len(raw)==cut["bytes"] and cut["level"]==[bg[z]["Bg"]] and bg[z]["Bg"].encode() in raw
            assert all(l["key"].encode() in raw for l in cut["lines"])
            item=dict(quest=q,scene=n,cut=k,pc=pc,bgMatch=z,lines=len(cut["lines"]),raw=cut["raw"],
                      sha256=sha256(raw).hexdigest())
            if k==1174:
                menu=[l["key"] for l in cut["lines"] if "_Q1_" in l["key"] or "_A1_" in l["key"]]
                assert menu==[f"TEXT_VOICEMAN_03300_{prefix}1_000_00{j}" for prefix,j in (("Q",1),("A",1),("A",2),("A",3))]
                offsets=[raw.index(key.encode()) for key in menu]
                assert offsets==[786419,786450,786481,786512]
                item.update(voiceMenu="03300/Q1",offsets=offsets,requiredAnswer="OPEN")
            out.append(item)
    return out


def scenes(fs,t,tab,nfs,nt,ntab):
    scene=lambda n:fs[f"OnScene{n:05}"]
    assert scene(1)[123:125]==[("SELF",4,0,"QuestAccepted"),("CALL",4,2,1)]
    assert nfs["OnScene00001"][15:17]==[("SELF",3,0,"QuestAccepted"),("CALL",3,2,1)]
    assert nfs["OnScene00001"][:15]==nfs["OnScene00005"][:15]
    assert nfs["OnScene00005"][18:20]==[("LOADBOOL",3,1,0),("RETURN",3,2,0)]
    assert "_AYMERIC_" in nfs["OnScene00001"][12][3]
    for stage,n,pc,key,lv,actor,slot in BIND:
        ops=scene(n)
        method=ops[pc]
        assert method[0]=="SELF" and method[3]=="BindCharacter"
        assert ops[pc+1]==("GETTABLE",method[1]+2,0,f"LOC_ACTOR{key}") and tab[f"LOC_ACTOR{key}"]==lv
        assert ops[pc+2]==("CALL",method[1],3,2)
    assert sorted((int(k[-5:]),i) for k,body in fs.items() for i,o in enumerate(body)
                  if o[0]=="SELF" and o[3]=="BindCharacter")==[(n,pc) for _,n,pc,*_ in BIND]
    assert sorted((int(k[-5:]),i) for k,body in fs.items() for i,o in enumerate(body)
                  if o[0]=="SELF" and o[3]=="CreateCharacter")==[(n,pc) for n,pcs,_ in CREATE for pc in pcs]
    assert (tab["LOC_ACTOR1"],tab["LOC_ACTOR3"])==(1013802,1012904)
    creation={}
    for n,pcs,keys in CREATE:
        ops=scene(n)
        creation[n]=[]
        for pc,i in zip(pcs,keys,strict=True):
            assert ops[pc+1][3]==f"LOC_ACTOR{i}" and ops[pc+5]==("CALL",ops[pc][1],6,2)
            creation[n].append(tab[f"LOC_ACTOR{i}"])
    w=scene(3)
    assert w[581]==("SELF",9,0,"Menu") and w[586]==("CALL",9,6,2)
    assert [w[k][3] for k in range(582,586)]==[t[i][0] for i in range(59,63)]
    assert [i for i,o in enumerate(w) if o[0] in ("JMP","RETURN")]==[612,631,633,652,983]
    assert w[611:613]==[("EQ",0,9,1),("JMP",0,632,0)]
    assert w[631:634]==[("JMP",0,675,0),("EQ",0,9,2),("JMP",0,653,0)]
    assert w[652]==("JMP",0,675,0) and not any(o[3]=="CancelEventScene" for o in w)
    assert [w[k][3] for k in (622,643,666)]==[t[i][0] for i in (63,64,65)]
    for n,pc,role in [(1,16,"ALPHINAUD"),(3,232,"AYMERIC"),(3,252,"ALPHINAUD"),(9,22,"AYMERIC"),
                      (11,12,"WYVERN02244"),(19,187,"ALPHINAUD"),(19,264,"AYMERIC"),(19,396,"MOGLIN")]:
        assert f"_{role}_" in scene(n)[pc][3] and scene(n)[pc][3] in {v[0] for v in t.values()}
    assert scene(5)[0]==("SELF",3,0,"BeginCutScene") and scene(5)[5]==("SELF",3,0,"EndCutScene")
    for ops,pc,method,key,params,val in [
        (scene(11),19,"ScreenImage","LOC_SCREENIMAGE0",tab,402),
        (scene(11),25,"LogMessageContentOpen","INSTANCEDUNGEON0",tab,44),
        (nfs["OnScene00004"],7,"ScreenImage","LOC_SCREENIMAGE0",ntab,404),
        (nfs["OnScene00004"],13,"LogMessageContentOpen","INSTANCEDUNGEON0",ntab,20039)]:
        assert ops[pc:pc+3]==[("SELF",3,0,method),("GETTABLE",5,0,key),("CALL",3,3,1)] and params[key]==val
    assert tab["LOC_QUEST0"]==66608
    assert scene(17)[16:31]==[
        ("SELF",4,1,"IsQuestCompleted"),("GETTABLE",6,0,"LOC_QUEST0"),("CALL",4,3,2),
        ("EQ",0,4,True),("JMP",0,23,0),("LOADK",3,1,0),("JMP",0,24,0),("LOADK",3,0,0),
        ("SELF",4,0,"BeginCutScene"),("CALL",4,2,1),("SELF",4,0,"PlayCutScene"),("GETTABLE",6,0,"CUT_SCENE_N_02"),
        ("LOADNIL",7,7,0),("MOVE",8,3,0),("CALL",4,5,1)]
    r=scene(21)
    assert r[6:14]==[("SELF",3,0,"QuestReward"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,3),
                     ("TEST",3,0,0),("JMP",0,17,0),("SELF",5,0,"QuestCompleted"),("CALL",5,2,1)]
    assert r[17:20]==[("MOVE",5,3,0),("MOVE",6,4,0),("RETURN",5,3,0)]
    return creation,cuts(fs,tab,nfs,ntab)


def collect():
    tc=src.native("Quest",{Q,N,66608})
    levels=src.native("Level",set().union(*LAYOUT.values(),{6276256,6385477,6351674,6351709}))
    assert [(levels[k]["Object"],levels[k]["Type"],levels[k]["Territory"]) for k in
            (6276256,6385477,6351674,6351709,6349138)]==[
        (0,51,1112),(0,51,400),(0,51,569),(0,51,559),(0,40,569)]
    refs,r10=hints(levels)
    index=read(H/"objective-args/sources.json")
    seqs={r["Column0"]:r["Column1"] for r in src.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_FINISH"]==255 and all(seqs[f"SEQ_{k}"]==k for k in range(1,7))
    data={}
    records={}
    for q,actor,level,zone in ((Q,1016819,6273681,398),(N,1016813,6211082,400)):
        sheet=tc[q]
        assert [sheet[k] for k in ("PreviousQuest[0]","PreviousQuest[1]","PreviousQuest[2]","PreviousQuestJoin",
               "ClassJobLevel[0]","ClassJobCategory0","IssuerStart","IssuerLocation")]==[q-1,0,0,1,60,142,actor,level]
        tab=src.params(sheet,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==actor and "SEQ_0" not in tab
        raw,fs,t=callbacks(q,refs[q],index[str(q)])
        data[q]=(raw,fs,t,tab)
        zero=[sheet[f"QuestListenerParams[{i}].Listener"] for i in range(64)
              if sheet[f"QuestListenerParams[{i}].Listener"] and sheet[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0]
        assert zero==([1016810] if q==Q else [1016814]) and actor not in zero
        for r in refs[q]["raw_listeners"]:
            assert p.listener(sheet,refs[q],r["actor_spawn_seq"],r["listener_raw"])["slot"]==r["slot"]
        records[q]=dict(name=sheet["Name"],previous=q-1,minimum=60,category=142,issuer=actor,location=level,
                        zone=zone,slot=None,offerScene=0,offerPC=0 if q==Q else 3,acceptedScene=1,acceptedPC=123 if q==Q else 15,
                        seqZero="OPEN",ui8al=0,priorBit1=False,raw=index[str(q)]["raw"],sha256=sha256(raw).hexdigest())
    raw,fs,t,tab=data[Q]
    _,nfs,nt,ntab=data[N]
    assert tc[N]["TodoParams[0].ToDoLocation[0]"]==6351674 and ntab["TERRITORYTYPE0"]==569 and ntab["POPRANGE0"]==6349138
    assert p.listener(tc[N],refs[N],1,5020000)["slot"]==1 and p.listener(tc[N],refs[N],1,1016813)["slot"]==2
    assert "艾默里克" in nt[24][1] and "雲廊" in nt[1][1]
    assert tc[Q]["TargetEnd"]==1017011 and tab["TERRITORYTYPE0"]==400
    assert [tc[Q][f"TodoParams[{i}].ToDoCompleteSeq"] for i in range(7)]==[1,2,3,4,5,6,255]
    assert [tc[Q][f"TodoParams[{i}].ToDoLocation[0]"] for i in range(7)]==[6211065,6211393,6211082,6211069,6276256,6385477,6276424]
    assert t[28][1]==t[29][1] and "憶罪宮" in t[29][1]
    assert tc[Q]["ClientBehavior"]==tc[Q]["QuestListenerParams[1].Behavior"]==30586
    assert [tc[Q][f"QuestListenerParams[3].{k}"] for k in ("ActorSpawnSeq","ActorDespawnSeq","QuestUInt8A",
           "ConditionOperator","VisibleBool","ConditionBool","Behavior","ItemBool")]==[2,1,1,3,True,True,0,False]
    assert src.native("EObj",{2006956},{"Column9"})[2006956]["Column9"]==Q
    assert src.native("EObjName",{2006956},{"Column0"})[2006956]["Column0"]=="指定地點"
    assert {k:v for k,v in tc[Q].items() if "Reward" in k and v}=={
        "GilReward":5000,"OptionalItemReward[0]":13637,"OptionalItemReward[1]":13638,"ItemRewardType":1,
        "OptionalItemCountReward[0]":5,"OptionalItemCountReward[1]":5}
    items=rows("Item",["Name"],{13637,13638})
    assert [items[i]["Name"] for i in (13637,13638)]==["頂級治療劑","頂級乙太藥"]
    assert tc[66608]["Name"]=="蒼天之龍騎士"
    names=rows("ENpcResident",["Singular"],{1016810,1016811,1016813,1016819,1016822,1017011,1013802,1012904})
    for ids,name in [([1016810,1016811,1016813],"艾默里克"),([1016819,1016822,1017011],"阿爾菲諾"),
                     ([1013802],"莫古唐"),([1012904],"莫古靈")]:
        assert all(names[i]["Singular"]==name for i in ids)
    for (stage,npc,level,slot,sc),symbol in zip(STEPS,["ACTOR0","ACTOR2","EOBJECT0","ACTOR7","ACTOR9","ACTOR8"],strict=True):
        assert tab[symbol]==levels[level]["Object"]==npc and levels[level]["Type"]==(45 if stage==2 else 8)
        if slot is not None:assert p.listener(tc[Q],refs[Q],stage,npc)["slot"]==slot
    for stage,n,pc,key,lv,actor,slot in BIND:
        assert levels[lv]["Object"]==actor and levels[lv]["Type"]==8
        assert p.listener(tc[Q],refs[Q],stage,actor)["slot"]==slot
    predicates(fs,nfs)
    assert p.listener(tc[Q],refs[Q],6,5020000)["slot"]==16
    duties=[]
    for q,stage,slot,cfc,content,zone,outside,lv,obj,handler,guide in DUTIES:
        fn,rules=p.director(data[q][0],data[q][3],seqs)
        assert fn=="0.1.5" and rules=={stage:dict(pc=6,constant="INSTANCEDUNGEON0",content=content)}
        assert p.listener(tc[q],refs[q],stage,5010000)["slot"]==slot
        assert (levels[lv]["Object"],levels[lv]["Territory"],levels[lv]["Type"])==(obj,outside,45)
        assert src.native("EObj",{obj},{"Column9"})[obj]["Column9"]==handler
        assert src.native("ArrayEventHandler",{handler},{"Column0"})[handler]["Column0"]==guide
        assert src.native("InstanceContentGuide",{guide},{"Column0"})[guide]["Column0"]==content
        assert rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],{cfc})[cfc]==dict(
            Content=content,ContentLinkType=1,TerritoryType=zone)
        assert rows("InstanceContent",["ContentFinderCondition"],{content})[content]["ContentFinderCondition"]==cfc
        scope,=[r for r in read(H/"duty-service/scope.json") if r["quest"]==q]
        assert scope["cfc"]==cfc and [(s["seq"],s["type"]) for s in scope["steps"]]==[
            (stage,"unresolved"),(stage+1,"unresolved"),(255,"report")]
        duties.append(dict(quest=q,stage=stage,cfc=cfc,slot=slot,content=content,zone=zone,entrance=outside,level=lv,
                           object=obj,handler=handler,index=0,guide=guide))
    intro.LAYOUT=LAYOUT
    creation,cutList=scenes(fs,t,tab,nfs,nt,ntab)
    return dict(registered=False,live=False,dispatch="OPEN",quests=records,layout=intro.layout(levels),r10=r10,duties=duties,
        stages=[dict(stage=a,actor=b,level=c,slot=d,scenes=e) for a,b,c,d,e in STEPS],
        bind=[dict(stage=a,scene=b,pc=c,level=e,actor=f,slot=g) for a,b,c,d,e,f,g in BIND],create=creation,cuts=cutList,
        menu=dict(scene=3,pc=581,rows=[59,60,61,62],mergePC=675,answer="OPEN"),
        horn=dict(stage=2,zone=400,level=6211393,eobj=2006956,handler=Q,listener=3,rawTextOffsets={2:129,3:3,25:3},
                  acceptPC=68,announcePC=68,ui8al=0,priorBit1=False,scene=5,cut=1174),
        returnArea=dict(stage=6,slot=16,zone=400,source=5020000,nonPlayerTruePC=224,priorBit1=False,
                        sceneCandidate=17,cut=1175,argumentFromQuest=66608,argument=[0,1]),
        report=dict(scene=21,rewardPC=6,cancelJump=17,completePC=12,gil=5000,choices=[[13637,5],[13638,5]]),
        nextArea=dict(stage=1,source=5020000,slot=1,actor=1016813,actorSlot=2,actorAnnounced=False,
                      nonPlayerTruePC=59,zone=569,marker=6351674,poprange=6349138,scenes=[3,4],actualTravel="OPEN"))


if __name__=="__main__":
    result=collect()
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(dict(quests=list(result["quests"]),placed=len(result["layout"]["objects"]),bind=len(result["bind"]),
               create={k:len(v) for k,v in result["create"].items()},cuts=[r["cut"] for r in result["cuts"]],
               horn=result["horn"]["eobj"],reward=result["report"]["choices"],nextArea=result["nextArea"]["zone"]))
