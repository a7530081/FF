"""Pack TC Sastasha terrain and placed room decor around documented spawn locations."""
import argparse
import json
import math
import shutil
from types import SimpleNamespace
from pathlib import Path

from prepare_job_trials import BRIDGE, DOTNET, ENGINE, PROJECT, SCENE, field, run
from prepare_mounts import SQPACK
from pack_job_landscape import pack
from town_daylight import build as daylight

ROOT = PROJECT/"state/conversion-cache/sastasha"
BG = "bg/ffxiv/sea_s1/dun/s1d1"
# The first three are the positions recorded for the boss in the northern combat areas.
# The harbour arena is centred among the four grates, not on the western boss spawn.
ROOMS = {
    "chopper": (4035011,[68.7116,31.2565,-44.2384]),
    "madison": (3988325,[-31.51,23.74,58.97]),
    "waverider": (4035056,[-185.76,6.68,247.77]),
    "denn": (3978771,[-320.1,5.58,318.0]),
}


def room(key):
    source_id, center=ROOMS[key]
    cache=ROOT/key
    cache.mkdir(parents=True,exist_ok=True)
    raw_layout=ROOT/"scene-native.json"
    if not raw_layout.exists():
        run([DOTNET,SCENE,SQPACK,BG+"/level/bg.lgb",raw_layout])
    scene=json.loads(raw_layout.read_text("utf-8-sig"))
    if not scene.get("environments"):
        raise ValueError("The scene extraction must include native LayLight records.")
    shutil.copyfile(raw_layout,cache/"bg-native.json")
    options={"questId":key,"territoryBg":BG+"/level/s1d1","center":center,
             "levelRow":source_id,"plateMargin":108,"objectRadius":68,"halfWidth":12,"preserveSourceCenter":True,
             "navigationProof":cache/"sampled-ground.json","nativeAnchors":[]}
    field(SQPACK,options,ROOT)
    meta=cache/"region.json"
    region=json.loads(meta.read_text("utf-8"))
    region["lights"]=[{"id":row["id"],"matrix":row["matrix"],"native":row["nativeData"]}
                      for row in scene["environments"] if row["type"]=="LayLight" and
                      math.dist(row["matrix"][12:15],center)<40]
    meta.write_text(json.dumps(region,ensure_ascii=False,separators=(",",":")),"utf-8")
    pack(cache,SQPACK,PROJECT,DOTNET,ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe",run,
         output_name="field",texture_limit=512)
    return {"room":key,"center":region["center"],"instances":len(region["instances"]),"lights":len(region["lights"]),
            "nativeLayout":BG+"/level/bg.lgb","nativeTerrain":BG+"/bgplate/terrain.tera","sourceInstanceId":source_id}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("room",choices=list(ROOMS)+["weather"])
    opts=p.parse_args()
    if opts.room=="weather":
        profile=daylight("chopper",SimpleNamespace(cache=ROOT,sqpack=SQPACK,dotnet=DOTNET,bridge=BRIDGE),owner_id=2)
        (ROOT/"environment.json").write_text(json.dumps({key:profile for key in ROOMS},ensure_ascii=False,indent=2),"utf-8")
    else:
        print(json.dumps(room(opts.room),ensure_ascii=False))
