"""Add all selectable TC character-creation hair parts without rebuilding character or weapon scenes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import numpy as np
from prepare_mounts import ACTOR, ENGINE, PROJECT, SQPACK, TABLES, Source, read_sheet, run, write_json
from prepare_player_races import CACHE, CLANS, INDEX, hair_materials, shape


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def bind_miqote_fringe(part):
    """Recover the weights of 33 unbound fringe vertices from adjacent strands in this same native MDL."""
    folder=Path(part["model"]).parent
    raw=read(folder/"skin-data.json")
    mesh=read(folder/"model.gltf")
    buffer=(folder/mesh["buffers"][0]["uri"]).read_bytes()
    valid,broken=[],[]
    for surface in raw["parts"]:
        primitive=mesh["meshes"][0]["primitives"][surface["primitive"]]
        acc=mesh["accessors"][primitive["attributes"]["POSITION"]]
        block=mesh["bufferViews"][acc["bufferView"]]
        positions=np.ndarray((acc["count"],3),"<f4",buffer,offset=block.get("byteOffset",0)+acc.get("byteOffset",0),
                             strides=(block.get("byteStride",12),4))
        for i,pos in enumerate(positions):
            begin=i*8
            names=[surface["bones"][n] for n in surface["joints"][begin:begin+8]]
            weights=surface["weights"][begin:begin+8]
            if any(w>0 and bone=="skeleton" for bone,w in zip(names,weights)):broken.append((pos,surface,begin))
            else:valid.append((pos,names,weights))
    if len(broken)!=33:raise ValueError("Unexpected c0801 hair 123 vertex bindings")
    coords=np.array([v[0] for v in valid])
    maximum=0.0
    for pos,surface,begin in broken:
        distances=np.linalg.norm(coords-pos,axis=1)
        index=int(np.argmin(distances))
        maximum=max(maximum,float(distances[index]))
        _,names,weights=valid[index]
        for n,(bone,weight) in enumerate(zip(names,weights)):
            if weight and bone not in surface["bones"]:surface["bones"].append(bone)
            surface["joints"][begin+n]=surface["bones"].index(bone) if weight else 0
            surface["weights"][begin+n]=weight
    if maximum>.037:raise ValueError("Miqo'te fringe exceeded the verified 3.7 cm reconstruction radius")
    target=folder/"creator-hair-123-skin.json"
    write_json(target,raw)
    part.update(skin=str(target),bindingRepair={"nativeMissing":"skeleton","vertices":len(broken),
        "method":"Nearest original vertex with valid bones in the same native hairstyle","maxDistance":maximum})


def expand(src,menu,customize,clans):
    row=menu["sourceMenuId"]
    menu={**menu,"clan":clans[str(row)]}
    group=CACHE/str(row)
    local=group/"appearance" if row else CACHE.parent/"appearance"
    rig=group/"THM.scn" if row else PROJECT/"state/conversion-cache/c0101/player-starter.scn"
    manifest=read(group/"manifest.json") if row else {}
    inventory=read(local/"manifest.json")
    prior={r["id"]:r for r in read(local/"source-parts.json")}
    hair_ids=[]
    required={}
    for h in menu["hairs"]:
        native=customize.rows[h["rowId"]]
        if native["Column6"] or native["Column2"] or native["Column3"]:continue
        hair_ids.append(h["id"])
        if h["requiredFaceId"]:required[str(h["id"])]=h["requiredFaceId"]
    if len(hair_ids)!=len(set(hair_ids)):raise ValueError(f"duplicate hair choice {row}")
    face_ids=[choice["id"] for choice in menu["faces"]]
    if not set(required.values())<=set(face_ids):raise ValueError(f"Invalid face restriction on menu {row}")
    missing=[]
    for kind,ids in [("face",face_ids),("hair",hair_ids)]:
        for id in ids:
            key=f"{kind}-{id}"
            if key not in prior:prior[key]=shape(src,menu,kind,id)
            if menu["modelRaceCode"]=="c0801" and key=="hair-123" and not prior[key].get("bindingRepair"):
                bind_miqote_fringe(prior[key])
            if key not in inventory or not (local/(key+".scn")).is_file():missing.append(prior[key])
    if missing:
        scratch=local/"incremental"
        source=scratch/"pending.json"
        result=scratch/"built.json"
        write_json(source,missing)
        run([next((ENGINE/"godot").glob("*console.exe")),"--headless","--log-file",scratch/"build.log","--path",ACTOR,
            "--script","build_player_appearance.gd","--",PROJECT,local,rig,source,result])
        packed=read(result)
        if set(packed)!={r["id"] for r in missing}:raise ValueError(f"Incomplete packed hairstyles for {row}")
        inventory.update(packed)
    write_json(local/"source-parts.json",list(prior.values()))
    write_json(local/"hair-materials.json",hair_materials(src,list(prior.values())))
    write_json(local/"manifest.json",inventory)
    proposed={"faceIds":face_ids,"hairIds":hair_ids,"requiredFaces":required}
    if row:
        manifest.update(proposed,appearance=inventory)
        write_json(group/"manifest.json",manifest)
    write_json(local/"converted-options.json",proposed)
    print(f"Menu {row}: {len(hair_ids)} original hairstyles, {len(missing)} new shapes",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows",nargs="*",type=int)
    parser.add_argument("--workers",type=int,default=3)
    args=parser.parse_args()
    menus=read(INDEX)["menus"]
    clans=read(CLANS)["menus"]
    customize=read_sheet(TABLES,"CharaMakeCustomize",row_ids={h["rowId"] for m in menus for h in m["hairs"]})
    groups={}
    for m in menus:
        if not args.rows or m["sourceMenuId"] in args.rows:groups.setdefault(m["modelRaceCode"],[]).append(m)
    def work(batch):
        src=Source(SQPACK)
        for m in batch:expand(src,m,customize,clans)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(work,groups.values()))


if __name__=="__main__":main()
