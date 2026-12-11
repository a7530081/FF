"""Prepare only the rewarded TC models wearable by the implemented combat classes."""
import argparse
import json
import struct
import subprocess
from pathlib import Path
from prepare_town_npcs import ENGINE, PROJECT, SLOTS, Source, write_json


GEAR = PROJECT/"state/conversion-cache/quest-gear"
ARMOR = dict(zip(("head","body","hands","legs","boots"),enumerate(SLOTS)))
JEWELRY = {"ears":(0,"ear","ev"),"neck":(1,"nek","nv"),"wrists":(2,"wrs","wv"),"ring":(3,"rir","rv")}
PLAYABLE = {"CNJ","WHM","THM","BLM","MRD","WAR","ARC","BRD"}


def socket(raw, name):
    count, states = struct.unpack_from("<HH", raw)
    codes = [raw[4+i*4:7+i*4][::-1].decode("ascii") for i in range(count)]
    pos = 4+count*4+32+codes.index(name)*states*32
    bone_pos, scale, *transform = struct.unpack_from("<I7f",raw,pos)
    bone = raw[bone_pos:raw.index(b"\0",bone_pos)].decode("ascii")
    return {"bone":bone,"scale":scale,"offset":transform[:3],"rotation_rad":transform[3:],
            "native_atch":"chara/xls/attachoffset/c0101.atch","entry":name,"state":0}


def bow_arrow(part):
    model=Path(part["model"])
    gltf=json.loads(model.read_text("utf-8"))
    skin=json.loads((model.parent/"skin-data.json").read_text("utf-8"))
    primitives=gltf["meshes"][0]["primitives"]
    arrow,=[p for p in skin["parts"] if "atr_arrow" in p["nativeAttributes"]]
    arrow_index=arrow["primitive"]
    arrow_mesh={"primitives":[primitives[arrow_index]]}
    bow_mesh={"primitives":[p for i,p in enumerate(primitives) if i!=arrow_index]}
    gltf.update(meshes=[bow_mesh,arrow_mesh],nodes=[{"name":"Bow","mesh":0},{"name":"NockedArrow","mesh":1}],
                scenes=[{"nodes":[0,1]}])
    assembly=model.with_name("bow-and-arrow.gltf")
    write_json(assembly,gltf)
    gltf.update(meshes=[arrow_mesh],nodes=[{"name":"Arrow","mesh":0}],scenes=[{"nodes":[0]}])
    projectile=model.with_name("arrow.gltf")
    write_json(projectile,gltf)
    part.update(model=str(assembly),arrow={"model":str(projectile),"attribute":"atr_arrow","primitive":arrow_index,
        "material":gltf["materials"][primitives[arrow_index]["material"]]["name"],"vertices":arrow["vertices"]})


def weapon(source, model):
    weapon, body, variant = ((model>>shift)&0xffff for shift in (0,16,32))
    base = f"chara/weapon/w{weapon:04}/obj/body/b{body:04}"
    imc = source.read(f"{base}/b{body:04}.imc")
    count, mask = struct.unpack_from("<HH",imc)
    if mask != 1 or variant>count: raise ValueError(f"Invalid weapon variant {variant} in {base}")
    material, _, attrs, _, _ = struct.unpack_from("<BBHBB",imc,4+variant*6)
    native = f"{base}/model/w{weapon:04}b{body:04}.mdl"
    dest = GEAR/"parts"/f"w{weapon:04}b{body:04}-v{variant:04}"
    if not (dest/"evidence.json").exists():
        bridge = ENGINE/"cane-bridge/AssetBridge.dll"
        subprocess.run([str(ENGINE/"dotnet10/dotnet.exe"),str(bridge),str(source.sqpack),native,str(dest),
            "--material-variant",str(max(1,material)),"--weapon-attribute-mask",str(attrs&1023)],
            cwd=bridge.parent,check=True,stdout=subprocess.DEVNULL)
    return {"model":str(dest/"model.gltf"),"native":native,"sourceImcVariant":variant,"materialVariant":material}


