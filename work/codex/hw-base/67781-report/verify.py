"""67781 return and report and the 67782 offer. Static data, no service or game execution."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/"expansion-handoff"
Q=67781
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


A,B=67781,67782
spec=importlib.util.spec_from_file_location("receivers",H/"duty-receivers/verify.py")
rc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


from math import dist


def extract():
    prior=read(HERE.parent/"67780-intro/verified.json")
    duty,=[r for r in read(H/"duty-return/verified.json")["bindings"] if r["quest"]==A]
    assert (duty["sequence"],duty["cfc"],duty["instanceZone"],duty["content"])==(2,169,559,20039)
    assert prior["nextArea"]["zone"]==569 and duty["area"]["territory"]==418
    defs={q["questId"]:q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
          for q in links.added_json(fp)["quests"] if q["questId"] in (A,B)}
    tc=u.native("Quest",{A,B})
    meta=read(H/"objective-args/sources.json")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as stream:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(stream,1) if (r:=json.loads(s))["quest_id"] in tc}
    points=[(6351709,0,559,51),(6351877,0,418,51),(6351891,0,418,40),(6358259,1016821,418,8),
            (6197371,1016589,418,8),(6276586,1017024,418,8),(6273615,1016818,418,8),
            (6274446,0,433,51),(6211189,0,418,51),(5853388,1012380,418,8),
            (5583546,1011217,419,8),(5822002,2005334,433,45)]
    levels=u.native("Level",{p[0] for p in points},{"Type","Object","Territory","X","Y","Z","Radius"})
    for lid,npc,zone,kind in points:
        r=levels[lid]
        assert (r["Object"],r["Territory"],r["Type"])==(npc,zone,kind)
    names={r[0]:r[1] for r in read(ARCH/"tables/ENpcResident.json")["rows"]}
    assert names[1016589]==names[1016818]=="阿爾菲諾" and names[1017024]=="露琪亞"
    npc=u.native("ENpcBase",{1016589})[1016589]
    assert [npc["Column3"],npc["Column4"]]==[A,B]
    quests,tabs,ops,scripts,texts={},{},{},{},{}
    callbacks=("IsAcceptEvent","IsAnnounce")
    for q,ident,target,actor,slot,gil,scene in [(A,"HeaVnd104_02245",1016589,"ACTOR24",48,5000,50),
                                               (B,"HeaVnd105_02246",1012380,"ACTOR3",4,583,6)]:
        d,t=defs[q],tc[q]
        assert d["nativeId"]==ident and not d["enabled"] and t["Expansion"]==1
        assert t["ClassJobCategory0"]==d["requirements"]["categoryId"]==142
        assert t["ClassJobLevel[0]"]==d["level"]==60 and t["PreviousQuestJoin"]==1
        assert [t[f"PreviousQuest[{i}]"] for i in range(3)]==[q-1,0,0] and d["requirements"]["previous"]==[q-1]
        assert t["TargetEnd"]==target and d["rewards"]["gil"]==t["GilReward"]==gil
        assert t["OtherReward"]==0 and not d["rewards"]["items"] and not d["rewards"]["optionalItems"]
        line,ref=refs[q]
        assert not ref["official_server_progression_verified"] and c.listener(t,ref,255,target)["slot"]==slot
        assert any(r["sequence"]==255 and r["interaction"]=="CompleteQuest" and
                   r["remaining_consumers"][0]["actor_id"]==target for r in ref["steps"])
        src=meta[str(q)]
        path=(ARCH/src["raw"]).resolve()
        assert (ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        fs=scripts[q]=registered(raw)
        code=ops[q]={k:u.instructions(f) for k,f in fs.items()}
        tab=tabs[q]=u.params(t,"QuestParams",50,"ScriptArg")
        assert tab[actor]==target and "SEQ_0" not in tab
        _,trace=links.functions(d,src)
        texts[q]={k:v for i,k,v in read(ARCH/trace["textTable"])["rows"]}
        end={k:rc.endpoint(fs[k],seqs,tab,actor) for k in callbacks}
        assert [r["stagePC"] for r in end.values()]==([380,326] if q==A else [50,50])
        assert all(r["needsZero"]==(q==A) for r in end.values())
        _,reward=rc.script(raw)
        assert reward["scene"]==scene
        calls=[(k,i,o[3]) for k,body in code.items() for i,o in enumerate(body) if o[0]=="SELF"
               and (o[3] in {"BindCharacter","CreateCharacter","Menu","YesNo","CancelEventScene"} or "Temp" in str(o[3]))]
        assert calls==([("OnScene00023",21,"YesNo"),("OnScene00045",21,"YesNo")] if q==A
                       else [("OnScene00002",0,"BindCharacter")])
        quests[q]=dict(raw=src["raw"],sha256=src["sha256"],r10Line=line,minimum=60,category=142,
                       previous=q-1,receiver=target,slot=slot,finish=end,reward=reward,gil=gil,calls=calls)
    assert quests[A]["sha256"]==prior["quests"][str(A)]["sha256"]==duty["sha256"]
    assert defs[A]["receiver"]["levelRow"]==6197371 and defs[B]["receiver"]["levelRow"] is None
    cuts=[]
    bg=c.terms.rows("TerritoryType",["Bg"],{569,433})
    for q,n,pc,k,z in [(A,28,17,1179,569),(A,28,23,1180,569),(B,4,5,1181,433)]:
        body=ops[q][f"OnScene{n:05}"]
        assert body[pc]==("SELF",3,0,"PlayCutScene") and tabs[q][body[pc+1][3]]==k
        assert body[pc+2]==("CALL",3,3,1)
        cut=read(u.ROOT/f"data/story/cutscenes/{k}.json")
        assert cut["playedByQuests"]==[q] and cut["cutb"]=="cut/"+u.native("Cutscene",{k})[k]["Column0"]+".cutb"
        path=(ARCH/cut["raw"]).resolve()
        assert (ARCH/"raw/cutb").resolve() in path.parents
        raw=path.read_bytes()
        assert len(raw)==cut["bytes"] and cut["level"]==[bg[z]["Bg"]] and bg[z]["Bg"].encode() in raw
        cuts.append(dict(quest=q,scene=n,pc=pc,cut=k,background=z,sha256=sha256(raw).hexdigest()))
    def markers(q):
        return [tc[q][f"TodoParams[{i}].ToDoLocation[0]"] for i in range(4)]
    assert markers(A)==[6351674,6351709,6351877,6197371] and markers(B)==[6276586,6274446,6211189,0]
    assert [tabs[A][k] for k in ["TERRITORYTYPE0","TERRITORYTYPE1","POPRANGE1"]]==[569,418,6351891]
    a,b=[ops[A][k] for k in callbacks]
    t,ref=tc[A],refs[A][1]
    assert c.listener(t,ref,3,5020000)["slot"]==26 and c.old.selector(a,221,6)==("SEQ_3",380)
    assert c.old.selector(b,191,6)==("SEQ_3",326) and b[194:200]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,200,388)
    assert a[224:247]==[
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,248,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,245,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE1"),
        ("EQ",0,7,8),("JMP",0,442,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,242,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,442,0),
        ("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    assert a[239][3] is False and tabs[A]["ACTOR19"]==1016821
    for stage,slot,j,k in [(2,21,185,161),(3,43,344,296)]:
        assert c.listener(t,ref,stage,1016821)["slot"]==slot
        assert b[k:k+6]==c.callbacks.plain("ACTOR19",False,k+6,388)
        assert a[j:j+12]==[("GETTABLE",7,0,"ACTOR19"),("EQ",0,3,7),("JMP",0,j+12,0),
            ("SELF",7,1,"GetQuestUI8AL"),("MOVE",9,5,0),("CALL",7,3,2),("LT",1,7,260),
            ("JMP",0,j+9,0),("LOADBOOL",7,0,1),("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,442,0)]
        assert scripts[A]["IsAcceptEvent"].consts[260-256]==1
    scene=ops[A]["OnScene00023"]
    assert scene==ops[A]["OnScene00045"] and scene[25:28]==[
        ("GETTABLE",8,0,"DEFAULT_NO"),("CALL",3,6,2),("RETURN",3,2,0)]
    assert "雲廊" in texts[A][scene[22][3]]
    t,ref=tc[B],refs[B][1]
    assert (t["IssuerStart"],t["IssuerLocation"],tabs[B]["ACTOR0"])==(1016589,6197371,1016589)
    assert not any(t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0 and
                   t[f"QuestListenerParams[{i}].Listener"] for i in range(64))
    offer=ops[B]["OnScene00000"]
    assert offer[3:14]==[
        ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
        ("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),("JMP",0,14,0),
        ("LOADK",3,0,0),("RETURN",3,2,0)]
    assert ops[B]["OnScene00001"][53][3]=="QuestAccepted" and "露琪亞" in texts[B][ops[B]["OnScene00001"][24][3]]
    assert c.listener(t,ref,1,1017024)["slot"]==0 and c.listener(t,ref,2,5020000)["slot"]==2
    assert [tabs[B][k] for k in ["ACTOR1","ACTOR2","LOC_ACTOR0","TERRITORYTYPE0"]]==[1017024,1016818,6273615,433]
    assert ops[B]["OnScene00002"][1:3]==[("GETTABLE",6,0,"LOC_ACTOR0"),("CALL",4,3,2)]
    gates={}
    for k in callbacks:
        a=ops[B][k]
        assert "SEQ_0" not in scripts[B][k].consts and c.old.selector(a,5,6)==("SEQ_1",35)
        assert c.old.selector(a,35,6)==("SEQ_2",50) and a[38:44]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,44,94)
        assert a[94:96]==[("LOADBOOL",7,0,0),("RETURN",7,2,0)]
        gates[k]=post.branch(scripts[B][k],1,"ACTOR1",seqs,tabs[B])
        assert gates[k]["pc"]==5 and gates[k]["actorPC"]==8
    for s,actor,dest in [(0,1016589,None),(1,1017024,None),(2,1011217,433),(255,2005334,419)]:
        r,=[r for r in ref["steps"] if r["sequence"]==s and r["remaining_consumers"][0].get("actor_id")==actor]
        if dest:
            assert r["remaining_consumers"][1]["value"]==dest
    assert u.native("EObj",{2005334})[2005334]["Column9"]==131195
    warp=u.native("Warp",{131195})[131195]
    assert warp["Column1"]==419 and "福爾唐伯爵府" in warp["Column11"]
    xyz=lambda lid: [levels[lid][k] for k in ("X","Y","Z")]
    gap=dist(xyz(5853388),xyz(6211189))
    assert gap<7<levels[6211189]["Radius"]
    return dict(quests=quests,points=points,cuts=cuts,returnPlayer=duty["area"],nonPlayerTruePC=245,
                reentry=dict(npc=1016821,stages=[2,3],ui8alBelow=1,announced=False,prompt=scene[22][3],defaultNo=True),
                nextOffer=dict(npc=1016589,level=6197371,zone=418,slot=None,scene=0,offerPC=3,acceptedScene=1,acceptedPC=53),
                nextTalk=dict(npc=1017024,level=6276586,zone=418,slot=0,callbacks=gates,binding=[6273615,1016818]),
                nextExit=dict(eobj=2005334,warp=131195,to=419,receiverCandidate=5853388,markerDistance=round(gap,4)),
                dispatch="OPEN")


if __name__=="__main__":
    result=extract()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(list(result["quests"]),result["returnPlayer"]["territory"],result["nextOffer"]["level"],
          [v["background"] for v in result["cuts"]],result["dispatch"])
