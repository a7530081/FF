"""Extract the TC class selection heading and list entry from their ULD nodes."""
import hashlib
import json
from pathlib import Path
import subprocess
from PIL import Image
from prepare_target_hud import ENGINE, PROJECT, SQPACK


def main():
    native="ui/uld/charamake_classselector.uld"
    folder=PROJECT/"state/conversion-cache/ui/windows/charamake_classselector"
    subprocess.run([ENGINE/"dotnet10/dotnet.exe", ENGINE/"cane-bridge/AssetBridge.dll",
                    SQPACK, native, folder, "--uld"],check=True)
    layout=json.loads((folder/"charamake_classselector-layout.json").read_text("utf-8-sig"))
    proof={"layout":native,"sha256":layout["sourceSha256"],"parts":{}}
    entry=next(c for c in layout["components"] if c["Id"]==1009)
    for key,tree,number in [("heading-mark",layout["widgets"],2),("heading-rule",layout["widgets"],5),
                            ("class-row",entry,4)]:
        node=next(n for n in tree["Nodes"] if n["NodeId"]==number)["Node"]
        group=next(g for g in layout["parts"] if g["Id"]==node["PartListId"])
        p=group["Parts"][node["PartId"]]
        atlas=next(a for a in layout["atlas"] if a["Id"]==p["TextureId"])
        x,y,w,h=(p[k] for k in ("U","V","W","H"))
        with Image.open(folder/Path(atlas["path"]).name) as src:
            image=src.crop((x,y,x+w,y+h))
            if node.get("FlipH"): image=image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            image.save(folder/(key+".png"))
        proof["parts"][key]={"node":number,"tree":tree["Id"],"texture":atlas["nativePath"],"textureSha256":atlas["sha256"],
                             "uldNode":node,"rect":[x,y,w,h],"pngSha256":hashlib.sha256((folder/(key+".png")).read_bytes()).hexdigest()}
    (PROJECT/"evidence/client/creation/class-selector-source.json").write_text(json.dumps(proof,indent=2),"utf-8")


if __name__=="__main__":
    main()
