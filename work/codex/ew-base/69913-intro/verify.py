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
Q,N=69913,69914
BASE="cd4cb18"
PLACED={8956856:1040291,8928083:1038589,8866625:1037646,8945937:2011956,8945938:2011957,
        8945944:2011959,8932756:1040252,8932757:1040253,8957079:1040283,8933361:1040254,
        8932662:1040250,8932664:1040251,**{8932616+i:1038663+i for i in range(7)}}
POPS={9020035:962,8932820:957}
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
    key=f"quest/043/AktKma{121+q-Q}_0{q-65536}"
    hdr=intro.Exh(key)
    texts={i:(intro.read_col(hdr,b,0),intro.read_col(hdr,b,1))
           for pg,_ in hdr.pages for i,_,_,_,b in intro.load_page(key,pg)[3]}
    if q==Q:
        keybody,=[b for pg,_ in hdr.pages for i,_,_,_,b in intro.load_page(key,pg)[3] if i==25]
        off=hdr.dsz+struct.unpack_from(">I",keybody,hdr.cols[1][1])[0]
        body=keybody[off:keybody.index(0,off)]
        # The raw SeString, not a lossy Unicode rendering, distinguishes the paired EObj rows.
        assert body=="在".encode()+bytes.fromhex("02280cff05454f626af6")+(2011956).to_bytes(3,"big")+bytes.fromhex("0103")+"等待".encode()
        fn,=[f for f in tree.values() if src.instructions(f)==fs["OnScene00006"]]
        for i,num in [(1236,1),(1245,2),(1296,1),(1319,2)]:
            op,a,b,c=src.decode_ins(fn.code[i])
            assert (op,a,b)==("EQ",0,16) and c>=256 and fn.consts[c-256]==num
    return raw,fs,consts,texts


def hints(levels):
    refs={}
    with gzip.open(p.branch.ROUTES,"rt",encoding="utf8") as f:
        for i,line in enumerate(f,1):
            if i<4378:continue
            if i>4379:break
            r=json.loads(line)
            assert r["quest_id"]==65535+i and r["official_server_progression_verified"] is False
            refs[r["quest_id"]]=r
    assert [s["sequence"] for s in refs[Q]["steps"]]==[0,1,2,3,255]
    result=[]
    with gzip.open(local.R10,"rt",encoding="utf8") as f:
        for i,line in enumerate(f,1):
            if i<22321:continue
            if i>22327:break
            r=json.loads(line)
            j=i-22321
            n=Q if j<5 else N
            stage=[0,1,2,3,255,0,1][j]
            step=r["step"]
            source=refs[n]["steps"][j%5]
            assert (r["quest_id"],r["sequence_value"],r["runtime_verified"])==(n,stage,False)
            assert (source["sequence"],source["interaction"])==(stage,step["InteractionType"])
            lv=[8956856,8866625,8945937,None,8932756,8932756,8957079][j]
            if lv:
                row=levels[lv]
                assert (row["Object"],row["Territory"])==(step["DataId"],step["TerritoryId"])
                assert math.dist(intro.xyz(row),intro.xyz(step["Position"]))<.055
            else:
                assert step["TerritoryId"]==957 and step["DutyOptions"]["ContentFinderConditionId"]==783
            result.append(dict(line=i,quest=n,stage=stage,level=lv))
    assert len(result)==7
    return refs,result


def placements(levels):
    u32=local.u32
    targets=set(PLACED)|set(POPS)
    found={}
    for area,zone in intro.rows("TerritoryType",["Bg"],{987,957,962}).items():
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
                    assert kind==(40 if actor is None else 45 if actor>=2000000 else 8)
                    if actor:assert u32(data,at+48)==actor
                    xyz=struct.unpack_from("<3f",data,at+12)
                    assert layer["id"]=={8956856:263321,8928083:262688,9020035:264180,8866625:261663,
                                          8957079:263332,8933361:262759}.get(lv,262752)
                    if lv==8945938:
                        assert lv not in levels and (area,at)==(957,40428)
                    else:
                        r=levels[lv]
                        assert (r["Territory"],r["Object"],r["Type"])==(area,actor or 0,kind)
                        assert math.dist(intro.xyz(r),xyz)<.002
                    found[lv]=dict(area=area,layer=layer["id"],file=key,offset=at,hasLevel=lv in levels,
                                   actor=actor,kind=kind,xyz=[round(v,6) for v in xyz])
    assert set(found)==targets
    return [dict(instance=k,**found[k]) for k in sorted(found)]


