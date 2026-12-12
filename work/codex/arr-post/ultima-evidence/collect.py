"""Read only native TC data, the previous instruction decoder and selected R10 records."""
import gzip
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
CODEX = HERE.parents[1]
ROOT = CODEX.parents[1]
sys.path[:0] = [str(ROOT/"tools/territory"),str(ROOT/"tools/scene_bridge"),
                str(CODEX/"systems/solo-round2"),str(CODEX/"expansion-handoff/ultima-return")]
from native import rows
from lgb_probe import parse as parse_lgb, u32, cstr
import _spawn_native as assets
from verify import instructions, parse, iter_protos, native, params


def markers():
    sets = rows("QuestLinkMarkerSet",[f"Unknown{i}" for i in range(7)])
    links = rows("QuestLinkMarker",["SourceMap","Level","TargetMap","Unknown0","Unknown1"])
    picked = {k:list(v.values()) for k,v in sets.items() if v["Unknown0"]==70058}
    assert {k:v[:4] for k,v in picked.items()} == {
        744:[70058,195,255,0], 799:[70058,34,2,3],800:[70058,33,3,4],801:[70058,43,4,5],
        802:[70058,44,5,6],803:[70058,44,6,7],876:[70058,383,7,255]}
    groups = {v[1] for v in picked.values()}
    assert {k for k,v in sets.items() if v["Unknown1"] in (44,383)} == {802,803,876}
    chains = {i:[dict(subrow=k[1],**links[k]) for k in sorted(links) if k[0]==i] for i in groups}
    assert [[r["SourceMap"],r["Level"],r["TargetMap"]] for r in chains[44]] == [
        [24,9168823,764],[764,1053,0]]
    assert [[r["SourceMap"],r["Level"],r["TargetMap"]] for r in chains[383]] == [
        [24,9168823,764],[764,9164247,80],[80,212,0]]
    # 'Level' is a column label, not a reliable namespace for terminal values.
    levels = native("Level",{r["Level"] for r in links.values()},{"Type","Object","Territory","Map","X","Y","Z"})
    zones = native("TerritoryType",None,{"Column0","Column1","Column6"})
    counts = {}
    for end in (False,True):
        values = [r["Level"] for r in links.values() if (r["TargetMap"]==0)==end]
        counts["terminal" if end else "other"] = {
            "total":len(values),"matchLevel":sum(k in levels for k in values),
            "matchTerritory":sum(k in zones for k in values),"zero":values.count(0)}
    assert counts["other"]["total"]==counts["other"]["matchLevel"]==740
    assert counts["terminal"]["total"]==539 and counts["terminal"]["matchTerritory"]==486
    for chain in chains.values():
        for a,b in zip(chain,chain[1:]):
            assert a["TargetMap"]==b["SourceMap"] and levels[a["Level"]]["Map"]==a["SourceMap"]
        last=chain[-1]
        assert last["TargetMap"]==0 and last["Level"] not in levels and last["Level"] in zones
    assert [zones[k]["Column6"] for k in (147,1053,1052,212)]==[24,764,764,80]
    assert [levels[k]["Object"] for k in (9168823,9164247)]==[2012580,1039201]
    assert native("Map",{764})[764]["Column16"]==1048
    return dict(sets=picked,chains=chains,scope=counts),levels,zones


