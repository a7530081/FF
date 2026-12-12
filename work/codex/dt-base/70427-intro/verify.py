"""70427 duty opening, return, and a separate 70428 offer. Static data, no service or game execution."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=70427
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


A,B=70427,70428
spec=importlib.util.spec_from_file_location("receivers",H/"duty-receivers/verify.py")
rc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


def extract():
    ids={A,B}
    defs={r["questId"]:r for r in links.added_json(HERE.parent/"definitions/definitions.patch")["quests"]
          if r["questId"] in ids}
    tc=u.native("Quest",ids)
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_FINISH"]==255
    meta=read(H/"objective-args/sources.json")
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as stream:
        refs={r["quest_id"]:(line,r) for line,s in enumerate(stream,1) if (r:=json.loads(s))["quest_id"] in ids}
    points={10279367,10279547,10332460,10284580,10284570,10509382,10284581,10279166,
            10851646,*range(10279255,10279260),*range(10284574,10284577)}
    levels=u.native("Level",points,{"Object","Type","Territory","X","Y","Z"})
    assert set(levels)==points
    def check(lid,npc,kind=8,zone=1187):
        v=levels[lid]
        assert (v["Object"],v["Type"],v["Territory"])==(npc,kind,zone)
    details={}
    tables={}
    code={}
    native={}
    for q,issuer,place,receiver,end,actor,slot,accept,cut,final in [
        (A,1046851,10279367,1046864,10279547,"ACTOR14",14,2,20,16),
        (B,1046864,10279547,1047504,10279255,"ACTOR18",36,1,47,43)]:
        t=tc[q]
        d=defs[q]
        assert not d["enabled"] and t["Expansion"]==5 and t["ClassJobLevel[0]"]==d["level"]==93
        assert t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142
        assert t["PreviousQuestJoin"]==1 and d["requirements"]["previous"]==[q-1]
        assert [t[f"PreviousQuest[{i}]"] for i in range(3)]==[q-1,0,0]
        assert (t["IssuerStart"],t["IssuerLocation"],t["TargetEnd"])==(issuer,place,receiver)
        assert links.targets(d["steps"][0])==[issuer] and links.targets(d["steps"][-1])==[receiver]
        assert t["OtherReward"]==0 and t["GilReward"]==d["rewards"]["gil"]
        check(place,issuer)
        check(end,receiver)
        tab=tables[q]=u.params(t,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==issuer and tab[actor]==receiver and "SEQ_0" not in tab
        assert issuer not in [t[f"QuestListenerParams[{i}].Listener"] for i in range(64)]
        assert [t[f"QuestListenerParams[{i}].Listener"] for i in range(64)
                if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0 and t[f"QuestListenerParams[{i}].Listener"]]==[
                issuer+i for i in range(1,5 if q==A else 8)]
        assert (t[f"QuestListenerParams[{slot}].Listener"],t[f"QuestListenerParams[{slot}].ActorSpawnSeq"])==(receiver,255)
        line,ref=refs[q]
        assert ref["official_server_progression_verified"] is False
        for s,action,obj in [(0,"AcceptQuest",issuer),(255,"CompleteQuest",receiver)]:
            route,=[r for r in ref["steps"] if r["sequence"]==s and r["interaction"]==action]
            assert any(v.get("actor_id")==obj for v in route["remaining_consumers"])
        src=meta[str(q)]
        path=(ARCH/src["raw"]).resolve()
        assert path.suffix==".luac" and (ARCH/"raw/luac").resolve() in path.parents
        raw=native[q]=path.read_bytes()
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        fs=registered(raw)
        ops=code[q]={k:u.instructions(f) for k,f in fs.items()}
        events={}
        for name in ("IsAcceptEvent","IsAnnounce"):
            first=post.branch(fs[name],0,"ACTOR0",seqs,tab)
            assert (first["pc"],first["actorPC"],first["uiPC"],first["flagPC"])==(5,8,12,19)
            last=rc.endpoint(fs[name],seqs,tab,actor)
            assert last["needsZero"] and last["stagePC"] is not None
            events[name]=dict(offer=first,report=last)
        assert not any({"YesNo","CancelEventScene"}&set(f.consts) for f in fs.values())
        assert [k for k,f in fs.items() if "QuestReward" in f.consts or "QuestCompleted" in f.consts]==[f"OnScene{final:05d}"]
        assert ops["OnScene00000"][:11]==[
            ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),("TEST",3,0,0),
            ("JMP",0,9,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,11,0),("LOADK",3,0,0),("RETURN",3,2,0)]
        assert ops[f"OnScene{accept:05d}"][cut][3]=="QuestAccepted"
        for method,expected in [("Menu",[7,8,9] if q==A else []),("CreateCharacter",[] if q==A else [24,43]),
                                ("BindCharacter",[] if q==A else [43])]:
            assert sorted(int(k[7:]) for k,f in fs.items() if k.startswith("OnScene") and method in f.consts)==expected
        details[q]=dict(name=d["name"],sha256=src["sha256"],raw=src["raw"],r10Line=line,issuer=issuer,
                        issuerLevel=place,issuerSlot=None,acceptScene=accept,acceptedPC=cut,receiver=receiver,
                        level=end,slot=slot,rewardScene=final,events=events,gil=t["GilReward"])
    cutscenes=[]
    for q,n,label,cid in [(A,1,"NCUT_KINACT02110",3300),(A,15,"NCUT_KINACT02120",3301),
                          (B,37,"NCUT_KINACT02130",3302)]:
        assert code[q][f"OnScene{n:05d}"][2:5]==[("SELF",3,0,"PlayCutScene"),("GETTABLE",5,0,label),("CALL",3,3,1)]
        assert tables[q][label]==cid
        cutscenes.append([q,n,label,cid])
    a=code[A]["OnScene00002"]
    for pc,method,key,value in [(36,"ScreenImage","SCREEN_IMAGE_UNLOCK_ID_TEPUI",1250),
                                (44,"LogMessageContentOpen","INSTANCEDUNGEON0",92)]:
        assert a[pc:pc+3]==[("SELF",3,0,method),("GETTABLE",5,0,key),("CALL",3,3,1)]
        assert tables[A][key]==value
    _,trace=links.functions(defs[A],meta[str(A)])
    text={i:(key,value) for i,key,value in read(ARCH/trace["textTable"])["rows"]}
    assert [text[i][1] for i in (57,58,59)]==["對話","編成小隊","取消"]
    menus=[]
    for n,speaker in [(7,"WUKLAMAT"),(8,"KRILE"),(9,"ALISAIE")]:
        a=code[A][f"OnScene{n:05d}"]
        assert a[3][3]=="Menu" and [x[3] for x in a[4:8]]==[text[i][0] for i in range(56,60)]
        assert a[9:11]==[("EQ",0,3,1),("JMP",0,30,0)] and a[23][3]=="Talk" and speaker in a[26][3]
        assert a[30:32]==[("EQ",0,3,2),("JMP",0,38,0)] and a[35][3]=="OpenDawnUI"
        assert a[38:40]==[("LOADBOOL",4,1,0),("RETURN",4,2,0)]
        menus.append(dict(scene=n,talkKey=a[26][3],menuPC=3,dawnPC=35))
    entry,=[r for r in read(H/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==A]
    assert (entry["stage"],entry["cfc"],entry["content"],entry["instanceZone"],entry["eobj"],
            entry["guide"],entry["level"])==(1,824,92,1193,2013642,1900849,10284570)
    check(10284570,2013642,45)
    check(10332460,0,51,1193)
    check(10284580,0,51)
    assert [tc[A][f"TodoParams[{i}].ToDoLocation[0]"] for i in range(3)]==[10332460,10284580,10279547]
    prior,=[r for r in read(H/"duty-return/verified.json")["bindings"] if r["quest"]==A]
    fn,bindings=c.director(native[A],tables[A],seqs)
    assert fn==prior["function"] and bindings=={1:dict(pc=6,constant="INSTANCEDUNGEON0",content=92)}
    assert prior["sha256"]==details[A]["sha256"] and prior["area"]["pc"]==113
    assert c.listener(tc[A],refs[A][1],1,5010000)["slot"]==4 and c.listener(tc[A],refs[A][1],2,5020000)["slot"]==13
    a=code[A]["IsAcceptEvent"]
    assert c.old.selector(a,110,6)==("SEQ_2",137) and c.old.selector(a,113,3)==("BASE_ID_TERRITORY_TYPE",187)
    assert a[116:119]==[("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,134,0)] and tables[A]["TERRITORYTYPE0"]==1187
    assert a[119][3]=="GetCurrentTerritoryType" and a[121][3]=="TERRITORYTYPE0"
    assert a[124][3]=="GetQuestBitFlag8" and a[126]==("LOADK",11,1,0) and a[128][3] is False
    assert a[134:136]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    _,reward=rc.script(native[A])
    assert [reward[k] for k in ("scene","rewardPC","completePC","skipPC")]==[16,30,36,45]
    a=code[A]["OnScene00016"]
    assert a[41][3]=="SystemTalk" and a[42][3]==text[73][0] and "親信戰友" in text[73][1]
    options=[(tc[A][f"OptionalItemReward[{i}]"],tc[A][f"OptionalItemCountReward[{i}]"]) for i in range(4)]
    assert options==[(5793,2),(5808,2),(5742,2),(27994,1)]
    assert options==[(v["itemId"],v["count"]) for v in defs[A]["rewards"]["optionalItems"]]
    return dict(quests=details,cutscenes=cutscenes,menus=menus,opening=dict(scene=2,image=1250,content=92),
                entry=entry,returnEvidence=prior,reward=reward,options=options,trustHintPC=41,
                wind=wind(refs[A][1],levels,check),after=after(tc[B],tables[B],code[B],refs[B][1],seqs,check),
                seqZero="OPEN",dispatch="OPEN",enabled=False)


def wind(ref,levels,check):
    r,=[s for s in ref["steps"] if s["interaction"]=="AttuneAetherCurrent"]
    assert r["sequence"]==255 and not r["gate_condition_available"] and not r["gate_ids"]
    hint=r["remaining_consumers"][0]["known_step_fields"]
    assert (hint["AetherCurrentId"],hint["DataId"],hint["TerritoryId"])==(2818411,2013931,1187)
    check(10509382,2013931,45)
    err=max(abs(hint["Position"][k]-levels[10509382][k]) for k in "XYZ")
    assert err<0.02
    currents=c.terms.rows("AetherCurrent",["Quest"])
    assert currents[2818411]["Quest"]==0 and not any(t["Quest"] in (A,B) for t in currents.values())
    group=c.terms.rows("AetherCurrentCompFlgSet",["Territory","AetherCurrents[12]"],{26})[26]
    assert group["Territory"]==1187 and group["AetherCurrents[12]"]==2818411
    objs=u.native("EObj",{2013931,2013642,2013636})
    assert [objs[k]["Column9"] for k in [2013931,2013642,2013636]]==[2818411,854744,B]
    g,=[x for x in read(u.ROOT/"config/travel/flight.json")["groups"] if x["id"]==26]
    obj,=[x for x in g["currents"] if x["id"]==2818411]
    assert obj["eObjId"]==2013931 and obj["levelId"]==10509382
    return dict(current=2818411,group=26,slot=12,eobj=2013931,level=10509382,territory=1187,
                maxCoordinateError=round(err,6),quest=0,required="OPEN")


def after(t,tab,ops,ref,seqs,check):
    both=["IsAcceptEvent","IsAnnounce"]
    r10=[v for x in ref["steps"] if x["sequence"]==1 and x["interaction"]=="Interact"
         for v in [x["remaining_consumers"]]]
    order=[v[0]["actor_id"] for v in r10]
    assert order==[1046872,1046874,1046873]
    assert [v[1]["value"] for v in r10]==[[None]*5+[n] for n in (128,32,64)]
    targets=[]
    for i in range(3):
        npc=1046872+i
        symbol=f"ACTOR{8+i}"
        check(10284574+i,npc)
        assert t[f"TodoParams[0].ToDoLocation[{i}]"]==10284574+i and tab[symbol]==npc
        assert c.listener(t,ref,1,npc)["slot"]==7+i and c.listener(t,ref,2,npc)["slot"]==27+i
        aa,bb=[ops[n] for n in both]
        p,j=74+i*6,74+i*21
        assert aa[p:p+6]==c.callbacks.plain(symbol,True,p+6,len(aa)-3)
        assert c.old.selector(bb,j,3)==(symbol,j+21)
        assert (bb[j+3],bb[j+4][3],bb[j+11][3],bb[j+13])==(
            ("LOADK",7,3,0),"GetQuestUI8AL","GetQuestBitFlag8",("LOADK",12,1+i,0))
        assert bb[j+15]==("EQ",1,9,False) and bb[j+15][3] is False
        targets.append(dict(actor=npc,level=10284574+i,slot=7+i,bit=i+1,acceptPC=p,announcePC=j,secondSlot=27+i))
    assert tab["EVENTACTION0"]==12
    functions=registered((ARCH/read(H/"objective-args/sources.json")[str(B)]["raw"]).read_bytes())
    steps={}
    for s,key,obj,lid,kind,slot in [(2,"EOBJECT0",2013636,10284581,45,18),(3,"ACTOR12",1046936,10279166,8,30)]:
        assert tab[key]==obj and c.listener(t,ref,s,obj)["slot"]==slot
        check(lid,obj,kind)
        assert t[f"TodoParams[{s-1}].ToDoLocation[0]"]==lid
        steps[s]=dict(key=key,id=obj,level=lid,slot=slot,
                      conditions={n:post.branch(functions[n],s,key,seqs,tab) for n in both})
    created={}
    for n,pcs,labels in [(24,[77,83,89,95,101,123,127],"WUKL KRIL EREN ALPH ALIS YOKH WUKL"),
                         (43,[86,95],"DOLL WUKL")]:
        a=ops[f"OnScene{n:05d}"]
        assert [i for i,x in enumerate(a) if x[0]=="SELF" and x[3]=="CreateCharacter"]==pcs
        created[n]=[]
        for pc,tag in zip(pcs,labels.split()):
            key=f"LOC_ACTOR_{tag}"
            assert a[pc+1][3]==key
            created[n].append(dict(pc=pc,key=key,base=tab[key]))
    assert [x["base"] for x in created[24]]==[1047302,1045158,1036997,1036118,1036119,1050221,1047302]
    assert [x["base"] for x in created[43]]==[1049671,1047302]
    assert ops["OnScene00024"][125][3]=="LOC_POS_YOKH_001" and tab["LOC_POS_YOKH_001"]==10851646
    check(10851646,0,5)
    a=ops["OnScene00043"]
    binds=[]
    for i,name in enumerate(["KRIL","EREN","ALPH","ALIS"]):
        pc=74+i*3
        key=f"BIND_ACTOR_{name}_{754+i:05d}"
        assert a[pc][3]=="BindCharacter" and a[pc+1][3]==key and tab[key]==10279256+i
        check(10279256+i,1047505+i)
        binds.append(dict(pc=pc,key=key,level=tab[key],npc=1047505+i))
    assert a[1393:1403]==[
        ("LOADK",16,"QuestReward",0),("SELF",14,0,16),("MOVE",16,2,0),("MOVE",17,1,0),("CALL",14,4,3),
        ("TEST",14,0,0),("JMP",0,1412,0),("LOADK",18,"QuestCompleted",0),("SELF",16,0,18),("CALL",16,2,1)]
    return dict(targets=targets,r10Order=order,steps=steps,created=created,binds=binds,
                rewardPC=1394,completedPC=1401,skipPC=1412)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(list(result["quests"]),[x["scene"] for x in result["menus"]],result["wind"],
          result["after"]["rewardPC"],result["dispatch"])
