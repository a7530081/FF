"""Export the TC Armoury Chest's actual slot glyphs and item frame."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

from prepare_window_art import CACHE, ENGINE, PROJECT, SQPACK

sys.path.insert(0, str(PROJECT / "tools/job_audit"))
from local_excel import read_sheet

# Equip positions in ArmouryBoard.tex. Addon rows name the slots in TC.
# Part 4 is a belt. There is no native tab for the game's generic accessory.
SLOTS = {
    "weapon": (0, 1373), "head": (1, 1375), "body": (2, 1376),
    "hands": (3, 1377), "legs": (5, 1379), "boots": (6, 1380),
    "offhand": (7, 1374), "ears": (8, 1382), "neck": (9, 1381),
    "wrists": (10, 1383), "ring": (11, 1384),
}


def build():
    native = "ui/uld/armouryboard.uld"
    folder = CACHE / "armouryboard"
    subprocess.run([ENGINE / "dotnet10/dotnet.exe", ENGINE / "cane-bridge/AssetBridge.dll",
                    SQPACK, native, folder, "--uld"], check=True)
    layout = json.loads((folder / "armouryboard-layout.json").read_text("utf-8-sig"))
    atlas = {sheet["Id"]: sheet for sheet in layout["atlas"]}
    parts = {group["Id"]: group["Parts"] for group in layout["parts"]}
    groups = {group["Id"]: {n["NodeId"]: n for n in group["Nodes"]} for group in layout["components"]}
    widgets = layout["widgets"]["Nodes"]
    dest = CACHE / "armoury-slots"
    dest.mkdir(exist_ok=True)

    def reference(group, node, expected):
        data = groups[group][node]["Node"]
        assert (data["PartListId"], data["PartId"]) == expected
        return {"component": group, "node": node, "partList": expected[0], "defaultPart": expected[1]}

    proof = {
        "uld": native, "uldSha256": layout["sourceSha256"],
        "nativeLeftTab": reference(1011, 5, (9, 0)), "nativeRightTab": reference(1012, 5, (9, 7)),
        "widgetSlots": {side: [n["NodeId"] for n in widgets if n["NodeType"] == component]
                        for side, component in (("left", 1011), ("right", 1012))},
        "layoutNote": "The two tab templates declare the default main-hand and off-hand images. Other slot identities come from the pictured equipment on the same sheet, the Addon labels and the official illustrated Armoury Chest. The source tab background (part 13) is not a gear cell.",
        "tcGuide": "https://www.ffxiv.com.tw/web/intro/guide/game_manual/view/index.html",
        "illustratedGuide": "https://na.finalfantasyxiv.com/uiguide/equipment/equipment-chest/equipment_where_is.html",
        "slots": {},
    }
    assert len(proof["widgetSlots"]["left"]) == len(proof["widgetSlots"]["right"]) == 6
    labels = read_sheet(SQPACK.parents[1] / "素材提取/named_tables/exd", "Addon",
                        row_ids={row for _, row in SLOTS.values()} | {1370, 1378, 1385})

    def crop(name, group, idx, expected_path, size):
        part = parts[group][idx]
        sheet = atlas[part["TextureId"]]
        assert sheet["nativePath"] == expected_path and (part["W"], part["H"]) == size
        x, y, w, h = [part[key] for key in ("U", "V", "W", "H")]
        with Image.open(folder / Path(sheet["path"]).name) as texture:
            tile = texture.crop((x, y, x + w, y + h)).convert("RGBA")
        assert tile.getchannel("A").getbbox()
        tile.save(dest / (name + ".png"))
        return {"partList": group, "part": idx, "rect": [x, y, w, h], "source": sheet["nativePath"],
                "sourceSha256": sheet["sha256"], "rgbaSha256": hashlib.sha256(tile.tobytes()).hexdigest()}

    for key, (part, row) in SLOTS.items():
        tile = crop(key, 9, part, "ui/uld/ArmouryBoard.tex", (40, 40))
        proof["slots"][key] = dict(tile, addon=row, name=labels.rows[row]["Column0"])
    assert labels.rows[1378]["Column0"] == "腰帶"
    proof["excluded"] = {"belt": [4, 1378], "soul": [12, 1385],
                         "accessory": "Generic legacy slot has no individual native glyph."}
    assert groups[1006][2]["NodeType"] == 1005
    assert len([n for n in widgets if n["NodeType"] == 1006]) == 50
    item_geometry = groups[1005][12]
    frame_offset = groups[1005][6]
    proof["itemFrame"] = {
        **crop("item-frame", 6, 0, "ui/uld/IconA_Frame.tex", (48, 48)),
        **reference(1005, 10, (6, 0)), "itemNode": 12,
        "itemRectInFrame": [item_geometry["X"] - frame_offset["X"], item_geometry["Y"] - frame_offset["Y"],
                            item_geometry["W"], item_geometry["H"]],
    }
    assert proof["itemFrame"]["itemRectInFrame"] == [4, 3, 40, 40]
    target = PROJECT / "evidence/client/collection-windows/armoury-sources.json"
    target.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
