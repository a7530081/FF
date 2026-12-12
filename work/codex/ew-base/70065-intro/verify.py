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
Q,N=70065,70066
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
BIND=[9159991,9159993,9159994,9159995]
L0=list(range(9159991,9159996))
L1=list(range(9159686,9159691))
ACTORS=list(range(1039585,1039595))


def lines(path,start,stop):
    with gzip.open(path,"rt",encoding="utf8") as f:
        for i,s in enumerate(f,1):
            if i>stop:break
            if i>=start:yield i,json.loads(s)


def hints(levels):
    refs={}
    for line,r in lines(p.branch.ROUTES,4530,4531):
        q=r["quest_id"]
        assert line+65535==q and r["official_server_progression_verified"] is False
        refs[q]=r
    assert [(v["sequence"],v["interaction"]) for v in refs[Q]["steps"]]==[
        (0,"AcceptQuest"),(1,"Duty"),(255,"CompleteQuest")]
    stages=[(Q,0,"AcceptQuest",9159992),(Q,1,"Duty",None),(Q,255,"CompleteQuest",9159686),
            (N,0,"Interact",9159995),(N,0,"AcceptQuest",9159687),(N,1,"Interact",9162336)]
    records=[]
    for line,r in lines(intro.local.R10,23510,23515):
        q,seq,kind,lv=stages[line-23510]
        s=r["step"]
        assert r["quest_id"]==q and r["sequence_value"]==seq and r["runtime_verified"] is False
        assert s["InteractionType"]==kind
        record=dict(quest=q,line=line,stage=seq,kind=kind)
        if lv is None:
            assert s["TerritoryId"]==957 and s["DutyOptions"]=={"ContentFinderConditionId":844,"Enabled":True}
            record.update(cfc=844,enabledInHintOnly=True)
        else:
            local=levels[lv]
            assert s["DataId"]==local["Object"] and s["TerritoryId"]==local["Territory"]
            d=math.dist(intro.xyz(local),intro.xyz(s["Position"]))
            assert d<.05
            record.update(level=lv,delta=round(d,6))
            if lv==9159995:assert s["TargetTerritoryId"]==1056
        records.append(record)
    assert len(records)==6
    return refs,records


