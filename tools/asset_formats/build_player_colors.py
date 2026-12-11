"""Recover c0101 creator swatches and shader masks from the installed TC assets."""
import hashlib
import json
from pathlib import Path
from PIL import Image
from npc_palette import clan_page, model_color

ROOT=Path(__file__).resolve().parents[2]
CACHE=ROOT/"state/conversion-cache"
OUT=CACHE/"creation/appearance/colors"


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    cmp=(CACHE/"towns/human-palette/native-lumina.mdl").read_bytes()
    palettes={}
    for identity in read(ROOT/"config/characters/appearance.json")["identities"]:
        tribe,gender=identity["tribeId"],identity["gender"]
        start=clan_page(cmp,tribe,gender)
        rows={}
        for name,channel,page in [("skinTone","skin",start+3),("hairColor","hair",start+4),("eyeColor","eyes",0)]:
            rows[name]=[{"index":i,"color":"#"+model_color(cmp,tribe,gender,channel,i)[:3].hex().upper(),
                         "swatch":"#"+cmp[page*1024+i*4:page*1024+i*4+3].hex().upper()} for i in range(192)]
        palettes[str(identity["sourceMenuId"])]=rows
    parts=read(CACHE/"creation/appearance/source-parts.json")
    parts+=read(CACHE/"c0101/source-config-starter-materials.json")["parts"]
    for source in (CACHE/"creation/races").glob("*/appearance/source-parts.json"):
        parts+=read(source)
        recipe=source.parent.parent/"THM.recipe.json"
        if recipe.is_file(): parts+=read(recipe)["parts"]
    materials={}
    for part in parts:
        folder=Path(part["model"]).parent
        maps={}
        for dep in read(folder/"evidence.json")["dependencies"]:
            path=dep.get("path","")
            if path.endswith(".tex"):
                for kind,suffixes in [("base",("_d.tex","_base.tex")),("normal",("_norm.tex","_n.tex")),("mask",("_mask.tex","_s.tex"))]:
                    if path.endswith(suffixes): maps[kind]=(path,folder/dep["converted"])
            if not path.endswith(".mtrl"): continue
            shader=dep["shader"]
            name=Path(path).stem
            if name not in materials and shader in ("skin.shpk","iris.shpk","hair.shpk"):
                material={"channel":{"skin.shpk":"skinTone","iris.shpk":"eyeColor","hair.shpk":"hairColor"}[shader],
                          "source":path}
                if shader!="hair.shpk":
                    for slot,source in [("mask",maps["normal" if shader=="skin.shpk" else "mask"]),("base",maps["base"])]:
                        filename=hashlib.sha256((slot+source[0]).encode()).hexdigest()[:16]+".png"
                        if not (OUT/filename).exists():
                            with Image.open(source[1]) as image:
                                result=image.convert("RGB").getchannel("B") if slot=="mask" else image.convert("RGB")
                                result.save(OUT/filename)
                        material[slot]=filename
                        material[slot+"Source"]=source[0]
                materials[name]=material
            maps={}
    evidence={"native":"chara/xls/charamake/human.cmp","sha256":hashlib.sha256(cmp).hexdigest(),
              "palettes":palettes,"materials":materials}
    (OUT/"palette.json").write_text(json.dumps(evidence,separators=(",",":")),"utf-8")
    print(f"{len(palettes)} identity palettes, {len(materials)} materials")


if __name__=="__main__": main()
