"""69598 contacts, duty, choice and 69599 offer. Static data, no service or game execution."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=69598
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


A,B=69598,69599
spec=importlib.util.spec_from_file_location("receivers",H/"duty-receivers/verify.py")
rc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


sys.path.insert(0,str(H/"duty-objective-roles"))
import collect_roles as roles


def extract():
    defs={q["questId"]:q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
          for q in links.added_json(fp)["quests"]if q["questId"]in (A,B)}
    tc=u.native("Quest",{A,B})
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    meta=read(H/"objective-args/sources.json")
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as fd:
        refs={r["quest_id"]:(i,r)for i,s in enumerate(fd,1)if (r:=json.loads(s))["quest_id"]in tc}
    ids={8659261,8667007,8680512,8698720,8687723,8680516,8680737,8681081,8688624,
         8659260,8667010,8667011,8697979,8697980,8697981,2469766,2469767,5675650,
         8680515,8680518,8680520,8680522,8680528,8680539}
    levels=u.native("Level",ids,{"Object","Territory","Type"})
    def check(lid,obj,zone,kind=8):
        v=levels[lid]
        assert (v["Object"],v["Territory"],v["Type"])==(obj,zone,kind)
    out,ops,tabs,bindings={},{},{},[]
    for q,prev,issuer,start,area,end,loc,zone,slot,actor,pc,accepted in [
        (A,69597,1036352,8659261,402,1036376,8680516,130,25,"ACTOR12",0,390),
        (B,A,1036376,8680516,130,1036399,8688624,351,22,"ACTOR19",3,1450)]:
        d,t=defs[q],tc[q]
        assert d["name"]==t["Name"] and not d["enabled"] and t["Expansion"]==3
        assert t["ClassJobLevel[0]"]==d["level"]==80 and t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142
        assert t["PreviousQuestJoin"]==1 and [t[f"PreviousQuest[{i}]"]for i in range(3)]==[prev,0,0]
        assert d["requirements"]["previous"]==[prev] and (t["IssuerStart"],t["IssuerLocation"],t["TargetEnd"])==(issuer,start,end)
        assert links.targets(d["steps"][0])==[issuer] and links.targets(d["steps"][-1])==[end]
        check(start,issuer,area)
        check(loc,end,zone)
        assert not any(t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0 and
                       t[f"QuestListenerParams[{i}].Listener"]==issuer for i in range(64))
        line,ref=refs[q]
        assert not ref["official_server_progression_verified"] and c.listener(t,ref,255,end)["slot"]==slot
        assert any(r["sequence"]==255 and r["interaction"]=="CompleteQuest" and
                   r["remaining_consumers"][0]["actor_id"]==end for r in ref["steps"])
        src=meta[str(q)]
        path=(ARCH/src["raw"]).resolve()
        assert (ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        fs=registered(raw)
        code=ops[q]={k:u.instructions(f)for k,f in fs.items()}
        tab=tabs[q]=u.params(t,"QuestParams",50,"ScriptArg")
        assert tab["ACTOR0"]==issuer and tab[actor]==end and "SEQ_0" not in tab
        assert code["OnScene00000"][pc:pc+11]==[
            ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
            ("TEST",3,0,0),("JMP",0,pc+9,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,pc+11,0),
            ("LOADK",3,0,0),("RETURN",3,2,0)]
        assert code["OnScene00001"][accepted][3]=="QuestAccepted"
        ends={k:rc.endpoint(fs[k],seqs,tab,actor) for k in ("IsAcceptEvent","IsAnnounce")}
        assert all(v["stagePC"] is not None and v["needsZero"]for v in ends.values())
        route=[]
        steps={v["seq"]:v for v in d["steps"]}
        visits=[(0,"ACTOR0",issuer,start,area,None,1)]
        if q==A:
            visits+=[(1,"ACTOR4",1036368,8667007,130,3,5),(2,"ACTOR10",1036374,8680512,130,9,11)]
            assert [s["type"]for s in d["steps"]]==["accept","talk","talk","unresolved","unresolved","report"]
            _,pairs=c.director(raw,tab,seqs)
            assert pairs=={3:dict(pc=6,constant="INSTANCEDUNGEON0",content=77)}
            assert not any(r["sequence"]==4 for r in ref["steps"])
        else:
            visits+=[(1,"ACTOR8",1036388,8681081,131,7,None)]
        for stage,key,npc,lid,z,index,scene in visits:
            check(lid,npc,z)
            assert tab[key]==npc and links.targets(steps[stage])==[npc]
            if stage:
                assert c.listener(t,ref,stage,npc)["slot"]==index and t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==lid
            assert any(r["sequence"]==stage and r["interaction"]==("Interact"if stage else "AcceptQuest") and
                       any(v.get("actor_id")==npc for v in r["remaining_consumers"]) for r in ref["steps"])
            predicates={k:post.branch(fs[k],stage,key,seqs,tab) for k in ("IsAcceptEvent","IsAnnounce")}
            assert all(r["pc"]is not None for r in predicates.values())
            route.append(dict(stage=stage,base=npc,level=lid,zone=z,slot=index,sceneHint=scene,callbacks=predicates))
        out[q]=dict(name=d["name"],previous=prev,raw=src["raw"],sha256=src["sha256"],r10Line=line,category=142,level=80,
                    offerPC=pc,acceptedPC=accepted,route=route,receiver=end,receiverLevel=loc,slot=slot,finish=ends)
    base=u.native("ENpcBase",{1036352,1036376,1036374})
    assert [base[1036352][f"Column{i}"]for i in (3,4)]==[69597,A]
    assert all([base[n][f"Column{i}"]for i in (2,3)]==[A,B]for n in (1036374,1036376))
    for q,stage,n,npcs,slots,created in [
        (A,0,1,[1036351],[2],[1022448]),
        (A,1,5,[1036371,1036372,1036369,1036370,1036373,1001380,1001381,1011818],
         [4,5,6,7,8,None,None,None],[1022448,1022448,1003873]),
        (A,2,11,[],[],[]),(A,255,26,[],[],[]),
        (B,0,1,[1036375,1036377,1036378,1036379,1036380,1036387],[0,1,2,3,4,5],[1022448,1022448,1003873])]:
        body=ops[q][f"OnScene{n:05}"]
        bind=[i for i,o in enumerate(body)if o[0]=="SELF" and o[3]=="BindCharacter"]
        make=[i for i,o in enumerate(body)if o[0]=="SELF" and o[3]=="CreateCharacter"]
        assert [tabs[q][body[i+1][3]]for i in make]==created
        group=[]
        t=tc[q]
        for i,npc,slot in zip(bind,npcs,slots,strict=True):
            lid=tabs[q][body[i+1][3]]
            z=402 if (q,stage)==(A,0) else 130
            check(lid,npc,z)
            if slot is not None:
                assert c.listener(t,refs[q][1],stage,npc)["slot"]==slot
            else:
                assert not any(t[f"QuestListenerParams[{j}].Listener"]==npc for j in range(64))
            group.append(dict(pc=i,npc=npc,level=lid,zone=z,slot=slot))
        bindings.append(dict(quest=q,stage=stage,scene=n,bound=group,created=created,createPC=make))
    return dict(quests=out,bindings=bindings,enabled=False,seqZero="OPEN",dispatch="OPEN",
                duty=duty(tc[A],tabs[A],ops[A],refs[A][1],check),reward=choices(tc[A],ops[A],defs[A]),
                movies=movies(tabs[A],ops[A]))


def duty(t,tab,code,ref,check):
    check(8680737,2011521,130,45)
    check(8698720,0,938,51)
    check(8687723,0,130,51)
    assert [t[f"TodoParams[{n}].ToDoLocation[0]"]for n in range(5)]==[8667007,8680512,8698720,8687723,8680516]
    assert c.listener(t,ref,3,5010000)["slot"]==16 and c.listener(t,ref,4,5020000)["slot"]==24
    assert [c.listener(t,ref,s,1036376)["slot"]for s in (2,3,255)]==[11,18,25]
    assert [c.listener(t,ref,s,1036374)["slot"]for s in (2,3,255)]==[9,23,32]
    a,b=code["IsAcceptEvent"],code["IsAnnounce"]
    assert a[215:239]==[
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,289,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,236,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0"),
        ("EQ",0,7,8),("JMP",0,289,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,233,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,289,0),
        ("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,289,0)]
    # Stage mismatch skips to SEQ_FINISH. Wrong object at the matching stage returns false.
    assert b[214]==("JMP",0,221,0)
    assert b[215:221]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,271,271) and tab["TERRITORYTYPE0"]==130
    prior,=[r for r in read(H/"duty-return/verified.json")["bindings"]if r["quest"]==A]
    assert prior["area"]["pc"]==215 and prior["area"]["needsSeqZero"] and prior["area"]["listener"]["slot"]==24
    assert [prior[k]for k in ("sequence","cfc","content","instanceZone")]==[3,777,77,938]
    start=code["OnScene00011"]
    assert "FLAMEPILOT" in start[12][3] and start[24][3]=="ScreenImage" and tab[start[25][3]]==974
    assert start[30][3]=="LogMessageContentOpen" and tab[start[31][3]]==77
    entry,=[r for r in read(H/"duty-dawn-bindings/verified.json")["chains"]if r["quest"]==A]
    assert [entry[k]for k in ("level","eobj","handler","arraySlot","guide","slot")]==[8680737,2011521,854316,0,1900784,16]
    assert u.native("EObj",{2011521})[2011521]["Column9"]==854316
    handler=u.native("ArrayEventHandler",{854316})[854316]
    assert [handler[f"Column{i}"]for i in (0,1)]==[1900784,721668]
    assert u.native("CustomTalk",{721668})[721668]["Column2"]=="CmnDefSdsEntrance_00772"
    assert u.native("InstanceContentGuide",{1900784})[1900784]["Column0"]==77
    cfc=c.terms.rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],{777})[777]
    assert cfc==dict(Content=77,ContentLinkType=1,TerritoryType=938)
    ic=c.terms.rows("InstanceContent",roles.FIELDS,{77})[77]
    assert [ic[k]for k in roles.FIELDS]==[28,0,25100,25129,0,777]
    sub=roles.subrows("ContentTodo",{28})[28]
    assert [r["values"][1]for r in sub]==list(range(25100,25106))
    assert all(r["values"][0]==6 and r["values"][3]==r["sub"]for r in sub)
    texts=u.native("InstanceContentTextData",set(range(25100,25106)))
    name=u.native("BNpcName",{10077})[10077]["Column0"]
    assert texts[25105]["Column0"]=="打倒"+name
    old,=[r for r in read(H/"duty-identity/verified.json")["rows"]if r["cfc"]==777]
    pair,=[v for v in old["pairs"]if v["tcName"]==name]
    assert (old["territory"],pair["nameId"],pair["baseId"])==(938,10077,12650)
    assert u.native("BNpcBase",{12650})[12650]["Column5"]==pair["model"]
    hint,=[r["remaining_consumers"][0]["known_step_fields"]for r in ref["steps"]if r["sequence"]==3]
    assert hint["DutyOptions"]["ContentFinderConditionId"]==777 and hint["TerritoryId"]==130
    menu=[]
    for n in range(18,24):
        v=code[f"OnScene{n:05}"]
        assert v[3][3]=="Menu" and v[9:11]==[("EQ",0,3,1),("JMP",0,30,0)]
        assert v[30:32]==[("EQ",0,3,2),("JMP",0,38,0)] and v[35][3]=="OpenDawnUI"
        assert v[38:40]==[("LOADBOOL",4,1,0),("RETURN",4,2,0)]
        menu.append(dict(scene=n,textKey=v[26][3],openPC=35))
    return dict(entry=entry,area=prior["area"],display=[11,974,77],menu=menu,handlerTalk=721668,
                todo=28,objectiveTexts=[r["values"][1]for r in sub],name=name,candidate=pair,
                dispatch="OPEN",placement="OPEN",physicalRequired="OPEN")


def choices(t,code,d):
    choices=[]
    items=u.native("Item",{26728,26729,26730})
    reward=d["rewards"]
    assert reward["expFactor"]==t["ExpFactor"]==20 and reward["gil"]==t["GilReward"]==0
    assert not reward["items"] and len(reward["optionalItems"])==3
    for n,i in enumerate((26728,26729,26730)):
        assert [t[f"{k}[{n}]"]for k in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]==[i,1,False]
        item=dict(itemId=i,name=items[i]["Column0"],count=1,hq=False)
        assert reward["optionalItems"][n]==item
        choices.append(item)
    assert not t["OptionalItemReward[3]"]
    assert [(k,n)for k,v in code.items()for n,x in enumerate(v)if x[0]=="SELF"and x[3]=="QuestReward"]==[("OnScene00026",21)]
    v=code["OnScene00026"]
    assert "ALPHINAUD" in v[12][3] and v[21:29]==[
        ("SELF",3,0,"QuestReward"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,3),
        ("TEST",3,0,0),("JMP",0,39,0),("SELF",5,0,"QuestCompleted"),("CALL",5,2,1)]
    assert v[39:42]==[("MOVE",5,3,0),("MOVE",6,4,0),("RETURN",5,3,0)]
    return dict(scene=26,rewardPC=21,completePC=27,skipPC=39,choices=choices,wireIndex="OPEN")


def movies(tab,code):
    out=[]
    for pc,k in [(9,2482),(15,2483)]:
        a=code["OnScene00025"]
        assert a[pc][3]=="PlayCutScene" and tab[a[pc+1][3]]==k
        cut=read(u.ROOT/f"data/story/cutscenes/{k}.json")
        assert cut["playedByQuests"]==[A] and cut["cutb"]=="cut/"+u.native("Cutscene",{k})[k]["Column0"]+".cutb"
        path=(ARCH/cut["raw"]).resolve()
        assert (ARCH/"raw/cutb").resolve() in path.parents
        raw=path.read_bytes()
        bg,=cut["level"]
        assert len(raw)==cut["bytes"] and bg.encode() in raw
        if k==2482:assert bg==c.terms.rows("TerritoryType",["Bg"],{938})[938]["Bg"]
        else:assert bg!=c.terms.rows("TerritoryType",["Bg"],{130})[130]["Bg"]
        out.append(dict(scene=25,pc=pc,cut=k,background=bg,sha256=sha256(raw).hexdigest()))
    return out


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(list(result["quests"]),[len(v["bound"])for v in result["bindings"]],
          result["duty"]["todo"],[v["itemId"]for v in result["reward"]["choices"]],result["dispatch"])
