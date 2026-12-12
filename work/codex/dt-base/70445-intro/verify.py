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
Q,N=70445,70446
BASE="2805125"
OFFER=[10321462,10321465,10321467,10321468,10321470]
EARLY=list(range(10321482,10321487))
END=[10306323,10306324,10306325]
PLACED={10321461:1047695,10321480:1047701,10764814:1047623,10321499:2013658,10321500:1047707,
        10321547:2013659,10924126:1051626,10306322:1047718,10312631:1046541,10306545:1047726,
        10746786:1051052,10594183:1050884,
        **dict(zip(OFFER,range(1047696,1047701))),**dict(zip(EARLY,range(1047702,1047707))),
        **dict(zip(END,range(1047719,1047722)))}
PATHS=[10319984,10319985]
POPS=[10321497,10321534,10306314]
MARKS=[10773837,10781297,10804464]
CREATED={7:[1047302,1036997],15:[1047302,1047302,1036997,1045158,1036118,1036119,1050363,1050362],
         18:[1047302,1036997,1045158,1036118,1036119,1047302]}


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
    key=f"quest/049/KinGmc{113+q-Q}_0{q-65536}"
    hdr=intro.Exh(key)
    texts={i:(intro.read_col(hdr,b,0),intro.read_col(hdr,b,1))
           for pg,_ in hdr.pages for i,_,_,_,b in intro.load_page(key,pg)[3]}
    if q==Q:
        keybody,=[b for pg,_ in hdr.pages for i,_,_,_,b in intro.load_page(key,pg)[3] if i==26]
        off=hdr.dsz+struct.unpack_from(">I",keybody,hdr.cols[1][1])[0]
        body=keybody[off:keybody.index(0,off)]
        # The raw SeString, not a lossy Unicode rendering, distinguishes the paired EObj rows.
        assert body=="在".encode()+bytes.fromhex("02280cff05454f626af6")+(2013658).to_bytes(3,"big")+bytes.fromhex("0103")+"等待".encode()
    return raw,fs,consts,texts


def extra(tables):
    hdr=intro.Exh("QuestDefineClient")
    assert hdr.variant==2 and hdr.dsz==8 and list(hdr.cols)==[(0,0),(7,4)]
    for page,_ in hdr.pages:
        for n,_,_,count,body in intro.load_page(hdr.sheet,page)[3]:
            if n not in tables:continue
            for j in range(count):
                sub,delta,value=struct.unpack_from(">HII",body,j*10)
                pos=count*10+delta
                label=body[pos:body.index(0,pos)].decode("utf8")
                assert label not in tables[n] or tables[n][label]==value
                tables[n][label]=value


def hints(levels):
    refs={}
    with gzip.open(p.branch.ROUTES,"rt",encoding="utf8") as f:
        for i,line in enumerate(f,1):
            if i<4910:continue
            if i>4911:break
            r=json.loads(line)
            assert r["quest_id"]==65535+i and r["official_server_progression_verified"] is False
            refs[r["quest_id"]]=r
    assert [s["sequence"] for s in refs[Q]["steps"]]==[0,1,1,1,2,3,4,5,255]
    result=[]
    with gzip.open(local.R10,"rt",encoding="utf8") as f:
        for i,line in enumerate(f,1):
            if i<25862:continue
            if i>25872:break
            r=json.loads(line)
            j=i-25862
            n=Q if j<9 else N
            stage=[0,1,1,1,2,3,4,5,255,0,255][j]
            step=r["step"]
            source=refs[n]["steps"][j%9]
            assert (r["quest_id"],r["sequence_value"],r["runtime_verified"])==(n,stage,False)
            assert (source["sequence"],source["interaction"])==(stage,step["InteractionType"])
            lv=[10321461,10746786,10594183,10321480,10764814,10321499,10321500,None,10306322,10312631,10306545][j]
            if lv:
                row=levels[lv]
                assert (row["Object"],row["Territory"])==(step["DataId"],step["TerritoryId"])
                assert math.dist(intro.xyz(row),intro.xyz(step["Position"]))<.055
            else:
                assert step["TerritoryId"]==1189 and step["DutyOptions"]["ContentFinderConditionId"]==829
            if j in (1,2):assert step["PickUpQuestId"]+65536==[70639,70650][j-1]
            if j==6:assert step["DialogueChoices"]==[dict(Prompt="TEXT_KINGMC113_04909_Q1_000_090",Type="YesNo",Yes=True)]
            result.append(dict(line=i,quest=n,stage=stage,level=lv))
    assert len(result)==11
    return refs,result