def placement(levels):
    # The same LGB covers two territories. Include lists contain layer set IDs, not territories.
    u32=intro.local.u32
    bg=rows("TerritoryType",["Bg"],{957,1050,1056})
    assert bg[1050]==bg[1056]
    points=[]
    for zone,need in ((957,L0+[9160008]),(1056,L1+[9159691])):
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
                assert ids==([256795] if zone==957 else [265594,266984])
                assert {sets[x] for x in ids}=={zone}
                if zone==1056:assert sets[264817]==1050 and 264817 not in ids
                level=levels[i]
                assert layer["id"]==(266074 if zone==1056 else 266097 if i==9160008 else 266051)
                assert (u32(data,at),u32(data,at+4))==(level["Type"],i) and level["Territory"]==zone
                if level["Type"] in (8,45):assert u32(data,at+48)==level["Object"]
                assert math.dist(struct.unpack_from("<3f",data,at+12),intro.xyz(level))<.001
                points.append(dict(level=i,actor=level["Object"],zone=zone,path=key,offset=at,layer=layer["id"],sets=ids))
    assert sorted(x["level"] for x in points)==sorted(L0+L1+[9159691,9160008])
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
    assert fs["OnScene00000"][3:14]==[
        ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
        ("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),
        ("JMP",0,14,0),("LOADK",3,0,0),("RETURN",3,2,0)]
    for name in ("IsAcceptEvent","IsAnnounce"):
        ops=fs[name]
        end=len(ops)-3
        assert ops[:5]==p.old.HEADER and ops[5:8]==p.callbacks.seq(0,53 if q==Q else 59)
        assert ops[8:29]==intro.guard(8,3,"ACTOR0",end) and ops[23][3] is False
        for j in range(4 if q==Q else 5):
            pc=29+j*6
            allow=name=="IsAcceptEvent" or j==4
            assert ops[pc:pc+6]==plain("ACTOR"+str(j+1),allow,pc+6 if j<(3 if q==Q else 4) else end,end)
    first=fs["OnScene00001"]
    assert [i for i,o in enumerate(first) if o[0] in ("JMP","RETURN")]==[len(first)-1]
    assert not any(o[0]=="SELF" and o[3] in ("Menu","YesNo","CancelEventScene") for o in first)
    key=f"quest/045/AktKmh{104+q-Q}_0{q-65536}"
    h=Exh(key)
    texts={i:(read_col(h,b,0),read_col(h,b,1)) for pg,_ in h.pages for i,_,_,_,b in load_page(key,pg)[3]}
    return raw,fs,texts


def area_and_report(fs):
    # The other-object return at 116 is not a signal to credit a player.
    for name in ("IsAcceptEvent","IsAnnounce"):
        ops=fs[name]
        accept=name=="IsAcceptEvent"
        end=len(ops)-3
        assert ops[53:56]==p.callbacks.seq(1,92)
        assert ops[56:62]==plain("BASE_ID_PLAYER",True,62,end)
        for j,key in enumerate((1,0,2,3,4)):
            pc=62+6*j
            assert ops[pc:pc+6]==plain("ACTOR"+str(key),accept,pc+6 if j<4 else end,end)
        finish=125 if accept else 107
        assert ops[92:95]==p.callbacks.seq(2,finish)
        if accept:
            assert ops[95:119]==[
                ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,119,0),
                ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,116,0),
                ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0"),
                ("EQ",0,7,8),("JMP",0,end,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
                ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,113,0),
                ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,end,0),
                ("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,end,0)]
            assert ops[110][3] is False
        else:
            assert ops[95:101]==plain("BASE_ID_TERRITORY_TYPE",True,101,end)
        assert ops[finish-6:finish]==plain("ACTOR4",accept,end,end)
        assert ops[finish:finish+3]==[("GETTABLE",7,0,"SEQ_FINISH"),("EQ",0,6,7),("JMP",0,end,0)]
        for j,k in enumerate((6,7,8,9,10,4)):
            pc=finish+3+6*j
            assert ops[pc:min(pc+6,end)]==plain(f"ACTOR{k}",accept or k==6,pc+6 if j<5 else end,end)[:min(6,end-pc)]


def cut(k,q,tab,ops,n,pc):
    assert ops[pc:pc+3]==[("SELF",3,0,"PlayCutScene"),("GETTABLE",5,0,"CUT_SCENE_01"),("CALL",3,3,1)]
    assert tab["CUT_SCENE_01"]==k
    trace=read(src.ROOT/f"data/story/cutscenes/{k}.json")
    assert trace["cutb"]=="cut/"+src.native("Cutscene",{k})[k]["Column0"]+".cutb"
    assert trace["playedByQuests"]==[q] and trace["defines"]==["CUT_SCENE_01"]
    assert trace["level"]==[rows("TerritoryType",["Bg"],{1056})[1056]["Bg"]]
    path=(p.branch.ARCHIVE/trace["raw"]).resolve()
    assert (p.branch.ARCHIVE/"raw/cutb").resolve() in path.parents
    raw=path.read_bytes()
    assert len(raw)==trace["bytes"]==(428265 if k==2815 else 977917)
    voices=sorted({r["cutbSpeaker"]["enpcId"] for r in trace["lines"] if (r.get("cutbSpeaker") or {}).get("enpcId")})
    assert voices==[1026570,1026571,1032779,1036120,1038053]
    actors=[raw.index(a.to_bytes(4,"little")) for a in voices]
    assert actors==([207992,207404,207796,207600,208188] if k==2815 else [672396,671808,672200,672004,672592])
    prompt=k-2806
    keys=[f"TEXT_VOICEMAN_06100_{kind}{prompt}_000_00{i}_NONE_VOICE" for kind,i in [("Q",1),("A",1),("A",2),("A",3)]]
    assert all(key in {v["key"] for v in trace["lines"]} for key in keys)
    offsets=[raw.index(key.encode("ascii")) for key in keys]
    assert offsets==([278218,278260,278302,278344] if k==2815 else [832216,832259,832302,832345])
    return dict(quest=q,scene=n,pc=pc,cut=k,raw=trace["raw"],sha256=sha256(raw).hexdigest(),voiceActors=voices,
                actorOffsets=actors,voicePrompt=prompt,keyOffsets=offsets,requiredAnswer="OPEN")


def scenes(fs,t,tab,nfs,nt,ntab):
    first=fs["OnScene00001"]
    assert first[:10]==[("SELF",4,0,"CreateCharacter"),("GETTABLE",6,0,"LOC_ACTOR_01"),("MOVE",7,2,0),
        ("GETTABLE",8,0,"ARRANGE_TYPE_BASE_FRONT"),("LOADK",9,0,0),("CALL",4,6,2),("MOVE",3,4,0),
        ("SELF",4,3,"Visible"),("GETTABLE",6,0,"VISIBLE_HIDE"),("CALL",4,3,1)]
    assert tab["LOC_ACTOR_01"]==1038053
    for j,lv in enumerate(BIND):
        pc=11+5*j
        k=f"BIND_ACTOR0{j+1}"
        assert first[pc:pc+4]==[("SELF",5+j,0,"BindCharacter"),("GETTABLE",7+j,0,k),
                              ("CALL",5+j,3,2),("MOVE",4+j,5+j,0)]
        assert tab[k]==lv
    assert [(i,o[3]) for i,o in enumerate(first) if o[0]=="SELF" and o[3] in ("BindCharacter","CreateCharacter")]==[
        (0,"CreateCharacter"),(11,"BindCharacter"),(16,"BindCharacter"),(21,"BindCharacter"),(26,"BindCharacter")]
    for j,(pc,reg) in enumerate(zip((262,315,357,393,404),(2,5,6,4,4))):
        assert first[pc]==("SELF",8,reg,"Talk") and first[pc+3][3]==t[52+j][0]
    assert first[482:484]==[("SELF",8,0,"QuestAccepted"),("CALL",8,2,1)]
    for pc,method,key,value in [(489,"ScreenImage","SCREENIMAGE_0",1092),(497,"LogMessageContentOpen","INSTANCEDUNGEON0",87)]:
        assert first[pc:pc+3]==[("SELF",8,0,method),("GETTABLE",10,0,key),("CALL",8,3,1)] and tab[key]==value
    assert [t[i][1] for i in (58,59,60)]==["對話","編成小隊","取消"]
    for j,row in enumerate((63,61,62,64)):
        ops=fs[f"OnScene{6+j:05}"]
        assert ops[3]==("SELF",3,0,"Menu") and [o[3] for o in ops[4:8]]==[t[k][0] for k in range(57,61)]
        assert ops[9:11]==[("EQ",0,3,1),("JMP",0,30,0)] and ops[26][3]==t[row][0]
        assert ops[30:37]==[("EQ",0,3,2),("JMP",0,38,0),("SELF",4,0,"Wait"),("LOADK",6,10,0),
                            ("CALL",4,3,1),("SELF",4,0,"OpenDawnUI"),("CALL",4,2,1)]
    for ops,pc,key in [(fs["OnScene00012"],15,t[66]),(fs["OnScene00018"],18,t[66]),(nfs["OnScene00006"],18,nt[53])]:
        assert key[1]=="要前往封寶之間嗎？"
        assert ops[pc:pc+5]==[("SELF",3,0,"YesNo"),("GETTABLE",5,0,key[0]),("CALL",3,3,2),
                            ("EQ",0,3,True),("JMP",0,pc+13,0)]
        assert ops[pc+10]==("SELF",4,0,"Skip") and ops[pc+13]==("RETURN",3,2,0)
    op=fs["OnScene00013"]
    assert [op[i][3] for i in (12,18,27,36,45)]==[t[k][0] for k in range(71,76)]
    assert all("_GRAHATIA_" in t[k][0] for k in range(71,76))
    assert op[48:56]==[("SELF",3,0,"QuestReward"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,3),
                       ("TEST",3,0,0),("JMP",0,66,0),("SELF",5,0,"QuestCompleted"),("CALL",5,2,1)]
    assert op[59:61]==[("SELF",5,0,"SystemTalk"),("GETTABLE",7,0,t[77][0])] and "親信戰友" in t[77][1]
    assert op[66:69]==[("MOVE",5,3,0),("MOVE",6,4,0),("RETURN",5,3,0)]
    nxt=nfs["OnScene00001"]
    assert nxt[25:27]==[("SELF",3,0,"QuestAccepted"),("CALL",3,2,1)]
    for ops in (op,fs["OnScene00011"],nxt):
        assert not any(o[0]=="SELF" and o[3] in ("BindCharacter","CreateCharacter","Menu","YesNo") for o in ops)
    for ops,pc,key,params,value in [(fs["OnScene00011"],19,"LOG_MESSAGE0",tab,12),(nxt,34,"LOG_MESSAGE0",ntab,13),
                                   (nxt,38,"LOG_MESSAGE1",ntab,14)]:
        assert ops[pc:pc+4]==[("SELF",3,0,"LogMessage"),("GETTABLE",5,0,"LOG_MSG_AKATUKI_NOTE_ADD_ITEM"),
                             ("GETTABLE",6,0,key),("CALL",3,4,1)] and params[key]==value
    return [cut(2815,Q,tab,fs["OnScene00011"],11,12),cut(2816,N,ntab,nxt,1,5)]


def collect():
    tc=src.native("Quest",{70064,Q,N})
    assert (tc[70064]["TargetEnd"],tc[70064]["TodoParams[3].ToDoLocation[0]"])==(1039585,9159991)
    levels=src.native("Level",set(L0+L1+[9159691,9159692,9170629,9160008,9162336]))
    assert [(levels[lv]["Object"],levels[lv]["Territory"],levels[lv]["Type"]) for lv in L0+L1]==[
        (actor,957 if actor<1039590 else 1056,8) for actor in ACTORS]
    assert [(levels[lv]["Object"],levels[lv]["Territory"],levels[lv]["Type"]) for lv in
            (9159691,9159692,9170629,9160008,9162336)]==[
        (0,1056,40),(0,1050,51),(0,1056,51),(2012839,957,45),(1039595,1056,8)]
    refs,r10=hints(levels)
    origin=read(H/"objective-args/sources.json")
    defines={r["Column0"]:r["Column1"] for r in src.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in defines and [defines[x] for x in ("SEQ_1","SEQ_2","SEQ_FINISH")]==[1,2,255]
    records={}
    data={}
    for q,actor,level in [(Q,1039586,9159992),(N,1039591,9159687)]:
        sheet=tc[q]
        assert [sheet[k] for k in ("PreviousQuest[0]","PreviousQuest[1]","PreviousQuest[2]","PreviousQuestJoin",
            "ClassJobLevel[0]","ClassJobCategory0","IssuerStart","IssuerLocation")]==[q-1,0,0,1,90,142,actor,level]
        tab=src.params(sheet,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==actor and "SEQ_0" not in tab and tab["TERRITORYTYPE0"]==1056 and tab["POPRANGE0"]==9159691
        raw,fs,text=callbacks(q,refs[q],origin[str(q)])
        data[q]=(raw,fs,text,tab)
        zero=[v for v in refs[q]["raw_listeners"] if v["actor_spawn_seq"]==0]
        assert [v["listener_raw"] for v in zero]==([1039585,1039587,1039588,1039589] if q==Q else
                                                     [1039590,1039592,1039593,1039594,1039589])
        assert not any(sheet[f"QuestListenerParams[{i}].Listener"]==actor and
                       sheet[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0 for i in range(64))
        for link in refs[q]["raw_listeners"]:
            assert p.listener(sheet,refs[q],link["actor_spawn_seq"],link["listener_raw"])["slot"]==link["slot"]
        records[q]=dict(name=sheet["Name"],previous=q-1,level=90,category=142,issuer=actor,layout=level,
                        zone=levels[level]["Territory"],slot=None,offer=0,accepted=1,acceptedPC=482 if q==Q else 25,
                        seqZero="OPEN",ui8al=0,bit1=False,raw=origin[str(q)]["raw"],sha256=sha256(raw).hexdigest())
    raw,fs,t,tab=data[Q]
    _,nfs,nt,ntab=data[N]
    assert [tab[f"ACTOR{i}"] for i in range(11)]==[1039586,1039585,1039587,1039588,1039589,5010000]+ACTORS[5:]
    assert [ntab[f"ACTOR{i}"] for i in range(7)]==[1039591,1039590,1039592,1039593,1039594,1039589,1039595]
    assert tc[N]["TodoParams[0].ToDoLocation[0]"]==9162336
    assert [tc[Q][f"TodoParams[{i}].ToDoCompleteSeq"] for i in range(3)]==[1,2,255]
    assert [tc[Q][f"TodoParams[{i}].ToDoLocation[0]"] for i in range(3)]==[9159692,9170629,9159686]
    assert t[24][1]==t[25][1] and "海底遺跡群" in t[24][1] and "古・拉哈・提亞" in t[26][1]
    assert tc[Q]["TargetEnd"]==1039590 and tc[Q]["GilReward"]==4839 and tc[Q]["ItemRewardType"]==1
    assert not any(v for k,v in tc[Q].items() if "Reward" in k and k not in ("GilReward","ItemRewardType"))
    names=rows("ENpcResident",["Singular"],set(ACTORS+[1026570,1026571,1032779,1036120,1038053,1039595]))
    for a,b,c in zip([1039585,1039586,1039587,1039588,1038053],[1039593,1039591,1039590,1039592,1039594],
                     [1036120,1026571,1032779,1026570,1038053]):
        assert names[a]==names[b]==names[c]
    links=rows("ENpcBase",[f"ENpcData[{i}]" for i in range(5)],{1039586,1039590,1039591,1039589})
    assert all(Q in v.values() for v in links.values()) and all(N in links[i].values() for i in (1039590,1039591,1039589))
    area_and_report(fs)
    fn,rules=p.director(raw,tab,defines)
    assert fn=="0.1.5" and rules=={1:dict(pc=6,constant="INSTANCEDUNGEON0",content=87)}
    slots=[p.listener(tc[Q],refs[Q],seq,npc)["slot"] for seq,npc in [(1,5010000),(2,5020000),(255,1039590)]]
    assert slots==[4,10,12]
    assert src.native("EObj",{2012839},{"Column9"})[2012839]["Column9"]==854591
    assert src.native("ArrayEventHandler",{854591},{"Column0"})[854591]["Column0"]==1900808
    assert src.native("InstanceContentGuide",{1900808},{"Column0"})[1900808]["Column0"]==87
    assert rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],{844})[844]==dict(
        Content=87,ContentLinkType=1,TerritoryType=1050)
    assert rows("InstanceContent",["ContentFinderCondition"],{87})[87]["ContentFinderCondition"]==844
    dawn=src.native("DawnContent",{19})[19]
    assert [dawn[f"Column{i}"] for i in (0,8,9,10,12,13,14,15)]==[844,Q,1,2012839]+ACTORS[:4]
    assert [p.listener(tc[Q],refs[Q],1,a)["slot"] for a in ACTORS[:4]]==[5,6,7,8]
    scope,=[r for r in read(H/"duty-service/scope.json") if r["quest"]==Q]
    assert scope["cfc"]==844 and [(s["seq"],s["type"]) for s in scope["steps"]]==[(1,"unresolved"),(2,"unresolved"),(255,"report")]
    cuts=scenes(fs,t,tab,nfs,nt,ntab)
    return dict(registered=False,live=False,dispatch="OPEN",quests=records,layout=placement(levels),r10=r10,cuts=cuts,
        bind=BIND,create=[1038053],dawn=dict(row=19,actors=ACTORS[:4],slots=[5,6,7,8],scenes=[6,7,8,9],option=2,openPC=35),
        duty=dict(cfc=844,content=87,zone=1050,layout=9160008,eobj=2012839,handler=854591,index=0,guide=1900808,
                  openPC=497,image=1092,stage=1,listener=4,priorBit1=False),
        returnArea=dict(stage=2,slot=10,zone=1056,source=5020000,requiresPlayerWitness=True,nonPlayerTruePC=116,
                        priorBit1=False,cutCandidate=2815,routeAlsoHasNpc=1039589),
        report=dict(stage=255,slot=12,actor=1039590,layout=9159686,zone=1056,scene=13,bind=[],create=[],
                    rewardPC=48,cancelJump=66,completePC=54,gil=4839,optionalItems=[],systemTalk=77),
        reentry=dict(actor=1039589,layout=9159995,area=957,yesNo=[[Q,2,11,12],[Q,255,17,18],[N,0,4,6]],
                     targetHint=1056,actualMovement="OPEN"),followingTarget=[1039595,9162336,1056])


if __name__=="__main__":
    result=collect()
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(dict(quests=list(result["quests"]),placed=len(result["layout"]),bound=result["bind"],created=result["create"],
               cuts=[(r["cut"],r["voicePrompt"]) for r in result["cuts"]],dawn=result["dawn"]["actors"],
               cfc=result["duty"]["cfc"],destination=result["returnArea"]["zone"],gil=result["report"]["gil"]))
