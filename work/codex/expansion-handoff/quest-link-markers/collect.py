"""Read the TC marker tables, a bounded subset of ENpcBase / EObj, and linked Warp rows."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
R10=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules"
sys.path[:0]=[str(WORK/p) for p in ("systems/solo-round2","sb-base/tools","arr-base/quest-battle-coverage")]
sys.path[:0]=[str(ROOT/p) for p in ("tools/story","tools/territory","tools/scene_bridge")]
from native import rows
from routes import scan
from audit import native as tc,params
from luab_decode import parse,iter_protos,decode_ins
import _spawn_native as assets
from lgb_probe import parse as lgb,u32

read=lambda path:json.loads(path.read_bytes())


def source_data(quests,meta):
    reference={}
    with gzip.open(R10/"quest_execution/data/quest_progress_execution.jsonl.gz","rt",encoding="utf8") as src:
        for n,text in enumerate(src,1):
            r=json.loads(text)
            k=r["quest_id"]
            if k not in quests:continue
            assert k not in reference and r["name_tc"]==meta[k]["Name"]
            assert r["official_server_progression_verified"] is False
            reference[k]=(n,r["callback_source_hashes"])
    assert set(reference)==quests
    markers={}
    warps={}
    with gzip.open(R10/"world_server/data/travel_layout_resolutions.jsonl.gz","rt",encoding="utf8") as src:
        for n,text in enumerate(src,1):
            if "QuestLinkMarker" not in text and '"Warp"' not in text:continue
            r=json.loads(text)
            if r["source_sheet"]=="QuestLinkMarker":
                key=(r["source_row"],r["source_subrow"])
                assert key not in markers
                markers[key]=(n,r)
            elif r["source_sheet"]=="Warp":
                key=r["source_row"]
                assert key not in warps
                warps[key]=(n,r)
    return reference,markers,warps


def verify_pop(used,warp,warps,zones):
    # Only paths constructed from TC TerritoryType and three known LGB filenames are opened.
    wanted=defaultdict(dict)
    for k in used:
        n,r=warps[k]
        point,zone=warp[k]["Column0"],warp[k]["Column1"]
        assert (r["reference_id"],r["territory_id"])==(point,zone)
        assert r["status"]=="unique_root_pop_range" and r["live_teleport_verified"] is False
        c,=r["candidates"]
        parent="bg/"+zones[zone]["Column1"].rsplit("/",1)[0]+"/"
        path=c["asset_path"]
        assert path in [parent+filename for filename in ("planevent.lgb","planmap.lgb","planner.lgb")]
        assert c["instance_id"]==point and c["asset_type_raw"]==40
        wanted[path][k]=(n,point,zone,c)
    found={}
    hashes={}
    for path,records in sorted(wanted.items()):
        raw,_=assets.read(path)
        hashes[path]=hashlib.sha256(raw).hexdigest()
        group,=lgb(raw,objects=True)["groups"]
        positions={o["id"]:(o["at"],layer["at"]) for layer in group["layers"]
                   for o in layer.get("objects",[]) if o["type"]==40}
        for k,(n,point,zone,c) in records.items():
            address,layer=positions[point]
            assert c["asset_sha256"]==hashes[path] and c["file_offset"]==address
            assert (u32(raw,address),u32(raw,address+4))==(40,point)
            assert c["position"]==list(struct.unpack_from("<3f",raw,address+12))
            ref=layer+u32(raw,layer+20)
            mode,offset,size=struct.unpack_from("<3I",raw,ref)
            assert offset==12
            keys=list(struct.unpack_from(f"<{size}I",raw,ref+offset))
            assert c["layer"]["filter"]["keys"]==keys and c["layer"]["filter"]["operation_raw"]==mode
            found[k]={"zone":zone,"pop":point,"line":n,"path":path,"at":address,"filter":[mode,keys]}
    assert set(found)==used
    return found,hashes


def priority(meta,labels,refs,ids,sets):
    q=tc("Quest",ids,{"TodoParams[0].ToDoLocation[0]","TodoParams[0].ToDoCompleteSeq","TodoParams[0].ToDoQty"})
    levels={k:v["TodoParams[0].ToDoLocation[0]"] for k,v in q.items()}
    assert all(v["TodoParams[0].ToDoCompleteSeq"]==255 for v in q.values())
    placements=tc("Level",set(levels.values())|{meta[k]["IssuerLocation"] for k in ids}|{5787378},
                  {"Object","Territory","Type","Map","X","Y","Z","Radius"})
    result={}
    for k in sorted(ids):
        issuer=meta[k]["IssuerLocation"]
        goal=levels[k]
        actor=5787378 if k==67286 else goal
        if actor!=goal:
            area,person=placements[goal],placements[actor]
            assert (area["Type"],area["Object"],area["Territory"])==(51,0,person["Territory"])
            assert math.dist([area[m] for m in "XYZ"],[person[m] for m in "XYZ"])<=area["Radius"]
        item={"name":meta[k]["Name"],"todo":goal,"qty":q[k]["TodoParams[0].ToDoQty"],
              "sets":[i for i,v in sets.items() if v[0]==k],"line":refs[k][0]}
        for level,key in ((issuer,"IssuerStart"),(actor,"TargetEnd")):
            obj=meta[k][key]
            p=placements[level]
            assert p["Type"]==8 and p["Object"]==obj
            item[key]=[level,obj,labels[8][obj],p["Territory"],p["Map"]]
        result[k]=item
    assert result[66543]["sets"]==[791,969] and sum(bool(x["sets"]) for x in result.values())==1
    return result


def guard(refs):
    scene=read(ROOT/"data/story/scenes/66543.json")
    raw=(ROOT.parent/"nj4h96"/scene["source"]["raw"]).read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    assert refs[66543][1]==[digest]
    fs={f.path:f for f in iter_protos(parse(raw))}
    def attached(parent,name):
        p=fs[parent]
        ops=[decode_ins(w) for w in p.code]
        child,=[a[2] for a,b in zip(ops,ops[1:]) if a[0]=="CLOSURE" and b[0]=="SETTABLE"
                and b[2]>=256 and p.consts[b[2]-256]==name and b[3]==a[1]]
        return fs[parent+"."+str(child)]
    for name,actor2 in (("IsAcceptEvent",1),("IsAnnounce",0)):
        f=attached("0.1",name)
        assert f.consts==["GetQuestId","GetQuestSequence","SEQ_FINISH","ACTOR1","ACTOR2"]
        assert [decode_ins(w) for w in f.code]==[
            ("SELF",5,0,256),("CALL",5,2,2),("SELF",6,1,257),("MOVE",8,5,0),("CALL",6,3,2),
            ("GETTABLE",7,0,258),("EQ",0,6,7),("JMP",0,11,0),
            ("GETTABLE",7,0,259),("EQ",0,3,7),("JMP",0,3,0),("LOADBOOL",7,1,0),("RETURN",7,2,0),
            ("JMP",0,5,0),("GETTABLE",7,0,260),("EQ",0,3,7),("JMP",0,2,0),("LOADBOOL",7,actor2,0),
            ("RETURN",7,2,0),("LOADBOOL",7,0,0),("RETURN",7,2,0),("RETURN",0,1,0)]
    f=attached("0.0","OnScene00003")
    prompts={k:v for k,v in scan("quest/010/GaiUsc607_01007",[0,1]) if 53<=k<=55}
    assert [prompts[k][1] for k in (53,54,55)]==["要前往神勇隊司令室嗎？","是","否"]
    assert f.consts[4:]==["YesNo",*(prompts[k][0] for k in (53,54,55)),"DEFAULT_NO"]
    assert [decode_ins(w) for w in f.code[8:]]==[
        ("SELF",3,0,260),("GETTABLE",5,0,261),("GETTABLE",6,0,262),("GETTABLE",7,0,263),
        ("GETTABLE",8,0,264),("CALL",3,6,2),("RETURN",3,2,0),("RETURN",0,1,0)]
    assert list(scan("QuestSystemDefine",[0,1]))[24]==(24,["SEQ_FINISH",255])
    return {"source":scene["source"]["raw"],"sha256":digest,"promptRows":prompts,"scene":3}


def build():
    meta=tc("Quest",None,{"Name","Expansion","IssuerStart","IssuerLocation","TargetEnd"})
    named={k:v for k,v in meta.items() if v["Name"]}
    assert len(named)==5239
    sets={k:list(v.values()) for k,v in rows("QuestLinkMarkerSet",[f"Unknown{i}" for i in range(7)]).items()}
    links=rows("QuestLinkMarker",["SourceMap","Level","TargetMap","Unknown0","Unknown1"])
    assert len(sets)==1727 and len(links)==1279
    assert all(v[0] or not v[1] for v in sets.values())
    active={k:v for k,v in sets.items() if v[0]}
    ids={v[0] for v in active.values()}
    cases=read(WORK/"hw-base/two-step-scenes/cases.json")
    first={int(k) for k,v in cases.items() if v["kind"] in ("service","effect","profession")}|{66543,69428}
    assert len(first)==13 and len(active)==1645 and len(ids)==809 and ids<=named.keys()
    refs,r10,warps=source_data(ids|first,meta)
    assert set(r10)=={k for k,v in links.items() if v["Level"]}
    fields={f"QuestParams[{i}].{k}" for i in range(50) for k in ("ScriptInstruction","ScriptArg")}
    fields|={f"QuestListenerParams[{i}].{k}" for i in range(64) for k in ("Listener","ActorSpawnSeq")}
    quest=tc("Quest",ids,fields)
    values={k:params(v,"QuestParams",50,"ScriptArg") for k,v in quest.items()}
    listeners={}
    for k,v in quest.items():
        listeners[k]=defaultdict(list)
        for i in range(64):
            pref=f"QuestListenerParams[{i}]."
            if v[pref+"Listener"]:listeners[k][v[pref+"Listener"]].append([i,v[pref+"ActorSpawnSeq"]])
    popids={v for d in values.values() for s,v in d.items() if s.startswith("POPRANGE")}
    levels=tc("Level",{v["Level"] for v in links.values()}|popids,{"Type","Object","Map","Territory","X","Y","Z"})
    zones=tc("TerritoryType",None,{"Column1","Column6"})
    maps=tc("Map",None,{"Column16"})
    warp=tc("Warp",None,{"Column0","Column1"})
    warpindex=defaultdict(list)
    for k,w in warp.items():
        warpindex[w["Column0"],w["Column1"]].append(k)
    labels={8:{k:v[0] for k,v in scan("ENpcResident",[0])},45:{k:v[0] for k,v in scan("EObjName",[0])}}
    keys=lambda t:{v["Object"] for v in levels.values() if v["Type"]==t}
    events={8:rows("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],keys(8)),45:rows("EObj",["Data"],keys(45))}
    groups=defaultdict(list)
    used=set()
    for key,v in sorted(links.items()):
        gid,sub=key
        sm,l,tm,x,y=v.values()
        item=dict(sub=sub,source=sm,value=l,target=tm,extra=[x,y])
        groups[gid].append(item)
        if l:
            line,ref=r10[key]
            assert ref["reference_id"]==l and ref["live_teleport_verified"] is False
            item.update(r10=line,status=ref["status"])
            if l in levels and ref.get("level_exd_candidate"):
                native=levels[l]
                hint=ref["level_exd_candidate"]
                assert [hint[s] for s in ("territory_id","object_type_raw","object_id","map_id")]==[
                    native[k] for k in ("Territory","Type","Object","Map")]
                assert [hint["position"][m] for m in "XYZ"]==[native[m] for m in "XYZ"]
        if not tm:
            if l in zones:
                assert l not in levels
                item.update(kind="territory",territoryMatches=zones[l]["Column6"]==sm,
                            mapMatches=maps[sm]["Column16"]==l)
            else:item["kind"]="level" if l in levels else "unknown"
            continue
        lv=levels[l]
        typ,b=lv["Type"],lv["Object"]
        assert tm in maps and sm in maps and typ in (8,45,51)
        item.update(territory=lv["Territory"],levelMap=lv["Map"],type=typ,base=b,name=labels.get(typ,{}).get(b,""))
        if typ==51:continue
        attached=defaultdict(list)
        for event in events[typ][b].values():
            if event in warp:
                attached[str(warp[event]["Column1"])].append(event)
                used.add(event)
        if attached:item["warps"]=dict(attached)
    # Keep independent links separate. An event's Warp ID and a quest POPRANGE
    # sharing a location are different kinds of evidence.
    bindings={}
    for i,v in active.items():
        q,gid=v[:2]
        group=groups[gid]
        d=values[q]
        for edge in group:
            if edge.get("type") not in (8,45):continue
            base=edge["base"]
            actor=[k for k,val in d.items() if val==base and k.startswith(("ACTOR","EOBJECT"))]
            data=[k for k,val in events[edge["type"]][base].items() if val==q]
            if not actor or not listeners[q].get(base) or not data:continue
            record=dict(actor=actor,slots=listeners[q][base],data=data)
            ends=[r for r in group if r["source"]==edge["target"]]
            if len(ends)==1 and ends[0].get("kind")=="territory":
                dest=ends[0]["value"]
                target=[s for s,val in d.items() if s.startswith("TERRITORYTYPE") and val==dest]
                points={s:val for s,val in d.items() if s.startswith("POPRANGE") and val in levels and
                        levels[val]["Type"]==40 and levels[val]["Territory"]==dest}
                same={str(val):warpindex[val,dest] for val in points.values() if warpindex[val,dest]}
                if target and points:
                    record.update(target=target,points=points,coincident=same)
                    for match in same.values():used.update(match)
            bindings[f"{i}/{edge['sub']}"]=record
    assert bindings["969/0"]==dict(actor=["ACTOR2"],slots=[[1,255]],data=["ENpcData[3]"],
            target=["TERRITORYTYPE0"],points={"POPRANGE0":3884000},coincident={"3884000":[131074]})
    assert values[66543]["ACTOR1"]==1003061 and values[66543]["ACTOR2"]==1000423
    found,sha=verify_pop(used,warp,warps,zones)
    return dict(sets=sets,groups=dict(groups),bindings=bindings,warps=found,files=sha,
                quests={k:[meta[k]["Expansion"],meta[k]["Name"],refs[k][0]] for k in ids},
                priority=priority(meta,labels,refs,first,sets),guard=guard(refs))