def current(tc):
    hints={}
    with gzip.open(p.terms.R10/"world_views/flight_current_conditions.jsonl.gz","rt",encoding="utf8") as f:
        for i,line in enumerate(f,1):
            r=json.loads(line)
            if r["group_id"]!=28:continue
            assert r["territory_id"]==1189 and not r["runtime_verified_here"]
            hints[r["slot"]]=(i,r["current_id"],r["quest_id"])
    row=intro.rows("AetherCurrentCompFlgSet",["Territory"]+[f"AetherCurrents[{i}]" for i in range(15)],{28})[28]
    assert row["Territory"]==1189 and len(hints)==15
    quests=intro.rows("AetherCurrent",["Quest"])
    assert [k for k,r in quests.items()if r["Quest"]==Q]==[2818429]
    config,=[r for r in read(src.ROOT/"config/travel/flight.json")["groups"] if r["id"]==28]
    cfg={r["id"]:r.get("questId",0) for r in config["currents"]}
    for i in range(15):
        c=row[f"AetherCurrents[{i}]"]
        assert hints[i][1:]==(c,quests[c]["Quest"]) and cfg[c]==quests[c]["Quest"]
    assert sum(bool(v[2])for v in hints.values())==5
    for slot,line,key,n,lv in [(0,176,2818429,Q,10321461),(3,184,2818432,70639,10746786),(4,185,2818433,70650,10594183)]:
        assert hints[slot]==(line,key,n)
        t=tc[n]
        assert (t["OtherReward"],t["PreviousQuest[0]"],t["IssuerLocation"],t["IssuerStart"])==(2,70444,lv,PLACED[lv])
    return dict(group=28,area=1189,quest=Q,slot=0,reward=2818429,sideQuests=[70639,70650],
        sideRewards=[2818432,2818433],r10=[176,184,185],flightUnlocked=None)


