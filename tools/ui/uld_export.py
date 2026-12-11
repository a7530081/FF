"""Export quest dialogue window ULD layouts to data/ui/uld/<name>.json.

Reuses the project's Lumina based AssetBridge (`--uld`, see
tools/engine_route/UI-EXPORT.md) for ULD parsing and standard-resolution TEX
decoding, so no second ULD parser exists. This script only normalises its
layout JSON, resolves Addon text ids from the local TC sheet, and records the
nj4h96 index rows (including `_hr1` variants) for every referenced texture.

Run: python tools/ui/uld_export.py [name ...]   (default: the six quest windows)
Reads D:/Download/FINAL FANTASY XIV TC (sqpack, named_tables) and
D:/Download/nj4h96/index/assets.sqlite read-only, one file/query at a time.
"""
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

ENGINE = PROJECT / "work/engine_route"
INSTALL = Path("D:/Download/FINAL FANTASY XIV TC")
SQPACK = INSTALL / "game/sqpack"
PACK = Path("D:/Download/nj4h96")
CACHE = PROJECT / "state/conversion-cache/ui/quest-windows"
OUT = PROJECT / "data/ui/uld"
NAMES = ["talk", "selectyesno", "selectstring", "journalaccept", "journalresult", "todolist"]

NODE_TYPES = {1: "Res", 2: "Image", 3: "Text", 4: "NineGrid", 5: "Counter", 6: "Collision?", 8: "Collision"}
# Component types follow the commonly documented ULD component table; only the
# entries confirmed by the node data in these files are named, the rest stay unknown.
COMPONENT_TYPES = {1: "Button", 2: "Window", 3: "CheckBox", 9: "List", 13: "ScrollBar", 14: "ListItem"}
ALIGN = {0: "TopLeft", 1: "Top", 2: "TopRight", 3: "Left", 4: "Center", 5: "Right",
         6: "BottomLeft", 7: "Bottom", 8: "BottomRight"}


def rgba(value):
    return {"r": value & 255, "g": value >> 8 & 255, "b": value >> 16 & 255, "a": value >> 24 & 255}


def run_bridge(name):
    folder = CACHE / name
    layout = folder / f"{name}-layout.json"
    if not layout.exists():
        subprocess.run([ENGINE / "dotnet10/dotnet.exe", ENGINE / "cane-bridge/AssetBridge.dll",
                        SQPACK, f"ui/uld/{name}.uld", folder, "--uld"], check=True)
    return json.loads(layout.read_text("utf-8-sig"))


def text_ids(group):
    ids = set()
    for node in group["Nodes"]:
        body = node["Node"]
        if node["NodeType"] == 3 and body and body["TextId"]:
            ids.add(body["TextId"])
        if node["NodeType"] >= 1000 and body and body.get("ComponentNodeData"):
            for key, value in body["ComponentNodeData"].items():
                if key.endswith("TextId") and value:
                    ids.add(value)
    return ids


def norm_node(node, addon):
    body = node["Node"]
    kind = node["NodeType"]
    out = {"id": node["NodeId"], "type": kind,
           "typeName": NODE_TYPES.get(kind, "Component" if kind >= 1000 else "Unknown"),
           "parent": node["ParentId"], "child": node["ChildNodeId"], "next": node["NextSiblingId"],
           "prev": node["PrevSiblingId"], "x": node["X"], "y": node["Y"], "w": node["W"], "h": node["H"],
           "rotation": node["Rotation"], "scaleX": node["ScaleX"], "scaleY": node["ScaleY"],
           "originX": node["OriginX"], "originY": node["OriginY"], "priority": node["Priority"],
           "alpha": node["Alpha"], "flagsRaw": node["field1"],
           "multiply": [node["MultiplyRed"], node["MultiplyGreen"], node["MultiplyBlue"]],
           "add": [node["AddRed"], node["AddGreen"], node["AddBlue"]],
           "anchor": {"top": node["AnchorTop"], "bottom": node["AnchorBottom"],
                      "left": node["AnchorLeft"], "right": node["AnchorRight"]},
           "timelineId": node["TimelineId"]}
    if kind == 2:
        out.update(partList=body["PartListId"], part=body["PartId"], flipH=body["FlipH"], flipV=body["FlipV"])
    elif kind == 4:
        out.update(partList=body["PartListId"], part=body["PartId"],
                   grid={"top": body["TopOffset"], "bottom": body["BottomOffset"], "left": body["LeftOffset"],
                         "right": body["RightOffset"], "partsType": body["GridPartsType"],
                         "renderType": body["GridRenderType"]})
    elif kind == 3:
        out["text"] = {"textId": body["TextId"], "addonText": addon.get(body["TextId"]), "font": body["Font"],
                       "size": body["FontSize"], "color": rgba(body["Color"]), "edge": rgba(body["EdgeColor"]),
                       "alignment": body["Alignment"], "alignmentName": ALIGN.get(body["Alignment"]),
                       "flags": body["TextFlags"], "flags2": body["TextFlags2"],
                       "lineSpacing": body["LineSpacing"], "charSpacing": body["CharSpacing"]}
    elif kind >= 1000:
        data = body.get("ComponentNodeData")
        out["componentId"] = kind
        out["componentData"] = data
        if data:
            out["componentText"] = {k: addon.get(v) for k, v in data.items() if k.endswith("TextId") and v}
    return out


