"""Recover the Mage's Ballad artwork from the TC Song Gauge widget."""
import json
from pathlib import Path
import subprocess
from PIL import Image
from prepare_target_hud import PROJECT, ENGINE, SQPACK
from prepare_mounts import write_json

def main():
    dest=PROJECT/"state/conversion-cache/ui/brd"
    source="ui/uld/jobhudbrd0.uld"
    subprocess.run([ENGINE/"dotnet10/dotnet.exe",ENGINE/"cane-bridge/AssetBridge.dll",SQPACK,source,dest,"--uld"],check=True)
    layout=json.loads((dest/"jobhudbrd0-layout.json").read_text("utf-8-sig"))
    nodes={n["NodeId"]:n for n in layout["widgets"]["Nodes"]}
    parts={p["Id"]:p["Parts"] for p in layout["parts"]}
    atlas={a["Id"]:a for a in layout["atlas"]}
    info={"nativePath":source,"sha256":layout["sourceSha256"],"parts":{}}
    for name,node_id in {"lyre":75,"ornament":76,"staff":73,"duration":71}.items():
        node=nodes[node_id]["Node"]
        part=parts[node["PartListId"]][node["PartId"]]
        tex=atlas[part["TextureId"]]
        x,y,w,h=[part[k] for k in ("U","V","W","H")]
        with Image.open(dest/Path(tex["path"]).name) as image:
            image.crop((x,y,x+w,y+h)).save(dest/(name+".png"))
        info["parts"][name]=dict(nodeId=node_id,partId=node["PartId"],partListId=node["PartListId"],
            nativePath=tex["nativePath"],sha256=tex["sha256"],rect=[x,y,w,h])
    write_json(PROJECT/"evidence/client/bard/gauge-source.json",info)

if __name__=="__main__": main()
