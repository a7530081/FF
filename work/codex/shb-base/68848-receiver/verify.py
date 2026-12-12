"""Reconcile two adjacent same-name actors against LGB, native Quest, ENpcBase and registered scene instructions."""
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
    expected={
        8051701:(1031669,242995),7921806:(1029166,242995),7921804:(1029162,242995),
        7921798:(1029157,242995),7921803:(1029161,242995),7921735:(1029020,242989),
        8004082:(1030873,242989),7936884:(2010056,244089)}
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


def callbacks(quest,tab,old,ref):
    info=read(HAND/"objective-args/sources.json")[str(Q)]
    file=(c.branch.ARCHIVE/info["raw"]).resolve()
    assert (c.branch.ARCHIVE/"raw/luac").resolve() in file.parents
    data=file.read_bytes()
    assert sha256(data).hexdigest()==old["sha256"]==info["sha256"] and old["sha256"] in ref["callback_source_hashes"]
    reg,detail=rc.script(data)
    assert all(detail[k]==old[k] for k in detail) and detail["scene"]==20
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    events={}
    for name,pc in [("IsAcceptEvent",179),("IsAnnounce",161)]:
        fn=reg[name]
        e=rc.endpoint(fn,seqs,tab,"ACTOR12")
        assert e==old["events"][name] and e["stagePC"]==pc and e["needsZero"]
        ops=u.instructions(fn)
        tail=pc+14
        assert c.old.selector(ops,pc+9,3)==("ACTOR13",tail)
        answer=name=="IsAcceptEvent"
        assert ops[pc+12:tail]==[("LOADBOOL",7,int(answer),0),("RETURN",7,2,0)]
        assert ops[tail:]==c.old.FALSE_END
        events[name]={**e,"otherPC":pc+9,"otherAnswer":answer}
    # Follow the specific bind result through Direction and LookAt. The reward target stays parameter 2.
    fn=reg["OnScene00020"]
    ops=u.instructions(fn)
    bind,=[j for j,x in enumerate(ops) if x[0]=="SELF" and x[3]=="BindCharacter"]
    assert ops[bind:bind+3]==[("SELF",3,0,"BindCharacter"),("GETTABLE",5,0,"BIND_ACTOR0"),("CALL",3,3,2)]
    for i,method in enumerate(("Direction","LookAt")):
        j=bind+3+3*i
        assert ops[j:j+3]==[("SELF",4,2,method),("MOVE",6,3,0),("CALL",4,3,1)]
    assert tab["BIND_ACTOR0"]==7921806
    assert not {"YesNo","CancelEventScene"} & set(fn.consts)
    doc=read(u.ROOT/"data/story/scenes/68848.json")
    scene,=[s["steps"] for s in doc["scenes"] if s["scene"]==20]
    assert scene[3]["method"]=="BindCharacter" and scene[3]["id"]==3 and scene[3]["args"]==[dict(define="BIND_ACTOR0")]
    assert [(s["actor"],s["method"],s["args"]) for s in scene[4:6]]==[
        ("target",m,[dict(result=3)]) for m in ("Direction","LookAt")]
    names={r[1]:r[0] for r in read(c.branch.ARCHIVE/"tables/quest/033/LucKmb111_03312.json")["rows"]}
    actors={}
    for actor,who,expected in (("target","URIANGER",1),("$3","ALISAIE",4)):
        lines=[s["textKey"] for s in scene if s["method"]=="Talk" and s["actor"]==actor]
        assert len(lines)==expected and all("_"+who+"_" in k and k in fn.consts for k in lines)
        actors[actor]=[names[k] for k in lines]
    reward,=[s for s in scene if s["method"]=="QuestReward"]
    assert reward["args"]==[dict(param=2),dict(param=1)]
    assert (detail["rewardPC"],detail["completePC"],detail["skipPC"])==(1133,1139,1183)
    return dict(raw=info["raw"],sha256=info["sha256"],events=events,bindPC=bind,boundRegister=3,
                textRows=actors,targetParameter=2,**detail)


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    old,=[r for r in read(HAND/"duty-receivers/verified.json")["open"] if r["quest"]==Q]
    assert old["level"] is None and old["marker"]==8004087 and old["candidate"]==8051701
    assert old["boundOtherActor"]==7921806 and old["npc"]==1031669
    source,=[r for r in read(HAND/"duty-stage-links/verified.json")["plan"] if r["quest"]==Q]
    assert source["sha256"]==old["definitionHash"]
    defs={}
    for patch in (WORK/"shb-base").glob("*definitions*/*definitions.patch"):
        for r in rc.links.added_json(patch)["quests"]:
            if r["questId"] in (Q,Q+1):
                defs[r["questId"]]=r
    assert rc.links.digest(defs[Q])==old["definitionHash"]
    target=defs[Q]["receiver"]
    assert target["levelRow"] is None and target["territoryId"] is None and target["enpcBaseId"]==1031669
    assert defs[Q]["steps"][-1]["areaRows"][0]["rows"]==[8004087]
    native=u.native("Quest",{Q,Q+1})
    quest,nextQ=native[Q],native[Q+1]
    tab=u.params(quest,"QuestParams",50,"ScriptArg")
    assert quest["TargetEnd"]==tab["ACTOR12"]==1031669 and tab["ACTOR13"]==1029166
    assert nextQ["PreviousQuest[0]"]==Q and nextQ["IssuerStart"]==1029162 and nextQ["IssuerLocation"]==7921804
    assert defs[Q+1]["requirements"]["previous"]==[Q] and defs[Q+1]["issuer"]["enpcBaseId"]==1029162
    ix,=[j for j in range(24) if quest[f"TodoParams[{j}].ToDoCompleteSeq"]==255]
    assert [v for j in range(8) if (v:=quest[f"TodoParams[{ix}].ToDoLocation[{j}]"])]==[8004087]
    names={k:v[0] for k,v in rc.scan("ENpcResident",[0])}
    resident=names[1031669]
    same={k:v for k,v in names.items() if v==resident}
    at={}
    unique=[]
    for k,(kind,obj,area) in rc.scan("Level",[5,6,9]):
        if kind!=8:continue
        if obj==1031669:unique.append(k)
        if area==816 and obj in same:at[k]=obj
    assert unique==[8051701] and at[7921804]==1029162 and at[7921798]==1029157 and at[7921735]==1029020
    data=tc("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],set(at.values())|{1029166})
    handlers={k:[i for i in row.values() if i] for k,row in data.items()}
    assert handlers[1031669]==handlers[1029166]==[Q] and handlers[1029162]==[Q+1]
    markers=set(at)|{8004087,7921806,7921803,8004082,7936884}
    levels=u.native("Level",markers,{"Type","Object","Territory","X","Y","Z","Radius"})
    marker=levels[8004087]
    assert (marker["Type"],marker["Object"],marker["Territory"],marker["Radius"])==(51,0,816,103)
    distances={k:math.dist(xyz(marker),xyz(levels[k])) for k in markers}
    inside=sorted(k for k in at if distances[k]<=marker["Radius"])
    assert inside==[7921804,8051701] and distances[7921804]<distances[8051701]
    apart=math.dist(xyz(levels[7921804]),xyz(levels[8051701]))
    assert 0<apart<1
    layout=placements(levels)
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as f:
        line,ref=next((i,r) for i,s in enumerate(f,1) if (r:=json.loads(s))["quest_id"]==Q)
    assert line==3313 and ref["official_server_progression_verified"] is False
    final=[s for s in ref["steps"] if s["sequence"]==255]
    assert [r["interaction"] for r in final]==["AttuneAetherCurrent","CompleteQuest"]
    assert any(x.get("actor_id")==1031669 for x in final[1]["remaining_consumers"])
    wind=final[0]["remaining_consumers"][0]["known_step_fields"]
    assert (wind["DataId"],wind["TerritoryId"],wind["AetherCurrentId"])==(2010056,816,2818270)
    assert math.dist(xyz(wind["Position"]),xyz(levels[7936884]))<.001
    assert u.native("EObj",{2010056})[2010056]["Column9"]==2818270
    currents=tc("AetherCurrent",["Quest"])
    assert currents[2818270]["Quest"]==0 and not any(r["Quest"]==Q for r in currents.values())
    assert Q in read(HAND/"duty-aether/verified.json")["noLink"]
    assert old["extra"]==quest["OtherReward"]==0 and old["gil"]==quest["GilReward"]==4493
    assert not any(defs[Q]["rewards"][key] for key in ("items","optionalItems"))
    actors={}
    for stage,npc,slot in [(0,1029020,0),(1,1029157,6),(2,1029157,12),(255,1031669,18),(255,1029166,19)]:
        entry=c.listener(quest,ref,stage,npc)
        assert entry["slot"]==slot and entry["condition"] and quest[f"QuestListenerParams[{slot}].VisibleBool"]
        actors[slot]=dict(stage=stage,npc=npc,**entry)
    assert [i for i in range(64) if quest[f"QuestListenerParams[{i}].ActorSpawnSeq"]==255
            and quest[f"QuestListenerParams[{i}].Listener"]]==[18,19]
    assert not any(quest[f"QuestListenerParams[{i}].Listener"] in (1029162,2010056) for i in range(64))
    scene=callbacks(quest,tab,old,ref)
    candidate=dict(quest=Q,cfc=649,sourceSeq=2,stage=255,npc=1031669,area=816,level=8051701,slot=18,scene=20,
                   needsZero=True,marker=8004087,definitionLevel=None,layer=242995,layerSet=154387,
                   boundNpc=1029166,boundLevel=7921806,boundSlot=19,definitionHash=old["definitionHash"])
    others=[dict(npc=obj,level=level,handlers=handlers[obj],distance=distances[level]) for level,obj in sorted(at.items())]
    report=dict(candidate=candidate,actors=actors,layout=layout,scene=scene,marker=marker,sameName=others,
                nextQuest=dict(quest=Q+1,npc=1029162,level=7921804,distanceFromTarget=apart),r10Line=line,
                fieldCurrent=dict(id=2818270,object=2010056,level=7936884,quest=0),
                open=["SEQ_0","active-instance","dispatch","scene-success","settlement"],live=False,registered=False)
    (HERE/"verified.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    print(Q,inside,round(apart,5),len(others),scene["bindPC"],scene["textRows"],report["open"])


if __name__=="__main__":
    main()
