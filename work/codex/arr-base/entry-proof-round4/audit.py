"""Reconcile LVB territory indices and layer-relative LGB references for three TC trials."""
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
ROOT = WORK.parents[1]
sys.path[:0] = [str(ROOT/"tools/territory"), str(ROOT/"tools/scene_bridge"),
                str(WORK/"sb-base/tools"), str(WORK/"systems/solo-round2")]
from routes import scan
from native import rows
from lgb_probe import parse, u32, cstr
import _spawn_native as archives


def read(path):
    return json.loads(path.read_bytes())


def native_file(path, sha):
    data, _ = archives.read(path)
    assert data and path not in sha
    sha[path] = hashlib.sha256(data).hexdigest()
    return data


def vec(blob, offset):
    return list(struct.unpack_from("<3f", blob, offset+12))


def parse_scene(previous, territory):
    """Read just the 12 LGBs named by the two LVBs, without traversing other archives."""
    hashes = {}
    path = previous["lvbPath"]
    lvb = native_file(path, hashes)
    assert lvb[:4] == b"LVB1" and lvb[12:16] == b"SCN1"
    assert hashes[path] == previous["lvbSha256"]
    scene = 20
    header = scene + u32(lvb, scene+12)
    first = header + u32(lvb, header)
    layer_count = u32(lvb, header+4)
    assert 1 <= layer_count <= 8
    sets = {}
    for index in range(layer_count):
        at = first + 28*index
        key, zone = u32(lvb, at+4), u32(lvb, at+16)
        assert key not in sets and cstr(lvb, at+u32(lvb, at)).endswith(".nvm")
        assert cstr(lvb, at+u32(lvb, at+24)).endswith(".nvx")
        sets[key] = zone
    assert first+28*layer_count == scene+u32(lvb, scene+16)
    assert {z for z,(_,background) in territory.items() if background==previous["bg"]} <= set(sets.values())
    assert territory[previous["zone"]][1] == previous["bg"]
    marker_path = ROOT/previous["markerPath"]
    assert hashlib.sha256(marker_path.read_bytes()).hexdigest() == previous["markerSha256"]
    cached = {m["InstanceId"]:m for m in read(marker_path)["markers"]["popRanges"]}
    table = scene + u32(lvb,scene+20)
    files = [cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,scene+24))]
    assert len(files) == len(set(files)) == 6
    layers, objects, seen = [], [], set()
    for file in files:
        assert file.startswith(path.rsplit("/",1)[0]+"/") and file.endswith(".lgb")
        data = native_file(file,hashes)
        group, = parse(data,objects=True)["groups"]
        assert u32(data,8)==1
        converted = marker_path.parent/"layers"/(Path(file).stem+".json")
        cache_layers = {m["LayerId"]:m for m in read(converted)["layers"]} if converted.exists() else {}
        for layer in group["layers"]:
            base = layer["at"]
            ref = base + u32(data,base+20)
            mode, offset, count = struct.unpack_from("<3I",data,ref)
            assert offset==12 and mode in (0,1,2) and count<=layer_count
            ids = list(struct.unpack_from(f"<{count}I",data,ref+offset))
            assert len(ids)==len(set(ids)) and all(i in sets for i in ids)
            zone_ids = [sets[i] for i in ids]
            projected = list(struct.unpack_from(f"<{count}I",data,base+offset))
            converted_layer = cache_layers.get(layer["id"])
            if converted_layer:
                assert converted_layer["layerSets"]==projected
                assert converted_layer["layerSetReferenceType"]==("All","Include","Exclude")[mode]
            relevant = [o for o in layer.get("objects",[]) if o["type"]==40]
            target = dict(file=Path(file).name, layer=layer["name"], layerId=layer["id"],
                          layerOffset=base, listOffset=ref, mode=mode, ids=ids, territories=zone_ids,
                          cachedIds=projected if converted_layer else None, pops=[])
            for obj in relevant:
                oid = obj["id"]
                marker = cached[oid]
                assert oid not in seen and marker["layerSets"]==projected
                assert marker["rootLayerId"] == layer["id"] and marker["type"]=="PopRange"
                position = vec(data,obj["at"])
                assert math.dist(position,marker["position"]) < .0002
                seen.add(oid)
                target["pops"].append(dict(instance=oid,position=position))
            if relevant:
                layers.append(target)
            for obj in layer.get("objects",[]):
                if obj["type"] not in (6,8,45):
                    continue
                at = obj["at"]
                entry = dict(instance=obj["id"],position=vec(data,at),layer=layer["name"],
                             type=obj["type"],territories=zone_ids,mode=mode)
                if obj["type"]==6:
                    entry["asset"]=cstr(data,at+u32(data,at+48))
                else:
                    entry.update(base=u32(data,at+48))
                    if obj["type"]==45:
                        entry["bound"]=u32(data,at+52)
                objects.append(entry)
    assert seen == set(cached) == {a["instance"] for a in previous["pops"]}
    return dict(lvb=path,layerSetOffset=first,sets=sets,sha256=hashes,layers=layers),objects


