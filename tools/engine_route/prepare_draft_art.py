"""Extract the TC hotbar recast atlas and the parts used on ability cards."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from PIL import Image


def main():
    project = Path(__file__).resolve().parents[2]
    engine = project / "work/engine_route"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sqpack", type=Path, default=Path("D:/Download/FINAL FANTASY XIV TC/game/sqpack"))
    args = parser.parse_args()
    hotbar = project / "state/conversion-cache/ui/hotbar"
    subprocess.run([engine / "dotnet10/dotnet.exe", engine / "cane-bridge/AssetBridge.dll", args.sqpack,
                    "ui/uld/actionbar.uld", hotbar, "--uld"],check=True)
    layout = json.loads((hotbar/"actionbar-layout.json").read_text(encoding="utf-8-sig"))
    recast = next(entry for entry in layout["atlas"] if entry["nativePath"].lower()=="ui/uld/icona_recast.tex")
    parts = [item for group in layout["parts"] for item in group["Parts"] if item["TextureId"]==recast["Id"]]
    if len(parts)!=81 or not Path(recast["path"]).is_file(): raise ValueError("Native hotbar recast atlas is incomplete.")
    proof = {"layout":layout["nativePath"],"layoutSha256":layout["sourceSha256"],"texture":recast["nativePath"],
             "textureSha256":recast["sha256"],"frames":len(parts),"first":parts[0],"last":parts[-1]}
    (project/"evidence/client/hotbar-source.json").write_text(json.dumps(proof,indent=2),encoding="utf-8")
    folder = project / "state/conversion-cache/ui/upgrade"
    parts = {"tripletriad": [("paper",10,0), ("evolution-frame",9,10), ("charcoal",1,0)],
             "actiondetail": [("divider",7,0)]}
    manifest = {}
    for name, wanted in parts.items():
        src = folder / "atlas" / name
        layout = src / (name + "-layout.json")
        if not layout.is_file():
            subprocess.run([engine / "dotnet10/dotnet.exe", engine / "cane-bridge/AssetBridge.dll", args.sqpack,
                            f"ui/uld/{name}.uld", src, "--uld"], check=True)
        data = json.loads(layout.read_text(encoding="utf-8"))
        for label, group, part in wanted:
            entry = next(g for g in data["parts"] if g["Id"] == group)["Parts"][part]
            atlas = next(a for a in data["atlas"] if a["Id"] == entry["TextureId"])
            x,y,w,h = (entry[k] for k in ("U","V","W","H"))
            target = folder / (label + ".png")
            with Image.open(atlas["path"]) as image:
                image.crop((x,y,x+w,y+h)).save(target)
            manifest[label] = {"source":atlas["nativePath"], "sourceSha256":atlas["sha256"],
                "uldSource":data["nativePath"], "partGroup":group, "part":part, "rect":[x,y,w,h],
                "sha256":hashlib.sha256(target.read_bytes()).hexdigest()}
    (folder / "source-parts.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")


if __name__ == "__main__":
    main()