def duty():
    names=src.native("EObjName",{2011956,2011957,2011959},{"Column0"})
    assert [names[n]["Column0"] for n in sorted(names)]==["指定地點","","進入點"]
    rows=src.native("EObj",set(names),{"Column9"})
    assert [rows[n]["Column9"] for n in sorted(names)]==[Q,Q,854437]
    assert src.native("ArrayEventHandler",{854437},{"Column0"})[854437]["Column0"]==1900788
    assert src.native("InstanceContentGuide",{1900788},{"Column0"})[1900788]["Column0"]==78
    dawn=src.native("DawnContent",{12})[12]
    assert [dawn[f"Column{j}"]for j in (0,8,9,10,12,13,14,15)]==[783,Q,3,2011959,1038663,1038664,1038665,1038666]
    cfc=intro.rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType","Name"],{783})[783]
    assert cfc==dict(Content=78,ContentLinkType=1,TerritoryType=952,Name="異形樓閣佐特塔")
    ic=intro.rows("InstanceContent",["ContentTodo","ContentFinderCondition","BNpcBaseBoss"],{78})[78]
    assert ic==dict(ContentTodo=35,ContentFinderCondition=783,BNpcBaseBoss=0)
    cols=["Text","Unknown0","Unknown2","Unknown3","Unknown4"]
    todo=intro.rows("ContentTodo",cols,{35})
    assert len(todo)==6
    for j in range(6):
        assert [todo[35,j][k] for k in cols]==[6,27100+j,1,j,False]
    h=intro.Exh("InstanceContentTextData")
    labels={i:intro.read_col(h,b,0) for pg,_ in h.pages for i,_,_,_,b in intro.load_page(h.sheet,pg)[3]
            if i in range(27100,27106)}
    assert [labels[i]for i in sorted(labels)]==["到達技巧之間","突破技巧之間","到達財富之間","突破財富之間","到達智慧之間","打倒梅格斯三姐妹"]
    terms=intro.rows("BNpcName",["Singular"])
    assert terms[10265]["Singular"]=="梅加斯三姐妹" and not any(x["Singular"]==labels[27105][2:] for x in terms.values())
    role,=[x for x in read(H/"duty-objective-roles/verified.json")["rows"] if x["cfc"]==783]
    assert role["binding"]==[Q,3,78,952] and role["candidate"] is None
    assert [r["text"]for r in role["objectives"]]==sorted(labels)
    ident,=[x for x in read(H/"duty-identity/verified.json")["rows"] if x["cfc"]==783]
    other,=[p for p in ident["pairs"] if p["nameId"]==10265]
    assert (other["baseId"],other["matchingRows"],other["source"])==(13297,0,"noLocalPair")
    return dict(stage=3,slot=5,cfc=783,content=78,zone=952,sourceArea=957,obj=2011959,level=8945944,
        handler=854437,arraySlot=0,guide=1900788,todo=35,texts=sorted(labels),labels=[labels[i] for i in sorted(labels)],
        noExactName=True,unconfirmed=[10265,13297],boss=None)


