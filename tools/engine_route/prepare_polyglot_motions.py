"""Recover the Black Mage PAP takes named by the TC Polyglot action timelines."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from prepare_mounts import ACTOR, ENGINE, PROJECT, SQPACK, XAT, Source, animation, export, run, skeleton, write_json


def main():
    cache=PROJECT/"state/conversion-cache"
    output=cache/"vfx/polyglot/motions"
    output.mkdir(parents=True,exist_ok=True)
    data=json.loads((output.parent/"presentation.json").read_text("utf-8"))
    take_names={e["path"] for a in data["actions"].values() for k in ["start","release"]
        for e in data["timelines"][a[k]] if e["tag"]=="C010"}
    assert take_names=={"cbbm_mgc_blk_1","cbbm_mgc_blk_3"}
    named=json.loads((ACTOR.parent/"evidence/actor-c0101/caster/pap-name-matches.json").read_text("utf-8"))
    source=next(r for r in named if take_names.issubset(r["names"]))
    with ZipFile(source["archive"]) as archive:
        raw=archive.read(source["member"])
    source_ref=animation(raw)
    source_rig=Source(SQPACK).read("chara/human/c0101/skeleton/base/b0001/skl_c0101b0001.sklb")
    sklb=output/"body.hkt"
    sklb.write_bytes(source_rig[skeleton(source_rig)["havok_offset"]:])
    hkt=output/"magic.hkt"
    hkt.write_bytes(raw[source_ref["havok_offset"]:source_ref["havok_offset"]+source_ref["havok_bytes"]])
    poses={}
    for clip in ["cbbm_mgc_blk_1","cbbm_mgc_blk_2lp","cbbm_mgc_blk_3"]:
        native=next(c for c in source_ref["animations"] if c["name"]==clip)
        fbx=output/(clip+".fbx")
        if not fbx.exists():export(XAT,hkt,sklb,native["havok_index"],fbx)
        poses[clip]={"path":str(fbx),"havokIndex":native["havok_index"]}
    identities=json.loads((PROJECT/"config/characters/appearance.json").read_text("utf-8"))["identities"]
    bodies={}
    for row in identities:bodies.setdefault(row["modelRaceCode"],row["sourceMenuId"])
    def body_clip(entry):
        code,menu=entry
        dest=output/code
        dest.mkdir(exist_ok=True)
        spec=dest/"poses.json"
        write_json(spec,{key:{"path":pose["path"],"retarget":code!="c0101"} for key,pose in poses.items()})
        body=cache/("c0101/player-starter.scn" if code=="c0101" else "creation/races/%d/THM.scn"%menu)
        run([next((ENGINE/"godot").glob("*console.exe")),"--headless","--log-file",dest/"build.log",
            "--path",ACTOR,"--script","build_story_clips.gd","--",spec,dest/"cast.res",body])
    with ThreadPoolExecutor(max_workers=3) as workers:list(workers.map(body_clip,bodies.items()))
    write_json(output/"source.json",{"catalogId":source["id"],"archiveMember":source["member"],
        "sourceSha256":hashlib.sha256(raw).hexdigest(),"takes":poses,"bodies":list(bodies),
        "retargetedBodies":[b for b in bodies if b!="c0101"]})


if __name__=="__main__":main()
