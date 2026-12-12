"""Verify two offers, the approaching door and a distinct duty entry. Never execute client bytecode."""
from hashlib import sha256
from pathlib import Path
import gzip
import importlib.util
import json
import math
import struct
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
Q=68848
sys.dont_write_bytecode=True


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


rc=module("receiver",HAND/"duty-receivers/verify.py")
local=module("local",WORK/"hw-base/multi-talk-placements/collect.py")
post=module("post",HAND/"duty-post-talk/collect_post.py")
c=rc.c
u=c.src
read=c.read
tc=c.terms.rows
xyz=lambda v:[v[k] for k in "XYZ"]


def placements(levels):
    base="bg/"+tc("TerritoryType",["Bg"],{816})[816]["Bg"]
    lvb,_=local.archives.read(base+".lvb")
    num=local.u32
    assert lvb[:4]==b"LVB1" and lvb[12:16]==b"SCN1"
    header=20+num(lvb,32)
    first=header+num(lvb,header)
    sets={num(lvb,first+28*i+4):num(lvb,first+28*i+16) for i in range(num(lvb,header+4))}
    assert sets[154387]==816
    layout=base.rsplit("/",1)[0]+"/planevent.lgb"
    table=20+num(lvb,40)
    assert layout in [local.cstr(lvb,table+num(lvb,table+4*i)) for i in range(num(lvb,44))]
    buf,_=local.archives.read(layout)
    original="raw/lgb/ex3/020301/0b3319ed_2_00000978da80.lgb"
    assert buf==(c.branch.ARCHIVE/original).read_bytes()
    expected={8052484:(1030535,242989),7921804:(1029162,242995),7929755:(2009828,242995),
              7929754:(2009829,242995),8004112:(1029163,243022),8004113:(1029164,243022),
              7960782:(1030838,246130),8051701:(1031669,242995),7921806:(1029166,242995)}
    found={}
    group,=local.parse(buf,True)["groups"]
    for i,layer in enumerate(group["layers"]):
        for j,v in enumerate(layer.get("objects",[])):
            k=v["id"]
            if k not in expected:
                assert v["type"]!=8 or v["next4"]!=1031669
                continue
            assert k not in found
            pos=v["at"]
            ref=layer["at"]+num(buf,layer["at"]+20)
            assert struct.unpack_from("<4I",buf,ref)==(1,12,1,154387)
            obj,lid=expected[k]
            assert (num(buf,pos),num(buf,pos+4),num(buf,pos+48))==(levels[k]["Type"],k,obj)
            assert levels[k]["Object"]==obj and levels[k]["Territory"]==816
            assert layer["id"]==lid
            if lid==242995:
                assert layer["name"]=="QST_LucKmb111" and i==74
            vector=struct.unpack_from("<3f",buf,pos+12)
            assert math.dist(vector,xyz(levels[k]))<.001
            found[k]=dict(object=obj,kind=levels[k]["Type"],position=vector,offset=pos,layer=lid,
                          layerName=layer["name"],layerIndex=i,entryIndex=j)
    assert found.keys()==expected.keys()
    assert found[8051701]["offset"]==42300 and found[7921806]["offset"]==41756
    return dict(area=816,layerSet=154387,source=layout,archive=original,lvbSha256=sha256(lvb).hexdigest(),
                lgbSha256=sha256(buf).hexdigest(),placements=found)


def calls(ops,name):
    return [i for i,x in enumerate(ops) if x[0]=="SELF" and x[3]==name]


