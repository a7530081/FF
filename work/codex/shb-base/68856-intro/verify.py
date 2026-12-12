"""68856 gate, separate area triggers and the 68857 offer. Static data, no service or game execution."""
import gzip
import struct
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=68856
sys.dont_write_bytecode=True
sys.path.insert(0,str(H/"duty-post-talk"))
import collect_post as post
spec=importlib.util.spec_from_file_location("stage_links",H/"duty-stage-links/verify.py")
links=importlib.util.module_from_spec(spec)
spec.loader.exec_module(links)
c=links.c
u=c.src
read=u.read
ARCH=c.branch.ARCHIVE


def registered(raw):
    funcs={f.path:f for f in u.iter_protos(u.parse(raw))}
    reg={}
    for f in funcs.values():
        ops=u.instructions(f)
        assert not any(op[0]=="SETTABLE" and op[2]=="SEQ_0" for op in ops)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[1]==0 and b[3]==a[1]:
                reg[b[2]]=funcs[f"{f.path}.{a[2]}"]
    return reg


A,B=68856,68857
spec=importlib.util.spec_from_file_location("receivers",H/"duty-receivers/verify.py")
rc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


from exdio import Exh,load_page,read_col


def extract():
    defs={q["questId"]:q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
          for q in links.added_json(fp)["quests"] if q["questId"] in (A,B)}
    tc=u.native("Quest",{A,B})
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    meta=read(H/"objective-args/sources.json")
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as fd:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(fd,1) if (r:=json.loads(s))["quest_id"] in tc}
    places={7817597,7935423,7935427,7935425,7924194,7924204,7935424,7924191,7922336,7970130,7936894,8011405,
            7924192,7924202,7924203,7922338,7922339,7922340,7922337}
    levels=u.native("Level",places,{"Object","Type","Territory","X","Y","Z"})
    def check(lid,obj,zone,kind=8):
        v=levels[lid]
        assert (v["Object"],v["Territory"],v["Type"])==(obj,zone,kind)
    tabs,ops,scripts,texts,out={},{},{},{},{}
    for q,prev,issuer,start,area,end,loc,slot,actor,gil,n,pc,reward in [
        (A,68855,1027690,7817597,816,1029583,7924194,6,"ACTOR2",3290,1,36,8),
        (B,A,1029584,7924191,816,1030610,7970130,16,"ACTOR11",1139,1,149,18)]:
        t,d=tc[q],defs[q]
        assert not d["enabled"] and t["Expansion"]==3 and t["ClassJobLevel[0]"]==d["level"]==73
        assert t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142 and t["PreviousQuestJoin"]==1
        assert [t[f"PreviousQuest[{i}]"] for i in range(3)]==[prev,0,0] and d["requirements"]["previous"]==[prev]
        assert (t["IssuerStart"],t["IssuerLocation"],t["TargetEnd"])==(issuer,start,end)
        assert d["rewards"]["gil"]==t["GilReward"]==gil and t["OtherReward"]==(2 if q==A else 0)
        assert links.targets(d["steps"][0])==[issuer] and links.targets(d["steps"][-1])==[end]
        check(start,issuer,area)
        check(loc,end,816 if q==A else 819)
        assert not any(t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0 and
                       t[f"QuestListenerParams[{i}].Listener"]==issuer for i in range(64))
        line,ref=refs[q]
        assert not ref["official_server_progression_verified"] and c.listener(t,ref,255,end)["slot"]==slot
        for s,action,npc in [(0,"AcceptQuest",issuer),(255,"CompleteQuest",end)]:
            assert any(r["sequence"]==s and r["interaction"]==action and
                       any(v.get("actor_id")==npc for v in r["remaining_consumers"]) for r in ref["steps"])
        src=meta[str(q)]
        path=(ARCH/src["raw"]).resolve()
        assert (ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        fs=scripts[q]=registered(raw)
        code=ops[q]={k:u.instructions(f) for k,f in fs.items()}
        tab=tabs[q]=u.params(t,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==issuer and tab[actor]==end and "SEQ_0" not in tab
        _,trace=links.functions(d,src)
        texts[q]={k:v for i,k,v in read(ARCH/trace["textTable"])["rows"]}
        assert code["OnScene00000"][3:14]==[
            ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
            ("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,14,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        assert code[f"OnScene{n:05d}"][pc][3]=="QuestAccepted"
        ends={k:rc.endpoint(fs[k],seqs,tab,actor) for k in ("IsAcceptEvent","IsAnnounce")}
        assert all(r["stagePC"] is not None and r["needsZero"]==(q==B) for r in ends.values())
        _,paid=rc.script(raw)
        assert paid["scene"]==reward
        route=[]
        steps={x["seq"]:x for x in d["steps"]}
        direct=([(1,"EOBJECT0",2009840,7935423,816,0,3)] if q==A else
                [(0,"ACTOR0",1029584,7924191,816,None,1),(1,"ACTOR5",1029595,7922336,819,4,6),
                 (2,"ACTOR5",1029595,7922336,819,10,12)])
        for s,key,npc,lid,zone,index,hint in direct:
            check(lid,npc,zone,45 if key=="EOBJECT0" else 8)
            assert tab[key]==npc and links.targets(steps[s])==[npc]
            if s:
                assert c.listener(t,ref,s,npc)["slot"]==index and t[f"TodoParams[{s-1}].ToDoLocation[0]"]==lid
                assert any(x["interaction"]=="Interact" and x["sequence"]==s and
                           x["remaining_consumers"][0].get("actor_id")==npc for x in ref["steps"])
            gates={k:post.branch(fs[k],s,key,seqs,tab) for k in ("IsAcceptEvent","IsAnnounce")}
            assert all(g["pc"] is not None for g in gates.values())
            route.append(dict(stage=s,key=key,base=npc,level=lid,zone=zone,slot=index,sceneHint=hint,callbacks=gates))
        if q==A:
            assert steps[1]["type"]=="interact-eobj" and steps[1]["targetEobj"][0]["levelRow"]==7935423
            assert [steps[s]["type"] for s in (2,3)]==["unresolved","unresolved"]
            assert not any(r["sequence"]==3 for r in ref["steps"])
            assert not d["rewards"]["items"] and not d["rewards"]["optionalItems"]
            _,pairs=c.director(raw,tab,seqs)
            assert pairs=={2:dict(pc=6,constant="INSTANCEDUNGEON0",content=20062)}
            for k in ("IsAcceptEvent","IsAnnounce"):
                a=code[k]
                assert "SEQ_0" not in fs[k].consts and a[:5]==c.old.HEADER and a[-3:]==c.old.FALSE_END
                assert [c.old.selector(a,i,6) for i in (5,35,50)]==[
                    ("SEQ_1",35),("SEQ_2",50),("SEQ_3",83 if k=="IsAcceptEvent" else 65)]
                assert not any(r[0]=="SELF" and r[3]=="BindCharacter" for v in code.values() for r in v)
            assert all(not t[f"QuestListenerParams[{i}].Listener"] or
                       t[f"QuestListenerParams[{i}].ActorSpawnSeq"]!=0 for i in range(64))
        else:
            assert (t["Reward[0]"],t["ItemCountReward[0]"])==(27295,1)
        out[q]=dict(name=d["name"],raw=src["raw"],sha256=src["sha256"],r10Line=line,previous=prev,level=73,
                    category=142,issuer=issuer,start=start,zone=area,issuerSlot=None,offerPC=3,acceptedPC=pc,
                    route=route,receiver=end,receiverLevel=loc,slot=slot,finish=ends,reward=paid,gil=gil,other=t["OtherReward"])
    base={r[0]:r[1] for r in read(ARCH/"tables/ENpcResident.json")["rows"]}
    assert [base[i] for i in (1027690,1028110,1029583,1029584)]==["賽特","菲奧・烏兒","尤里安傑","桑克瑞德"]
    npcs=u.native("ENpcBase",{1027690,1029583,1029584})
    assert (npcs[1027690]["Column4"],npcs[1027690]["Column5"])==(68855,A)
    assert all((npcs[k]["Column2"],npcs[k]["Column3"])==(B,A) for k in (1029583,1029584))
    return dict(quests=out,offerBranch="no-sequence-zero",eligibility="OPEN",
                gate=gate(tc[A],tabs[A],ops[A],refs[A][1],check,levels),
                duty=duty(tc[A],tabs[A],ops[A],refs[A][1],check),
                nextOffer=following(tc[B],tabs[B],ops[B],refs[B][1],check),
                cuts=cuts(ops,tabs),dispatch="OPEN",enabled=False)


def gate(t,tab,ops,ref,check,levels):
    key="quest/033/LucKmb119_03320"
    h=Exh(key)
    token=bytes.fromhex("02280cff05454f626af6")+int(2009840).to_bytes(3,"big")+b"\x01\x03"
    offsets={}
    for pg,_ in h.pages:
        for i,_,_,_,row in load_page(key,pg)[3]:
            start=h.dsz+struct.unpack_from(">I",row,h.cols[1][1])[0]
            data=row[start:row.index(0,start)]
            if token in data:offsets[i]=data.index(token)
    assert offsets=={1:78,2:9,24:6}
    names={r[0]:r[1] for r in read(ARCH/"tables/EObjName.json")["rows"]}
    assert [names[i] for i in (2009840,2009841,2010063)]==["夢羽城大門","進入點","風脈泉"]
    objects=u.native("EObj",{2009840,2009841,2010063})
    assert [objects[i]["Column9"] for i in (2009840,2009841,2010063)]==[68856,854019,2818277]
    check(7936894,2010063,816,45)
    hint,=[x["remaining_consumers"][0]["known_step_fields"] for x in ref["steps"] if x["interaction"]=="AttuneAetherCurrent"]
    assert (hint["DataId"],hint["TerritoryId"],hint["AetherCurrentId"])==(2010063,816,2818277)
    assert all(abs(hint["Position"][k]-levels[7936894][k])<0.05 for k in "XYZ")
    assert not any(t[f"QuestListenerParams[{i}].Listener"] in (2009841,2010063) for i in range(64))
    group=u.native("AetherCurrentCompFlgSet",{15})[15]
    assert [group[f"Column{i}"] for i in (0,1,15)]==[816,2818263,2818277]
    curr=u.native("AetherCurrent",{2818263,2818277})
    assert curr[2818263]["Column0"]==68856 and curr[2818277]["Column0"]==0
    prior,=[x for x in read(H/"flight-currents/native.json")["zones"] if x["zone"]==816]
    assert prior["group"]==15 and [x["current"] for x in prior["currents"] if x["quest"]==68856]==[2818263]
    assert ops["OnScene00002"]==[("RETURN",0,1,0)]
    body=ops["OnScene00003"]
    assert body[:3]==[("SELF",3,2,"Visible"),("GETTABLE",5,0,"VISIBLE_HIDE"),("CALL",3,3,1)]
    assert body[12][3]=="GetRace" and body[14][3]=="GetSex" and body[18][3]=="ARRANGE_TYPE_BASE_FRONT"
    assert body[34:42]==[("SELF",5,0,"CreateCharacter"),("GETTABLE",7,0,"LCUT_ACTOR0"),("MOVE",8,1,0),
        ("GETTABLE",9,0,"ARRANGE_TYPE_RIGHT"),("LOADK",10,2,0),("CALL",5,6,2),
        ("SELF",6,5,"PlayActionTimeline"),("GETTABLE",8,0,"ACTION_TIMELINE_EVENT_LCUT_HIDE")]
    assert [(k,i) for k,a in ops.items() for i,o in enumerate(a) if o[0]=="SELF" and o[3]=="CreateCharacter"]==[("OnScene00003",34)]
    assert tab["LCUT_ACTOR0"]==1028110 and tab["ACTION_TIMELINE_EVENT_LCUT_HIDE"]==1078
    assert body[228][3]=="PlayVfx" and tab[body[229][3]]==760
    assert body[665][3]=="ScreenImage" and tab[body[666][3]]==751
    assert body[673][3]=="LogMessageContentOpen" and tab[body[674][3]]==20062
    action=u.native("EventAction",{46})[46]
    assert tab["EVENTACTION0"]==46 and action["Column0"]=="實行"
    assert (action["Column4"],action["Column5"])==(tab[body[29][3]],tab[body[272][3]])==(173,174)
    assert not any(x[0]=="GETTABLE" and x[3]=="EVENTACTION0" for v in ops.values() for x in v)
    return dict(textOffsets=offsets,stage=1,scene=3,hidden=2009840,createPC=34,created=1028110,argument="RIGHT/2",
                vfx=760,action=46,timelines=[173,174],screen=751,content=20062,fieldCurrent=[2010063,7936894,2818277],questCurrent=2818263,
                exactAction="OPEN")


def duty(t,tab,ops,ref,check):
    a,b=ops["IsAcceptEvent"],ops["IsAnnounce"]
    for stage,slot,i,j in [(1,1,29,29),(2,3,44,44),(3,5,77,59)]:
        assert c.listener(t,ref,stage,1027690)["slot"]==slot
        assert a[i:i+6]==c.callbacks.plain("ACTOR0",True,133,133)
        assert b[j:j+6]==c.callbacks.plain("ACTOR0",False,115,115)
    check(7935424,2009841,816,45)
    check(7935427,0,845,51)
    check(7935425,0,816,51)
    check(7924204,0,816,40)
    assert tab["POPRANGE0"]==7924204 and tab["TERRITORYTYPE0"]==816
    assert [t[f"TodoParams[{i}].ToDoLocation[0]"] for i in range(4)]==[7935423,7935427,7935425,7924194]
    assert c.listener(t,ref,2,5010000)["slot"]==2 and c.listener(t,ref,3,5020000)["slot"]==4
    prior,=[r for r in read(H/"duty-return/verified.json")["bindings"] if r["quest"]==A]
    assert prior["area"]["pc"]==53 and prior["area"]["territory"]==816 and not prior["area"]["needsSeqZero"]
    assert a[53:76]==[
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,77,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,74,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0"),
        ("EQ",0,7,8),("JMP",0,133,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,71,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,133,0),
        ("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    assert a[68][3] is False and b[53:59]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,59,115)
    options=u.native("ArrayEventHandler",{854019})[854019]
    assert [options["Column0"],options["Column1"]]==[1900751,1900752]
    guides=u.native("InstanceContentGuide",{1900751,1900752})
    assert [guides[i]["Column0"] for i in (1900751,1900752)]==[20062,20063]
    cfc=c.terms.rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],{657,658})
    fields=["ContentTodo","ContentDirectorBattleTalk","InstanceContentTextDataObjectiveStart",
            "InstanceContentTextDataObjectiveEnd","BNpcBaseBoss","ContentFinderCondition"]
    data=c.terms.rows("InstanceContent",fields,{20062,20063})
    for k,i,z in [(657,20062,845),(658,20063,858)]:
        assert cfc[k]==dict(Content=i,ContentLinkType=1,TerritoryType=z)
        assert [data[i][f] for f in fields]==[0,0,22000,22017,0,k]
    lines=u.native("InstanceContentTextData",set(range(22000,22018)))
    assert len(lines)==18 and sum(bool(d["Column0"]) for d in lines.values())==17
    old,=[r for r in read(H/"duty-objective-roles/verified.json")["rows"] if r["cfc"]==657]
    assert old["mode"]=="noTodo" and not old["objectives"] and old["candidate"] is None
    entry,=[r for r in read(H/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==A]
    assert (entry["cfc"],entry["level"],entry["zone"],entry["guide"],entry["slot"])==(657,7935424,816,1900751,2)
    return dict(entry=entry,area=prior["area"],nonPlayerTruePC=74,sharedRange=data,nonemptyTextRows=17,mode="noTodo",
                required="host-confirmed-result",physicalRouteRequired="OPEN")


def following(t,tab,ops,ref,check):
    bound=[]
    for n,s,slots in [(1,0,[3,0,1,2]),(12,2,[11,12,13,14])]:
        body=ops[f"OnScene{n:05}"]
        assert [i for i,o in enumerate(body) if o[0]=="SELF" and o[3]=="BindCharacter"]==[0,3,6,9]
        for pc,slot in zip((0,3,6,9),slots):
            level=tab[body[pc+1][3]]
            npc=t[f"QuestListenerParams[{slot}].Listener"]
            assert c.listener(t,ref,s,npc)["slot"]==slot
            check(level,npc,816 if n==1 else 819)
            bound.append(dict(scene=n,pc=pc,level=level,npc=npc,slot=slot))
    assert not any(o[0]=="SELF" and o[3]=="CreateCharacter" for a in ops.values() for o in a)
    body=ops["OnScene00018"]
    assert body[39][3]=="YesNo" and body[42][3]=="DEFAULT_NO" and body[47:49]==[("EQ",0,3,True),("JMP",0,62,0)]
    assert body[61]==("JMP",0,64,0) and body[62][3]=="CancelEventScene" and body[64][3]=="QuestReward"
    return dict(bind=bound,offerPC=3,acceptedPC=149,finalPrompt=39,cancelPC=62,cancelEffect="OPEN")


def cuts(ops,tabs):
    bg=c.terms.rows("TerritoryType",["Bg"],{816,819,843,845})
    out=[]
    for q,n,pc,k,z in [(A,6,7,1997,845),(A,6,16,1998,816),(B,6,2,1999,819),(B,19,6,2000,843)]:
        body=ops[q][f"OnScene{n:05}"]
        assert body[pc][3]=="PlayCutScene" and tabs[q][body[pc+1][3]]==k
        cut=read(u.ROOT/f"data/story/cutscenes/{k}.json")
        assert cut["playedByQuests"]==[q] and cut["cutb"]=="cut/"+u.native("Cutscene",{k})[k]["Column0"]+".cutb"
        path=(ARCH/cut["raw"]).resolve()
        assert (ARCH/"raw/cutb").resolve() in path.parents
        raw=path.read_bytes()
        assert len(raw)==cut["bytes"] and cut["level"]==[bg[z]["Bg"]] and bg[z]["Bg"].encode() in raw
        out.append(dict(quest=q,scene=n,pc=pc,cut=k,background=z,sha256=sha256(raw).hexdigest()))
    return out


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(list(result["quests"]),result["offerBranch"],result["duty"]["mode"],
          [r["slot"] for r in result["nextOffer"]["bind"][:4]],result["dispatch"])
