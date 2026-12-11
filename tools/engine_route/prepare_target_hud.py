"""Extract the TC target gauge, its target link and enemy list from the original ULDs."""
import json
import subprocess
from pathlib import Path
from PIL import Image

from prepare_town_npcs import PROJECT, ENGINE, write_json

ROOT = PROJECT / "state/conversion-cache/ui/target"
SQPACK = Path("D:/Download/FINAL FANTASY XIV TC/game/sqpack")
# Layout, part list and original zero-based part index. Gauge pieces are the
# NineGrid nodes in component 1002 of TargetInfo; the link is widget node 18.
PARTS = {"targetinfo": {"hp-border":(4,4), "hp-empty":(4,5), "hp-fill":(4,6),
                        "target-link":(4,7),"selection":(4,0),"cast-fill":(3,0),"cast-border":(3,1)},
         "enemylist": {"threat-low":(2,0),"threat-rising":(2,1),"threat-high":(2,2),
                       "threat-self":(2,3),"enemy-bar":(4,0),"list-focus":(2,12)}}

def main():
    proof={}
    for layout,wanted in PARTS.items():
        native="ui/uld/"+layout+".uld"
        folder=ROOT/layout
        subprocess.run([ENGINE/"dotnet10/dotnet.exe",ENGINE/"cane-bridge/AssetBridge.dll",
                        SQPACK,native,folder,"--uld"],check=True)
        data=json.loads((folder/(layout+"-layout.json")).read_text("utf-8-sig"))
        for label,(group,index) in wanted.items():
            rect=next(g for g in data["parts"] if g["Id"]==group)["Parts"][index]
            atlas=next(s for s in data["atlas"] if s["Id"]==rect["TextureId"])
            x,y,w,h=(rect[k] for k in ("U","V","W","H"))
            with Image.open(folder/Path(atlas["path"]).name) as sheet:
                sheet.crop((x,y,x+w,y+h)).save(ROOT/(label+".png"))
            proof[label]={"uld":native,"uldSha256":data["sourceSha256"],"texture":atlas["nativePath"],
                          "textureSha256":atlas["sha256"],"group":group,"index":index,"rect":[x,y,w,h]}
    write_json(PROJECT/"evidence/client/controls/target-source.json",proof)
    folder=ROOT/"focustargetinfo"
    native="ui/uld/focustargetinfo.uld"
    subprocess.run([ENGINE/"dotnet10/dotnet.exe",ENGINE/"cane-bridge/AssetBridge.dll",SQPACK,native,folder,"--uld"],check=True)
    source=json.loads((folder/"focustargetinfo-layout.json").read_text("utf-8-sig"))
    widget=source["widgets"]
    shared={}
    for label,group,index in [("hp-border",5,4),("hp-empty",5,5),("hp-fill",5,6),("cast-fill",4,0),("cast-border",4,1)]:
        part=next(g for g in source["parts"] if g["Id"]==group)["Parts"][index]
        atlas=next(a for a in source["atlas"] if a["Id"]==part["TextureId"])
        assert atlas["sha256"]==proof[label]["textureSha256"] and [part[k] for k in ("U","V","W","H")]==proof[label]["rect"]
        shared[label]={"partList":group,"partId":index,"texture":atlas["nativePath"],"sha256":atlas["sha256"],"rect":proof[label]["rect"]}
    write_json(PROJECT/"evidence/client/controls/focus-target-source.json",{"uld":native,"sha256":source["sourceSha256"],
        "widget":{k:widget[k] for k in ("X","Y","NodeCount")},"sharedRegions":shared,
        "manual":"https://www.ffxiv.com.tw/web/intro/guide/game_manual/view/index.html",
        "image":"https://www.ffxiv.com.tw/web/intro/guide/game_manual/images/content/view/01-17-01.jpg"})

if __name__=="__main__": main()
