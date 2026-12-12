"""Check the TC quest, native layout, R10 hints and previous proposals. No script execution."""
from hashlib import sha256
from pathlib import Path
import gzip
import json
import math
import struct
import sys

HERE=Path(__file__).resolve().parent
SB=HERE.parent
WORK=SB.parent
ROOT=WORK.parents[1]
OLD=WORK/"expansion-handoff"
R10=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules"
sys.path[1:1]=[str(ROOT/p) for p in ("tools/story","tools/territory","tools/scene_bridge")]
sys.path[1:1]=[str(WORK/p) for p in ("systems/solo-round2","sb-base/tools","arr-base/quest-battle-coverage")]
from routes import scan
from native import rows
from audit import native as tc,params
import _spawn_native as archives
from lgb_probe import parse,u32,cstr
from callbacks import inspect

read=lambda p:json.loads(p.read_bytes())


def patches(path):
    parts=path.read_text(encoding="utf8").split("diff --git ")[1:]
    return [json.loads("\n".join(s[1:] for s in p.splitlines() if s.startswith("+") and not s.startswith("+++"))) for p in parts]


def layouts(levels):
    refs={621:("planevent",{6870716,6998816,6998817,6870785,6870797}),
          727:("planevent",{6954770,6954778,6998999}),1146:("planmap",{6879599}),679:("planmap",{6842661})}
    zones=tc("TerritoryType",set(refs),{"Column1"})
    hashes={}
    out={}
    def load(key):
        b,_=archives.read(key)
        hashes[key]=sha256(b).hexdigest()
        return b
    for zone,(stem,ids) in refs.items():
        path="bg/"+zones[zone]["Column1"]
        lvb=load(path+".lvb")
        assert lvb[:4]==b"LVB1" and lvb[12:16]==b"SCN1"
        head=20+u32(lvb,32)
        first=head+u32(lvb,head)
        sets={u32(lvb,first+28*i+4):u32(lvb,first+28*i+16) for i in range(u32(lvb,head+4))}
        table=20+u32(lvb,40)
        file=path.rsplit("/",1)[0]+"/"+stem+".lgb"
        assert file in [cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
        data=load(file)
        group,=parse(data,objects=True)["groups"]
        for layer in group["layers"]:
            for obj in layer.get("objects",[]):
                k=obj["id"]
                if k not in ids:continue
                offset=obj["at"]
                base=u32(data,offset+48)
                pos=list(struct.unpack_from("<3f",data,offset+12))
                ptr=layer["at"]+u32(data,layer["at"]+20)
                mode,start,count=struct.unpack_from("<3I",data,ptr)
                keys=list(struct.unpack_from(f"<{count}I",data,ptr+start))
                matches=[sets[i] for i in keys]
                assert zone in matches and mode==1 and start==12
                if k in levels:
                    actual=levels[k]
                    assert (actual["Territory"],actual["Type"])==(zone,obj["type"])
                    if obj["type"] in (8,45):assert actual["Object"]==base
                    assert math.dist(pos,[actual[a] for a in "XYZ"])<.001
                else:assert base==2000182 and obj["type"]==45
                out[k]=dict(path=file,offset=offset,layer=layer["name"],type=obj["type"],
                            data=base,position=pos,include=keys,territories=matches)
        assert ids<=out.keys()
    return out,hashes


def compare_r10(q,sha):
    with gzip.open(R10/"quest_execution/data/quest_progress_execution.jsonl.gz","rt",encoding="utf8") as stream:
        line,r=next((n,row) for n,s in enumerate(stream,1) if "68089" in s and (row:=json.loads(s))["quest_id"]==68089)
    assert r["name_tc"]==q["Name"] and r["callback_source_hashes"]==[sha]
    assert r["official_server_progression_verified"] is False
    for i in range(27):
        rr=r["raw_listeners"][i]
        assert rr["slot"]==i
        assert [rr[f] for f in ("listener_raw","actor_spawn_seq","actor_despawn_seq")]==[
            q[f"QuestListenerParams[{i}].{f}"] for f in ("Listener","ActorSpawnSeq","ActorDespawnSeq")]
    for i in range(5):
        t=r["raw_todos"][i]
        assert (t["completion_seq_raw"],t["qty_raw"])==(i+1,1)
        assert json.loads(t["world_location_slots_json"])==[[0,str(q[f"TodoParams[{i}].ToDoLocation[0]"])]]
    route=[]
    with gzip.open(R10/"quests/data/route_steps.jsonl.gz","rt",encoding="utf8") as stream:
        for n,s in enumerate(stream,1):
            if "68089" not in s:continue
            row=json.loads(s)
            if row["quest_id"]!=68089 or row["sequence_value"]>5:continue
            step=row["step"]
            assert row["runtime_verified"] is False and step["TerritoryId"]==621
            if step["InteractionType"]=="Duty":assert step["DutyOptions"]["Enabled"] is False
            route.append((n,row["sequence_value"],step["InteractionType"],
                          step.get("DataId") or step["DutyOptions"]["ContentFinderConditionId"]))
    assert [t[1:] for t in route]==[(0,"AcceptQuest",1021724),(1,"Duty",247),(3,"Duty",239),(5,"Interact",1020356)]
    with gzip.open(R10/"duties/data/required_cfc_evidence.jsonl.gz","rt",encoding="utf8") as f:
        assert not any(json.loads(s)["cfc_id"] in (239,242,247) for s in f)
    return dict(progressLine=line,progressVerified=False,route=route,missing=[2,4])


def build():
    q=tc("Quest",{68089})[68089]
    prev=tc("Quest",{68088},{"Name","TargetEnd"})[68088]
    assert q["Name"]=="紅蓮解放者" and prev["TargetEnd"]==q["IssuerStart"]==1021724
    assert q["IssuerLocation"]==6870716 and q["ClassJobLevel[0]"]==70 and q["ClassJobCategory0"]==142
    assert [v for k,v in q.items() if k.startswith("PreviousQuest[") and v]==[68088]
    values=params(q,"QuestParams",50,"ScriptArg")
    assert [values[f"INSTANCEDUNGEON{i}"] for i in range(3)]==[56,55,20045]
    assert [values[f"TERRITORYTYPE{i}"] for i in range(2)]==[727,621]
    assert [values[f"POPRANGE{i}"] for i in range(3)]==[6954778,6998999,6870797]
    assert [values[k] for k in ("ACTOR6","ACTOR7")]==[1023616,1020356]
    assert [v for k,v in scan("EventSystemDefine",[0,1]) if k in (427,428,476)]==[
        ["BASE_ID_PLAYER",5010000],["BASE_ID_TERRITORY_TYPE",5020000],["OBJ_KIND_PC",1]]
    assert [v for k,v in scan("QuestSystemDefine",[0,1]) if 1<=k<=6]==[[f"SEQ_{i}",i] for i in range(1,7)]
    source=read(ROOT/"data/story/scenes/68089.json")["source"]["raw"]
    raw=(ROOT.parent/"nj4h96"/source).read_bytes()
    sha=sha256(raw).hexdigest()
    callbacks=inspect(raw)
    proof=compare_r10(q,sha)
    script_text={k:v for k,v in scan("quest/025/StmBda706_02553",[0,1]) if 24<=k<=28 or k in (66,67)}
    assert script_text[66][1]==script_text[67][1]=="要前往阿拉米格王宮屋頂庭園嗎？"
    steps=[6954796,6998998,6954797,10070308,6870785]
    levels=tc("Level",set(steps)|{6870716,6998816,6998817,6954770,6954778,6998999,6870797},
              {"Type","Object","Territory","X","Y","Z","Radius","Map"})
    layout,hashes=layouts(levels)
    todo=[]
    for n,(lid,listener,zone) in enumerate(zip(steps,(4,10,12,14,15),(1146,727,679,621,621)),1):
        tag=f"TodoParams[{n-1}]."
        assert (q[tag+"ToDoLocation[0]"],q[tag+"ToDoCompleteSeq"],q[tag+"ToDoQty"])==(lid,n,1)
        tag=f"QuestListenerParams[{listener}]."
        assert (q[tag+"ActorSpawnSeq"],q[tag+"ActorDespawnSeq"])==(n,n-1)
        base=q[tag+"Listener"]
        assert base==[5010000,5020000,5010000,5020000,1020356][n-1]
        assert levels[lid]["Territory"]==zone and levels[lid]["Type"]==(8 if n==5 else 51)
        todo.append(dict(sequence=n,level=lid,zone=zone,slot=listener,source=base,text=script_text[n+23][1]))
    for i in (11,13):
        assert q[f"QuestListenerParams[{i}].Listener"]==1023616
    for start,end in ((0,4),(8,18)):
        for n in range(start,end+1):
            slot=n+(5 if start==0 else 8)
            assert q[f"QuestListenerParams[{slot}].Listener"]==values[f"ACTOR{n}"]
    assert q["TodoParams[9].ToDoLocation[0]"]==6870785 and q["TodoParams[9].ToDoCompleteSeq"]==7
    assert [levels[k]["Object"] for k in (6870716,6998816,6998817,6954770,6870785)]==[
        1021724,2008286,1023616,2008798,1020356]
    events=rows("EObj",["Data"],{2008286,2008798})
    assert [events[k]["Data"] for k in (2008286,2008798)]==[853509,853510]
    enpc=rows("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],{1021724,1023616,1020356})
    assert all(68089 in r.values() for r in enpc.values())
    linksets=rows("QuestLinkMarkerSet",[f"Unknown{i}" for i in range(4)],{691,707,708})
    links=rows("QuestLinkMarker",["SourceMap","Level","TargetMap"],{182,193,194})
    catalog=read(OLD/"quest-link-markers/catalog.json")
    for i,(key,group,locations) in enumerate(((691,182,[6998816,1146]),(707,193,[6998817,727]),(708,194,[6998817,6954770,679])),1):
        assert list(linksets[key].values())==catalog["sets"][str(key)][:4]==[68089,group,i,i+1]
        assert [links[group,s]["Level"] for s in range(len(locations))]==locations
        for row in catalog["groups"][str(group)]:
            assert list(links[group,row["sub"]].values())==[row["source"],row["value"],row["target"]]
    definitions=patches(SB/"definitions/definitions.patch")[0]["quests"]
    old,=[x for x in definitions if x["questId"]==68089]
    assert old["enabled"] is False and old["requirements"]["previous"]==[68088]
    assert [s["type"] for s in old["steps"] if 1<=s["seq"]<=5]==["unresolved"]*4+["talk"]
    ability,=[a for a in patches(SB/"abilities/05-instance-duty.patch")[0] if a["quest"]==68089]
    assert ability["enabled"] is False
    solo=read(OLD/"director-families/bindings.json")
    assert not any(x["quest"]==68089 for x in solo)
    old_area=read(OLD/"territory-callbacks/verified.json")["open"]
    assert [r[2] for r in old_area if r[0]==68089]==[95,149]
    multi=read(OLD/"multi-talk-rules/verified.json")["groups"]["68089"]
    assert multi["seq"]==6 and len(multi["people"])==4
    for person in multi["people"]:
        assert person["level"]==q[f"TodoParams[{person['todo']}].ToDoLocation[0]"]
    ic=tc("InstanceContent",{56,55,20045},{"Column8","Column2"})
    cfc=tc("ContentFinderCondition",{247,242,239},{"Column1","Column2","Column3","Column10","Column17","Column43"})
    members=tc("ContentMemberType",{2,3},{"Column6"})
    terms=read(OLD/"r10-roundcheck/duty-terms/verified.json")["rows"]
    contracts=[]
    for key,content,zone,seq,size,marker in ((247,56,1146,1,4,6879599),(239,20045,679,3,8,6842661),(242,55,1145,None,4,None)):
        definition,*other=patches(SB/f"duties/cfc-{key}.patch")
        link,=[r for r in other if r["quest"]==68089]
        assert link["registered"] is False
        assert [r["seq"] for r in link["objectives"] if r["result"]==5010000 and r["territories"]==[zone]]==link["clearSequence"]==([seq] if seq else [])
        assert {"content":key,"territories":[zone],"sequences":link["clearSequence"]} in ability["records"]
        assert [cfc[key][f"Column{i}"] for i in (1,2,3)]==[zone,1,content]
        assert ic[content]["Column8"]==key
        assert members[cfc[key]["Column10"]]["Column6"]==link["partySize"]==size
        assert terms[str(key)]["terms"]["instance"]==content and terms[str(key)]["terms"]["territory"]==zone
        assert terms[str(key)]["routeCoverage"] is None
        if seq:
            assert definition["bosses"]==[] and definition["entrance"]["marker"]["instanceId"]==marker
            assert cfc[key]["Column17"]==70
        contracts.append(dict(cfc=key,content=content,name=cfc[key]["Column43"],territory=zone,sequence=seq,
            partySize=size,minutes=ic[content]["Column2"],arrivalCandidate=marker,registered=False))
    proposal=dict(quest=68089,enabled=False,registered=False,prerequisites=dict(previous=68088,level=70,category=142),
        duties=contracts[:2],excluded=contracts[2],areas=[dict(sequence=i,territory=z,flag=1) for i,z in ((2,727),(4,621))],
        companions1=[values[f"ACTOR{i}"] for i in range(5)],companions5=[values[f"ACTOR{i}"] for i in range(8,19)],
        sourceMarkers=[6998816,6998817,6954770],talk=dict(sequence=5,actor=1020356,level=6870785,sceneCandidate=16),
        progression="OPEN")
    return proposal,dict(sha256=sha,script=source,callbacks=callbacks,r10=proof,levels=levels,
        assets=hashes,layout=layout,objectEvents=events,markers=linksets,todos=todo,
        oldTypes=["unresolved"]*4+["talk"],stageSix=[p["npc"] for p in multi["people"]])