def prepare(source,item):
    value, slot = int(item["modelMain"]),item["slot"]
    part = {"id":item["id"],"slot":slot,"sourceItemId":item["sourceItemId"],"name":item["name"],
            "occupiedSlots":item["occupiedSlots"],"stain":item["stain"]}
    if slot in ("weapon","offhand"):
        part.update(weapon(source,value))
        part["bone"] = "n_buki_r" if slot=="weapon" else "n_buki_l"
        if slot == "weapon" and "ARC" in item["allowedJobs"] and item.get("modelSub") not in (None, "0", 0):
            bow_arrow(part)
            atch = source.read("chara/xls/attachoffset/c0101.atch")
            part["attachment"] = socket(atch, "2bw")
            part["bone"] = part["attachment"]["bone"]
            part["quiver"] = weapon(source, int(item["modelSub"]))
            part["secondaryAttachment"] = socket(atch, "qvr")
        return part
    model, variant = value&0xffff,(value>>16)&0xff
    accessory = slot in JEWELRY
    if accessory:
        index,suffix,attr = JEWELRY[slot]
        family,tag = "accessory","a"
    else:
        index,(_,suffix,attr) = ARMOR[slot]
        family,tag = "equipment","e"
    native = source.select([f"chara/{family}/{tag}{model:04}/model/c0101{tag}{model:04}_{suffix}.mdl"])
    material, attrs = source.material(model,index,variant,accessory)
    original = source.geometry(native,material,(item["stain"],0))
    part.update(original,attribute_prefix=f"atr_{attr}_",attribute_mask=attrs,
        sourceImcVariant=variant,materialVariant=material)
    if suffix in ("met","top"):
        skeleton=source.est("extra_"+suffix).get((model,101))
        if skeleton:
            _,partial=source.rig(101,suffix,skeleton)
            part["partialSkeleton"]=str(partial)
    if slot=="head":
        flags=source.eqp(model)
        part["hideHair"]=bool(flags>>42&1 and not flags>>43&1)
    return part


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sqpack",default="D:/Download/FINAL FANTASY XIV TC/game/sqpack",type=Path)
    parser.add_argument("--icons-only",action="store_true")
    args=parser.parse_args()
    data=json.loads((PROJECT/"data/jobs/quest-rewards.json").read_text("utf-8"))
    icons=sorted({i["iconId"] for i in data["nativeItems"] if i["iconId"]})
    requests=[{"nativePath":f"ui/icon/{i//1000*1000:06d}/{i:06d}.tex","filename":f"{i:06d}.png"} for i in icons]
    write_json(GEAR/"icon-requests.json",requests)
    bridge=ENGINE/"cane-bridge/AssetBridge.dll"
    subprocess.run([str(ENGINE/"dotnet10/dotnet.exe"),str(bridge),str(args.sqpack),str(GEAR/"icon-requests.json"),
                    str(GEAR/"icons"),"--texture-batch"],cwd=bridge.parent,check=True)
    if args.icons_only: return
    source=Source(args.sqpack)
    parts=[]
    failures=[]
    for item in sorted(data["nativeItems"],key=lambda i:(i["slot"]!="weapon",i["requiredLevel"],i["id"])):
        if not item["collectible"] or not PLAYABLE.intersection(item["allowedJobs"]): continue
        try: parts.append(prepare(source,item))
        except (ValueError,RuntimeError,subprocess.CalledProcessError) as error:
            failures.append({"id":item["id"],"error":str(error)})
        if len(parts)%10==0: write_json(GEAR/"source-parts.json",parts)
    write_json(GEAR/"source-parts.json",parts)
    write_json(PROJECT/"evidence/jobs/quest-gear-conversion.json",{"prepared":len(parts),"missing":failures,
        "sources":[{k:p[k] for k in ("id","sourceItemId","slot","native","sourceImcVariant","materialVariant","stain")} for p in parts]})
    print(f"Prepared {len(parts)} source model variants. Missing {len(failures)}.",flush=True)


if __name__=="__main__":
    main()
