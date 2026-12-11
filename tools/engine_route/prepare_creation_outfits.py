"""Pack the four playable classes' TC CharaMakeClassEquip models for the creator wardrobe."""
import argparse
import json
import os
from pathlib import Path
import shutil
from PIL import Image
from prepare_archer import socket
from prepare_mounts import ACTOR, ENGINE, PROJECT, SQPACK, Source, run, write_json
from prepare_player_races import CACHE, CLANS, native_materials
from prepare_quest_gear import ARMOR

ROOT=PROJECT/"state/conversion-cache/creation/job-outfits"
WEAPONS={"THM":{"mainHand":"2st"},"CNJ":{"mainHand":"2st"},"MRD":{"mainHand":"2ax"},
         "ARC":{"mainHand":"2bw","offHand":"qvr"}}


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def rigid_weapon(details):
    destination=ROOT/"parts"/Path(details["nativeModel"]).stem
    bridge=PROJECT/"state/conversion-cache/towns/character-bridge-v2/AssetBridge.dll"
    target=destination/"model.gltf"
    if not target.is_file():
        run([ENGINE/"dotnet10/dotnet.exe",bridge,SQPACK,details["nativeModel"],destination,
             "--material-variant",str(details["materialVariant"]),"--weapon-attribute-mask",str(details["attributeMask"])])
    gltf=read(target)
    evidence=[]
    for material in gltf["materials"]:
        assert "baseColorTexture" in material["pbrMetallicRoughness"], (details["nativeModel"],material["name"])
        texture=gltf["textures"][material["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
        file=destination/gltf["images"][texture["source"]]["uri"]
        with Image.open(file) as image:
            bounds=image.convert("RGBA").getextrema()
        assert any(lo<hi for lo,hi in bounds[:3]), (details["nativeModel"],file)
        evidence.append({"sourceMaterial":material["name"],"colorMap":file.name,"rgbaRange":bounds,"alphaMode":material.get("alphaMode","OPAQUE")})
    write_json(PROJECT/"evidence/client/creation/job-outfits"/(destination.name+"-materials.json"),{
        "modelPath":details["nativeModel"],"materialVariant":details["materialVariant"],"attributeMask":details["attributeMask"],
        "materials":evidence})
    return {"model":str(target),"native":details["nativeModel"]}


def build(row, menus, clans, outfits):
    src=Source(SQPACK)
    identity=menus[row]
    code=identity["modelRaceCode"]
    race=int(code[1:])
    target=ROOT/"races"/str(row) if row else ROOT
    localrig=CACHE/str(row)/"THM.scn" if row else PROJECT/"state/conversion-cache/c0101/player-starter.scn"
    atch=src.read(f"chara/xls/attachoffset/{code}.atch")
    parts=[]
    rigid={}
    for outfit in outfits:
        job=outfit["job"]
        for native_slot,details in outfit["parts"].items():
            slot={"mainHand":"weapon","offHand":"offhand"}.get(native_slot,native_slot)
            id=f"preview.{job.lower()}.{slot}"
            sample=details["matchingItems"][0]
            common={"id":id,"sourceItemId":sample["itemId"],"slot":slot,"name":sample["name"],"occupiedSlots":[],
                    "sourceRow":outfit["sourceRowId"],"packedModel":details["packedModel"]}
            if slot in ("weapon","offhand"):
                bind=socket(atch,WEAPONS[job][native_slot])
                bind["native_atch"]=f"chara/xls/attachoffset/{code}.atch"
                rigid[id]={"slot":slot,"source":details["nativeModel"],"occupied":[],"sharedRigid":bool(row),"attachment":bind}
                if not row:
                    model=rigid_weapon(details)
                    parts.append({**model,**common,"bone":bind["bone"]})
                continue
            model=details["bodies"][code]
            native=model["nativeModel"]
            owner=int(model["nativeRaceCode"][1:])
            part=native_materials(src,identity,native,details["materialVariant"],clans[str(row)]["bodyOverrides"])
            _,(_,suffix,attribute)=ARMOR[slot]
            part.update(common,deformers=src.pbd_chain(owner,race),attribute_prefix="atr_"+attribute+"_",attribute_mask=details["attributeMask"])
            equip=details["equipmentId"]
            if slot in ("head","body"):
                table=src.est("extra_"+suffix)
                rig_race=race if table.get((equip,race)) else owner
                number=table.get((equip,rig_race))
                if number:part["partialSkeleton"]=str(src.rig(rig_race,suffix,number)[1])
            if slot=="head":
                flags=src.eqp(equip)
                part["hideHair"]=bool(flags>>42&1 and not flags>>43&1)
            parts.append(part)
    write_json(target/"source-parts.json",parts)
    run([next((ENGINE/"godot").glob("*console.exe")),"--headless","--log-file",target/"build.log","--path",ACTOR,
         "--script","build_quest_gear.gd","--",PROJECT,target,localrig])
    result=read(target/"scene-check.json")
    if result["failed"] or len(parts)!=result["packed"]:
        raise ValueError((row,result["failed"]))
    write_json(target/"manifest.json",{**result["items"],**rigid})
    print("Creator wardrobe",row,code,len(result["items"]),"packed",flush=True)


def reuse(row, other):
    target=ROOT/"races"/str(row)
    old=ROOT/"races"/str(other)
    result=read(old/"manifest.json")
    dest=target/"scenes"
    dest.mkdir(parents=True,exist_ok=True)
    for key,part in result.items():
        if part.get("sharedRigid"):continue
        original=old/"scenes"/(key+".scn")
        final=dest/original.name
        if final.is_file() and final.samefile(original):continue
        tmp=dest/(original.name+f".{os.getpid()}.tmp")
        try:os.link(original,tmp)
        except OSError:shutil.copyfile(original,tmp)
        tmp.replace(final)
    write_json(target/"manifest.json",result)
    write_json(target/"scene-check.json",{"sharedNativeModelAndRigMenu":other,"packed":len(result),"failed":{}})
    print("Identical TC outfit rig and material bindings",row,"=",other,flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows",nargs="*",type=int)
    args=parser.parse_args()
    menus=read(PROJECT/"config/characters/appearance.json")["identities"]
    clans=read(CLANS)["menus"]
    outfits=[o for o in read(PROJECT/"config/characters/job-preview-outfits.json")["outfits"] if o["job"] in WEAPONS]
    for row in (args.rows or range(len(menus))):
        other=next((m["sourceMenuId"] for m in menus[:row] if m["sourceMenuId"] and
                    m["modelRaceCode"]==menus[row]["modelRaceCode"] and
                    clans[str(m["sourceMenuId"])]["bodyOverrides"]==clans[str(row)]["bodyOverrides"]),None)
        if other is not None and (ROOT/"races"/str(other)/"manifest.json").is_file():
            reuse(row,other)
        else:
            build(row,menus,clans,outfits)


if __name__=="__main__":
    main()
