"""Resolve the installed collection windows' shared nine-part frame and controls."""
import hashlib
import json
from pathlib import Path
import subprocess
from PIL import Image
from prepare_target_hud import ENGINE, PROJECT, SQPACK

CACHE = PROJECT/"state/conversion-cache/ui/windows"


def build():
    proof = {}
    hashes = {}
    for name in ("armouryboard", "journal", "mountnotebook"):
        native = f"ui/uld/{name}.uld"
        folder = CACHE/name
        subprocess.run([ENGINE/"dotnet10/dotnet.exe", ENGINE/"cane-bridge/AssetBridge.dll",
                        SQPACK, native, folder, "--uld"], check=True)
        layout = json.loads((folder/f"{name}-layout.json").read_text("utf-8-sig"))
        atlas = {t["Id"]: t for t in layout["atlas"]}
        record = {"layout": native, "sha256": layout["sourceSha256"], "parts": {}}
        proof[name] = record
        def crop(part):
            sheet = atlas[part["TextureId"]]
            x,y,w,h = (part[k] for k in ("U","V","W","H"))
            with Image.open(folder/Path(sheet["path"]).name) as image:
                return image.crop((x,y,x+w,y+h)).convert("RGBA")
        wanted = {"frame":"WindowA_BgNormal_Corner.tex", "title":"WindowA_Line.tex"}
        if name=="journal": wanted.update(button="ButtonA.tex", dropdown="DropDownA.tex", arrow="DropDownA.tex",
                                          scroll="ScrollBarA.tex", section="Journal_Separator.tex")
        for role, texture in wanted.items():
            group = next(g for g in layout["parts"] if atlas[g["Parts"][0]["TextureId"]]["nativePath"].endswith("/"+texture))
            parts = group["Parts"]
            if role=="frame":
                assert len(parts)==9
                tile = Image.new("RGBA", (sum(p["W"] for p in parts[:3]),sum(p["H"] for p in parts[::3])))
                y=0
                for start in (0,3,6):
                    x=0
                    for p in parts[start:start+3]:
                        tile.paste(crop(p),(x,y))
                        x+=p["W"]
                    y+=parts[start]["H"]
            else:
                parts=parts[1:2] if role=="arrow" else parts[:1]
                tile=crop(parts[0])
            digest=hashlib.sha256(tile.tobytes()).hexdigest()
            if role in hashes and hashes[role]!=digest: raise ValueError(f"Different {role} in {native}")
            hashes[role]=digest
            tile.save(CACHE/(role+".png"))
            record["parts"][role]={"group":group["Id"], "rgbaSha256":digest,
                "tiles":[dict(p, source=atlas[p["TextureId"]]["nativePath"], sha256=atlas[p["TextureId"]]["sha256"]) for p in parts]}
    dest=PROJECT/"evidence/client/collection-windows/window-sources.json"
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(proof, indent=2),"utf-8")


if __name__=="__main__":
    build()
