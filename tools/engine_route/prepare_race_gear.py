"""Bind dungeon equipment and rigid weapons to the supported character rigs."""
import argparse
import json
from pathlib import Path
from prepare_mounts import ACTOR, ENGINE, PROJECT, SQPACK, Source, run, write_json
from prepare_player_races import CACHE, CLANS, native_materials
from prepare_quest_gear import GEAR, socket

FIELD_ITEMS={"item.3003","item.3005","item.3770.d9","item.4091","item.4421"}


def dungeon_wearables():
    items = set(FIELD_ITEMS)
    for path in (PROJECT / "config/dungeons").glob("*.json"):
        route = json.loads(path.read_text("utf-8"))
        items.update(f"item.{i}" for i in route.get("adventure", {}).get("nativeEquipment", []))
    return items


def prepare_row(src,row,rigid_only=False):
    race_cache=CACHE/str(row)
    identity=json.loads((race_cache/"manifest.json").read_text("utf-8"))
    code=identity["modelRaceCode"]
    race=int(code[1:])
    identity["clan"]=json.loads(CLANS.read_text("utf-8-sig"))["menus"][str(row)]
    target=GEAR/"races"/str(row)
    hats=src.est("extra_top")
    chain=[race]
    parent=race
    while parent in src.deformers():
        parent=src.deformers()[parent][0]
        if not parent:break
        chain.append(parent)
    original=json.loads((GEAR/"source-parts.json").read_text("utf-8"))
    base_manifest=json.loads((GEAR/"manifest.json").read_text("utf-8"))
    wearables = dungeon_wearables()
    parts=[]
    atch=src.read(f"chara/xls/attachoffset/{code}.atch")
    rigid={}
    for entry in original:
        key=entry["id"]
        if key not in base_manifest:continue
        if entry["slot"] in ("weapon","offhand"):
            family=Path(entry["native"]).stem[:5]
            typecode={"w0401":"2ax","w0601":"2bw","w0701":"stf","w0801":"2st","w0901":"rod","w1001":"2st","w1002":"2st"}.get(family)
            if entry["slot"]=="offhand":typecode="sld"
            if typecode:
                bound=socket(atch,typecode)
                bound["native_atch"]=f"chara/xls/attachoffset/{code}.atch"
                rigid[key]={**base_manifest[key],"sharedRigid":True,"attachment":bound}
                if entry.get("quiver"):
                    quiver=socket(atch,"qvr")
                    quiver["native_atch"]=bound["native_atch"]
                    rigid[key]["secondaryAttachment"]=quiver
        if rigid_only or key not in wearables or entry["slot"] in ("weapon","offhand"):continue
        first=entry["native"]
        native=src.select([first.replace("/model/c0101",f"/model/c{c:04}") for c in chain])
        model_race=int(Path(native).stem[1:5])
        part={**entry,**native_materials(src,identity,native,entry["materialVariant"],identity["clan"]["bodyOverrides"],(entry["stain"],0))}
        part.pop("partialSkeleton",None)
        part["deformers"]=src.pbd_chain(model_race,race)
        if entry["slot"]=="body":
            model=int(Path(native).stem[6:10])
            owner=race if hats.get((model,race)) else model_race
            if hats.get((model,owner)):part["partialSkeleton"]=str(src.rig(owner,"top",hats[(model,owner)])[1])
        parts.append(part)
    if rigid_only:
        current=json.loads((target/"manifest.json").read_text("utf-8"))
        write_json(target/"manifest.json",{**current,**rigid})
        return
    write_json(target/"source-parts.json",parts)
    run([next((ENGINE/"godot").glob("*console.exe")),"--headless","--log-file",target/"build.log","--path",ACTOR,
        "--script","build_quest_gear.gd","--",PROJECT,target,race_cache/"THM.scn"])
    results=json.loads((target/"scene-check.json").read_text())
    if results["failed"] or results["packed"]!=len(parts):raise ValueError(f"{row} wearable errors {results['failed']}")
    write_json(target/"manifest.json",{**results["items"],**rigid})
    print(f"Menu {row}: {len(parts)} skinned gear and {len(rigid)} sourced attachments",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows",nargs="+",type=int)
    parser.add_argument("--rigid-only",action="store_true",help="Refresh weapon bindings on existing armor manifests")
    args=parser.parse_args()
    src=Source(SQPACK)
    for row in args.rows:prepare_row(src,row,args.rigid_only)
