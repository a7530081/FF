"""Build each playable creation identity from its TC menu, Race equipment and native body rig."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from prepare_archer import socket
from prepare_mounts import ACTOR, DOTNET, ENGINE, PROJECT, SQPACK, TABLES, Source, read_sheet, run, write_json
from prepare_player_motions import JOBS, player_motions
from prepare_starter_weapon import value_from_column
from prepare_town_npcs import SLOTS
from npc_surfaces import shader_parameters

CACHE=PROJECT/"state/conversion-cache/creation/races"
INDEX=PROJECT/"evidence/client/creation/tc-creation-identities.json"
CLANS=PROJECT/"evidence/client/creation/tc-clan-materials.json"


def native_materials(src,menu,native,variant,overrides,stains=(0,0)):
    base=src.geometry(native,variant,stains)
    if not overrides:return base
    mats=json.loads(Path(base["model"]).read_text("utf-8-sig"))["materials"]
    selected={Path(m["name"]).name:overrides[Path(m["name"]).name] for m in mats if Path(m["name"]).name in overrides}
    if not selected:return base
    signature=hashlib.sha256(json.dumps(selected,sort_keys=True).encode()).hexdigest()[:12]
    part=CACHE/str(menu["sourceMenuId"])/"materials"/f"{Path(native).stem}-v{variant}-d{stains[0]}-{stains[1]}-{signature}"
    if not (part/"evidence.json").is_file():
        bridge=CACHE.parent/"race-material-bridge/AssetBridge.dll"
        if not bridge.is_file():
            subprocess.run([DOTNET,"build",PROJECT/"tools/engine_route/AssetBridge/AssetBridge.csproj","-c","Release",
                "--no-restore","-o",bridge.parent],cwd=PROJECT,check=True,
                env={**os.environ,"DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "false", "DOTNET_CLI_HOME":str(PROJECT/"state/test-work/dotnet-cli")})
        write_json(part/"clan-overrides.json",selected)
        stain_args=["--stains",str(stains[0]),str(stains[1])] if any(stains) else []
        subprocess.run([DOTNET,bridge,SQPACK,native,part,"--material-variant",str(variant),"--neutral-hair",*stain_args,
            "--material-overrides",part/"clan-overrides.json"],cwd=bridge.parent,check=True,stdout=subprocess.DEVNULL)
    rendered=json.loads((part/"model.gltf").read_text("utf-8-sig"))
    realized={m["name"] for m in rendered["materials"]}
    if not set(selected.values())<=realized:raise ValueError(f"Missing clan-specific material: {selected} versus {realized}")
    return {"native":native,"model":str(part/"model.gltf"),"skin":str(part/"skin-data.json"),"clanMaterialOverrides":selected}


def model_path(code,kind,idx):
    tag,suffix={"face":("f","fac"),"hair":("h","hir"),"tail":("t","til"),"zear":("z","zer")}[kind]
    return f"chara/human/{code}/obj/{kind}/{tag}{idx:04}/model/{code}{tag}{idx:04}_{suffix}.mdl"


def shape(src,menu,kind,option):
    code=menu["modelRaceCode"]
    race=int(code[1:])
    mapping=menu["clan"]["faces"][str(option)] if kind=="face" else {}
    model=mapping.get("meshId",option)
    native=src.select([mapping.get("meshPath",model_path(code,kind,model))])
    part=native_materials(src,menu,native,1,mapping.get("materialOverrides",{}))
    number=src.est(kind+"skeletontemplate").get((mapping.get("templateFaceId",model),race))
    # Some short hairstyles use template 1 without an external skeleton asset.
    # NativeActorBuilder still requires every weighted joint to exist on the rig.
    tag = "h" if kind == "hair" else "f"
    external = f"chara/human/{code}/skeleton/{kind}/{tag}{number or 0:04}/skl_{code}{tag}{number or 0:04}.sklb"
    if number and (number != 1 or src.packed(external) is not None):
        path,fbx=src.rig(race,kind,number)
        part.update(partialSkeleton=str(fbx),nativeSkeleton=path,template=number)
    part.update(id=f"{kind}-{option}",kind=kind,option=option,sourceItemId=option,
                nativeModelNumber=model,modelSha256=hashlib.sha256(src.read(native)).hexdigest())
    if kind=="face":part.update(attribute_prefix="atr_fv_",attribute_mask=0)
    if kind=="hair":part["colors"]={"hair":"#423627"}
    return part


def armor(src,menu):
    race=int(menu["modelRaceCode"][1:])
    gear=read_sheet(TABLES,"Race",row_ids={menu["raceId"]}).rows[menu["raceId"]]
    ids={key:gear["Column"+str(col+menu["gender"])] for key,col in [("Body",2),("Hands",4),("Legs",6),("Feet",8)]}
    items=read_sheet(TABLES,"Item",row_ids=set(ids.values()))
    result=[]
    for slot,(key,abbr,attr) in enumerate(SLOTS):
        if key not in ids:continue
        item=ids[key]
        value=value_from_column(items,item,47)
        equip,variant=value&0xffff,(value>>16)&255
        candidates=[race]
        parent=race
        while parent in src.deformers():
            parent=src.deformers()[parent][0]
            if not parent:break
            candidates.append(parent)
        native=src.select([f"chara/equipment/e{equip:04}/model/c{c:04}e{equip:04}_{abbr}.mdl" for c in candidates])
        owner=int(Path(native).stem[1:5])
        material,mask=src.material(equip,slot,variant)
        part=native_materials(src,menu,native,material,menu["clan"]["bodyOverrides"])
        part.update(sourceItemId=item,itemName=items.rows[item]["Column0"],attribute_prefix=f"atr_{attr}_",attribute_mask=mask,
                    slot=key,itemModelMain=hex(value),itemVariant=variant,materialVariant=material,deformers=src.pbd_chain(owner,race))
        if abbr=="top":
            sk=src.est("extra_top").get((equip,race)) or src.est("extra_top").get((equip,owner))
            if sk:part["partialSkeleton"]=str(src.rig(race if src.est("extra_top").get((equip,race)) else owner,"top",sk)[1])
        result.append(part)
    return result


def anatomy(src,menu):
    code=menu["modelRaceCode"]
    kinds=[]
    if menu["raceId"] in [4,6,7]:kinds.append("tail")
    if menu["raceId"]==8:kinds.append("zear")
    return [native_materials(src,menu,src.select([model_path(code,k,1)]),1,menu["clan"]["anatomyOverrides"]) for k in kinds]


def hair_materials(src,parts):
    materials={}
    for part in parts:
        if part["kind"]!="hair":continue
        folder=Path(part["model"]).parent
        deps=json.loads((folder/"evidence.json").read_text("utf-8-sig"))["dependencies"]
        textures={}
        for d in deps:
            path=d.get("path","")
            if path.endswith(".tex"):textures[path.rsplit("_",1)[-1]]=d
            if not path.endswith(".mtrl"):continue
            if d.get("shader")=="hair.shpk":
                normal=textures.get("norm.tex",textures.get("n.tex"))
                mask=textures.get("mask.tex",textures.get("s.tex"))
                if normal and mask:
                    keys,params=shader_parameters(src.read(path))
                    materials[Path(path).stem]={"material":path,"normal":(folder/normal["converted"]).relative_to(PROJECT).as_posix(),
                        "mask":(folder/mask["converted"]).relative_to(PROJECT).as_posix(),"sourceNormal":normal["path"],
                        "sourceMask":mask["path"],"supportsHighlights":keys.get(0x24826489)!=0x6E5B8F10,"alphaThreshold":params[0x29AC0223][0],"diffuseMultiplier":list(params[0x2C2A34DD][:3])}
            textures={}
    return materials


def build(src,menu,face_count,hair_count):
    code=menu["modelRaceCode"]
    race=int(code[1:])
    row=menu["sourceMenuId"]
    menu={**menu,"clan":json.loads(CLANS.read_text("utf-8-sig"))["menus"][str(row)]}
    dest=CACHE/str(row)
    options={"face":[o["id"] for o in menu["faces"][:face_count]]}
    eligible=[h for h in menu["hairs"] if not h["requiredFaceId"] or h["requiredFaceId"] in options["face"]]
    picked=eligible[:hair_count]
    for face in options["face"]:
        if not any(h["requiredFaceId"] in [0,face] for h in picked):
            picked.append(next(h for h in eligible if h["requiredFaceId"] in [0,face]))
    options["hair"]=[h["id"] for h in picked]
    parts={k:[shape(src,menu,k,n) for n in options[k]] for k in options}
    skins=parts["face"]+parts["hair"]
    write_json(dest/"appearance/source-parts.json",skins)
    write_json(dest/"appearance/hair-materials.json",hair_materials(src,skins))
    body=armor(src,menu)+anatomy(src,menu)
    outfit=[parts["face"][0],parts["hair"][0],*body]
    defaults={kind:values[0] for kind,values in options.items()}
    names={kind:Path(parts[kind][0]["native"]).stem for kind in options}
    atch=src.read(f"chara/xls/attachoffset/{code}.atch")
    shared=PROJECT/"state/conversion-cache/c0101"
    scenes={}
    godot=next((ENGINE/"godot").glob("*console.exe"))
    for job,name in JOBS.items():
        previous=json.loads((shared/f"source-config-{name}.json").read_text("utf-8"))
        attachments=[]
        for attachment in previous["attachments"]:
            family=attachment.get("entry") or {"MRD":"2ax","THM":"rod","CNJ":"2st"}[job]
            offset=socket(atch,family)
            offset["native_atch"]=f"chara/xls/attachoffset/{code}.atch"
            attachments.append({**attachment,**offset})
        manifest={**previous.get("npc_manifest",{}),"character_menu_id":row,"race_model":code,"shape_nodes":names,
            "shape_defaults":defaults,"shape_options":options,"native_base_rig":f"chara/human/{code}/skeleton/base/b0001/skl_{code}b0001.sklb"}
        appearance_items={part["slot"].lower():part["sourceItemId"] for part in body if "slot" in part}
        appearance_items["main_hand"]=previous["appearance_items"]["main_hand"]
        config={**player_motions(src,race,job),"npc_manifest":manifest,"parts":outfit,"appearance_items":appearance_items,
                "partial_skeletons":list(dict.fromkeys(p["partialSkeleton"] for p in outfit if "partialSkeleton" in p)),
                "attachments":attachments}
        recipe=dest/f"{job}.recipe.json"
        write_json(recipe,config)
        scene=dest/f"{job}.scn"
        run([godot,"--headless","--log-file",dest/f"{job}.log","--path",ACTOR,"--script","build_actor.gd",
             "--",recipe,scene,dest/f"{job}.build.json"])
        if not scene.is_file():raise ValueError(f"Missing {job} output")
        scenes[job]=scene.name
    run([godot,"--headless","--log-file",dest/"appearance/build.log","--path",ACTOR,"--script",
        "build_player_appearance.gd","--",PROJECT,dest/"appearance",dest/"THM.scn"])
    geometries=json.loads((dest/"appearance/manifest.json").read_text())
    report={"sourceMenuId":row,"modelRaceCode":code,"raceId":menu["raceId"],"tribeId":menu["tribeId"],"gender":menu["gender"],
        "faceIds":options["face"],"hairIds":options["hair"],"defaultFaceId":defaults["face"],"defaultHairId":defaults["hair"],
        "requiredFaces":{str(h["id"]):h["requiredFaceId"] for h in picked if h["requiredFaceId"]},
        "scenes":scenes,"shapeNodes":names,"appearance":geometries,"armor":body,
        "sourceClanMaterials":"evidence/client/creation/tc-clan-materials.json",
        "faceMaterialOverrides":{p["id"]:p["clanMaterialOverrides"] for p in skins if "clanMaterialOverrides" in p}}
    write_json(dest/"manifest.json",report)
    print(f"{row}: {code} {len(scenes)} job scenes, {len(geometries)} appearance models",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--row",type=int,required=True)
    parser.add_argument("--faces",type=int,default=3)
    parser.add_argument("--hairs",type=int,default=4)
    args=parser.parse_args()
    menus=json.loads(INDEX.read_text(encoding="utf-8"))["menus"]
    build(Source(SQPACK),next(m for m in menus if m["sourceMenuId"]==args.row),args.faces,args.hairs)