def collect():
    tc=src.native("Quest",{69903,69912,Q,N})
    levels=src.native("Level",set(PLACED)|set(POPS)|{8955996,8932875})
    assert [levels[k]["Territory"] for k in [8955996,8932875]]==[952,957]
    assert all(levels[k]["Type"]==51 for k in [8955996,8932875])
    assert (tc[69903]["TargetEnd"],tc[69903]["TodoParams[4].ToDoLocation[0]"])==(1040291,8956856)
    assert (tc[69912]["TargetEnd"],tc[69912]["TodoParams[2].ToDoLocation[0]"])==(1038589,8928083)
    refs,steps=hints(levels)
    md=read(H/"objective-args/sources.json")
    data={n:callbacks(n,md[str(n)],refs[n]) for n in (Q,N)}
    tabs={n:src.params(tc[n],"QuestParams",50,"ScriptArg") for n in (Q,N)}
    seq={r["Column0"]:r["Column1"]for r in src.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seq and seq["SEQ_OFFER"]==0 and seq["SEQ_FINISH"]==255
    assert all(seq[f"SEQ_{i}"]==i for i in range(1,5))
    def listen(n,j,stage,end,actor):
        t=tc[n]
        key=f"QuestListenerParams[{j}]."
        expected=[stage,end,actor,0,0]
        assert [t[key+v]for v in ("ActorSpawnSeq","ActorDespawnSeq","Listener","ConditionType","ConditionValue")]==expected
        alt,=[r for r in refs[n]["raw_listeners"] if r["slot"]==j]
        assert [alt[v]for v in ("actor_spawn_seq","actor_despawn_seq","listener_raw","condition_type","condition_value")]==expected
    accepted=[]
    for n,prev,who,lv,pc in [(Q,[69903,69912],1040291,8956856,21),(N,[Q],1040252,8932756,99)]:
        t=tc[n]
        _,calls,cs,text=data[n]
        assert [t[f"PreviousQuest[{j}]"] for j in range(3) if t[f"PreviousQuest[{j}]"]]==prev
        assert [t[k] for k in ("PreviousQuestJoin","ClassJobLevel[0]","ClassJobCategory0","IssuerStart","IssuerLocation")]==[1,81,142,who,lv]
        assert tabs[n]["ACTOR0"]==levels[lv]["Object"]==who
        assert not any(t[f"QuestListenerParams[{j}].Listener"]==who and
                       t[f"QuestListenerParams[{j}].ActorSpawnSeq"]==0 for j in range(64))
        assert calls["OnScene00000"][3:14]==[("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),
            ("CALL",3,4,2),("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,14,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        first=calls["OnScene00001"]
        assert [j for j,a in enumerate(first)if a[0]in ("JMP","RETURN")]==[len(first)-1]
        assert first[pc][3]=="QuestAccepted" and first[pc+1][0]=="CALL"
        assert calls["GetTodoArgs"][5][3]=="SEQ_0" and calls["GetTodoArgs"][8:11]==[("LOADK",5,0,0),("LOADK",6,0,0),("RETURN",5,3,0)]
        assert calls["IsTodoChecked"][5][3]=="SEQ_0" and calls["IsTodoChecked"][8][2]==0
        assert calls["_GetFreeWorkInfo"][-4:]==[("LOADK",2,0,0),("LOADK",3,0,0),("RETURN",2,3,0),("RETURN",0,1,0)]
        accepted.append(dict(quest=n,previous=prev,join="all",category=142,minimum=81,issuer=who,location=lv,
            area=levels[lv]["Territory"],slot=None,acceptPC=pc,guard="external-only" if n==Q else "requires-confirmed-SEQ_0",
            binding=None if n==Q else 8932757,raw=md[str(n)]["raw"],sha256=md[str(n)]["sha256"]))
    raw,fs,cs,text=data[Q]
    _,nf,_,nt=data[N]
    tab=tabs[Q]
    t=tc[Q]
    assert [(t[f"TodoParams[{i}].ToDoCompleteSeq"],t[f"TodoParams[{i}].ToDoLocation[0]"],t[f"TodoParams[{i}].ToDoQty"])
            for i in range(24)if t[f"TodoParams[{i}].ToDoCompleteSeq"]]==[(1,8866625,1),(2,8945937,1),(3,8955996,1),(4,8932875,1),(255,8932756,1)]
    assert [tab[x]for x in ("ACTOR1","EOBJECT0","EOBJECT1","EVENTACTION0","POPRANGE0","POPRANGE1")]==[1037646,2011957,2011956,12,9020035,8932820]
    assert src.native("EventAction",{12},{"Column0"})[12]["Column0"]=="等待"
    assert "納卜狄恩" in text[24][1] and "等待" in text[25][1] and "桑克瑞德" in text[28][1]
    assert not any(a[3]=="EVENTACTION0" for ops in fs.values()for a in ops if a[0]=="GETTABLE")
    for j,values in enumerate([(1,0,1037646),(1,255,2011957),(2,1,2011956),(2,255,1037646),
            (2,255,2011957),(3,2,5010000),*[(3,255,i) for i in [*range(1038663,1038670),1040250,1040251]],
            (3,255,2011957),(4,3,5020000),(255,4,1040252),(255,255,1040253)]):
        listen(Q,j,*values)
    for j,values in enumerate([(0,255,1040253),(1,0,1040283),(1,255,1040252),(1,255,1040254)]):
        listen(N,j,*values)
    for name in ("IsAcceptEvent","IsAnnounce"):
        a=name=="IsAcceptEvent"
        x=fs[name]
        end=len(x)-3
        # No SEQ_0 or SEQ_OFFER dispatch in 69913. The generic fallback returns false.
        assert [v[3]for v in x if v[0]=="GETTABLE" and str(v[3]).startswith("SEQ_")]==["SEQ_1","SEQ_2","SEQ_3","SEQ_4","SEQ_FINISH"]
        assert x[-3:]==[("LOADBOOL",7,0,0),("RETURN",7,2,0),("RETURN",0,1,0)]
        assert x[5:8]==p.callbacks.seq(1,35) and x[8:29]==intro.guard(8,3,"ACTOR1",end)
        assert x[29:35]==p.callbacks.plain("EOBJECT0",a,end,end)
        assert x[35:38]==p.callbacks.seq(2,71) and x[38:59]==intro.guard(38,3,"EOBJECT1",end)
        assert x[59:65]==p.callbacks.plain("ACTOR1",a,65,end) and x[65:71]==p.callbacks.plain("EOBJECT0",a,end,end)
        assert x[71:74]==p.callbacks.seq(3,140) and x[74:80]==p.callbacks.plain("BASE_ID_PLAYER",True,80,end)
        assert x[134:140]==p.callbacks.plain("EOBJECT0",a,end,end)
        j=170 if a else 152
        assert x[140:143]==p.callbacks.seq(4,j-3)
        assert x[j-3:j]==[("GETTABLE",7,0,"SEQ_FINISH"),("EQ",0,6,7),("JMP",0,end,0)]
        assert x[j:j+6]==p.callbacks.plain("ACTOR12",True,j+6,end)
        assert x[j+6:end]==p.callbacks.plain("ACTOR13",a,end,end)[:5]
        y=nf[name]
        finish=len(y)-3
        assert y[5:8]==p.callbacks.seq(0,35) and y[8:29]==intro.guard(8,3,"ACTOR0",finish)
        assert y[29:35]==p.callbacks.plain("ACTOR1",a,finish,finish)
        assert y[35:38]==p.callbacks.seq(1,71) and y[38:59]==intro.guard(38,3,"ACTOR2",finish)
    for j,pc in ((0,10),(1,21)):
        x=fs["IsTodoChecked"]
        assert x[pc]==("EQ",0,2,j) and x[pc+2][3]=="GetQuestUI8AL"
        assert x[pc+5]==("LE",1,261,5) and cs["IsTodoChecked"][5]==1
    assert fs["OnScene00002"][5][3]=="PlayCutScene" and tab[fs["OnScene00002"][6][3]]==2616
    assert all(fs["OnScene00003"][j][3].endswith(f"NAHBDEEN_000_0{i}") for i,j in enumerate([12,18,27],10))
    assert all(fs[f"OnScene{j:05}"]==[("RETURN",0,1,0)]for j in [4,5,8,18])
    play=fs["OnScene00006"]
    assert play[:6]==[("SELF",3,0,"InvisibleStandObject"),("GETTABLE",5,0,"INVIS_EOBJ0"),("CALL",3,3,1),
                      ("SELF",3,2,"Visible"),("GETTABLE",5,0,"VISIBLE_HIDE"),("CALL",3,3,1)]
    assert tab["INVIS_EOBJ0"]==2011959
    pcs=[j for j,v in enumerate(play)if v[0]=="SELF" and v[3]=="CreateCharacter"]
    assert pcs==list(range(80,193,14))
    made=[tab[play[j+1][3]] for j in pcs]
    assert made==[1036118,1036119,1026569,1026570,1026571,1032779,1036120,1016760,1038053]
    assert play[1224][3]=="Menu" and [play[j][3]for j in range(1225,1229)]==[text[i][0] for i in range(65,69)]
    assert play[1229]==("CALL",16,6,2)
    assert [play[i][2]for i in (1237,1244,1246,1259,1297,1318,1320,1335)]==[1245,1272,1260,1272,1319,1350,1336,1350]
    assert [play[i][3].split("_")[-1]for i in (1313,1327,1342)]==["045","046","047"]
    assert [j for j,v in enumerate(play)if v[0]=="RETURN"]==[2059]
    for j,method,arg,value in [(2028,"ScreenImage","SCREENIMAGE0",996),(2039,"LogMessageContentOpen","INSTANCEDUNGEON0",78)]:
        assert play[j:j+5]==[("LOADK",19,method,0),("SELF",17,0,19),("LOADK",19,arg,0),("GETTABLE",19,0,19),("CALL",17,3,1)]
        assert tab[arg]==value
    assert play[2050][2]=="FadeOut"
    _,rules=p.director(raw,tab,seq)
    assert rules=={3:dict(pc=6,constant="INSTANCEDUNGEON0",content=78)}
    a=fs["IsAcceptEvent"]
    assert [a[i][3]for i in (143,146,149,151,154)]==["BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType","TERRITORYTYPE0","GetQuestBitFlag8"]
    assert tab["TERRITORYTYPE0"]==957 and a[156][2]==1 and a[158][3] is False
    ret=fs["OnScene00019"]
    assert [tab[ret[j+1][3]] for j,v in enumerate(ret) if v[0]=="SELF" and v[3]=="PlayCutScene"]==[2617,2618]
    assert t["TargetEnd"]==tab["ACTOR12"]==tabs[N]["ACTOR0"]==1040252
    assert tab["ACTOR13"]==tabs[N]["ACTOR1"]==1040253
    assert not any(t[f"Reward[{i}]"]for i in range(7)) and not any(t[f"OptionalItemReward[{i}]"]for i in range(5))
    assert (t["GilReward"],t["ExpFactor"])==(3000,400)
    report=fs["OnScene00020"]
    for ops,defs in [(report,tab),(nf["OnScene00001"],tabs[N])]:
        assert ops[0][3]=="BindCharacter" and defs[ops[1][3]]==8932757 and ops[2][0]=="CALL"
    assert report[45:53]==[("SELF",4,0,"QuestReward"),("MOVE",6,2,0),("MOVE",7,1,0),("CALL",4,4,3),
                           ("TEST",4,0,0),("JMP",0,60,0),("SELF",6,0,"QuestCompleted"),("CALL",6,2,1)]
    qual=nf["IsQualified"]
    assert qual[5][3]=="SEQ_OFFER" and qual[8]==("JMP",0,88,0)
    assert qual[88:91]==[("LOADBOOL",9,1,0),("LOADK",10,0,0),("RETURN",9,3,0)]
    assert tc[N]["TodoParams[0].ToDoLocation[0]"]==8957079 and tabs[N]["ACTOR2"]==1040283
    assert "門衛" in nt[24][1] and "GATEKEEPER" in nf["OnScene00003"][12][3] and nf["OnScene00003"][42][3]=="FadeOut"
    assert all(not any(v[0]=="GETTABLE" and v[3]=="SEQ_2" for v in nf[name]) for name in ("IsAcceptEvent","IsAnnounce"))
    return dict(base=BASE,live=False,registered=False,accept=accepted,seqOffer=0,seqZero=None,layout=placements(levels),
        talk=dict(stage=1,npc=1037646,level=8866625,slot=0,scene=3,area=957,AL=0,flag1=False),
        offerMovie=dict(scene=2,movie=2616,pop=9020035,area=962,dispatch=None),
        wait=dict(stage=2,object=2011956,level=8945937,slot=2,scene=6,area=957,AL=0,flag1=False,
            action=12,hidden=2011959,created=made,menuPC=1224,menuRows=[66,67,68],reply=[45,46,47],image=996,content=78),
        extraObject=dict(id=2011957,instance=8945938,level=None,slots=[1,4,15],announce=False),
        duty=duty(),arrival=dict(stage=4,slot=16,area=957,scene=19,movies=[2617,2618],pop=8932820),
        report=dict(slot=17,scene=20,area=957,actor=1040252,level=8932756,bound=8932757,boundSlot=18,
                    pay=45,done=51,cancel=60,gil=3000),
        nextContact=dict(stage=1,npc=1040283,level=8957079,slot=1,scene=3,area=957),r10=steps,
        open=["SEQ_0","offer-authority","scene-2-travel","event-action-dispatch","scene-routing",
              "entrance-visibility","enemy-placement","duty-victory","actual-return","next-seq-2","live"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    out=collect()
    (HERE/"verified.json").write_text(json.dumps(out,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(dict(placed=len(out["layout"]),prior=out["accept"][0]["previous"],created=len(out["wait"]["created"]),
               targets=len(out["duty"]["texts"]),boss=out["duty"]["boss"],gil=out["report"]["gil"],next=out["accept"][1]["quest"]))
