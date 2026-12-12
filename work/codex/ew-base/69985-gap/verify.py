"""Locate the second EObj through the actual TC LVB and LGB offset tables. No scripts are run."""
from pathlib import Path
from hashlib import sha256
import gzip
import importlib.util
import json
import math
import struct
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
H = WORK/"expansion-handoff"
sys.dont_write_bytecode = True

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

rc=module("contacts",H/"duty-receivers/verify.py")
local=module("placements",WORK/"hw-base/multi-talk-placements/collect.py")
c=rc.c
u=c.src
read=c.read
tc=c.terms.rows
Q=69985
# Instance IDs are LGB keys, not necessarily Level row IDs.
PLACES={
    956:("d1ea8f37_0_00001eb64c80",257097,{
        8957150:(45,2012229,263336,66068),9062515:(45,2012742,263336,67724),
        8957153:(8,1040503,263336,None)}),
    962:("217811d3_0_000030a44480",257034,{
        8929174:(8,1038588,262571,1716),8929024:(8,1040276,262713,61104)}),
    1030:("6eefd02a_0_00002ba06a80",260848,{8994535:(45,2012230,263804,112)})}


def layouts(levels):
    places={}
    files={}
    num=local.u32
    for zone,r in tc("TerritoryType",["Bg"],set(PLACES)).items():
        file,layerSet,keys=PLACES[zone]
        base="bg/"+r["Bg"]
        layout=base.rsplit("/",1)[0]+"/planevent.lgb"
        lvb,_=local.archives.read(base+".lvb")
        assert lvb[:4]==b"LVB1" and lvb[12:16]==b"SCN1"
        header=20+num(lvb,32)
        first=header+num(lvb,header)
        rec,=[pos for j in range(num(lvb,header+4)) if num(lvb,(pos:=first+j*28)+4)==layerSet]
        assert num(lvb,rec+16)==zone
        table=20+num(lvb,40)
        assert layout in [local.cstr(lvb,table+num(lvb,table+4*i)) for i in range(num(lvb,44))]
        buf,_=local.archives.read(layout)
        raw=f"raw/lgb/ex4/020403/{file}.lgb"
        assert buf==(c.branch.ARCHIVE/raw).read_bytes()
        assert buf[:4]==b"LGB1" and buf[12:16]==b"LGP1" and num(buf,8)==1
        decoded=read(c.branch.ARCHIVE/f"scenes/lgb/ex4/020403/{file}.json")
        assert decoded["source"]==layout
        group,=local.parse(buf,True)["groups"]
        assert group["name"]=="PlanEvent"
        layers,=decoded["groups"]
        files[zone]=dict(lvb=base+".lvb",lgb=layout,archive=raw,lvbSha256=sha256(lvb).hexdigest(),
                         lgbSha256=sha256(buf).hexdigest(),layerSet=layerSet,
                         layerSetOffset=rec+4,territoryOffset=rec+16)
        for i,layer in enumerate(group["layers"]):
            for j,obj in enumerate(layer.get("objects",[])):
                inst=obj["id"]
                if inst not in keys:
                    assert obj["type"]!=45 or obj["next4"]!=2012742
                    continue
                assert inst not in places
                kind,eid,lid,want=keys[inst]
                start=layer["at"]
                ref=start+num(buf,start+20)
                assert struct.unpack_from("<4I",buf,ref)==(1,12,1,layerSet)
                assert layer["id"]==lid
                if lid==263336:
                    assert layer["name"]=="QST_AktKmf111_001" and layer["instanceCount"]==24
                at=obj["at"]
                if want is not None:
                    assert at==want
                assert (num(buf,at),num(buf,at+4),num(buf,at+48))==(kind,inst,eid)
                vector=struct.unpack_from("<9f",buf,at+12)
                pos=vector[:3]
                assert all(math.isfinite(v) for v in vector)
                exported=layers["layers"][i]["instances"][j]
                assert exported["id"]==inst and exported["baseId"]==eid and math.dist(exported["pos"],pos)<.00002
                if inst==9062515:
                    assert inst not in levels and j==23
                    assert math.dist(pos,(-238.2583,-221.5127,341.30621))<.00005
                else:
                    row=levels[inst]
                    assert (row["Type"],row["Object"],row["Territory"])==(kind,eid,zone)
                    assert math.dist(pos,[row[x] for x in "XYZ"])<.001
                places[inst]=dict(instance=inst,level=inst if inst in levels else None,zone=zone,kind=kind,
                                  object=eid,layer=lid,layerName=layer["name"],layerSet=layerSet,layerIndex=i,
                                  entryIndex=j,layerOffset=start,includeOffset=ref,objectOffset=at,baseIdOffset=at+48,
                                  position=pos,rotation=vector[3:6],scale=vector[6:9])
    assert set(places)=={k for _,_,obs in PLACES.values() for k in obs}
    return files,places


