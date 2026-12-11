"""Decode the Taiwanese client's framed HD class and job icons for character creation."""
import hashlib
import argparse
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont
from prepare_mounts import BRIDGE, DOTNET, PROJECT, SQPACK, TABLES, read_sheet, write_json


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--starter-weapons",action="store_true")
    if parser.parse_args().starter_weapons:
        dest=PROJECT/"state/conversion-cache/creation/weapons"
        dest.mkdir(parents=True,exist_ok=True)
        guide=json.loads((PROJECT/"config/jobs/creation-guide.json").read_text("utf-8"))
        requests=[]
        for row in guide["entries"]:
            if row["group"]!="starter": continue
            icon=row["starterItemIcon"]
            requests.append({"nativePath":f"ui/icon/{icon//1000*1000:06}/{icon:06}_hr1.tex","filename":row["id"]+".png"})
        batch=dest/"requests.json"
        write_json(batch,requests)
        subprocess.run([DOTNET,BRIDGE,SQPACK,batch,dest,"--texture-batch"],check=True)
        for request in requests:
            with Image.open(dest/request["filename"]) as image:
                if not image.getbbox(): raise ValueError(request["nativePath"])
        proof=PROJECT/"evidence/client/creation"
        proof.mkdir(parents=True,exist_ok=True)
        write_json(proof/"starter-weapon-icons.json",json.loads((dest/"texture-export.json").read_text("utf-8")))
        return
    jobs = read_sheet(TABLES, "ClassJob", row_ids=set(range(1, 43)))
    dest = PROJECT / "state/conversion-cache/creation/jobs"
    proof = PROJECT / "evidence/client/creation"
    dest.mkdir(parents=True, exist_ok=True)
    proof.mkdir(parents=True, exist_ok=True)
    requests, records = [], {}
    for index in range(1, 43):
        row = jobs.rows[index]
        abbr, name = row["Column1"], row["Column0"]
        icon = 62100 + index
        path = f"ui/icon/062000/{icon:06}_hr1.tex"
        requests.append({"nativePath":path, "filename":abbr+".png"})
        records[path] = {"row":index, "abbreviation":abbr, "name":name, "iconId":icon, "nativePath":path}
    batch = dest / "requests.json"
    write_json(batch, requests)
    subprocess.run([DOTNET, BRIDGE, SQPACK, batch, dest, "--texture-batch"], check=True)
    exports = json.loads((dest / "texture-export.json").read_text("utf-8"))
    panel = Image.new("RGB", (6 * 116, 7 * 100), "#192230")
    pen = ImageDraw.Draw(panel)
    font = ImageFont.truetype("C:/Windows/Fonts/msjh.ttc", 13)
    for decoded in exports:
        record = records[decoded["nativePath"]]
        asset = Path(decoded["path"])
        if asset != dest / (record["abbreviation"] + ".png") or (decoded["width"], decoded["height"]) != (64, 64):
            raise ValueError(f"Unexpected framed icon dimensions or filename: {decoded}")
        with Image.open(asset) as image:
            if "A" not in image.getbands() or image.getchannel("A").getextrema() != (0,255):
                raise ValueError(f"Incomplete native alpha: {asset}")
            cell = record["row"] - 1
            x, y = (cell % 6) * 116 + 26, (cell // 6) * 100 + 5
            panel.paste(image, (x,y), image)
            pen.text((x+32,y+68),f'{record["abbreviation"]} {record["name"]}',font=font,fill="#e9e5c8",anchor="mt")
        if hashlib.sha256(asset.read_bytes()).hexdigest() != decoded["outputSha256"]:
            raise ValueError(f"PNG hash mismatch: {asset}")
        record.update(file=asset.name, width=64, height=64, format=decoded["format"],
                      sourceSha256=decoded["sourceSha256"], pngSha256=decoded["outputSha256"])
    if len({r.get("pngSha256") for r in records.values()}) != 42 or any("format" not in r for r in records.values()):
        raise ValueError("Expected 42 distinct, complete class/job icon exports")
    panel.save(proof / "framed-jobs.png")
    write_json(proof / "job-icons.json", {
        "sourceSheet":jobs.sources,"range":"The framed class/job icon block begins at 62100. The local sheet supplies each row's name and abbreviation.",
        "rangeReference":"https://github.com/fae-industries/ffxiv-icons","officialIconUsage":"https://na.finalfantasyxiv.com/uiguide/communication/chat-np/chat_np_jobicon.html",
        "scope":"ClassJob 1–42 including crafting and gathering. Original 64×64 RGBA TEX decode without recoloring or a replacement background. The contact sheet adds labels outside the images.",
        "jobs":list(records.values())})


if __name__ == "__main__": main()