def placements(levels):
    u32=local.u32
    targets=set(PLACED)|set(POPS)|set(PATHS)
    found={}
    routes={}
    for area,zone in intro.rows("TerritoryType",["Bg"],{1189,1185}).items():
        path="bg/"+zone["Bg"]
        lvb,_=local.archives.read(path+".lvb")
        table=20+u32(lvb,40)
        keys=[local.cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
        key,=[k for k in keys if k.endswith("/planevent.lgb")]
        data,_=local.archives.read(key)
        for group in local.parse(data,objects=True)["groups"]:
            for layer in group["layers"]:
                for obj in layer.get("objects",[]):
                    lv=obj["id"]
                    if lv not in targets:continue
                    at=obj["at"]
                    kind=u32(data,at)
                    actor=PLACED.get(lv)
                    assert lv not in found and u32(data,at+4)==lv
                    assert kind==(65 if lv in PATHS else 40 if lv in POPS else 45 if actor>=2000000 else 8)
                    if actor:assert u32(data,at+48)==actor
                    xyz=struct.unpack_from("<3f",data,at+12)
                    expected={10746786:284731,10594183:283491,10312631:279903,10306545:280067}
                    assert layer["id"]==expected.get(lv,280254 if area==1189 else 280065)
                    r=levels[lv]
                    assert (r["Territory"],r["Object"],r["Type"])==(area,actor or 0,kind)
                    assert math.dist(intro.xyz(r),xyz)<.002
                    found[lv]=dict(area=area,layer=layer["id"],file=key,offset=at,
                                   actor=actor,kind=kind,xyz=[round(v,6) for v in xyz])
                    if lv not in PATHS:continue
                    # Infer local path triples from Type 65. Only compare the shared endpoints.
                    start,count=u32(data,at+48),u32(data,at+52)
                    assert (start,count)==(80,8 if lv==PATHS[0] else 3)
                    yaw=struct.unpack_from("<f",data,at+28)[0]
                    c,s=math.cos(yaw),math.sin(yaw)
                    x,y,z=xyz
                    pts=[]
                    for j in range(count):
                        dx,dy,dz=struct.unpack_from("<3f",data,at+start+16*j)
                        pts.append([x+c*dx+s*dz,y+dy,z+c*dz-s*dx])
                    routes[lv]=pts
    assert set(found)==targets
    a,b=[routes[k] for k in PATHS]
    overlap=[math.dist(v,w)for v,w in zip(a[-3:],b)]
    assert max(overlap)<.002
    start=math.dist(a[0],intro.xyz(levels[10321500]))
    end=math.dist(b[-1],intro.xyz(levels[10804464]))
    assert start<1 and 2<end<2.3
    return [dict(instance=k,**found[k]) for k in sorted(found)],dict(paths=PATHS,points=[8,3],
        sharedTail=3,maxDelta=round(max(overlap),6),toActor=round(start,4),toMarker=round(end,4),landing=None)


def duty():
    rows=src.native("EObj",{2013658,2013659},{"Column9"})
    assert [rows[n]["Column9"] for n in sorted(rows)]==[Q,854746]
    assert src.native("ArrayEventHandler",{854746},{"Column0"})[854746]["Column0"]==1900850
    assert src.native("InstanceContentGuide",{1900850},{"Column0"})[1900850]["Column0"]==96
    dawn=src.native("DawnContent",{27})[27]
    assert [dawn[f"Column{j}"]for j in (0,8,9,10,12,13,14,15)]==[829,Q,5,2013659,1047713,1047715,1047717,1047716]
    cfc=intro.rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType","Name"],{829})[829]
    assert cfc==dict(Content=96,ContentLinkType=1,TerritoryType=1194,Name="神聖禁地深空天坑")
    ic=intro.rows("InstanceContent",["ContentTodo","ContentFinderCondition","BNpcBaseBoss"],{96})[96]
    assert ic==dict(ContentTodo=75,ContentFinderCondition=829,BNpcBaseBoss=0)
    cols=["Text","Unknown0","Unknown2","Unknown3","Unknown4"]
    todo=intro.rows("ContentTodo",cols,{75})
    assert len(todo)==6
    for j in range(6):
        assert [todo[75,j][k] for k in cols]==[6,38600+j,1,j,False]
    last=src.native("InstanceContentTextData",{38605},{"Column0"})[38605]["Column0"]
    assert last=="打倒"+intro.rows("BNpcName",["Singular"],{12728})[12728]["Singular"]=="打倒錘顱巨兵"
    role,=[x for x in read(H/"duty-objective-roles/verified.json")["rows"] if x["cfc"]==829]
    assert role["binding"]==[Q,5,96,1194] and role["candidate"]==[12728,16839]
    assert [r["text"]for r in role["objectives"]]==list(range(38600,38606))
    ident,=[x for x in read(H/"duty-identity/verified.json")["rows"] if x["cfc"]==829]
    pair,=[v for v in ident["pairs"] if v["nameId"]==12728]
    assert (pair["baseId"],pair["matchingRows"],pair["source"])==(16839,3,"global73")
    return dict(stage=5,slot=19,cfc=829,content=96,zone=1194,sourceArea=1189,obj=2013659,level=10321547,
        handler=854746,arraySlot=0,guide=1900850,todo=75,texts=list(range(38600,38606)),
        last=last,candidate=[12728,16839],source="global73",placedBoss=None)


def collect():
    tc=src.native("Quest",{70444,Q,N,70639,70650})
    levels=src.native("Level",set(PLACED)|set(POPS+PATHS+MARKS)|{10321573,10306319,10319786})
    assert [levels[k]["Territory"] for k in [10321573,10306319]]==[1194,1185]
    assert all(levels[k]["Type"]==51 for k in [10321573,10306319])
    assert all((levels[k]["Type"],levels[k]["Territory"])==(5,1189) for k in MARKS)
    assert (tc[70444]["TargetEnd"],tc[70444]["TodoParams[4].ToDoLocation[0]"])==(1047688,10319786)
    assert levels[10319786]["Object"]==1047688
    refs,steps=hints(levels)
    md=read(H/"objective-args/sources.json")
    data={n:callbacks(n,md[str(n)],refs[n]) for n in (Q,N)}
    tabs={n:src.params(tc[n],"QuestParams",50,"ScriptArg") for n in (Q,N)}
    extra(tabs)
    seq={r["Column0"]:r["Column1"]for r in src.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seq and seq["SEQ_OFFER"]==0 and seq["SEQ_FINISH"]==255
    assert all(seq[f"SEQ_{i}"]==i for i in range(1,7))
    def listen(n,j,stage,end,actor):
        t=tc[n]
        key=f"QuestListenerParams[{j}]."
        expected=[stage,end,actor,0,0]
        assert [t[key+v]for v in ("ActorSpawnSeq","ActorDespawnSeq","Listener","ConditionType","ConditionValue")]==expected
        alt,=[r for r in refs[n]["raw_listeners"] if r["slot"]==j]
        assert [alt[v]for v in ("actor_spawn_seq","actor_despawn_seq","listener_raw","condition_type","condition_value")]==expected
    accepted=[]
    for n,who,lv,pc,pos in [(Q,1047695,10321461,150,3),(N,1046541,10312631,33,14)]:
        t=tc[n]
        _,calls,_,text=data[n]
        assert [t[f"PreviousQuest[{j}]"] for j in range(3) if t[f"PreviousQuest[{j}]"]]==[n-1]
        assert [t[k] for k in ("PreviousQuestJoin","ClassJobLevel[0]","ClassJobCategory0","IssuerStart","IssuerLocation")]==[1,95,142,who,lv]
        assert tabs[n]["ACTOR0"]==levels[lv]["Object"]==who
        assert not any(t[f"QuestListenerParams[{j}].Listener"]==who and
                       t[f"QuestListenerParams[{j}].ActorSpawnSeq"]==0 for j in range(64))
        assert calls["OnScene00000"][pos:pos+11]==[("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),
            ("CALL",3,4,2),("TEST",3,0,0),("JMP",0,pos+9,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,pos+11,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        first=calls["OnScene00001"]
        assert first[pc][3]=="QuestAccepted" and first[pc+1][0]=="CALL"
        accepted.append(dict(quest=n,previous=[n-1],join="all",category=142,minimum=95,issuer=who,location=lv,
            area=levels[lv]["Territory"],slot=None,offerPC=pos,acceptPC=pc,
            guard="requires-confirmed-SEQ_0" if n==Q else "external-only",
            raw=md[str(n)]["raw"],sha256=md[str(n)]["sha256"]))
    raw,fs,cs,text=data[Q]
    _,nf,_,nt=data[N]
    tab=tabs[Q]
    t=tc[Q]
    assert [tab[f"LOC_MARKER_{j:02d}"]for j in (1,2,3)]==MARKS
    assert [tab[f"POPRANGE{i}"]for i in range(3)]==POPS
    assert [tab[f"LOC_PATH_PC_{i:02d}"]for i in [1,2]]==PATHS
    assert [tab[k] for k in ("TERRITORYTYPE0","TERRITORYTYPE1","EOBJECT0","EVENTACTION0","ACTOR13",
             "INVIS_ACTOR_01","LOC_MOUNT_01")]==[1189,1185,2013658,12,1047707,1051626,281]
    assert t["MountRequired"]==0 and src.native("Mount",{281},{"Column0"})[281]["Column0"]=="阿爾科諾斯特"
    assert src.native("EventAction",{12},{"Column0"})[12]["Column0"]=="等待"
    assert not any(o[3]=="EVENTACTION0" for ops in fs.values()for o in ops if o[0]=="GETTABLE")
    assert [(t[f"TodoParams[{i}].ToDoCompleteSeq"],t[f"TodoParams[{i}].ToDoLocation[0]"],t[f"TodoParams[{i}].ToDoQty"])
            for i in range(24)if t[f"TodoParams[{i}].ToDoCompleteSeq"]]==[
            (1,10321480,1),(2,10764814,1),(3,10321499,1),(4,10321500,1),(5,10321573,1),(6,10306319,1),(255,10306322,1)]
    assert t["TodoParams[4].ToDoLocation[1]"]==t["TodoParams[5].ToDoLocation[1]"]==10321500
    names=src.native("ENpcResident",{1047701,1047623,1047707,1051626,1047718},{"Column0"})
    assert all(names[n]["Column0"] in text[i][1] for i,n in [(24,1047701),(25,1047623),(27,1047707),(30,1047718)])
    assert names[1051626]["Column0"]==names[1047707]["Column0"]=="剽悍的飛獸"
    assert text[28][1]==text[29][1]=="突破神聖禁地深空天坑"
    slots=[*[(0,255,n)for n in range(1047696,1047701)],(1,0,1047701),*[(1,255,n)for n in range(1047702,1047707)],
           (2,1,1047623),(3,2,2013658),(4,3,1047707),*[(4,255,n)for n in range(1047708,1047713)],
           (5,4,5010000),*[(5,255,n)for n in range(1047713,1047718)],(5,4,1047707),
           (6,5,5020000),(6,5,1047707),(6,5,1047713),(255,6,1047718),*[(255,255,n)for n in (1047719,1047720,1047721,1046541)],
           (255,6,1047707)]
    for j,values in enumerate(slots):listen(Q,j,*values)
    for j in range(4):listen(N,j,255,0 if j==0 else 255,1047726+j)
    for name in ("IsAcceptEvent","IsAnnounce"):
        x,y=fs[name],nf[name]
        end=len(x)-3
        assert [v[3] for v in x if v[0]=="GETTABLE" and str(v[3]).startswith("SEQ_")]==[
            "SEQ_0","SEQ_1","SEQ_4","SEQ_5","SEQ_6","SEQ_FINISH"]
        assert x[-3:]==y[-3:]==[("LOADBOOL",7,0,0),("RETURN",7,2,0),("RETURN",0,1,0)]
        for pc,stage,actor,to in [(5,0,"ACTOR0",59),(59,1,"ACTOR6",113),(113,4,"ACTOR13",167)]:
            assert x[pc:pc+3]==p.callbacks.seq(stage,to) and x[pc+3:pc+24]==intro.guard(pc+3,3,actor,end)
        pc=272 if name=="IsAcceptEvent" else 238
        assert x[pc:pc+6]==p.callbacks.plain("ACTOR25",True,pc+6,end)
        assert [v[3] for v in y if v[0]=="GETTABLE"]==["SEQ_FINISH","ACTOR1","ACTOR2","ACTOR3","ACTOR4"]
    for j in range(6):
        pc=10+11*j
        x=fs["IsTodoChecked"]
        assert x[pc]==("EQ",0,2,j) and x[pc+2][3]=="GetQuestUI8AL"
        assert x[pc+5]==("LE",1,261,5) and cs["IsTodoChecked"][5]==1
    def scene(i):return fs[f"OnScene{i:05d}"]
    def params(i,action):
        z=scene(i)
        return [tab[z[j+1][3]] for j,v in enumerate(z) if v[0]=="SELF" and v[3]==action]
    for i,lv in [(1,OFFER),(7,EARLY),(35,END)]:assert params(i,"BindCharacter")==lv
    for i,actors in CREATED.items():assert params(i,"CreateCharacter")==actors
    assert scene(7)[357][3].endswith("WUKLAMAT_000_015") and tab[scene(7)[100][3]]==10781297
    assert scene(13)[12][3].endswith("ERENVILLE_000_052") and scene(13)[18][3].endswith("ERENVILLE_000_053")
    assert scene(14)==[("RETURN",0,1,0)] and scene(15)[74][3]=="Visible" and scene(15)[75][3]=="VISIBLE_HIDE"
    ask,fly,land=scene(16),scene(17),scene(18)
    assert ask==scene(29)==scene(32)==scene(40)
    assert text[128][0]==ask[4][3]=="TEXT_KINGMC113_04909_Q1_000_090" and "飛獸" in text[128][1]
    assert ask[3][3]=="YesNo" and ask[6:9]==[("EQ",0,3,False),("JMP",0,10,0),("SELF",3,0,"CancelEventScene")]
    assert scene(30)==scene(33)==scene(41) and scene(30)[:36]==fly[:36]
    assert [fly[i][3]for i in (0,1,3,6,7,12,13,15,16,21,24,25,31,34,36,37)]==[
        "SetMount","LOC_MOUNT_01","SetFlying","PathMove","LOC_PATH_PC_01","InvisibleStandCharacter","ACTOR13",
        "InvisibleStandCharacter","INVIS_ACTOR_01","WaitForPathMove","PathMove","LOC_PATH_PC_02","FadeOut",
        "WaitForFade","Visible","VISIBLE_HIDE"]
    assert fly[4]==("LOADBOOL",5,1,0) and fly[-1]==("RETURN",0,1,0)
    assert scene(30)[39:41]==[("LOADBOOL",4,1,0),("RETURN",4,2,0)]
    assert [land[i][3] for i in (7,8,14,1156,1157,1164,1165,1172)]==[
        "Position","LOC_MARKER_03","SetMount","ScreenImage","UNLOCK_IMAGE_01","LogMessageContentOpen","INSTANCEDUNGEON0","FadeOut"]
    assert land[15]==("LOADK",9,0,0) and (tab["UNLOCK_IMAGE_01"],tab["INSTANCEDUNGEON0"])==(1251,96)
    _,rules=p.director(raw,tab,seq)
    assert rules=={5:dict(pc=6,constant="INSTANCEDUNGEON0",content=96)}
    x=fs["IsAcceptEvent"]
    assert [x[i][3]for i in (218,221,224,227,229,232)]==["SEQ_6","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC",
        "GetCurrentTerritoryType","TERRITORYTYPE1","GetQuestBitFlag8"]
    assert x[234][2]==1 and x[236][3] is False
    assert params(31,"PlayCutScene")==[3321]
    assert (t["TargetEnd"],t["GilReward"],t["ExpFactor"])==(1047718,1343,400)
    assert not any(t[f"Reward[{i}]"]for i in range(7)) and not any(t[f"OptionalItemReward[{i}]"]for i in range(5))
    assert scene(35)[72:80]==[("SELF",6,0,"QuestReward"),("MOVE",8,2,0),("MOVE",9,1,0),("CALL",6,4,3),
        ("TEST",6,0,0),("JMP",0,209,0),("SELF",8,0,"QuestCompleted"),("CALL",8,2,1)]
    offer=nf["OnScene00000"]
    assert [offer[j][3]for j in (0,4)]==["SystemTalk"]*2 and [offer[j][3]for j in (1,5)]==[nt[48][0],nt[49][0]]
    assert [tc[N][f"TodoParams[{i}].ToDoCompleteSeq"] for i in range(24)if tc[N][f"TodoParams[{i}].ToDoCompleteSeq"]]==[255]
    assert tc[N]["TodoParams[0].ToDoLocation[0]"]==10306545
    assert [params(i,"PlayCutScene")for i in [1,7,13,15,16,17,18,35]]==[[]]*8
    placed,route=placements(levels)
    return dict(base=BASE,live=False,registered=False,accept=accepted,seqZero=None,layout=placed,geometry=route,
        listeners=[dict(slot=j,stage=a,end=b,actor=c)for j,(a,b,c) in enumerate(slots)],
        bound={1:OFFER,7:EARLY,35:END},created=CREATED,stages=[
            dict(stage=1,actor=1047701,level=10321480,slot=5,scene=7,area=1189,guard="AL0-and-flag1-clear"),
            dict(stage=2,actor=1047623,level=10764814,slot=11,scene=13,area=1189,guard="host"),
            dict(stage=3,actor=2013658,level=10321499,slot=12,scene=15,area=1189,guard="host",action=12),
            dict(stage=4,actor=1047707,level=10321500,slot=13,scene=16,area=1189,guard="AL0-and-flag1-clear")],
        mount=dict(candidate=[16,17,18],otherPairs=[[29,30],[32,33],[40,41]],cancelPC=8,hidden=[1047707,1051626],
            npcLevel=10321500,otherLevel=10924126,mount=281,fly=True,paths=PATHS,waitFirstPC=21,marker=10804464,
            release=0,image=1251,content=96),current=current(tc),duty=duty(),
        arrival=dict(stage=6,slot=26,area=1185,scene=31,movies=[3321],pop=10306314),
        report=dict(slot=29,scene=35,area=1185,actor=1047718,level=10306322,boundSlots=[30,31,32],
                    pay=72,done=78,cancel=209,gil=1343),
        nextOffer=dict(warnings=[48,49],area=1185,actor=1046541,level=10312631,slot=None,stage=255),r10=steps,
        open=["SEQ_0","host-stages-2-3","scene-dispatch","flight-permissions","unresolved-4","gate-visibility",
              "enemy-placement","duty-victory","arrival-31","70446-offer-authority","live"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    out=collect()
    (HERE/"verified.json").write_text(json.dumps(out,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(dict(placed=len(out["layout"]),actors=len(out["listeners"]),current=out["current"]["reward"],
               shared=out["geometry"]["sharedTail"],targets=len(out["duty"]["texts"]),next=out["nextOffer"]["stage"]))