def endpoint(quest,ref):
    old,=read(H/"contact-receivers/verified.json")["open"]
    assert old["quest"]==Q and old["npc"]==quest["TargetEnd"]==1038588
    actor="ACTOR37"
    tab=u.params(quest,"QuestParams",50,"ScriptArg")
    assert tab[actor]==1038588
    assert not any(quest[f"QuestListenerParams[{j}].Listener"] in (2012229,2012742,2012230) for j in range(64))
    assert quest["TodoParams[6].ToDoCompleteSeq"]==255 and quest["TodoParams[6].ToDoLocation[0]"]==8929174
    assert c.listener(quest,ref,255,1038588)==old["listener"] and old["slot"]==52
    assert not quest["QuestListenerParams[52].VisibleBool"] and not quest["QuestListenerParams[52].ConditionBool"]
    assert c.listener(quest,ref,6,1040503)["slot"]==42
    metadata=read(H/"objective-args/sources.json")[str(Q)]
    p=(c.branch.ARCHIVE/metadata["raw"]).resolve()
    assert (c.branch.ARCHIVE/"raw/luac").resolve() in p.parents
    data=p.read_bytes()
    assert sha256(data).hexdigest()==metadata["sha256"]==old["sha256"] and old["sha256"] in ref["callback_source_hashes"]
    reg,detail=rc.script(data)
    assert all(detail[k]==old[k] for k in detail) and detail["scene"]==53
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_FINISH"]==255
    result={}
    for name,last in (("IsAcceptEvent",436),("IsAnnounce",388)):
        fn=reg[name]
        e=rc.endpoint(fn,seqs,tab,actor)
        assert e==old["events"][name] and e["receiverPC"] is None and e["needsZero"]
        assert not {"SEQ_FINISH",actor} & set(fn.consts)
        code=u.instructions(fn)
        assert code[last:]==c.old.FALSE_END
        pc=5
        dispatch={}
        while sel:=c.old.selector(code,pc,6):
            label,after=sel
            assert after>pc
            dispatch[label]=pc
            pc=after
        assert pc==last and list(dispatch)[-1]=="SEQ_6"
        result[name]=dict(dispatch=dispatch,fallbackFalse=last,receiverPC=None)
    # Account for the two unrelated SEQ_FINISH references independently of the receiver check.
    fns={f.path:f for f in u.iter_protos(u.parse(data))}
    labels={}
    for f in fns.values():
        code=u.instructions(f)
        for a,b in zip(code,code[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[1]==0 and b[3]==a[1]:
                labels[f"{f.path}.{a[2]}"]=b[2]
    uses={labels[f.path]:[i for i,x in enumerate(u.instructions(f)) if x[3]=="SEQ_FINISH"]
          for f in fns.values() if "SEQ_FINISH" in f.consts}
    assert set(uses)=={"GetGimmickState","_GetFreeWorkInfo"} and all(uses.values())
    scene=u.instructions(reg["OnScene00053"])
    assert scene[39][3]=="YesNo" and scene[44][3]=="CancelEventScene"
    assert (detail["rewardPC"],detail["completePC"],detail["skipPC"])==(49,55,71)
    return dict(npc=1038588,level=8929174,zone=962,listener=52,visible=False,condition=False,
                events=result,otherSeqFinish=uses,yesNoPC=39,cancelPC=44,**detail,raw=metadata["raw"],
                sha256=old["sha256"],status="OPEN",admit=False)


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    old=read(H/"duty-dawn-bindings/verified.json")["chains"]
    absent,=[r for r in old if not r["located"]]
    assert absent["quest"]==Q and absent["eobj"]==2012742 and absent["level"] is None
    hits=[(lv,v) for lv,v in rc.scan("Level",[5,6,9]) if lv==9062515 or v[1]==2012742]
    assert not hits
    ids={k for _,_,obs in PLACES.values() for k in obs}
    levels=u.native("Level",ids,{"Type","Object","Territory","X","Y","Z"})
    assert set(levels)==ids-{9062515}
    files,places=layouts(levels)
    dawn=u.native("DawnContent",{16,17})
    assert [[dawn[k][f"Column{i}"] for i in (0,8,9,10,11)] for k in (16,17)]==[
        [786,Q,2,2012229,2012742],[790,Q,4,2012230,0]]
    obj=u.native("EObj",{2012229,2012742,2012230})
    assert obj[2012229]==obj[2012742] and obj[2012742]["Column9"]==854520
    assert u.native("ArrayEventHandler",{854520})[854520]["Column0"]==1900790
    assert u.native("InstanceContentGuide",{1900790})[1900790]["Column0"]==81
    assert tc("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],{786})[786]==dict(
        Content=81,ContentLinkType=1,TerritoryType=978)
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as stream:
        line,ref=next((n,r) for n,s in enumerate(stream,1) if (r:=json.loads(s))["quest_id"]==Q)
    assert line==4450 and ref["official_server_progression_verified"] is False
    duty,=[v["known_step_fields"] for s in ref["steps"] if s["sequence"]==2 and s["interaction"]=="Duty"
           for v in s["remaining_consumers"] if "DutyOptions" in (v.get("known_step_fields") or {})]
    assert duty["TerritoryId"]==956 and duty["DutyOptions"]["ContentFinderConditionId"]==786
    q=u.native("Quest",{Q})[Q]
    assert c.listener(q,ref,2,5010000)["slot"]==17 and c.listener(q,ref,4,5010000)["slot"]==31
    end=endpoint(q,ref)
    gap=dict(quest=Q,stage=2,cfc=786,content=81,instanceZone=978,slot=17,handler=854520,arraySlot=0,
             guide=1900790,eobj=2012742,instance=9062515,zone=956,level=None,layer=263336,layerSet=257097,
             position=places[9062515]["position"],source="LGB",runtime="OPEN",admit=False)
    distance=math.dist(gap["position"],places[8957150]["position"])
    assert 6<distance<7
    report=dict(entrance=gap,physicalDistance=distance,files=files,placements=places,receiver=end,
                r10Line=line,levelHits=hits,live=False,registered=False)
    (HERE/"verified.json").write_bytes((json.dumps(report,indent=2,ensure_ascii=False)+"\n").encode("utf8"))
    print(gap,round(distance,4),end["otherSeqFinish"],end["status"])


if __name__=="__main__":
    main()
