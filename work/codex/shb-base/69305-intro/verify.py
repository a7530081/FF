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
Q,N=69305,69306
BASE="42028ab"
TEAM=["URIANGER","ALPHINAUD","ALISAIE","THANCRED","YSHTOLA","RYNE"]
PLACED={8262663:1032554,8262664:1032555,8260764:2010952,8260765:2010953,8270123:2010954,
        **{8260753+i:1032539+i for i in range(6)},**{8270114+i:1032545+i for i in range(6)}}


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
    key=f"quest/037/LucKmh{109+q-Q}_0{q-65536}"
    hdr=intro.Exh(key)
    texts={i:(intro.read_col(hdr,b,0),intro.read_col(hdr,b,1))
           for pg,_ in hdr.pages for i,_,_,_,b in intro.load_page(key,pg)[3]}
    return raw,fs,consts,texts


def hints(levels):
    routes={}
    with gzip.open(p.branch.ROUTES,"rt",encoding="utf8") as f:
        for i,line in enumerate(f,1):
            if i<3770:continue
            if i>3771:break
            r=json.loads(line)
            assert r["quest_id"]==65535+i and r["official_server_progression_verified"] is False
            routes[r["quest_id"]]=r
    assert [s["sequence"] for s in routes[Q]["steps"]]==[0,1,2,255]
    assert [s["sequence"] for s in routes[N]["steps"]][:2]==[0,2]
    steps=[]
    with gzip.open(local.R10,"rt",encoding="utf8") as f:
        for i,line in enumerate(f,1):
            if i<19167:continue
            if i>19171:break
            r=json.loads(line)
            step=r["step"]
            j=i-19167
            n=Q if j<4 else N
            stage=[0,1,2,255,0][j]
            link=routes[n]["steps"][j%4]
            assert (r["quest_id"],r["sequence_value"],r["runtime_verified"])==(n,stage,False)
            assert (link["sequence"],link["interaction"])==(stage,step["InteractionType"])
            lv=[8262664,8260753,None,8270118,8260753][j]
            if lv:
                row=levels[lv]
                assert (row["Object"],row["Territory"])==(step["DataId"],step["TerritoryId"])
                assert math.dist(intro.xyz(row),intro.xyz(step["Position"]))<.06
            else:
                assert step["TerritoryId"]==814 and step["DutyOptions"]["ContentFinderConditionId"]==714
            steps.append(dict(line=i,quest=n,stage=stage,level=lv))
    assert len(steps)==5
    return routes,steps


