"""Extract the installed PartyList ULD row background and HP/MP meter parts."""
import json
from pathlib import Path
import subprocess
from PIL import Image
from prepare_target_hud import PROJECT,ENGINE,SQPACK
from prepare_mounts import write_json


def main():
    folder=PROJECT/"state/conversion-cache/ui/party"
    native="ui/uld/partylist.uld"
    subprocess.run([ENGINE/"dotnet10/dotnet.exe",ENGINE/"cane-bridge/AssetBridge.dll",SQPACK,native,folder,"--uld"],check=True)
    data=json.loads((folder/"partylist-layout.json").read_text("utf-8-sig"))
    widget=data["widgets"]
    components={c["Id"]:c for c in data["components"]}
    def node(tree,id):
        return next(n for n in tree["Nodes"] if n["NodeId"]==id)
    first,second=node(widget,10),node(widget,11)
    out={"nativePath":native,"sourceSha256":data["sourceSha256"],"widgetOrigin":[widget["X"],widget["Y"]],
         "rowStep":second["Y"]-first["Y"],"jobIcons":"evidence/client/creation/job-icons.json","parts":{}}
    for key,tree,index in [("background",widget,20),("gauge",components[1001],12),("fill",components[1001],11)]:
        source=node(tree,index)["Node"]
        rect=next(g for g in data["parts"] if g["Id"]==source["PartListId"])["Parts"][source["PartId"]]
        atlas=next(s for s in data["atlas"] if s["Id"]==rect["TextureId"])
        x,y,w,h=[rect[k] for k in ("U","V","W","H")]
        with Image.open(folder/Path(atlas["path"]).name) as image:
            image.crop((x,y,x+w,y+h)).save(folder/(key+".png"))
        out["parts"][key]={"sourceTexture":atlas["nativePath"],"sha256":atlas["sha256"],"layout":tree["Id"],"node":index,"partList":source["PartListId"],"index":source["PartId"],"rect":[x,y,w,h]}
    write_json(folder/"manifest.json",out)
    write_json(PROJECT/"evidence/client/controls/party-source.json",out)


if __name__=="__main__":main()
