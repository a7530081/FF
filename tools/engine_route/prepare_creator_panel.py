"""Recover the TC creator's face/hair tile states and translucent panel elements."""
import hashlib
import json
from pathlib import Path
import subprocess

from PIL import Image
from prepare_target_hud import ENGINE, PROJECT, SQPACK

CACHE = PROJECT / "state/conversion-cache/creation/appearance-panel"
GUIDE = "https://www.ffxiv.com.tw/web/intro/guide/game_manual/"


def build():
    proof = {"guide": GUIDE + "start/index.html",
             "hairSelectScreenshot": GUIDE + "images/content/start/02-04-01.png",
             "layouts": {}, "textures": {}}
    for stage in ("feature", "feature_listicon_facetype", "feature_listicon_hair"):
        stem = "charamake_" + stage
        folder = CACHE / stem
        native = "ui/uld/" + stem + ".uld"
        subprocess.run([ENGINE / "dotnet10/dotnet.exe", ENGINE / "cane-bridge/AssetBridge.dll",
                        SQPACK, native, folder, "--uld"], check=True)
        layout = json.loads((folder / (stem + "-layout.json")).read_text("utf-8-sig"))
        parts = {group["Id"]: group["Parts"] for group in layout["parts"]}
        atlas = {sheet["Id"]: sheet for sheet in layout["atlas"]}
        widget = {n["NodeId"]: n for n in layout["widgets"]["Nodes"]}
        record = {"native": native, "sha256": layout["sourceSha256"], "nodes": {}}
        proof["layouts"][stage] = record

        def export(name, component, node, expected_part, expected_tex):
            data = node["Node"]
            group, idx = data["PartListId"], data["PartId"]
            assert idx == expected_part
            part = parts[group][idx]
            sheet = atlas[part["TextureId"]]
            assert sheet["nativePath"] == "ui/uld/" + expected_tex + ".tex"
            x, y, w, h = [part[k] for k in ("U", "V", "W", "H")]
            with Image.open(folder / Path(sheet["path"]).name) as image:
                tile = image.crop((x, y, x + w, y + h)).convert("RGBA")
            info = {"source": sheet["nativePath"], "texSha256": sheet["sha256"], "atlasRect": [x, y, w, h],
                    "rgbaSha256": hashlib.sha256(tile.tobytes()).hexdigest()}
            if name in proof["textures"]:
                assert info == proof["textures"][name]
            else:
                proof["textures"][name] = info
                if name == "panel-shade":
                    # On the original feature menu the opaque edge is on the left.
                    # Here the responsive editor is anchored to the right of the model.
                    tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                tile.save(CACHE / (name + ".png"))
            record["nodes"][name] = {"component": component, "node": node["NodeId"],
                                     "partList": group, "part": idx, "timelineId": node["TimelineId"],
                                     "rect": [node[k] for k in ("X","Y","W","H")]}

        if stage == "feature":
            node = widget[39]
            export("panel-shade", "widget", node, 0, "CharaMakeBgLine")
            record["nodes"]["panel-shade"].update(sourceScale=[node["ScaleX"], node["ScaleY"]],
                                                  clientTransform="mirror horizontally for the right-side editor")
            continue
        hair = stage.endswith("_hair")
        component = 1009 if hair else 1003
        rows = next(c for c in layout["components"] if c["Id"] == component)
        cell = {n["NodeId"]: n for n in rows["Nodes"]}
        list_node = widget[11 if hair else 6]
        record["columns"] = list_node["Node"]["ComponentNodeData"]["ColumnNum"]
        assert record["columns"] == (5 if hair else 4)
        for name, index, part in (("selected", 2, 14), ("portrait-frame", 8 if hair else 4, 15)):
            export(name, component, cell[index], part, "CharaMake")
        portrait = cell[7 if hair else 3]
        assert portrait["Node"]["PartListId"] == 0
        record["dynamicPortrait"] = {"component": component, "node": portrait["NodeId"],
                                      "rect": [portrait[k] for k in ("X","Y","W","H")]}
        record["clickSize"] = [cell[1]["W"], cell[1]["H"]]
        export("heading-square", "widget", widget[7 if hair else 2], 10, "CharaSelect")
        line = widget[10 if hair else 5]
        export("heading-line", "widget", line, 11, "CharaSelect")
        assert [line["Node"]["LeftOffset"], line["Node"]["RightOffset"]] == [10, 1]
        confirm = widget[12 if hair else 7]
        assert confirm["Node"]["ComponentNodeData"]["TextId"] == 2050
        button = next(c for c in layout["components"] if c["Id"] == confirm["NodeType"])
        mark = next(n for n in button["Nodes"] if n["NodeId"] == 3)
        export("confirm", button["Id"], mark, 0, "CharaMake")
    output = PROJECT / "evidence/client/creation/appearance-panel-source.json"
    output.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n", "utf-8")


if __name__ == "__main__":
    build()
