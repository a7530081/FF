"""Build data/ui/uld/<name>.json (same schema as tools/ui/uld_export.py) for a ULD that is only available as a raw
member of the nj4h96 index (no game path), using the raw parser of tools/ui/uld_timeline.py.

Used for the SelectYesno candidate: member 921bfd49_3_000068086a80 (see docs/ui-windows.md, "SelectYesno").
Textures are the pack's converted PNGs (standard resolution), copied into state/conversion-cache/ui/quest-windows/<name>/.

Run: python tools/ui/uld_unnamed.py selectyesno 921bfd49 [kind note]
Reads D:/Download/nj4h96 (index and files) read-only; copies one raw ULD and its textures into the project.
"""
import json
import shutil
import sqlite3
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "tools/ui"))
sys.path.insert(0, str(PROJECT / "tools/job_audit"))
import uld_timeline as U  # noqa: E402
from local_excel import read_sheet  # noqa: E402

PACK = Path("D:/Download/nj4h96")
INSTALL = Path("D:/Download/FINAL FANTASY XIV TC")
CACHE = PROJECT / "state/conversion-cache/ui/quest-windows"
COMPONENT_TYPES = {1: "Button", 2: "Window", 3: "CheckBox", 9: "List", 13: "ScrollBar", 14: "ListItem"}
ALIGN = {0: "TopLeft", 1: "Top", 2: "TopRight", 3: "Left", 4: "Center", 5: "Right", 6: "BottomLeft", 7: "Bottom", 8: "BottomRight"}


def rgba(v):
    return {"r": v & 255, "g": v >> 8 & 255, "b": v >> 16 & 255, "a": v >> 24 & 255}


def norm(n, addon):
    out = {"id": n["id"], "type": n["type"], "typeName": n["typeName"], "parent": n["parent"], "child": n["child"],
           "next": n["next"], "prev": n["prev"], "x": n["x"], "y": n["y"], "w": n["w"], "h": n["h"], "rotation": n["rotation"],
           "scaleX": n["scaleX"], "scaleY": n["scaleY"], "originX": n["originX"], "originY": n["originY"],
           "priority": n["priority"], "alpha": n["alpha"], "flagsRaw": n["flags"], "multiply": n["multiply"], "add": n["add"],
           "anchor": {"top": n["flagBits"]["anchorTop"], "bottom": n["flagBits"]["anchorBottom"],
                      "left": n["flagBits"]["anchorLeft"], "right": n["flagBits"]["anchorRight"]},
           "timelineId": n["timelineId"], "anchorNote": "anchor here is already the flag high nibble reading"}
    if n["type"] == 2:
        out.update(partList=n["partList"], part=n["part"], flipH=n["flipH"], flipV=n["flipV"])
    elif n["type"] == 4:
        out.update(partList=n["partList"], part=n["part"], grid=n["grid"])
    elif n["type"] == 3:
        t = n["text"]
        out["text"] = {"textId": t["textId"], "addonText": addon.get(t["textId"]), "font": t["font"], "size": t["size"],
                       "color": rgba(t["color"]), "edge": rgba(t["edge"]), "alignment": t["alignment"],
                       "alignmentName": ALIGN.get(t["alignment"]), "flags": t["flags"], "flags2": t["flags2"],
                       "lineSpacing": t["lineSpacing"], "charSpacing": t["charSpacing"]}
    elif n["type"] >= 1000:
        out["componentId"] = n["type"]
        if "instanceTextId" in n:
            out["componentData"] = {"TextId": n["instanceTextId"]}
            out["componentText"] = {"TextId": addon.get(n["instanceTextId"])}
    return out


