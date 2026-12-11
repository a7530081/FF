"""Build a walkable slice from the actual town return marker to its native field exit."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
from prepare_job_trials import BRIDGE,CACHE,DOTNET,SCENE,parse
from prepare_town_district import floor_triangles,sample

SQPACK=Path("D:/Download/FINAL FANTASY XIV TC/game/sqpack")
CITIES={"limsa":(134,"sea_s1/twn/s1t2"),"uldah":(140,"wil_w1/twn/w1t1"),"gridania":(148,"fst_f1/twn/f1t1")}
PROJECT=Path(__file__).resolve().parents[2]

def read(p): return json.loads(p.read_text("utf-8-sig"))
def save(p,value): p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n","utf-8")

def prepare(city):
    zone,territory=CITIES[city]
    town=CACHE.parent/"towns"/city
    out=town/"travel"
    out.mkdir(exist_ok=True)
    source="bg/ffxiv/"+territory
    def layout(name,file):
        path=town/(file+".json")
        if not path.exists():
            done=subprocess.run([DOTNET,SCENE,SQPACK,source+"/level/"+name+".lgb",path],capture_output=True)
            if done.returncode not in (0,3): raise ValueError(done.stderr.decode(errors="replace"))
        return read(path)
    plan=layout("planmap","lower-planmap" if city=="limsa" else "npc-planmap")
    bg=layout("bg","lower-bg" if city=="limsa" else "bg-native")
    line=next(m for m in plan["markers"] if m["type"]=="ExitRange" and m["nativeData"]["TerritoryType"]==zone and m["nativeData"]["DestInstanceId"])
    spawn=next(m for m in plan["markers"] if m["id"].endswith("/"+str(line["nativeData"]["ReturnInstanceId"])))
    origin=np.array(spawn["position"])
    dest=np.array(line["position"])
    direction=(dest-origin)[[0,2]]
    length=float(np.linalg.norm(direction))
    direction=direction/length
    right=np.array([-direction[1],direction[0]])
    midpoint=(origin+dest)/2
    terrain_source=source+"/bgplate/terrain.tera"
    terrain=(out if city=="limsa" else town)/"terrain/native-lumina.mdl"
    if not terrain.exists(): subprocess.run([DOTNET,BRIDGE,SQPACK,terrain_source,terrain.parent,"--raw"],check=True)
    tiles=parse(terrain.read_bytes(),terrain_source)
    plates=[e for e in tiles["instances"] if max(abs(np.array(e["matrix"][12:15])[[0,2]]-midpoint[[0,2]]))<tiles["plateSize"]/2+31]
    props=[];seen=set()
    for e in bg["instances"]:
        key=e["modelPath"],tuple(round(v,4) for v in e["matrix"])
        if key in seen or e["festivalId"] or e["temporary"] or e["layer"].endswith("_") or not key[0].startswith("bg/ffxiv/"):continue
        seen.add(key)
        if math.dist(e["matrix"][12:15],midpoint)<38: props.append(e)
    selected=plates+props
    save(out/"gate.json",{"instances":selected})
    shards=[]
    if city!="gridania":
        plan_city=read(town/"npc-planmap.json")
        base=next(e for e in plan_city["instances"] if e["modelPath"].endswith("04a.mdl"))
        family=base["id"].rsplit("/",1)[0]+"/"
        shards=[e for e in plan_city["instances"] if e["id"].startswith(family)]
        save(out/"crystal.json",{"instances":shards})
    else:
        shards=[e for e in plan["instances"] if "/aet/" in e["modelPath"] and "01" in Path(e["modelPath"]).stem[-3:]]
    cache=out/"models"
    cache.mkdir(exist_ok=True)
    old={}
    for candidate in [town/"models/model-lookup.json",cache/"model-lookup.json"]:
        if candidate.exists(): old.update(read(candidate))
    active=selected+shards
    missing=[e for e in active if e["modelPath"] not in old or old[e["modelPath"]]["status"]!="converted"
             or not Path(old[e["modelPath"]]["model"]).is_file()]
    save(out/"missing.json",{"instances":missing})
    if missing:
        subprocess.run([sys.executable,Path(__file__).with_name("convert_scene_models.py"),out/"missing.json","--cache",cache,
            "--dotnet",DOTNET,"--bridge",BRIDGE,"--sqpack",SQPACK,"--limit",str(len(missing))],check=True)
        old.update(read(cache/"model-lookup.json"))
    lookup={e["modelPath"]:old[e["modelPath"]] for e in active}
    save(out/"model-lookup.json",lookup)
    triangles=floor_triangles(selected,lookup)
    heights=[]
    # Native floor under the inward return marker is the reference deck.
    for i in range(math.ceil(length)+2):
        row=[]
        for side in range(-2,3):
            x,z=origin[[0,2]]+direction*i+right*side
            y=sample(triangles,x,z,origin[1])
            row.append(round(float(y-origin[1]),4) if y is not None and abs(y-origin[1])<3.5 else None)
        heights.append(row)
    if any(h[2] is None for h in heights[:-1]):raise ValueError(f"{city} native path missing: {heights}")
    info={"town":city,"territoryId":zone,"gateSource":line["id"],"exitNative":line["position"],"returnSource":spawn["id"],
        "returnNative":spawn["position"],"gateLength":length,"directionXZ":direction.tolist(),"floor":heights,
        "gateModelCount":len(selected),"crystalSource":shards[0]["id"],"crystalNative":shards[0]["matrix"][12:15],
        "crystalParts":[e["modelPath"] for e in shards],"crystalInOriginalPlacement":city=="gridania"}
    save(out/"travel.json",info)
    return {k:v for k,v in info.items() if k!="floor"}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("city",choices=CITIES)
    args=parser.parse_args()
    print(prepare(args.city),flush=True)
