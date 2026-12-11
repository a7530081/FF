"""Recover Fire's native caster/recipient visuals and the moving weapon-to-ground binder."""
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path

from prepare_mounts import BRIDGE, DOTNET, PROJECT, SQPACK, TABLES, Source, write_json
from native_vfx import avfx, child
from build_vfx_contract import fields


DEST=PROJECT/"state/conversion-cache/vfx/fire"


def weapon_points(data):
    # Lumina MdlFile / MdlStructs.ModelHeader and ElementIdStruct (32 bytes).
    declarations,=struct.unpack_from("<H",data,12)
    table=68+136*declarations
    strings_size,=struct.unpack_from("<I",data,table+4)
    strings=data[table+8:table+8+strings_size]
    header=table+8+strings_size
    count,=struct.unpack_from("<H",data,header+24)
    points={}
    for i in range(count):
        eid,offset,*values=struct.unpack_from("<II6f",data,header+56+32*i)
        bone=strings[offset:strings.index(0,offset)].decode("ascii")
        if bone=="n_hara": points[str(eid)]={"bone":bone,"offset":values[:3]}
    return points


def main():
    cache=PROJECT/"state/conversion-cache"
    subprocess.run([sys.executable,PROJECT/"tools/asset_formats/prepare_conjurer_vfx.py","--job","fire",
        "--tables",TABLES,"--sqpack",SQPACK,"--dotnet",DOTNET,"--bridge",BRIDGE,
        "--sound-tool",cache/"enemies/animated-effects/audio-tool/bin/Release/net10.0/EnemyAudio.dll",
        "--output",DEST],check=True)
    manifest=DEST/"presentation.json"
    data=json.loads(manifest.read_text("utf-8"))
    missile="vfx/action/mgc_fire1/eff/mgc_fire1c0t.avfx"
    raw=(DEST/"raw"/data["sources"][missile]["file"]).read_bytes()
    binder,=[node for node in avfx(raw)["tree"] if node["tag"]=="Bind"]
    if fields(binder)["BnVr"]!=1: raise ValueError("Fire AVFX binder is no longer Linear")
    start,end=fields(child(binder,"PrpS")),fields(child(binder,"PrpG"))
    if (start["BPT"],start["BPTP"],start["BPID"],end["BPT"],end["BPTP"])!=(0,3,5,1,1):
        raise ValueError("Fire source and goal bindings changed")
    keys=child(child(child(binder,"Data"),"COF"),"Keys")["keys"]
    data["effects"][missile]["linearGoalKeys"]=keys
    native=Source(SQPACK)
    items=json.loads((PROJECT/"data/jobs/quest-rewards.json").read_text("utf-8"))
    usable={r["id"] for r in items["nativeItems"] if r["slot"] in ("weapon","offhand") and "THM" in r["allowedJobs"]}
    parts=json.loads((cache/"quest-gear/source-parts.json").read_text("utf-8"))
    weapons={}
    for name in sorted({p["native"] for p in parts if p["id"] in usable}):
        raw=native.read(name)
        weapons[name]={"sha256":hashlib.sha256(raw).hexdigest(),"points":weapon_points(raw)}
    starter="chara/weapon/w0901/obj/body/b0015/model/w0901b0015.mdl"
    if "5" not in weapons[starter]["points"]:raise ValueError("Starter scepter effect point 5 unavailable")
    data["weaponEnds"]=weapons
    manifest.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")),"utf-8")
    sound=json.loads((DEST/"audio-bindings.json").read_text("utf-8"))
    folder=PROJECT/"evidence/client/fire"
    folder.mkdir(parents=True,exist_ok=True)
    write_json(folder/"source.json",{"actionId":141,"officialGuide":"https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/",
        "action":data["actions"]["141"],"castTimeline":34,
        "releaseTimeline":473,"hitTimeline":1903,"tables":data["inputSheets"],"timelines":data["timelines"],
        "sources":data["sources"],"textures":len(data["textures"]),"flightBinder":{"native":missile,
            "type":"Linear","start":start,"goal":end,"carryOver":keys},"weaponEffectPoints":weapons,
        "sounds":{path:row["soundDescriptor"] for path,row in sound["decodedAudio"].items()},
        "silent":sound["emptySounds"],"hitOverlap":"The release already schedules mgc_fire1t0t and t1t. Damage shows that target schedule once; fire_hit repeats t0t and its sound has source volume zero.",
        "scope":"Sampled particle emissions. Powder, windmill, native textured mesh and quad layers are drawn. Line and Polyline particle primitives, full emitter repeats and randomized trajectories are outside this renderer."})


if __name__=="__main__":main()