def objects(zones):
    sha = {}
    found = {}
    def load(path):
        data,_ = assets.read(path)
        sha[path]=hashlib.sha256(data).hexdigest()
        return data
    for territory, targets in (
            (1053,{"planmap":{9142217,9162730},"planevent":{9164247,9163576,9163577,9168838,9164251,9164253}}),
            (147,{"planevent":{9164270,9168823,4324095}}),(212,{"planevent":{4332881,4259227}})):
        path="bg/"+zones[territory]["Column1"]+".lvb"
        lvb=load(path)
        assert lvb[:4]==b"LVB1" and lvb[12:16]==b"SCN1"
        header=20+u32(lvb,32)
        first=header+u32(lvb,header)
        sets={u32(lvb,first+i*28+4):u32(lvb,first+i*28+16) for i in range(u32(lvb,header+4))}
        table=20+u32(lvb,40)
        files=[cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
        for stem,ids in targets.items():
            file=path.rsplit("/",1)[0]+"/"+stem+".lgb"
            assert file in files
            data=load(file)
            group,=parse_lgb(data,objects=True)["groups"]
            for layer in group["layers"]:
                for o in layer.get("objects",[]):
                    key=o["id"]
                    if key not in ids:continue
                    assert key not in found
                    base=layer["at"]
                    ref=base+u32(data,base+20)
                    mode,offset,count=struct.unpack_from("<3I",data,ref)
                    assert mode==1 and offset==12
                    listed=list(struct.unpack_from(f"<{count}I",data,ref+offset))
                    at=o["at"]
                    found[key]=dict(path=file,layer=layer["name"],instance=key,offset=at,
                        include=listed,territories=sorted({sets[k] for k in listed}),
                        type=o["type"],position=list(struct.unpack_from("<3f",data,at+12)),
                        data=cstr(data,at+u32(data,at+48)) if o["type"]==6 else u32(data,at+48))
            assert ids<=found.keys()
    return found,sha


def callbacks():
    src=json.loads((ROOT/"data/story/scenes/70058.json").read_bytes())["source"]["raw"]
    raw=(ROOT.parent/"nj4h96"/src).read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    assert digest=="43d6987267abf40df72ca4f3db85ed5c0beebe8a6ece707b5f8b775ce9834866"
    fs={f.path:f for f in iter_protos(parse(raw))}
    parent=instructions(fs["0.1"])
    for name,idx,pc,tail,default in (("IsAcceptEvent",1,215,263,319),("IsAnnounce",2,179,227,265)):
        assert any(op=="CLOSURE" and b==idx and following==("SETTABLE",0,name,a)
                   for (op,a,b,_),following in zip(parent,parent[1:]))
        code=instructions(fs["0.1."+str(idx)])
        assert code[pc:pc+6]==[("GETTABLE",7,0,"SEQ_6"),("EQ",0,6,7),("JMP",0,tail,0),
            ("GETTABLE",7,0,"ACTOR5"),("EQ",0,3,7),("JMP",0,pc+24,0)]
        assert code[pc+6:pc+24]==[
            ("LOADK",7,1,0),("SELF",8,1,"GetQuestUI8AL"),("MOVE",10,5,0),("CALL",8,3,2),
            ("LE",0,7,8),("JMP",0,pc+14,0),("LOADBOOL",9,0,0),("RETURN",9,2,0),
            ("SELF",9,1,"GetQuestBitFlag8"),("MOVE",11,5,0),("LOADK",12,1,0),("CALL",9,4,2),
            ("EQ",1,9,False),("JMP",0,pc+21,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),
            ("RETURN",9,2,0),("JMP",0,default,0)]
        for n,base in enumerate(("ACTOR2","ACTOR3","EOBJECT0","EOBJECT1")):
            start=pc+24+6*n
            assert code[start:start+6]==[("GETTABLE",7,0,base),("EQ",0,3,7),
                ("JMP",0,start+6 if n<3 else default,0),("LOADBOOL",7,int(idx==1 or n==3),0),
                ("RETURN",7,2,0),("JMP",0,default,0)]
    return digest


def crosscheck(markers,found,sha):
    r10=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/world_server/data/travel_layout_resolutions.jsonl.gz"
    index={}
    with gzip.open(r10,"rt",encoding="utf8") as f:
        for n,line in enumerate(f,1):
            if "QuestLinkMarker" not in line and "9164270" not in line:continue
            r=json.loads(line)
            sheet,key=r["source_sheet"],r["source_row"]
            if sheet=="QuestLinkMarker" and key in markers["chains"]:
                sub=r["source_subrow"]
                assert markers["chains"][key][sub]["Level"]==r["reference_id"]
                assert r["live_teleport_verified"] is False
                label=f"marker-{key}-{sub}"
            elif sheet=="Warp" and key in (131468,131469):
                obj=found[9164270]
                c,=r["candidates"]
                assert (r["territory_id"],r["reference_id"])==(147,9164270)
                assert (c["asset_sha256"],c["file_offset"],c["position"])==(
                    sha[obj["path"]],obj["offset"],obj["position"])
                assert c["layer"]["filter"]["keys"]==obj["include"] and c["runtime_active_layer_verified"] is False
                label=f"warp-{key}"
            else:continue
            assert label not in index
            index[label]=dict(line=n,status=r["status"])
    assert len(index)==2+sum(map(len,markers["chains"].values()))
    return index


def build():
    marker,levels,zones=markers()
    found,sha=objects(zones)
    q=native("Quest",{70058})[70058]
    values=params(q,"QuestParams",50,"ScriptArg")
    listeners=[q[f"QuestListenerParams[{i}].Listener"] for i in range(24,29)]
    assert listeners==[values[k] for k in ("ACTOR5","ACTOR2","ACTOR3","EOBJECT0","EOBJECT1")]==[
        1039201,1006669,1006670,2002544,2012580]
    assert all(q[f"QuestListenerParams[{i}].ActorSpawnSeq"]==6 for i in range(24,29))
    assert [q[f"TodoParams[{n}].ToDoLocation[0]"] for n in (4,5,6)]==[9224259,9164247,10107838]
    assert [values[f"POPRANGE{i}"] for i in range(4)]==[9168838,9163576,9163577,4332881]
    extra=native("Level",{9224259,9164247,10107838,9168838,9163576,9163577,4332881},
                 {"Type","Object","Territory","Map","X","Y","Z"})
    levels.update(extra)
    for k in (9164247,9168823,9168838,9163576,9163577,4332881):
        assert [levels[k]["Territory"]]==found[k]["territories"]
        assert levels[k]["Type"]==found[k]["type"]
        assert math.dist([levels[k][a] for a in "XYZ"],found[k]["position"])<0.001
    assert [found[k]["territories"] for k in (9168838,9163576,9163577,4332881)]==[[1053],[1053],[1053],[212]]
    assert [found[k]["data"] for k in (9164247,4324095,9168823)]==[1039201,2002544,2012580]
    assert values["QUESTBATTLE0"]==5061 and values["TERRITORYTYPE1"]==1052
    assert zones[1053]["Column1"]==zones[1052]["Column1"]
    assert rows("InstanceContent",["ContentFinderCondition","ContentDirectorManagedSG"],{5061})[5061]=={
        "ContentFinderCondition":867,"ContentDirectorManagedSG":88}
    assert rows("ContentDirectorManagedSG",["Unknown0"],{88})=={(88,0):{"Unknown0":9142217}}
    assert found[9142217]["territories"]==[1052] and found[9162730]["territories"]==[1052,1053]
    distance=math.dist(found[9142217]["position"],found[9164247]["position"])
    assert distance<.01
    objects_by_base=rows("EObj",["Data"],{2011729,2011739,2002544,2012580})
    assert [objects_by_base[k]["Data"] for k in (2011729,2011739,2002544,2012580)]==[131468,131469,70058,70058]
    assert [found[k]["data"] for k in (9164251,9164253)]==[2011729,2011739]
    assert all(found[k]["territories"]==[1053] for k in (9164251,9164253))
    warp=rows("Warp",["PopRange","TerritoryType"],{131468,131469})
    assert list(warp.values())==[dict(PopRange=9164270,TerritoryType=147)]*2
    assert found[9164270]["territories"]==[147] and found[9164270]["type"]==40
    return dict(markers=marker,layouts=found,sha256=sha,script=callbacks(),overlapDistance=distance,
        levels={k:levels[k] for k in sorted(set(extra)|{9168823})},events=objects_by_base,
        warps=warp,sourceLines=crosscheck(marker,found,sha),progression="OPEN")