def index_rows(db, path):
    rows = db.execute("select kind, game_path, converted from assets where lower(game_path) in (?, ?)",
                      (path.lower(), path.lower().replace(".tex", "_hr1.tex"))).fetchall()
    result = {}
    for kind, game_path, converted in rows:
        key = "hr1" if game_path.endswith("_hr1.tex") else "standard"
        full = PACK / converted if converted else None
        result[key] = {"gamePath": game_path, "packConverted": converted,
                       "exists": bool(full and full.exists())}
    return result


def export(name, db):
    path = f"ui/uld/{name}.uld"
    if db.execute("select count(*) from assets where lower(game_path)=?", (path,)).fetchone()[0] == 0:
        pass  # sqpack is authoritative; the pack index only names 558 of 1,159 ULDs
    try:
        layout = run_bridge(name)
    except subprocess.CalledProcessError:
        return {"name": name, "uld": path, "status": "gap",
                "gap": "ui/uld/%s.uld not found in the installed sqpack (Lumina FileNotFound); not named in the nj4h96 index" % name}
    groups = [layout["widgets"]] + layout["components"]
    ids = set()
    for group in groups:
        ids |= text_ids(group)
    addon = {}
    if ids:
        sheet = read_sheet(INSTALL / "素材提取/named_tables/exd", "Addon", row_ids=ids)
        addon = {i: sheet.rows[i]["Column0"] for i in ids if i in sheet.rows}
    textures = []
    for atlas in layout["atlas"]:
        entry = {"id": atlas["Id"], "nativePath": atlas["nativePath"], "missing": atlas.get("missing", False)}
        if not entry["missing"]:
            entry.update(width=atlas["width"], height=atlas["height"], sha256=atlas["sha256"],
                         png=str(Path(atlas["path"]).relative_to(PROJECT)).replace("\\", "/"),
                         pack=index_rows(db, atlas["nativePath"]))
        textures.append(entry)
    tex_by_id = {t["id"]: t["nativePath"] for t in textures}
    part_lists = [{"id": g["Id"], "parts": [{"index": i, "texture": p["TextureId"], "texturePath": tex_by_id.get(p["TextureId"]),
                                             "u": p["U"], "v": p["V"], "w": p["W"], "h": p["H"]}
                                            for i, p in enumerate(g["Parts"])]} for g in layout["parts"]]
    components = []
    for comp in layout["components"]:
        data = comp["Component"]
        components.append({"id": comp["Id"], "type": comp["Type"], "typeName": COMPONENT_TYPES.get(comp["Type"], "Unknown"),
                           "ignoreInput": comp["ShouldIgnoreInput"], "data": data,
                           "nodes": [norm_node(n, addon) for n in comp["Nodes"]]})
    widget = layout["widgets"]
    unknown = [n["NodeId"] for g in groups for n in g["Nodes"] if n["UnknownNodeData"]]
    return {"name": name, "uld": path, "status": "parsed", "sourceSha256": layout["sourceSha256"],
            "parser": "tools/engine_route/AssetBridge (Lumina UldFile), normalised by tools/ui/uld_export.py",
            "limits": ["Lumina exposes only the first widget; timelines/keyframes are not exported, so state visibility "
                       "(normal/hover/disabled alternates) cannot be derived and every node is listed.",
                       "Node 'Visible' is not trustworthy in Lumina output (false for all nodes); flagsRaw is kept."],
            "widget": {"id": widget["Id"], "x": widget["X"], "y": widget["Y"], "alignmentType": widget["AlignmentType"],
                       "nodeCount": widget["NodeCount"], "nodes": [norm_node(n, addon) for n in widget["Nodes"]]},
            "textures": textures, "partLists": part_lists, "components": components,
            "unparsedNodeData": unknown,
            "addonText": {str(k): v for k, v in sorted(addon.items())}}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect("file:" + (PACK / "index/assets.sqlite").as_posix() + "?mode=ro", uri=True)
    for name in sys.argv[1:] or NAMES:
        result = export(name, db)
        (OUT / f"{name}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), "utf-8")
        print(name, result["status"], len(result.get("textures", [])), "textures",
              sum(len(p["parts"]) for p in result.get("partLists", [])), "parts")


if __name__ == "__main__":
    main()
