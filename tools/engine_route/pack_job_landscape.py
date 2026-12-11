"""Pack the native forest once so combat does not wait on repeated texture imports."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from PIL import Image
from prepare_town_district import pack_models, read_json


def pack(cache,sqpack,project,dotnet,godot,run,output_name="forest",texture_limit=768):
    models=cache/"models"
    region=read_json(cache/"region.json")
    catalog=read_json(models/"model-lookup.json")
    lookup={native:catalog[native] for native in {row["modelPath"] for row in region["instances"]}}
    bridge=project/"tools/engine_route/AssetBridge/bin/Release/net10.0/AssetBridge.dll"
    def audit(entry):
        native,data=entry
        folder=Path(data["model"]).parent
        if not (folder/"material-audit.json").exists():
            run([dotnet,bridge,sqpack,native,folder,"--material-audit"])
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(audit,lookup.items()))
    name="landscape.gltf"
    _,_,_,water=pack_models(lookup,region["instances"],models,name)
    gltf=read_json(models/name)
    textures=models/"landscape-images"
    textures.mkdir(exist_ok=True)
    for i,image in enumerate(gltf["images"] if texture_limit else []):
        src=models/image["uri"]
        dest=textures/f"{i:04}.png"
        with Image.open(src) as original:
            original.thumbnail((texture_limit,texture_limit),Image.Resampling.LANCZOS)
            original.save(dest,compress_level=2)
        image["uri"]=dest.relative_to(models).as_posix()
    (models/name).write_text(json.dumps(gltf,separators=(",",":")),"utf-8")
    indices={m["name"]:i for i,m in enumerate(gltf["materials"])}
    rivers={}
    for model in lookup.values():
        for row in model.get("rivers",[]):
            base=Path(model["model"]).parent.name
            rivers[row["material"]]={**row,"index":indices[row["material"]],"wave":base+"/"+row["wave"],"whitecap":base+"/"+row["whitecap"]}
    temporary=cache/(output_name+".build.scn")
    settings={"gltf":str(models/name),"rivers":list(rivers.values()),"water":water,"center":region["center"],
              "textureLimit":texture_limit,"uniqueModels":len(lookup),
              "output":str(temporary),"instanceCount":len(region["instances"]),"uniqueTextures":len(gltf["images"])}
    cfg=cache/(output_name+"-build.json")
    cfg.write_text(json.dumps(settings),"utf-8")
    run([godot,"--headless","--path",project/"src/Reimagined.Client","--log-file",cache/(output_name+"-build.log"),
         "--script",project/"tools/engine_route/pack_job_landscape.gd","--",cfg])
    temporary.replace(cache/(output_name+".scn"))