def main():
    name, prefix = sys.argv[1], sys.argv[2]
    note = " ".join(sys.argv[3:])
    db = sqlite3.connect("file:" + (PACK / "index/assets.sqlite").as_posix() + "?mode=ro", uri=True)
    member, raw = db.execute("select member, raw from assets where kind='uld' and member like ?", (prefix + "%",)).fetchone()
    U.RAW.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PACK / raw, U.RAW / f"{name}.uld")
    data = U.finish(U.parse(name))
    ids = {n["text"]["textId"] for w in data["widgets"] for n in w["nodes"] if "text" in n}
    ids |= {n["instanceTextId"] for g in data["widgets"] + data["components"] for n in g["nodes"] if "instanceTextId" in n}
    ids |= {n["text"]["textId"] for c in data["components"] for n in c["nodes"] if "text" in n}
    ids = {i for i in ids if i}
    sheet = read_sheet(INSTALL / "素材提取/named_tables/exd", "Addon", row_ids=ids)
    addon = {i: sheet.rows[i]["Column0"] for i in ids if i in sheet.rows}
    folder = CACHE / name
    folder.mkdir(parents=True, exist_ok=True)
    textures = []
    for a in data["assets"]:
        path = a["path"]
        rows = {r[0]: r for r in db.execute("select game_path, converted from assets where lower(game_path) in (?, ?)",
                                            (path.lower(), path.lower().replace(".tex", "_hr1.tex")))}
        std = rows.get(path.lower())
        hr = rows.get(path.lower().replace(".tex", "_hr1.tex"))
        entry = {"id": a["id"], "nativePath": path, "missing": not (std and std[1])}
        if not entry["missing"]:
            dest = folder / (Path(path).stem + ".png")
            shutil.copyfile(PACK / std[1], dest)
            from PIL import Image
            with Image.open(dest) as im:
                entry.update(width=im.width, height=im.height)
            entry["png"] = str(dest.relative_to(PROJECT)).replace("\\", "/")
            entry["pack"] = {"standard": {"gamePath": std[0], "packConverted": std[1], "exists": True},
                             **({"hr1": {"gamePath": hr[0], "packConverted": hr[1], "exists": bool(hr[1] and (PACK / hr[1]).exists())}} if hr else {})}
        textures.append(entry)
    db.close()
    tex_by_id = {t["id"]: t["nativePath"] for t in textures}
    part_lists = [{"id": pl["id"], "parts": [dict(p, texturePath=tex_by_id.get(p["texture"])) for p in pl["parts"]]}
                  for pl in data["partLists"]]
    comps = [{"id": c["id"], "type": c["type"], "typeName": COMPONENT_TYPES.get(c["type"], "Unknown"), "ignoreInput": c["ignoreInput"],
              "data": {"hex": c["dataHex"]}, "nodes": [norm(n, addon) for n in c["nodes"]]} for c in data["components"]]
    w = data["widgets"][0]
    layout = {"name": name, "uld": None, "status": "parsed-candidate", "sourceSha256": data["sha256"],
              "candidate": {"packMember": member, "packRaw": raw, "note": note,
                            "gamePath": "unknown (no name in the pack index; hash of ui/uld/selectyesno.uld is c071e1db and is absent from the sqpack)"},
              "parser": "raw ULD parse, tools/ui/uld_timeline.py + tools/ui/uld_unnamed.py (no Lumina layout for this member)",
              "widget": {"id": w["id"], "x": w["x"], "y": w["y"], "alignmentType": w["alignmentType"], "nodeCount": w["nodeCount"],
                         "nodes": [norm(n, addon) for n in w["nodes"]]},
              "textures": textures, "partLists": part_lists, "components": comps,
              "addonText": {str(k): v for k, v in sorted(addon.items())}}
    out = PROJECT / "data/ui/uld" / f"{name}.json"
    out.write_text(json.dumps(layout, indent=1, ensure_ascii=False), "utf-8")
    (PROJECT / "data/ui/uld" / f"{name}.timeline.json").write_text(json.dumps(dict(data, luminaDifferences=None), indent=1, ensure_ascii=False), "utf-8")
    U.merge_into_layout(name, data)
    print(name, "textures", sum(1 for t in textures if not t["missing"]), "/", len(textures), "addon", addon)


if __name__ == "__main__":
    main()
