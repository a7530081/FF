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
Q,N=67183,67184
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
PATH=[5927822,5814530,5814369,5814527,5916039,5883615,5883616,5861483,5932917,5932917,5859449]
OTHERS=[5931637,5859379,5861511]
MAIN=[(0,1014570,5927822,None,0),(1,1012064,5814369,1,3),(2,1013386,5883615,4,6),
      (3,1013387,5883616,9,11),(255,1014575,5932917,26,27)]
SIDE=[(67445,1012069,5814530,2818111),(67446,1012068,5814527,2818112)]
BIND=[(1,1014569,5931637,2,"BIND_AL_ZEN"),(2,1013099,5859379,6,"BIND_AL_SOTO")]


def hints(levels):
    refs={}
    with gzip.open(p.branch.ROUTES,"rt",encoding="utf8") as f:
        for n,line in enumerate(f,1):
            if n<1648:continue
            if n>1649:break
            x=json.loads(line)
            assert x["quest_id"]==65535+n and x["official_server_progression_verified"] is False
            refs[x["quest_id"]]=x
    records=[]
    with gzip.open(intro.local.R10,"rt",encoding="utf8") as f:
        for n,line in enumerate(f,1):
            if n<8393:continue
            if n>8403:break
            j=n-8393
            r=json.loads(line)
            q=Q if j<9 else N
            step=r["step"]
            lv=PATH[j]
            kind=["AcceptQuest","AcceptQuest","Interact","AcceptQuest","AttuneAetherCurrent","Interact",
                  "Interact","Duty","CompleteQuest","AcceptQuest","Interact"][j]
            seq=[0,1,1,2,2,2,3,4,255,0,1][j]
            assert (r["quest_id"],r["sequence_value"],step["InteractionType"])==(q,seq,kind)
            assert r["runtime_verified"] is False and step["TerritoryId"]==401
            link=refs[q]["steps"][j if j<9 else j-9]
            assert (link["sequence"],link["interaction"])==(seq,kind)
            v=dict(line=n,quest=q,seq=seq,kind=kind,sideOnly=j in (1,3,4))
            if j in (1,3):assert step["PickUpQuestId"]+65536==SIDE[(j-1)//2][0]
            if j==4:assert step["AetherCurrentId"]==2818119
            if j==6:
                assert step["DialogueChoices"]==[dict(Prompt="TEXT_HEAVNA506_01647_Q1_000_000",Type="YesNo",Yes=True)]
            if j==7:
                assert step["DutyOptions"]==dict(ContentFinderConditionId=88,Enabled=False)
            else:
                distance=math.dist(intro.xyz(levels[lv]),intro.xyz(step["Position"]))
                assert distance<.05 and levels[lv]["Object"]==step["DataId"]
                v.update(level=lv,delta=round(distance,6))
            records.append(v)
    assert len(records)==11 and len(refs[Q]["steps"])==9
    return refs,records


def placement(levels):
    u32=intro.local.u32
    bg=rows("TerritoryType",["Bg"],{401})
    points=[]
    for zone,need in ((401,set(PATH+OTHERS)),):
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
                assert ids==[105234]
                assert {sets[x] for x in ids}=={zone}
                level=levels[i]
                assert (u32(data,at),u32(data,at+4))==(level["Type"],i) and level["Territory"]==zone
                if level["Type"] in (8,45):assert u32(data,at+48)==level["Object"]
                assert math.dist(struct.unpack_from("<3f",data,at+12),intro.xyz(level))<.002
                points.append(dict(level=i,actor=level["Object"],zone=zone,path=key,offset=at,layer=layer["id"],sets=ids))
    assert sorted(x["level"] for x in points)==sorted(set(PATH+OTHERS))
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
    assert fs["OnScene00000"][7:18]==[
        ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
        ("TEST",3,0,0),("JMP",0,16,0),("LOADK",3,1,0),("RETURN",3,2,0),
        ("JMP",0,18,0),("LOADK",3,0,0),("RETURN",3,2,0)]
    for name in ("IsAcceptEvent","IsAnnounce"):
        ops=fs[name]
        end=len(ops)-3
        assert ops[:5]==p.old.HEADER and ops[5:8]==p.callbacks.seq(0,35 if q==Q else 47)
        assert ops[8:29]==intro.guard(8,3,"ACTOR0",end) and ops[23][3] is False
        for j in range(1 if q==Q else 3):
            pc=29+j*6
            allow=name=="IsAcceptEvent"
            assert ops[pc:pc+6]==plain("ACTOR"+str(j+1),allow,pc+6 if j<(0 if q==Q else 2) else end,end)
    first=fs["OnScene00001"]
    assert [i for i,o in enumerate(first) if o[0] in ("JMP","RETURN")]==[len(first)-1]
    assert not any(o[0]=="SELF" and o[3] in ("Menu","YesNo","CancelEventScene") for o in first)
    key=f"quest/016/HeaVna{506+q-Q}_0{q-65536}"
    h=Exh(key)
    texts={i:(read_col(h,b,0),read_col(h,b,1)) for pg,_ in h.pages for i,_,_,_,b in load_page(key,pg)[3]}
    return raw,fs,texts


def predicates(fs):
    for name in ("IsAcceptEvent","IsAnnounce"):
        ops=fs[name]
        accept=name=="IsAcceptEvent"
        end=len(ops)-3
        def branches(pc,actors):
            for j,key in enumerate(actors):
                at=pc+6*j
                assert ops[at:at+6]==plain("ACTOR"+str(key),accept,at+6 if j<len(actors)-1 else end,end)
        for stage,pc,key,side,after in [(1,35,2,[3,1],71),(2,71,4,[5,6,7,2],119),(3,119,5,[4,6,7,2],167)]:
            assert ops[pc:pc+3]==p.callbacks.seq(stage,after)
            assert ops[pc+3:pc+24]==intro.guard(pc+3,3,f"ACTOR{key}",end) and ops[pc+18][3] is False
            branches(pc+24,side)
        assert ops[167:170]==p.callbacks.seq(4,206)
        assert ops[170:176]==plain("BASE_ID_PLAYER",True,176,end)
        branches(176,[6,5,7,4,2])
        finish=263 if accept else 245
        assert ops[206:209]==p.callbacks.seq(5,finish)
        if accept:
            assert ops[209:233]==[
                ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,233,0),
                ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,230,0),
                ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0"),
                ("EQ",0,7,8),("JMP",0,end,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
                ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,227,0),
                ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,end,0),
                ("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,end,0)]
            assert ops[224][3] is False
        else:assert ops[209:215]==plain("BASE_ID_TERRITORY_TYPE",True,215,end)
        branches(finish-30,[6,4,5,7,2])
        assert ops[finish:finish+3]==[("GETTABLE",7,0,"SEQ_FINISH"),("EQ",0,6,7),("JMP",0,end,0)]
        for j,key in enumerate([9,10,11,12,2]):
            pc=finish+3+j*6
            assert ops[pc:min(pc+6,end)]==plain(f"ACTOR{key}",accept or j==0,pc+6 if j<4 else end,end)[:min(6,end-pc)]


def scenes(fs,t,tab,nfs,nt):
    scene=lambda n:fs[f"OnScene{n:05}"]
    for first,text,at in [(scene(1),t,45),(nfs["OnScene00001"],nt,39)]:
        assert first[at:at+2]==[("SELF",3,0,"QuestAccepted"),("CALL",3,2,1)]
        assert [first[k][3] for k in [13,19]]==[text[i][0] for i in (48,49)]
        assert all("_ALPHINAUD_" in text[i][0] for i in (48,49))
        assert not any(o[3] in ("BindCharacter","CreateCharacter") for o in first)
    for stage,actor,level,slot,key in BIND:
        ops=scene(3 if stage==1 else 6)
        assert ops[:4]==[("SELF",4,0,"BindCharacter"),("GETTABLE",6,0,key),
                        ("CALL",4,3,2),("MOVE",3,4,0)]
        assert tab[key]==level
        assert not any(o[0]=="JMP" for o in ops)
        pcs=(17,29,35,44,50,56,65,93) if stage==1 else (21,27,39,51)
        for j,pc in enumerate(pcs):
            label=t[(52 if stage==1 else 61)+j][0]
            assert ops[pc+3][3]==label and ops[pc]==("SELF",4,3 if "_ALPHINAUD_" in label else 2,"Talk")
    assert [(name,pc) for name,ops in fs.items() for pc,o in enumerate(ops)
            if o[0]=="SELF" and o[3] in ("BindCharacter","CreateCharacter")]==[
        ("OnScene00003",0),("OnScene00006",0)]
    w=scene(11)
    assert [w[i][3] for i in (13,19,48)]==[t[i][0] for i in (68,69,73)]
    assert [t[k][1] for k in (70,71,72)]==["準備好了嗎？","是","否"]
    assert t[70][0]=="TEXT_HEAVNA506_01647_Q1_000_000"
    assert w[32:42]==[("SELF",3,0,"YesNo"),("GETTABLE",5,0,t[70][0]),("GETTABLE",6,0,t[71][0]),
        ("GETTABLE",7,0,t[72][0]),("GETTABLE",8,0,"DEFAULT_NO"),("CALL",3,6,2),
        ("EQ",0,3,False),("JMP",0,42,0),("GETTABLE",4,0,"CancelEventScene"),("CALL",4,1,1)]
    assert w[38][3] is False
    for pc,name,key,value in [(51,"ScreenImage","UNLOCK_DUNGEON_BISMARCK",314),
                              (57,"LogMessageContentOpen","INSTANCEDUNGEON0",20033)]:
        assert w[pc:pc+3]==[("SELF",4,0,name),("GETTABLE",6,0,key),("CALL",4,3,1)] and tab[key]==value
    r=scene(27)
    assert [r[i][3] for i in (13,22,31,40)]==[t[i][0] for i in range(77,81)]
    assert all("_ALPHINAUD_" in t[k][0] for k in range(77,81))
    assert r[43:54]==[("SELF",3,0,"QuestReward"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,3),
                     ("TEST",3,0,0),("JMP",0,51,0),("SELF",5,0,"QuestCompleted"),("CALL",5,2,1),
                     ("MOVE",5,3,0),("MOVE",6,4,0),("RETURN",5,3,0)]
    cuts=[]
    op=scene(21)
    assert op[0]==("SELF",3,0,"BeginCutScene") and op[23]==("SELF",3,0,"EndCutScene")
    assert not any(o[0]=="JMP" for o in op)
    bg=rows("TerritoryType",["Bg"],{401,436})
    assert bg[401]!=bg[436]
    for j,k in enumerate(range(867,871)):
        key=f"CUT_heavna506{j+1}0"
        pc=2+6*j
        assert op[pc:pc+3]==[("SELF",3,0,"PlayCutScene"),("GETTABLE",5,0,key),("CALL",3,3,1)]
        assert tab[key]==k
        cut=read(src.ROOT/f"data/story/cutscenes/{k}.json")
        assert cut["playedByQuests"]==[Q] and cut["cutb"]=="cut/"+src.native("Cutscene",{k})[k]["Column0"]+".cutb"
        path=(p.branch.ARCHIVE/cut["raw"]).resolve()
        assert (p.branch.ARCHIVE/"raw/cutb").resolve() in path.parents
        b=path.read_bytes()
        assert len(b)==cut["bytes"]==[37733,54029,263125,91605][j]
        level,=cut["level"]
        assert level.encode() in b and level!=bg[401]["Bg"] and (level==bg[436]["Bg"])==(j in (0,2))
        assert all(line["key"].encode() in b for line in cut["lines"])
        cuts.append(dict(cut=k,pc=pc,level=level,raw=cut["raw"],sha256=sha256(b).hexdigest(),lines=len(cut["lines"])))
    return cuts


def wind(tc):
    assert tc[Q]["OtherReward"]==2 and rows("QuestRewardOther",["Name"],{2})[2]["Name"]=="風脈泉"
    group=src.native("AetherCurrentCompFlgSet",{5})[5]
    ids=[group[f"Column{i}"] for i in range(1,16) if group[f"Column{i}"]]
    assert group["Column0"]==401 and ids==[2818108,2818109,2818110,2818111,2818112,2818116,2818117,2818119,2818122]
    quests=rows("AetherCurrent",["Quest"],set(ids))
    assert [quests[i]["Quest"] for i in ids]==[Q,67284,67437,67445,67446,0,0,0,0]
    for q,npc,level,current in SIDE:
        assert (tc[q]["IssuerStart"],tc[q]["IssuerLocation"],tc[q]["PreviousQuest[0]"])==(npc,level,Q-1)
        assert quests[current]["Quest"]==q
    assert src.native("EObj",{2006231},{"Column9"})[2006231]["Column9"]==2818119
    return dict(group=5,area=401,required=len(ids),questReward=2818108,otherQuests=SIDE,field=2818119,object=2006231)


def collect():
    tc=src.native("Quest",{Q-1,Q,N,67445,67446})
    assert (tc[Q-1]["TargetEnd"],tc[Q-1]["TodoParams[2].ToDoLocation[0]"])==(1014570,5927822)
    levels=src.native("Level",set(PATH+OTHERS+[5861849,10187158]))
    assert [(levels[k]["Object"],levels[k]["Type"],levels[k]["Territory"]) for k in
            (5861849,10187158,5861511,5861483,5916039,5859449)]==[
        (0,51,436),(0,51,401),(0,40,401),(2005517,45,401),(2006231,45,401),(1013100,8,401)]
    refs,r10=hints(levels)
    index=read(H/"objective-args/sources.json")
    seqs={r["Column0"]:r["Column1"] for r in src.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_FINISH"]==255 and all(seqs[f"SEQ_{k}"]==k for k in range(1,6))
    data={}
    records={}
    for q,actor,level in ((Q,1014570,5927822),(N,1014575,5932917)):
        sheet=tc[q]
        assert [sheet[k] for k in ("PreviousQuest[0]","PreviousQuest[1]","PreviousQuest[2]","PreviousQuestJoin",
               "ClassJobLevel[0]","ClassJobCategory0","IssuerStart","IssuerLocation")]==[q-1,0,0,1,57,142,actor,level]
        tab=src.params(sheet,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==actor and "SEQ_0" not in tab
        raw,fs,t=callbacks(q,refs[q],index[str(q)])
        data[q]=(raw,fs,t,tab)
        zero=[sheet[f"QuestListenerParams[{i}].Listener"] for i in range(64)
              if sheet[f"QuestListenerParams[{i}].Listener"] and sheet[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0]
        assert zero==([1014571] if q==Q else [1014564,1014622,1014573]) and actor not in zero
        for r in refs[q]["raw_listeners"]:
            assert p.listener(sheet,refs[q],r["actor_spawn_seq"],r["listener_raw"])["slot"]==r["slot"]
        records[q]=dict(name=sheet["Name"],previous=q-1,minimum=57,category=142,issuer=actor,location=level,
                        zone=401,slot=None,offerScene=0,offerPC=7,acceptedScene=1,acceptedPC=45 if q==Q else 39,
                        seqZero="OPEN",ui8al=0,priorBit1=False,raw=index[str(q)]["raw"],sha256=sha256(raw).hexdigest())
    raw,fs,t,tab=data[Q]
    _,nfs,nt,ntab=data[N]
    assert tc[N]["TodoParams[0].ToDoLocation[0]"]==5859449 and ntab["ACTOR4"]==1013100
    assert p.listener(tc[N],refs[N],1,1013100)["slot"]==3
    assert tc[Q]["TargetEnd"]==1014575 and tab["TERRITORYTYPE0"]==401 and tab["POPRANGE0"]==5861511
    assert [tc[Q][f"TodoParams[{i}].ToDoCompleteSeq"] for i in range(6)]==[1,2,3,4,5,255]
    assert [tc[Q][f"TodoParams[{i}].ToDoLocation[0]"] for i in range(6)]==[5814369,5883615,5883616,5861849,10187158,5932917]
    assert t[27][1]==t[28][1] and "俾斯麥" in t[27][1]
    assert {k:v for k,v in tc[Q].items() if "Reward" in k and v}==dict(GilReward=5000,ItemRewardType=1,OtherReward=2)
    deals=wind(tc)
    actors={s[1] for s in MAIN+BIND}
    names=rows("ENpcResident",["Singular"],actors|{1013100})
    assert all(names[n]["Singular"]=="阿爾菲諾" for n in [1014570,1014569,1013099,1014575,1013100])
    links=rows("ENpcBase",[f"ENpcData[{i}]" for i in range(5)],actors)
    assert all(Q in links[a].values() for a in actors) and N in links[1014575].values()
    for (stage,npc,level,slot,scene),actorKey in zip(MAIN+BIND,[0,2,4,5,9,3,6],strict=True):
        assert tab[f"ACTOR{actorKey}"]==levels[level]["Object"]==npc and levels[level]["Type"]==8
        if slot is not None:assert p.listener(tc[Q],refs[Q],stage,npc)["slot"]==slot
        if stage and isinstance(scene,int):assert names[npc]["Singular"] in t[29 if stage==255 else 23+stage][1]
    predicates(fs)
    fn,rules=p.director(raw,tab,seqs)
    assert fn=="0.1.5" and rules=={4:dict(pc=6,constant="INSTANCEDUNGEON0",content=20033)}
    assert p.listener(tc[Q],refs[Q],4,5010000)["slot"]==14
    assert p.listener(tc[Q],refs[Q],5,5020000)["slot"]==20
    assert src.native("EObj",{2005517},{"Column9"})[2005517]["Column9"]==1900619
    assert src.native("InstanceContentGuide",{1900619},{"Column0"})[1900619]["Column0"]==20033
    assert rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],{88})[88]==dict(
        Content=20033,ContentLinkType=1,TerritoryType=436)
    assert rows("InstanceContent",["ContentFinderCondition"],{20033})[20033]["ContentFinderCondition"]==88
    scope,=[r for r in read(H/"duty-service/scope.json") if r["quest"]==Q]
    assert scope["cfc"]==88 and [(s["seq"],s["type"]) for s in scope["steps"]]==[(4,"unresolved"),(5,"unresolved"),(255,"report")]
    return dict(registered=False,live=False,dispatch="OPEN",quests=records,layout=placement(levels),r10=r10,
        stages=[dict(stage=a,npc=b,level=c,slot=d,scene=e) for a,b,c,d,e in MAIN],
        bound=[dict(stage=a,npc=b,level=c,slot=d,symbol=e) for a,b,c,d,e in BIND],created=[],
        prompt=dict(scene=11,pc=32,defaultNo=True,rejectPC=40,requiresConfirmation=True),
        duty=dict(stage=4,cfc=88,content=20033,zone=436,entrance=401,level=5861483,eobj=2005517,guide=1900619,
                  arraySlot=None,image=314,openPC=57,listener=14,priorBit1=False),
        returnArea=dict(stage=5,slot=20,zone=401,source=5020000,requiresPlayerWitness=True,nonPlayerTruePC=230,
                        priorBit1=False,sceneCandidate=21,cuts=scenes(fs,t,tab,nfs,nt)),
        report=dict(scene=27,rewardPC=43,cancelJump=51,completePC=49,gil=5000,wind=deals),
        nextContact=dict(stage=1,actor=1013100,level=5859449,zone=401,slot=3))


if __name__=="__main__":
    result=collect()
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(dict(quests=list(result["quests"]),placed=len(result["layout"]),bound=[x["level"] for x in result["bound"]],
               cuts=[r["cut"] for r in result["returnArea"]["cuts"]],cfc=result["duty"]["cfc"],
               gil=result["report"]["gil"],current=result["report"]["wind"]["questReward"]))
