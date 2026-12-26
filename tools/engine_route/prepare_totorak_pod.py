"""Resolve the TC Toto-Rak pod through its BNpc, shared group, model and materials."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

from prepare_mounts import DOTNET, PROJECT, SQPACK, TABLES, read_sheet, write_json


def main():
    cache = PROJECT / "state/conversion-cache/totorak-gimmicks"
    pod = cache/"pod"
    pod.mkdir(parents=True,exist_ok=True)
    ids = {"BNpcName":437,"BNpcBase":572,"ModelChara":486,"ExportedSG":1786}
    tables = {key:read_sheet(TABLES,key,row_ids={row}) for key,row in ids.items()}
    rows = {key:sheet.rows[ids[key]] for key,sheet in tables.items()}
    if rows["BNpcBase"]["Column3"] != ids["ModelChara"] or rows["ModelChara"]["Column5"]!=4:
        raise ValueError("Expected the pod's native shared-group model")
    if rows["ModelChara"]["Column3"]!=ids["ExportedSG"]: raise ValueError("Unexpected ExportedSG row")
    sgb = rows["ExportedSG"]["Column0"]
    env = {**os.environ,"DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "false", "DOTNET_CLI_HOME":str(PROJECT/"state/test-work/dotnet-cli"),"DOTNET_CLI_TELEMETRY_OPTOUT":"1","DOTNET_NOLOGO":"1"}
    layout_tool = cache/"layout-tool"
    subprocess.run([DOTNET,"build","tools/scene_bridge","-c","Release","--no-restore","-o",layout_tool],cwd=PROJECT,env=env,check=True)
    subprocess.run([DOTNET,layout_tool/"SceneBridge.dll",SQPACK,sgb,pod/"layout.json"],check=True)
    layout = json.loads((pod/"layout.json").read_text("utf-8-sig"))
    instance, = layout["instances"]
    if layout["errors"] or instance["matrix"] != [1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]:
        raise ValueError("Expected one pod model at the shared group's origin")
    mdl=instance["modelPath"]
    dest=pod/"model"
    bridge=PROJECT/"tools/engine_route/AssetBridge/bin/Release/net10.0/AssetBridge.dll"
    subprocess.run([DOTNET,bridge,SQPACK,mdl,dest],check=True,stdout=subprocess.DEVNULL)
    exported=json.loads((dest/"evidence.json").read_text("utf-8-sig"))
    gltf=json.loads((dest/"model.gltf").read_text("utf-8-sig"))
    write_json(cache/"enemies.json",{mdl:{"model":str(dest/"model.gltf")}})
    write_json(PROJECT/"evidence/enemy-motion/fleshy-pod-source.json",{
        "rows":ids,"name":rows["BNpcName"]["Column0"],"modelScale":rows["BNpcBase"]["Column0"],
        "shapeReference":"https://github.com/awgil/ffxiv_bossmod/blob/master/BossMod.Modules/RealmReborn/Dungeon/D05Totorak/D053Graffias.cs",
        "tables":{k:s.sources for k,s in tables.items()},"sharedGroup":sgb,"source":layout["sources"][sgb],
        "instance":instance,"model":mdl,"modelSha256":hashlib.sha256((dest/"native-lumina.mdl").read_bytes()).hexdigest(),
        "meshCount":exported["mainMeshes"],"vertices":exported["vertices"],"triangles":exported["triangles"],
        "sourceMaterials":[m["name"] for m in gltf["materials"]],"textureDependencies":exported["dependencies"],
        "scope":"Single identity-transform model. The shared-group BG visibility bit is clear in the base SGB. The authored encounter determines when the dynamic pod appears and disappears. Source-independent timers remain approximate."})


if __name__ == "__main__": main()