def callbacks(k,info,ref,tab,seqs):
    raw=(c.branch.ARCHIVE/info["raw"]).resolve()
    assert (c.branch.ARCHIVE/"raw/luac").resolve() in raw.parents
    data=raw.read_bytes()
    digest=sha256(data).hexdigest()
    assert digest==info["sha256"] and digest in ref["callback_source_hashes"]
    fs={f.path:f for f in u.iter_protos(u.parse(data))}
    reg={}
    for fn in fs.values():
        ops=u.instructions(fn)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[1]==0 and b[3]==a[1]:
                if b[2] in ("IsAcceptEvent","IsAnnounce") or str(b[2]).startswith("OnScene"):
                    assert b[2] not in reg
                    reg[b[2]]=fs[f"{fn.path}.{a[2]}"]
    gates={}
    assert "SEQ_0" not in tab
    for key in ("IsAcceptEvent","IsAnnounce"):
        fn=reg[key]
        start=post.branch(fn,0,"ACTOR0",seqs,tab)
        assert (start["pc"],start["actorPC"],start["prior"])==(5,8,{})
        gates[key]=dict(issuer=start)
        if k==Q:
            door=post.branch(fn,1,"EOBJECT0",seqs,tab)
            assert (door["pc"],door["actorPC"],door["prior"])==(59,62,{"SEQ_0":5})
            gates[key]["door"]=door
    scenes={int(n[7:]):u.instructions(f) for n,f in reg.items() if n.startswith("OnScene")}
    pc=0 if k==Q else 3
    assert [(n,i) for n,ops in scenes.items() for i in calls(ops,"QuestOffer")]==[(0,pc)]
    assert scenes[0][pc:pc+11]==[
        ("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),("CALL",3,4,2),
        ("TEST",3,0,0),("JMP",0,pc+9,0),("LOADK",3,1,0),("RETURN",3,2,0),
        ("JMP",0,pc+11,0),("LOADK",3,0,0),("RETURN",3,2,0)]
    (scene,accepted),=[(n,i) for n,ops in scenes.items() for i in calls(ops,"QuestAccepted")]
    assert scene==1
    slot=scenes[1][accepted][1]
    assert scenes[1][accepted:accepted+2]==[("SELF",slot,0,"QuestAccepted"),("CALL",slot,2,1)]
    binds=calls(scenes[1],"BindCharacter")
    evidence=dict(raw=info["raw"],sha256=digest,gates=gates,offerPC=pc,acceptedPC=accepted,bindPCs=binds)
    if k==Q:
        assert not binds and not calls(scenes[8],"BindCharacter")
        assert scenes[7]==[("RETURN",0,1,0)]
        for n in (1,8):
            chars=[scenes[n][p+1][3] for p in calls(scenes[n],"CreateCharacter")]
            assert chars==["LCUT_ACTOR"+str(j) for j in (0,1,2,3,4,1)]
        prior,=[x for x in read(HAND/"duty-open-messages/verified.json")["rows"] if x["quest"]==Q]
        msg=prior["message"]
        assert prior["sha256"]==digest and msg["scene"]==8 and msg["displayCfc"]==649
        for name,symbol,addr,value in [("ScreenImage","SCREENIMAGE0",897,743),
                                       ("LogMessageContentOpen","INSTANCEDUNGEON0",905,65)]:
            assert tab[symbol]==value and addr in calls(scenes[8],name)
            assert scenes[8][addr+1][0]=="GETTABLE" and scenes[8][addr+1][3]==symbol
        evidence.update(emptyScene=7,openHintScene=8,content=65,image=743,temporaryCharacters=chars)
    else:
        assert binds==[0,3] and accepted>3
        for j,p in enumerate(binds):
            symbol="BIND_ACTOR"+str(j)
            assert scenes[1][p:p+3]==[("SELF",3+j,0,"BindCharacter"),("GETTABLE",5+j,0,symbol),("CALL",3+j,3,2)]
            assert tab[symbol]==8004112+j
    return evidence


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_OFFER"]==0 and seqs["SEQ_1"]==1
    wanted={Q:(1030535,8052484),Q+1:(1029162,7921804)}
    side=list(range(68940,68944))
    quests=u.native("Quest",set(wanted)|{Q-1}|set(side))
    assert quests[Q-1]["TargetEnd"]==1030535
    keys={8052484,7921804,7929755,7929754,8004112,8004113,7960782,8051701,7921806,
          7935378,8037087,8004087}
    levels=u.native("Level",keys,{"Type","Object","Territory","X","Y","Z","Radius"})
    layout=placements(levels)
    loc=layout["placements"]
    data=tc("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],{1030838,1030535,1029162,1029163,1029164})
    handlers={k:sorted(i for i in row.values() if i) for k,row in data.items()}
    assert handlers[1030535]==[Q-1,Q] and handlers[1030838]==side
    assert all(handlers[k]==[Q+1] for k in (1029162,1029163,1029164))
    for k,prev in zip(side,[Q-1]+side[:-1]):
        s=quests[k]
        assert [s[key] for key in ("IssuerStart","IssuerLocation","PreviousQuest[0]","PreviousQuest[1]",
            "PreviousQuest[2]","ClassJobLevel[0]","ClassJobCategory0")]==[1030838,7960782,prev,0,0,70,34]
    defs={}
    for patch in (WORK/"shb-base").glob("*definitions*/*definitions.patch"):
        for r in rc.links.added_json(patch)["quests"]:
            if r["questId"] in wanted:
                defs[r["questId"]]=r
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as f:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(f,1) if (r:=json.loads(s))["quest_id"] in wanted}
    index=read(HAND/"objective-args/sources.json")
    issuers=[]
    for k,(npc,level) in wanted.items():
        line,ref=refs[k]
        assert line==k-65535 and ref["official_server_progression_verified"] is False
        offer,=[s for s in ref["steps"] if s["sequence"]==0 and s["interaction"]=="AcceptQuest"]
        assert offer["remaining_consumers"][0]["actor_id"]==npc
        q=quests[k]
        tab=u.params(q,"QuestParams",50,"ScriptArg")
        assert [q[key] for key in ("IssuerStart","IssuerLocation","PreviousQuestJoin","PreviousQuest[0]",
            "PreviousQuest[1]","PreviousQuest[2]","ClassJobLevel[0]","ClassJobLevel[1]","ClassJobCategory0",
            "QuestLock[0]","QuestLock[1]")]==[npc,level,1,k-1,0,0,73,0,142,0,0]
        assert tab["ACTOR0"]==npc and defs[k]["issuer"]["enpcBaseId"]==npc
        assert defs[k]["requirements"]["previous"]==[k-1] and defs[k]["requirements"]["previousJoin"]=="all"
        listeners=[q[f"QuestListenerParams[{j}].Listener"] for j in range(64)]
        assert npc not in listeners and 1030838 not in listeners
        actors=[1029020,1029021,1029022,1030872,1030873] if k==Q else [1029163,1029164]
        assert [j for j,x in enumerate(listeners) if x and q[f"QuestListenerParams[{j}].ActorSpawnSeq"]==0]==list(range(len(actors)))
        associated=[]
        for j,obj in enumerate(actors):
            entry=c.listener(q,ref,0,obj)
            assert entry["slot"]==j and entry["condition"] and not entry["accept"]
            placement=None if k==Q else 8004112+j
            associated.append(dict(npc=obj,**entry,boundLevel=placement))
        proof=callbacks(k,index[str(k)],ref,tab,seqs)
        issuers.append(dict(quest=k,prev=k-1,minimumLevel=73,category=142,npc=npc,level=level,area=816,
            layer=loc[level]["layer"],slot=None,offerScene=0,acceptedScene=1,otherListeners=associated,
            callbacks=proof,definitionHash=rc.links.digest(defs[k]),r10Line=line))
    q=quests[Q]
    ref=refs[Q][1]
    tab=u.params(q,"QuestParams",50,"ScriptArg")
    assert tab["EOBJECT0"]==2009828
    marker=[(q[f"TodoParams[{j}].ToDoCompleteSeq"],q[f"TodoParams[{j}].ToDoLocation[0]"]) for j in range(4)]
    assert marker==[(1,7929755),(2,7935378),(3,8037087),(255,8004087)]
    assert [(levels[x]["Type"],levels[x]["Territory"]) for j,x in marker[1:]]==[(51,821),(51,816),(51,816)]
    steps=[s for s in ref["steps"] if s["sequence"]==1]
    assert [(s["interaction"],s["remaining_consumers"][0]["actor_id"]) for s in steps]==[
        ("AcceptQuest",1030838),("Interact",2009828)]
    duty,=[s for s in ref["steps"] if s["sequence"]==2 and s["interaction"]=="Duty"]
    fields=duty["remaining_consumers"][0]["known_step_fields"]
    assert fields["DutyOptions"]["ContentFinderConditionId"]==649 and fields["TerritoryId"]==816
    door=c.listener(q,ref,1,2009828)
    assert door["slot"]==5 and door["condition"] and not door["accept"] and q["QuestListenerParams[5].VisibleBool"]
    assert c.listener(q,ref,2,5010000)["slot"]==11 and c.listener(q,ref,3,5020000)["slot"]==17
    eobj=u.native("EObj",{2009828,2009829})
    assert eobj[2009828]["Column9"]==Q and eobj[2009829]["Column9"]==853993
    distance=math.dist(xyz(levels[7929755]),xyz(levels[7929754]))
    assert 2.29<distance<2.30
    chain,=[r for r in read(HAND/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==Q]
    assert [chain[x] for x in ("stage","slot","eobj","level","handler","guide","zone","instanceZone","cfc","content")]==[
        2,11,2009829,7929754,853993,1900746,816,821,649,65]
    report=dict(issuers=issuers,layout=layout,handlers=handlers,markers=marker,doorDistance=distance,
        firstDoor=dict(quest=Q,stage=1,eobj=2009828,level=7929755,area=816,handler=Q,sceneCandidate=8,**door),
        duty=chain,sideHints=dict(issuer=1030838,level=7960782,quests=side,firstPrevious=Q-1),
        gate=dict(issuer="match known SEQ_0",door="exclude known SEQ_0, match SEQ_1",UI8AL=0,bit1=False),
        open=["SEQ_0","active-placement","eligibility","scene-dispatch","scene-success","progression"],
        live=False,registered=False)
    (HERE/"verified.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    print(Q,[r["callbacks"]["acceptedPC"] for r in issuers],round(distance,5),chain["cfc"],side,report["open"])


if __name__=="__main__":
    main()
