"""Build seat-specific original player motions for playable TC mounts."""
import argparse
import hashlib
import json
import os
import subprocess
import struct
from prepare_town_npcs import ENGINE,PROJECT,WORK,XAT,Source,animation,export,write_json
from prepare_mounts import TABLES,SQPACK,SCHEMA,CACHE,read_sheet


def main():
    models=json.loads((CACHE/"actors.json").read_text("utf8"))
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mount",choices=models)
    selected=parser.parse_args().mount
    mounts=read_sheet(TABLES,"Mount",SCHEMA,row_ids=set(map(int,models)))
    source=Source(SQPACK)
    race="c0101"
    rig=PROJECT/f"state/conversion-cache/towns/npc-assets/rigs/{race}/b0001.hkt"
    manifest=CACHE/"riders.json"
    output=json.loads(manifest.read_text("utf8")) if selected and manifest.exists() else {}
    for key,mount in models.items():
        if selected and key!=selected and key in output: continue
        count=1+mounts.rows[int(key)]["ExtraSeats"]
        family=mount["nativeModel"].split("/")[2]
        eid=f"chara/monster/{family}/skeleton/base/b0001/eid_{family}b0001.eid"
        raw_eid=source.read(eid)
        if raw_eid[:8]!=b"die\x002101" or len(raw_eid)!=16+64*struct.unpack_from("<I",raw_eid,8)[0]:
            raise ValueError("Unsupported EID skeleton bind points "+eid)
        bindings={}
        for at in range(16,len(raw_eid),64):
            name,identifier,*v=struct.unpack_from("<32si6f",raw_eid,at)
            bindings[identifier]={"elementId":identifier,"bone":name.split(b"\0")[0].decode("ascii"),
                                  "position":v[:3],"rotation":v[3:]}
        seats=[]
        for index in range(count):
            # VFXEditor's MountRow.GetSeatPaps convention, independently verified in SqPack and PAP.
            base="mount" if count==1 else f"mount{index+1:02}"
            path=f"chara/human/{race}/animation/a0001/mt_{family}/resident/{base}.pap"
            raw=source.read(path)
            parsed=animation(raw)
            target=CACHE/key/"riders"/str(index)
            target.mkdir(parents=True,exist_ok=True)
            havok=target/"motions.hkt"
            havok.write_bytes(raw[parsed["havok_offset"]:parsed["tmb_offset"]])
            clips={}
            hashes={}
            for entry in parsed["animations"]:
                name=entry["name"]
                if name not in {"cbnm_mt_id0","cbnm_mt_02f_lp0","cbnm_fmt_id0","cbnm_fmt_02f_lp0","cbnm_mt_jump_lp0"}: continue
                fbx=target/(name+".fbx")
                if not fbx.exists():export(XAT,havok,rig,entry["havok_index"],fbx)
                clips[name]=str(fbx)
                hashes[name]={"havokIndex":entry["havok_index"],"fbxSha256":hashlib.sha256(fbx.read_bytes()).hexdigest()}
            if "cbnm_mt_id0" not in clips:raise ValueError("No original rider idle "+path)
            spec=target/"clips.json"
            write_json(spec,clips)
            library=target/"motions.res"
            exe=next((ENGINE/"godot").glob("*console.exe"))
            subprocess.run([str(exe),"--headless","--log-file",str(target/"build.log"),"--path",str(PROJECT/"tools/engine_route/NativeActor"),
                            "--script","build_story_clips.gd","--",str(spec),str(library)],check=True,
                           env={**os.environ,"APPDATA":str(WORK/"client-user")})
            seats.append({"index":index,"playerPap":path,"papSha256":hashlib.sha256(raw).hexdigest(),"takes":hashes,
                          "bind":bindings[79 if index==0 else 88+index],"eid":eid,"eidSha256":hashlib.sha256(raw_eid).hexdigest(),
                          "library":str(library.relative_to(CACHE)).replace("\\","/")})
        output[key]=seats
    write_json(CACHE/"riders.json",output)
    write_json(PROJECT/"evidence/travel/rider-sources.json",{"race":race,"mounts":output,
               "resolver":"https://github.com/0ceal0t/Dalamud-VFXEditor/blob/49012104303caae373ac4b37b385a3affedca472/VFXEditor/Select/Tabs/Mounts/MountRow.cs"})


if __name__=="__main__":main()