def build():
    baseline = read(HERE.parent/"round2-duties/entrance-audit/rows.json")["rows"]
    duties = {q:v for q,v in scan("ContentFinderCondition",[1,2,3,43]) if q in (58,61,830)}
    territories = dict(scan("TerritoryType",[0,1]))
    content = {q:v for q,v in scan("InstanceContent",[8,63]) if q in (20003,20006,20082)}
    managed = rows("ContentDirectorManagedSG",["Unknown0"],{87})
    managed_ids = {data["Unknown0"] for data in managed.values()}
    assert content[20082]==[830,87] and len(managed_ids)==6
    exit_names = {k:v[0] for k,v in scan("EObjName",[0]) if k in (2000274,2000275,2000139,2007457)}
    data = {}
    sources = {}
    objects = {}
    for ref in baseline:
        cfc = ref["cfc"]
        zone, kind, ic, name = duties[cfc]
        assert (zone,kind,ic)==(ref["zone"],1,ref["instanceContent"]) and content[ic][0]==cfc
        if ref["bg"] not in sources:
            sources[ref["bg"]],objects[ref["bg"]] = parse_scene(ref,territories)
        layout = sources[ref["bg"]]
        selected, = [k for k,t in layout["sets"].items() if t==zone]
        assert all(m["mode"]==1 for m in layout["layers"])
        counts = dict(matches=0,other=0,empty=0)
        for m in layout["layers"]:
            status = "matches" if selected in m["ids"] else "other" if m["ids"] else "empty"
            counts[status]+=len(m["pops"])
        assert counts==dict(matches=0,other=32 if cfc==830 else 3,empty=17 if cfc==830 else 0)
        active = [obj for obj in objects[ref["bg"]] if obj["mode"]==1 and zone in obj["territories"]]
        faith = [o for o in active if o["type"]==8 and "FaithLayout" in o["layer"]]
        assert len(faith)==(0 if cfc==61 else 4)
        gates = [o for o in active if o.get("asset","").endswith("/sgvf_w_lvd_b0095.sgb")]
        exits = [o for o in active if o.get("base") in (2000139,2000275)]
        assert len(gates)==(2 if cfc==830 else 1) and len(exits)==1 and exit_names[exits[0]["base"]]=="退出點"
        for gate in gates:
            event, = [m for m in active if m.get("bound")==gate["instance"]]
            assert event["base"] in (2000274,2007457) and not exit_names[event["base"]]
            gate.update(event=event["instance"],eventBase=event["base"],eventPosition=event["position"])
        director = [o for o in active if o["type"]==6 and o["instance"] in managed_ids]
        if cfc==830:
            assert {o["instance"] for o in director}==managed_ids
        data[cfc] = dict(zone=zone,content=ic,name=name,layerSet=selected,background=ref["bg"],
                         referenced=counts,faith=faith,landmarks=gates,exit=exits[0],managed=director)
    return dict(layouts=sources,duties=data)