def layout(levels):
    # 898 and 918 point to the same zone asset. Count its objects once, not once per territory.
    bg=intro.rows("TerritoryType",["Bg"],{813,814,819,898,918})
    assert bg[898]==bg[918]
    u32=local.u32
    placed={}
    targets=set(PLACED)|{8260773,8260799,8270124,8270127,8341503,8373710}
    for area,layerId in ((813,252619),(814,252626),(819,252630),(918,252629)):
        path="bg/"+bg[area]["Bg"]
        lvb,_=local.archives.read(path+".lvb")
        table=20+u32(lvb,40)
        keys=[local.cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
        key,=[k for k in keys if k.endswith("/planevent.lgb")]
        data,_=local.archives.read(key)
        for g in local.parse(data,objects=True)["groups"]:
            for layer in g["layers"]:
                for obj in layer.get("objects",[]):
                    lv=obj["id"]
                    if lv not in targets:continue
                    at=obj["at"]
                    kind=u32(data,at)
                    base=u32(data,at+48)
                    pos=struct.unpack_from("<3f",data,at+12)
                    assert lv not in placed and u32(data,at+4)==lv
                    assert layer["id"]==(252884 if lv in (8270123,8373710) else layerId)
                    if lv in PLACED:
                        assert (kind,base)==(8 if PLACED[lv]<2000000 else 45,PLACED[lv])
                    else:assert kind==40
                    if lv in levels:
                        r=levels[lv]
                        assert (r["Territory"],r["Type"],r["Object"])==(area,kind,PLACED.get(lv,0))
                        assert math.dist(intro.xyz(r),pos)<.002
                    else:assert lv in (8341503,8373710,8270114,8270115,8270116,8270117,8270119)
                    placed[lv]=dict(area=area,layer=layer["id"],file=key,offset=at,hasLevel=lv in levels,
                        type=kind,actor=PLACED.get(lv),xyz=[round(v,5) for v in pos])
    assert set(placed)==targets
    assert {v for v in targets if v not in levels}=={8341503,8373710,8270114,8270115,8270116,8270117,8270119}
    assert math.dist(placed[8260773]["xyz"],placed[8341503]["xyz"])<.002
    return [dict(instance=k,**placed[k]) for k in sorted(placed)]


def objectives():
    cf=intro.rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType","Name"],{714})[714]
    assert cf==dict(Content=74,ContentLinkType=1,TerritoryType=898,Name="黑風海底阿尼德羅追憶館")
    fields=["ContentTodo","ContentDirectorBattleTalk","InstanceContentTextDataObjectiveStart",
            "InstanceContentTextDataObjectiveEnd","BNpcBaseBoss","ContentFinderCondition"]
    ic=intro.rows("InstanceContent",fields,{74})[74]
    assert [ic[x] for x in fields]==[14,0,24100,24117,9264,714]
    cols=["Text","Unknown0","Unknown2","Unknown3","Unknown4"]
    todo=intro.rows("ContentTodo",cols,{14})
    assert len(todo)==6
    h=intro.Exh("InstanceContentTextData")
    data={}
    for page,_ in h.pages:
        for i,_,_,_,body in intro.load_page(h.sheet,page)[3]:
            if i not in range(24100,24106):continue
            off=h.dsz+struct.unpack_from(">I",body,h.cols[0][1])[0]
            data[i]=body[off:body.index(0,off)]
    first=["到達淨化廣場","突破淨化廣場","到達信仰大堂","突破信仰大堂","到達概念之間"]
    assert [data[k].decode("utf8") for k in range(24100,24105)]==first
    assert data[24105]=="打倒".encode()+bytes.fromhex("02280fff09424e70634e616d65f2")+struct.pack(">H",9264)+b"\x01\x03"
    name=intro.rows("BNpcName",["Singular"],{9264})[9264]["Singular"]
    assert name=="魯克嘶・蒂母"
    b=intro.rows("BNpcBase",["Rank","ModelChara"],{9020,11519})
    assert b[11519]==dict(Rank=2,ModelChara=2865) and b[9020]!=b[11519]
    role,=[x for x in read(H/"duty-objective-roles/verified.json")["rows"] if x["cfc"]==714]
    assert role["binding"]==[Q,2,74,898] and role["candidate"]==[9264,11519]
    ident,=[x for x in read(H/"duty-identity/verified.json")["rows"] if x["cfc"]==714]
    assert ident["field13ObservedBases"]==[9020,11519]
    pair,=[x for x in ident["pairs"] if x["nameId"]==9264]
    assert (pair["baseId"],pair["source"],pair["matchingRows"])==(11519,"global73",25)
    for j in range(6):
        assert [todo[14,j][k] for k in cols]==[6,24100+j,1,j,False]
        assert role["objectives"][j]["text"]==24100+j
    return dict(todo=14,texts=list(range(24100,24106)),labels=first+["打倒"+name],
                bnpcName=9264,baseCandidate=11519,baseVerified=False)


def collect():
    tc=src.native("Quest",{Q-1,Q,N})
    levels=src.native("Level",set(PLACED)|{8260773,8260776,9976027,8260799,8260803,8270124,8270127,8341503,8373710})
    assert (tc[Q-1]["TargetEnd"],tc[Q-1]["TodoParams[5].ToDoLocation[0]"])==(1032554,8262663)
    routes,steps=hints(levels)
    metadata=read(H/"objective-args/sources.json")
    native={n:callbacks(n,metadata[str(n)],routes[n]) for n in (Q,N)}
    tables={n:src.params(tc[n],"QuestParams",50,"ScriptArg") for n in (Q,N)}

    def listen(n,i,seq,end,obj):
        pre=f"QuestListenerParams[{i}]."
        expected=[seq,end,obj,0,0]
        assert [tc[n][pre+x] for x in ("ActorSpawnSeq","ActorDespawnSeq","Listener","ConditionType","ConditionValue")]==expected
        ext,=[x for x in routes[n]["raw_listeners"] if x["slot"]==i]
        assert [ext[x] for x in ("actor_spawn_seq","actor_despawn_seq","listener_raw","condition_type","condition_value")]==expected

    accepted=[]
    for n,base,level,bound,pc in [(Q,1032555,8262664,[8262663],112),(N,1032539,8260753,[8260754,8260755,8260756,8260758],63)]:
        t=tc[n]
        _,calls,_,text=native[n]
        tab=tables[n]
        assert [t[x] for x in ("PreviousQuest[0]","ClassJobLevel[0]","ClassJobCategory0","IssuerStart","IssuerLocation")]==[n-1,80,142,base,level]
        assert tab["ACTOR0"]==base and levels[level]["Object"]==base
        assert not any(t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0 and t[f"QuestListenerParams[{i}].Listener"]==base for i in range(64))
        for name in ("IsAcceptEvent","IsAnnounce"):
            f=calls[name]
            assert f[5:8]==p.callbacks.seq(0,35 if n==Q else 53)
            assert f[8:29]==intro.guard(8,3,"ACTOR0",len(f)-3)
        assert calls["OnScene00000"][3][3]=="QuestOffer"
        first=calls["OnScene00001"]
        assert [i for i,a in enumerate(first) if a[0] in ("RETURN","JMP")]==[len(first)-1]
        assert first[pc][3]=="QuestAccepted" and first[pc+1][0]=="CALL"
        for slot,lv in enumerate(bound):
            j=3*slot
            assert first[j][3]=="BindCharacter" and tab[first[j+1][3]]==lv and first[j+2][0]=="CALL"
            listen(n,slot,0,255,PLACED[lv])
        assert [i for i,a in enumerate(first) if a[0]=="SELF" and a[3]=="BindCharacter"]==[3*i for i in range(len(bound))]
        accepted.append(dict(quest=n,raw=metadata[str(n)]["raw"],sha256=metadata[str(n)]["sha256"],issuer=base,
            level=level,area=levels[level]["Territory"],slot=None,previous=n-1,bind=bound,pc=pc))
    listen(N,4,1,0,5020000)
    assert native[N][1]["IsAcceptEvent"][56:62]==p.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,292,292)
    assert tc[N]["TodoParams[0].ToDoLocation[0]"]==8260803 and levels[8260803]["Territory"]==tables[N]["TERRITORYTYPE0"]==819
    assert tables[N]["POPRANGE0"]==8260799 and tc[N]["TodoParams[0].ToDoCompleteSeq"]==1

    t=tc[Q]
    tab=tables[Q]
    raw,fs,cs,texts=native[Q]
    assert [(t[f"TodoParams[{i}].ToDoCompleteSeq"],t[f"TodoParams[{i}].ToDoLocation[0]"],t[f"TodoParams[{i}].ToDoQty"])
            for i in range(24) if t[f"TodoParams[{i}].ToDoCompleteSeq"]]==[(1,8260753,1),(2,8260776,1),(3,9976027,1),(255,8270118,1)]
    assert [(levels[i]["Territory"],levels[i]["Type"]) for i in (8260776,9976027)]==[(898,51),(918,51)]
    assert "尤里安傑" in texts[24][1] and "雅・修朵拉" in texts[27][1] and "重返概念之間" in texts[4][1]
    dawn=src.native("DawnContent",{8})[8]
    assert [dawn[f"Column{j}"] for j in (0,8,9,10,11)]==[714,Q,2,2010952,0]
    for j,who in enumerate(TEAM):
        assert tab[f"ACTOR{j+2}"]==dawn[f"Column{j+12}"]==1032539+j
        listen(Q,j+1,1,0 if j==0 else 255,1032539+j)
        listen(Q,j+8,2,255,1032539+j)
        menu=fs[f"OnScene{11+j:05}"]
        assert menu[0][3]=="Menu" and who in menu[26][3]
        assert menu[30]==("EQ",0,3,2) and menu[31][2]==38 and menu[35][3]=="OpenDawnUI"
    listen(Q,7,2,1,5010000)
    listen(Q,14,3,2,5020000)
    listen(Q,15,3,2,2010953)
    listen(Q,17,255,3,2010953)
    for i,base in enumerate([1032549,2010953,1032546,1032547,1032548,1032545,1032550],16):
        listen(Q,i,255,3 if i<18 else 255,base)
    for name in ("IsAcceptEvent","IsAnnounce"):
        f=fs[name]
        accept=name=="IsAcceptEvent"
        end=len(f)-3
        assert f[35:38]==p.callbacks.seq(1,89) and f[38:59]==intro.guard(38,3,"ACTOR2",end)
        assert f[89:92]==p.callbacks.seq(2,134) and f[92:98]==p.callbacks.plain("BASE_ID_PLAYER",True,98,end)
        for i in range(6):
            j=98+i*6
            assert f[j:j+6]==p.callbacks.plain(f"ACTOR{i+2}",accept,j+6 if i<5 else end,end)
        j=176 if accept else 152
        assert f[j-3:j]==[("GETTABLE",7,0,"SEQ_FINISH"),("EQ",0,6,7),("JMP",0,end,0)]
        assert f[j:j+6]==p.callbacks.plain("ACTOR9",True,j+6,end)
        assert f[j+6:j+12]==p.callbacks.plain("EOBJECT0",accept,j+12,end)
    cut=fs["OnScene00004"]
    op=fs["OnScene00005"]
    back=fs["OnScene00017"]
    assert [cut[i][3] for i in [2,16,20,22]]==["PlayCutScene","FadeOut","WaitForFade","Skip"]
    assert [op[i][3] for i in [2,11,25,37]]==["FadeIn","ScreenImage","LogMessageContentOpen","FadeOut"]
    assert back[9][3]=="PlayCutScene"
    assert [tab[x[j][3]] for x,j in [(cut,3),(op,12),(op,26),(back,10)]]==[2244,861,74,2245]
    assert all(not any(o[0]=="JMP" for o in v) for v in (cut,op,back))
    defines={x["Column0"]:x["Column1"] for x in src.native("QuestSystemDefine",None).values()}
    _,gate=p.director(raw,tab,defines)
    assert gate=={2:dict(pc=6,constant="INSTANCEDUNGEON0",content=74)}
    f=fs["IsAcceptEvent"]
    assert f[134:137]==p.callbacks.seq(3,173)
    assert [f[i][3] for i in (137,140,143,145,148,161,164)]==["BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC",
             "GetCurrentTerritoryType","TERRITORYTYPE0","GetQuestBitFlag8","EOBJECT0","GetQuestUI8AL"]
    assert tab["TERRITORYTYPE0"]==918 and f[150][2]==1 and f[152][3] is False and f[167]==("LT",1,7,260)
    assert cs["IsAcceptEvent"][4]==1 and tab["EOBJECT0"]==2010953
    assert fs["IsAnnounce"][143:149]==p.callbacks.plain("EOBJECT0",False,193,193)
    assert [tab[f"POPRANGE{i}"] for i in range(3)]==[8270127,8270124,8260773]
    obj=src.native("EObj",{2010952,2010953,2010954},{"Column9"})
    assert [obj[i]["Column9"] for i in sorted(obj)]==[854212,Q,854231]
    arrays=src.native("ArrayEventHandler",{854212,854231})
    assert arrays[854212]["Column0"]==1900760 and src.native("InstanceContentGuide",{1900760},{"Column0"})[1900760]["Column0"]==74
    assert arrays[854231]["Column1"]==131363
    warp=src.native("Warp",{131363,131369},{"Column0","Column1","Column11"})
    assert [warp[i][f"Column{j}"] for i in (131363,131369) for j in (0,1)]==[8341503,814,8373710,918]
    assert fs["OnScene00018"][0][3]=="YesNo" and fs["OnScene00018"][1][3]==texts[76][0]
    assert warp[131369]["Column11"]==texts[76][1]=="要前往概念之間嗎？"
    assert 131369 not in tab.values()
    assert [t[x] for x in ("TargetEnd","GilReward","ExpFactor")]==[1032549,4000,20]
    assert tab["ACTOR9"]==1032549 and not any(t[f"Reward[{i}]"] for i in range(7))
    assert not any(t[f"OptionalItemReward[{i}]"] for i in range(5))
    last=fs["OnScene00020"]
    pcs=[j for j,a in enumerate(last) if a[0]=="SELF" and a[3]=="CreateCharacter"]
    assert pcs==[21,31,48,69,90,111,129]
    made=[tab[last[j+1][3]] for j in pcs]
    assert made==[1026571,1026571,1026568,1026567,1026569,1026570,1027137]
    assert [last[j+6] for j in pcs]==[("MOVE",i,10,0) for i in range(3,10)]
    visible=[(j,a[2],last[j+1][3])for j,a in enumerate(last) if a[0]=="SELF" and a[3]=="Visible"]
    assert visible==[(7,2,"VISIBLE_HIDE"),(28,3,"VISIBLE_HIDE"),(400,5,"VISIBLE_HIDE"),(524,5,"VISIBLE_SHOW")]
    walks=[(j,a[2])for j,a in enumerate(last) if a[0]=="SELF" and a[3]=="WalkOut"]
    assert walks==[(809,7),(816,9),(823,6),(830,8),(837,5),(844,1)]
    assert last[729:737]==[("SELF",10,0,"QuestReward"),("MOVE",12,2,0),("MOVE",13,1,0),("CALL",10,4,3),
        ("TEST",10,0,0),("JMP",0,901,0),("SELF",12,0,"QuestCompleted"),("CALL",12,2,1)]
    names=intro.rows("ENpcResident",["Singular"],set(made)|set(range(1032539,1032551)))
    for i,actor in enumerate((1026570,1026568,1026567,1026569,1026571,1027137)):
        assert names[actor]==names[1032539+i]==names[1032545+i]
    return dict(base=BASE,registered=False,live=False,accept=accepted,opening=dict(scenes=[4,5],movie=2244,image=861,content=74),
        duty=dict(cfc=714,area=898,level=8260764,objective=objectives()),
        arrival=dict(area=918,slot=14,scene=17,movie=2245),reentry=dict(obj=2010953,area=814,level=8260765,
        stages=[3,255],slots=[15,17],sceneCandidate=18,unboundWarp=131369),
        exit=dict(obj=2010954,area=918,level=8270123,handler=854231,arraySlot=1,warp=131363,landing=8341503),
        report=dict(scene=20,npc=1032549,level=8270118,slot=16,gil=4000,created=made,createdPC=pcs,
                    visibility=visible,walks=walks,rewardPC=729,completePC=735,cancelPC=901),
        layout=layout(levels),r10=steps,open=["scene-routing","layer-activation","real-party","battle-placement",
            "victory","real-player-arrival","reentry-dispatch","payment","live"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    out=collect()
    (HERE/"verified.json").write_text(json.dumps(out,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(dict(placed=len(out["layout"]),created=len(out["report"]["created"]),objectives=len(out["duty"]["objective"]["texts"]),
               entry=out["duty"]["level"],landing=out["exit"]["landing"],following=out["accept"][1]["quest"]))
